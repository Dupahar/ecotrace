#!/bin/bash
# Install or upgrade EcoTrace on the EC2 instance (run as root by SSM Run Command; idempotent).
#   instance_setup.sh <bundle.zip> <bucket> <region> <public-url>
# Steps: unpack release -> pre-deploy DB backup to S3 -> secrets from SSM -> systemd units (socket activation,
# hardened service, daily backup timer) -> atomic swap -> health check -> automatic rollback on failure.
set -euo pipefail
ZIP="$1"; BUCKET="$2"; REGION="$3"; PUBLIC_URL="$4"
NAME=ecotrace; PORT=8765; APP=/opt/ecotrace
log() { echo "[setup] $*"; }

id ecotrace >/dev/null 2>&1 || useradd --system --home-dir "$APP" --shell /sbin/nologin ecotrace
mkdir -p "$APP/data" "$APP/data/archive"
command -v unzip >/dev/null || dnf -y -q install unzip

log "unpacking release"
rm -rf "$APP/app.new" && mkdir -p "$APP/app.new"
unzip -q "$ZIP" -d "$APP/app.new"
NEW_VERSION=$(cat "$APP/app.new/twin/VERSION")
python3 -m py_compile "$APP/app.new/twin/server.py" "$APP/app.new/twin/pdfdoc.py" "$APP/app.new/twin/ops_backup.py"

get() { aws ssm get-parameter --region "$REGION" --with-decryption --name "$1" --query Parameter.Value --output text; }
SECRET=$(get /$NAME/origin-secret)
umask 077
{
  echo "ECOTRACE_DISPATCHER_PASSWORD=$(get /$NAME/dispatcher-password)"
  echo "ECOTRACE_DRIVER_PASSWORD=$(get /$NAME/driver-password)"
  echo "ECOTRACE_SESSION_KEY=$(get /$NAME/session-key)"
  echo "ECOTRACE_CERT_KEY=$(get /$NAME/cert-key)"
  echo "ECOTRACE_ORIGIN_SECRET=$SECRET"
  echo "ECOTRACE_SECURE_COOKIE=1"
  echo "ECOTRACE_PUBLIC_URL=$PUBLIC_URL"
  echo "ECOTRACE_DATA_DIR=$APP/data"
  echo "ECOTRACE_BACKUP_BUCKET=$BUCKET"
  echo "AWS_REGION=$REGION"
} > /etc/ecotrace.env.new
mv /etc/ecotrace.env.new /etc/ecotrace.env
umask 022

if [ -f "$APP/data/ecotrace.db" ]; then
  log "pre-deploy backup"
  set -a; . /etc/ecotrace.env; set +a
  python3 "$APP/app.new/twin/ops_backup.py" --tag pre-deploy
fi

log "installing systemd units"
cat > /etc/systemd/system/ecotrace.socket <<EOF
[Unit]
Description=EcoTrace listening socket (kept open across restarts: zero refused connections during deploys)
[Socket]
ListenStream=$PORT
NoDelay=true
Backlog=256
[Install]
WantedBy=sockets.target
EOF
cat > /etc/systemd/system/ecotrace.service <<EOF
[Unit]
Description=EcoTrace server
Requires=ecotrace.socket
After=network-online.target ecotrace.socket
Wants=network-online.target
[Service]
User=ecotrace
Group=ecotrace
EnvironmentFile=/etc/ecotrace.env
WorkingDirectory=$APP/app
ExecStart=/usr/bin/python3 $APP/app/twin/server.py
Restart=always
RestartSec=2
TimeoutStopSec=10
MemoryMax=700M
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=$APP/data
PrivateTmp=true
PrivateDevices=true
ProtectKernelTunables=true
ProtectKernelModules=true
ProtectControlGroups=true
RestrictSUIDSGID=true
LockPersonality=true
RestrictNamespaces=true
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
CapabilityBoundingSet=
SystemCallArchitectures=native
[Install]
WantedBy=multi-user.target
EOF
cat > /etc/systemd/system/ecotrace-backup.service <<EOF
[Unit]
Description=EcoTrace database backup to S3
[Service]
Type=oneshot
EnvironmentFile=/etc/ecotrace.env
ExecStart=/usr/bin/python3 $APP/app/twin/ops_backup.py --tag daily
Nice=10
ProtectSystem=strict
ReadWritePaths=$APP/data /tmp /root
PrivateTmp=true
EOF
cat > /etc/systemd/system/ecotrace-backup.timer <<EOF
[Unit]
Description=Daily EcoTrace backup (03:00 IST)
[Timer]
OnCalendar=*-*-* 21:30:00 UTC
Persistent=true
RandomizedDelaySec=600
[Install]
WantedBy=timers.target
EOF
cat > /usr/local/bin/ecotrace-update <<EOF
#!/bin/bash
# Re-run the installer from the latest bundle in S3 (same as 'deploy_aws.py update').
set -euo pipefail
tmp=\$(mktemp -d)
aws s3 cp "s3://$BUCKET/bundle/ecotrace.zip" "\$tmp/b.zip" --region "$REGION" --only-show-errors
unzip -q -o "\$tmp/b.zip" twin/deploy/instance_setup.sh -d "\$tmp"
bash "\$tmp/twin/deploy/instance_setup.sh" "\$tmp/b.zip" "$BUCKET" "$REGION" "$PUBLIC_URL"
rm -rf "\$tmp"
EOF
chmod 755 /usr/local/bin/ecotrace-update

log "switching to $NEW_VERSION"
rm -rf "$APP/app.old"
[ -d "$APP/app" ] && mv "$APP/app" "$APP/app.old"
mv "$APP/app.new" "$APP/app"
chown -R ecotrace:ecotrace "$APP/app" "$APP/data"
systemctl daemon-reload
if ! systemctl is-enabled --quiet ecotrace.socket 2>/dev/null; then
  log "first socket-activated start: stopping the old directly-bound service"
  systemctl stop ecotrace.service || true
fi
systemctl enable --quiet ecotrace.socket ecotrace.service ecotrace-backup.timer
systemctl start ecotrace.socket ecotrace-backup.timer
systemctl restart ecotrace.service

health() { curl -fsS -m 3 -H "X-Origin-Verify: $SECRET" "http://127.0.0.1:$PORT/api/health" 2>/dev/null; }
for i in $(seq 1 20); do
  out=$(health || true)
  if echo "$out" | grep -q "\"version\": \"$NEW_VERSION\""; then
    log "healthy: $out"
    rm -rf "$APP/app.old"
    exit 0
  fi
  sleep 1
done
log "HEALTH CHECK FAILED for $NEW_VERSION; rolling back"
journalctl -u ecotrace.service -n 40 --no-pager || true
if [ -d "$APP/app.old" ]; then
  rm -rf "$APP/app.failed"; mv "$APP/app" "$APP/app.failed"; mv "$APP/app.old" "$APP/app"
  if ! grep -q LISTEN_FDS "$APP/app/twin/server.py"; then
    log "previous release predates socket activation: restoring its directly-bound unit"
    systemctl disable --now ecotrace.socket || true
    sed -i -e '/^Requires=ecotrace.socket/d' -e "s#^ExecStart=.*#ExecStart=/usr/bin/python3 $APP/app/twin/server.py --host 0.0.0.0 --port $PORT#" /etc/systemd/system/ecotrace.service
    systemctl daemon-reload
  fi
  systemctl restart ecotrace.service
  sleep 3; log "after rollback: $(health || echo unhealthy)"
fi
exit 1

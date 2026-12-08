"""Deploy / update / tear down the EcoTrace twin on AWS (EC2 + CloudFront) using the AWS CLI.

    python twin/deploy/deploy_aws.py deploy      # create everything (idempotent; re-run is safe)
    python twin/deploy/deploy_aws.py upgrade     # apply infrastructure changes (secrets, IAM, backups, alarms) + update
    python twin/deploy/deploy_aws.py update      # upload new code; backup, install, health-check, auto-rollback
    python twin/deploy/deploy_aws.py backup      # take an on-demand database backup to S3 now
    python twin/deploy/deploy_aws.py reset-data --yes   # back up, then archive the live database and start empty
    python twin/deploy/deploy_aws.py status      # show URLs and resource IDs
    python twin/deploy/deploy_aws.py teardown    # delete everything this script created

Architecture (region ap-south-1):
    viewer --https--> CloudFront --http:8765 + secret header--> EC2 (t4g.micro, Amazon Linux 2023, systemd service)
    - Security group allows port 8765 only from CloudFront's origin-facing IP ranges (managed prefix list).
    - The server rejects requests without the X-Origin-Verify secret, so direct hits on the instance fail.
    - No SSH: administration via SSM Session Manager / Run Command.
    - Passwords and keys live in SSM Parameter Store (SecureString) and are read by the instance at start.
    - systemd socket activation: the listening socket survives restarts, so deploys refuse no connections.
    - Every update: pre-deploy backup -> install -> health check on the new version -> automatic rollback on failure.
    - Daily SQLite backup to S3 (SSE, 35-day lifecycle). CloudWatch alarms auto-recover / reboot the instance.
Residual risk: the CloudFront -> EC2 leg is plain HTTP (CloudFront needs a publicly trusted certificate on the
origin for HTTPS, which requires a domain name). Add a domain + certificate to close this.

Manifest of created resource IDs (no secrets): twin/deploy/aws-manifest.json
"""
from __future__ import annotations

import hashlib
import json
import secrets
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

REGION = "ap-south-1"
NAME = "ecotrace"
TAG = [{"Key": "Project", "Value": "EcoTrace"}]
INSTANCE_TYPE = "t4g.micro"
PORT = 8765
ROOT = Path(__file__).resolve().parents[2]
MANIFEST = Path(__file__).resolve().parent / "aws-manifest.json"
PARAMS = ["dispatcher-password", "driver-password", "session-key", "origin-secret", "cert-key"]
CACHING_DISABLED = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad"            # AWS managed cache policy
ALL_VIEWER_EXCEPT_HOST = "b689b0a8-53d0-40ab-baf2-68738e2966ac"      # AWS managed origin request policy
BUNDLE = [
    "twin/server.py", "twin/pdfdoc.py", "twin/ops_backup.py", "twin/deploy/instance_setup.sh",
    "twin/pages.css", "twin/index.html", "twin/style.css",
    "twin/config.js", "twin/app.js", "twin/engine.js", "twin/services.js", "twin/view2d.js", "twin/view3d.js",
    "twin/sensitivity.js", "twin/sensitivity-worker.js", "twin/data/anchors.json", "twin/data/buildings.json",
    "poc/dashboard/index.html", "poc/dashboard/style.css", "poc/dashboard/app.js", "poc/dashboard/charts.js",
    "poc/dashboard/sim.js", "poc/dashboard/data.js",
]
SITE_DIR = "twin/site"   # every file in here is bundled (the server allow-lists what it serves)


# ------------------------------------------------------------------ helpers
def aws(*args, region=REGION, parse=True, check=True):
    cmd = ["aws", *args, "--output", "json"] + (["--region", region] if region else [])
    p = subprocess.run(cmd, capture_output=True, text=True)
    if check and p.returncode != 0:
        raise RuntimeError(f"aws {' '.join(args[:2])} failed: {p.stderr.strip()[:800]}")
    if not parse:
        return p
    return json.loads(p.stdout) if p.stdout.strip() else {}


def load():
    return json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}


def save(m):
    MANIFEST.write_text(json.dumps(m, indent=2))


def step(msg):
    print(f"• {msg}", flush=True)


def tagspec(rtype):
    return json.dumps([{"ResourceType": rtype, "Tags": TAG + [{"Key": "Name", "Value": NAME}]}])


# ------------------------------------------------------------------ pieces
def build_bundle() -> Path:
    """Zip the release and stamp it with a version: UTC time + short content hash."""
    out = Path(tempfile.gettempdir()) / "ecotrace-bundle.zip"
    files = list(BUNDLE) + sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / SITE_DIR).rglob("*") if p.is_file())
    h = hashlib.sha256()
    for rel in files:
        src = ROOT / rel
        if not src.exists():
            sys.exit(f"Missing {rel}. Run the pipelines first (see twin/README.md).")
        h.update(rel.encode()); h.update(src.read_bytes())
    version = "1." + time.strftime("%Y%m%d.%H%M", time.gmtime()) + "-" + h.hexdigest()[:7]
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in files:
            data = (ROOT / rel).read_bytes()
            if rel.endswith(".sh"):
                data = data.replace(b"\r\n", b"\n")   # Windows checkouts: keep shell scripts runnable
            z.writestr(rel, data)
        z.writestr("twin/VERSION", version + "\n")
    print(f"  bundle {version}: {len(files)} files, {out.stat().st_size / 1e6:.1f} MB")
    return out


def user_data(bucket: str) -> str:
    return f"""#!/bin/bash
set -euxo pipefail
dnf -y install unzip
tmp=$(mktemp -d)
aws s3 cp "s3://{bucket}/bundle/ecotrace.zip" "$tmp/b.zip" --region {REGION} --only-show-errors
unzip -q -o "$tmp/b.zip" twin/deploy/instance_setup.sh -d "$tmp"
bash "$tmp/twin/deploy/instance_setup.sh" "$tmp/b.zip" {bucket} {REGION} ""
"""


def role_policy(bucket: str, account: str) -> dict:
    return {"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Action": "s3:GetObject", "Resource": f"arn:aws:s3:::{bucket}/bundle/*"},
        {"Effect": "Allow", "Action": ["s3:PutObject", "s3:GetObject"], "Resource": f"arn:aws:s3:::{bucket}/backups/*"},
        {"Effect": "Allow", "Action": "ssm:GetParameter", "Resource": f"arn:aws:ssm:{REGION}:{account}:parameter/{NAME}/*"},
        {"Effect": "Allow", "Action": "kms:Decrypt", "Resource": "*", "Condition": {"StringEquals": {"kms:ViaService": f"ssm.{REGION}.amazonaws.com"}}},
    ]}


def ensure_params():
    for p in PARAMS:
        name = f"/{NAME}/{p}"
        if aws("ssm", "get-parameter", "--name", name, parse=False, check=False).returncode != 0:
            step(f"Creating SecureString parameter {name}")
            aws("ssm", "put-parameter", "--name", name, "--type", "SecureString", "--value", secrets.token_urlsafe(18 if "password" in p else 32),
                "--tags", json.dumps(TAG))


def ensure_backups(bucket: str):
    step("Backups: 35-day lifecycle on backups/, default encryption, versioning")
    aws("s3api", "put-bucket-lifecycle-configuration", "--bucket", bucket, "--lifecycle-configuration", json.dumps({"Rules": [
        {"ID": "expire-backups", "Status": "Enabled", "Filter": {"Prefix": "backups/"}, "Expiration": {"Days": 35}},
        {"ID": "tidy", "Status": "Enabled", "Filter": {"Prefix": ""}, "NoncurrentVersionExpiration": {"NoncurrentDays": 7},
         "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 3}}]}))
    aws("s3api", "put-bucket-encryption", "--bucket", bucket, "--server-side-encryption-configuration",
        json.dumps({"Rules": [{"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}, "BucketKeyEnabled": True}]}))
    aws("s3api", "put-bucket-versioning", "--bucket", bucket, "--versioning-configuration", "Status=Enabled")


def ensure_alarms(instance: str):
    step("CloudWatch alarms: auto-recover on host failure, reboot on instance failure")
    for name, metric, action in ((f"{NAME}-auto-recover", "StatusCheckFailed_System", f"arn:aws:automate:{REGION}:ec2:recover"),
                                 (f"{NAME}-auto-reboot", "StatusCheckFailed_Instance", f"arn:aws:automate:{REGION}:ec2:reboot")):
        aws("cloudwatch", "put-metric-alarm", "--alarm-name", name, "--namespace", "AWS/EC2", "--metric-name", metric,
            "--dimensions", f"Name=InstanceId,Value={instance}", "--statistic", "Maximum", "--period", "60",
            "--evaluation-periods", "3" if "Instance" in metric else "2", "--threshold", "1", "--comparison-operator", "GreaterThanOrEqualToThreshold",
            "--alarm-actions", action, "--tags", json.dumps(TAG))


def ssm_run(instance: str, commands: list, comment: str, timeout_s: int = 600) -> bool:
    cmd = aws("ssm", "send-command", "--instance-ids", instance, "--document-name", "AWS-RunShellScript",
              "--parameters", json.dumps({"commands": commands, "executionTimeout": [str(timeout_s)]}), "--comment", comment)["Command"]["CommandId"]
    for _ in range(timeout_s // 3):
        time.sleep(3)
        inv = aws("ssm", "get-command-invocation", "--command-id", cmd, "--instance-id", instance, check=False)
        if inv.get("Status") in ("Success", "Failed", "Cancelled", "TimedOut"):
            out = (inv.get("StandardOutputContent") or "").strip()
            err = (inv.get("StandardErrorContent") or "").strip()
            print("  result:", inv["Status"])
            if out:
                print("  " + "\n  ".join(out.splitlines()[-25:]))
            if err and inv["Status"] != "Success":
                print("  stderr: " + err[-1500:])
            return inv["Status"] == "Success"
    print("  still running; check later with: aws ssm get-command-invocation")
    return False


# ------------------------------------------------------------------ deploy
def deploy():
    m = load()
    account = aws("sts", "get-caller-identity")["Account"]
    m["account"], m["region"] = account, REGION

    # 1. S3 bucket for the code bundle (private)
    bucket = m.get("bucket") or f"{NAME}-deploy-{account}-{REGION}"
    if aws("s3api", "head-bucket", "--bucket", bucket, parse=False, check=False).returncode != 0:
        step(f"Creating private S3 bucket {bucket}")
        aws("s3api", "create-bucket", "--bucket", bucket, "--create-bucket-configuration", f"LocationConstraint={REGION}")
        aws("s3api", "put-public-access-block", "--bucket", bucket, "--public-access-block-configuration",
            "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true")
        aws("s3api", "put-bucket-tagging", "--bucket", bucket, "--tagging", json.dumps({"TagSet": TAG}))
    m["bucket"] = bucket; save(m)
    step("Uploading code bundle")
    aws("s3", "cp", str(build_bundle()), f"s3://{bucket}/bundle/ecotrace.zip", "--only-show-errors", parse=False)

    # 2. Secrets in SSM Parameter Store
    ensure_params()

    # 3. IAM role + instance profile
    role = f"{NAME}-ec2-role"
    if aws("iam", "get-role", "--role-name", role, region=None, parse=False, check=False).returncode != 0:
        step(f"Creating IAM role {role}")
        trust = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": {"Service": "ec2.amazonaws.com"}, "Action": "sts:AssumeRole"}]}
        aws("iam", "create-role", "--role-name", role, "--assume-role-policy-document", json.dumps(trust), "--tags", json.dumps(TAG), region=None)
        aws("iam", "attach-role-policy", "--role-name", role, "--policy-arn", "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore", region=None)
    inline = role_policy(bucket, account)
    aws("iam", "put-role-policy", "--role-name", role, "--policy-name", f"{NAME}-app", "--policy-document", json.dumps(inline), region=None)
    if aws("iam", "get-instance-profile", "--instance-profile-name", role, region=None, parse=False, check=False).returncode != 0:
        aws("iam", "create-instance-profile", "--instance-profile-name", role, region=None)
        aws("iam", "add-role-to-instance-profile", "--instance-profile-name", role, "--role-name", role, region=None)
        step("Waiting for the instance profile to propagate"); time.sleep(15)
    m["role"] = role; save(m)

    # 4. Network: default VPC, security group open to CloudFront only
    vpc = aws("ec2", "describe-vpcs", "--filters", "Name=is-default,Values=true")["Vpcs"]
    if not vpc:
        sys.exit("No default VPC in this region; create one (aws ec2 create-default-vpc) and re-run.")
    vpc_id = vpc[0]["VpcId"]
    if not m.get("sg"):
        step("Creating security group (port 8765 from CloudFront only)")
        sg = aws("ec2", "create-security-group", "--group-name", f"{NAME}-origin", "--description", "EcoTrace origin: CloudFront only",
                 "--vpc-id", vpc_id, "--tag-specifications", tagspec("security-group"))["GroupId"]
        pl = aws("ec2", "describe-managed-prefix-lists", "--filters", "Name=prefix-list-name,Values=com.amazonaws.global.cloudfront.origin-facing")["PrefixLists"][0]["PrefixListId"]
        aws("ec2", "authorize-security-group-ingress", "--group-id", sg, "--ip-permissions",
            json.dumps([{"IpProtocol": "tcp", "FromPort": PORT, "ToPort": PORT, "PrefixListIds": [{"PrefixListId": pl, "Description": "CloudFront origin-facing"}]}]))
        m["sg"] = sg; save(m)

    # 5. EC2 instance
    if not m.get("instance"):
        ami = aws("ssm", "get-parameter", "--name", "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-arm64")["Parameter"]["Value"]
        step(f"Launching {INSTANCE_TYPE} ({ami})")
        ud = Path(tempfile.gettempdir()) / "ecotrace-userdata.sh"
        ud.write_text(user_data(bucket), newline="\n")
        inst = aws("ec2", "run-instances", "--image-id", ami, "--instance-type", INSTANCE_TYPE, "--security-group-ids", m["sg"],
                   "--iam-instance-profile", f"Name={role}", "--user-data", f"file://{ud}",
                   "--metadata-options", "HttpTokens=required,HttpEndpoint=enabled,HttpPutResponseHopLimit=2",
                   "--block-device-mappings", json.dumps([{"DeviceName": "/dev/xvda", "Ebs": {"VolumeSize": 8, "VolumeType": "gp3", "Encrypted": True, "DeleteOnTermination": True}}]),
                   "--tag-specifications", json.dumps(json.loads(tagspec("instance")) + json.loads(tagspec("volume"))))["Instances"][0]["InstanceId"]
        m["instance"] = inst; save(m)
        aws("ec2", "wait", "instance-running", "--instance-ids", inst, parse=False)

    # 6. Elastic IP (stable origin hostname)
    if not m.get("eip_alloc"):
        step("Allocating Elastic IP")
        eip = aws("ec2", "allocate-address", "--domain", "vpc", "--tag-specifications", tagspec("elastic-ip"))
        m["eip_alloc"], m["eip"] = eip["AllocationId"], eip["PublicIp"]; save(m)
        aws("ec2", "associate-address", "--instance-id", m["instance"], "--allocation-id", m["eip_alloc"])
    origin_host = "ec2-" + m["eip"].replace(".", "-") + f".{REGION}.compute.amazonaws.com"
    m["origin_host"] = origin_host; save(m)

    # 7. CloudFront distribution
    if not m.get("distribution"):
        step("Creating CloudFront distribution (takes several minutes to deploy)")
        secret = aws("ssm", "get-parameter", "--name", f"/{NAME}/origin-secret", "--with-decryption")["Parameter"]["Value"]
        cfg = {
            "CallerReference": f"{NAME}-{int(time.time())}", "Comment": "EcoTrace live twin", "Enabled": True,
            "PriceClass": "PriceClass_200", "HttpVersion": "http2and3", "IsIPV6Enabled": True,
            "Origins": {"Quantity": 1, "Items": [{
                "Id": "ec2-origin", "DomainName": origin_host,
                "CustomHeaders": {"Quantity": 1, "Items": [{"HeaderName": "X-Origin-Verify", "HeaderValue": secret}]},
                "CustomOriginConfig": {"HTTPPort": PORT, "HTTPSPort": 443, "OriginProtocolPolicy": "http-only",
                                       "OriginReadTimeout": 60, "OriginKeepaliveTimeout": 5,
                                       "OriginSslProtocols": {"Quantity": 1, "Items": ["TLSv1.2"]}}}]},
            "DefaultCacheBehavior": {
                "TargetOriginId": "ec2-origin", "ViewerProtocolPolicy": "redirect-to-https", "Compress": True,
                "CachePolicyId": CACHING_DISABLED, "OriginRequestPolicyId": ALL_VIEWER_EXCEPT_HOST,
                "AllowedMethods": {"Quantity": 7, "Items": ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"],
                                   "CachedMethods": {"Quantity": 2, "Items": ["GET", "HEAD"]}}},
        }
        d = aws("cloudfront", "create-distribution-with-tags", "--distribution-config-with-tags",
                json.dumps({"DistributionConfig": cfg, "Tags": {"Items": TAG}}), region=None)["Distribution"]
        m["distribution"], m["cf_domain"] = d["Id"], d["DomainName"]; save(m)
    ensure_backups(bucket)
    ensure_alarms(m["instance"])
    update()   # re-run the installer now that the public URL is known
    status()
    print("\nCloudFront takes ~5–15 minutes to finish deploying. Then open the URLs above.")


def update():
    m = load()
    step("Uploading new bundle")
    aws("s3", "cp", str(build_bundle()), f"s3://{m['bucket']}/bundle/ecotrace.zip", "--only-show-errors", parse=False)
    public = "https://" + m["cf_domain"] if m.get("cf_domain") else ""
    step("Installing on the instance via SSM (backup -> install -> health check -> rollback on failure)")
    ok = ssm_run(m["instance"], [
        "set -euo pipefail", "tmp=$(mktemp -d)",
        f"aws s3 cp s3://{m['bucket']}/bundle/ecotrace.zip $tmp/b.zip --region {REGION} --only-show-errors",
        "unzip -q -o $tmp/b.zip twin/deploy/instance_setup.sh -d $tmp",
        f"bash $tmp/twin/deploy/instance_setup.sh $tmp/b.zip {m['bucket']} {REGION} {public}",
        "rm -rf $tmp"], "EcoTrace update")
    if not ok:
        sys.exit("Update FAILED (the instance rolled back to the previous release if it could). See output above.")


def upgrade():
    """Apply infrastructure changes to an existing deployment, then update the code."""
    m = load()
    account = aws("sts", "get-caller-identity")["Account"]
    ensure_params()
    step("Updating instance role policy (adds backups/ write)")
    aws("iam", "put-role-policy", "--role-name", m["role"], "--policy-name", f"{NAME}-app",
        "--policy-document", json.dumps(role_policy(m["bucket"], account)), region=None)
    ensure_backups(m["bucket"])
    ensure_alarms(m["instance"])
    update()


def backup():
    m = load()
    step("Running an on-demand backup on the instance")
    ssm_run(m["instance"], ["set -a; . /etc/ecotrace.env; set +a", "python3 /opt/ecotrace/app/twin/ops_backup.py --tag manual"], "EcoTrace backup")


def reset_data():
    """Back up to S3, then move the live database into data/archive/ and restart with an empty one."""
    if "--yes" not in sys.argv:
        sys.exit("This archives ALL live bookings and starts empty (staff accounts are re-created from SSM). Re-run with --yes.")
    m = load()
    step("Backing up, then archiving the live database")
    ok = ssm_run(m["instance"], [
        "set -euo pipefail", "set -a; . /etc/ecotrace.env; set +a",
        "python3 /opt/ecotrace/app/twin/ops_backup.py --tag pre-reset",
        "systemctl stop ecotrace.service",
        "ts=$(date -u +%Y%m%d-%H%M%S)", "mkdir -p /opt/ecotrace/data/archive",
        "for f in /opt/ecotrace/data/ecotrace.db /opt/ecotrace/data/ecotrace.db-wal /opt/ecotrace/data/ecotrace.db-shm; do "
        "[ -f $f ] && mv $f /opt/ecotrace/data/archive/$(basename $f).$ts || true; done",
        "chown -R ecotrace:ecotrace /opt/ecotrace/data", "systemctl start ecotrace.service", "sleep 3",
        "curl -fsS -H \"X-Origin-Verify: $ECOTRACE_ORIGIN_SECRET\" http://127.0.0.1:8765/api/public/stats",
        "ls -la /opt/ecotrace/data/archive"], "EcoTrace reset-data")
    if not ok:
        sys.exit("reset-data FAILED; nothing was archived unless the backup succeeded (see output).")


def status():
    m = load()
    if not m:
        return print("Nothing deployed (no manifest).")
    if m.get("distribution"):
        d = aws("cloudfront", "get-distribution", "--id", m["distribution"], region=None)["Distribution"]
        m["cf_status"] = d["Status"]
    print(json.dumps({k: v for k, v in m.items()}, indent=2))
    if m.get("cf_domain"):
        base = "https://" + m["cf_domain"]
        print(f"\nWebsite      : {base}/\nBook         : {base}/book\nVerify       : {base}/verify\nOps console  : {base}/ops\n"
              f"Driver app   : {base}/driver\nDigital twin : {base}/twin/\nSign in      : {base}/login")
        print(f"Staff logins : username 'dispatcher' (admin) / 'driver'; passwords: aws ssm get-parameter --region {REGION} "
              f"--with-decryption --name /{NAME}/dispatcher-password  (and /{NAME}/driver-password)")


def teardown():
    m = load()
    if not m:
        return print("Nothing to delete.")
    if m.get("distribution"):
        did = m["distribution"]
        d = aws("cloudfront", "get-distribution-config", "--id", did, region=None, check=False)
        if d:
            cfg, etag = d["DistributionConfig"], d["ETag"]
            if cfg["Enabled"]:
                step("Disabling CloudFront distribution"); cfg["Enabled"] = False
                etag = aws("cloudfront", "update-distribution", "--id", did, "--if-match", etag, "--distribution-config", json.dumps(cfg), region=None)["ETag"]
            step("Waiting for CloudFront to finish disabling (can take ~15 min)")
            aws("cloudfront", "wait", "distribution-deployed", "--id", did, region=None, parse=False)
            etag = aws("cloudfront", "get-distribution", "--id", did, region=None)["ETag"]
            aws("cloudfront", "delete-distribution", "--id", did, "--if-match", etag, region=None)
        m.pop("distribution"); m.pop("cf_domain", None); save(m)
    aws("cloudwatch", "delete-alarms", "--alarm-names", f"{NAME}-auto-recover", f"{NAME}-auto-reboot", check=False)
    if m.get("instance"):
        step("Terminating instance"); aws("ec2", "terminate-instances", "--instance-ids", m["instance"])
        aws("ec2", "wait", "instance-terminated", "--instance-ids", m["instance"], parse=False); m.pop("instance"); save(m)
    if m.get("eip_alloc"):
        step("Releasing Elastic IP"); aws("ec2", "release-address", "--allocation-id", m["eip_alloc"], check=False)
        m.pop("eip_alloc"); m.pop("eip", None); save(m)
    if m.get("sg"):
        step("Deleting security group"); aws("ec2", "delete-security-group", "--group-id", m["sg"], check=False); m.pop("sg"); save(m)
    if m.get("role"):
        r = m["role"]; step("Deleting IAM role and instance profile")
        aws("iam", "remove-role-from-instance-profile", "--instance-profile-name", r, "--role-name", r, region=None, check=False)
        aws("iam", "delete-instance-profile", "--instance-profile-name", r, region=None, check=False)
        aws("iam", "delete-role-policy", "--role-name", r, "--policy-name", f"{NAME}-app", region=None, check=False)
        aws("iam", "detach-role-policy", "--role-name", r, "--policy-arn", "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore", region=None, check=False)
        aws("iam", "delete-role", "--role-name", r, region=None, check=False); m.pop("role"); save(m)
    step("Deleting SSM parameters")
    aws("ssm", "delete-parameters", "--names", *[f"/{NAME}/{p}" for p in PARAMS], check=False)
    if m.get("bucket"):
        step("Emptying and deleting S3 bucket")
        aws("s3", "rm", f"s3://{m['bucket']}", "--recursive", parse=False, check=False)
        vers = aws("s3api", "list-object-versions", "--bucket", m["bucket"], check=False) or {}
        objs = [{"Key": v["Key"], "VersionId": v["VersionId"]} for k in ("Versions", "DeleteMarkers") for v in vers.get(k) or []]
        for i in range(0, len(objs), 500):   # versioned bucket: delete every version before the bucket
            aws("s3api", "delete-objects", "--bucket", m["bucket"], "--delete", json.dumps({"Objects": objs[i:i + 500]}), check=False)
        aws("s3api", "delete-bucket", "--bucket", m["bucket"], check=False); m.pop("bucket"); save(m)
    MANIFEST.unlink(missing_ok=True)
    print("All EcoTrace resources deleted.")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"deploy": deploy, "upgrade": upgrade, "update": update, "backup": backup, "reset-data": reset_data, "status": status,
     "teardown": teardown}.get(cmd, lambda: sys.exit(__doc__))()

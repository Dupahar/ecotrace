"""Online backup of the EcoTrace SQLite database to S3 (runs on the server; standard library + AWS CLI).

    python3 twin/ops_backup.py [--tag daily|pre-deploy|pre-reset|manual]

Uses SQLite's online backup API (safe while the server is writing), checks the copy's integrity, gzips it and uploads
it to s3://$ECOTRACE_BACKUP_BUCKET/backups/YYYY/MM/ with server-side encryption. Writes the outcome to
$ECOTRACE_DATA_DIR/backup-status.json (shown in the ops console). Exit code 0 = uploaded and verified.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

DATA = Path(os.environ.get("ECOTRACE_DATA_DIR", "/opt/ecotrace/data"))
BUCKET = os.environ.get("ECOTRACE_BACKUP_BUCKET", "")
REGION = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "ap-south-1"


def status(ok: bool, **kw) -> None:
    s = dict(kw, ok=ok, at=time.time())
    tmp = DATA / "backup-status.json.tmp"
    tmp.write_text(json.dumps(s))
    os.chmod(tmp, 0o644)
    tmp.replace(DATA / "backup-status.json")
    print(json.dumps(s))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="daily", choices=["daily", "pre-deploy", "pre-reset", "manual"])
    args = ap.parse_args()
    db = DATA / "ecotrace.db"
    if not db.exists():
        print("no database yet; nothing to back up")
        return 0
    if not BUCKET:
        status(False, tag=args.tag, error="ECOTRACE_BACKUP_BUCKET not set")
        return 2
    work = Path(tempfile.mkdtemp(prefix="ecotrace-backup-"))
    try:
        copy = work / "ecotrace.db"
        src, dst = sqlite3.connect(db, timeout=30), sqlite3.connect(copy)
        with dst:
            src.backup(dst)
        src.close()
        check = dst.execute("PRAGMA integrity_check").fetchone()[0]
        counts = {t: dst.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("bookings", "events")
                  if dst.execute("SELECT 1 FROM sqlite_master WHERE name=?", (t,)).fetchone()}
        dst.close()
        if check != "ok":
            status(False, tag=args.tag, error=f"integrity_check: {check}")
            return 3
        gz = work / "ecotrace.db.gz"
        with open(copy, "rb") as f, gzip.open(gz, "wb", 9) as g:
            shutil.copyfileobj(f, g)
        stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
        key = f"backups/{time.strftime('%Y/%m', time.gmtime())}/ecotrace-{stamp}-{args.tag}.db.gz"
        p = subprocess.run(["aws", "s3", "cp", str(gz), f"s3://{BUCKET}/{key}", "--sse", "AES256", "--only-show-errors", "--region", REGION],
                           capture_output=True, text=True)
        if p.returncode != 0:
            status(False, tag=args.tag, error=p.stderr.strip()[-300:])
            return 4
        h = subprocess.run(["aws", "s3api", "head-object", "--bucket", BUCKET, "--key", key, "--region", REGION, "--output", "json"],
                           capture_output=True, text=True)
        size = json.loads(h.stdout).get("ContentLength") if h.returncode == 0 else None
        if size != gz.stat().st_size:
            status(False, tag=args.tag, key=key, error="uploaded object could not be verified")
            return 5
        status(True, tag=args.tag, key=key, bytes=size, rows=counts)
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())

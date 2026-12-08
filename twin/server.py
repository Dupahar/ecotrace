"""EcoTrace server v1: public website, booking + live tracking, driver app, ops console, digital twin.
Standard library only (Python 3.9+), SQLite storage, server-sent events for live updates.

Local development (this computer only, no passwords, you are 'admin'):
    python twin/server.py
Public deployment (staff accounts required):
    ECOTRACE_DISPATCHER_PASSWORD=... ECOTRACE_DRIVER_PASSWORD=... python twin/server.py --host 0.0.0.0
    On first start these create the staff accounts 'dispatcher' (role admin) and 'driver' (role driver).
    Admins add more accounts in the ops console (Team tab). Reset a password from the shell:
        python twin/server.py --set-password <username>      (reads the new password from stdin)

Roles (each includes the ones below it)
    admin       ops console incl. team management and 'delete all'
    dispatcher  ops console, digital twin, survey dashboard, manifests, analytics, CSV export
    driver      driver app: claim / collect / record weight and data wipe; share GPS
    public      website, booking, own-booking tracking (private token), certificate download, certificate verification

Environment
    ECOTRACE_DISPATCHER_PASSWORD, ECOTRACE_DRIVER_PASSWORD   bootstrap staff accounts (required unless bound to 127.0.0.1)
    ECOTRACE_CERT_KEY          HMAC key that signs certificate numbers (falls back to the session key)
    ECOTRACE_SESSION_KEY       legacy; only used as the certificate-key fallback
    ECOTRACE_ORIGIN_SECRET     if set, every request must carry header X-Origin-Verify with this value (CloudFront)
    ECOTRACE_SECURE_COOKIE=1   mark cookies Secure (served over https)
    ECOTRACE_PUBLIC_URL        public base URL printed on certificates (e.g. https://xxxx.cloudfront.net)
    ECOTRACE_DATA_DIR          where ecotrace.db lives (default twin/data)
    LISTEN_FDS / LISTEN_PID    systemd socket activation (zero-downtime restarts); used automatically when present
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import hmac
import html
import io
import json
import math
import mimetypes
import os
import queue
import re
import secrets
import signal
import socket
import sqlite3
import sys
import threading
import time
import urllib.parse
from collections import defaultdict, deque
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pdfdoc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("ECOTRACE_DATA_DIR", ROOT / "twin" / "data"))
DB_PATH = DATA_DIR / "ecotrace.db"
VERSION = (ROOT / "twin" / "VERSION").read_text().strip() if (ROOT / "twin" / "VERSION").exists() else "dev"
STARTED = time.time()
IST = timezone(timedelta(hours=5, minutes=30))
MAX_BODY = 16_384

DEVICE_TYPES = [
    "Mobile phones", "Laptops / Computers", "Tablets", "Televisions", "Refrigerators / Washing machines",
    "Chargers / Earphones / Cables", "Batteries / Power banks", "Other electronic appliances",
]
STATUSES = ("pending", "assigned", "collected", "handed_over", "cancelled")
OPEN = ("pending", "assigned")
DONE = ("collected", "handed_over")
SLOTS = {"any", "morning", "afternoon", "evening"}
WIPE_METHODS = {
    "factory-reset": "Factory reset with encryption-key erase",
    "software-overwrite": "Software overwrite of storage",
    "physical-destruction": "Storage physically destroyed",
}
ROLE_RANK = {"public": 0, "driver": 1, "dispatcher": 2, "admin": 3}
STAFF_ROLES = ("driver", "dispatcher", "admin")
SESSION_DAYS = 7
# Live ETA shown to residents: straight-line distance x road factor at an average urban speed. ASSUMPTIONS, labelled "approx." in the UI.
ROAD_FACTOR, AVG_KMH = 1.4, 18.0

# ------------------------------------------------------------------ static files
SITE = "twin/site/"
PAGES = {   # clean URL -> (file, minimum role)
    "/": (SITE + "index.html", "public"), "/book": (SITE + "book.html", "public"), "/verify": (SITE + "verify.html", "public"),
    "/privacy": (SITE + "privacy.html", "public"), "/driver": (SITE + "driver.html", "driver"), "/ops": (SITE + "ops.html", "dispatcher"),
}
GATED_ASSETS = {"/site/driver.js": "driver", "/site/ops.js": "dispatcher", "/site/charts.js": "dispatcher"}
LEGACY = {   # digital twin + survey dashboard (dispatcher) and their public data file
    "/twin/data/anchors.json": "public", "/twin/pages.css": "public",
    "/twin/index.html": "dispatcher", "/twin/style.css": "dispatcher", "/twin/config.js": "dispatcher",
    "/twin/app.js": "dispatcher", "/twin/engine.js": "dispatcher", "/twin/services.js": "dispatcher",
    "/twin/view2d.js": "dispatcher", "/twin/view3d.js": "dispatcher", "/twin/sensitivity.js": "dispatcher",
    "/twin/sensitivity-worker.js": "dispatcher", "/twin/data/buildings.json": "dispatcher",
    "/poc/dashboard/index.html": "dispatcher", "/poc/dashboard/style.css": "dispatcher", "/poc/dashboard/app.js": "dispatcher",
    "/poc/dashboard/charts.js": "dispatcher", "/poc/dashboard/sim.js": "dispatcher", "/poc/dashboard/data.js": "dispatcher",
}
REDIRECTS = {"/twin": "/twin/index.html", "/twin/": "/twin/index.html", "/poc/": "/poc/dashboard/index.html",
             "/poc/dashboard/": "/poc/dashboard/index.html", "/twin/book.html": "/book", "/twin/driver.html": "/driver",
             "/book.html": "/book", "/index.html": "/"}
ASSET_EXT = {".css", ".js", ".svg", ".png", ".ico", ".webmanifest", ".json", ".txt"}

CSP_SITE = ("default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "img-src 'self' data: blob: https://*.cartocdn.com; connect-src 'self' https://*.cartocdn.com; worker-src blob:; child-src blob:; "
            "font-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'")
CSP_LEGACY = ("default-src 'self' https: data: blob:; script-src 'self' https: 'unsafe-inline' 'unsafe-eval' blob:; "
              "style-src 'self' https: 'unsafe-inline'; worker-src 'self' blob:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'")
TEXT_TYPES = ("text/", "application/javascript", "application/json", "image/svg+xml", "application/manifest+json")
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/manifest+json", ".webmanifest")


def static_route(path: str):
    """-> (file relative to ROOT, role, csp) or None. Only allow-listed files are ever served."""
    if path in PAGES:
        f, role = PAGES[path]
        return f, role, CSP_SITE
    if path.startswith("/site/") and "/." not in path and ".." not in path:
        rel = SITE + path[len("/site/"):]
        if Path(rel).suffix in ASSET_EXT and (ROOT / rel).is_file():
            return rel, GATED_ASSETS.get(path, "public"), CSP_SITE
        return None
    if path in LEGACY:
        return path.lstrip("/"), LEGACY[path], CSP_LEGACY
    return None


_file_cache: dict = {}
_file_lock = threading.Lock()


def load_file(rel: str):
    """(raw bytes, gzip bytes or None, etag, content type), cached per mtime."""
    p = ROOT / rel
    mtime = p.stat().st_mtime_ns
    with _file_lock:
        hit = _file_cache.get(rel)
        if hit and hit[0] == mtime:
            return hit[1]
    raw = p.read_bytes()
    ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
    if ctype.startswith("text/"):
        ctype += "; charset=utf-8"
    gz = gzip.compress(raw, 6) if len(raw) > 1024 and ctype.startswith(TEXT_TYPES) else None
    etag = '"' + hashlib.sha256(raw).hexdigest()[:20] + '"'
    val = (raw, gz, etag, ctype)
    with _file_lock:
        _file_cache[rel] = (mtime, val)
    return val


# ------------------------------------------------------------------ config + state
CONFIG = {
    "dispatcher_pw": os.environ.get("ECOTRACE_DISPATCHER_PASSWORD", ""),
    "driver_pw": os.environ.get("ECOTRACE_DRIVER_PASSWORD", ""),
    "cert_key": (os.environ.get("ECOTRACE_CERT_KEY") or os.environ.get("ECOTRACE_SESSION_KEY") or "dev-cert-key").encode(),
    "origin_secret": os.environ.get("ECOTRACE_ORIGIN_SECRET", ""),
    "secure_cookie": os.environ.get("ECOTRACE_SECURE_COOKIE") == "1",
    "public_url": os.environ.get("ECOTRACE_PUBLIC_URL", "").rstrip("/"),
    "auth": True,
}
_db_lock = threading.Lock()
_subscribers: dict = {}
_sub_lock = threading.Lock()
_rate: dict = defaultdict(deque)
_rate_lock = threading.Lock()
_anchors: list = []


# ------------------------------------------------------------------ storage
def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def tx():
    """Serialised transaction that always closes its connection."""
    with _db_lock:
        conn = db()
        try:
            with conn:
                yield conn
        finally:
            conn.close()


MIGRATIONS = [
    # 1: original schema (v0.3)
    """CREATE TABLE IF NOT EXISTS bookings (
        id TEXT PRIMARY KEY, created_at REAL NOT NULL, updated_at REAL NOT NULL,
        lat REAL NOT NULL, lon REAL NOT NULL, devices TEXT NOT NULL, data_deletion INTEGER NOT NULL,
        slot TEXT NOT NULL, note TEXT NOT NULL, status TEXT NOT NULL, van INTEGER, eta_min REAL, assigned_by TEXT, token TEXT);
       CREATE TABLE IF NOT EXISTS vans (van INTEGER PRIMARY KEY, lat REAL NOT NULL, lon REAL NOT NULL, heading REAL, speed REAL, updated_at REAL NOT NULL);
       CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, at REAL NOT NULL, kind TEXT NOT NULL, payload TEXT NOT NULL);""",
    # 2: v1 commercial: lifecycle fields, staff accounts, sessions, manifests, audit actor
    """ALTER TABLE bookings ADD COLUMN area TEXT;
       ALTER TABLE bookings ADD COLUMN assigned_at REAL;
       ALTER TABLE bookings ADD COLUMN collected_at REAL;
       ALTER TABLE bookings ADD COLUMN collected_by TEXT;
       ALTER TABLE bookings ADD COLUMN weight_kg REAL;
       ALTER TABLE bookings ADD COLUMN wipe_status TEXT;
       ALTER TABLE bookings ADD COLUMN wipe_method TEXT;
       ALTER TABLE bookings ADD COLUMN wipe_at REAL;
       ALTER TABLE bookings ADD COLUMN wipe_by TEXT;
       ALTER TABLE bookings ADD COLUMN cancel_reason TEXT;
       ALTER TABLE bookings ADD COLUMN manifest_id TEXT;
       ALTER TABLE bookings ADD COLUMN cert_no TEXT;
       ALTER TABLE events ADD COLUMN actor TEXT;
       UPDATE bookings SET wipe_status = CASE WHEN data_deletion=1 THEN 'pending' ELSE 'not_requested' END WHERE wipe_status IS NULL;
       CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, role TEXT NOT NULL,
           pw_hash TEXT NOT NULL, created_at REAL NOT NULL, disabled INTEGER NOT NULL DEFAULT 0, last_login REAL);
       CREATE TABLE sessions (token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
           created_at REAL NOT NULL, expires_at REAL NOT NULL);
       CREATE TABLE manifests (id TEXT PRIMARY KEY, created_at REAL NOT NULL, created_by TEXT NOT NULL, recycler TEXT NOT NULL,
           recycler_reg TEXT NOT NULL, vehicle TEXT NOT NULL, note TEXT NOT NULL, booking_count INTEGER NOT NULL, total_kg REAL NOT NULL);
       CREATE INDEX IF NOT EXISTS ix_bookings_status ON bookings(status);
       CREATE INDEX IF NOT EXISTS ix_bookings_created ON bookings(created_at);
       CREATE UNIQUE INDEX IF NOT EXISTS ix_bookings_cert ON bookings(cert_no);
       CREATE INDEX IF NOT EXISTS ix_events_at ON events(at);""",
]


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with tx() as c:
        c.execute("PRAGMA journal_mode=WAL")
        version = c.execute("PRAGMA user_version").fetchone()[0]
        if version == 0 and c.execute("SELECT name FROM sqlite_master WHERE name='bookings'").fetchone():
            cols = {r[1] for r in c.execute("PRAGMA table_info(bookings)")}   # v0.3 databases had no user_version
            for col in ("assigned_by", "token"):
                if col not in cols:
                    c.execute(f"ALTER TABLE bookings ADD COLUMN {col} TEXT")
            version = 1
        for i, script in enumerate(MIGRATIONS[version:], start=version + 1):
            for stmt in [s.strip() for s in script.split(";") if s.strip()]:
                c.execute(stmt)
            c.execute(f"PRAGMA user_version={i}")
        c.execute("DELETE FROM sessions WHERE expires_at < ?", (time.time(),))
        if CONFIG["auth"]:
            for username, role, pw in (("dispatcher", "admin", CONFIG["dispatcher_pw"]), ("driver", "driver", CONFIG["driver_pw"])):
                if pw and not c.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
                    c.execute("INSERT INTO users (username, role, pw_hash, created_at) VALUES (?,?,?,?)", (username, role, hash_pw(pw), time.time()))
    load_anchors()


def load_anchors() -> None:
    global _anchors
    try:
        _anchors = json.loads((ROOT / "twin" / "data" / "anchors.json").read_text(encoding="utf-8"))["anchors"]
    except (OSError, ValueError, KeyError):
        _anchors = []


def km(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(a))


def area_for(lat, lon) -> str:
    """Nearest survey PIN-code centroid within 4 km, else 'Other'. Approximate: PIN centroids, not PIN boundaries."""
    best = min(_anchors, key=lambda a: km(lat, lon, a["lat"], a["lon"]), default=None)
    return f"PIN {best['pin']}" if best and km(lat, lon, best["lat"], best["lon"]) <= 4 else "Other"


def iso_ist(t) -> str:
    return datetime.fromtimestamp(t, IST).strftime("%d %b %Y, %H:%M IST") if t else ""


def booking_dict(r: sqlite3.Row) -> dict:
    return {"id": r["id"], "createdAt": r["created_at"], "updatedAt": r["updated_at"], "lat": r["lat"], "lon": r["lon"],
            "devices": json.loads(r["devices"]), "dataDeletion": bool(r["data_deletion"]), "slot": r["slot"], "note": r["note"],
            "status": r["status"], "van": r["van"], "etaMin": r["eta_min"], "assignedBy": r["assigned_by"], "area": r["area"],
            "assignedAt": r["assigned_at"], "collectedAt": r["collected_at"], "collectedBy": r["collected_by"], "weightKg": r["weight_kg"],
            "wipeStatus": r["wipe_status"], "wipeMethod": r["wipe_method"], "wipeAt": r["wipe_at"], "cancelReason": r["cancel_reason"],
            "manifestId": r["manifest_id"], "certNo": r["cert_no"]}


PUBLIC_FIELDS = ("id", "createdAt", "updatedAt", "devices", "dataDeletion", "slot", "status", "van", "collectedAt", "weightKg",
                 "wipeStatus", "wipeMethod", "wipeAt", "certNo")


def public_view(b: dict) -> dict:
    """What a resident may see about their own booking: no location, no note, no staff names, no other bookings."""
    return {k: b.get(k) for k in PUBLIC_FIELDS}


def log_event(c: sqlite3.Connection, kind: str, payload: dict, actor: str = "") -> None:
    c.execute("INSERT INTO events(at, kind, payload, actor) VALUES (?,?,?,?)", (time.time(), kind, json.dumps(payload), actor))


def van_for_resident(van: int | None, b: dict) -> dict | None:
    """Live position + approximate ETA of the van assigned to this booking (only while it is on the way)."""
    if not van or b.get("status") != "assigned":
        return None
    with tx() as c:
        v = c.execute("SELECT * FROM vans WHERE van=?", (van,)).fetchone()
    if not v or time.time() - v["updated_at"] > 15 * 60:
        return None
    d = km(v["lat"], v["lon"], b["lat"], b["lon"]) * ROAD_FACTOR
    return {"lat": v["lat"], "lon": v["lon"], "updatedAt": v["updated_at"], "km": round(d, 1), "etaMin": max(2, round(d / AVG_KMH * 60))}


def broadcast(kind: str, payload: dict) -> None:
    """Staff streams get everything; a resident stream only gets its own booking (public fields) and its own van."""
    full = f"event: {kind}\ndata: {json.dumps(payload)}\n\n".encode()
    with _sub_lock:
        subs = list(_subscribers.items())
    for q, sub in subs:
        msg = full
        if sub["role"] == "public":
            if kind == "booking" and payload.get("id") == sub["booking"]:
                sub["van"] = payload.get("van") if payload.get("status") == "assigned" else None
                sub["lat"], sub["lon"] = payload["lat"], payload["lon"]
                msg = f"event: booking\ndata: {json.dumps(public_view(payload))}\n\n".encode()
            elif kind == "van" and sub.get("van") and payload.get("van") == sub["van"]:
                d = km(payload["lat"], payload["lon"], sub["lat"], sub["lon"]) * ROAD_FACTOR
                pos = {"lat": payload["lat"], "lon": payload["lon"], "updatedAt": payload["updated_at"], "km": round(d, 1),
                       "etaMin": max(2, round(d / AVG_KMH * 60))}
                msg = f"event: van\ndata: {json.dumps(pos)}\n\n".encode()
            elif kind == "reset":
                msg = b"event: reset\ndata: {}\n\n"
            else:
                continue
        try:
            q.put_nowait(msg)
        except queue.Full:
            pass


# ------------------------------------------------------------------ auth
def hash_pw(pw: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(pw.encode(), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)
    return f"scrypt$16384$8$1${salt.hex()}${dk.hex()}"


def check_pw(pw: str, stored: str) -> bool:
    try:
        algo, n, r, p, salt, dk = stored.split("$")
        got = hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), dklen=len(dk) // 2)
        return algo == "scrypt" and hmac.compare_digest(got.hex(), dk)
    except (ValueError, TypeError):
        return False


_DUMMY_HASH = None


def authenticate(username: str, pw: str):
    global _DUMMY_HASH
    with tx() as c:
        u = c.execute("SELECT * FROM users WHERE username=? AND disabled=0", (username.strip().lower(),)).fetchone()
    if not u:
        _DUMMY_HASH = _DUMMY_HASH or hash_pw("timing-equaliser")
        check_pw(pw, _DUMMY_HASH)      # same work as a real check, so response time does not reveal valid usernames
        return None
    return u if check_pw(pw, u["pw_hash"]) else None


def new_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    now = time.time()
    with tx() as c:
        c.execute("INSERT INTO sessions VALUES (?,?,?,?)", (hashlib.sha256(token.encode()).hexdigest(), user_id, now, now + SESSION_DAYS * 86400))
        c.execute("UPDATE users SET last_login=? WHERE id=?", (now, user_id))
    return token


def session_user(token: str):
    if not token or len(token) > 100:
        return None
    with tx() as c:
        return c.execute("SELECT u.id, u.username, u.role FROM sessions s JOIN users u ON u.id = s.user_id "
                         "WHERE s.token_hash=? AND s.expires_at>? AND u.disabled=0",
                         (hashlib.sha256(token.encode()).hexdigest(), time.time())).fetchone()


def rate_ok(key: str, limit: int, window_s: float) -> bool:
    now = time.time()
    with _rate_lock:
        dq = _rate[key]
        while dq and dq[0] < now - window_s:
            dq.popleft()
        if len(dq) >= limit:
            return False
        dq.append(now)
        return True


# ------------------------------------------------------------------ certificates
def cert_sig(bid: str, collected_at: float) -> str:
    return hmac.new(CONFIG["cert_key"], f"{bid}|{collected_at:.3f}".encode(), hashlib.sha256).hexdigest()[:8].upper()


def make_cert_no(bid: str, collected_at: float) -> str:
    return f"ET-{bid[1:]}-{cert_sig(bid, collected_at)}"


def certificate_pdf(b: dict, manifest: sqlite3.Row | None) -> bytes:
    INK, CORAL, LIME, MUTED, PAPER = "#1E1B3A", "#F2603C", "#C8F169", "#6B6880", "#FBF6EC"
    doc = pdfdoc.PDF(title=f"EcoTrace collection record {b['certNo']}")
    W = doc.w
    doc.rect(0, 0, W, 130, fill=INK)
    doc.text(40, 58, "EcoTrace", 30, True, "#FBF6EC")
    doc.text(40, 84, "Doorstep e-waste collection  |  Jammu", 11, False, "#C8C6D6")
    doc.rect(W - 230, 40, 190, 50, fill=LIME)
    doc.text(W - 220, 60, "RECORD NO.", 8, True, INK)
    doc.text(W - 220, 80, b["certNo"], 13, True, INK)
    doc.text(40, 175, "Collection & data-wipe record", 22, True, INK)
    doc.text(40, 196, "Issued automatically by EcoTrace when our crew recorded the collection below.", 10, False, MUTED)
    y = 230
    rows = [("Booking", b["id"]), ("Collected on", iso_ist(b["collectedAt"])),
            ("Weight recorded", f"{b['weightKg']:.1f} kg" if b.get("weightKg") is not None else "not recorded")]
    for k, v in rows:
        doc.text(40, y, k, 10, False, MUTED); doc.text(200, y, v, 11, True, INK); y += 20
    y += 12
    doc.rect(40, y, W - 80, 24, fill=PAPER)
    doc.text(52, y + 16, "Items handed over", 10, True, INK); doc.text(W - 52, y + 16, "Count", 10, True, INK, align="right")
    y += 24
    total = 0
    for k, n in b["devices"].items():
        doc.line(40, y, W - 40, y, "#E4E1D8", 0.7)
        doc.text(52, y + 16, k, 10.5); doc.text(W - 52, y + 16, str(n), 10.5, True, align="right"); y += 24; total += n
    doc.line(40, y, W - 40, y, INK, 1.2)
    doc.text(52, y + 17, "Total devices", 10.5, True); doc.text(W - 52, y + 17, str(total), 10.5, True, align="right")
    y += 48
    doc.text(40, y, "Data wipe", 14, True, INK); y += 20
    if not b["dataDeletion"]:
        y = doc.wrap(40, y, "Not requested for this booking.", W - 80, 10.5)
    elif b.get("wipeStatus") == "done":
        y = doc.wrap(40, y, f"Completed on {iso_ist(b['wipeAt'])}. Method recorded by our crew: {WIPE_METHODS.get(b['wipeMethod'], b['wipeMethod'])}.",
                     W - 80, 10.5)
    else:
        y = doc.wrap(40, y, "Requested and pending. Download this record again after the wipe is done; it will show the date and method.", W - 80, 10.5)
    y += 14
    doc.text(40, y, "Recycler hand-over", 14, True, INK); y += 20
    if manifest:
        reg = f" (registration: {manifest['recycler_reg']})" if manifest["recycler_reg"] else ""
        y = doc.wrap(40, y, f"Handed over to {manifest['recycler']}{reg} on {iso_ist(manifest['created_at'])}, batch {manifest['id']}.", W - 80, 10.5)
    else:
        y = doc.wrap(40, y, "Not yet handed over. Collected items are consolidated and handed to a registered recycler in batches; "
                            "the batch will appear here once it is handed over.", W - 80, 10.5)
    y += 22
    doc.rect(40, y, W - 80, 66, stroke=INK, lw=1)
    doc.text(52, y + 22, "Verify this record", 11, True, INK)
    url = (CONFIG["public_url"] or "") + "/verify?c=" + b["certNo"]
    doc.text(52, y + 40, url if CONFIG["public_url"] else f"Open /verify on the EcoTrace website and enter {b['certNo']}", 10, False, CORAL)
    doc.text(52, y + 56, "The record number is signed; edited or invented numbers fail verification.", 8.5, False, MUTED)
    doc.wrap(40, 800, "EcoTrace pilot service. This is EcoTrace's own record of the collection; it is not a government-issued certificate. "
                      "It contains no personal details: EcoTrace does not collect names or phone numbers for bookings.", W - 80, 8, False, MUTED)
    return doc.render()


def manifest_pdf(m: sqlite3.Row, bookings: list) -> bytes:
    INK, MUTED, PAPER = "#1E1B3A", "#6B6880", "#FBF6EC"
    doc = pdfdoc.PDF(title=f"EcoTrace hand-over manifest {m['id']}")
    W = doc.w
    doc.rect(0, 0, W, 90, fill=INK)
    doc.text(40, 50, "EcoTrace  |  Recycler hand-over manifest", 18, True, "#FBF6EC")
    doc.text(40, 72, f"Batch {m['id']}  |  {iso_ist(m['created_at'])}", 10, False, "#C8C6D6")
    y = 120
    for k, v in (("Recycler", m["recycler"]), ("Registration no.", m["recycler_reg"] or "-"), ("Vehicle", m["vehicle"] or "-"),
                 ("Prepared by", m["created_by"]), ("Bookings", str(m["booking_count"])), ("Total weight recorded", f"{m['total_kg']:.1f} kg")):
        doc.text(40, y, k, 10, False, MUTED); doc.text(190, y, v, 10.5, True); y += 18
    if m["note"]:
        y = doc.wrap(40, y + 4, "Note: " + m["note"], W - 80, 9.5, False, MUTED)
    y += 14
    cats: dict = defaultdict(int)
    for b in bookings:
        for k, n in b["devices"].items():
            cats[k] += n
    doc.rect(40, y, W - 80, 22, fill=PAPER); doc.text(50, y + 15, "Category totals", 10, True); doc.text(W - 50, y + 15, "Devices", 10, True, align="right")
    y += 22
    for k in DEVICE_TYPES:
        if cats.get(k):
            doc.text(50, y + 15, k, 10); doc.text(W - 50, y + 15, str(cats[k]), 10, True, align="right"); doc.line(40, y + 22, W - 40, y + 22, "#E4E1D8", .6); y += 22
    y += 18
    cols = [(40, "Booking"), (110, "Record no."), (230, "Collected"), (360, "Devices"), (420, "Kg"), (470, "Wipe")]
    doc.rect(40, y, W - 80, 20, fill=PAPER)
    for x, h in cols:
        doc.text(x + 6, y + 14, h, 9, True)
    y += 20
    for b in bookings:
        if y > 740:
            doc.page(); y = 50
        vals = [b["id"], b["certNo"] or "-", iso_ist(b["collectedAt"])[:11], str(sum(b["devices"].values())),
                f"{b['weightKg']:.1f}" if b.get("weightKg") is not None else "-",
                {"done": "done", "pending": "PENDING", "not_requested": "n/a"}.get(b.get("wipeStatus") or "", "-")]
        for (x, _), v in zip(cols, vals):
            doc.text(x + 6, y + 14, v, 9)
        doc.line(40, y + 20, W - 40, y + 20, "#E4E1D8", .5); y += 20
    y = max(y + 40, 700) if y < 700 else y + 40
    if y > 790:
        doc.page(); y = 80
    doc.line(40, y, 250, y); doc.line(320, y, W - 40, y)
    doc.text(40, y + 14, "Handed over by (EcoTrace)  -  name, signature, date", 8.5, False, MUTED)
    doc.text(320, y + 14, "Received by (recycler)  -  name, signature, stamp", 8.5, False, MUTED)
    return doc.render()


# ------------------------------------------------------------------ validation
class BadRequest(Exception):
    pass


class Conflict(Exception):
    pass


def num(v, lo, hi, name):
    if not isinstance(v, (int, float)) or isinstance(v, bool) or not (lo <= v <= hi) or v != v:
        raise BadRequest(f"{name} must be a number between {lo} and {hi}")
    return float(v)


def text_field(v, name, max_len, required=False):
    if v is None:
        v = ""
    if not isinstance(v, str):
        raise BadRequest(f"{name} must be text")
    v = " ".join(v.split())[:max_len]
    if required and len(v) < 2:
        raise BadRequest(f"{name} is required")
    return v


def parse_booking(body: dict) -> dict:
    lat = num(body.get("lat"), -90, 90, "lat")
    lon = num(body.get("lon"), -180, 180, "lon")
    devices = body.get("devices")
    if not isinstance(devices, dict) or not devices:
        raise BadRequest("devices must be an object like {\"Mobile phones\": 2}")
    clean = {}
    for k, v in devices.items():
        if k not in DEVICE_TYPES:
            raise BadRequest(f"unknown device type: {k}")
        n = int(num(v, 0, 50, f"count for {k}"))
        if n:
            clean[k] = n
    if not clean:
        raise BadRequest("choose at least one device")
    slot = body.get("slot", "any")
    if slot not in SLOTS:
        raise BadRequest("slot must be one of " + ", ".join(sorted(SLOTS)))
    return {"lat": lat, "lon": lon, "devices": clean, "dataDeletion": bool(body.get("dataDeletion")), "slot": slot,
            "note": text_field(body.get("note", ""), "note", 200)}


def csv_cell(v) -> str:
    """Neutralise spreadsheet formula injection in user-supplied text."""
    s = "" if v is None else str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


# ------------------------------------------------------------------ analytics
def analytics() -> dict:
    with tx() as c:
        rows = [booking_dict(r) for r in c.execute("SELECT * FROM bookings")]
    now = time.time()
    done = [b for b in rows if b["status"] in DONE]
    hours = sorted((b["collectedAt"] - b["createdAt"]) / 3600 for b in done if b["collectedAt"])
    median = None
    if hours:
        mid = len(hours) // 2
        median = hours[mid] if len(hours) % 2 else (hours[mid - 1] + hours[mid]) / 2
    days = [(datetime.now(IST) - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(29, -1, -1)]
    booked, collected = defaultdict(int), defaultdict(int)
    for b in rows:
        booked[datetime.fromtimestamp(b["createdAt"], IST).strftime("%Y-%m-%d")] += 1
        if b["collectedAt"]:
            collected[datetime.fromtimestamp(b["collectedAt"], IST).strftime("%Y-%m-%d")] += 1
    cats: dict = defaultdict(int)
    for b in done:
        for k, n in b["devices"].items():
            cats[k] += n
    areas: dict = defaultdict(lambda: {"bookings": 0, "collected": 0})
    for b in rows:
        a = areas[b["area"] or "Other"]
        a["bookings"] += 1
        a["collected"] += b["status"] in DONE
    vans: dict = defaultdict(lambda: {"collected": 0, "kg": 0.0})
    for b in done:
        if b["van"]:
            vans[b["van"]]["collected"] += 1
            vans[b["van"]]["kg"] += b["weightKg"] or 0
    closed = sum(1 for b in rows if b["status"] in DONE + ("cancelled",))
    return {
        "generatedAt": now,
        "totals": {
            "bookings": len(rows), "open": sum(b["status"] in OPEN for b in rows), "pending": sum(b["status"] == "pending" for b in rows),
            "collected": len(done), "handedOver": sum(b["status"] == "handed_over" for b in rows),
            "cancelled": sum(b["status"] == "cancelled" for b in rows),
            "devicesCollected": sum(sum(b["devices"].values()) for b in done),
            "kgCollected": round(sum(b["weightKg"] or 0 for b in done), 1),
            "kgMissing": sum(1 for b in done if b["weightKg"] is None),
            "wipeRequested": sum(b["dataDeletion"] for b in rows), "wipeDone": sum(b["wipeStatus"] == "done" for b in rows),
            "wipePending": sum(b["wipeStatus"] == "pending" and b["status"] in DONE for b in rows),
            "completionRate": (len(done) / closed) if closed else None, "medianHoursToCollect": median,
            "awaitingHandover": sum(b["status"] == "collected" for b in rows),
        },
        "byDay": [{"date": d, "booked": booked[d], "collected": collected[d]} for d in days],
        "byCategory": [{"category": k, "devices": cats[k]} for k in DEVICE_TYPES if cats.get(k)],
        "byArea": sorted(({"area": k, **v} for k, v in areas.items()), key=lambda x: -x["bookings"]),
        "bySlot": {s: sum(b["slot"] == s for b in rows) for s in sorted(SLOTS)},
        "vans": [{"van": k, "collected": v["collected"], "kg": round(v["kg"], 1)} for k, v in sorted(vans.items())],
    }


def public_stats() -> dict:
    with tx() as c:
        r = c.execute("SELECT COUNT(*) n, COALESCE(SUM(weight_kg),0) kg, MIN(created_at) first FROM bookings WHERE status IN ('collected','handed_over')").fetchone()
        devs = sum(sum(json.loads(x[0]).values()) for x in c.execute("SELECT devices FROM bookings WHERE status IN ('collected','handed_over')"))
        wiped = c.execute("SELECT COUNT(*) FROM bookings WHERE wipe_status='done'").fetchone()[0]
    return {"pickupsCompleted": r["n"], "devicesCollected": devs, "kgCollected": round(r["kg"], 1), "wipesDone": wiped,
            "since": r["first"]}


def backup_status() -> dict | None:
    try:
        return json.loads((DATA_DIR / "backup-status.json").read_text())
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------ pages rendered by the server
LOGIN_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>EcoTrace · Staff sign-in</title><link rel="icon" href="/site/favicon.svg"><link rel="stylesheet" href="/site/site.css"></head>
<body class="auth"><main class="auth-card"><a class="brand" href="/"><span class="logo-dot"></span>EcoTrace</a>
<h1>Staff sign-in</h1><p class="muted">Drivers, dispatchers and admins. Residents don't need an account: <a href="/book">book a pickup</a>.</p>
<form method="post" action="/login"><input type="hidden" name="next" value="{next}">
<label class="field">Username <input name="username" autocomplete="username" autocapitalize="none" spellcheck="false" required autofocus></label>
<label class="field">Password <input type="password" name="password" autocomplete="current-password" required></label>
<p class="err" role="alert">{error}</p><button class="btn primary wide" type="submit">Sign in</button></form></main></body></html>"""


FORBIDDEN_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>EcoTrace · No access</title><link rel="icon" href="/site/favicon.svg"><link rel="stylesheet" href="/site/site.css"></head>
<body class="auth"><main class="auth-card"><a class="brand" href="/"><span class="logo-dot"></span>EcoTrace</a>
<h1>Not for this account</h1><p class="muted">You're signed in as <b>{user}</b>, whose role can't open this page.</p>
<p><a class="btn primary" href="{home}">Go to my workspace</a> <a class="btn" href="/logout">Sign in as someone else</a></p></main></body></html>"""


# ------------------------------------------------------------------ HTTP handler
class Handler(BaseHTTPRequestHandler):
    server_version = "EcoTrace/1"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        if self.path.startswith("/api/") and "stream" not in self.path:
            sys.stderr.write(json.dumps({"t": round(time.time(), 3), "ip": self.client_ip(), "req": self.requestline[:200],
                                         "status": getattr(self, "_status", None), "ms": round((time.time() - getattr(self, "_t0", time.time())) * 1000, 1)}) + "\n")

    def send_response(self, code, message=None):
        self._status = int(code)
        super().send_response(code, message)

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        self.send_header("Permissions-Policy", "geolocation=(self), camera=(), microphone=(), payment=()")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        super().end_headers()

    # -- identity
    def client_ip(self) -> str:
        if CONFIG["origin_secret"]:   # behind CloudFront: first X-Forwarded-For entry is the viewer
            xff = (self.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
            if xff:
                return xff
        return self.client_address[0]

    def cookie(self, name: str) -> str:
        for part in (self.headers.get("Cookie") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == name:
                return v
        return ""

    def user(self):
        if not hasattr(self, "_user"):
            if not CONFIG["auth"]:
                self._user = {"id": 0, "username": "local-admin", "role": "admin"}
            else:
                u = session_user(self.cookie("ecotrace_s"))
                self._user = dict(u) if u else None
        return self._user

    def role(self) -> str:
        u = self.user()
        return u["role"] if u else "public"

    def actor(self) -> str:
        u = self.user()
        return u["username"] if u else "public"

    def allowed(self, need: str) -> bool:
        return ROLE_RANK[self.role()] >= ROLE_RANK[need]

    # -- responses
    def send_bytes(self, data: bytes, ctype: str, status=HTTPStatus.OK, headers=()):
        gz = None
        if len(data) > 1024 and "gzip" in (self.headers.get("Accept-Encoding") or "") and ctype.startswith(TEXT_TYPES):
            gz = gzip.compress(data, 5)
        body = gz or data
        self.send_response(status)
        for k, v in headers:
            self.send_header(k, v)
        self.send_header("Content-Type", ctype)
        if gz:
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def send_json(self, obj, status=HTTPStatus.OK):
        self.send_bytes(json.dumps(obj).encode(), "application/json", status, [("Cache-Control", "no-store")])

    def send_html(self, text, status=HTTPStatus.OK, headers=()):
        self.send_bytes(text.encode(), "text/html; charset=utf-8", status,
                        [("Cache-Control", "no-store"), ("Content-Security-Policy", CSP_SITE), *headers])

    def redirect(self, location, headers=()):
        self.send_response(HTTPStatus.SEE_OTHER)
        for k, v in headers:
            self.send_header(k, v)
        self.send_header("Location", location)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def send_static(self, rel: str, csp: str):
        raw, gz, etag, ctype = load_file(rel)
        hdrs = [("ETag", etag), ("Cache-Control", "no-cache")]
        if ctype.startswith("text/html"):
            hdrs.append(("Content-Security-Policy", csp))
        if self.headers.get("If-None-Match") == etag:
            self.send_response(HTTPStatus.NOT_MODIFIED)
            for k, v in hdrs:
                self.send_header(k, v)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        use_gz = gz is not None and "gzip" in (self.headers.get("Accept-Encoding") or "")
        body = gz if use_gz else raw
        self.send_response(HTTPStatus.OK)
        for k, v in hdrs:
            self.send_header(k, v)
        self.send_header("Content-Type", ctype)
        self.send_header("Vary", "Accept-Encoding")
        if use_gz:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def read_body(self, json_only=True):
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            raise BadRequest("request body too large")
        raw = self.rfile.read(n) if n else b""
        if not json_only:
            return raw
        if "application/json" not in (self.headers.get("Content-Type") or ""):
            raise BadRequest("Content-Type must be application/json")   # also blocks cross-site form posts (CSRF)
        try:
            body = json.loads(raw or b"{}")
        except json.JSONDecodeError:
            raise BadRequest("invalid JSON")
        if not isinstance(body, dict):
            raise BadRequest("JSON body must be an object")
        return body

    def deny(self, need):
        if self.path.startswith("/api/"):
            if self.user():
                return self.send_json({"error": f"your role cannot do this (needs {need})"}, HTTPStatus.FORBIDDEN)
            return self.send_json({"error": f"sign-in required ({need})"}, HTTPStatus.UNAUTHORIZED)
        if self.user():   # signed in but the role is too low: explain instead of bouncing back to sign-in (avoids a redirect loop)
            home = "/driver" if self.role() == "driver" else "/ops"
            return self.send_html(FORBIDDEN_PAGE.format(home=home, user=html.escape(self.actor())), HTTPStatus.FORBIDDEN)
        return self.redirect("/login?next=" + urllib.parse.quote(self.path))

    def session_cookie(self, value, max_age):
        attrs = f"ecotrace_s={value}; Path=/; HttpOnly; SameSite=Lax; Max-Age={max_age}"
        return ("Set-Cookie", attrs + ("; Secure" if CONFIG["secure_cookie"] else ""))

    # -- routing
    def route(self, method):
        # One handler object serves every request on a keep-alive connection, and CloudFront reuses origin connections
        # across viewers: per-request state must never carry over from the previous request.
        for attr in ("_user", "_status"):
            self.__dict__.pop(attr, None)
        self._t0 = time.time()
        if CONFIG["origin_secret"] and not hmac.compare_digest(self.headers.get("X-Origin-Verify", ""), CONFIG["origin_secret"]):
            return self.send_json({"error": "forbidden"}, HTTPStatus.FORBIDDEN)
        parsed = urllib.parse.urlsplit(self.path)
        path, qs = parsed.path, urllib.parse.parse_qs(parsed.query)
        try:
            if path.startswith("/api/"):
                return self.api(method, path, qs)
            if path == "/login":
                return self.login(method, qs)
            if path == "/logout":
                tok = self.cookie("ecotrace_s")
                if tok:
                    with tx() as c:
                        c.execute("DELETE FROM sessions WHERE token_hash=?", (hashlib.sha256(tok.encode()).hexdigest(),))
                return self.redirect("/login", [self.session_cookie("", 0)])
            if method not in ("GET", "HEAD"):
                return self.send_json({"error": "method not allowed"}, HTTPStatus.METHOD_NOT_ALLOWED)
            if path in REDIRECTS:
                return self.redirect(REDIRECTS[path] + (("?" + parsed.query) if parsed.query else ""))
            if path == "/robots.txt":
                return self.send_bytes(b"User-agent: *\nDisallow: /ops\nDisallow: /driver\nDisallow: /twin/\nDisallow: /poc/\nDisallow: /api/\n",
                                       "text/plain; charset=utf-8", headers=[("Cache-Control", "public, max-age=3600")])
            hit = static_route(path)
            if hit is None:
                return self.send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)
            rel, need, csp = hit
            if not self.allowed(need):
                return self.deny(need)
            return self.send_static(rel, csp)
        except BadRequest as e:
            return self.send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
        except Conflict as e:
            return self.send_json({"error": str(e)}, HTTPStatus.CONFLICT)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            raise
        except Exception:   # never leak a traceback to the client; log it for the operator
            import traceback
            traceback.print_exc()
            self.close_connection = True
            try:
                return self.send_json({"error": "internal error"}, HTTPStatus.INTERNAL_SERVER_ERROR)
            except OSError:
                return None

    def login(self, method, qs):
        nxt = (qs.get("next") or [""])[0]
        if method == "POST":
            form = urllib.parse.parse_qs(self.read_body(json_only=False).decode("utf-8", "replace"))
            username = (form.get("username") or [""])[0].strip().lower()[:40]
            pw, nxt = (form.get("password") or [""])[0], (form.get("next") or [nxt])[0]
            page = lambda err, st: self.send_html(LOGIN_PAGE.format(next=html.escape(nxt), error=err), st)  # noqa: E731
            if not rate_ok("login:" + self.client_ip(), 10, 600) or not rate_ok("login-user:" + username, 10, 600):
                return page("Too many attempts. Try again in a few minutes.", HTTPStatus.TOO_MANY_REQUESTS)
            u = authenticate(username, pw)
            if not u:
                with tx() as c:
                    log_event(c, "login-failed", {"username": username}, "public")
                return page("Wrong username or password.", HTTPStatus.UNAUTHORIZED)
            home = "/driver" if u["role"] == "driver" else "/ops"
            if not nxt.startswith("/") or nxt.startswith("//") or nxt.startswith("/login"):
                nxt = home
            if u["role"] == "driver" and not (nxt.startswith("/driver") or nxt.startswith("/site/")):
                nxt = home
            with tx() as c:
                log_event(c, "login", {"username": u["username"]}, u["username"])
            return self.redirect(nxt, [self.session_cookie(new_session(u["id"]), SESSION_DAYS * 86400)])
        return self.send_html(LOGIN_PAGE.format(next=html.escape(nxt), error=""))

    # -- API
    def api(self, method, path, qs):
        # ---------------- public
        if path == "/api/health" and method in ("GET", "HEAD"):
            try:
                with tx() as c:
                    c.execute("SELECT 1").fetchone()
                ok = True
            except sqlite3.Error:
                ok = False
            return self.send_json({"ok": ok, "version": VERSION, "uptimeS": round(time.time() - STARTED)},
                                  HTTPStatus.OK if ok else HTTPStatus.SERVICE_UNAVAILABLE)
        if path == "/api/me" and method == "GET":
            u = self.user()
            return self.send_json({"role": self.role(), "user": u["username"] if u else None, "auth": CONFIG["auth"], "version": VERSION})
        if path == "/api/public/stats" and method == "GET":
            return self.send_json(public_stats())
        if path == "/api/bookings" and method == "POST":
            ip = self.client_ip()
            if not rate_ok("book:" + ip, 5, 600) or not rate_ok("book:global", 500, 86400):
                return self.send_json({"error": "too many bookings from this connection — please try again later"}, HTTPStatus.TOO_MANY_REQUESTS)
            b = parse_booking(self.read_body())
            bid, token, now = "B" + secrets.token_hex(3).upper(), secrets.token_urlsafe(16), time.time()
            with tx() as c:
                while c.execute("SELECT 1 FROM bookings WHERE id=?", (bid,)).fetchone():
                    bid = "B" + secrets.token_hex(3).upper()
                c.execute("INSERT INTO bookings (id, created_at, updated_at, lat, lon, devices, data_deletion, slot, note, status, token, area, wipe_status) "
                          "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (bid, now, now, b["lat"], b["lon"], json.dumps(b["devices"]), int(b["dataDeletion"]), b["slot"], b["note"], "pending",
                           token, area_for(b["lat"], b["lon"]), "pending" if b["dataDeletion"] else "not_requested"))
                row = c.execute("SELECT * FROM bookings WHERE id=?", (bid,)).fetchone()
                log_event(c, "booking-created", {"id": bid, "devices": b["devices"]}, "public")
            out = booking_dict(row)
            broadcast("booking", out)
            return self.send_json(dict(out, token=token), HTTPStatus.CREATED)
        m = re.fullmatch(r"/api/public/bookings/(B[0-9A-F]{6})(/certificate\.pdf|/cancel)?", path)
        if m:
            row = self.own_booking(m.group(1), (qs.get("t") or [""])[0])
            if not row:
                return self.send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)
            b = booking_dict(row)
            if not m.group(2) and method == "GET":
                return self.send_json(dict(public_view(b), vanLive=van_for_resident(b["van"], b)))
            if m.group(2) == "/certificate.pdf" and method == "GET":
                return self.send_certificate(b)
            if m.group(2) == "/cancel" and method == "POST":
                self.read_body()
                if b["status"] not in OPEN:
                    raise Conflict(f"booking is already {b['status'].replace('_', ' ')}")
                return self.send_json(public_view(self.change(b["id"], "cancelled", {"cancel_reason": "Cancelled by resident"}, "resident")))
            return self.send_json({"error": "method not allowed"}, HTTPStatus.METHOD_NOT_ALLOWED)
        if path == "/api/public/stream" and method == "GET":
            bid, tok = (qs.get("b") or [""])[0], (qs.get("t") or [""])[0]
            row = self.own_booking(bid, tok)
            if not row:
                return self.send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)
            return self.stream({"role": "public", "booking": bid, "van": row["van"] if row["status"] == "assigned" else None,
                                "lat": row["lat"], "lon": row["lon"]})
        m = re.fullmatch(r"/api/public/verify/(ET-[0-9A-F]{6}-[0-9A-F]{8})", path)
        if m and method == "GET":
            if not rate_ok("verify:" + self.client_ip(), 60, 600):
                return self.send_json({"error": "too many checks — try again later"}, HTTPStatus.TOO_MANY_REQUESTS)
            with tx() as c:
                row = c.execute("SELECT * FROM bookings WHERE cert_no=?", (m.group(1),)).fetchone()
                man = c.execute("SELECT * FROM manifests WHERE id=?", (row["manifest_id"],)).fetchone() if row and row["manifest_id"] else None
            if not row or not hmac.compare_digest(make_cert_no(row["id"], row["collected_at"]), m.group(1)):
                return self.send_json({"valid": False})
            b = booking_dict(row)
            return self.send_json({"valid": True, "certNo": b["certNo"], "collectedAt": b["collectedAt"], "devices": b["devices"],
                                   "weightKg": b["weightKg"], "dataDeletion": b["dataDeletion"], "wipeStatus": b["wipeStatus"],
                                   "wipeMethod": WIPE_METHODS.get(b["wipeMethod"] or "", None), "wipeAt": b["wipeAt"],
                                   "handedOver": {"recycler": man["recycler"], "at": man["created_at"], "batch": man["id"]} if man else None,
                                   "cancelled": b["status"] == "cancelled"})
        if path.startswith("/api/public/"):
            return self.send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)

        # ---------------- signed-in staff
        if not self.allowed("driver"):
            return self.deny("driver")
        if path == "/api/me/password" and method == "POST":
            body = self.read_body()
            u = self.user()
            if not CONFIG["auth"]:
                raise BadRequest("local mode has no accounts")
            if not authenticate(u["username"], str(body.get("current", ""))):
                raise BadRequest("current password is wrong")
            new = str(body.get("new", ""))
            if len(new) < 12:
                raise BadRequest("new password must be at least 12 characters")
            with tx() as c:
                c.execute("UPDATE users SET pw_hash=? WHERE id=?", (hash_pw(new), u["id"]))
                c.execute("DELETE FROM sessions WHERE user_id=?", (u["id"],))
                log_event(c, "password-changed", {"username": u["username"]}, u["username"])
            return self.send_json({"ok": True, "signedOut": True})
        if path == "/api/stream" and method == "GET":
            return self.stream({"role": self.role(), "booking": None})
        if path == "/api/bookings" and method == "GET":
            status = (qs.get("status") or [""])[0]
            with tx() as c:
                if status:
                    rows = c.execute(f"SELECT * FROM bookings WHERE status IN ({','.join('?' * len(status.split(',')))}) ORDER BY created_at",
                                     status.split(",")).fetchall()
                else:
                    rows = c.execute("SELECT * FROM bookings ORDER BY created_at").fetchall()
            return self.send_json([booking_dict(r) for r in rows])
        m = re.fullmatch(r"/api/bookings/(B[0-9A-F]{6})(/collect|/wipe|/cancel|/certificate\.pdf)?", path)
        if m:
            return self.booking_action(method, m.group(1), m.group(2))
        if path == "/api/vans" and method == "GET":
            with tx() as c:
                rows = c.execute("SELECT * FROM vans").fetchall()
            return self.send_json([dict(r) for r in rows])
        m = re.fullmatch(r"/api/vans/(\d{1,2})/position", path)
        if m and method == "POST":
            body = self.read_body()
            v = {"van": int(m.group(1)), "lat": num(body.get("lat"), -90, 90, "lat"), "lon": num(body.get("lon"), -180, 180, "lon"),
                 "heading": body.get("heading") if isinstance(body.get("heading"), (int, float)) else None,
                 "speed": body.get("speed") if isinstance(body.get("speed"), (int, float)) else None, "updated_at": time.time()}
            if not 1 <= v["van"] <= 99:
                raise BadRequest("van must be 1-99")
            with tx() as c:
                c.execute("INSERT INTO vans VALUES (:van,:lat,:lon,:heading,:speed,:updated_at) ON CONFLICT(van) DO UPDATE SET "
                          "lat=excluded.lat, lon=excluded.lon, heading=excluded.heading, speed=excluded.speed, updated_at=excluded.updated_at", v)
            broadcast("van", v)
            return self.send_json(v)

        # ---------------- dispatcher
        if not self.allowed("dispatcher"):
            return self.deny("dispatcher")
        if path == "/api/analytics" and method == "GET":
            return self.send_json(analytics())
        if path == "/api/events" and method == "GET":
            limit = min(500, max(1, int((qs.get("limit") or ["200"])[0]))) if (qs.get("limit") or ["200"])[0].isdigit() else 200
            with tx() as c:
                rows = c.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
            return self.send_json([{"id": r["id"], "at": r["at"], "kind": r["kind"], "actor": r["actor"] or "", "payload": json.loads(r["payload"])} for r in rows])
        if path == "/api/export/bookings.csv" and method == "GET":
            with tx() as c:
                rows = [booking_dict(r) for r in c.execute("SELECT * FROM bookings ORDER BY created_at")]
                log_event(c, "export", {"rows": len(rows)}, self.actor())
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow(["id", "created_ist", "status", "area", "lat", "lon", *DEVICE_TYPES, "total_devices", "data_deletion", "wipe_status",
                        "wipe_method", "slot", "van", "weight_kg", "collected_ist", "collected_by", "manifest", "record_no", "cancel_reason", "note"])
            for b in rows:
                w.writerow([b["id"], iso_ist(b["createdAt"]), b["status"], b["area"], round(b["lat"], 5), round(b["lon"], 5),
                            *[b["devices"].get(k, 0) for k in DEVICE_TYPES], sum(b["devices"].values()), int(b["dataDeletion"]),
                            b["wipeStatus"], b["wipeMethod"] or "", b["slot"], b["van"] or "", b["weightKg"] if b["weightKg"] is not None else "",
                            iso_ist(b["collectedAt"]), csv_cell(b["collectedBy"]), b["manifestId"] or "", b["certNo"] or "",
                            csv_cell(b["cancelReason"]), csv_cell(b["note"])])
            name = f"ecotrace-bookings-{datetime.now(IST).strftime('%Y%m%d-%H%M')}.csv"
            return self.send_bytes(("﻿" + buf.getvalue()).encode(), "text/csv; charset=utf-8",
                                   headers=[("Content-Disposition", f'attachment; filename="{name}"'), ("Cache-Control", "no-store")])
        if path == "/api/manifests" and method == "GET":
            with tx() as c:
                rows = c.execute("SELECT * FROM manifests ORDER BY created_at DESC").fetchall()
            return self.send_json([dict(r) for r in rows])
        if path == "/api/manifests" and method == "POST":
            return self.create_manifest(self.read_body())
        m = re.fullmatch(r"/api/manifests/(M\d{6}-[0-9A-F]{4})\.pdf", path)
        if m and method == "GET":
            with tx() as c:
                man = c.execute("SELECT * FROM manifests WHERE id=?", (m.group(1),)).fetchone()
                rows = [booking_dict(r) for r in c.execute("SELECT * FROM bookings WHERE manifest_id=? ORDER BY collected_at", (m.group(1),))]
            if not man:
                return self.send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)
            return self.send_bytes(manifest_pdf(man, rows), "application/pdf",
                                   headers=[("Content-Disposition", f'inline; filename="EcoTrace-manifest-{man["id"]}.pdf"'), ("Cache-Control", "no-store")])

        # ---------------- admin
        if not self.allowed("admin"):
            return self.deny("admin")
        if path == "/api/system" and method == "GET":
            return self.send_json({"version": VERSION, "uptimeS": round(time.time() - STARTED), "python": sys.version.split()[0],
                                   "sqlite": sqlite3.sqlite_version, "dbBytes": DB_PATH.stat().st_size if DB_PATH.exists() else 0,
                                   "backup": backup_status(), "liveStreams": len(_subscribers), "publicUrl": CONFIG["public_url"]})
        if path == "/api/users" and method == "GET":
            with tx() as c:
                rows = c.execute("SELECT id, username, role, created_at, disabled, last_login FROM users ORDER BY username").fetchall()
            return self.send_json([dict(r) for r in rows])
        if path == "/api/users" and method == "POST":
            body = self.read_body()
            username = str(body.get("username", "")).strip().lower()
            if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,31}", username):
                raise BadRequest("username: 3-32 characters, lowercase letters, digits, dot, dash or underscore")
            if body.get("role") not in STAFF_ROLES:
                raise BadRequest("role must be driver, dispatcher or admin")
            pw = str(body.get("password", ""))
            if len(pw) < 12:
                raise BadRequest("password must be at least 12 characters")
            with tx() as c:
                if c.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
                    raise Conflict("that username already exists")
                c.execute("INSERT INTO users (username, role, pw_hash, created_at) VALUES (?,?,?,?)", (username, body["role"], hash_pw(pw), time.time()))
                log_event(c, "user-created", {"username": username, "role": body["role"]}, self.actor())
            return self.send_json({"ok": True}, HTTPStatus.CREATED)
        m = re.fullmatch(r"/api/users/(\d+)", path)
        if m and method == "PATCH":
            body, uid = self.read_body(), int(m.group(1))
            if uid == self.user()["id"] and ("disabled" in body or "role" in body):
                raise BadRequest("you can't disable or change the role of your own account")
            with tx() as c:
                u = c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
                if not u:
                    return self.send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)
                changes = {}
                if "role" in body:
                    if body["role"] not in STAFF_ROLES:
                        raise BadRequest("role must be driver, dispatcher or admin")
                    c.execute("UPDATE users SET role=? WHERE id=?", (body["role"], uid)); changes["role"] = body["role"]
                if "disabled" in body:
                    c.execute("UPDATE users SET disabled=? WHERE id=?", (1 if body["disabled"] else 0, uid)); changes["disabled"] = bool(body["disabled"])
                if "password" in body:
                    if len(str(body["password"])) < 12:
                        raise BadRequest("password must be at least 12 characters")
                    c.execute("UPDATE users SET pw_hash=? WHERE id=?", (hash_pw(str(body["password"])), uid)); changes["password"] = "reset"
                if changes:
                    c.execute("DELETE FROM sessions WHERE user_id=?", (uid,))   # any change signs the user out everywhere
                    log_event(c, "user-updated", {"username": u["username"], **changes}, self.actor())
            return self.send_json({"ok": True})
        if path == "/api/reset" and method == "POST":
            if self.read_body().get("confirm") != "RESET":
                raise BadRequest('send {"confirm": "RESET"} to delete all bookings')
            with tx() as c:
                c.execute("DELETE FROM bookings"); c.execute("DELETE FROM vans"); c.execute("DELETE FROM manifests")
                log_event(c, "reset", {}, self.actor())
            broadcast("reset", {})
            return self.send_json({"ok": True})
        return self.send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)

    # -- booking state machine (staff)
    def change(self, bid: str, status: str, fields: dict, actor: str, event: str = "booking-updated") -> dict:
        now = time.time()
        sets = dict(fields, status=status, updated_at=now)
        with tx() as c:
            row = c.execute("SELECT * FROM bookings WHERE id=?", (bid,)).fetchone()
            if status in DONE and not row["collected_at"] and "collected_at" not in sets:
                sets["collected_at"] = now
            if status in DONE and not row["cert_no"]:
                sets["cert_no"] = make_cert_no(bid, sets.get("collected_at") or row["collected_at"])
            if status == "assigned" and row["status"] != "assigned":
                sets["assigned_at"] = now
            c.execute(f"UPDATE bookings SET {', '.join(k + '=?' for k in sets)} WHERE id=?", (*sets.values(), bid))
            row = c.execute("SELECT * FROM bookings WHERE id=?", (bid,)).fetchone()
            log_event(c, event, {"id": bid, "status": status, **{k: v for k, v in fields.items() if k in ("van", "weight_kg", "wipe_method", "cancel_reason")}}, actor)
        out = booking_dict(row)
        broadcast("booking", out)
        return out

    def booking_action(self, method, bid, action):
        with tx() as c:
            row = c.execute("SELECT * FROM bookings WHERE id=?", (bid,)).fetchone()
        if not row:
            return self.send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)
        b = booking_dict(row)
        if action is None and method == "GET":
            return self.send_json(b)
        if action == "/certificate.pdf" and method == "GET":
            return self.send_certificate(b)
        if action is None and method == "PATCH":   # assign / reassign / release / (twin) collect
            body = self.read_body()
            status = body.get("status")
            if status not in ("pending", "assigned", "collected", "cancelled"):
                raise BadRequest("status must be one of assigned, cancelled, collected, pending")
            if b["status"] not in OPEN and status != b["status"]:
                raise BadRequest(f"booking is already {b['status'].replace('_', ' ')}")
            if status == "cancelled" and not self.allowed("dispatcher"):
                return self.deny("dispatcher")
            fields = {}
            if body.get("van") is not None:
                fields["van"] = int(num(body.get("van"), 1, 99, "van"))
            if body.get("etaMin") is not None:
                fields["eta_min"] = num(body.get("etaMin"), 0, 1e7, "etaMin")
            source = body.get("source")
            if source is not None and source not in ("twin", "driver", "ops"):
                raise BadRequest("source must be 'twin', 'driver' or 'ops'")
            if source:
                fields["assigned_by"] = source
            if status == "pending":
                fields.update(van=None, assigned_by=None, eta_min=None)
            if status == "collected":
                fields["collected_by"] = self.actor()
            return self.send_json(self.change(bid, status, fields, self.actor()))
        if action == "/collect" and method == "POST":
            body = self.read_body()
            if b["status"] not in OPEN:
                raise Conflict(f"booking is already {b['status'].replace('_', ' ')}")
            fields = {"collected_by": self.actor(), "collected_at": time.time()}
            if body.get("weightKg") is not None:
                fields["weight_kg"] = round(num(body.get("weightKg"), 0, 2000, "weightKg"), 2)
            if body.get("van") is not None:
                fields["van"] = int(num(body.get("van"), 1, 99, "van"))
            if body.get("devices") is not None:   # crew corrects the counts actually handed over
                fields["devices"] = json.dumps(parse_booking({"lat": 0, "lon": 0, "devices": body["devices"]})["devices"])
            wm = body.get("wipeMethod")
            if wm:
                if not b["dataDeletion"]:
                    raise BadRequest("data wipe was not requested for this booking")
                if wm not in WIPE_METHODS:
                    raise BadRequest("wipeMethod must be one of " + ", ".join(WIPE_METHODS))
                fields.update(wipe_status="done", wipe_method=wm, wipe_at=time.time(), wipe_by=self.actor())
            return self.send_json(self.change(bid, "collected", fields, self.actor(), "booking-collected"))
        if action == "/wipe" and method == "POST":
            wm = self.read_body().get("method")
            if not b["dataDeletion"]:
                raise BadRequest("data wipe was not requested for this booking")
            if b["status"] not in DONE:
                raise Conflict("collect the booking first")
            if b["wipeStatus"] == "done":
                raise Conflict("data wipe is already recorded")
            if wm not in WIPE_METHODS:
                raise BadRequest("method must be one of " + ", ".join(WIPE_METHODS))
            return self.send_json(self.change(bid, b["status"], {"wipe_status": "done", "wipe_method": wm, "wipe_at": time.time(),
                                                                 "wipe_by": self.actor()}, self.actor(), "wipe-recorded"))
        if action == "/cancel" and method == "POST":
            if not self.allowed("dispatcher"):
                return self.deny("dispatcher")
            reason = text_field(self.read_body().get("reason"), "reason", 200, required=True)
            if b["status"] not in OPEN:
                raise Conflict(f"booking is already {b['status'].replace('_', ' ')}")
            return self.send_json(self.change(bid, "cancelled", {"cancel_reason": reason}, self.actor(), "booking-cancelled"))
        return self.send_json({"error": "method not allowed"}, HTTPStatus.METHOD_NOT_ALLOWED)

    def create_manifest(self, body):
        ids = body.get("bookingIds")
        if not isinstance(ids, list) or not ids or len(ids) > 500 or not all(isinstance(i, str) and re.fullmatch(r"B[0-9A-F]{6}", i) for i in ids):
            raise BadRequest("bookingIds must be a list of booking ids")
        recycler = text_field(body.get("recycler"), "recycler", 120, required=True)
        reg = text_field(body.get("recyclerReg"), "recyclerReg", 60)
        vehicle = text_field(body.get("vehicle"), "vehicle", 40)
        note = text_field(body.get("note"), "note", 300)
        mid = "M" + datetime.now(IST).strftime("%y%m%d") + "-" + secrets.token_hex(2).upper()
        now = time.time()
        with tx() as c:
            rows = c.execute(f"SELECT * FROM bookings WHERE id IN ({','.join('?' * len(ids))})", ids).fetchall()
            if len(rows) != len(set(ids)):
                raise BadRequest("some bookings were not found")
            bad = [r["id"] for r in rows if r["status"] != "collected"]
            if bad:
                raise Conflict("only collected, not-yet-handed-over bookings can go on a manifest: " + ", ".join(bad[:5]))
            kg = sum(r["weight_kg"] or 0 for r in rows)
            c.execute("INSERT INTO manifests VALUES (?,?,?,?,?,?,?,?,?)", (mid, now, self.actor(), recycler, reg, vehicle, note, len(rows), kg))
            c.execute(f"UPDATE bookings SET status='handed_over', manifest_id=?, updated_at=? WHERE id IN ({','.join('?' * len(ids))})", (mid, now, *ids))
            log_event(c, "manifest-created", {"id": mid, "bookings": len(rows), "kg": kg, "recycler": recycler}, self.actor())
            out = [booking_dict(r) for r in c.execute(f"SELECT * FROM bookings WHERE id IN ({','.join('?' * len(ids))})", ids)]
        for b in out:
            broadcast("booking", b)
        return self.send_json({"id": mid, "bookingCount": len(out), "totalKg": kg}, HTTPStatus.CREATED)

    def send_certificate(self, b: dict):
        if b["status"] not in DONE or not b["certNo"]:
            raise Conflict("the record is available once the pickup is collected")
        with tx() as c:
            man = c.execute("SELECT * FROM manifests WHERE id=?", (b["manifestId"],)).fetchone() if b["manifestId"] else None
        return self.send_bytes(certificate_pdf(b, man), "application/pdf",
                               headers=[("Content-Disposition", f'inline; filename="EcoTrace-{b["certNo"]}.pdf"'), ("Cache-Control", "no-store")])

    def own_booking(self, bid: str, token: str):
        if not re.fullmatch(r"B[0-9A-F]{6}", bid or "") or not token:
            return None
        with tx() as c:
            row = c.execute("SELECT * FROM bookings WHERE id=?", (bid,)).fetchone()
        return row if row and row["token"] and hmac.compare_digest(row["token"], token) else None

    def stream(self, sub: dict):
        q: queue.Queue = queue.Queue(maxsize=500)
        with _sub_lock:
            if len(_subscribers) >= 400:
                return self.send_json({"error": "too many live connections"}, HTTPStatus.SERVICE_UNAVAILABLE)
            _subscribers[q] = sub
        try:
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()
            self.close_connection = True
            self.wfile.write(b"retry: 3000\nevent: hello\ndata: {}\n\n"); self.wfile.flush()
            while True:
                try:
                    msg = q.get(timeout=15)
                except queue.Empty:
                    msg = b": keep-alive\n\n"
                self.wfile.write(msg); self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        finally:
            with _sub_lock:
                _subscribers.pop(q, None)

    def do_GET(self): self.route("GET")
    def do_HEAD(self): self.route("HEAD")
    def do_POST(self): self.route("POST")
    def do_PATCH(self): self.route("PATCH")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128


def make_server(host: str, port: int) -> Server:
    """Use the socket systemd passed in (socket activation: restarts never refuse connections), else bind normally."""
    if os.environ.get("LISTEN_FDS") == "1" and os.environ.get("LISTEN_PID") == str(os.getpid()):
        srv = Server(("", 0), Handler, bind_and_activate=False)
        srv.socket.close()
        srv.socket = socket.socket(fileno=3)
        srv.server_address = srv.socket.getsockname()[:2]
        return srv
    if ":" in host:
        Server.address_family = socket.AF_INET6
    return Server((host, port), Handler)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--host", default="127.0.0.1", help="interface to bind (default: this computer only)")
    ap.add_argument("--lan", action="store_true", help="shortcut for --host 0.0.0.0")
    ap.add_argument("--set-password", metavar="USERNAME", help="set a staff password (new password read from stdin) and exit")
    args = ap.parse_args()
    if args.set_password:
        init_db()
        pw = sys.stdin.readline().rstrip("\n")
        if len(pw) < 12:
            sys.exit("password must be at least 12 characters")
        with tx() as c:
            n = c.execute("UPDATE users SET pw_hash=?, disabled=0 WHERE username=?", (hash_pw(pw), args.set_password.lower())).rowcount
            c.execute("DELETE FROM sessions WHERE user_id IN (SELECT id FROM users WHERE username=?)", (args.set_password.lower(),))
            log_event(c, "password-reset-cli", {"username": args.set_password.lower()}, "cli")
        sys.exit(0 if n else f"no such user: {args.set_password}")
    host = "0.0.0.0" if args.lan else args.host
    has_pw = bool(CONFIG["dispatcher_pw"] and CONFIG["driver_pw"])
    socket_activated = os.environ.get("LISTEN_FDS") == "1"
    if not has_pw:
        if socket_activated or host not in ("127.0.0.1", "localhost"):
            sys.exit("Refusing to listen beyond this computer without passwords. Set ECOTRACE_DISPATCHER_PASSWORD and ECOTRACE_DRIVER_PASSWORD.")
        CONFIG["auth"] = False
        print("Local mode: no passwords, you are 'admin' (bound to 127.0.0.1 only).")
    elif min(len(CONFIG["dispatcher_pw"]), len(CONFIG["driver_pw"])) < 12 or CONFIG["dispatcher_pw"] == CONFIG["driver_pw"]:
        sys.exit("Passwords must be at least 12 characters and different from each other.")
    init_db()
    srv = make_server(host, args.port)
    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=srv.shutdown, daemon=True).start())
    print(f"EcoTrace {VERSION} listening on {srv.server_address[0]}:{srv.server_address[1]}"
          f"{' (socket activation)' if socket_activated else ''}  —  site: /  book: /book  ops: /ops  driver: /driver  twin: /twin/", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()

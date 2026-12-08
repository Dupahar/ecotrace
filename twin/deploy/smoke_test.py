"""Smoke-test a deployed EcoTrace (v1). Passwords via env, never on the command line:
    ECO_DISPATCH=... ECO_DRIVER=... python twin/deploy/smoke_test.py https://<distribution>.cloudfront.net [origin-ip] [--write]

Default is read-only. --write also runs the full booking -> assign -> collect -> wipe -> record -> verify cycle through
CloudFront (it leaves one test booking behind; run deploy_aws.py reset-data afterwards if you need a clean slate).
"""
import gzip
import http.cookiejar
import json
import os
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

args = [a for a in sys.argv[1:] if not a.startswith("--")]
BASE = args[0].rstrip("/")
ORIGIN_IP = args[1] if len(args) > 1 else None
WRITE = "--write" in sys.argv
results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}{' — ' + detail if detail else ''}", flush=True)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **kw):
        return None


def opener():
    return urllib.request.build_opener(NoRedirect, urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def req(op, method, path, body=None, ctype="application/json", headers=None):
    data = body if isinstance(body, (bytes, type(None))) else json.dumps(body).encode()
    h = {"Content-Type": ctype, "User-Agent": "EcoTrace-smoke-test", **(headers or {})}
    r = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
    try:
        with op.open(r, timeout=25) as resp:
            raw = resp.read()
            if resp.headers.get("Content-Encoding") == "gzip":
                raw = gzip.decompress(raw)
            return resp.status, raw, resp.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


def j(b):
    try:
        return json.loads(b)
    except ValueError:
        return {}


anon = opener()
# ---- public site
s, body, h = req(anon, "GET", "/")
check("landing page", s == 200 and b"proper send-off" in body, f"HTTP {s}")
csp = h.get("Content-Security-Policy", "")
check("security headers (CSP, HSTS, nosniff, frame DENY)", "frame-ancestors 'none'" in csp and "max-age" in (h.get("Strict-Transport-Security") or "")
      and h.get("X-Content-Type-Options") == "nosniff" and h.get("X-Frame-Options") == "DENY")
for page in ("/book", "/verify", "/privacy"):
    s, b2, _ = req(anon, "GET", page)
    check(f"{page} served", s == 200, f"HTTP {s}")
    for ref in re.findall(rb'(?:href|src)="(/site/[^"#]+)"', b2):
        s3, _, _ = req(anon, "GET", ref.decode())
        check(f"  asset {ref.decode()} loads", s3 == 200, f"HTTP {s3}")
s, body, h = req(anon, "GET", "/site/site.css", headers={"Accept-Encoding": "gzip"})
check("static assets compressed + ETag", s == 200 and h.get("Content-Encoding") == "gzip" and h.get("ETag"), f"{h.get('Content-Encoding')} {h.get('ETag')}")
s, _, _ = req(anon, "GET", "/site/site.css", headers={"If-None-Match": h.get("ETag") or ""})
check("conditional GET returns 304", s == 304, f"HTTP {s}")
health = j(req(anon, "GET", "/api/health")[1])
check("health endpoint", health.get("ok") is True, f"version {health.get('version')}")
stats = j(req(anon, "GET", "/api/public/stats")[1])
check("public stats (aggregate only)", set(stats) == {"pickupsCompleted", "devicesCollected", "kgCollected", "wipesDone", "since"}, json.dumps(stats))
for old, new in (("/twin/book.html", "/book"), ("/twin/driver.html", "/driver")):
    s, _, h = req(anon, "GET", old)
    check(f"legacy link {old} redirects", s == 303 and h.get("Location") == new, f"HTTP {s} -> {h.get('Location')}")

# ---- locked down
for p in ("/ops", "/driver", "/twin/index.html", "/poc/dashboard/data.js", "/site/ops.js"):
    s, _, h = req(anon, "GET", p)
    check(f"{p} requires sign-in", s == 303 and (h.get("Location") or "").startswith("/login"), f"HTTP {s}")
for p in ("/twin/data/ecotrace.db", "/twin/server.py", "/Untitled%20form%20(Responses).xlsx", "/ewaste.xlsx", "/twin/VERSION", "/site/../server.py"):
    s, _, _ = req(anon, "GET", p)
    check(f"{p} not served", s == 404, f"HTTP {s}")
for p in ("/api/bookings", "/api/analytics", "/api/users"):
    s, _, _ = req(anon, "GET", p)
    check(f"{p} requires sign-in", s == 401, f"HTTP {s}")
s, body, _ = req(anon, "GET", "/api/public/verify/ET-000000-00000000")
check("forged record number fails verification", s == 200 and j(body).get("valid") is False)
if ORIGIN_IP:
    try:
        socket.create_connection((ORIGIN_IP, 8765), timeout=6).close()
        check("origin not reachable directly", False, "TCP connect succeeded")
    except OSError as e:
        check("origin not reachable directly (only CloudFront allowed)", True, type(e).__name__)

# ---- staff
dsp = opener()
s, _, h = req(dsp, "POST", "/login", urllib.parse.urlencode({"username": "dispatcher", "password": os.environ["ECO_DISPATCH"], "next": "/ops"}).encode(),
              "application/x-www-form-urlencoded")
cookie = h.get("Set-Cookie", "")
check("admin sign-in sets Secure HttpOnly cookie", s == 303 and "Secure" in cookie and "HttpOnly" in cookie, f"HTTP {s} -> {h.get('Location')}")
s, body, _ = req(dsp, "GET", "/ops")
check("ops console opens", s == 200 and b"Ops console" in body, f"HTTP {s}")
me = j(req(dsp, "GET", "/api/me")[1])
check("signed in as admin", me.get("role") == "admin", json.dumps(me))
s, body, _ = req(dsp, "GET", "/api/analytics")
check("analytics", s == 200 and "totals" in j(body), f"HTTP {s}")
sysinfo = j(req(dsp, "GET", "/api/system")[1])
check("system info", "version" in sysinfo, f"python {sysinfo.get('python')} · sqlite {sysinfo.get('sqlite')} · backup {json.dumps(sysinfo.get('backup'))[:160]}")
s, body, _ = req(dsp, "GET", "/twin/data/buildings.json", headers={"Accept-Encoding": "gzip"})
check("digital twin data for dispatcher", s == 200 and len(body) > 1_000_000, f"{len(body):,} bytes after decompression")
s, _, _ = req(dsp, "GET", "/api/export/bookings.csv")
check("CSV export", s == 200, f"HTTP {s}")
if os.environ.get("ECO_DRIVER"):
    drv = opener()
    s, _, h = req(drv, "POST", "/login", urllib.parse.urlencode({"username": "driver", "password": os.environ["ECO_DRIVER"]}).encode(),
                  "application/x-www-form-urlencoded")
    check("driver sign-in lands on driver app", s == 303 and h.get("Location") == "/driver", f"HTTP {s} -> {h.get('Location')}")
    check("driver cannot open ops", req(drv, "GET", "/ops")[0] == 403)

if WRITE:
    events = []
    def listen():
        r = urllib.request.Request(BASE + "/api/stream", headers={"User-Agent": "EcoTrace-smoke-test"})
        with dsp.open(r, timeout=40) as resp:
            for raw in resp:
                line = raw.decode().strip()
                if line.startswith("data:"):
                    events.append((time.time(), json.loads(line[5:])))
                if len(events) >= 2:
                    return
    th = threading.Thread(target=listen, daemon=True); th.start(); time.sleep(3)
    check("staff live stream connected through CloudFront", len(events) >= 1)
    t0 = time.time()
    s, body, _ = req(anon, "POST", "/api/bookings", {"lat": 32.7254, "lon": 74.8626, "devices": {"Mobile phones": 1}, "dataDeletion": True, "note": "smoke test"})
    mine = j(body)
    check("public booking created", s == 201 and "token" in mine, f"HTTP {s} {mine.get('area')}")
    th.join(15)
    lat = (events[1][0] - t0) if len(events) >= 2 else None
    check("booking pushed live to staff (<5 s)", lat is not None and lat < 5, f"{lat:.2f} s" if lat is not None else "not received")
    if mine:
        q = "?t=" + urllib.parse.quote(mine["token"])
        req(dsp, "PATCH", f"/api/bookings/{mine['id']}", {"status": "assigned", "van": 1, "source": "ops"})
        s, body, _ = req(dsp, "POST", f"/api/bookings/{mine['id']}/collect", {"weightKg": 0.2, "wipeMethod": "factory-reset"})
        col = j(body)
        check("collected with weight + wipe -> record number", s == 200 and col.get("certNo"), col.get("certNo", f"HTTP {s}"))
        s, pdf, h = req(anon, "GET", f"/api/public/bookings/{mine['id']}/certificate.pdf{q}")
        check("resident downloads PDF record", s == 200 and pdf.startswith(b"%PDF"), f"{len(pdf)} bytes")
        v = j(req(anon, "GET", f"/api/public/verify/{col.get('certNo')}")[1])
        check("record verifies publicly", v.get("valid") is True and "lat" not in v)

print(f"\n{sum(results)}/{len(results)} checks passed")
sys.exit(0 if all(results) else 1)

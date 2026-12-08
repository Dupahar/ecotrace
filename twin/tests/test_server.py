"""Run from twin/:  python tests/test_server.py -v"""
import gzip
import http.cookiejar
import json
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import server  # noqa: E402

DISPATCH_PW, DRIVER_PW = "dispatch-test-pw-123", "driver-test-pw-456"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **kw):
        return None


def client():
    return urllib.request.build_opener(NoRedirect, urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def call(opener, base, method, path, body=None, ctype="application/json", headers=None):
    data = None
    if body is not None:
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data, method=method, headers=dict({"Content-Type": ctype}, **(headers or {})))
    try:
        with opener.open(req, timeout=10) as r:
            raw = r.read()
            if r.headers.get("Content-Encoding") == "gzip":
                raw = gzip.decompress(raw)
            return r.status, (json.loads(raw) if r.headers.get("Content-Type", "").startswith("application/json") else raw), r.headers
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw), e.headers
        except ValueError:
            return e.code, raw, e.headers


def login(opener, base, user, pw, nxt="/ops"):
    return call(opener, base, "POST", "/login", urllib.parse.urlencode({"username": user, "password": pw, "next": nxt}).encode(),
                ctype="application/x-www-form-urlencoded")


BOOKING = {"lat": 32.7254, "lon": 74.8626, "devices": {"Mobile phones": 2, "Chargers / Earphones / Cables": 3}, "dataDeletion": True}


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        server.DATA_DIR = Path(cls.tmp.name)
        server.DB_PATH = Path(cls.tmp.name) / "test.db"
        server.CONFIG.update(dispatcher_pw=DISPATCH_PW, driver_pw=DRIVER_PW, auth=True, origin_secret="", public_url="https://example.test")
        server.init_db()
        cls.srv = server.Server(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); cls.srv.server_close(); cls.tmp.cleanup()

    def setUp(self):
        server._rate.clear()
        server.CONFIG["origin_secret"] = ""

    def staff(self, user="dispatcher", pw=DISPATCH_PW):
        c = client()
        s, _, h = login(c, self.base, user, pw)
        self.assertEqual(s, 303, f"login {user}")
        return c

    def book(self, **kw):
        s, b, _ = call(client(), self.base, "POST", "/api/bookings", dict(BOOKING, **kw))
        self.assertEqual(s, 201, b)
        return b

    # ------------------------------------------------------------ static + headers
    def test_static_allowlist_and_headers(self):
        anon = client()
        for p in ["/", "/book", "/verify", "/privacy", "/site/site.css", "/site/common.js", "/site/book.js", "/twin/data/anchors.json"]:
            self.assertEqual(call(anon, self.base, "GET", p)[0], 200, p)
        s, _, h = call(anon, self.base, "GET", "/")
        self.assertIn("frame-ancestors 'none'", h["Content-Security-Policy"])
        self.assertIn("max-age", h["Strict-Transport-Security"]); self.assertEqual(h["X-Content-Type-Options"], "nosniff")
        for short, target in [("/twin/book.html", "/book"), ("/twin/driver.html", "/driver"), ("/twin", "/twin/index.html")]:
            s, _, h = call(anon, self.base, "GET", short)
            self.assertEqual((s, h["Location"]), (303, target))
        for secret in ["/Untitled%20form%20(Responses).xlsx", "/twin/data/ecotrace.db", "/twin/server.py", "/twin/pdfdoc.py",
                       "/site/../server.py", "/site/%2e%2e/server.py", "/twin/tests/test_server.py", "/site/", "/site/.hidden.js", "/ewaste.xlsx"]:
            self.assertEqual(call(anon, self.base, "GET", secret)[0], 404, secret)
        for gated in ["/ops", "/driver", "/site/ops.js", "/site/driver.js", "/twin/index.html", "/poc/dashboard/data.js"]:
            s, _, h = call(anon, self.base, "GET", gated)
            self.assertEqual(s, 303, gated); self.assertTrue(h["Location"].startswith("/login"), gated)

    def test_etag_and_gzip(self):
        anon = client()
        s, body, h = call(anon, self.base, "GET", "/site/site.css", headers={"Accept-Encoding": "gzip"})
        self.assertEqual(h["Content-Encoding"], "gzip"); self.assertIn(b"--ink", body)
        s, _, h2 = call(anon, self.base, "GET", "/site/site.css", headers={"If-None-Match": h["ETag"]})
        self.assertEqual(s, 304)

    # ------------------------------------------------------------ auth
    def test_login_roles_and_sessions(self):
        anon = client()
        self.assertEqual(login(anon, self.base, "dispatcher", "wrong-password-xx")[0], 401)
        self.assertEqual(login(anon, self.base, "nobody", DISPATCH_PW)[0], 401)
        drv = client()
        s, _, h = login(drv, self.base, "driver", DRIVER_PW, nxt="/ops")
        self.assertEqual((s, h["Location"]), (303, "/driver"), "drivers land on the driver app")
        self.assertIn("HttpOnly", h["Set-Cookie"]); self.assertIn("SameSite=Lax", h["Set-Cookie"])
        dsp = self.staff()
        self.assertEqual(call(anon, self.base, "GET", "/api/bookings")[0], 401)
        self.assertEqual(call(drv, self.base, "GET", "/api/bookings")[0], 200)
        self.assertEqual(call(drv, self.base, "GET", "/driver")[0], 200)
        self.assertEqual(call(drv, self.base, "GET", "/ops")[0], 403, "driver gets a clear 403 page, not a redirect loop")
        self.assertEqual(call(drv, self.base, "GET", "/api/analytics")[0], 403)
        self.assertEqual(call(dsp, self.base, "GET", "/ops")[0], 200)
        self.assertEqual(call(dsp, self.base, "GET", "/twin/index.html")[0], 200)
        self.assertEqual(call(dsp, self.base, "GET", "/api/me")[1]["role"], "admin", "bootstrap dispatcher account is an admin")
        # logout revokes the server-side session (a copied cookie stops working)
        self.assertEqual(call(drv, self.base, "GET", "/logout")[0], 303)
        self.assertEqual(call(drv, self.base, "GET", "/api/bookings")[0], 401)

    def test_keepalive_connection_never_leaks_identity(self):
        """CloudFront reuses one origin connection for many viewers: identity must be per request, not per connection."""
        import http.client
        jar = http.cookiejar.CookieJar()
        op = urllib.request.build_opener(NoRedirect, urllib.request.HTTPCookieProcessor(jar))
        login(op, self.base, "dispatcher", DISPATCH_PW)
        cookie = "ecotrace_s=" + next(c.value for c in jar if c.name == "ecotrace_s")
        conn = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1], timeout=5)
        seen = []
        for hdrs in ({"Cookie": cookie}, {}, {"Cookie": cookie}, {}):
            conn.request("GET", "/api/me", headers=hdrs)
            r = conn.getresponse()
            seen.append(json.loads(r.read())["role"])
        conn.close()
        self.assertEqual(seen, ["admin", "public", "admin", "public"])

    def test_forged_cookie_rejected(self):
        req = urllib.request.Request(self.base + "/api/bookings", headers={"Cookie": "ecotrace_s=dispatcher.9999999999.deadbeef"})
        with self.assertRaises(urllib.error.HTTPError) as cm:
            client().open(req, timeout=5)
        self.assertEqual(cm.exception.code, 401)

    def test_passwords_are_hashed(self):
        c = sqlite3.connect(server.DB_PATH)
        hashes = [r[0] for r in c.execute("SELECT pw_hash FROM users")]
        c.close()
        self.assertTrue(hashes and all(h.startswith("scrypt$") and DISPATCH_PW not in h for h in hashes))

    def test_team_management(self):
        admin = self.staff()
        self.assertEqual(call(admin, self.base, "POST", "/api/users", {"username": "Bad Name", "role": "driver", "password": "x" * 12})[0], 400)
        self.assertEqual(call(admin, self.base, "POST", "/api/users", {"username": "ravi.k", "role": "driver", "password": "short"})[0], 400)
        self.assertEqual(call(admin, self.base, "POST", "/api/users", {"username": "ravi.k", "role": "driver", "password": "ravi-temp-pass-1"})[0], 201)
        self.assertEqual(call(admin, self.base, "POST", "/api/users", {"username": "ravi.k", "role": "driver", "password": "ravi-temp-pass-1"})[0], 409)
        ravi = self.staff("ravi.k", "ravi-temp-pass-1")
        self.assertEqual(call(ravi, self.base, "GET", "/api/users")[0], 403)
        uid = next(u["id"] for u in call(admin, self.base, "GET", "/api/users")[1] if u["username"] == "ravi.k")
        self.assertEqual(call(admin, self.base, "PATCH", f"/api/users/{uid}", {"disabled": True})[0], 200)
        self.assertEqual(call(ravi, self.base, "GET", "/api/bookings")[0], 401, "disabling signs the user out")
        self.assertEqual(login(client(), self.base, "ravi.k", "ravi-temp-pass-1")[0], 401)
        me = next(u["id"] for u in call(admin, self.base, "GET", "/api/users")[1] if u["username"] == "dispatcher")
        self.assertEqual(call(admin, self.base, "PATCH", f"/api/users/{me}", {"disabled": True})[0], 400, "cannot lock yourself out")
        self.assertTrue(any(e["kind"] == "user-updated" and e["actor"] == "dispatcher" for e in call(admin, self.base, "GET", "/api/events")[1]))

    # ------------------------------------------------------------ bookings
    def test_validation(self):
        anon = client()
        for b in [dict(BOOKING, lat=999), dict(BOOKING, devices={"Toaster": 1}), dict(BOOKING, devices={"Mobile phones": 0}),
                  dict(BOOKING, slot="midnight"), dict(BOOKING, lat="32.7"), dict(BOOKING, lat=float("nan"))]:
            server._rate.clear()   # rejected attempts count towards the per-IP limit too
            self.assertEqual(call(anon, self.base, "POST", "/api/bookings", json.dumps(b).encode())[0], 400, b)
        self.assertEqual(call(anon, self.base, "POST", "/api/bookings", b"lat=1", ctype="application/x-www-form-urlencoded")[0], 400,
                         "form posts are refused (CSRF)")

    def test_full_lifecycle_certificate_and_verify(self):
        mine = self.book()
        self.assertEqual(mine["area"], "PIN 180001")
        anon, drv, dsp = client(), self.staff("driver", DRIVER_PW), self.staff()
        q = f"?t={mine['token']}"
        self.assertEqual(call(anon, self.base, "GET", f"/api/public/bookings/{mine['id']}?t=wrong")[0], 404)
        s, pub, _ = call(anon, self.base, "GET", f"/api/public/bookings/{mine['id']}{q}")
        self.assertEqual(s, 200)
        for k in ("lat", "lon", "note", "collectedBy", "area"):
            self.assertNotIn(k, pub)
        self.assertEqual(call(anon, self.base, "GET", f"/api/public/bookings/{mine['id']}/certificate.pdf{q}")[0], 409, "no record before collection")

        events = []
        def listen():
            url = f"{self.base}/api/public/stream?b={mine['id']}&t={urllib.parse.quote(mine['token'])}"
            with urllib.request.urlopen(url, timeout=10) as r:
                ev = None
                for raw in r:
                    line = raw.decode().strip()
                    if line.startswith("event:"):
                        ev = line[6:].strip()
                    if line.startswith("data:") and ev in ("booking", "van"):
                        events.append((ev, json.loads(line[5:])))
                    if len([e for e in events if e[0] == "booking"]) >= 2:
                        return
        t = threading.Thread(target=listen, daemon=True); t.start(); time.sleep(0.5)
        other = self.book(lat=32.70)
        call(drv, self.base, "PATCH", f"/api/bookings/{other['id']}", {"status": "assigned", "van": 1, "source": "driver"})
        call(drv, self.base, "PATCH", f"/api/bookings/{mine['id']}", {"status": "assigned", "van": 2, "source": "driver"})
        call(drv, self.base, "POST", "/api/vans/1/position", {"lat": 32.71, "lon": 74.85})   # other van: must not leak
        call(drv, self.base, "POST", "/api/vans/2/position", {"lat": 32.72, "lon": 74.86})
        s, col, _ = call(drv, self.base, "POST", f"/api/bookings/{mine['id']}/collect",
                         {"weightKg": 3.4, "devices": {"Mobile phones": 2, "Chargers / Earphones / Cables": 2}})
        self.assertEqual(s, 200, col)
        t.join(5)
        kinds = [e[0] for e in events]
        self.assertEqual([e[1]["status"] for e in events if e[0] == "booking"], ["assigned", "collected"])
        self.assertEqual(kinds.count("van"), 1, "resident sees only their own van")
        van_ev = next(e[1] for e in events if e[0] == "van")
        self.assertIn("etaMin", van_ev); self.assertNotIn("van", van_ev)
        self.assertTrue(all("lat" not in e[1] for e in events if e[0] == "booking"))

        self.assertEqual(col["status"], "collected"); self.assertEqual(col["weightKg"], 3.4); self.assertEqual(col["collectedBy"], "driver")
        self.assertEqual(col["devices"]["Chargers / Earphones / Cables"], 2, "crew-corrected counts saved")
        self.assertEqual(col["wipeStatus"], "pending")
        cert = col["certNo"]
        self.assertRegex(cert, r"^ET-[0-9A-F]{6}-[0-9A-F]{8}$")
        self.assertEqual(call(drv, self.base, "POST", f"/api/bookings/{mine['id']}/wipe", {"method": "magic"})[0], 400)
        s, w, _ = call(drv, self.base, "POST", f"/api/bookings/{mine['id']}/wipe", {"method": "factory-reset"})
        self.assertEqual((s, w["wipeStatus"]), (200, "done"))
        self.assertEqual(call(drv, self.base, "POST", f"/api/bookings/{mine['id']}/wipe", {"method": "factory-reset"})[0], 409)

        s, pdf, h = call(anon, self.base, "GET", f"/api/public/bookings/{mine['id']}/certificate.pdf{q}")
        self.assertEqual((s, h["Content-Type"]), (200, "application/pdf"))
        self.assertTrue(pdf.startswith(b"%PDF-1.4") and pdf.rstrip().endswith(b"%%EOF"))
        s, v, _ = call(anon, self.base, "GET", f"/api/public/verify/{cert}")
        self.assertTrue(v["valid"]); self.assertEqual(v["wipeStatus"], "done"); self.assertNotIn("lat", v)
        forged = cert[:-1] + ("0" if cert[-1] != "0" else "1")
        self.assertFalse(call(anon, self.base, "GET", f"/api/public/verify/{forged}")[1]["valid"])

        # hand-over manifest
        self.assertEqual(call(dsp, self.base, "POST", "/api/manifests", {"bookingIds": [other["id"]], "recycler": "X Recyclers"})[0], 409,
                         "only collected bookings can be handed over")
        s, man, _ = call(dsp, self.base, "POST", "/api/manifests", {"bookingIds": [mine["id"]], "recycler": "Green Loop Recyclers Pvt Ltd", "recyclerReg": "REG-123"})
        self.assertEqual(s, 201, man); self.assertEqual(man["totalKg"], 3.4)
        s, pdf, _ = call(dsp, self.base, "GET", f"/api/manifests/{man['id']}.pdf")
        self.assertEqual(s, 200); self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertEqual(call(anon, self.base, "GET", f"/api/public/verify/{cert}")[1]["handedOver"]["recycler"], "Green Loop Recyclers Pvt Ltd")
        self.assertEqual(call(drv, self.base, "GET", f"/api/manifests/{man['id']}.pdf")[0], 403)

        # analytics + public stats + CSV
        a = call(dsp, self.base, "GET", "/api/analytics")[1]
        self.assertGreaterEqual(a["totals"]["collected"], 1); self.assertGreaterEqual(a["totals"]["kgCollected"], 3.4)
        self.assertEqual(len(a["byDay"]), 30)
        st = call(anon, self.base, "GET", "/api/public/stats")[1]
        self.assertGreaterEqual(st["pickupsCompleted"], 1); self.assertEqual(set(st), {"pickupsCompleted", "devicesCollected", "kgCollected", "wipesDone", "since"})
        s, csvb, h = call(dsp, self.base, "GET", "/api/export/bookings.csv")
        self.assertEqual(s, 200); self.assertIn("attachment", h["Content-Disposition"]); self.assertIn(mine["id"].encode(), csvb)
        self.assertEqual(call(drv, self.base, "GET", "/api/export/bookings.csv")[0], 403)

    def test_csv_formula_injection_neutralised(self):
        b = self.book(note="=HYPERLINK(\"http://evil\")")
        dsp = self.staff()
        csvb = call(dsp, self.base, "GET", "/api/export/bookings.csv")[1].decode("utf-8-sig")
        row = next(line for line in csvb.splitlines() if line.startswith(b["id"]))
        self.assertIn("'=HYPERLINK", row)

    def test_resident_cancel_and_state_rules(self):
        b = self.book()
        anon, dsp = client(), self.staff()
        q = f"?t={b['token']}"
        s, out, _ = call(anon, self.base, "POST", f"/api/public/bookings/{b['id']}/cancel{q}", {})
        self.assertEqual((s, out["status"]), (200, "cancelled"))
        self.assertEqual(call(anon, self.base, "POST", f"/api/public/bookings/{b['id']}/cancel{q}", {})[0], 409)
        self.assertEqual(call(dsp, self.base, "POST", f"/api/bookings/{b['id']}/collect", {})[0], 409)
        self.assertEqual(call(dsp, self.base, "PATCH", f"/api/bookings/{b['id']}", {"status": "assigned", "van": 1})[0], 400)
        b2 = self.book(dataDeletion=False)
        drv = self.staff("driver", DRIVER_PW)
        self.assertEqual(call(drv, self.base, "POST", f"/api/bookings/{b2['id']}/cancel", {"reason": "test"})[0], 403, "drivers can't cancel")
        self.assertEqual(call(drv, self.base, "POST", f"/api/bookings/{b2['id']}/collect", {"wipeMethod": "factory-reset"})[0], 400,
                         "no wipe on a booking that did not ask for one")
        self.assertEqual(call(dsp, self.base, "POST", f"/api/bookings/{b2['id']}/cancel", {"reason": "outside service area"})[1]["cancelReason"], "outside service area")

    def test_twin_patch_compatibility(self):
        b = self.book()
        dsp = self.staff()
        s, out, _ = call(dsp, self.base, "PATCH", f"/api/bookings/{b['id']}", {"status": "assigned", "van": 3, "etaMin": 12, "source": "twin"})
        self.assertEqual((s, out["assignedBy"]), (200, "twin"))
        s, out, _ = call(dsp, self.base, "PATCH", f"/api/bookings/{b['id']}", {"status": "collected", "van": 3, "source": "twin"})
        self.assertEqual(out["status"], "collected"); self.assertTrue(out["certNo"])

    def test_rate_limit(self):
        anon = client()
        codes = [call(anon, self.base, "POST", "/api/bookings", BOOKING)[0] for _ in range(6)]
        self.assertEqual(codes[:5], [201] * 5); self.assertEqual(codes[5], 429)

    def test_login_rate_limit(self):
        codes = [login(client(), self.base, "dispatcher", "nope-nope-nope")[0] for _ in range(11)]
        self.assertEqual(codes[-1], 429)

    def test_origin_secret(self):
        server.CONFIG["origin_secret"] = "s3cret-header-value"
        anon = client()
        self.assertEqual(call(anon, self.base, "GET", "/book")[0], 403)
        self.assertEqual(call(anon, self.base, "GET", "/book", headers={"X-Origin-Verify": "s3cret-header-value"})[0], 200)

    def test_health_and_reset_admin_only(self):
        h = call(client(), self.base, "GET", "/api/health")[1]
        self.assertTrue(h["ok"]); self.assertIn("version", h)
        drv, dsp = self.staff("driver", DRIVER_PW), self.staff()
        self.assertEqual(call(drv, self.base, "POST", "/api/reset", {"confirm": "RESET"})[0], 403)
        self.assertEqual(call(dsp, self.base, "POST", "/api/reset", {"confirm": "nope"})[0], 400)
        self.assertEqual(call(dsp, self.base, "POST", "/api/reset", {"confirm": "RESET"})[0], 200)
        self.assertEqual(call(dsp, self.base, "GET", "/api/bookings")[1], [])
        self.assertEqual(call(dsp, self.base, "GET", "/api/system")[0], 200)


class MigrationTest(unittest.TestCase):
    def test_v03_database_upgrades_in_place(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "old.db"
            c = sqlite3.connect(p)
            if True:
                c.executescript("""CREATE TABLE bookings (id TEXT PRIMARY KEY, created_at REAL NOT NULL, updated_at REAL NOT NULL,
                    lat REAL NOT NULL, lon REAL NOT NULL, devices TEXT NOT NULL, data_deletion INTEGER NOT NULL,
                    slot TEXT NOT NULL, note TEXT NOT NULL, status TEXT NOT NULL, van INTEGER, eta_min REAL);
                    CREATE TABLE vans (van INTEGER PRIMARY KEY, lat REAL NOT NULL, lon REAL NOT NULL, heading REAL, speed REAL, updated_at REAL NOT NULL);
                    CREATE TABLE events (id INTEGER PRIMARY KEY AUTOINCREMENT, at REAL NOT NULL, kind TEXT NOT NULL, payload TEXT NOT NULL);
                    INSERT INTO bookings VALUES ('BAAAAAA', 1, 1, 32.7, 74.8, '{"Tablets": 1}', 1, 'any', '', 'pending', NULL, NULL);""")
                c.commit(); c.close()
            old = (server.DATA_DIR, server.DB_PATH)
            server.DATA_DIR, server.DB_PATH = Path(d), p
            try:
                server.init_db(); server.init_db()   # idempotent
                c = sqlite3.connect(p)
                self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0], len(server.MIGRATIONS))
                self.assertEqual(c.execute("SELECT wipe_status FROM bookings").fetchone()[0], "pending")
                c.close()
            finally:
                server.DATA_DIR, server.DB_PATH = old


if __name__ == "__main__":
    unittest.main()

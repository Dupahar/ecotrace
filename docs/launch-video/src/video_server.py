"""Local demo: EcoTrace server (local mode = admin) on :8799 with seeded demo data. Usage: python demo_server.py <project root>"""
import json, random, sys, threading, time, urllib.request
from pathlib import Path
root = Path(sys.argv[1]); sys.path.insert(0, str(root / "twin"))
import os; os.environ["ECOTRACE_DATA_DIR"] = str(Path(os.environ["TEMP"]) / "etvideo" / "data")
import server
server.DATA_DIR = Path(os.environ["ECOTRACE_DATA_DIR"]); server.DB_PATH = server.DATA_DIR / "ecotrace.db"
server.CONFIG["auth"] = False
server.init_db()
srv = server.Server(("127.0.0.1", 8799), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
B = "http://127.0.0.1:8799"
def call(m, p, body=None):
    server._rate.clear()
    r = urllib.request.Request(B + p, data=json.dumps(body).encode() if body is not None else None, method=m, headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(r).read())
random.seed(3)
anchors = json.load(open(root / "twin/data/anchors.json"))["anchors"][:6]
types = ["Laptops / Computers", "Chargers / Earphones / Cables", "Batteries / Power banks", "Televisions", "Tablets"]
ids = []
for i in range(12):
    a = random.choice(anchors)
    ids.append(call("POST", "/api/bookings", {"lat": a["lat"] + random.uniform(-.008, .008), "lon": a["lon"] + random.uniform(-.008, .008),
        "devices": {random.choice(types): random.randint(1, 3), "Mobile phones": random.randint(1, 2)}, "dataDeletion": i % 2 == 0,
        "slot": random.choice(["any", "morning", "evening"]), "note": "demo"}))
for b in ids[:7]:
    call("PATCH", f"/api/bookings/{b['id']}", {"status": "assigned", "van": 1 + (ids.index(b) % 2), "source": "ops"})
for b in ids[:5]:
    body = {"weightKg": round(random.uniform(1, 12), 1)}
    if b["dataDeletion"] and b is not ids[4]:
        body["wipeMethod"] = "factory-reset"
    call("POST", f"/api/bookings/{b['id']}/collect", body)
call("POST", "/api/manifests", {"bookingIds": [ids[0]["id"], ids[1]["id"]], "recycler": "Example Recyclers (demo)", "recyclerReg": "DEMO-1"})
call("POST", f"/api/bookings/{ids[11]['id']}/cancel", {"reason": "outside service area (demo)"})
call("POST", "/api/vans/2/position", {"lat": anchors[0]["lat"] + .004, "lon": anchors[0]["lon"] + .006})
(server.DATA_DIR / "track.json").write_text(json.dumps({"assigned": [ids[5]["id"], ids[5]["token"]], "collected": [ids[0]["id"], ids[0]["token"]],
                                                       "cert": ids[0]["id"]}))
print("READY", call("GET", "/api/public/stats"), flush=True)
while True:
    time.sleep(3600)

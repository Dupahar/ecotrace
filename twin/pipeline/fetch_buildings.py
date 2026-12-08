"""Fetch real building footprints for the twin's service area.

Steps
  1. Geocode the survey's PIN codes (OpenStreetMap Nominatim, 1 request/second, cached).
  2. Keep PINs within CLUSTER_KM of the most-responded PIN (same rule as the browser app).
  3. Download Microsoft Global ML Building Footprints tiles (zoom-9 quadkeys) covering the area.
     Source: https://github.com/microsoft/GlobalMLBuildingFootprints  · Licence: ODbL 1.0
  4. Keep buildings inside the area; store centroid, footprint area (m²) and height (if given).

Outputs (twin/data/)
  anchors.json     geocoded PIN anchors used by the app (so the browser does not need to geocode)
  buildings.json   compact building table for household placement and 3D rendering
  raw/             cached downloads (safe to delete)

Usage (from the project root):
  python twin/pipeline/fetch_buildings.py
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import math
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SURVEY = ROOT / "poc" / "data" / "survey_clean.json"
OUT = ROOT / "twin" / "data"
RAW = OUT / "raw"
UA = {"User-Agent": "EcoTrace-research-prototype/0.2 (building-footprint pipeline)"}
LINKS = "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv"
COUNTRY = "in"
LOCATION = "India"
CLUSTER_KM = 40
MARGIN_KM = 4        # extra margin around the PIN anchors
MIN_AREA_M2 = 15     # drop tiny artefacts


def km_between(a, b):
    kx = 111.32 * math.cos(math.radians(a[1]))
    return math.hypot((a[0] - b[0]) * kx, (a[1] - b[1]) * 110.574)


def http_get(url: str, timeout=120) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def geocode(pins: list[dict]) -> tuple[list[dict], list[dict]]:
    cache_file = OUT / "geocode_cache.json"
    cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}
    found, excluded = [], []
    for p in pins:
        pin = p["pin"]
        if pin not in cache:
            url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
                {"postalcode": pin, "countrycodes": COUNTRY, "format": "jsonv2", "limit": 1})
            res = json.loads(http_get(url, 60))
            cache[pin] = ({"lon": float(res[0]["lon"]), "lat": float(res[0]["lat"]), "label": res[0].get("display_name", pin)}
                          if res else None)
            cache_file.write_text(json.dumps(cache, indent=1, ensure_ascii=False), encoding="utf-8")
            time.sleep(1.1)  # Nominatim usage policy: max 1 request per second
        g = cache[pin]
        if g:
            found.append({"pin": pin, "weight": p["count"], **g, "source": "OpenStreetMap Nominatim"})
        else:
            excluded.append({"pin": pin, "reason": "not found by geocoder"})
    if not found:
        return [], excluded
    main = max(found, key=lambda a: a["weight"])
    anchors = []
    for f in found:
        d = km_between((main["lon"], main["lat"]), (f["lon"], f["lat"]))
        if d <= CLUSTER_KM:
            anchors.append(f)
        else:
            excluded.append({"pin": f["pin"], "reason": f"{round(d)} km from main cluster (limit {CLUSTER_KM} km)"})
    return anchors, excluded


def quadkey(lat, lon, z=9):
    x = (lon + 180) / 360
    s = math.sin(math.radians(lat))
    y = 0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)
    tx, ty = int(x * 2 ** z), int(y * 2 ** z)
    q = ""
    for i in range(z, 0, -1):
        m = 1 << (i - 1)
        q += str((1 if tx & m else 0) + (2 if ty & m else 0))
    return q


def polygon_stats(ring):
    """Centroid (lon, lat) and area (m²) of a lon/lat ring via local projection + shoelace."""
    lon0, lat0 = ring[0]
    kx, ky = 111320 * math.cos(math.radians(lat0)), 110574
    pts = [((x - lon0) * kx, (y - lat0) * ky) for x, y in ring]
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        c = x1 * y2 - x2 * y1
        a += c; cx += (x1 + x2) * c; cy += (y1 + y2) * c
    a *= 0.5
    if abs(a) < 1e-9:
        mx = sum(p[0] for p in pts) / len(pts); my = sum(p[1] for p in pts) / len(pts)
        return lon0 + mx / kx, lat0 + my / ky, 0.0
    cx /= (6 * a); cy /= (6 * a)
    return lon0 + cx / kx, lat0 + cy / ky, abs(a)


def main():
    OUT.mkdir(parents=True, exist_ok=True); RAW.mkdir(exist_ok=True)
    survey = json.loads(SURVEY.read_text(encoding="utf-8"))
    print(f"Geocoding {len(survey['pins'])} PIN codes via Nominatim (cached after first run)…")
    anchors, excluded = geocode(survey["pins"])
    if not anchors:
        sys.exit("No PIN codes could be geocoded; cannot define the service area.")
    for a in anchors:
        print(f"  anchor {a['pin']}  {a['lat']:.4f},{a['lon']:.4f}  ({a['weight']} responses)  {a['label'][:60]}")
    for x in excluded:
        print(f"  excluded {x['pin']}: {x['reason']}")

    lat_c = sum(a["lat"] for a in anchors) / len(anchors)
    dlat, dlon = MARGIN_KM / 110.574, MARGIN_KM / (111.32 * math.cos(math.radians(lat_c)))
    bbox = [min(a["lon"] for a in anchors) - dlon, min(a["lat"] for a in anchors) - dlat,
            max(a["lon"] for a in anchors) + dlon, max(a["lat"] for a in anchors) + dlat]
    print("Service-area bbox (lon/lat):", [round(v, 4) for v in bbox])

    links = list(csv.DictReader(io.StringIO(http_get(LINKS).decode("utf-8"))))
    qks = {quadkey(lat, lon) for lat in (bbox[1], bbox[3]) for lon in (bbox[0], bbox[2])}
    files = [r for r in links if r["Location"] == LOCATION and r["QuadKey"] in qks]
    print(f"Quadkeys {sorted(qks)} -> {len(files)} file(s): {[f['Size'] for f in files]}")

    rows, kept_heights = [], 0
    for f in files:
        cache = RAW / f"{LOCATION}_{f['QuadKey']}.csv.gz"
        if not cache.exists():
            print(f"  downloading {f['Size']} …", flush=True)
            cache.write_bytes(http_get(f["Url"], 600))
        with gzip.open(cache, "rt", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                feat = json.loads(line)
                geom = feat.get("geometry") or {}
                if geom.get("type") != "Polygon":
                    continue
                ring = geom["coordinates"][0]
                lon, lat, area = polygon_stats(ring[:-1] if ring[0] == ring[-1] else ring)
                if not (bbox[0] <= lon <= bbox[2] and bbox[1] <= lat <= bbox[3]) or area < MIN_AREA_M2:
                    continue
                h = (feat.get("properties") or {}).get("height", -1)
                h = h if isinstance(h, (int, float)) and h > 0 else -1
                kept_heights += h > 0
                rows.append((round(lon * 1e5), round(lat * 1e5), round(area), round(h * 10) if h > 0 else -1))

    flat = [v for r in rows for v in r]
    payload = {
        "meta": {
            "source": "Microsoft Global ML Building Footprints",
            "source_url": "https://github.com/microsoft/GlobalMLBuildingFootprints",
            "licence": "ODbL 1.0 (Open Data Commons Open Database License)",
            "files": [f["Url"] for f in files],
            "bbox": bbox, "count": len(rows), "with_height": kept_heights,
            "fields": ["lon*1e5", "lat*1e5", "area_m2", "height_dm (-1 = unknown)"],
            "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        },
        "b": flat,
    }
    (OUT / "buildings.json").write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    (OUT / "anchors.json").write_text(json.dumps({"anchors": anchors, "excluded": excluded, "cluster_km": CLUSTER_KM,
                                                  "provider": "OpenStreetMap Nominatim (pipeline)"}, indent=1, ensure_ascii=False), encoding="utf-8")
    areas = sorted(r[2] for r in rows)
    print(f"Kept {len(rows):,} buildings ({kept_heights:,} with height). "
          f"Median footprint {areas[len(areas)//2] if areas else 0} m². Wrote twin/data/buildings.json and anchors.json")


if __name__ == "__main__":
    main()

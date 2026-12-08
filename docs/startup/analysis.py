"""Startup-research analytics derived from the cleaned survey (poc/data/survey_clean.json).

Every number in the startup report that comes from the survey is computed here and written to
docs/startup/analysis.json, so the report can be regenerated when new responses arrive.

Run from the project root:  python docs/startup/analysis.py
Standard library only.
"""
from __future__ import annotations

import json
import math
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = json.loads((ROOT / "poc" / "data" / "survey_clean.json").read_text(encoding="utf-8"))
GEO = json.loads((ROOT / "twin" / "data" / "geocode_cache.json").read_text(encoding="utf-8"))
REC = D["records"]
N = len(REC)
Z = 1.96
SEED = 42
BOOT = 5000


def wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def prop(k: int, n: int) -> dict:
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "share": k / n if n else 0.0, "ci_low": lo, "ci_high": hi}


# ---------------------------------------------------------------- definitions (stated in the report)
WILLING = {"Definitely yes", "Probably yes"}
STORES_ANY = {"1–2", "3–5", "6–10", "More than 10"}
STORES_3PLUS = {"3–5", "6–10", "More than 10"}
# Midpoints used to turn the banded answer into a device count. "More than 10" has no upper bound:
# 12 is an ASSUMPTION, tested at 11 and 15 below. "Not sure" is excluded from the mean.
MIDPOINT = {"None": 0.0, "1–2": 1.5, "3–5": 4.0, "6–10": 8.0, "More than 10": 12.0}


def wants_doorstep(r: dict) -> bool:
    return r["channel"] == "Free doorstep pickup" or r["distance"] == "Prefer doorstep pickup"


def is_willing(r):
    return r["willingness"] in WILLING


def stores_any(r):
    return r["stored"] in STORES_ANY


out: dict = {"n": N, "meta": D["meta"], "definitions": {
    "willing": "Answered 'Definitely yes' or 'Probably yes' to using a free, authorised local service",
    "stores_any": "Reported 1 or more unused/damaged devices stored at home ('Not sure' and 'None' excluded)",
    "wants_doorstep": "Chose 'Free doorstep pickup' as preferred method OR 'Prefer doorstep pickup' as travel distance",
    "midpoints": MIDPOINT,
}}

# ---------------------------------------------------------------- 1. demand funnel
f1 = [r for r in REC if stores_any(r)]
f2 = [r for r in f1 if is_willing(r)]
f3 = [r for r in f2 if wants_doorstep(r)]
f3_def = [r for r in f3 if r["willingness"] == "Definitely yes"]
out["funnel"] = [
    {"step": "All respondents", **prop(N, N)},
    {"step": "Store at least one unused device", **prop(len(f1), N)},
    {"step": "…and would use a free authorised service (definitely/probably)", **prop(len(f2), N)},
    {"step": "…and want doorstep pickup", **prop(len(f3), N)},
    {"step": "…and answered 'Definitely yes'", **prop(len(f3_def), N)},
]

# ---------------------------------------------------------------- 2. stock of stored devices
known = [r for r in REC if r["stored"] in MIDPOINT]


def mean_devices(rows, top=12.0):
    mp = dict(MIDPOINT, **{"More than 10": top})
    return sum(mp[r["stored"]] for r in rows) / len(rows)


rng = random.Random(SEED)
boot = sorted(mean_devices([rng.choice(known) for _ in known]) for _ in range(BOOT))
q = lambda p: boot[min(len(boot) - 1, round(p * (len(boot) - 1)))]
out["stored_devices"] = {
    "n_known": len(known), "n_not_sure": N - len(known),
    "band_counts": dict(Counter(r["stored"] for r in REC)),
    "mean": mean_devices(known), "boot_p2_5": q(0.025), "boot_p97_5": q(0.975), "bootstrap_samples": BOOT, "seed": SEED,
    "mean_if_top_11": mean_devices(known, 11.0), "mean_if_top_15": mean_devices(known, 15.0),
    "calc": " + ".join(f"{Counter(r['stored'] for r in known)[b]}×{v:g}" for b, v in MIDPOINT.items())
            + f" = {sum(MIDPOINT[r['stored']] for r in known):g}; ÷ {len(known)}",
}

# ---------------------------------------------------------------- 3. segments / cross-tabs


def xtab(rows, pred):
    k = sum(1 for r in rows if pred(r))
    return prop(k, len(rows))


fam_hi = [r for r in REC if r["familiarity"] in ("Very familiar", "Somewhat familiar")]
fam_lo = [r for r in REC if r["familiarity"] not in ("Very familiar", "Somewhat familiar")]
privacy = [r for r in REC if r["barrier"] == "I am concerned about personal data"]
nonpriv = [r for r in REC if r["barrier"] != "I am concerned about personal data"]
door = [r for r in REC if wants_doorstep(r)]
st3 = [r for r in REC if r["stored"] in STORES_3PLUS]
st_lo = [r for r in REC if r["stored"] in ("None", "1–2")]
out["segments"] = {
    "willing_by_familiarity": {"familiar": xtab(fam_hi, is_willing), "less_familiar": xtab(fam_lo, is_willing)},
    "privacy_barrier_group": {
        "size": prop(len(privacy), N),
        "motivator_data_deletion": xtab(privacy, lambda r: "Secure personal data deletion" in r["motivators"]),
        "feature_data_deletion": xtab(privacy, lambda r: "Secure data deletion confirmation" in r["features"]),
        "willing": xtab(privacy, is_willing),
    },
    "nonprivacy_group": {
        "motivator_data_deletion": xtab(nonpriv, lambda r: "Secure personal data deletion" in r["motivators"]),
        "feature_data_deletion": xtab(nonpriv, lambda r: "Secure data deletion confirmation" in r["features"]),
    },
    "wants_doorstep": prop(len(door), N),
    "doorstep_by_stock": {"stores_3plus": xtab(st3, wants_doorstep), "stores_0_2": xtab(st_lo, wants_doorstep)},
    "cash_motivated": xtab(REC, lambda r: "Instant cash / UPI payment" in r["motivators"]),
    "cash_or_exchange": xtab(REC, lambda r: bool({"Instant cash / UPI payment", "Exchange offers or shopping discounts"} & set(r["motivators"]))),
    "value_estimate_feature": xtab(REC, lambda r: "Estimate the value of old devices" in r["features"]),
}

# ---------------------------------------------------------------- 4. current disposal channels (competition)
habits = Counter(h for r in REC for h in r["habits"])
out["current_channels"] = {
    "informal_or_resale": xtab(REC, lambda r: bool({"Sell to scrap dealers", "Sell to second-hand buyers"} & set(r["habits"]))),
    "scrap_dealers": xtab(REC, lambda r: "Sell to scrap dealers" in r["habits"]),
    "authorised": xtab(REC, lambda r: "Give to authorised recyclers" in r["habits"]),
    "bin": xtab(REC, lambda r: "Throw away with regular waste" in r["habits"]),
    "keep": xtab(REC, lambda r: "Keep them at home" in r["habits"]),
    "retail_exchange": xtab(REC, lambda r: "Exchange while buying new products" in r["habits"]),
    "counts": dict(habits.most_common()),
}

# ---------------------------------------------------------------- 5. robustness: multi-select over the limit
over = {q_["id"] for q_ in D["quality"] if q_["field"] in ("motivators", "features")}
clean = [r for r in REC if r["id"] not in over]
rob = {}
for key, label in (("motivators", "Free doorstep collection"), ("motivators", "Instant cash / UPI payment"),
                   ("motivators", "Secure personal data deletion"), ("features", "Book doorstep collection"),
                   ("features", "Locate nearest collection centre"), ("features", "Secure data deletion confirmation")):
    rob[f"{key}: {label}"] = {"all": xtab(REC, lambda r: label in r[key]), "within_limit_only": xtab(clean, lambda r: label in r[key])}
out["robustness_multiselect"] = {"respondents_over_limit": len(over), "rows": rob}

# ---------------------------------------------------------------- 6. geography (from geocoder labels)
def district(pin):
    g = GEO.get(pin)
    if not g:
        return "Not geocoded / invalid PIN"
    parts = [p.strip() for p in g["label"].split(",")]
    dist = next((p for p in parts if p.endswith("district")), None)
    state = parts[-2] if len(parts) >= 2 else "?"
    return f"{dist}, {state}" if dist else state


geo = Counter(district(r["pin"]) for r in REC)
out["geography"] = {"by_district": dict(geo.most_common()),
                    "jammu_district": prop(geo.get("Jammu district, Jammu and Kashmir", 0), N),
                    "jk_total": prop(sum(v for k, v in geo.items() if k.endswith("Jammu and Kashmir")), N),
                    "source": "OpenStreetMap Nominatim labels cached in twin/data/geocode_cache.json"}

# ---------------------------------------------------------------- 7. collection pace
days = Counter(r["timestamp"][:10] for r in REC if r["timestamp"])
out["collection"] = {"per_day": dict(sorted(days.items())), "first": D["meta"]["first_response"],
                     "last": D["meta"]["last_response"], "target_n": D["meta"]["target_n"]}

(Path(__file__).parent / "analysis.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

# console summary
print(f"n = {N}")
for s in out["funnel"]:
    print(f"  {s['step']:<70} {s['k']:>3}  {100*s['share']:5.1f}%  CI {100*s['ci_low']:.1f}–{100*s['ci_high']:.1f}")
sd = out["stored_devices"]
print(f"stored devices/household: mean {sd['mean']:.2f} (bootstrap 95% {sd['boot_p2_5']:.2f}–{sd['boot_p97_5']:.2f}); "
      f"top band 11→{sd['mean_if_top_11']:.2f}, 15→{sd['mean_if_top_15']:.2f}; {sd['calc']}")
print(json.dumps(out["segments"], indent=0)[:2500])
print("channels", {k: (v['k'], round(100*v['share'], 1)) for k, v in out["current_channels"].items() if k != "counts"})
print("robust", {k: (round(100*v['all']['share'], 1), round(100*v['within_limit_only']['share'], 1), v['within_limit_only']['n']) for k, v in rob.items()})
print("geo", out["geography"]["by_district"])
print("days", out["collection"]["per_day"])

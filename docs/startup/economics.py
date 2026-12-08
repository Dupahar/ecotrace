"""Unit economics for one doorstep-collection van in Jammu (startup report, section 6).

Every input is tagged with its provenance:
  CITED   - taken from a named external source (listed in SOURCES)
  MODEL   - output of the Digital Twin (docs/startup/ops.json), itself driven by labelled assumptions
  SURVEY  - computed from the 76 survey responses (docs/startup/analysis.json)
  ASSUMED - placeholder chosen by the team; must be replaced by a quote or pilot measurement

The model deliberately does NOT assume a price at which recyclers buy collected e-waste (no verified
source was found). Instead it computes the break-even "net margin per kg" (recycler price minus what is
paid to the household) and compares it with cited reference prices.

Run from the project root:  python docs/startup/economics.py   -> docs/startup/economics.json
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OPS = json.loads((HERE / "ops.json").read_text(encoding="utf-8"))

SOURCES = {
    "wage": "J&K Labour & Employment Dept., S.O. 513 (Official Gazette, 12 Oct 2022), in force 17 Oct 2022: "
            "unskilled ₹311/day, semi-skilled ₹400/day. A 2024 revision is reported (News On AIR, 4 Feb 2026) "
            "but its rupee rates could not be verified.",
    "vehicle": "Mahindra Treo Zor Delivery Van, ex-showroom ₹3,48,448 (DriveSpark listing, accessed 7 Dec 2026; "
               "indicative, city not stated). Payload 550 kg, range 125 km (Mahindra press release, 29 Oct 2020).",
    "scrap_rate": "The Kabadiwala, Delhi rate card: 'E-waste: ₹20/kg' paid to households (accessed 7 Dec 2026; undated page).",
}

# ---------------------------------------------------------------- inputs
P = {
    "driver_wage_day":   (400, "CITED", "J&K minimum wage, semi-skilled (2022 notification)"),
    "helper_wage_day":   (311, "CITED", "J&K minimum wage, unskilled (2022 notification)"),
    "wage_multiplier":   (1.5, "ASSUMED", "pay above the statutory minimum for retention; also covers the unverified 2024 revision"),
    "vehicle_price":     (348448, "CITED", "Treo Zor delivery van, ex-showroom (indicative)"),
    "vehicle_life_days": (5 * 300, "ASSUMED", "5 years × 300 operating days, straight-line, no resale value, no financing cost"),
    "vehicle_fixed_day": (150, "ASSUMED", "insurance, maintenance, parking, permits (₹/day)"),
    "energy_per_km":     (1.0, "ASSUMED", "electricity cost per km for an electric 3-wheeler (₹/km)"),
    "phone_misc_day":    (50, "ASSUMED", "driver phone/data, packing material, sundries (₹/day)"),
    "linehaul_per_kg":   (4.0, "ASSUMED", "aggregation + truck freight from Jammu to a registered recycler outside J&K "
                                          "(no recycler is registered in J&K per CPCB, 31 Oct 2025); ₹/kg — get freight quotes"),
}


def daily_fixed(p: dict, wage_mult: float | None = None) -> float:
    m = p["wage_multiplier"][0] if wage_mult is None else wage_mult
    return ((p["driver_wage_day"][0] + p["helper_wage_day"][0]) * m
            + p["vehicle_price"][0] / p["vehicle_life_days"][0]
            + p["vehicle_fixed_day"][0] + p["phone_misc_day"][0])


LINEHAUL = P["linehaul_per_kg"][0]


def breakeven_margin(pickups_day: float, kg_per_pickup: float, km_per_pickup: float, fixed_day: float,
                     energy_km: float, linehaul: float = LINEHAUL) -> float:
    """Net margin per kg (recycler price − household payout) at which one van covers its own costs,
    including the line-haul to an out-of-UT recycler."""
    cost = fixed_day + energy_km * km_per_pickup * pickups_day
    return cost / (pickups_day * kg_per_pickup) + linehaul


base_run = next(r for r in OPS["runs"] if r["vans"] == 2 and r["pScale"] == 1.0)
fixed = daily_fixed(P)
out = {
    "inputs": {k: {"value": v, "status": s, "note": n} for k, (v, s, n) in P.items()},
    "sources": SOURCES,
    "daily_fixed_cost": fixed,
    "daily_fixed_calc": (f"({P['driver_wage_day'][0]} + {P['helper_wage_day'][0]}) × {P['wage_multiplier'][0]} wages "
                         f"+ {P['vehicle_price'][0]:,} ÷ {P['vehicle_life_days'][0]} vehicle "
                         f"+ {P['vehicle_fixed_day'][0]} vehicle running + {P['phone_misc_day'][0]} misc = ₹{fixed:,.0f}/day"),
    "daily_fixed_cost_at_min_wage": daily_fixed(P, 1.0),
    "base_model_run": base_run,
}

# Grid: pickups per van-day × kg per pickup (MODEL value plus lighter mixes, since kg/pickup is driven by an
# assumed 45 kg per large appliance).
km = base_run["kmPerPickup"]
grid = []
for pickups in (10, 15, round(base_run["pickupsPerVanDay"], 1), 30):
    for kg in (5, 10, 20, round(base_run["kgPerPickup"], 1)):
        grid.append({"pickups_day": pickups, "kg_per_pickup": kg,
                     "breakeven_margin_per_kg": breakeven_margin(pickups, kg, km, fixed, P["energy_per_km"][0]),
                     "kg_per_day": pickups * kg})
out["grid"] = grid
out["km_per_pickup_used"] = km
out["breakeven_formula"] = ("m* = (F + e × d × P) ÷ (P × w) + h, where F = daily fixed cost, e = energy ₹/km, d = km per pickup, "
                            "P = pickups per van-day, w = kg per pickup, h = line-haul ₹/kg")

# Headline: base model run, and a deliberately pessimistic case (half the conversion, lighter loads).
pess = next(r for r in OPS["runs"] if r["vans"] == 2 and r["pScale"] == 0.5)
out["headline"] = {
    "base": {"pickups_day": base_run["pickupsPerVanDay"], "kg_per_pickup": base_run["kgPerPickup"], "km_per_pickup": km,
             "margin": breakeven_margin(base_run["pickupsPerVanDay"], base_run["kgPerPickup"], km, fixed, P["energy_per_km"][0])},
    "pessimistic": {"pickups_day": pess["pickupsPerVanDay"], "kg_per_pickup": 10, "km_per_pickup": pess["kmPerPickup"],
                    "margin": breakeven_margin(pess["pickupsPerVanDay"], 10, pess["kmPerPickup"], fixed, P["energy_per_km"][0])},
}

# Pilot budget (90 days, 1 van). Only cost lines that follow from the inputs above; other lines are left for the team.
days = 90
out["pilot_90d_one_van"] = {
    "operating_days": round(days * 300 / 365),
    "crew_vehicle_misc": fixed * round(days * 300 / 365),
    "vehicle_purchase_if_bought": P["vehicle_price"][0],
    "calc": f"₹{fixed:,.0f}/day × {round(days * 300 / 365)} operating days (300 of 365 days)",
}

(HERE / "economics.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(out["daily_fixed_calc"])
for k, h in out["headline"].items():
    print(f"{k}: {h['pickups_day']:.1f} pickups/day × {h['kg_per_pickup']:.1f} kg, {h['km_per_pickup']:.2f} km/pickup "
          f"-> break-even net margin ₹{h['margin']:.2f}/kg")
for g in grid:
    print(f"  {g['pickups_day']:>5} pickups × {g['kg_per_pickup']:>5} kg  -> ₹{g['breakeven_margin_per_kg']:.2f}/kg")
print(out["pilot_90d_one_van"])

"""Exploratory inferential statistics for the major project report (n = 76).

Reads poc/data/survey_clean.json and writes docs/major_project/stats_extra.json.
Tests: Fisher's exact test (2x2), Pearson chi-square with Cramer's V, Spearman rank correlation,
exact binomial test. All are exploratory: the sample is a convenience sample below the N >= 250 target.
"""
import json
from pathlib import Path
from collections import Counter
from scipy import stats
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
R = json.loads((ROOT / "poc/data/survey_clean.json").read_text(encoding="utf-8"))["records"]
N = len(R)
WILLING = {"Definitely yes", "Probably yes"}
FAMILIAR = {"Very familiar", "Somewhat familiar"}
STORES3 = {"3–5", "6–10", "More than 10"}
STORES02 = {"None", "1–2"}
doorstep = lambda r: r["channel"] == "Free doorstep pickup" or r["distance"] == "Prefer doorstep pickup"
FAM_ORD = {"Not familiar": 1, "Heard about it but know little": 2, "Somewhat familiar": 3, "Very familiar": 4}
WIL_ORD = {"Definitely not": 1, "Probably not": 2, "Not sure": 3, "Probably yes": 4, "Definitely yes": 5}
STO_ORD = {"None": 0, "1–2": 1, "3–5": 2, "6–10": 3, "More than 10": 4}


def two_by_two(name, rows, a_label, b_label, in_a, in_b, outcome, outcome_label):
    A = [r for r in rows if in_a(r)]
    B = [r for r in rows if in_b(r)]
    a1 = sum(outcome(r) for r in A); b1 = sum(outcome(r) for r in B)
    table = [[a1, len(A) - a1], [b1, len(B) - b1]]
    odds, p = stats.fisher_exact(table)
    chi2, pc, dof, exp = stats.chi2_contingency(table, correction=False)
    v = (chi2 / sum(map(sum, table))) ** 0.5
    return {"name": name, "groups": [a_label, b_label], "outcome": outcome_label, "table": table,
            "share_a": a1 / len(A), "share_b": b1 / len(B), "n_a": len(A), "n_b": len(B),
            "fisher_odds_ratio": odds, "fisher_p": p, "chi2": chi2, "chi2_p": pc, "cramers_v": v,
            "min_expected": float(np.min(exp))}


out = {"n": N, "tests": []}
T = out["tests"]
T.append(two_by_two("Familiarity vs willingness", R, "Very/somewhat familiar", "Heard little/not familiar",
                    lambda r: r["familiarity"] in FAMILIAR, lambda r: r["familiarity"] not in FAMILIAR,
                    lambda r: r["willingness"] in WILLING, "Definitely/probably yes"))
T.append(two_by_two("Privacy barrier vs data-deletion motivator", R, "Main barrier = personal data", "Other barrier",
                    lambda r: r["barrier"] == "I am concerned about personal data",
                    lambda r: r["barrier"] != "I am concerned about personal data",
                    lambda r: "Secure personal data deletion" in r["motivators"], "Chose data deletion as motivator"))
T.append(two_by_two("Age vs doorstep preference", R, "Aged 18–24", "Other ages",
                    lambda r: r["age"] == "18–24", lambda r: r["age"] != "18–24", doorstep, "Wants doorstep"))
T.append(two_by_two("Age vs willingness", R, "Aged 18–24", "Other ages",
                    lambda r: r["age"] == "18–24", lambda r: r["age"] != "18–24",
                    lambda r: r["willingness"] in WILLING, "Definitely/probably yes"))
known = [r for r in R if r["stored"] in STORES3 | STORES02]
T.append(two_by_two("Stored stock vs doorstep preference", known, "Stores 3 or more", "Stores 0–2",
                    lambda r: r["stored"] in STORES3, lambda r: r["stored"] in STORES02, doorstep, "Wants doorstep"))
T.append(two_by_two("Keeps devices at home vs willingness", R, "Keeps devices at home", "Does not",
                    lambda r: "Keep them at home" in r["habits"], lambda r: "Keep them at home" not in r["habits"],
                    lambda r: r["willingness"] in WILLING, "Definitely/probably yes"))

def spear(name, xmap, xf, ymap, yf):
    xs, ys = [], []
    for r in R:
        if r[xf] in xmap and r[yf] in ymap:
            xs.append(xmap[r[xf]]); ys.append(ymap[r[yf]])
    rho, p = stats.spearmanr(xs, ys)
    return {"name": name, "n": len(xs), "rho": rho, "p": p}

out["spearman"] = [spear("Familiarity (1–4) vs willingness (1–5)", FAM_ORD, "familiarity", WIL_ORD, "willingness"),
                   spear("Stored devices band (0–4) vs willingness (1–5)", STO_ORD, "stored", WIL_ORD, "willingness")]

k = sum(r["willingness"] in WILLING for r in R)
bt = stats.binomtest(k, N, 0.5, alternative="greater")
out["binomial_willing_gt_half"] = {"k": k, "n": N, "p": bt.pvalue}
ch = Counter(r["channel"] for r in R)
kd = ch["Free doorstep pickup"]
bt2 = stats.binomtest(kd, N, 0.5, alternative="greater")
out["binomial_doorstep_gt_half"] = {"k": kd, "n": N, "p": bt2.pvalue}

# cross-tab willingness x age (for an appendix table)
ages = ["Below 18", "18–24", "25–34", "35–44", "45 and above"]
wl = ["Definitely yes", "Probably yes", "Not sure", "Probably not", "Definitely not"]
out["crosstab_age_willingness"] = {"rows": ages, "cols": wl,
                                   "cells": [[sum(1 for r in R if r["age"] == a and r["willingness"] == w) for w in wl] for a in ages]}
fl = ["Very familiar", "Somewhat familiar", "Heard about it but know little", "Not familiar"]
out["crosstab_familiarity_willingness"] = {"rows": fl, "cols": wl,
                                           "cells": [[sum(1 for r in R if r["familiarity"] == f and r["willingness"] == w) for w in wl] for f in fl]}
bar = Counter(r["barrier"] for r in R)
out["barrier_by_channel"] = {}
(Path(__file__).parent / "stats_extra.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
for t in T:
    print(f"{t['name']}: {t['table']} A={t['share_a']:.3f} B={t['share_b']:.3f} OR={t['fisher_odds_ratio']:.2f} p_F={t['fisher_p']:.3f} chi2={t['chi2']:.2f} p={t['chi2_p']:.3f} V={t['cramers_v']:.3f} minE={t['min_expected']:.1f}")
for s in out["spearman"]: print(s)
print(out["binomial_willing_gt_half"], out["binomial_doorstep_gt_half"])
print(out["crosstab_age_willingness"]["cells"]); print(out["crosstab_familiarity_willingness"]["cells"])

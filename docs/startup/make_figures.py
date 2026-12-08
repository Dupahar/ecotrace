"""Figures for the EcoTrace startup research report (static PNG for Word/PDF; print, light mode).

Run from the project root with a Python that has matplotlib:  python docs/startup/make_figures.py
Inputs: docs/startup/analysis.json, poc/data/survey_clean.json, docs/results.json
Output: docs/startup/figures/*.png

Palette: dataviz reference palette (light). One hue for single-series bars; slot-2 orange only for
emphasis of a single named bar; blue<->red diverging with gray midpoint for the Likert scale.
Every bar carries a direct value label because a static image has no hover/table view.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
A = json.loads((HERE / "analysis.json").read_text(encoding="utf-8"))
S = json.loads((ROOT / "poc" / "data" / "survey_clean.json").read_text(encoding="utf-8"))["summary"]
R = json.loads((ROOT / "docs" / "results.json").read_text(encoding="utf-8"))
OUT = HERE / "figures"
OUT.mkdir(exist_ok=True)
N = A["n"]

BLUE, ORANGE = "#257de0", "#f47230"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
DIV = ["#1b64be", "#84b9f3", "#efefef", "#f29a9a", "#c93a3b"]  # blue arm, gray mid, red arm
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 9.5, "text.color": INK, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK, "axes.edgecolor": AXIS, "figure.dpi": 200})


def style(ax, xmax=1.0):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(axis="y", length=0)
    ax.xaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_xlim(0, xmax)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))


def hbars(ax, labels, shares, lows, highs, counts, n, colors=None, xmax=1.0):
    y = range(len(labels))[::-1]
    cols = colors or [BLUE] * len(labels)
    ax.barh(list(y), shares, height=0.62, color=cols, edgecolor="white", linewidth=1)
    ax.errorbar(shares, list(y), xerr=[[s - l for s, l in zip(shares, lows)], [h - s for s, h in zip(shares, highs)]],
                fmt="none", ecolor=INK2, elinewidth=0.9, capsize=2.5)
    for yi, s, h, k in zip(y, shares, highs, counts):
        ax.text(h + 0.012, yi, f"{s*100:.0f}%  ({k}/{n})", va="center", fontsize=8.5, color=INK)
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels)
    style(ax, xmax)


def save(fig, name):
    fig.savefig(OUT / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", name)


# 1. demand funnel ---------------------------------------------------------------------------------
F = A["funnel"][1:]
labels = ["Store ≥1 unused device", "+ would use a free\nauthorised service", "+ want doorstep pickup", "+ 'Definitely yes'"]
fig, ax = plt.subplots(figsize=(6.4, 2.5))
hbars(ax, labels, [f["share"] for f in F], [f["ci_low"] for f in F], [f["ci_high"] for f in F], [f["k"] for f in F], N, xmax=1.0)
ax.set_title(f"Demand funnel — share of all {N} respondents", loc="left", fontsize=10.5, fontweight="bold")
ax.set_xlabel("Whiskers: Wilson 95% confidence interval", fontsize=8)
save(fig, "fig1-funnel.png")

# 2. current disposal behaviour (multi-select) -------------------------------------------------------
rows = S["habits"]["rows"]
lab = [r["label"] for r in rows]
cols = [ORANGE if r["label"] == "Give to authorised recyclers" else BLUE for r in rows]
fig, ax = plt.subplots(figsize=(6.4, 3.0))
hbars(ax, lab, [r["share"] for r in rows], [r["ci_low"] for r in rows], [r["ci_high"] for r in rows],
      [r["count"] for r in rows], S["habits"]["answered"], colors=cols, xmax=1.0)
ax.set_title("What households do with old electronics today (multiple answers)", loc="left", fontsize=10.5, fontweight="bold")
ax.set_xlabel("Orange = the formal (authorised) channel. Whiskers: Wilson 95% CI", fontsize=8)
save(fig, "fig2-habits.png")

# 3. barriers (single-select) ----------------------------------------------------------------------
rows = S["barrier"]["rows"]
fig, ax = plt.subplots(figsize=(6.4, 2.9))
hbars(ax, [r["label"] for r in rows], [r["share"] for r in rows], [r["ci_low"] for r in rows], [r["ci_high"] for r in rows],
      [r["count"] for r in rows], S["barrier"]["answered"], xmax=0.6)
ax.set_title("Biggest reason for not disposing of / recycling old electronics", loc="left", fontsize=10.5, fontweight="bold")
ax.set_xlabel("Whiskers: Wilson 95% CI", fontsize=8)
save(fig, "fig3-barriers.png")

# 4. motivators + features side by side --------------------------------------------------------------
fig, axs = plt.subplots(1, 2, figsize=(9.2, 3.2), gridspec_kw={"wspace": 1.05})
for ax, key, title in ((axs[0], "motivators", "What would motivate recycling\n(choose up to two)"),
                       (axs[1], "features", "Most useful platform features\n(choose up to three)")):
    rows = S[key]["rows"]
    hbars(ax, [r["label"] for r in rows], [r["share"] for r in rows], [r["ci_low"] for r in rows], [r["ci_high"] for r in rows],
          [r["count"] for r in rows], S[key]["answered"], xmax=0.95)
    ax.set_title(title, loc="left", fontsize=10, fontweight="bold")
    ax.tick_params(axis="y", labelsize=8.5)
    for t in ax.texts:
        t.set_fontsize(7.5)
save(fig, "fig4-motivators-features.png")

# 5. willingness Likert (diverging 100% bar) + preferred channel -----------------------------------------
order = ["Definitely yes", "Probably yes", "Not sure", "Probably not", "Definitely not"]
cnt = {r["label"]: r["count"] for r in S["willingness"]["rows"]}
n_w = S["willingness"]["answered"]
fig, ax = plt.subplots(figsize=(6.4, 1.35))
left = 0.0
for lab_, col in zip(order, DIV):
    w = cnt.get(lab_, 0) / n_w
    ax.barh([0], [w], left=left, color=col, edgecolor="white", linewidth=1.5, height=0.55)
    if w >= 0.06:
        ax.text(left + w / 2, 0, f"{w*100:.0f}%", ha="center", va="center", fontsize=9,
                color="white" if col in (DIV[0], DIV[4]) else INK)
    left += w
ax.set_xlim(0, 1)
ax.axis("off")
handles = [matplotlib.patches.Patch(color=c, label=f"{l} ({cnt.get(l, 0)})") for l, c in zip(order, DIV)]
ax.legend(handles=handles, ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.05), frameon=False, fontsize=7.8,
          handlelength=1, columnspacing=1.1)
ax.set_title(f"Would you use a free, authorised e-waste collection service in your locality? (n = {n_w})",
             loc="left", fontsize=10, fontweight="bold")
save(fig, "fig5-willingness.png")

rows = S["channel"]["rows"]
fig, ax = plt.subplots(figsize=(6.4, 2.4))
hbars(ax, [r["label"] for r in rows], [r["share"] for r in rows], [r["ci_low"] for r in rows], [r["ci_high"] for r in rows],
      [r["count"] for r in rows], S["channel"]["answered"], xmax=0.9)
ax.set_title("Preferred collection method", loc="left", fontsize=10.5, fontweight="bold")
ax.set_xlabel("Whiskers: Wilson 95% CI", fontsize=8)
save(fig, "fig6-channel.png")

# 7. simulation scenarios (first-version model) --------------------------------------------------------
sc = R["poc"]["scenarios"]
cfg = R["poc"]["config"]
names = {"A": "A  3 drop-off centres (status quo)", "B": "B  6 optimised centres", "C": "C  3 centres + doorstep (1 van)",
         "D": "D  C + instant cash + data deletion", "E": "E  D with 2 vans"}
fig, ax = plt.subplots(figsize=(6.4, 2.5))
y = list(range(len(sc)))[::-1]
m = [s["devicesCollected"]["mean"] for s in sc]
lo = [s["devicesCollected"]["p5"] for s in sc]
hi = [s["devicesCollected"]["p95"] for s in sc]
ax.barh(y, m, height=0.62, color=BLUE, edgecolor="white")
ax.errorbar(m, y, xerr=[[a - b for a, b in zip(m, lo)], [c - a for a, c in zip(m, hi)]], fmt="none", ecolor=INK2, elinewidth=0.9, capsize=2.5)
for yi, v, h in zip(y, m, hi):
    ax.text(h + 70, yi, f"{v:,.0f}", va="center", fontsize=8.5)
ax.set_yticks(y)
ax.set_yticklabels([names[s["id"]] for s in sc])
style(ax, max(hi) * 1.15)
ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
ax.set_title(f"Simulated devices collected in {cfg['horizonDays']} days ({cfg['households']:,} households)", loc="left",
             fontsize=10.5, fontweight="bold")
ax.set_xlabel(f"Mean of {cfg['runs']} runs; whiskers = 5th–95th percentile. Illustrative: depends on assumed parameters.", fontsize=8)
save(fig, "fig7-scenarios.png")

# 9. break-even net margin per kg vs pickups per van-day (economics.py) ---------------------------------
E = json.loads((HERE / "economics.json").read_text(encoding="utf-8"))
F_, km_, lh_ = E["daily_fixed_cost"], E["km_per_pickup_used"], E["inputs"]["linehaul_per_kg"]["value"]
en_ = E["inputs"]["energy_per_km"]["value"]
xs = [x / 2 for x in range(16, 71)]  # 8 .. 35 pickups per van-day
kgs = [5, 10, 20, round(E["base_model_run"]["kgPerPickup"], 1)]
SER = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # categorical slots 1-4 (adjacent pairs validated)
fig, ax = plt.subplots(figsize=(6.4, 3.1))
ends = []
for kg, col in zip(kgs, SER):
    ys = [(F_ + en_ * km_ * x) / (x * kg) + lh_ for x in xs]
    ax.plot(xs, ys, color=col, linewidth=2)
    ends.append([ys[-1], f"{kg:g} kg"])
ends.sort()
for i in range(1, len(ends)):  # keep end labels at least 2.4 units apart (bottom-up)
    ends[i][0] = max(ends[i][0], ends[i - 1][0] + 2.4)
for y_, t_ in ends:
    ax.text(xs[-1] + 0.5, y_, t_, va="center", fontsize=8.5, color=INK)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.spines["left"].set_color(AXIS); ax.spines["bottom"].set_color(AXIS)
ax.yaxis.grid(True, color=GRID, linewidth=0.6); ax.set_axisbelow(True)
ax.set_xlim(8, 41); ax.set_ylim(0, 45)
ax.set_xticks([10, 15, 20, 25, 30, 35])
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"₹{v:.0f}"))
ax.set_xlabel("Pickups per van per day", fontsize=8.5)
ax.set_ylabel("₹ per kg", fontsize=8.5)
ax.legend(handles=[matplotlib.lines.Line2D([], [], color=c, lw=2, label=f"{k:g} kg per pickup") for k, c in zip(kgs, SER)],
          frameon=False, fontsize=7.8, loc="upper right", bbox_to_anchor=(0.86, 1.0))
ax.set_title("Break-even net margin per kg for one van (recycler price − payout to household)", loc="left",
             fontsize=10, fontweight="bold")
fig.text(0.0, -0.04, f"Fixed cost ₹{F_:,.0f}/day, {km_:.1f} km per pickup at ₹{en_:g}/km, line-haul ₹{lh_:g}/kg. "
         "Inputs are cited or labelled assumptions (Appendix C).", fontsize=7.5, color=INK2)
save(fig, "fig9-breakeven.png")

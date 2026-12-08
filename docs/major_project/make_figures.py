"""Figures for the EcoTrace major project report.

Every chart is drawn from project data files (no hand-typed survey numbers):
  poc/data/survey_clean.json, docs/startup/analysis.json, docs/results.json,
  docs/startup/ops.json, docs/startup/economics.json
Diagrams (architecture, flows, schema) are drawn here from the structure of the code.
Screenshots in figures/shots/ were captured from the running application.

Run from the project root:  python docs/major_project/make_figures.py
"""
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent / "figures"
OUT.mkdir(exist_ok=True)
SHOTS = OUT / "shots"

SURVEY = json.loads((ROOT / "poc/data/survey_clean.json").read_text(encoding="utf-8"))
REC = SURVEY["records"]
N = len(REC)
AN = json.loads((ROOT / "docs/startup/analysis.json").read_text(encoding="utf-8"))
RES = json.loads((ROOT / "docs/results.json").read_text(encoding="utf-8"))
OPS = json.loads((ROOT / "docs/startup/ops.json").read_text(encoding="utf-8"))
ECON = json.loads((ROOT / "docs/startup/economics.json").read_text(encoding="utf-8"))

plt.rcParams.update({
    "font.family": "Times New Roman", "font.size": 10.5, "axes.titlesize": 11,
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#555555",
    "savefig.dpi": 220, "savefig.bbox": "tight", "axes.grid": False,
})
C1, C2, C3, C4 = "#1f5f74", "#d9822b", "#9aa5ad", "#5b8c3a"


def wilson(k, n, z=1.96):
    if n == 0:
        return 0, 0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return max(0, c - h), min(1, c + h)


def save(fig, name):
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


def hbar_counts(counter, title_note, name, order=None, color=C1, width=6.3):
    items = order if order else [k for k, _ in counter.most_common()]
    items = [i for i in items if i in counter]
    vals = [counter[i] for i in items]
    fig, ax = plt.subplots(figsize=(width, 0.42 * len(items) + 0.9))
    y = range(len(items))[::-1]
    shares = [v / N for v in vals]
    lo = [s - wilson(v, N)[0] for s, v in zip(shares, vals)]
    hi = [wilson(v, N)[1] - s for s, v in zip(shares, vals)]
    ax.barh(list(y), [s * 100 for s in shares], color=color, height=0.62)
    ax.errorbar([s * 100 for s in shares], list(y), xerr=[[l * 100 for l in lo], [h * 100 for h in hi]],
                fmt="none", ecolor="#333333", capsize=2.5, lw=0.8)
    for yy, s, v in zip(y, shares, vals):
        ax.text(wilson(v, N)[1] * 100 + 1.2, yy, f"{v} ({s*100:.1f}%)", va="center", fontsize=9.5)
    ax.set_yticks(list(y))
    ax.set_yticklabels(items)
    ax.set_xlim(0, 100)
    ax.set_xlabel(f"Share of respondents (%), n = {N}; whiskers = Wilson 95% CI{title_note}")
    save(fig, name)


# ------------------------------------------------------------------ Chapter 1
def fig_india():
    # CPCB report to NGT, 13 Nov 2025 (reference list): FY2023-24 11,49,059 MT; FY2024-25 13,63,295 MT;
    # projection 2029-30 31.66 lakh MT.
    labels = ["FY 2023-24", "FY 2024-25", "2029-30\n(projection)"]
    vals = [11.49, 13.63, 31.66]
    fig, ax = plt.subplots(figsize=(5.6, 3.0))
    bars = ax.bar(labels, vals, color=[C1, C1, C3], width=0.55)
    bars[2].set_hatch("//")
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.6, f"{v:.2f}", ha="center")
    ax.set_ylabel("E-waste generated (lakh tonnes)")
    ax.set_ylim(0, 36)
    save(fig, "f1_india_ewaste")


# ------------------------------------------------------------------ diagram helpers
def box(ax, x, y, w, h, text, fc="#eef3f5", ec=C1, fs=9.5, bold=False):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.06", fc=fc, ec=ec, lw=1.1)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", wrap=True)


def arrow(ax, x1, y1, x2, y2, text=None, style="-|>", color="#333333", rad=0.0, fs=8.5, dx=0.0, dy=0.12):
    a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=11, color=color, lw=1.0,
                        connectionstyle=f"arc3,rad={rad}")
    ax.add_patch(a)
    if text:
        ax.text((x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, text, ha="center", va="bottom", fontsize=fs, color="#333333")


def canvas(w, h, xmax, ymax):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax)
    ax.axis("off")
    return fig, ax


# ------------------------------------------------------------------ Chapter 2
def fig_framework():
    fig, ax = canvas(6.6, 4.0, 10, 6)
    ax.text(1.5, 5.65, "Survey constructs (BBA)", ha="center", fontweight="bold")
    ax.text(5.0, 5.65, "Model parameters (B.Tech)", ha="center", fontweight="bold")
    ax.text(8.5, 5.65, "System outcomes", ha="center", fontweight="bold")
    left = [("Stated willingness\n(Q10)", 4.6), ("Barriers: data, value,\nknowledge, distance (Q5)", 3.5),
            ("Awareness / familiarity\n(Q6)", 2.4), ("Motivators and incentives\n(Q7, Q11)", 1.3),
            ("Channel and distance\npreference (Q8, Q9)", 0.2)]
    mid = [("Base probability of acting\np(willingness)", 4.05), ("Lift when barrier removed\n(assumed)", 2.95),
           ("Lift per matched motivator\n(assumed)", 1.85), ("Channel choice rule and\nmaximum travel km", 0.75)]
    right = [("Devices collected", 4.3), ("Household participation", 3.2), ("Waiting time and\ncancellations", 2.1),
             ("Van km and utilisation", 1.0)]
    for t, y in left:
        box(ax, 0.1, y, 2.8, 0.85, t, fs=8.8)
    for t, y in mid:
        box(ax, 3.6, y, 2.8, 0.85, t, fc="#fbf1e6", ec=C2, fs=8.8)
    for t, y in right:
        box(ax, 7.1, y, 2.8, 0.85, t, fc="#eef5ea", ec=C4, fs=8.8)
    pairs = [(4.6, 4.05), (3.5, 2.95), (2.4, 2.95), (1.3, 1.85), (0.2, 0.75)]
    for a, b in pairs:
        arrow(ax, 2.9, a + 0.42, 3.6, b + 0.42)
    for b in [4.05, 2.95, 1.85, 0.75]:
        arrow(ax, 6.4, b + 0.42, 7.1, b + 0.42 + (0.25 if b > 2 else 0.25))
    ax.text(5.0, -0.25, "Intention and perceived control (theory of planned behaviour) enter the model as probabilities",
            ha="center", fontsize=8.3, style="italic")
    save(fig, "f2_framework")


# ------------------------------------------------------------------ Chapter 3
def fig_research_design():
    fig, ax = canvas(6.6, 2.6, 10, 3.4)
    steps = [("Questionnaire\n(12 items)", "BBA"), ("Online survey\nn = 76", "BBA"), ("Cleaning\npipeline", "B.Tech"),
             ("Descriptive and\ninferential stats", "BBA"), ("Digital Twin\nparameters", "Joint"),
             ("Scenarios and\nsensitivity", "B.Tech"), ("Findings and\nrecommendations", "Joint")]
    w, gap = 1.22, 0.2
    for i, (t, who) in enumerate(steps):
        x = 0.05 + i * (w + gap)
        fc = {"BBA": "#eef3f5", "B.Tech": "#fbf1e6", "Joint": "#eef5ea"}[who]
        ec = {"BBA": C1, "B.Tech": C2, "Joint": C4}[who]
        box(ax, x, 1.4, w, 1.1, t, fc=fc, ec=ec, fs=8.5)
        ax.text(x + w / 2, 1.15, who, ha="center", fontsize=8, color=ec)
        if i < len(steps) - 1:
            arrow(ax, x + w, 1.95, x + w + gap, 1.95)
    arrow(ax, 0.05 + 5 * (w + gap) + w / 2, 1.4, 0.05 + 4 * (w + gap) + w / 2, 1.4, rad=-0.6, color=C2)
    ax.text(0.05 + 4.5 * (w + gap) + w / 2, 0.35, "re-run when new responses arrive", ha="center", fontsize=8, color=C2)
    save(fig, "f3_research_design")


def fig_responses():
    per = AN["collection"]["per_day"]
    days = sorted(per)
    cum, s = [], 0
    for d in days:
        s += per[d]
        cum.append(s)
    fig, ax = plt.subplots(figsize=(6.0, 2.9))
    lab = [d[5:] for d in days]
    ax.bar(lab, [per[d] for d in days], color=C3, label="Responses that day")
    ax2 = ax.twinx()
    ax2.plot(lab, cum, color=C1, marker="o", label="Cumulative")
    ax2.axhline(250, color=C2, ls="--", lw=1)
    ax2.text(0, 236, "target N = 250", color=C2, fontsize=9)
    ax2.set_ylim(0, 270)
    for x, c in zip(lab, cum):
        ax2.text(x, c + 8, str(c), ha="center", fontsize=8.5, color=C1)
    ax.set_ylabel("Responses per day")
    ax2.set_ylabel("Cumulative responses")
    ax.set_xlabel("Date (2026, MM-DD); only days with at least one response are shown")
    ax2.spines["top"].set_visible(False)
    save(fig, "f3_responses")


def fig_age():
    order = ["Below 18", "18–24", "25–34", "35–44", "45 and above"]
    c = Counter(r["age"] for r in REC)
    fig, ax = plt.subplots(figsize=(5.4, 2.7))
    vals = [c[o] for o in order]
    b = ax.bar(order, vals, color=C1, width=0.6)
    for bb, v in zip(b, vals):
        ax.text(bb.get_x() + bb.get_width() / 2, v + 0.8, f"{v} ({v/N*100:.1f}%)", ha="center", fontsize=9)
    ax.set_ylabel("Respondents")
    ax.set_ylim(0, 58)
    save(fig, "f3_age")


def fig_geo():
    g = AN["geography"]["by_district"]
    items = sorted(g.items(), key=lambda kv: kv[1])
    fig, ax = plt.subplots(figsize=(6.0, 3.2))
    ax.barh([k for k, _ in items], [v for _, v in items], color=C1, height=0.6)
    for i, (_, v) in enumerate(items):
        ax.text(v + 0.5, i, str(v), va="center", fontsize=9)
    ax.set_xlabel(f"Respondents (n = {N}), by PIN code geocoded with OpenStreetMap Nominatim")
    save(fig, "f3_geography")


# ------------------------------------------------------------------ Chapter 4 diagrams
def fig_architecture():
    fig, ax = canvas(6.7, 4.6, 10, 7)
    ax.text(5, 6.75, "EcoTrace system architecture", ha="center", fontweight="bold")
    # users
    users = [("Resident\n(phone browser)", 0.2), ("Driver\n(phone browser)", 2.15), ("Dispatcher /\nadmin", 4.1),
             ("Planner /\nresearcher", 6.05), ("Public\n(verify a record)", 8.0)]
    for t, x in users:
        box(ax, x, 5.55, 1.8, 0.85, t, fc="#ffffff", ec="#555555", fs=8.5)
    # front ends
    fronts = [("/book\nbook + track", 0.2), ("/driver\nstops, GPS, collect", 2.15), ("/ops\nconsole", 4.1),
              ("/twin/ and /poc/\ntwin + dashboard", 6.05), ("/verify\nrecord check", 8.0)]
    for t, x in fronts:
        box(ax, x, 4.2, 1.8, 0.85, t, fs=8.5)
        arrow(ax, x + 0.9, 5.55, x + 0.9, 5.05)
    # server
    box(ax, 0.2, 2.45, 9.6, 1.3, "server.py  (Python standard library: http.server + sqlite3)\nJSON API  ·  server-sent events  ·  sessions and roles  ·  rate limits\n"
        "HMAC-signed collection records  ·  audit log  ·  PDF records and manifests (pdfdoc.py)", fc="#fbf1e6", ec=C2, fs=8.6)
    for x in [1.1, 3.05, 5.0, 6.95, 8.9]:
        arrow(ax, x, 4.2, x, 3.7, style="<|-|>")
    box(ax, 0.2, 0.9, 3.0, 1.1, "SQLite database\nbookings · vans · events\nusers · sessions · manifests", fc="#eef5ea", ec=C4, fs=8.6)
    box(ax, 3.5, 0.9, 3.0, 1.1, "Static data\nsurvey_clean.json · anchors.json\nbuildings.json (263,572)", fc="#eef5ea", ec=C4, fs=8.6)
    box(ax, 6.8, 0.9, 3.0, 1.1, "External services (called\nfrom the browser): OSRM routing,\nmap tiles, MapLibre, CesiumJS", fc="#ffffff", ec="#555555", fs=8.3)
    arrow(ax, 1.7, 2.45, 1.7, 2.0, style="<|-|>")
    arrow(ax, 5.0, 2.0, 5.0, 2.45)
    ax.text(5, 0.35, "Pipelines (offline): build_data.py (survey)  ·  fetch_buildings.py (PIN geocoding + footprints)",
            ha="center", fontsize=8.5, style="italic")
    save(fig, "f4_architecture")


def fig_pipeline():
    fig, ax = canvas(6.7, 3.4, 10, 5)
    row1 = [("ewaste.xlsx\n(Google Form export)", 0.1), ("Read sheet XML\n(zipfile, no openpyxl)", 2.1),
            ("Map questions to\nfields; split multi-select", 4.1), ("Repair swapped\ntimestamps (42)", 6.1),
            ("Clean PINs; flag\nover-limit answers", 8.1)]
    for t, x in row1:
        box(ax, x, 3.3, 1.8, 1.1, t, fs=8.4)
    for i in range(4):
        arrow(ax, row1[i][1] + 1.8, 3.85, row1[i + 1][1], 3.85)
    row2 = [("survey_clean.json\n+ dashboard/data.js", 0.6), ("Wilson CIs, funnel,\nbootstrap (analysis.py)", 3.0),
            ("Geocode PINs\n(Nominatim, cached)", 5.4), ("Building footprints\n(Microsoft, ODbL)", 7.8)]
    for t, x in row2:
        box(ax, x, 1.3, 1.9, 1.1, t, fc="#eef5ea", ec=C4, fs=8.4)
    arrow(ax, 9.0, 3.3, 1.55, 2.4, rad=-0.08)
    arrow(ax, 2.5, 1.85, 3.0, 1.85)
    arrow(ax, 7.3, 1.85, 7.8, 1.85, style="<|-|>")
    ax.text(5, 0.55, "Outputs feed the survey dashboard (/poc/), the Digital Twin (/twin/) and every chart in Chapter 7",
            ha="center", fontsize=8.6, style="italic")
    save(fig, "f4_pipeline")


def fig_decision():
    fig, ax = canvas(6.4, 5.4, 10, 9)
    box(ax, 3.2, 8.0, 3.6, 0.7, "Household created: copy of a random respondent\nplaced on a real building", fs=8.4)
    box(ax, 3.2, 6.85, 3.6, 0.75, "p = min(0.95, p_w × (1 + 0.25·M + 0.5·B))", fc="#fbf1e6", ec=C2, fs=8.6)
    box(ax, 3.2, 5.7, 3.6, 0.75, "Draw decision time from an exponential\nclock in active hours (08:00–21:00)", fs=8.4)
    box(ax, 3.4, 4.35, 3.2, 0.9, "Doorstep offered and\n(prefers doorstep or no\ncentre within max km)?", fc="#ffffff", ec="#555555", fs=8.2)
    box(ax, 0.1, 2.85, 3.0, 0.9, "Join FIFO doorstep queue\n(real bookings first)", fc="#eef5ea", ec=C4, fs=8.4)
    box(ax, 3.5, 2.85, 3.0, 0.9, "Centre within max km?", fc="#ffffff", ec="#555555", fs=8.4)
    box(ax, 6.9, 2.85, 3.0, 0.9, "Travel to nearest centre;\nhand in at opening hours", fc="#eef5ea", ec=C4, fs=8.4)
    box(ax, 3.5, 1.3, 3.0, 0.9, "Unmet demand\n(blocked until network changes)", fc="#f6e9e9", ec="#a04040", fs=8.2)
    box(ax, 0.1, 1.0, 3.0, 1.2, "Van trip: nearest-neighbour\nstops (≤12, ≤60 devices);\ncancel after 3 days waiting", fc="#eef5ea", ec=C4, fs=8.2)
    arrow(ax, 5, 8.0, 5, 7.6)
    arrow(ax, 5, 6.85, 5, 6.45)
    arrow(ax, 5, 5.7, 5, 5.25)
    arrow(ax, 3.4, 4.8, 1.6, 3.75, text="yes")
    arrow(ax, 5, 4.35, 5, 3.75, text="no", dx=0.3, dy=-0.12)
    arrow(ax, 6.5, 3.3, 6.9, 3.3, text="yes")
    arrow(ax, 5, 2.85, 5, 2.2, text="no", dx=0.3, dy=-0.12)
    arrow(ax, 1.6, 2.85, 1.6, 2.2)
    ax.set_ylim(0.8, 8.9)
    save(fig, "f4_decision")


def fig_er():
    fig, ax = canvas(6.7, 4.5, 10, 6.4)

    def table(x, y, w, name, cols, ec=C1):
        h = 0.32 * (len(cols) + 1) + 0.1
        ax.add_patch(FancyBboxPatch((x, y - h), w, h, boxstyle="round,pad=0.01,rounding_size=0.04", fc="#ffffff", ec=ec, lw=1.1))
        ax.add_patch(FancyBboxPatch((x, y - 0.38), w, 0.38, boxstyle="round,pad=0.01,rounding_size=0.04", fc=ec, ec=ec))
        ax.text(x + w / 2, y - 0.19, name, ha="center", va="center", color="white", fontweight="bold", fontsize=9)
        for i, c in enumerate(cols):
            ax.text(x + 0.08, y - 0.38 - 0.3 * (i + 0.6), c, fontsize=7.6, va="center", family="Consolas")
        return h

    table(0.1, 6.3, 3.6, "bookings", ["id TEXT PK", "created_at, updated_at REAL", "lat, lon REAL; area TEXT", "devices TEXT (JSON counts)",
                                     "data_deletion INT; slot; note", "status (5 states); van INT", "eta_min; assigned_at/by",
                                     "collected_at/by; weight_kg", "wipe_status/method/at/by", "cancel_reason; token",
                                     "manifest_id FK; cert_no UNIQUE"])
    table(4.1, 6.3, 2.6, "manifests", ["id TEXT PK", "created_at; created_by", "recycler; recycler_reg", "vehicle; note",
                                      "booking_count; total_kg"], ec=C2)
    table(7.1, 6.3, 2.8, "users", ["id INT PK", "username UNIQUE", "role (admin/dispatcher/driver)", "pw_hash (scrypt)",
                                  "disabled; last_login"], ec=C4)
    table(7.1, 3.7, 2.8, "sessions", ["token_hash TEXT PK", "user_id FK → users", "created_at; expires_at"], ec=C4)
    table(4.1, 3.7, 2.6, "vans", ["van INT PK", "lat, lon REAL", "heading; speed", "updated_at REAL"], ec=C2)
    table(4.1, 1.75, 2.6, "events", ["id INT PK AUTO", "at REAL; kind TEXT", "payload TEXT; actor"], ec="#555555")
    arrow(ax, 4.1, 5.0, 3.7, 5.0, style="-|>")
    ax.text(3.72, 5.1, "1 : n", fontsize=8)
    arrow(ax, 8.5, 4.6, 8.5, 3.7, style="<|-")
    ax.text(8.6, 4.1, "1 : n", fontsize=8)
    ax.set_ylim(-0.5, 6.4)
    ax.text(0.1, -0.35, "Indexes: bookings(status), bookings(created_at), UNIQUE bookings(cert_no), events(at). "
            "Schema migrations run in place (v0.3 → v1).", fontsize=8, style="italic")
    save(fig, "f4_schema")


def fig_lifecycle():
    fig, ax = canvas(6.6, 2.7, 10, 3.6)
    st = [("pending\n(booked)", 0.1), ("assigned\n(van on the way)", 2.15), ("collected\n(+ weight, wipe)", 4.2),
          ("handed_over\n(manifest)", 6.25)]
    for t, x in st:
        box(ax, x, 2.0, 1.75, 0.9, t, fs=8.6)
    for i in range(3):
        arrow(ax, st[i][1] + 1.75, 2.45, st[i + 1][1], 2.45)
    box(ax, 4.2, 0.2, 2.6, 0.8, "signed record number\n→ public /verify page", fc="#eef5ea", ec=C4, fs=8.4)
    arrow(ax, 5.07, 2.0, 5.3, 1.0, style="-|>", color=C4)
    box(ax, 1.1, 0.2, 2.2, 0.8, "cancelled\n(+ reason)", fc="#f6e9e9", ec="#a04040", fs=8.6)
    arrow(ax, 1.0, 2.0, 1.8, 1.0)
    arrow(ax, 3.0, 2.0, 2.6, 1.0)
    ax.text(8.15, 2.45, "Release returns an\nassigned booking\nto pending. Cancel\nis allowed only while\npending or assigned.",
            fontsize=8.0, style="italic", va="center")
    arrow(ax, 2.9, 2.9, 1.1, 2.9, rad=0.5, color="#777777")
    save(fig, "f4_lifecycle")


def fig_deploy():
    fig, ax = canvas(6.7, 2.9, 10, 4.2)
    box(ax, 0.1, 2.3, 1.7, 1.0, "Browser\n(resident, driver,\nstaff)", fc="#ffffff", ec="#555555", fs=8.4)
    box(ax, 2.4, 2.3, 2.0, 1.0, "Amazon CloudFront\n(HTTPS, caching of\nstatic files)", fs=8.4)
    box(ax, 5.0, 2.0, 2.6, 1.6, "EC2 t4g.micro\nAmazon Linux 2023\nsystemd socket activation\nserver.py + SQLite", fc="#fbf1e6", ec=C2, fs=8.4)
    box(ax, 8.2, 2.8, 1.7, 0.9, "SSM Parameter\nStore (secrets)", fc="#eef5ea", ec=C4, fs=8.2)
    box(ax, 8.2, 1.6, 1.7, 0.9, "S3 backups\n(encrypted, 35 d)", fc="#eef5ea", ec=C4, fs=8.2)
    box(ax, 5.0, 0.2, 2.6, 0.9, "CloudWatch alarms\n(auto-recover / reboot)", fc="#eef5ea", ec=C4, fs=8.2)
    arrow(ax, 1.8, 2.8, 2.4, 2.8, text="HTTPS")
    arrow(ax, 4.4, 2.8, 5.0, 2.8, text="HTTP + secret")
    arrow(ax, 7.6, 3.2, 8.2, 3.2)
    arrow(ax, 7.6, 2.1, 8.2, 2.05)
    arrow(ax, 6.3, 1.1, 6.3, 2.0, style="<|-|>")
    ax.text(3.4, 1.8, "origin accepts only\nCloudFront IP ranges", fontsize=7.8, ha="center", style="italic")
    ax.text(5.0, 3.9, "Region ap-south-1 (Mumbai)", ha="center", fontsize=8.8, fontweight="bold")
    save(fig, "f4_deployment")


# ------------------------------------------------------------------ screenshot montages
def montage(files, name, labels=None, gap=30):
    ims = [Image.open(SHOTS / f).convert("RGB") for f in files]
    h = min(i.height for i in ims)
    ims = [i.resize((int(i.width * h / i.height), h)) for i in ims]
    W = sum(i.width for i in ims) + gap * (len(ims) - 1)
    canvas_im = Image.new("RGB", (W, h), "white")
    x = 0
    for i in ims:
        canvas_im.paste(i, (x, 0))
        x += i.width + gap
    canvas_im.save(OUT / f"{name}.png")


def shots():
    montage(["ph_landing.png", "bk1_map.png", "bk3_filled.png", "trk_van_top.png"], "f5_resident")
    montage(["drv_stop.png", "drv_kg.png"], "f5_driver")
    for f, n in [("twin_map.png", "f5_twin_map"), ("fig-compare.png", "f5_compare"), ("ops_bookings.png", "f5_ops_bookings"),
                 ("ops_overview2.png", "f5_ops_overview"), ("poc_survey.png", "f5_dashboard_survey"),
                 ("poc_twin.png", "f5_dashboard_twin"), ("twin_sens.png", "f6_sens_screen"), ("verify_ok.png", "f5_verify")]:
        Image.open(SHOTS / f).convert("RGB").save(OUT / f"{n}.png")
    im = Image.open(SHOTS / "pdf_record.png").convert("RGB")
    im.crop((0, 0, im.width, int(im.height * 0.62))).save(OUT / "f5_pdf_record.png")


# ------------------------------------------------------------------ Chapter 6
def fig_tornado():
    s = RES["twin"]["sensitivity"]
    base = s["base"]["devicesCollected"]
    rows = [(r["label"], r["lowRes"]["devicesCollected"], r["highRes"]["devicesCollected"], r["low"], r["high"]) for r in s["rows"]]
    b = s["bootstrap"]["devicesCollected"]
    rows.append(("Survey sampling (bootstrap, P5–P95)", b["p5"], b["p95"], None, None))
    rows.sort(key=lambda r: abs(r[2] - r[1]))
    fig, ax = plt.subplots(figsize=(6.6, 4.2))
    for i, (lab, lo, hi, l, h) in enumerate(rows):
        if l is None:
            ax.barh(i, hi - lo, left=lo, color=C3, height=0.6)
        else:
            ax.barh(i, lo - base, left=base, color=C1, height=0.6)
            ax.barh(i, hi - base, left=base, color=C2, height=0.6)
        ax.text(max(lo, hi, base) + 80, i, f"{min(lo,hi):,.0f} – {max(lo,hi):,.0f}", va="center", fontsize=8.5)
    ax.axvline(base, color="#222222", lw=0.9)
    ax.text(base, len(rows) - 0.3, f"base {base:,.0f}", ha="center", fontsize=8.5)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] + (f"  [{r[3]}–{r[4]}]" if r[3] is not None else "") for r in rows], fontsize=8.8)
    ax.set_xlabel("Devices collected in 30 days (3,000 households, 2 vans, 3 centres, mean of 3 replications)")
    ax.set_xlim(3000, 9600)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=C1, label="assumption at low value"), Patch(color=C2, label="assumption at high value"),
                       Patch(color=C3, label="survey resampling")], loc="center right", fontsize=8.3, frameon=False)
    save(fig, "f6_tornado")


def fig_fleet():
    runs = [r for r in OPS["runs"] if r["pScale"] == 1]
    vans = [r["vans"] for r in runs]
    fig, ax = plt.subplots(1, 3, figsize=(6.8, 2.5))
    ax[0].bar(vans, [r["vanUtilisation"] * 100 for r in runs], color=C1)
    ax[0].set_title("Van utilisation (%)")
    ax[1].bar(vans, [r["meanWaitH"] for r in runs], color=C2)
    ax[1].set_title("Mean doorstep wait (h)")
    ax[2].bar(vans, [r["cancelled"] for r in runs], color=C3)
    ax[2].set_title("Cancelled requests")
    for a, key, fmt in [(ax[0], "vanUtilisation", "{:.0f}"), (ax[1], "meanWaitH", "{:.1f}"), (ax[2], "cancelled", "{:.0f}")]:
        for r in runs:
            v = r[key] * (100 if key == "vanUtilisation" else 1)
            a.text(r["vans"], v, fmt.format(v), ha="center", va="bottom", fontsize=8.5)
        a.set_xticks(vans)
        a.set_xlabel("Vans")
    fig.tight_layout()
    save(fig, "f6_fleet")


# ------------------------------------------------------------------ Chapter 7
def fig_funnel():
    f = AN["funnel"]
    labels = ["All respondents", "Store ≥1 unused device", "…and would use a free\nauthorised service",
              "…and want doorstep pickup", "…and answered\n'Definitely yes'"]
    fig, ax = plt.subplots(figsize=(6.3, 3.0))
    y = list(range(len(f)))[::-1]
    ax.barh(y, [s["share"] * 100 for s in f], color=[C3, C1, C1, C2, C2], height=0.62)
    ax.errorbar([s["share"] * 100 for s in f], y, xerr=[[max(0, (s["share"] - s["ci_low"]) * 100) for s in f],
                                                        [max(0, (s["ci_high"] - s["share"]) * 100) for s in f]],
                fmt="none", ecolor="#333", capsize=2.5, lw=0.8)
    for yy, s in zip(y, f):
        ax.text(s["ci_high"] * 100 + 1.5, yy, f"{s['k']} ({s['share']*100:.1f}%)", va="center", fontsize=9)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xlim(0, 115)
    ax.set_xlabel("Share of all 76 respondents (%); whiskers = Wilson 95% CI")
    save(fig, "f7_funnel")


def fig_stored():
    order = ["None", "1–2", "3–5", "6–10", "More than 10", "Not sure"]
    hbar_counts(Counter(r["stored"] for r in REC), "", "f7_stored", order=order)


def fig_habits():
    hbar_counts(Counter(h for r in REC for h in r["habits"]), "; multiple answers", "f7_habits")


def fig_barriers():
    hbar_counts(Counter(r["barrier"] for r in REC), "", "f7_barriers", color=C2)


def fig_motiv_features():
    mot = Counter(m for r in REC for m in r["motivators"])
    fea = Counter(m for r in REC for m in r["features"])
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 3.7))
    for ax, c, title, col in [(axs[0], mot, "Motivators (choose up to two)", C1), (axs[1], fea, "Platform features (choose up to three)", C2)]:
        items = [k for k, _ in c.most_common()][::-1]
        ax.barh(items, [c[i] / N * 100 for i in items], color=col, height=0.62)
        for i, it in enumerate(items):
            ax.text(c[it] / N * 100 + 1, i, f"{c[it]/N*100:.0f}%", va="center", fontsize=8.5)
        ax.set_title(title, fontsize=10)
        ax.set_xlim(0, 75)
        ax.tick_params(axis="y", labelsize=8.3)
        ax.set_xlabel("% of 76 respondents")
    fig.tight_layout()
    save(fig, "f7_motivators_features")


def fig_willing():
    order = ["Definitely yes", "Probably yes", "Not sure", "Probably not", "Definitely not"]
    c = Counter(r["willingness"] for r in REC)
    fig, ax = plt.subplots(figsize=(6.3, 1.5))
    left = 0
    cols = [C4, "#9cc27e", C3, "#e0a36b", "#a04040"]
    for o, col in zip(order, cols):
        v = c[o] / N * 100
        ax.barh(0, v, left=left, color=col, height=0.5)
        if v > 4:
            ax.text(left + v / 2, 0, f"{c[o]}", ha="center", va="center", color="white" if col != C3 else "black", fontsize=9)
        left += v
    ax.set_yticks([])
    ax.set_xlim(0, 100)
    ax.set_xlabel("% of 76 respondents")
    ax.spines["left"].set_visible(False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=cc, label=o) for o, cc in zip(order, cols)], ncol=5, fontsize=8, frameon=False,
              loc="upper center", bbox_to_anchor=(0.5, 1.75))
    save(fig, "f7_willingness")


def fig_channel_distance():
    ch = Counter(r["channel"] for r in REC)
    di = Counter(r["distance"] for r in REC)
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.9))
    items = [k for k, _ in ch.most_common()][::-1]
    axs[0].barh(items, [ch[i] for i in items], color=C1, height=0.6)
    for i, it in enumerate(items):
        axs[0].text(ch[it] + 0.5, i, str(ch[it]), va="center", fontsize=8.5)
    axs[0].set_title("Preferred collection method (Q8)", fontsize=10)
    axs[0].tick_params(axis="y", labelsize=8.3)
    order = ["Within 1 km", "1–3 km", "3–5 km", "Prefer doorstep pickup"]
    order = [o for o in order if o in di] + [k for k in di if k not in order]
    axs[1].bar(range(len(order)), [di[o] for o in order], color=C2, width=0.6)
    axs[1].set_xticks(range(len(order)))
    axs[1].set_xticklabels([o.replace("Prefer doorstep pickup", "Prefer\ndoorstep") for o in order], fontsize=8.5)
    for i, o in enumerate(order):
        axs[1].text(i, di[o] + 0.4, str(di[o]), ha="center", fontsize=8.5)
    axs[1].set_title("Distance willing to travel (Q9)", fontsize=10)
    axs[0].set_xlabel("Respondents")
    axs[1].set_ylabel("Respondents")
    fig.tight_layout()
    save(fig, "f7_channel_distance")


def fig_robust():
    rows = AN["robustness_multiselect"]["rows"]
    keys = list(rows)
    fig, ax = plt.subplots(figsize=(6.4, 0.5 * len(keys) + 1.0))
    y = list(range(len(keys)))[::-1]
    a = [rows[k]["all"]["share"] * 100 for k in keys]
    w = [rows[k]["within_limit_only"]["share"] * 100 for k in keys]
    ax.barh([v + 0.18 for v in y], a, height=0.34, color=C3, label="All 76 respondents")
    ax.barh([v - 0.18 for v in y], w, height=0.34, color=C1, label="57 who stayed within the choice limit")
    for yy, aa, ww in zip(y, a, w):
        ax.text(aa + 0.8, yy + 0.18, f"{aa:.0f}%", va="center", fontsize=8.3)
        ax.text(ww + 0.8, yy - 0.18, f"{ww:.0f}%", va="center", fontsize=8.3)
    ax.set_yticks(y)
    ax.set_yticklabels([k.replace("motivators: ", "Motivator: ").replace("features: ", "Feature: ") for k in keys], fontsize=8.5)
    ax.set_xlabel("Share choosing the option (%)")
    ax.legend(fontsize=8.3, frameon=False, loc="lower right")
    ax.set_xlim(0, 70)
    save(fig, "f7_robustness")


def fig_scenarios():
    sc = RES["poc"]["scenarios"]
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    x = range(len(sc))
    m = [s["devicesCollected"]["mean"] for s in sc]
    lo = [s["devicesCollected"]["mean"] - s["devicesCollected"]["p5"] for s in sc]
    hi = [s["devicesCollected"]["p95"] - s["devicesCollected"]["mean"] for s in sc]
    ax.bar(x, m, color=[C3, C3, C1, C2, C4], width=0.6)
    ax.errorbar(x, m, yerr=[lo, hi], fmt="none", ecolor="#333", capsize=3, lw=0.9)
    for i, v in enumerate(m):
        ax.text(i, v + hi[i] + 80, f"{v:,.0f}", ha="center", fontsize=9)
    ax.set_xticks(list(x))
    ax.set_xticklabels([s["id"] for s in sc])
    ax.set_ylabel("Devices collected in 90 days")
    ax.set_ylim(0, 6400)
    ax.set_xlabel("Scenario (see Table 7.6); whiskers = 5th–95th percentile over 20 runs")
    save(fig, "f7_scenarios")


def fig_breakeven():
    g = ECON["grid"]
    fig, ax = plt.subplots(figsize=(6.0, 3.2))
    for kg, col in zip([5, 10, 20, 31.6], [C2, C1, C4, C3]):
        pts = [r for r in g if r["kg_per_pickup"] == kg]
        ax.plot([r["pickups_day"] for r in pts], [r["breakeven_margin_per_kg"] for r in pts], marker="o", color=col,
                label=f"{kg:g} kg per pickup")
    hb = ECON["headline"]
    ax.scatter([hb["base"]["pickups_day"]], [hb["base"]["margin"]], s=70, color="black", zorder=5)
    ax.annotate(f"base case ₹{hb['base']['margin']:.1f}/kg", (hb["base"]["pickups_day"], hb["base"]["margin"]),
                xytext=(23, 14), fontsize=8.8, arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.scatter([hb["pessimistic"]["pickups_day"]], [hb["pessimistic"]["margin"]], s=70, color="#a04040", zorder=5)
    ax.annotate(f"pessimistic ₹{hb['pessimistic']['margin']:.1f}/kg", (hb["pessimistic"]["pickups_day"], hb["pessimistic"]["margin"]),
                xytext=(13, 27), fontsize=8.8, arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.set_xlabel("Pickups per van-day")
    ax.set_ylabel("Break-even net margin (₹ per kg)")
    ax.legend(fontsize=8.5, frameon=False)
    ax.set_ylim(0, 38)
    save(fig, "f7_breakeven")


if __name__ == "__main__":
    fig_india(); fig_framework(); fig_research_design(); fig_responses(); fig_age(); fig_geo()
    fig_architecture(); fig_pipeline(); fig_decision(); fig_er(); fig_lifecycle(); fig_deploy()
    shots(); fig_tornado(); fig_fleet()
    fig_funnel(); fig_stored(); fig_habits(); fig_barriers(); fig_motiv_features(); fig_willing()
    fig_channel_distance(); fig_robust(); fig_scenarios(); fig_breakeven()
    print("figures written to", OUT)

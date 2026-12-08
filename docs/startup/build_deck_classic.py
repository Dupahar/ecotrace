"""Builds docs/startup/EcoTrace_Pitch_Deck_classic.pptx from the same data as the startup research report.

Numbers come from analysis.json, economics.json, ops.json, docs/results.json and poc/data/survey_clean.json;
external facts are the ones cited (and verified) in EcoTrace_Startup_Research_Report (see its Appendix D).
Placeholders for the team are [in square brackets] and highlighted yellow.

Run from the project root (Python with python-pptx):  python docs/startup/build_deck.py
"""
import json
import re
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
A = json.loads((HERE / "analysis.json").read_text(encoding="utf-8"))
E = json.loads((HERE / "economics.json").read_text(encoding="utf-8"))
OPS = json.loads((HERE / "ops.json").read_text(encoding="utf-8"))
R = json.loads((ROOT / "docs" / "results.json").read_text(encoding="utf-8"))
SV = json.loads((ROOT / "poc" / "data" / "survey_clean.json").read_text(encoding="utf-8"))
S = SV["summary"]
FIG = HERE / "figures"
N = A["n"]

NAVY = RGBColor(0x0E, 0x3D, 0x7E)
BLUE = RGBColor(0x25, 0x7D, 0xE0)
ORANGE = RGBColor(0xF4, 0x72, 0x30)
INK = RGBColor(0x19, 0x19, 0x19)
INK2 = RGBColor(0x66, 0x66, 0x66)
TILE = RGBColor(0xEE, 0xF5, 0xFD)
LINE = RGBColor(0xC2, 0xC2, 0xC2)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
W = 13.333


# ------------------------------------------------------------------ helpers
def pct(x, d=0):
    return f"{x * 100:.{d}f}%"


def row_of(key, label):
    return next(r for r in S[key]["rows"] if r["label"] == label)


def runs(p, text, size, color=INK, bold=False):
    """**bold** and [placeholder] segments."""
    for part in re.split(r"(\*\*[^*]+\*\*|\[[^\]]*\])", text):
        if not part:
            continue
        r = p.add_run()
        r.text = part[2:-2] if part.startswith("**") else part
        f = r.font
        f.name, f.size, f.color.rgb = FONT, Pt(size), color
        f.bold = bold or part.startswith("**")
        if part.startswith("[") and part.endswith("]"):
            rpr = r._r.get_or_add_rPr()
            hl = rpr.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}highlight", {})
            clr = hl.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}srgbClr", {"val": "FFFF00"})
            hl.append(clr)
            latin = rpr.find("{http://schemas.openxmlformats.org/drawingml/2006/main}latin")
            latin.addprevious(hl) if latin is not None else rpr.append(hl)


def text(slide, x, y, w, h, lines, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         bullets=False, spacing=6):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    for i, ln in enumerate([lines] if isinstance(lines, str) else lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(spacing)
        runs(p, ("•  " if bullets else "") + ln, size, color, bold)
    return tb


def box(slide, x, y, w, h, fill=TILE, line=None, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = fill
    if line:
        s.line.color.rgb = line; s.line.width = Pt(1)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    return s


def new_slide(title, kicker=None, source=None, notes=None):
    s = prs.slides.add_slide(BLANK)
    box(s, 0, 0, 0.18, 7.5, fill=NAVY)
    if kicker:
        text(s, 0.6, 0.32, 11.5, 0.35, kicker.upper(), size=12, color=BLUE, bold=True)
    text(s, 0.6, 0.62, 12.2, 1.0, title, size=28, color=NAVY, bold=True)
    n = len(prs.slides)
    if source:
        text(s, 0.6, 6.78, 11.3, 0.6, "Source: " + source, size=9, color=INK2, anchor=MSO_ANCHOR.BOTTOM)
    text(s, 12.2, 6.98, 0.8, 0.4, str(n), size=10, color=INK2, align=PP_ALIGN.RIGHT)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def stat(slide, x, y, w, h, number, label, sub=None, num_color=NAVY, num_size=40):
    box(slide, x, y, w, h)
    box(slide, x, y, 0.07, h, fill=BLUE)
    text(slide, x + 0.25, y + 0.15, w - 0.4, 0.95, number, size=num_size, color=num_color, bold=True)
    text(slide, x + 0.25, y + 1.1, w - 0.4, h - 1.2, [label] + ([sub] if sub else []), size=14, color=INK, spacing=4)


def picture(slide, path, x, y, w=None, h=None):
    kw = {}
    if w:
        kw["width"] = Inches(w)
    if h:
        kw["height"] = Inches(h)
    return slide.shapes.add_picture(str(path), Inches(x), Inches(y), **kw)


def table(slide, x, y, w, col_w, rows, size=12, header_fill=RGBColor(0xCC, 0xE3, 0xFD), row_h=0.42):
    shp = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(row_h * len(rows)))
    t = shp.table
    for j, cw in enumerate(col_w):
        t.columns[j].width = Inches(cw)
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            c = t.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.08)
            c.margin_top = c.margin_bottom = Inches(0.04)
            c.fill.solid(); c.fill.fore_color.rgb = header_fill if i == 0 else (WHITE if i % 2 else RGBColor(0xF7, 0xF9, 0xFC))
            tf = c.text_frame; tf.word_wrap = True
            tf.paragraphs[0].text = ""
            runs(tf.paragraphs[0], str(v), size, INK, bold=(i == 0))
    return t


# ------------------------------------------------------------------ data
F_STORE, F_WILL, F_DOOR, F_DEF = A["funnel"][1:5]
SD, SEG, CH = A["stored_devices"], A["segments"], A["current_channels"]
ROB = A["robustness_multiselect"]["rows"]
k_will = sum(r["count"] for r in S["willingness"]["rows"] if r["label"] in ("Definitely yes", "Probably yes"))
door = row_of("channel", "Free doorstep pickup")
priv = row_of("barrier", "I am concerned about personal data")
age1824 = row_of("age", "18–24")
JMC_HH, JMC_POP16, JK_PC = 117479, 689203, 0.90
epr_lo, epr_hi = 937653 * 1000 * 22 / 1e7, 937653 * 1000 * 34 / 1e7
addr = {k: JMC_HH * F_DOOR[k] for k in ("share", "ci_low", "ci_high")}
stock = JMC_HH * SD["mean"]
flow_t = JMC_POP16 * JK_PC / 1000
H = E["headline"]
base = E["base_model_run"]
sens = R["twin"]["sensitivity"]
boot = sens["bootstrap"]["devicesCollected"]
conv = next(r for r in sens["rows"] if r["label"].startswith("Stated willingness"))
meta = SV["meta"]
days_collect = len(A["collection"]["per_day"])
pins = [p for p in SV["pins"] if re.fullmatch(r"\d{6}", p["pin"])][:5]
rob_cash = ROB["motivators: Instant cash / UPI payment"]
rob_door = ROB["motivators: Free doorstep collection"]
pb = E["pilot_90d_one_van"]
import datetime as _dt
span_days = (_dt.date.fromisoformat(meta["last_response"][:10]) - _dt.date.fromisoformat(meta["first_response"][:10])).days + 1
growth = 1363294.772 / 1149059.371 - 1  # CPCB NGT report, Table 1

# ================================================================== 1 TITLE
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, W, 7.5, fill=NAVY)
box(s, 0.9, 2.05, 0.12, 2.1, fill=BLUE)
text(s, 1.25, 1.9, 11, 1.2, "EcoTrace", size=60, color=WHITE, bold=True)
text(s, 1.25, 3.05, 11, 0.7, "Doorstep e-waste collection with certified data wiping — starting in Jammu", size=24, color=WHITE)
text(s, 1.25, 3.75, 11, 0.5, "Book a pickup. Wipe the data. Deliver it to a registered recycler.", size=18,
     color=RGBColor(0xB6, 0xD5, 0xF8))
text(s, 1.25, 5.3, 11, 0.5, "[Founding team names]  ·  [Incubator / competition name]  ·  December 2026", size=14, color=WHITE)
s.notes_slide.notes_text_frame.text = ("One line: households in Jammu are sitting on old electronics because they worry about "
                                        "their data and have no convenient formal option; EcoTrace collects from the door, wipes "
                                        "the data and gets it to registered recyclers.")

# ================================================================== 2 PROBLEM
s = new_slide("Old electronics pile up at home — and in J&K there is no registered recycler to take them",
              "The problem", source=f"EcoTrace household survey, n = {N} (Nov–Dec 2026); CPCB report to NGT, 13 Nov 2025; "
              "J&K Pollution Control Committee report to NGT, 2024.",
              notes="Two thirds keep devices at home; almost nobody uses the formal channel. The structural reason: CPCB lists "
                    "Jammu & Kashmir with nil registered recyclers as on 31 Oct 2025, and the J&K PCC reports only one "
                    "authorised dismantler. Everything collected must leave the UT.")
stat(s, 0.6, 1.95, 3.9, 2.6, pct(CH["keep"]["share"]), "of households usually keep old electronics at home",
     f"{CH['keep']['k']} of {N} respondents")
stat(s, 4.75, 1.95, 3.9, 2.6, pct(CH["authorised"]["share"]), "usually give them to an authorised recycler",
     f"{CH['authorised']['k']} of {N} respondents", num_color=ORANGE)
stat(s, 8.9, 1.95, 3.9, 2.6, "0", "CPCB-registered e-waste recyclers in Jammu & Kashmir", "and 1 authorised dismantler")
text(s, 0.6, 4.85, 12.2, 1.9, [
    f"**{pct(priv['share'])} say concern about personal data** is the main reason they don’t dispose of devices.",
    f"**{pct(CH['bin']['share'])} throw some electronics away with regular waste**; {pct(CH['scrap_dealers']['share'])} sell to scrap dealers.",
    "The municipal e-waste notice asks citizens to delete their own data before handing devices in.",
], size=17, bullets=True)

# ================================================================== 3 WHY NOW
s = new_slide("Regulation now puts a price on every kilogram that reaches a registered recycler",
              "Why now", source="CPCB report to NGT (13 Nov 2025); E-Waste (Management) Rules 2022, Schedule III; "
              "E-Waste Amendment Rules 2024 and CPCB Environmental Compensation Guidelines (Aug 2024); JMC press release 29 Apr 2026.",
              notes="Since April 2023 producers must meet recycling targets that rise to 80%. Since 2024 EPR certificates have a "
                    "floor price: ₹34/kg for IT & telecom, ₹22/kg for consumer electronics. That is why recyclers want feedstock. "
                    "And Jammu itself has just started municipal e-waste collection — the market is forming now.")
stat(s, 0.6, 1.95, 3.9, 2.6, f"+{growth * 100:.0f}%", "growth in India’s e-waste estimate in one year",
     "11.49 → 13.63 lakh t (FY24 → FY25)")
stat(s, 4.75, 1.95, 3.9, 2.6, "60→80%", "producers’ EPR recycling target", "2023-24 → 2027-28 onward")
stat(s, 8.9, 1.95, 3.9, 2.6, "₹22–34", "per kg: EPR certificate floor price", "consumer electronics / IT & telecom")
text(s, 0.6, 4.85, 12.2, 1.9, [
    "Producers may use third parties — collection centres, dealers, PROs — to meet targets (Rule 13(1)).",
    "Jammu Municipal Corporation added 10 door-to-door e-waste vehicles in April 2026 (HDFC Bank CSR).",
    "CPCB projects India’s e-waste at 31.66 lakh t by 2029-30.",
], size=17, bullets=True)
# growth calc shown in notes
s.notes_slide.notes_text_frame.text += " Growth: 13,63,295 ÷ 11,49,059 − 1 = 18.6% ≈ 19% (CPCB EPR-portal basis)."

# ================================================================== 4 CUSTOMER DEMAND
s = new_slide(f"{pct(k_will / N)} would use a free authorised service; {pct(F_DOOR['share'])} are ready-made doorstep customers",
              "Customer evidence", source=f"EcoTrace household survey, n = {N}; whiskers are Wilson 95% confidence intervals.",
              notes=f"Funnel: {F_STORE['k']} store unused devices, {F_WILL['k']} of those would use the service, {F_DOOR['k']} of "
                    f"those want doorstep pickup — {pct(F_DOOR['share'], 1)} of all respondents (95% CI {pct(F_DOOR['ci_low'], 1)}–"
                    f"{pct(F_DOOR['ci_high'], 1)}). They report about {SD['mean']:.1f} stored devices per household.")
picture(s, FIG / "fig1-funnel.png", 0.5, 1.8, w=7.6)
box(s, 8.5, 1.9, 4.3, 4.7)
text(s, 8.75, 2.05, 3.9, 4.5, [
    f"**{pct(door['share'])}** prefer free doorstep pickup over any drop-off option",
    f"**{SD['mean']:.1f} devices** stored per household (95% CI {SD['boot_p2_5']:.1f}–{SD['boot_p97_5']:.1f})",
    f"**{pct(row_of('features', 'Book doorstep collection')['share'])}** want to book doorstep collection in an app",
    f"Only **{pct(1 - k_will / N)}** ({N - k_will} of {N}) are unsure or unwilling",
], size=17, spacing=14)

# ================================================================== 5 BARRIERS / MOTIVATORS
s = new_slide("Data fears keep devices at home; convenience, not cash, is what moves people",
              "What we learned", source=f"EcoTrace household survey, n = {N}. Robustness: {rob_cash['within_limit_only']['n']} "
              "respondents who stayed within the “choose up to” limits.",
              notes=f"Personal-data concern is the top barrier ({pct(priv['share'], 1)}). Free doorstep collection is the top "
                    f"motivator and stays on top in the robustness check ({pct(rob_door['all']['share'])} → "
                    f"{pct(rob_door['within_limit_only']['share'])}). Instant cash looks like 29% but drops to "
                    f"{pct(rob_cash['within_limit_only']['share'])} once over-limit answers are removed — so we lead with "
                    "convenience and trust, and A/B-test payouts in the pilot.")
picture(s, FIG / "fig3-barriers.png", 0.45, 1.75, w=6.4)
box(s, 7.2, 1.9, 5.6, 4.75)
text(s, 7.45, 2.05, 5.2, 4.6, [
    "**What this means for the product**",
    f"Lead with **free doorstep pickup** — top motivator ({pct(rob_door['all']['share'])}), still #1 in the robustness check.",
    f"Make **certified data wiping** standard: it removes the #1 barrier ({pct(priv['share'])}).",
    f"Don’t build the model on cash: instant cash falls from {pct(rob_cash['all']['share'])} to "
    f"**{pct(rob_cash['within_limit_only']['share'])}** in the robustness check.",
    "Willingness to pay was not asked — revenue comes from recyclers and producers, not households.",
], size=16, spacing=10)

# ================================================================== 6 SOLUTION
s = new_slide("EcoTrace: book → pick up → wipe → track → deliver to a registered recycler",
              "The solution", source="EcoTrace prototype (booking page, driver app, Digital Twin, dashboard) deployed on AWS Mumbai for testing.",
              notes="The household experience is three taps. Behind it, we consolidate loads in Jammu and move them to CPCB-"
                    "registered recyclers outside the UT, with a documented chain for producers' EPR needs.")
steps = [("Book", "Resident books a free pickup slot from a link or app"),
         ("Pick up", "Electric van and two-person crew collect at the door"),
         ("Wipe", "Certified data wiping; certificate per device"),
         ("Track", "Status link from pickup to recycler"),
         ("Deliver", "Consolidated loads to CPCB-registered recyclers")]
x0, bw, gap = 0.6, 2.28, 0.18
for i, (h, d) in enumerate(steps):
    x = x0 + i * (bw + gap)
    sh = box(s, x, 2.0, bw, 1.0, fill=NAVY if i != 2 else BLUE, shape=MSO_SHAPE.CHEVRON if i else MSO_SHAPE.PENTAGON)
    text(s, x + 0.35, 2.15, bw - 0.6, 0.7, h, size=20, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.05, 3.15, bw - 0.1, 1.1, d, size=14, color=INK)
box(s, 0.6, 4.55, 12.2, 2.15)
text(s, 0.85, 4.7, 5.8, 1.9, ["**Already built (prototype)**",
                             "Booking page with private status links — no names or phone numbers stored",
                             "Driver app with live GPS and pickup confirmation",
                             "Digital Twin + dashboard for routing, fleet sizing and incentive tests"], size=15, spacing=6)
text(s, 6.9, 4.7, 5.8, 1.9, ["**To build for the pilot**",
                            "Certified data-wiping process and certificates",
                            "Centre locator (JMC RRR centres, partner drop-offs)",
                            "Recycler hand-over documentation"], size=15, spacing=6)

# ================================================================== 7 PRODUCT / TWIN
s = new_slide("We plan operations on a Digital Twin of Jammu before spending money on vans",
              "Product", source=f"EcoTrace Digital Twin; {R['twin']['buildings']['count']:,} building footprints from Microsoft Global ML "
              "Building Footprints (ODbL); map © OpenStreetMap contributors, © CARTO.",
              notes="Each simulated household copies a real survey respondent and sits on a real building. The twin routes vans "
                    "on the road network, sizes the fleet and compares incentives with identical households, and it can show "
                    "live bookings from the booking page.")
picture(s, FIG / "fig8-twin.png", 0.6, 1.75, h=5.05)
text(s, 9.15, 1.9, 3.7, 4.9, [
    f"**{R['twin']['buildings']['count']:,}** real buildings",
    f"**{N}** respondents drive household behaviour",
    "Road-network routing for vans",
    "A/B scenario comparison with identical households",
    "Live bookings and van GPS feed in",
], size=16, spacing=12)

# ================================================================== 8 MARKET
s = new_slide("A national EPR market worth ₹2,000+ crore a year; a first beachhead of ~46,000 Jammu households",
              "Market", source="CPCB report to NGT (FY2024-25 EPR obligation 9,37,653 t); CPCB EC Guidelines (floor prices); "
              f"JMC City Sanitation Plan (2011 households, 2016 projection); J&K PCC (0.90 kg/capita, 2019-20); EcoTrace survey n = {N}.",
              notes=f"Market signal: 9,37,653 t × ₹22–34/kg = ₹{epr_lo:,.0f}–{epr_hi:,.0f} crore of EPR certificates per year, "
                    f"before material value; depends on category mix. Beachhead: {JMC_HH:,} JMC households × "
                    f"{pct(F_DOOR['share'], 1)} core segment = ~{addr['share']:,.0f} (range {addr['ci_low']:,.0f}–"
                    f"{addr['ci_high']:,.0f}). Stock: {JMC_HH:,} × {SD['mean']:.2f} ≈ {stock / 1e5:.1f} lakh devices. Flow: "
                    f"{JMC_POP16:,} × 0.90 kg ≈ {flow_t:,.0f} t/year. Survey is a convenience sample — indicative only.")
tiles = [
    (f"₹{epr_lo:,.0f}–{epr_hi:,.0f}", "crore a year: value of India’s producer EPR obligation at floor certificate prices",
     "9,37,653 t × ₹22–34/kg (FY2024-25)"),
    (f"~{addr['share'] / 1000:,.0f}k", "Jammu city households in our core segment",
     f"{JMC_HH:,} × {pct(F_DOOR['share'], 1)} (range {addr['ci_low'] / 1000:,.0f}k–{addr['ci_high'] / 1000:,.0f}k)"),
    (f"~{stock / 1e5:.1f} lakh", "devices already stored in Jammu city homes", f"{JMC_HH:,} × {SD['mean']:.2f} devices"),
    (f"~{flow_t:,.0f} t", "new e-waste per year in Jammu city (rough)", f"{JMC_POP16:,} people × 0.90 kg"),
]
for i, (n_, l_, c_) in enumerate(tiles):
    stat(s, 0.6 + i * 3.08, 2.0, 2.9, 3.3, n_, l_, c_, num_size=30)
text(s, 0.6, 5.55, 12.2, 1.2, ["Our calculations from cited figures. Jammu sizes use survey shares from a convenience sample and the 2011 "
                               "household count — treat them as indicative ranges, not forecasts."], size=14, color=INK2)

# ================================================================== 9 BUSINESS MODEL & UNIT ECONOMICS
s = new_slide(f"Free for households; one van breaks even at ~₹{H['base']['margin']:.0f}–{H['pessimistic']['margin']:.0f} per kg margin",
              "Business model & unit economics",
              source="J&K minimum wage S.O. 513 (2022); Treo Zor listing (DriveSpark); The Kabadiwala Delhi rate card; CPCB EC "
                     "Guidelines. Wage premium, vehicle running, energy and freight are assumptions (report Appendix C).",
              notes=f"Cost per van-day: {E['daily_fixed_calc']}. Break-even margin m* = (F + e·d·P) ÷ (P·w) + h. Base: "
                    f"{H['base']['pickups_day']:.1f} pickups/day × {H['base']['kg_per_pickup']:.1f} kg → ₹{H['base']['margin']:.1f}/kg. "
                    f"Pessimistic: half the conversion ({H['pessimistic']['pickups_day']:.1f} pickups/day) and 10 kg → "
                    f"₹{H['pessimistic']['margin']:.1f}/kg. Reference: informal buyers pay households ₹20/kg in Delhi; EPR floors "
                    "₹22–34/kg. The recycler's delivered price is NOT yet known — first pilot task.")
picture(s, FIG / "fig9-breakeven.png", 6.55, 1.75, w=6.4)
text(s, 0.6, 1.85, 5.7, 0.4, "**Who pays**", size=17, color=NAVY)
text(s, 0.6, 2.3, 5.7, 2.2, [
    "**Recyclers** buy collected e-waste per kg (they earn EPR certificates + materials)",
    "**Producers / PROs** — collection services for EPR targets",
    "**Municipalities** — booking, routing and data-wiping layer",
    "**Institutions** — bulk pickups (colleges, offices, societies)",
], size=14, bullets=True, spacing=4)
table(s, 0.6, 4.55, 5.7, [3.3, 2.4], [
    ["One van (driver + helper, e-cargo 3-wheeler)", "Value"],
    ["Cost per working day", f"₹{E['daily_fixed_cost']:,.0f}"],
    [f"Break-even margin, base ({H['base']['pickups_day']:.0f} pickups × {H['base']['kg_per_pickup']:.0f} kg)", f"₹{H['base']['margin']:.1f}/kg"],
    [f"Break-even, pessimistic ({H['pessimistic']['pickups_day']:.0f} × 10 kg)", f"₹{H['pessimistic']['margin']:.1f}/kg"],
    ["Recycler delivered price", "[to confirm: ≥3 quotes]"],
], size=12, row_h=0.4)

# ================================================================== 10 COMPETITION
s = new_slide("Nobody in Jammu combines booking, data wiping and a documented recycler hand-over",
              "Competition", source="JMC press release (29 Apr 2026) and RRR notice; Cashify Jammu store page; pv magazine India / "
              "Autocar Pro (Selsmart); Entrackr (ScrapUncle); YourStory (Hulladek, Karo Sambhav). “?” = not verified.",
              notes="JMC is the most important player: free drop-off at RRR centres and 10 door-to-door e-waste vehicles since "
                    "April 2026. We see JMC as a partner — our booking, routing and wiping layer can make its vehicles more "
                    "productive. National doorstep platforms exist, but we found no evidence that they cover Jammu.")
Y, NO, Q = "✓", "—", "?"
table(s, 0.6, 1.9, 12.2, [3.0, 1.75, 1.75, 1.85, 1.95, 1.9], [
    ["Player", "Doorstep pickup", "Pays household", "Data wiping", "Recycler hand-over", "Operates in Jammu"],
    ["Jammu Municipal Corporation (RRR centres, 10 D2D vehicles)", Y, Q, "No — citizens asked to delete", Q, Y],
    ["Local scrap dealers (kabadiwalas)", Q, Y, Q, NO + " (informal)", Y],
    ["Cashify (phones)", Q, Y, Q, Q, Y + " (store)"],
    ["Attero Selsmart / ScrapUncle / Hulladek", Y, "Y / Y / ?", Q, "Attero is a recycler", "No evidence"],
    ["**EcoTrace**", "**" + Y + "**", "A/B test", "**" + Y + " certified**", "**" + Y + " documented**", "**" + Y + "**"],
], size=13, row_h=0.62)
text(s, 0.6, 5.85, 12.2, 0.9, [f"Today, {pct(CH['scrap_dealers']['share'])} of respondents sell to scrap dealers and "
                               f"{pct(CH['authorised']['share'], 1)} use authorised recyclers."], size=15, color=INK2)

# ================================================================== 11 TRACTION / VALIDATION
s = new_slide(f"Demand evidence in {span_days} days, a working prototype — and we know which number to measure next",
              "Traction & validation", source=f"EcoTrace survey ({meta['first_response'][:10]} to "
              f"{meta['last_response'][:10]}); EcoTrace Digital Twin sensitivity analysis (3,000 households, 30 days, 2 vans).",
              notes=f"Conversion from stated willingness to action (×0.5 to ×1.5) moves 30-day collections from "
                    f"{conv['lowRes']['devicesCollected']:,.0f} to {conv['highRes']['devicesCollected']:,.0f} devices — wider "
                    f"than resampling the survey ({boot['p5']:,.0f}–{boot['p95']:,.0f}). So the pilot's job is to measure real "
                    "booking conversion.")
stat(s, 0.6, 1.95, 2.9, 2.5, str(N), "household survey responses", f"{pct(A['geography']['jammu_district']['share'])} from Jammu district")
stat(s, 3.68, 1.95, 2.9, 2.5, "Live", "prototype deployed on AWS", "booking page · driver app · twin")
stat(s, 6.76, 1.95, 2.9, 2.5, f"{R['twin']['buildings']['count'] / 1000:,.0f}k", "real buildings in the Digital Twin", "Jammu service area")
stat(s, 9.84, 1.95, 2.96, 2.5, f"{conv['lowRes']['devicesCollected'] / 1000:.1f}–{conv['highRes']['devicesCollected'] / 1000:.1f}k",
     "devices in 30 days, depending on real conversion", "the #1 unknown — the pilot measures it")
text(s, 0.6, 4.75, 12.2, 2.0, [
    "**Learned:** convenience beats cash; data trust is the key barrier; the formal channel is nearly unused.",
    f"**Learned:** survey sampling is no longer the main uncertainty (bootstrap {boot['p5']:,.0f}–{boot['p95']:,.0f} devices) — "
    "real booking behaviour is.",
    f"**Next:** extend the survey to {A['meta']['target_n']} with age and locality quotas ({pct(age1824['share'])} of respondents are 18–24).",
], size=16, bullets=True, spacing=8)

# ================================================================== 12 PILOT
s = new_slide("90-day pilot: one van, five PIN codes, six numbers to measure", "Go-to-market & pilot",
              source="Pilot PIN codes = most survey responses; model assumptions from the EcoTrace Digital Twin and cost model.",
              notes="Beachhead: young, digitally active households plus institutions for dense, heavier pickups. Channels: campus and "
                    "RWA drives, WhatsApp booking links, partner retailers, and JMC RRR centres if agreed.")
text(s, 0.6, 1.85, 5.2, 0.4, "**Where and how**", size=17, color=NAVY)
text(s, 0.6, 2.3, 5.2, 4.4, [
    "**PIN codes:** " + ", ".join(f"{p['pin']} ({p['count']})" for p in pins),
    "**Early adopters:** young, digital households; colleges, offices, housing societies",
    "**Channels:** campus & RWA drives, WhatsApp booking links, partner retailers, JMC RRR centres (if agreed)",
    "**Fleet:** 1 electric cargo 3-wheeler, driver + helper",
], size=15, bullets=True, spacing=8)
table(s, 6.1, 1.9, 6.7, [2.9, 3.8], [
    ["Pilot KPI", "Replaces model assumption"],
    ["Bookings ÷ households reached", "Conversion ×1.0 (Definitely 0.8, Probably 0.5)"],
    ["Kg and devices per pickup", f"{base['kgPerPickup']:.1f} kg (assumed device weights)"],
    ["Pickups per van-day; km per pickup", f"{base['pickupsPerVanDay']:.1f}/day; {base['kmPerPickup']:.1f} km"],
    ["Delivered price, ≥3 registered recyclers", "Not assumed — break-even computed"],
    ["Freight Jammu → recycler", f"₹{E['inputs']['linehaul_per_kg']['value']:g}/kg (assumed)"],
    ["Data-wipe uptake; free vs payout A/B", "Incentive lift 0.25 (assumed)"],
], size=12, row_h=0.5)

# ================================================================== 13 RISKS
s = new_slide("The risks we know about, and how the pilot de-risks them", "Risks",
              source="EcoTrace Digital Twin; CPCB report to NGT (no recycler in J&K); JMC press release and notice; "
                     "E-Waste (Management) Rules 2022.",
              notes="We are not lawyers: our reading of the E-Waste Rules will be checked by an adviser before launch.")
table(s, 0.6, 1.9, 12.2, [3.6, 4.1, 4.5], [
    ["Risk", "Why it is real", "Mitigation"],
    ["Stated intent ≠ bookings", "Largest uncertainty in the model", "Measure in the pilot before buying a second van"],
    ["Recycler price / freight out of J&K", "No registered recycler in J&K", "≥3 written quotes before launch; consolidate loads"],
    ["Free municipal service", "JMC D2D vehicles + RRR centres", "Partner with JMC; differentiate on booking, wiping, tracking"],
    ["Informal buyers pay cash", f"{pct(CH['scrap_dealers']['share'])} sell to scrap dealers", "A/B test small payouts; lead with data safety"],
    ["Regulatory role of a collector", "Producers carry EPR; collectors don’t register", "Work as partner of registered recyclers / producers; legal advice"],
    ["Data-wiping liability", "Data is the #1 barrier", "Standard process, certificates, insurance, destruction option"],
], size=13, row_h=0.6)

# ================================================================== 14 ASK & MILESTONES
s = new_slide("The ask: help us run the pilot that turns stated demand into measured demand", "The ask",
              source=f"Cost model: {pb['calc']}; vehicle ex-showroom listing (DriveSpark). Other budget lines to be quoted by the team.",
              notes="Funding amount is for the team to set once storage, insurance, data-wiping tools, marketing and legal quotes are in.")
text(s, 0.6, 1.85, 5.6, 0.4, "**We are asking for**", size=17, color=NAVY)
text(s, 0.6, 2.3, 5.6, 2.6, [
    "[Pilot funding: amount and form — team to decide]",
    "Introductions to CPCB-registered recyclers and PROs in North India",
    "An introduction to JMC’s e-waste programme",
    "Mentoring on E-Waste Rules, data-wiping standards and liability",
], size=15, bullets=True, spacing=8)
table(s, 0.6, 4.75, 5.6, [3.6, 2.0], [
    ["Known pilot costs (90 days, 1 van)", "Amount"],
    ["Crew, vehicle running, sundries", f"₹{pb['crew_vehicle_misc']:,.0f}"],
    ["Vehicle, if bought (leasing may be cheaper)", f"₹{pb['vehicle_purchase_if_bought']:,.0f}"],
    ["Storage, insurance, wiping tools, marketing, legal", "[₹ — quotes]"],
], size=12, row_h=0.42)
table(s, 6.6, 1.9, 6.2, [1.2, 5.0], [
    ["When", "Milestone"],
    ["Month 1", f"Survey to N ≥ {A['meta']['target_n']}; recycler & freight quotes; legal review; JMC meeting"],
    ["Month 2", "Pilot live in five PIN codes with one van"],
    ["Month 3", "Measured conversion, kg/pickup, cost/kg, recycler price; twin recalibrated"],
    ["Month 4+", "Go / no-go: second van; institutional and municipal contracts"],
], size=13, row_h=0.75)

# ================================================================== 15 TEAM
s = new_slide("Team", "Who we are", notes="Highlight the BBA (customer research, business model) and B.Tech (platform, Digital "
                                          "Twin, deployment) split, and any advisors.")
for i in range(4):
    x = 0.6 + i * 3.08
    box(s, x, 1.9, 2.9, 4.2)
    box(s, x + 0.95, 2.15, 1.0, 1.0, fill=RGBColor(0xCC, 0xE3, 0xFD), shape=MSO_SHAPE.OVAL)
    text(s, x + 0.15, 3.35, 2.6, 2.6, ["[Name]", "[Role — e.g. CEO / Ops / Tech / Research]",
                                       "[One line of relevant experience]"], size=14, align=PP_ALIGN.CENTER, spacing=8)
text(s, 0.6, 6.25, 12.2, 0.5, "[Advisors / faculty mentors]", size=14, color=INK2)

# ================================================================== APPENDIX: SOURCES
s = new_slide("Appendix — sources", "Appendix", notes="Full references with URLs are in the Startup Research Report.")
text(s, 0.6, 1.75, 12.2, 5.2, [
    "Survey: EcoTrace household survey, n = 76, 25 Nov – 7 Dec 2026 (ewaste.xlsx); Wilson 95% intervals; bootstrap for means.",
    "CPCB (13 Nov 2025). Report in E.A. 04/2024 in O.A. 512/2018, National Green Tribunal — e-waste estimates, EPR obligations, recyclers (381; J&K nil).",
    "J&K Pollution Control Committee (2024). Report to NGT in E.A. 04/2024 — one authorised dismantler; 13,602.56 t (2019-20), 0.90 kg/capita.",
    "MoEFCC. E-Waste (Management) Rules 2022, G.S.R. 801(E); Amendment Rules 2024, G.S.R. 164(E). CPCB EC Guidelines (Aug 2024), Table 3.",
    "Jammu Municipal Corporation: City Sanitation Plan; press release 29 Apr 2026; RRR-centre e-waste notice.",
    "ITU & UNITAR (2024). Global E-waste Monitor 2024. MoHUA background note (Mar 2025). Rajya Sabha USQ 1177 (1 Aug 2024).",
    "J&K Labour Dept. S.O. 513 (12 Oct 2022). Mahindra Treo Zor press release (2020) and DriveSpark price listing.",
    "Company facts: pv magazine India / Autocar Pro (Attero Selsmart), Entrackr (ScrapUncle), YourStory (Hulladek, Karo Sambhav, "
    "The Kabadiwala, Recykal), TechCrunch & Cashify Jammu store page, The Better India (Ecoreco); The Kabadiwala Delhi rate card.",
    "Microsoft Global ML Building Footprints (ODbL); OpenStreetMap contributors / Nominatim.",
], size=13, bullets=True, spacing=6)

# ================================================================== APPENDIX: ASSUMPTIONS & LIMITS
s = new_slide("Appendix — assumptions and limitations", "Appendix",
              notes="Be upfront about these in Q&A; the pilot is designed to replace the assumptions with measurements.")
text(s, 0.6, 1.75, 6.0, 5.2, [
    "**Assumptions (to be replaced by quotes / pilot data)**",
    f"Wage premium ×{E['inputs']['wage_multiplier']['value']} over 2022 minimum wage (2024 revision rates not verified)",
    "Vehicle: 5-year life, 300 days/year; ₹150/day running; ₹1/km energy; ₹50/day sundries",
    f"Freight to an out-of-UT recycler: ₹{E['inputs']['linehaul_per_kg']['value']:g}/kg",
    "Twin: conversion 0.8 / 0.5 / 0.25 / 0.1 / 0 by willingness; device weights (fridge 45 kg, TV 10 kg, laptop 2.5 kg …)",
    "“More than 10” stored devices counted as 12",
], size=13, spacing=7)
text(s, 6.9, 1.75, 5.9, 5.2, [
    "**Limitations**",
    f"Convenience sample: {pct(age1824['share'])} aged 18–24; {N} of {A['meta']['target_n']} target responses",
    "Stated intentions about a free service; no willingness-to-pay question",
    "19 respondents exceeded “choose up to” limits (robustness check shown)",
    "Official e-waste statistics differ by method; rate cards and vehicle prices are undated listings",
    "Model kg per pickup is probably high (one van ≈ 33% of the city’s estimated annual flow)",
    "Not legal advice",
], size=13, spacing=7)

out = HERE / "EcoTrace_Pitch_Deck_classic.pptx"
prs.core_properties.title = "EcoTrace — Pitch Deck"
prs.core_properties.author = "EcoTrace founding team"
prs.save(out)
print("Saved", out, "| slides:", len(prs.slides))

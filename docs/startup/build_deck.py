"""Builds docs/startup/EcoTrace_Pitch_Deck.pptx — the "junk drawer" design (neo-brutalist stickers, handwritten
notes, native charts). Same numbers as the startup research report; the classic version is build_deck_classic.py.

Data: analysis.json, economics.json, docs/results.json, poc/data/survey_clean.json. External facts are the ones cited
and verified in EcoTrace_Startup_Research_Report (Appendix D). Team placeholders are [in brackets], yellow.
Text markup: **bold**, {{lime highlighter}}, [placeholder].
Fonts (Windows defaults): Segoe UI Black / Segoe UI / Ink Free / Cascadia Mono / Segoe UI Emoji.
Heat-grid colour ramp validated with the dataviz validator (ordinal, surface #fbf6ec).

Run from the project root:  python docs/startup/build_deck.py
"""
import datetime as dt
import json
import re
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
A = json.loads((HERE / "analysis.json").read_text(encoding="utf-8"))
E = json.loads((HERE / "economics.json").read_text(encoding="utf-8"))
R = json.loads((ROOT / "docs" / "results.json").read_text(encoding="utf-8"))
SV = json.loads((ROOT / "poc" / "data" / "survey_clean.json").read_text(encoding="utf-8"))
S = SV["summary"]
FIG = HERE / "figures"
N = A["n"]

# ------------------------------------------------------------------ design tokens
INK = RGBColor(0x1E, 0x1B, 0x3A)
PAPER = RGBColor(0xFB, 0xF6, 0xEC)
CORAL = RGBColor(0xF2, 0x60, 0x3C)
LIME = RGBColor(0xC8, 0xF1, 0x69)
SKY = RGBColor(0xB9, 0xE3, 0xFF)
SUN = RGBColor(0xFF, 0xD1, 0x66)
LILAC = RGBColor(0xDD, 0xD3, 0xFF)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MUTED = RGBColor(0x5E, 0x5A, 0x78)
RAMP = ["FF9473", "F2603C", "D44A26", "A8361A", "7A250F"]  # validated ordinal ramp (light -> dark)
H_FONT, B_FONT, HAND, MONO, EMOJI = "Segoe UI Black", "Segoe UI", "Ink Free", "Cascadia Mono", "Segoe UI Emoji"
W, Hh = 13.333, 7.5

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(Hh)
BLANK = prs.slide_layouts[6]
EMOJI_RE = re.compile("([\U0001F1E6-\U0001F1FF]{2}|[\U0001F300-\U0001FAFF☀-➿⭐✅❌](?:️|‍[\U0001F300-\U0001FAFF♀-⚖]️?)*)")


# ------------------------------------------------------------------ primitives
def rgb(h):
    return RGBColor.from_string(h) if isinstance(h, str) else h


def _highlight(run, hexcolor):
    """a:highlight must precede a:latin/a:ea/a:cs in CT_TextCharacterProperties, or PowerPoint ignores it."""
    rpr = run._r.get_or_add_rPr()
    hl = etree.Element(qn("a:highlight"))
    etree.SubElement(hl, qn("a:srgbClr")).set("val", hexcolor)
    after = [c for c in rpr if c.tag in (qn("a:ln"), qn("a:solidFill"), qn("a:noFill"), qn("a:effectLst"))]
    if after:
        after[-1].addnext(hl)
    else:
        rpr.insert(0, hl)


def add_run(p, text, size, color, font, bold=False, italic=False):
    """Markup: **bold**, {{highlighter}}, [placeholder]; emoji are switched to Segoe UI Emoji."""
    for part in re.split(r"(\*\*[^*]+\*\*|\{\{[^}]+\}\}|\[[^\]]*\])", text):
        if not part:
            continue
        is_b = part.startswith("**")
        is_hl = part.startswith("{{")
        is_ph = part.startswith("[") and part.endswith("]")
        body = part[2:-2] if (is_b or is_hl) else part
        for seg in EMOJI_RE.split(body):
            if not seg:
                continue
            r = p.add_run()
            r.text = seg
            f = r.font
            f.size, f.color.rgb, f.bold, f.italic = Pt(size), rgb(INK if (is_ph or is_hl) else color), bold or is_b, italic
            f.name = EMOJI if EMOJI_RE.fullmatch(seg) else font
            if is_hl:
                _highlight(r, "C8F169")
            if is_ph:
                _highlight(r, "FFF200")


def txt(slide, x, y, w, h, lines, size=18, color=INK, font=B_FONT, bold=False, align=PP_ALIGN.LEFT,
        anchor=MSO_ANCHOR.TOP, rot=0, spacing=6, line_spacing=None, italic=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, ln in enumerate([lines] if isinstance(lines, str) else lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(spacing)
        if line_spacing:
            p.line_spacing = line_spacing
        if isinstance(ln, tuple):  # (text, size, color, font, bold)
            t_, s_, c_, f_, b_ = (list(ln) + [None] * 5)[:5]
            add_run(p, t_, s_ or size, c_ or color, f_ or font, bold if b_ is None else b_, italic)
        else:
            add_run(p, ln, size, color, font, bold, italic)
    tb.rotation = rot
    return tb


def shape(slide, kind, x, y, w, h, fill=None, line=INK, lw=2.25, rot=0, adj=None):
    s = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = rgb(line); s.line.width = Pt(lw)
    s.shadow.inherit = False
    if adj is not None:
        s.adjustments[0] = adj
    s.rotation = rot
    return s


def card(slide, x, y, w, h, fill=WHITE, rot=0, shadow=0.09, radius=0.08, lw=2.25):
    """Neo-brutalist card: ink outline + hard offset shadow."""
    if shadow:
        shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x + shadow, y + shadow, w, h, fill=INK, line=INK, lw=lw, rot=rot, adj=radius)
    return shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=fill, line=INK, lw=lw, rot=rot, adj=radius)


def sticker(slide, x, y, w, h, big, small, fill=SUN, rot=-3, big_size=40, small_size=14, sub=None):
    card(slide, x, y, w, h, fill=fill, rot=rot)
    lines = [(big, big_size, INK, H_FONT, False), (small, small_size, INK, B_FONT, True)]
    if sub:
        lines.append((sub, small_size - 2, MUTED, B_FONT, False))
    txt(slide, x + 0.22, y + 0.14, w - 0.4, h - 0.2, lines, rot=rot, spacing=2)


def note(slide, x, y, w, text, size=20, color=CORAL, rot=-4, h=0.9):
    return txt(slide, x, y, w, h, text, size=size, color=color, font=HAND, rot=rot)


def line(slide, x1, y1, x2, y2, color=INK, width=2.5, dash=True, head=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color); c.line.width = Pt(width)
    if dash:
        c.line.dash_style = MSO_LINE.DASH
    if head:
        ln = c.line._get_or_add_ln()
        t = etree.SubElement(ln, qn("a:tailEnd")); t.set("type", "triangle"); t.set("w", "med"); t.set("len", "med")
    return c


def headline(slide, kicker, title, size=34, y=0.42):
    """Kicker pill + big headline. Use {{...}} in the title for the lime highlighter."""
    kw = 0.3 + 0.105 * len(kicker)
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 0.62, y, kw, 0.36, fill=INK, line=None, adj=0.5)
    txt(slide, 0.62, y + 0.02, kw, 0.32, kicker.upper(), size=11, color=PAPER, font=H_FONT, align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE)
    txt(slide, 0.6, y + 0.45, 12.2, 1.5, title, size=size, color=INK, font=H_FONT, line_spacing=0.95)


def footer(slide, source):
    n = len(prs.slides)
    txt(slide, 0.62, 6.98, 11.4, 0.45, "Source: " + source, size=8.5, color=MUTED, anchor=MSO_ANCHOR.BOTTOM)
    shape(slide, MSO_SHAPE.OVAL, 12.45, 6.95, 0.42, 0.42, fill=INK, line=None)
    txt(slide, 12.45, 6.98, 0.42, 0.36, str(n), size=11, color=PAPER, font=H_FONT, align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE)


def new_slide(bg=PAPER, notes=None):
    s = prs.slides.add_slide(BLANK)
    shape(s, MSO_SHAPE.RECTANGLE, 0, 0, W, Hh, fill=bg, line=None)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


# doodles ---------------------------------------------------------------------------------------------
def phone(slide, x, y, s=1.0, rot=0, fill=SKY):
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, 0.55 * s, 1.0 * s, fill=fill, rot=rot, adj=0.18)
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.09 * s, y + 0.12 * s, 0.37 * s, 0.66 * s, fill=WHITE, rot=rot, adj=0.08, lw=1.5)
    shape(slide, MSO_SHAPE.OVAL, x + 0.23 * s, y + 0.84 * s, 0.09 * s, 0.09 * s, fill=INK, line=None, rot=rot)


def battery(slide, x, y, s=1.0, rot=0, fill=LIME):
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, 1.0 * s, 0.48 * s, fill=WHITE, rot=rot, adj=0.15)
    shape(slide, MSO_SHAPE.RECTANGLE, x + 1.0 * s, y + 0.15 * s, 0.08 * s, 0.18 * s, fill=INK, line=None, rot=rot)
    shape(slide, MSO_SHAPE.RECTANGLE, x + 0.08 * s, y + 0.08 * s, 0.3 * s, 0.32 * s, fill=fill, line=None, rot=rot)


def plug(slide, x, y, s=1.0, rot=0, fill=SUN):
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y + 0.3 * s, 0.6 * s, 0.55 * s, fill=fill, rot=rot, adj=0.2)
    for dx in (0.14, 0.38):
        shape(slide, MSO_SHAPE.RECTANGLE, x + dx * s, y, 0.08 * s, 0.32 * s, fill=INK, line=None, rot=rot)
    shape(slide, MSO_SHAPE.RECTANGLE, x + 0.27 * s, y + 0.85 * s, 0.06 * s, 0.45 * s, fill=INK, line=None, rot=rot)


def sparkle(slide, x, y, s=0.35, fill=CORAL):
    shape(slide, MSO_SHAPE.STAR_4_POINT, x, y, s, s, fill=fill, line=None)


# ------------------------------------------------------------------ data
def pct(x, d=0):
    return f"{x * 100:.{d}f}%"


def row_of(key, label):
    return next(r for r in S[key]["rows"] if r["label"] == label)


F_STORE, F_WILL, F_DOOR, F_DEF = A["funnel"][1:5]
SD, SEG, CH = A["stored_devices"], A["segments"], A["current_channels"]
ROB = A["robustness_multiselect"]["rows"]
k_will = sum(r["count"] for r in S["willingness"]["rows"] if r["label"] in ("Definitely yes", "Probably yes"))
door = row_of("channel", "Free doorstep pickup")
priv = row_of("barrier", "I am concerned about personal data")
dist = row_of("barrier", "Collection centres are too far away")
age1824 = row_of("age", "18–24")
JMC_HH, JMC_POP16, JK_PC = 117479, 689203, 0.90
epr_lo, epr_hi = 937653 * 1000 * 22 / 1e7, 937653 * 1000 * 34 / 1e7
addr = {k: JMC_HH * F_DOOR[k] for k in ("share", "ci_low", "ci_high")}
stock = JMC_HH * SD["mean"]
flow_t = JMC_POP16 * JK_PC / 1000
HD = E["headline"]
base = E["base_model_run"]
inp = E["inputs"]
sens = R["twin"]["sensitivity"]
boot = sens["bootstrap"]["devicesCollected"]
conv = next(r for r in sens["rows"] if r["label"].startswith("Stated willingness"))
meta = SV["meta"]
span_days = (dt.date.fromisoformat(meta["last_response"][:10]) - dt.date.fromisoformat(meta["first_response"][:10])).days + 1
growth = 1363294.772 / 1149059.371 - 1  # CPCB NGT report, Table 1
pins = [p for p in SV["pins"] if re.fullmatch(r"\d{6}", p["pin"])][:5]
rob_cash = ROB["motivators: Instant cash / UPI payment"]
rob_door = ROB["motivators: Free doorstep collection"]
pg = SEG["privacy_barrier_group"]
pb = E["pilot_90d_one_van"]
wm = inp["wage_multiplier"]["value"]

# ================================================================== 1 TITLE
s = new_slide(INK, notes="One line: households in Jammu are sitting on old electronics because they worry about their data and "
                         "have no convenient formal option; EcoTrace collects from the door, wipes the data and gets it to "
                         "registered recyclers.")
phone(s, 9.6, 0.7, 1.5, rot=12)
battery(s, 10.9, 3.1, 1.4, rot=-14)
plug(s, 8.75, 3.5, 1.3, rot=8)
phone(s, 11.7, 4.9, 1.1, rot=-8, fill=CORAL)
battery(s, 9.2, 5.95, 0.9, rot=6, fill=SUN)
sparkle(s, 12.4, 0.6, 0.45, LIME); sparkle(s, 8.5, 1.3, 0.3, SUN); sparkle(s, 12.6, 3.0, 0.28, CORAL)
txt(s, 0.75, 1.45, 8, 1.6, "EcoTrace", size=88, color=PAPER, font=H_FONT)
txt(s, 0.8, 3.12, 9.2, 0.8, "{{Old gadgets deserve a proper send-off.}}", size=30, color=INK, font=H_FONT)
txt(s, 0.82, 4.0, 7.4, 1.0, "Doorstep e-waste pickup + certified data wiping, delivered to registered recyclers. Starting in Jammu.",
    size=18, color=PAPER)
card(s, 0.82, 5.45, 3.2, 0.62, fill=CORAL, rot=-3, shadow=0.0)
txt(s, 0.9, 5.55, 3.05, 0.5, "PILOT-READY · DEC 2026", size=15, color=INK, font=H_FONT, align=PP_ALIGN.CENTER, rot=-3)
txt(s, 0.82, 6.55, 8, 0.5, "[Founding team names]  ·  [Incubator / competition name]", size=13, color=PAPER)

# ================================================================== 2 PROBLEM
s = new_slide(notes="Two thirds keep devices at home; almost nobody uses the formal channel. Structural reason: CPCB lists J&K "
                    "with nil registered recyclers (as on 31 Oct 2025); J&K PCC reports one authorised dismantler. "
                    f"Stored devices: mean {SD['mean']:.2f} per household ({SD['calc']}).")
headline(s, "the problem", "Two in three homes are running a {{tiny electronics museum.}}")
sticker(s, 0.75, 2.35, 2.85, 2.35, pct(CH["keep"]["share"]), "usually keep old electronics at home", fill=SUN, rot=-3,
        sub=f"{CH['keep']['k']} of {N} households")
sticker(s, 3.95, 2.6, 2.85, 2.35, f"{SD['mean']:.1f}", "unused devices stored per home, on average", fill=SKY, rot=2,
        sub=f"95% CI {SD['boot_p2_5']:.1f}–{SD['boot_p97_5']:.1f}")
sticker(s, 7.15, 2.3, 2.85, 2.35, pct(CH["authorised"]["share"]), "usually hand them to an authorised recycler", fill=LILAC,
        rot=-2, sub=f"{CH['authorised']['k']} of {N}")
sticker(s, 10.3, 2.55, 2.5, 2.35, "0", "registered e-waste recyclers in J&K", fill=CORAL, rot=3, big_size=48,
        sub="+ 1 authorised dismantler")
note(s, 7.2, 5.15, 4.5, "the museum has no exit →", size=24, rot=-3)
txt(s, 0.8, 5.35, 6.2, 1.4, [
    f"**#1 reason they don’t let go: personal data** ({pct(priv['share'])}).",
    f"**{pct(CH['bin']['share'])}** bin some electronics with regular waste.",
], size=17, spacing=8)
footer(s, f"EcoTrace household survey, n = {N}; CPCB report to NGT (13 Nov 2025); J&K PCC report to NGT (2024).")

# ================================================================== 3 WHY NOW
s = new_slide(notes="Producers must meet recycling targets rising to 80%; since 2024 EPR certificates have a floor price "
                    "(₹34/kg IT & telecom, ₹22/kg consumer electronics). Growth: 13,63,295 ÷ 11,49,059 − 1 = "
                    f"{growth * 100:.1f}% (CPCB EPR-portal basis). JMC launched 10 door-to-door e-waste vehicles in April 2026.")
headline(s, "why now", "The law just put a {{price tag}} on junk.")
card(s, 0.85, 2.3, 4.2, 2.45, fill=LIME, rot=-6, radius=0.12)
shape(s, MSO_SHAPE.OVAL, 1.15, 2.6, 0.32, 0.32, fill=PAPER, rot=-6)
txt(s, 1.3, 2.75, 3.6, 2.0, [("₹22–34", 54, INK, H_FONT, False), ("per kg — EPR certificate floor price", 15, INK, B_FONT, True),
                             ("consumer electronics / IT & telecom", 12, MUTED, B_FONT, False)], rot=-6, spacing=0)
note(s, 1.0, 4.95, 4.2, "(producers have to buy these)", size=19, color=INK, rot=-5)
txt(s, 5.65, 2.15, 4.0, 0.4, "Producers’ recycling target", size=15, color=INK, font=H_FONT)
for i, (yr, v) in enumerate((("2023-24", 60), ("2025-26", 70), ("2027-28 →", 80))):
    hgt = v / 80 * 2.3
    card(s, 5.7 + i * 1.25, 5.0 - hgt, 1.0, hgt, fill=[SKY, SUN, CORAL][i], shadow=0.06, radius=0.1)
    txt(s, 5.7 + i * 1.25, 5.0 - hgt + 0.08, 1.0, 0.5, f"{v}%", size=20, font=H_FONT, align=PP_ALIGN.CENTER)
    txt(s, 5.55 + i * 1.25, 5.15, 1.3, 0.35, yr, size=11, color=MUTED, align=PP_ALIGN.CENTER)
sticker(s, 9.75, 2.15, 3.05, 1.65, f"+{growth * 100:.0f}%", "India’s e-waste estimate in one year", fill=WHITE, rot=2,
        big_size=34, small_size=12, sub="11.49 → 13.63 lakh t")
sticker(s, 9.75, 4.1, 3.05, 1.65, "10 vans", "door-to-door e-waste vehicles launched by JMC, Apr 2026", fill=WHITE, rot=-2,
        big_size=34, small_size=12)
txt(s, 0.8, 5.8, 8.7, 0.9, "Producers may use third parties — collection centres, dealers, PROs — to hit their targets (Rule 13(1)). "
    "Recyclers want feedstock. Jammu has no recycler of its own.", size=15, color=INK)
footer(s, "CPCB report to NGT (13 Nov 2025); E-Waste (Management) Rules 2022, Sch. III & Rule 13(1); Amendment Rules 2024 & CPCB "
          "EC Guidelines (Aug 2024); JMC press release, 29 Apr 2026.")

# ================================================================== 4 DEMAND FUNNEL (native)
s = new_slide(notes=f"Funnel: {F_STORE['k']} store unused devices; {F_WILL['k']} store AND would use the service; {F_DOOR['k']} "
                    f"also want doorstep pickup = {pct(F_DOOR['share'], 1)} (95% CI {pct(F_DOOR['ci_low'], 1)}–"
                    f"{pct(F_DOOR['ci_high'], 1)}); {F_DEF['k']} of them said 'Definitely yes'. Overall willingness: {k_will}/{N}.")
headline(s, "customer evidence", f"{pct(k_will / N)} said {{{{“yes please”}}}}.*")
txt(s, 0.62, 1.55, 7, 0.4, "*to a free, authorised collection service in their locality", size=13, color=MUTED, italic=True)
steps = [(F_STORE, "store ≥1 unused device", SKY), (F_WILL, "…and would use a free authorised service", SUN),
         (F_DOOR, "…and want doorstep pickup", CORAL), (F_DEF, "…and said “Definitely yes”", LIME)]
maxw = 7.4
for i, (f, lab, col) in enumerate(steps):
    y = 2.25 + i * 1.02
    w = max(1.4, maxw * f["share"])
    x = 0.75 + (maxw - w) / 2
    card(s, x, y, w, 0.8, fill=col, shadow=0.07, radius=0.5)
    txt(s, x, y + 0.08, w, 0.62, pct(f["share"]), size=26, font=H_FONT, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    txt(s, 8.45, y + 0.08, 4.4, 0.7, [(lab, 15, INK, B_FONT, True), (f"{f['k']} of {N} · 95% CI {pct(f['ci_low'])}–{pct(f['ci_high'])}",
                                      11, MUTED, B_FONT, False)], spacing=0)
note(s, 0.75, 6.25, 6.2, "↑ our beachhead: 39% want it at the door", size=21, rot=-2)
txt(s, 7.2, 6.35, 5.6, 0.5, f"{pct(door['share'])} pick free doorstep pickup as their #1 collection method.", size=14, color=INK)
footer(s, f"EcoTrace household survey, n = {N}; Wilson 95% confidence intervals.")

# ================================================================== 5 MYTH vs DATA
s = new_slide(notes=f"Instant cash drops from {pct(rob_cash['all']['share'])} to {pct(rob_cash['within_limit_only']['share'])} "
                    f"when we exclude the {A['robustness_multiselect']['respondents_over_limit']} respondents who ticked more "
                    f"options than allowed; free doorstep collection stays #1 ({pct(rob_door['all']['share'])} → "
                    f"{pct(rob_door['within_limit_only']['share'])}). Privacy-barrier group picking data deletion as motivator: "
                    f"{pct(pg['motivator_data_deletion']['share'])} (n={pg['motivator_data_deletion']['n']}) vs "
                    f"{pct(SEG['nonprivacy_group']['motivator_data_deletion']['share'])} for others.")
headline(s, "what we learned", "Myth vs. what 76 people {{actually}} told us.")
myths = [
    ("“People want cash for their junk.”",
     f"Free doorstep pickup is the #1 motivator ({pct(rob_door['all']['share'])}). Cash looks like {pct(rob_cash['all']['share'])}, "
     f"but drops to **{pct(rob_cash['within_limit_only']['share'])}** in our robustness check.", "🛵"),
    ("“It’s about distance.”",
     f"Only **{pct(dist['share'])}** blame distance. **{pct(priv['share'])}** are worried about their personal data.", "🔒"),
    ("“They’ll pay extra for data wiping.”",
     f"Data-worriers weren’t more likely to ask for wiping ({pct(pg['motivator_data_deletion']['share'])} vs "
     f"{pct(SEG['nonprivacy_group']['motivator_data_deletion']['share'])}). So wiping is **free and standard**.", "🧽"),
]
for i, (myth, data, emo) in enumerate(myths):
    x = 0.75 + i * 4.2
    rot = [-2, 1.5, -1][i]
    card(s, x, 2.2, 3.8, 1.25, fill=LILAC, rot=rot, shadow=0.07)
    txt(s, x + 0.2, 2.28, 3.4, 0.3, "MYTH", size=11, font=H_FONT, color=MUTED, rot=rot)
    txt(s, x + 0.2, 2.55, 3.45, 0.85, myth, size=17, font=H_FONT, rot=rot, line_spacing=0.95)
    card(s, x, 3.75, 3.8, 2.6, fill=WHITE, shadow=0.09)
    txt(s, x + 0.2, 3.85, 3.4, 0.3, "WHAT THEY SAID", size=11, font=H_FONT, color=CORAL)
    txt(s, x + 0.2, 4.2, 3.45, 1.6, data, size=15, color=INK, line_spacing=1.05)
    txt(s, x + 2.95, 5.55, 0.75, 0.75, emo, size=30)
note(s, 8.3, 6.4, 4.6, "→ lead with convenience + trust", size=20, rot=-2)
footer(s, f"EcoTrace household survey, n = {N}. Robustness check: {rob_cash['within_limit_only']['n']} respondents who stayed within "
          "the “choose up to” limits.")

# ================================================================== 6 SOLUTION
s = new_slide(notes="Household experience is a few taps. Behind it, we consolidate loads in Jammu and move them to CPCB-registered "
                    "recyclers outside the UT, with a documented chain producers can use for EPR.")
headline(s, "the solution", "Book it. Bag it. {{Wipe it.}} Track it. Recycle it.")
steps = [("📱", "Book", "Free slot from a link — no app download needed", SKY),
         ("🛺", "Bag", "E-cargo van + two-person crew at your door", SUN),
         ("🧽", "Wipe", "Certified data wiping, certificate per device", LIME),
         ("📍", "Track", "Live status from doorstep to recycler", LILAC),
         ("♻️", "Recycle", "Consolidated loads to CPCB-registered recyclers", CORAL)]
for i, (emo, h_, d_, col) in enumerate(steps):
    cx = 0.95 + i * 2.5
    if i < 4:
        line(s, cx + 1.6, 3.0, cx + 2.45, 3.0)
    shape(s, MSO_SHAPE.OVAL, cx + 0.08, 2.33, 1.5, 1.5, fill=INK, line=None)
    shape(s, MSO_SHAPE.OVAL, cx, 2.25, 1.5, 1.5, fill=col)
    txt(s, cx, 2.45, 1.5, 1.0, emo, size=40, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    txt(s, cx - 0.35, 3.95, 2.2, 0.5, h_, size=22, font=H_FONT, align=PP_ALIGN.CENTER)
    txt(s, cx - 0.35, 4.45, 2.2, 1.0, d_, size=13, align=PP_ALIGN.CENTER, color=INK)
card(s, 0.75, 5.55, 5.8, 1.15, fill=WHITE, shadow=0.07)
txt(s, 0.95, 5.62, 5.5, 1.05, [("✅ BUILT (PROTOTYPE)", 12, INK, H_FONT, False),
                              ("Booking page · driver app with live GPS · Digital Twin + dashboard", 14, INK, B_FONT, False)], spacing=3)
card(s, 6.95, 5.55, 5.85, 1.15, fill=SUN, shadow=0.07)
txt(s, 7.15, 5.62, 5.5, 1.05, [("🔧 TO BUILD FOR THE PILOT", 12, INK, H_FONT, False),
                              ("Wiping process + certificates · centre locator · recycler hand-over docs", 14, INK, B_FONT, False)], spacing=3)
footer(s, "EcoTrace prototype (booking page, driver app, Digital Twin, dashboard), deployed on AWS Mumbai for testing.")

# ================================================================== 7 PRODUCT / TWIN
s = new_slide(notes="Each simulated household copies a real survey respondent and sits on a real building. The twin routes vans "
                    "on the road network, sizes the fleet and compares incentives with identical households; it can show live "
                    "bookings from the booking page.")
headline(s, "product", "We built a {{digital twin of Jammu}} before buying a single van.", size=32)
fx, fy, fw = 0.8, 2.15, 7.9
fh = (fw - 0.24) * 950 / 1600 + 0.45
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, fx + 0.1, fy + 0.1, fw, fh, fill=INK, line=INK, rot=-1.5, adj=0.03)
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, fx, fy, fw, fh, fill=WHITE, rot=-1.5, adj=0.03)
for i, col in enumerate((CORAL, SUN, LIME)):
    shape(s, MSO_SHAPE.OVAL, fx + 0.2 + i * 0.22, fy + 0.11, 0.13, 0.13, fill=col, line=INK, lw=1, rot=-1.5)
pic = s.shapes.add_picture(str(FIG / "fig8-twin.png"), Inches(fx + 0.12), Inches(fy + 0.33), width=Inches(fw - 0.24))
pic.rotation = -1.5
note(s, 9.05, 2.05, 3.9, f"{R['twin']['buildings']['count']:,} real buildings", size=25, rot=-3)
line(s, 9.0, 2.5, 6.4, 3.7, color=CORAL, dash=False, head=True)
note(s, 9.15, 3.3, 3.8, "every dot = a household that behaves like a real survey answer", size=19, color=INK, rot=2, h=1.2)
note(s, 9.05, 4.7, 3.9, "vans drive real roads", size=25, rot=-2)
line(s, 9.0, 5.1, 4.3, 5.0, color=CORAL, dash=False, head=True)
note(s, 9.1, 5.6, 3.9, "A/B test incentives on identical households", size=19, color=INK, rot=1.5, h=1.0)
footer(s, "EcoTrace Digital Twin (test run, simulated day 4); Microsoft Global ML Building Footprints (ODbL); "
          "map © OpenStreetMap contributors, © CARTO.")

# ================================================================== 8 MARKET ZOOM
s = new_slide(notes=f"India: 9,37,653 t × ₹22–34/kg = ₹{epr_lo:,.0f}–{epr_hi:,.0f} crore a year of EPR certificates at floor "
                    f"prices (depends on category mix). Jammu: {JMC_HH:,} households × {pct(F_DOOR['share'], 1)} = "
                    f"~{addr['share']:,.0f} (range {addr['ci_low']:,.0f}–{addr['ci_high']:,.0f}); stock {JMC_HH:,} × "
                    f"{SD['mean']:.2f} ≈ {stock / 1e5:.1f} lakh devices; flow {JMC_POP16:,} × 0.90 kg ≈ {flow_t:,.0f} t/yr. "
                    "Convenience sample — indicative.")
headline(s, "market", "Zoom in: from a ₹2,000-crore market to {{one very specific van.}}", size=32)
zoom = [
    ("🌏  INDIA", f"₹{epr_lo:,.0f}–{epr_hi:,.0f} cr", "a year: producers’ EPR obligation valued at floor certificate prices",
     "9,37,653 t × ₹22–34/kg (FY2024-25)", 3.75, SKY),
    ("📍  JAMMU CITY", f"~{addr['share'] / 1000:.0f}k homes", "in our core segment (store devices + willing + want doorstep)",
     f"{JMC_HH:,} × {pct(F_DOOR['share'], 1)} · range {addr['ci_low'] / 1000:.0f}k–{addr['ci_high'] / 1000:.0f}k", 3.35, SUN),
    ("🗄️  IN THEIR DRAWERS", f"~{stock / 1e5:.1f} lakh", "devices already stored in Jammu city homes",
     f"{JMC_HH:,} × {SD['mean']:.2f} · plus ~{flow_t:,.0f} t of new e-waste a year", 3.1, CORAL),
]
x = 0.75
for i, (tag, big, lab, calc, w, col) in enumerate(zoom):
    rot = [-2, 1.5, -1.5][i]
    card(s, x, 2.25, w, 3.55, fill=col, rot=rot)
    txt(s, x + 0.22, 2.4, w - 0.4, 3.3, [(tag, 12, INK, H_FONT, False), (big, 29, INK, H_FONT, False), (lab, 14, INK, B_FONT, True),
                                         (calc, 11, MUTED, B_FONT, False)], rot=rot, spacing=6)
    if i < 2:
        txt(s, x + w + 0.0, 3.6, 0.55, 0.6, "🔍", size=26)
    x += w + 0.55
note(s, 0.8, 6.0, 9.0, "our maths from cited figures · Jammu numbers are indicative (convenience sample)", size=18, color=INK, rot=-1)
footer(s, "CPCB report to NGT (EPR obligation FY2024-25); CPCB EC Guidelines (floor prices); JMC City Sanitation Plan; "
          f"J&K PCC (0.90 kg/capita, 2019-20); EcoTrace survey, n = {N}.")

# ================================================================== 9 UNIT ECONOMICS (receipt + heat grid)
s = new_slide(notes=f"Break-even margin m* = (F + e·d·P) ÷ (P·w) + h. Base: {HD['base']['pickups_day']:.1f} pickups/day × "
                    f"{HD['base']['kg_per_pickup']:.1f} kg → ₹{HD['base']['margin']:.1f}/kg. Pessimistic: half the conversion "
                    f"({HD['pessimistic']['pickups_day']:.1f} pickups/day) and 10 kg → ₹{HD['pessimistic']['margin']:.1f}/kg. "
                    "Reference points: informal buyers pay households ₹20/kg in Delhi; EPR floors ₹22–34/kg. Recycler delivered "
                    "price is not yet known — first pilot task.")
headline(s, "unit economics", f"One van. {{{{Two humans.}}}} ₹{E['daily_fixed_cost']:,.0f} a day.")
rx, ry, rw, rh = 0.85, 2.05, 4.3, 4.6
shape(s, MSO_SHAPE.RECTANGLE, rx + 0.09, ry + 0.09, rw, rh, fill=INK, line=INK, rot=-2)
shape(s, MSO_SHAPE.RECTANGLE, rx, ry, rw, rh, fill=WHITE, rot=-2)
drv, hlp = inp["driver_wage_day"]["value"] * wm, inp["helper_wage_day"]["value"] * wm
veh = inp["vehicle_price"]["value"] / inp["vehicle_life_days"]["value"]
rl = [("ECOTRACE VAN #1 · PER DAY", 13, INK, MONO, True), ("-" * 30, 12, MUTED, MONO, False),
      (f"Driver  ₹{inp['driver_wage_day']['value']} ×{wm:g}    {drv:>8,.2f}", 13, INK, MONO, False),
      (f"Helper  ₹{inp['helper_wage_day']['value']} ×{wm:g}    {hlp:>8,.2f}", 13, INK, MONO, False),
      (f"E-van   ₹3.48L/1500d {veh:>8,.2f}", 13, INK, MONO, False),
      (f"Running             {inp['vehicle_fixed_day']['value']:>8,.2f}", 13, INK, MONO, False),
      (f"Sundries            {inp['phone_misc_day']['value']:>8,.2f}", 13, INK, MONO, False),
      ("-" * 30, 12, MUTED, MONO, False),
      (f"TOTAL             ₹{E['daily_fixed_cost']:>8,.2f}", 15, INK, MONO, True),
      (f"+ ₹{inp['energy_per_km']['value']:g}/km energy", 11, MUTED, MONO, False),
      (f"+ ₹{inp['linehaul_per_kg']['value']:g}/kg freight out of J&K", 11, MUTED, MONO, False)]
txt(s, rx + 0.2, ry + 0.2, rw - 0.3, rh - 0.3, rl, rot=-2, spacing=3)
note(s, 2.9, 6.25, 2.6, "min. wage ×1.5", size=18, rot=-6)
grid = {(g["pickups_day"], g["kg_per_pickup"]): g["breakeven_margin_per_kg"] for g in E["grid"]}
pk = sorted({p for p, _ in grid})
kgs = sorted({k for _, k in grid})
vals = sorted(grid.values())
gx, gy, cw_, ch_ = 6.95, 2.7, 1.42, 0.74
txt(s, 5.75, 1.95, 7.2, 0.45, "Break-even: ₹/kg we must earn above what we pay households", size=15, color=INK, font=H_FONT)
txt(s, gx, 2.35, 4 * cw_, 0.35, "kg per pickup →", size=12, color=MUTED, align=PP_ALIGN.CENTER)
for j, k in enumerate(kgs):
    txt(s, gx + j * cw_, gy, cw_, 0.3, f"{k:g} kg", size=12, font=H_FONT, align=PP_ALIGN.CENTER)
txt(s, 5.55, gy + 0.0, 1.35, 0.35, "pickups/day ↓", size=11, color=MUTED, align=PP_ALIGN.RIGHT)
for i, p_ in enumerate(pk):
    txt(s, 5.75, gy + 0.55 + i * ch_, 1.1, 0.4, f"{p_:g}", size=14, font=H_FONT, align=PP_ALIGN.RIGHT)
    for j, k in enumerate(kgs):
        v = grid[(p_, k)]
        level = min(4, int((v - vals[0]) / (vals[-1] - vals[0] + 1e-9) * 5))
        shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, gx + j * cw_ + 0.04, gy + 0.35 + i * ch_ + 0.04, cw_ - 0.08, ch_ - 0.08,
              fill=RAMP[level], line=INK, lw=1.5, adj=0.15)
        is_base = abs(p_ - base["pickupsPerVanDay"]) < 0.2 and abs(k - base["kgPerPickup"]) < 0.2
        txt(s, gx + j * cw_, gy + 0.35 + i * ch_ + 0.17, cw_, 0.5, ("★ " if is_base else "") + f"₹{v:.1f}", size=16,
            font=H_FONT, color=INK if level <= 1 else WHITE, align=PP_ALIGN.CENTER)
txt(s, 5.75, 6.2, 7.1, 0.7, f"★ base case. Pessimistic case (half the bookings, 10 kg): ₹{HD['pessimistic']['margin']:.1f}/kg. "
    "Darker = harder. The recycler’s price is still unknown: getting it is task #1 of the pilot.", size=12, color=INK)
footer(s, "J&K minimum wage S.O. 513 (2022); Treo Zor price listing (DriveSpark); EcoTrace Digital Twin. Wage premium, running, "
          "energy and freight are assumptions (report Appendix C).")

# ================================================================== 10 COMPETITION
s = new_slide(notes="JMC: free drop-off at RRR centres and 10 door-to-door e-waste vehicles since April 2026 — likely partner. "
                    "National doorstep platforms exist but we found no evidence they cover Jammu. '?' = not verified.")
headline(s, "competition", "Everyone does a bit. Nobody does {{the whole thing.}}")
cols = ["Doorstep", "Pays you", "Wipes data", "Recycler hand-over", "In Jammu"]
rows = [("JMC (RRR centres + 10 vans)", ["y", "?", "n", "?", "y"]),
        ("Local scrap dealers", ["?", "y", "?", "n", "y"]),
        ("Cashify (phones)", ["?", "y", "?", "?", "y"]),
        ("Selsmart / ScrapUncle / Hulladek", ["y", "y?", "?", "?", "n?"]),
        ("EcoTrace", ["y", "ab", "y", "y", "y"])]
lx, cx0, cw2, rh2 = 0.8, 4.65, 1.62, 0.74
for j, c in enumerate(cols):
    txt(s, cx0 + j * cw2, 2.05, cw2, 0.5, c, size=13, font=H_FONT, align=PP_ALIGN.CENTER)
ICON = {"y": ("✓", LIME), "n": ("✗", CORAL), "?": ("?", WHITE), "ab": ("A/B test", SUN), "y?": ("✓ ✓ ?", LIME),
        "n?": ("no sign", WHITE)}
for i, (name, vals_) in enumerate(rows):
    y = 2.6 + i * rh2
    last = name == "EcoTrace"
    if last:
        card(s, lx - 0.12, y - 0.04, 12.3, rh2 - 0.04, fill=SUN, shadow=0.07)
    txt(s, lx, y + 0.14, 3.8, 0.5, name, size=17 if last else 14, font=H_FONT if last else B_FONT, bold=not last)
    for j, v in enumerate(vals_):
        sym, col = ICON[v]
        wide = len(sym) > 1
        bw = 1.15 if wide else 0.52
        shape(s, MSO_SHAPE.ROUNDED_RECTANGLE if wide else MSO_SHAPE.OVAL, cx0 + j * cw2 + (cw2 - bw) / 2, y + 0.08, bw, 0.52,
              fill=col, lw=1.75, adj=0.5 if wide else None)
        txt(s, cx0 + j * cw2, y + 0.13 if wide else y + 0.1, cw2, 0.45, sym, size=11 if wide else 16, font=H_FONT,
            align=PP_ALIGN.CENTER)
note(s, 0.8, 6.4, 6.2, "JMC = partner, not enemy ✌️", size=22, rot=-2)
txt(s, 7.0, 6.45, 5.8, 0.5, "✓ yes · ✗ no · ? not verified · “no sign” = no evidence found", size=11, color=MUTED, align=PP_ALIGN.RIGHT)
footer(s, "JMC press release (29 Apr 2026) & RRR notice (citizens asked to delete their own data); Cashify Jammu store page; "
          "pv magazine India / Autocar Pro; Entrackr; YourStory.")

# ================================================================== 11 TRACTION + BIG QUESTION
s = new_slide(notes=f"Conversion from stated willingness to action (×0.5 to ×1.5) moves 30-day collections from "
                    f"{conv['lowRes']['devicesCollected']:,.0f} to {conv['highRes']['devicesCollected']:,.0f} devices — wider "
                    f"than resampling the survey ({boot['p5']:,.0f}–{boot['p95']:,.0f}).")
headline(s, "traction", f"{span_days} days. {N} humans. 1 working prototype. {{{{1 big question.}}}}", size=32)
sticker(s, 0.8, 2.3, 2.6, 1.9, str(N), "survey responses", fill=SKY, rot=-3, sub=f"in {span_days} days")
sticker(s, 3.75, 2.45, 2.6, 1.9, "LIVE", "prototype on AWS", fill=LIME, rot=2, sub="booking · driver · twin")
sticker(s, 0.95, 4.55, 2.6, 1.9, f"{R['twin']['buildings']['count'] / 1000:.0f}k", "buildings in the twin", fill=SUN, rot=2)
sticker(s, 3.9, 4.65, 2.6, 1.9, pct(A["geography"]["jammu_district"]["share"]), "from Jammu district", fill=LILAC, rot=-2,
        sub="by PIN code")
card(s, 7.0, 2.2, 5.8, 4.1, fill=INK, rot=1.5, shadow=0.0)
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 7.1, 2.3, 5.8, 4.1, fill=None, line=CORAL, lw=2.5, rot=1.5, adj=0.08)
txt(s, 7.35, 2.3, 5.2, 3.9, [("?", 90, CORAL, H_FONT, False),
                            ("Will people actually book?", 26, PAPER, H_FONT, False),
                            (f"In our twin it swings 30-day collections from {conv['lowRes']['devicesCollected']:,.0f} to "
                             f"{conv['highRes']['devicesCollected']:,.0f} devices — more than anything else we tested.",
                             14, PAPER, B_FONT, False)], rot=1.5, spacing=2, line_spacing=0.95)
note(s, 7.4, 6.42, 5.4, "the pilot exists to answer this ↑", size=20, rot=-2)
footer(s, f"EcoTrace survey ({meta['first_response'][:10]} → {meta['last_response'][:10]}); EcoTrace Digital Twin sensitivity "
          "analysis (3,000 households, 30 days, 2 vans).")

# ================================================================== 12 PILOT
s = new_slide(notes="Beachhead: young, digitally active households plus institutions for dense, heavier pickups. Channels: "
                    "campus and RWA drives, WhatsApp booking links, partner retailers, JMC RRR centres if agreed.")
headline(s, "the pilot", "90 days · 1 van · 5 PIN codes · {{6 numbers to measure.}}", size=32)
for i, p_ in enumerate(pins):
    x = 0.95 + (i % 3) * 1.75
    y = 2.2 + (i // 3) * 2.0
    shape(s, MSO_SHAPE.TEAR, x + 0.25, y, 1.0, 1.0, fill=[CORAL, SUN, SKY, LIME, LILAC][i], rot=135)
    shape(s, MSO_SHAPE.OVAL, x + 0.6, y + 0.35, 0.3, 0.3, fill=PAPER, lw=1.5)
    txt(s, x - 0.1, y + 1.2, 1.7, 0.4, p_["pin"], size=15, font=H_FONT, align=PP_ALIGN.CENTER)
    txt(s, x - 0.1, y + 1.52, 1.7, 0.3, f"{p_['count']} responses", size=11, color=MUTED, align=PP_ALIGN.CENTER)
note(s, 0.85, 6.3, 5.2, "start where the survey answers came from", size=19, rot=-2)
kpis = [("1", "Bookings ÷ homes reached", "the big question"),
        ("2", "Kg & devices per pickup", f"model guesses {base['kgPerPickup']:.0f} kg"),
        ("3", "Pickups per van-day", f"model: {base['pickupsPerVanDay']:.1f}"),
        ("4", "Recycler price (≥3 quotes)", "decides break-even"),
        ("5", "Freight Jammu → recycler", f"assumed ₹{inp['linehaul_per_kg']['value']:g}/kg"),
        ("6", "Wipe uptake · free vs payout A/B", "tests the cash myth")]
for i, (n_, k_, d_) in enumerate(kpis):
    x = 6.35 + (i % 2) * 3.3
    y = 2.15 + (i // 2) * 1.45
    card(s, x, y, 3.05, 1.2, fill=WHITE, shadow=0.07)
    shape(s, MSO_SHAPE.OVAL, x + 0.15, y + 0.2, 0.5, 0.5, fill=CORAL, lw=1.5)
    txt(s, x + 0.15, y + 0.26, 0.5, 0.4, n_, size=15, font=H_FONT, align=PP_ALIGN.CENTER)
    txt(s, x + 0.75, y + 0.12, 2.25, 1.0, [(k_, 13, INK, H_FONT, False), (d_, 11, MUTED, B_FONT, False)], spacing=2)
footer(s, "PIN codes with the most survey responses; model values from the EcoTrace Digital Twin and cost model.")

# ================================================================== 13 RISKS
s = new_slide(notes="We are not lawyers: our reading of the E-Waste Rules will be checked by an adviser before launch.")
headline(s, "risks", "Things that could go wrong (and our {{plan B}}).")
risks = [("🤔", "People say yes, but don’t book", "Measure in the pilot before buying van #2"),
         ("🚚", "Recycler price or freight out of J&K", "3+ written quotes before launch; consolidate loads"),
         ("🏛️", "The city’s service is free", "Partner with JMC; win on booking, wiping, tracking"),
         ("💸", "Scrap dealers pay cash", "A/B test small payouts; lead with data safety"),
         ("⚖️", "Our legal role as a collector", "Work with registered recyclers / producers; get legal advice"),
         ("🔐", "Data-wiping liability", "Standard process, certificates, insurance")]
for i, (emo, r_, m_) in enumerate(risks):
    x = 0.8 + (i % 3) * 4.15
    y = 2.15 + (i // 3) * 2.3
    rot = [-1.5, 1, -1, 1.5, -1.5, 1][i]
    card(s, x, y, 3.8, 1.95, fill=[SUN, SKY, LILAC, LIME, WHITE, SUN][i], rot=rot)
    txt(s, x + 0.2, y + 0.12, 3.45, 1.8, [(emo, 26, INK, EMOJI, False), (r_, 15, INK, H_FONT, False), ("→ " + m_, 13, INK, B_FONT, False)],
        rot=rot, spacing=3, line_spacing=0.98)
footer(s, "EcoTrace Digital Twin; CPCB report to NGT (no recycler in J&K); JMC press release & notice; E-Waste (Management) Rules 2022.")

# ================================================================== 14 ASK
s = new_slide(notes="Funding amount is for the team to set once storage, insurance, data-wiping tools, marketing and legal quotes are in.")
headline(s, "the ask", "Help us empty Jammu’s {{drawers.}}")
asks = [("💰", "[Pilot funding — amount & form]"), ("🤝", "Intros to registered recyclers & PROs"),
        ("🏛️", "An intro to JMC’s e-waste team"), ("📚", "Mentoring: E-Waste Rules & data liability")]
for i, (emo, a_) in enumerate(asks):
    x = 0.8 + (i % 2) * 3.05
    y = 2.15 + (i // 2) * 1.75
    rot = [-3, 2, 2, -2][i]
    card(s, x, y, 2.8, 1.5, fill=[CORAL, SUN, SKY, LIME][i], rot=rot)
    txt(s, x + 0.18, y + 0.1, 2.5, 1.35, [(emo, 24, INK, EMOJI, False), (a_, 14, INK, H_FONT, False)], rot=rot, spacing=2)
card(s, 0.8, 5.75, 5.85, 0.95, fill=WHITE, shadow=0.06)
txt(s, 1.0, 5.8, 5.6, 0.9, [(f"Known pilot costs: ₹{pb['crew_vehicle_misc']:,.0f} crew + running (90 days) · "
                             f"₹{pb['vehicle_purchase_if_bought']:,.0f} if we buy the van", 12, INK, B_FONT, True),
                            ("+ storage, insurance, wiping tools, marketing, legal: [₹ — quotes]", 12, MUTED, B_FONT, False)], spacing=2)
tl = [("M1", f"Survey to {A['meta']['target_n']} · recycler & freight quotes · legal · meet JMC"),
      ("M2", "Pilot live: 1 van, 5 PIN codes"),
      ("M3", "Real numbers in · twin recalibrated"),
      ("M4+", "Go / no-go on van #2 & contracts")]
line(s, 7.55, 2.4, 7.55, 5.85, width=3)
for i, (m_, d_) in enumerate(tl):
    y = 2.1 + i * 1.15
    shape(s, MSO_SHAPE.OVAL, 7.2, y, 0.7, 0.7, fill=[LIME, SUN, CORAL, SKY][i], lw=2)
    txt(s, 7.2, y + 0.18, 0.7, 0.4, m_, size=12, font=H_FONT, align=PP_ALIGN.CENTER)
    txt(s, 8.1, y + 0.1, 4.8, 0.8, d_, size=15, color=INK)
footer(s, f"Cost model: {pb['calc']}; vehicle ex-showroom listing (DriveSpark). Other budget lines to be quoted by the team.")

# ================================================================== 15 TEAM (polaroids)
s = new_slide(notes="Highlight the BBA (customer research, business model) and B.Tech (platform, Digital Twin, deployment) split.")
headline(s, "the humans", "The team behind {{the van.}}")
for i in range(4):
    x = 0.9 + i * 3.1
    rot = [-4, 3, -2, 4][i]
    card(s, x, 2.2, 2.65, 3.4, fill=WHITE, rot=rot, radius=0.02, shadow=0.08)
    shape(s, MSO_SHAPE.RECTANGLE, x + 0.2, 2.4, 2.25, 2.1, fill=[SKY, SUN, LILAC, LIME][i], rot=rot, lw=1.5)
    txt(s, x + 0.2, 3.0, 2.25, 0.9, "🙂", size=44, align=PP_ALIGN.CENTER, rot=rot)
    txt(s, x + 0.15, 4.6, 2.35, 1.0, [("[Name]", 18, INK, HAND, True), ("[Role]", 13, MUTED, B_FONT, False)],
        align=PP_ALIGN.CENTER, rot=rot, spacing=0)
note(s, 0.9, 6.05, 11.5, "BBA brains (customers + business) × B.Tech brains (platform + digital twin)   ·   [advisors / mentors]",
     size=18, color=INK, rot=-1)

# ================================================================== 16 CLOSING
s = new_slide(INK, notes="Close on the ask and the pilot.")
phone(s, 10.2, 0.8, 1.3, rot=-10, fill=LIME)
battery(s, 9.4, 4.9, 1.3, rot=12, fill=CORAL)
plug(s, 11.7, 3.4, 1.1, rot=-6, fill=SKY)
sparkle(s, 9.3, 1.6, 0.4, SUN); sparkle(s, 12.3, 1.2, 0.3, CORAL)
txt(s, 0.8, 1.9, 8.3, 2.6, "Let’s give old gadgets a proper send-off.", size=50, color=PAPER, font=H_FONT, line_spacing=0.92)
txt(s, 0.85, 4.66, 5, 0.6, "{{EcoTrace · Jammu}}", size=22, color=INK, font=H_FONT)
txt(s, 0.85, 5.6, 8, 0.6, "[contact email]  ·  [phone]  ·  [demo link]", size=16, color=PAPER)

# ================================================================== APPENDIX
s = new_slide(notes="Full references with URLs are in the Startup Research Report.")
headline(s, "appendix", "Sources (the {{boring-but-important}} bit).", size=30)
txt(s, 0.8, 1.95, 11.9, 4.9, [
    "• Survey: EcoTrace household survey, n = 76, 25 Nov – 7 Dec 2026; Wilson 95% intervals; bootstrap for means.",
    "• CPCB (13 Nov 2025). Report in E.A. 04/2024 in O.A. 512/2018, National Green Tribunal — e-waste estimates, EPR obligations, 381 recyclers (J&K nil).",
    "• J&K Pollution Control Committee (2024). Report to NGT — one authorised dismantler; 13,602.56 t (2019-20), 0.90 kg/capita.",
    "• MoEFCC: E-Waste (Management) Rules 2022, G.S.R. 801(E); Amendment Rules 2024, G.S.R. 164(E). CPCB EC Guidelines (Aug 2024), Table 3.",
    "• Jammu Municipal Corporation: City Sanitation Plan; press release 29 Apr 2026; RRR-centre e-waste notice.",
    "• ITU & UNITAR, Global E-waste Monitor 2024 · MoHUA background note (Mar 2025) · Rajya Sabha USQ 1177 (1 Aug 2024).",
    "• J&K Labour Dept. S.O. 513 (12 Oct 2022) · Mahindra Treo Zor press release (2020) & DriveSpark listing · The Kabadiwala Delhi rate card.",
    "• Company facts: pv magazine India / Autocar Pro (Selsmart), Entrackr (ScrapUncle), YourStory (Hulladek, Karo Sambhav, The Kabadiwala, Recykal), "
    "TechCrunch & Cashify Jammu store page, The Better India (Ecoreco).",
    "• Microsoft Global ML Building Footprints (ODbL); OpenStreetMap contributors / Nominatim; © CARTO.",
], size=12.5, spacing=7)

s = new_slide(notes="Be upfront about these in Q&A; the pilot replaces the assumptions with measurements.")
headline(s, "appendix", "Assumptions & limits (we’d rather you {{hear it from us}}).", size=30)
card(s, 0.8, 2.0, 5.85, 4.75, fill=WHITE, shadow=0.07)
txt(s, 1.0, 2.1, 5.5, 4.6, [("ASSUMPTIONS → replaced by pilot data", 13, CORAL, H_FONT, False),
                            (f"Wages = 2022 minimum × {wm:g} (2024 revision rates not verified)", 13, INK, B_FONT, False),
                            ("Vehicle: 5-yr life, 300 days/yr · ₹150/day running · ₹1/km energy · ₹50/day sundries", 13, INK, B_FONT, False),
                            (f"Freight to an out-of-UT recycler: ₹{inp['linehaul_per_kg']['value']:g}/kg", 13, INK, B_FONT, False),
                            ("Twin: booking odds 0.8 / 0.5 / 0.25 / 0.1 / 0 by willingness; device weights (fridge 45 kg, TV 10 kg, laptop 2.5 kg …)", 13, INK, B_FONT, False),
                            ("“More than 10” stored devices counted as 12", 13, INK, B_FONT, False)], spacing=8)
card(s, 6.95, 2.0, 5.85, 4.75, fill=SUN, shadow=0.07)
txt(s, 7.15, 2.1, 5.5, 4.6, [("LIMITS", 13, INK, H_FONT, False),
                             (f"Convenience sample: {pct(age1824['share'])} aged 18–24; {N} of {A['meta']['target_n']} target responses", 13, INK, B_FONT, False),
                             ("Intentions about a free service; no willingness-to-pay question", 13, INK, B_FONT, False),
                             (f"{A['robustness_multiselect']['respondents_over_limit']} respondents exceeded “choose up to” limits (robustness check shown)", 13, INK, B_FONT, False),
                             ("Official e-waste statistics differ by method; rate cards & vehicle prices are undated listings", 13, INK, B_FONT, False),
                             ("Model kg/pickup is probably high (1 van ≈ 33% of the city’s estimated yearly flow)", 13, INK, B_FONT, False),
                             ("Not legal advice", 13, INK, B_FONT, False)], spacing=8)

out = HERE / "EcoTrace_Pitch_Deck.pptx"
prs.core_properties.title = "EcoTrace — Pitch Deck"
prs.core_properties.author = "EcoTrace founding team"
prs.save(out)
print("Saved", out, "| slides:", len(prs.slides))

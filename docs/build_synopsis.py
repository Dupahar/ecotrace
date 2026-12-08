"""Builds docs/EcoTrace_Project_Synopsis.docx from docs/results.json and docs/figures/.
Run:  <python-with-python-docx> docs/build_synopsis.py
"""
import json
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Inches, RGBColor

HERE = Path(__file__).resolve().parent
R = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
S = R["survey"]
FIG = HERE / "figures"
N = S["meta"]["n"]
TARGET = S["meta"]["target_n"]

doc = Document()

# ------------------------------------------------------------------ base styles
def set_font(style, name="Times New Roman", size=12, bold=None, color=None):
    style.font.name = name
    style.font.size = Pt(size)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts"); rpr.append(rfonts)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(a), name)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):   # theme fonts would override
        if rfonts.get(qn(a)) is not None:
            del rfonts.attrib[qn(a)]
    if bold is not None:
        style.font.bold = bold
    if color is not None:
        style.font.color.rgb = color

normal = doc.styles["Normal"]
set_font(normal, size=12)
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.3
for lvl, size in ((1, 14), (2, 12.5), (3, 12)):
    st = doc.styles[f"Heading {lvl}"]
    set_font(st, size=size, bold=True, color=RGBColor(0, 0, 0))
    st.paragraph_format.space_before = Pt(14 if lvl == 1 else 10)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.keep_with_next = True
    st.font.italic = False
for name in ("Caption",):
    set_font(doc.styles[name], size=10, bold=False, color=RGBColor(0x33, 0x33, 0x33))
    doc.styles[name].font.italic = True

sec = doc.sections[0]
for side in ("left_margin", "right_margin"):
    setattr(sec, side, Inches(1))
sec.top_margin, sec.bottom_margin = Inches(1), Inches(0.9)


# ------------------------------------------------------------------ helpers
def para(text="", bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=None, after=None, style=None):
    p = doc.add_paragraph(style=style)
    p.alignment = align
    if text:
        add_runs(p, text, bold=bold, italic=italic, size=size)
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    return p


def add_runs(p, text, bold=False, italic=False, size=None):
    """Supports **bold** segments and [placeholder] highlighting."""
    import re
    for part in re.split(r"(\*\*[^*]+\*\*|\[[^\]]*\])", text):
        if not part:
            continue
        r = p.add_run(part[2:-2] if part.startswith("**") else part)
        r.bold = bold or part.startswith("**")
        r.italic = italic
        if size:
            r.font.size = Pt(size)
        if part.startswith("[") and part.endswith("]"):
            r.font.highlight_color = 7  # yellow: placeholder to complete
    return p


def bullet(text, level=0):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(3)
    add_runs(p, text)
    return p


NUM = [0]


def numbered(text, restart=False):
    if restart:
        NUM[0] = 0
    NUM[0] += 1
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.space_after = Pt(3); pf.left_indent = Inches(0.35); pf.first_line_indent = Inches(-0.3)
    pf.tab_stops.add_tab_stop(Inches(0.35))
    add_runs(p, f"{NUM[0]}.\t{text}")
    return p


def shade(cell, hex_fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hex_fill)
    tcpr.append(shd)


def table(headers, rows, widths=None, size=10, align_right=()):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(size)
        shade(c, "D9E2F3")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            add_runs(p, str(v), size=size)
            if i in align_right:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for row in t.rows:
        for c in row.cells:
            c.paragraphs[0].paragraph_format.space_after = Pt(0)
            c.paragraphs[0].paragraph_format.line_spacing = 1.0
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    for row in t.rows:   # keep each row on one page
        trp = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit"); cs.set(qn("w:val"), "true"); trp.append(cs)
    # repeat header row on each page
    trpr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trpr.append(th)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


TABLE_NO = [0]
FIG_NO = [0]


def table_caption(text):
    TABLE_NO[0] += 1
    p = doc.add_paragraph(style="Caption")
    p.add_run(f"Table {TABLE_NO[0]}: {text}")
    p.paragraph_format.keep_with_next = True
    return TABLE_NO[0]


def figure(path, caption, width=5.9):
    FIG_NO[0] += 1
    doc.add_picture(str(path), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph(style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(f"Figure {FIG_NO[0]}: {caption}")
    return FIG_NO[0]


def field(paragraph, instr):
    r = paragraph.add_run()
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin")
    i = OxmlElement("w:instrText"); i.set(qn("xml:space"), "preserve"); i.text = instr
    s = OxmlElement("w:fldChar"); s.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t"); t.text = "Right-click and choose Update Field to build the table of contents." if "TOC" in instr else "1"
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end")
    for x in (b, i, s, t, e):
        r._r.append(x)


def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


def row_of(key, label):
    for r in S["summary"][key]["rows"]:
        if r["label"] == label:
            return r
    raise KeyError(label)


def combined(key, labels):
    """share + Wilson CI for a combination of single-select answers"""
    import math
    s = S["summary"][key]; n = s["answered"]
    k = sum(r["count"] for r in s["rows"] if r["label"] in labels)
    z = 1.96; p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return k, n, p, max(0, c - h), min(1, c + h)


def fmt_date(iso):
    import datetime as _dt
    d = _dt.date.fromisoformat(iso[:10])
    return f"{d.day} {d.strftime('%B %Y')}"


def fmt_int(v):
    return f"{round(v):,}"


# ------------------------------------------------------------------ title page
for _ in range(3):
    para("")
para("PROJECT SYNOPSIS", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=13, after=18)
para("EcoTrace", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=26, after=4)
para("Integrating Consumer Behaviour and Reverse Logistics to Model E-Waste Circularity",
     bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=16, after=24)
para("A Joint Interdisciplinary Research Project", italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("Bachelor of Business Administration (BBA) and Bachelor of Technology (B.Tech)", align=WD_ALIGN_PARAGRAPH.CENTER, after=36)
para("Submitted by", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("[Names and roll numbers of BBA team members]", align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("[Names and roll numbers of B.Tech team members]", align=WD_ALIGN_PARAGRAPH.CENTER, after=18)
para("Under the guidance of", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("[Name and designation of faculty guide(s)]", align=WD_ALIGN_PARAGRAPH.CENTER, after=36)
para("[Department(s)]", align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("[Institution name, City]", align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("December 2026", align=WD_ALIGN_PARAGRAPH.CENTER, after=36)
para("Better Decisions. Smarter Logistics. A Cleaner Tomorrow.", italic=True, align=WD_ALIGN_PARAGRAPH.CENTER)

# new section for body (page numbers + header)
body = doc.add_section(WD_SECTION.NEW_PAGE)
body.different_first_page_header_footer = False
body.header.is_linked_to_previous = False
body.footer.is_linked_to_previous = False
hp = body.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hr = hp.add_run("EcoTrace — Project Synopsis"); hr.italic = True; hr.font.size = Pt(9)
fp = body.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
fp.add_run("Page ").font.size = Pt(9); field(fp, "PAGE")
doc.sections[0].different_first_page_header_footer = True   # title page: no header/footer

# ------------------------------------------------------------------ contents
p_toc = para("Table of Contents", bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, size=14, after=10)
from docx.enum.style import WD_STYLE_TYPE
for lvl, indent in ((1, 0), (2, 0.25)):
    try:
        ts = doc.styles[f"TOC {lvl}"]
    except KeyError:
        ts = doc.styles.add_style(f"TOC {lvl}", WD_STYLE_TYPE.PARAGRAPH)
    ts.base_style = doc.styles["Normal"]
    ts.paragraph_format.space_after = Pt(2)
    ts.paragraph_format.line_spacing = 1.0
    ts.paragraph_format.left_indent = Inches(indent)
field(doc.add_paragraph(), 'TOC \\o "1-2" \\h \\z \\u')
doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

# ------------------------------------------------------------------ abstract
q = S["meta"]
keep = row_of("habits", "Keep them at home")
door = row_of("channel", "Free doorstep pickup")
will = combined("willingness", ["Definitely yes", "Probably yes"])
sens = R["twin"]["sensitivity"]
boot = sens["bootstrap"]["devicesCollected"]
doc.add_heading("Abstract", level=1)
para(f"Electronic waste (e-waste) is accumulating in households because of consumer hoarding, data-privacy concerns, uncertainty "
     f"about residual value and the inconvenience of disposal. EcoTrace is a joint BBA–B.Tech project that links consumer-behaviour "
     f"research with reverse-logistics planning through a data-driven Digital Twin of an e-waste collection network. A structured "
     f"questionnaire (12 items) is being administered with a target sample of at least {TARGET} respondents; {N} responses had been "
     f"received by {fmt_date(q['last_response'])}. Early responses indicate that {keep['count']} of {N} respondents keep old devices at home, "
     f"{door['count']} of {N} prefer free doorstep pickup, and {will[0]} of {N} would definitely or probably use a free authorised "
     f"collection service; with so few responses these proportions carry wide 95% confidence intervals and are not generalisable. "
     f"The technology component has produced a working prototype: a data pipeline, an agent-based simulation in which each simulated "
     f"household reproduces a real respondent's answers and is located on one of {R['twin']['buildings']['count']:,} satellite-derived "
     f"building footprints in Jammu, an interactive dashboard with scenario comparison and sensitivity analysis, and a live link to a "
     f"pickup-booking page and a driver application. The sensitivity analysis shows that, at the current sample size, uncertainty from "
     f"the survey sample itself is the largest single source of variation in simulated outcomes, which reinforces the need to complete "
     f"primary data collection before drawing conclusions.")
para("**Keywords:** e-waste, consumer behaviour, reverse logistics, digital twin, agent-based simulation, circular economy, India")

# ------------------------------------------------------------------ 1 introduction
doc.add_heading("1. Introduction and Background", level=1)
para("The increasing consumption of electronic devices has contributed to a rapid rise in electronic waste. A significant quantity "
     "of discarded electronic products remains stored in households due to consumer hoarding, privacy concerns, lack of awareness "
     "regarding residual product value, and the inconvenience associated with disposal and recycling.")
para("Effective e-waste management requires more than collection infrastructure. It requires an understanding of consumer behaviour "
     "alongside an efficient reverse-logistics system that moves discarded electronic products from consumers to appropriate "
     "collection and recycling channels.")
para("EcoTrace proposes an interdisciplinary approach that integrates consumer behaviour, logistics management, data analytics and "
     "digital technology to understand and improve e-waste collection systems. Its distinguishing feature is that behavioural "
     "evidence collected by the management team is translated directly into the parameters of a simulation model built by the "
     "technology team, so that collection strategies can be compared on a common, transparent basis.")

# ------------------------------------------------------------------ 2 problem
doc.add_heading("2. Problem Statement", level=1)
para("Several behavioural and operational barriers limit the effectiveness of e-waste collection:")
bullet("**Consumer side:** concerns about personal data security, uncertainty about the resale or scrap value of devices, and "
       "insufficient incentives discourage households from disposing of unused electronics.")
bullet("**Operational side:** transportation distance, inconvenient collection points, waiting time and limited accessibility of "
       "collection facilities create additional friction.")
para("The project investigates how these interconnected factors influence disposal decisions and collection efficiency, and how "
     "alternative collection and incentive strategies might change outcomes.")

# ------------------------------------------------------------------ 3 objectives
doc.add_heading("3. Objectives of the Study", level=1)
for o in [
    "To examine consumer attitudes, perceptions and behavioural barriers towards e-waste disposal and recycling.",
    "To understand the influence of data-privacy concerns, residual-value perceptions and financial incentives on consumer participation.",
    "To analyse consumer preferences regarding e-waste collection channels, collection distances and convenience.",
    "To identify logistical constraints affecting the efficiency of reverse-logistics networks.",
    "To analyse the relationship between consumer behaviour and operational performance in e-waste collection.",
    "To explore the application of digital-twin technology for simulating and optimising e-waste collection networks.",
    "To develop an interactive dashboard for evaluating different collection and incentive scenarios.",
]:
    numbered(o, restart=(o.startswith("To examine")))

# ------------------------------------------------------------------ 4 scope
doc.add_heading("4. Scope and Major Areas of Research", level=1)
doc.add_heading("4.1 Consumer Behaviour (Management / BBA component)", level=2)
for b in ["Psychological barriers and data-security concerns.", "Consumer perceptions of the residual value of electronic products.",
          "Consumer willingness to participate in recycling programmes.",
          "Responsiveness to incentives such as instant cash payments, carbon credits and discount vouchers.",
          "Consumer preferences and disposal decision-making patterns."]:
    bullet(b)
doc.add_heading("4.2 Logistics and Operations Management", level=2)
for b in ["Distance consumers are willing to travel to collection centres.",
          "Preferences for doorstep collection, retail drop-off points and municipal collection camps.",
          "Waiting time and scheduling convenience.", "Packaging and transportation requirements.",
          "Operational factors influencing collection rates."]:
    bullet(b)
doc.add_heading("4.3 Technology and Simulation (B.Tech component)", level=2)
for b in ["Digitisation of survey data through a reproducible processing pipeline.",
          "An agent-based Digital Twin of a household e-waste collection network on real geography.",
          "An interactive dashboard for scenario comparison, sensitivity analysis and live operational data.",
          "Integration of real pickup bookings and vehicle locations to move from simulation towards a true digital twin."]:
    bullet(b)
para("**Geographical scope.** The service area is defined by the PIN codes reported by respondents. In the current data, "
     f"{sum(p['count'] for p in S['pins'] if p['pin'].startswith(('180', '182')))} of {N} responses carry PIN codes beginning 180 or 182; "
     f"{len(R['twin']['anchors'])} PIN codes were located by geocoding within Jammu and form the simulation area, while "
     f"{len(R['twin']['excluded'])} PIN codes lying more than 40 km from the main cluster were excluded from the map (their respondents "
     "still contribute behavioural data).")

# ------------------------------------------------------------------ 5 methodology
doc.add_heading("5. Research Methodology", level=1)
doc.add_heading("5.1 Research Design", level=2)
para("The study follows an interdisciplinary, survey-based and data-driven design. Primary survey data describe consumer behaviour; "
     "a simulation model translates that behaviour into operational outcomes under alternative collection strategies; and a live "
     "data link allows the model to be compared with real operations during a pilot.")
doc.add_heading("5.2 Primary Data Collection", level=2)
para(f"A structured online questionnaire of 12 items (Appendix A) collects information on household electronics, stored devices, "
     f"disposal habits, barriers, awareness, incentive preferences, collection-channel preferences, travel distance, willingness to use "
     f"an authorised service, desired platform features and locality (PIN code). The target sample is N ≥ {TARGET}. "
     f"Sampling approach and respondent recruitment: [to be described by the BBA team, e.g. sampling frame, method, inclusion criteria].")
doc.add_heading("5.3 Data Processing", level=2)
para("Survey exports (.xlsx or .csv) are processed by a reproducible pipeline that maps questions to fields, splits multi-select "
     "answers, normalises PIN codes, flags data-quality issues (for example, more options selected than a question permits) and "
     "computes summary statistics. The same pipeline output feeds both the analysis dashboard and the simulation, so that every "
     "figure can be regenerated when new responses arrive.")
doc.add_heading("5.4 Statistical Analysis", level=2)
para("Proportions are reported with 95% confidence intervals computed by the Wilson score method, which behaves well for small "
     "samples (Wilson, 1927). Uncertainty arising from the limited sample is additionally assessed by bootstrap resampling of "
     "respondents (Efron, 1979). Further behavioural and statistical analysis (for example, associations between barriers, incentives "
     "and willingness) will be undertaken by the BBA team once the target sample is reached: [planned tests to be specified].")
doc.add_heading("5.5 Digital Twin Model", level=2)
para("The Digital Twin is an agent-based, discrete-event simulation. Its main elements are:")
bullet("**Households.** Each simulated household copies the answers of one survey respondent drawn at random with replacement "
       "(stored devices and device types, willingness, motivators, main barrier, preferred channel and travel distance).")
bullet(f"**Locations.** Households are placed on real building footprints ({R['twin']['buildings']['count']:,} buildings from the "
       f"Microsoft Global ML Building Footprints dataset, licensed under ODbL) around the geocoded PIN-code locations, weighted by "
       f"footprint area and distance. Which household occupies which building is synthetic.")
bullet("**Decisions.** A household's probability of handing in its devices within the planning horizon is derived from its stated "
       "willingness and increased when a scenario offers one of its chosen motivators or removes its stated main barrier.")
bullet("**Channels.** Households use doorstep pickup when offered and preferred, otherwise the nearest drop-off centre within their "
       "stated travel distance; if neither is available the demand is recorded as unmet.")
bullet("**Operations.** Doorstep requests enter a first-in-first-out queue served by vans within shift hours; vans follow road routes "
       "obtained from a routing service (OSRM or Mapbox), with straight-line estimates as a fallback. Centre locations can be optimised "
       "by k-means++ clustering (Arthur & Vassilvitskii, 2007) or placed manually.")
para("Every input is labelled by provenance. Table 1 separates survey-derived inputs from geocoded, real-world, live and assumed inputs.")
table_caption("Data provenance of Digital Twin inputs")
table(["Input", "Source", "Status"], [
    ["Household behaviour (willingness, motivators, barrier, devices, channel, distance)", f"Survey responses (n = {N})", "Measured (small sample)"],
    ["Service area", "Survey PIN codes geocoded via OpenStreetMap Nominatim", "Real"],
    ["Building locations and footprint areas", "Microsoft Global ML Building Footprints (ODbL)", "Real"],
    ["Household-to-building assignment", "Weighted random placement", "Synthetic"],
    ["Road distances and routes", "OSRM / Mapbox routing services", "Real road network"],
    ["Bookings, van GPS positions, collections", "Booking page and driver application", "Live (pilot)"],
    ["Stated intention → actual behaviour; incentive effects", "Model assumptions (Appendix B)", "Assumed — to be calibrated"],
    ["Speeds, shifts, capacities, patience, device weights, building heights", "Placeholder values (Appendix B)", "Assumed — to be replaced"],
], widths=[2.6, 2.6, 1.3])
doc.add_heading("5.6 Scenario Evaluation and Sensitivity Analysis", level=2)
para("Scenarios vary the number and location of drop-off centres, the availability and capacity of doorstep pickup, and incentives "
     "(instant cash, certified data deletion, exchange offers, awareness campaigns). Two scenarios can be run side by side with the "
     "same households and the same random draws, so that differences reflect the scenario rather than chance. One-at-a-time "
     "sensitivity analysis varies each assumption between placeholder low and high values to show which assumptions most influence "
     "results; a survey-sampling bootstrap shows how much the small sample alone can move them.")
doc.add_heading("5.7 Live Data Integration and Deployment", level=2)
para("To move from simulation towards a true digital twin, the prototype includes a pickup-booking page for residents and a driver "
     "application that reports vehicle positions and confirms collections. Real bookings appear in the twin as they are made and are "
     "served alongside simulated demand. The prototype is hosted on Amazon Web Services (Mumbai region) behind HTTPS, with role-based "
     "access for dispatchers and drivers, private status links for residents and no collection of names or phone numbers.")

# ------------------------------------------------------------------ 6 status
doc.add_heading("6. Current Status and Progress", level=1)
para(f"Current stage: questionnaire development completed; primary data collection under way ({N} of {TARGET} target responses, "
     f"{pct(N / TARGET, 0)}); technology prototype completed and deployed for testing.")
table_caption("Status of work packages")
table(["Work package", "Responsibility", "Status"], [
    ["Project framework and research areas", "Joint", "Completed"],
    ["Questionnaire design", "BBA", "Completed"],
    ["Primary data collection", "BBA", f"In progress ({N}/{TARGET})"],
    ["Survey data pipeline and quality checks", "B.Tech", "Completed (prototype)"],
    ["Survey analysis dashboard", "B.Tech", "Completed (prototype)"],
    ["Digital Twin simulation on real geography", "B.Tech", "Completed (prototype)"],
    ["Scenario comparison and sensitivity analysis", "B.Tech", "Completed (prototype)"],
    ["Booking page, driver app and live link", "B.Tech", "Completed (prototype; field testing pending)"],
    ["Cloud deployment with access control", "B.Tech", "Completed (prototype)"],
    ["Statistical and behavioural analysis at full sample", "BBA", "Planned"],
    ["Replacement of assumptions with researched values", "BBA with B.Tech", "Planned"],
    ["Final scenario study, recommendations and report", "Joint", "Planned"],
], widths=[3.4, 1.4, 1.7])

# ------------------------------------------------------------------ 7 findings
doc.add_heading(f"7. Preliminary Findings (n = {N})", level=1)
para(f"**Caution.** The figures below describe the {N} responses received between {fmt_date(q['first_response'])} and "
     f"{fmt_date(q['last_response'])}. They are reported to demonstrate the analysis method and must not be generalised; the 95% "
     f"confidence intervals are wide, and the sample is concentrated in one age group and one locality.", italic=False)
doc.add_heading("7.1 Respondent Profile and Data Quality", level=2)
age = S["summary"]["age"]["rows"]
para("Age groups: " + "; ".join(f"{r['label']}: {r['count']} ({pct(r['share'])})" for r in age) + ". "
     f"The pipeline raised {S['quality_flags']} data-quality flags, all of them multi-select answers exceeding the permitted number of "
     f"choices ({S['quality_by_field'].get('motivators', 0)} for the motivator question, which allows two; "
     f"{S['quality_by_field'].get('features', 0)} for the platform-features question, which allows three). Response validation should "
     f"be enabled in the form before further collection.")
doc.add_heading("7.2 Key Indicators", level=2)
def ind(label, key, ans):
    r = row_of(key, ans)
    return [label, f"{r['count']} / {S['summary'][key]['answered']}", pct(r["share"]), f"{pct(r['ci_low'])} – {pct(r['ci_high'])}"]
k_will = combined("willingness", ["Definitely yes", "Probably yes"])
k_store = combined("stored", ["3–5", "6–10"])
table_caption("Selected indicators with Wilson 95% confidence intervals")
table(["Indicator", "Count", "Share", "95% CI"], [
    ind("Keep old devices at home", "habits", "Keep them at home"),
    ["Store three or more unused devices", f"{k_store[0]} / {k_store[1]}", pct(k_store[2]), f"{pct(k_store[3])} – {pct(k_store[4])}"],
    ind("Prefer free doorstep pickup", "channel", "Free doorstep pickup"),
    ["Would definitely or probably use a free authorised service", f"{k_will[0]} / {k_will[1]}", pct(k_will[2]), f"{pct(k_will[3])} – {pct(k_will[4])}"],
    ind("Motivated by instant cash / UPI payment", "motivators", "Instant cash / UPI payment"),
    ind("Motivated by free doorstep collection", "motivators", "Free doorstep collection"),
    ind("Motivated by secure personal data deletion", "motivators", "Secure personal data deletion"),
    ind("Main barrier: do not know where to recycle", "barrier", "I do not know where to recycle them"),
    ind("Main barrier: concerned about personal data", "barrier", "I am concerned about personal data"),
    ind("Most useful feature: book doorstep collection", "features", "Book doorstep collection"),
], widths=[3.3, 0.9, 0.9, 1.4], align_right=(1, 2, 3))
para("Distance willing to travel: " + "; ".join(f"{r['label']}: {r['count']}" for r in S["summary"]["distance"]["rows"]) +
     ". No respondent selected a distance above 3 km; whether the form offered longer distances should be confirmed, since "
     "“Prefer doorstep pickup” is currently an answer option within the distance question.")
figure(FIG / "fig-survey.png", f"Survey analysis dashboard (n = {N}); bars show shares, whiskers show Wilson 95% confidence intervals.")

doc.add_heading("7.3 Illustrative Scenario Comparison", level=2)
cfg = R["poc"]["config"]
para(f"Table 4 compares five illustrative scenarios in the first version of the model ({cfg['households']:,} households on a "
     f"synthetic 10 × 10 km area, {cfg['horizonDays']}-day horizon, {cfg['runs']} Monte Carlo runs). Values are means with the 5th–95th "
     f"percentile across runs. These numbers depend on the assumptions in Appendix B and are illustrations of the method, not forecasts.")
table_caption("Illustrative scenario outcomes (first-version model)")
table(["Scenario", "Devices collected", "Household participation", "Mean doorstep wait (days)", "Cancelled requests"], [
    [f"{s['id']}: {s['name']}", f"{fmt_int(s['devicesCollected']['mean'])} ({fmt_int(s['devicesCollected']['p5'])}–{fmt_int(s['devicesCollected']['p95'])})",
     f"{pct(s['participationRate']['mean'])}", f"{s['meanWaitDays']['mean']:.1f}", fmt_int(s['cancelled']['mean'])]
    for s in R["poc"]["scenarios"]], widths=[2.4, 1.4, 1.0, 1.0, 0.8], size=9.5, align_right=(1, 2, 3, 4))
sc = {s["id"]: s for s in R["poc"]["scenarios"]}
para(f"Under these assumptions, adding doorstep pickup (C) raises devices collected from about {fmt_int(sc['A']['devicesCollected']['mean'])} "
     f"to {fmt_int(sc['C']['devicesCollected']['mean'])}, largely because {row_of('distance', 'Prefer doorstep pickup')['count']} of {N} "
     f"respondents answered “Prefer doorstep pickup” to the distance question and are modelled as travelling at most 0.5 km. Adding "
     f"incentives with a single van (D) creates queueing (mean wait {sc['D']['meanWaitDays']['mean']:.1f} days, about "
     f"{fmt_int(sc['D']['cancelled']['mean'])} cancelled requests), which a second van (E) removes. The size of these effects is "
     f"sensitive to assumptions, as Section 7.4 shows.")
figure(FIG / "fig-twin-2d.png", "Live Digital Twin: households on real building footprints in Jammu, vans on road routes, centres and live "
       "indicators (screenshot from a test run).")
figure(FIG / "fig-compare.png", "Side-by-side comparison: scenario A (2 vans) versus scenario B (4 vans, instant cash, data deletion) "
       "with identical households and random draws (screenshot from a test run).")

doc.add_heading("7.4 Sensitivity and Sampling Uncertainty", level=2)
c = sens["config"]
base = sens["base"]["devicesCollected"]
rows = sorted(sens["rows"], key=lambda r: -abs(r["highRes"]["devicesCollected"] - r["lowRes"]["devicesCollected"]))
para(f"In the current Digital Twin ({c['households']:,} households, {c['days']} days, {c['centres']} optimised centres, doorstep pickup "
     f"with {c['vans']} vans, {c['reps']} replications per setting), the default configuration yields about {fmt_int(base)} devices "
     f"collected. Table 5 shows how this changes when each assumption is set to a placeholder low or high value, and when the survey "
     f"responses are resampled ({c['bootstrap']} bootstrap samples).")
table_caption("Sensitivity of devices collected (30 days) to assumptions and to the survey sample")
trs = [[f"Survey sampling (bootstrap of {N} responses)", "P5 – P95", fmt_int(boot["p5"]), fmt_int(boot["p95"]), fmt_int(boot["p95"] - boot["p5"])]]
trs += [[r["label"], f"{r['low']} → {r['high']}", fmt_int(r["lowRes"]["devicesCollected"]), fmt_int(r["highRes"]["devicesCollected"]),
         fmt_int(abs(r["highRes"]["devicesCollected"] - r["lowRes"]["devicesCollected"]))] for r in rows]
table(["Source of variation", "Range tested", "Result (low)", "Result (high)", "Swing"], trs,
      widths=[2.6, 1.2, 0.9, 0.9, 0.8], size=9.5, align_right=(2, 3, 4))
para(f"Two findings follow. First, the survey sample itself produces the widest range ({fmt_int(boot['p5'])} to {fmt_int(boot['p95'])} "
     f"devices), ahead of every individual assumption; completing data collection is therefore the most valuable next step. Second, "
     f"among assumptions, the conversion from stated willingness to actual behaviour dominates; operational parameters such as van "
     f"speed and service time do not change devices collected in this configuration because van capacity is not binding, although they "
     f"do affect waiting times. The travel limit for respondents who prefer doorstep pickup has no effect here because doorstep "
     f"pickup is offered in this configuration; it matters in scenarios without doorstep service (Section 7.3). The low/high "
     f"ranges are placeholders and should be replaced with researched values.")
figure(FIG / "fig-sensitivity.png", "Sensitivity analysis (tornado chart) as displayed in the dashboard.")

# ------------------------------------------------------------------ 8 roles
doc.add_heading("8. Division of Responsibilities", level=1)
table_caption("Division of responsibilities")
table(["Management (BBA) students", "Technology (B.Tech) students"], [
    ["Questionnaire design and survey administration", "Digital data structures and processing pipeline"],
    ["Primary data collection and organisation", "Data integration and quality checks"],
    ["Consumer behaviour and statistical analysis", "Digital Twin simulation model"],
    ["Identification of operational and logistical constraints", "Interactive executive dashboard"],
    ["Behavioural assumptions and business parameters for the simulation (replacing the placeholders in Appendix B)",
     "Visualisation of collection networks and scenario outcomes; live booking and driver integration; deployment"],
], widths=[3.25, 3.25])

# ------------------------------------------------------------------ 9 work plan
doc.add_heading("9. Work Plan", level=1)
para("Planned phases are listed below; dates are to be agreed with the faculty guide.")
table_caption("Work plan")
table(["Phase", "Activities", "Timeline"], [
    ["1. Data collection", f"Complete survey to N ≥ {TARGET}; enable response validation; broaden respondent profile", "[dates]"],
    ["2. Analysis", "Statistical and behavioural analysis; identify incentive and channel effects", "[dates]"],
    ["3. Parameterisation", "Replace assumptions with researched or measured values; document sources", "[dates]"],
    ["4. Simulation study", "Run and compare collection and incentive scenarios; sensitivity analysis at full sample", "[dates]"],
    ["5. Pilot (optional)", "Field-test booking page and driver app with a small number of households", "[dates]"],
    ["6. Reporting", "Recommendations, final report and presentation", "[dates]"],
], widths=[1.4, 4.0, 1.1])

# ------------------------------------------------------------------ 10 outcomes
doc.add_heading("10. Expected Outcomes", level=1)
for o in ["An evidence-based understanding of consumer behaviour and barriers associated with e-waste disposal.",
          "Identification of effective consumer incentives and collection-channel preferences.",
          "Data-driven insights into reverse logistics and collection efficiency.",
          "A Digital Twin framework for testing alternative collection strategies on real geography.",
          "An interactive dashboard to visualise network performance and scenario outcomes, linked to live operational data.",
          "Recommendations for improving e-waste collection, consumer participation and resource circularity."]:
    numbered(o, restart=o.startswith("An evidence-based"))

# ------------------------------------------------------------------ 11 limitations
doc.add_heading("11. Limitations", level=1)
for b in [f"**Sample size and composition.** {N} responses to date; mostly one age group and one locality. Results are not generalisable until the target sample is reached and broadened.",
          "**Stated versus actual behaviour.** The survey measures intentions; the conversion to behaviour in the model is an assumption to be calibrated.",
          "**Assumed parameters.** Incentive effects, speeds, capacities, waiting tolerance, device weights and building heights are placeholders (Appendix B).",
          "**Questionnaire coverage.** Waiting time, packaging requirements, carbon credits and perceived residual value are listed as research areas but are not directly measured by the current questionnaire.",
          "**Not yet modelled.** Costs, emissions, recycler capacity, traffic by time of day and informal-sector collectors.",
          "**Prototype status.** The live booking and driver components have not been field-tested; the deployment uses shared role passwords and a single server."]:
    bullet(b)

# ------------------------------------------------------------------ 12 ethics
doc.add_heading("12. Ethical Considerations and Data Protection", level=1)
for b in ["Survey participation should be voluntary and informed: [consent statement used in the form to be inserted].",
          "The survey does not request names or contact details; PIN codes are used only to define the study area.",
          "The booking page stores only a pickup location, device counts and an optional short note; residents can view only their own booking through a private link.",
          "Survey data and booking data are accessible only to authorised project staff; raw survey files are not published.",
          "Third-party data are used under their licences (building footprints under ODbL; OpenStreetMap data with attribution)."]:
    bullet(b)

# ------------------------------------------------------------------ 13 conclusion
doc.add_heading("13. Conclusion", level=1)
para("EcoTrace connects the human and operational dimensions of e-waste management. The management research identifies why "
     "households hold on to devices and what would change their behaviour; the technology work turns those findings into a Digital "
     "Twin in which collection strategies can be tested transparently on real geography and, ultimately, against live operations. "
     "With the prototype in place, the decisive next step is completing primary data collection: the analysis already shows that the "
     "survey sample, more than any modelling assumption, currently limits what can be concluded.")

# ------------------------------------------------------------------ references
doc.add_heading("References", level=1)
for ref in [
    "Arthur, D., & Vassilvitskii, S. (2007). k-means++: The advantages of careful seeding. In Proceedings of the Eighteenth Annual ACM-SIAM Symposium on Discrete Algorithms (SODA ’07) (pp. 1027–1035).",
    "Efron, B. (1979). Bootstrap methods: Another look at the jackknife. The Annals of Statistics, 7(1), 1–26.",
    "Microsoft. (n.d.). Global ML Building Footprints (data set). https://github.com/microsoft/GlobalMLBuildingFootprints (licensed under ODbL 1.0; accessed 1 December 2026).",
    "OpenStreetMap contributors. (n.d.). OpenStreetMap and Nominatim geocoding service. https://www.openstreetmap.org (accessed 1 December 2026).",
    "Project OSRM. (n.d.). Open Source Routing Machine. https://project-osrm.org (accessed 1 December 2026).",
    "Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. Journal of the American Statistical Association, 22(158), 209–212.",
    "[Add literature on e-waste generation, consumer disposal behaviour and reverse logistics reviewed by the team.]",
]:
    p = para(ref, align=WD_ALIGN_PARAGRAPH.LEFT, after=4)
    p.paragraph_format.left_indent = Inches(0.4); p.paragraph_format.first_line_indent = Inches(-0.4)

# ------------------------------------------------------------------ appendices
doc.add_page_break()
doc.add_heading("Appendix A: Questionnaire Items", level=1)
para("Response options shown are those observed in the responses received so far; the form may offer additional options.", italic=True)
QUESTIONS = [
    ("age", "What is your age group?", "Single choice"),
    ("owned", "Which electronic products does your household currently own or use?", "Multiple choice"),
    ("stored", "Approximately how many unused, damaged or unwanted electronic products are currently stored in your household?", "Single choice"),
    ("habits", "What do you usually do with old, damaged or unused electronic products?", "Multiple choice"),
    ("barrier", "What is the biggest reason you do not dispose of or recycle your old electronic products?", "Single choice"),
    ("familiarity", "How familiar are you with e-waste and its environmental impact?", "Single choice"),
    ("motivators", "What would motivate you most to recycle your old electronic products? (Choose up to two)", "Multiple choice (max. 2)"),
    ("channel", "Which e-waste collection method would you prefer?", "Single choice"),
    ("distance", "How far would you be willing to travel to dispose of your e-waste?", "Single choice"),
    ("willingness", "Would you use a free, authorised e-waste collection service available in your locality?", "Single choice"),
    ("features", "Which features would you find most useful in an e-waste collection platform? (Choose up to three)", "Multiple choice (max. 3)"),
    (None, "What is your PIN code or locality?", "Short text"),
]
table_caption("Questionnaire items")
table(["#", "Question", "Format", "Options observed"], [
    [str(i + 1), qtext, fmt, "; ".join(r["label"] for r in S["summary"][key]["rows"]) if key else "Free text (6-digit PIN code)"]
    for i, (key, qtext, fmt) in enumerate(QUESTIONS)], widths=[0.3, 2.4, 1.1, 2.7], size=9)

doc.add_heading("Appendix B: Model Assumptions and Placeholder Values", level=1)
para("None of the following values is measured by the survey. They are placeholders to be replaced with researched or measured values, "
     "with sources recorded.", italic=True)
table_caption("Assumptions used in the Digital Twin")
table(["Parameter", "Default", "Range tested in sensitivity analysis"], [
    ["Probability of acting within 30 days: “Definitely yes” / “Probably yes” / “Not sure” / “Probably not” / “Definitely not”", "0.80 / 0.50 / 0.25 / 0.10 / 0.00", "All scaled ×0.5 to ×1.5"],
    ["Relative lift per motivator offered by the scenario", "0.25", "0.10 – 0.40"],
    ["Relative lift when the main barrier is removed", "0.50", "0.25 – 0.75"],
    ["Maximum travel for respondents preferring doorstep pickup", "0.5 km", "0.25 – 1.5 km"],
    ["Road distance / straight-line distance (when routing unavailable)", "1.3", "1.15 – 1.5"],
    ["Doorstep patience before cancellation", "3 days", "1 – 7 days"],
    ["Van speed", "18 km/h", "12 – 25 km/h"],
    ["Minutes per pickup", "6", "4 – 10"],
    ["Maximum stops per van trip / van capacity", "12 stops / 60 devices", "6 – 18 stops"],
    ["Van shift; centre opening hours; household decision hours", "09:00–18:00; 10:00–19:00; 08:00–21:00", "—"],
    ["Household spread around PIN-code location (σ)", "1.2 km", "0.8 – 2.0 km"],
    ["Device weights; building heights", "Illustrative per type; 1–4 floors", "—"],
], widths=[3.3, 1.7, 1.5], size=9)

doc.add_heading("Appendix C: Software Artefacts", level=1)
table_caption("Prototype components")
table(["Component", "Location in project folder", "Purpose"], [
    ["Survey pipeline", "poc/pipeline/build_data.py", "Cleans the survey export; computes statistics and quality flags"],
    ["Analysis dashboard (first version)", "poc/dashboard/", "Survey charts, first-version simulation, scenario comparison"],
    ["Building pipeline", "twin/pipeline/fetch_buildings.py", "Geocodes PIN codes; extracts building footprints for the area"],
    ["Digital Twin engine", "twin/engine.js", "Agent-based discrete-event simulation"],
    ["Sensitivity analysis", "twin/sensitivity.js", "One-at-a-time sensitivity and survey bootstrap"],
    ["Twin interface", "twin/index.html, app.js, view2d.js, view3d.js", "2D/3D maps, A/B comparison, live indicators"],
    ["Server", "twin/server.py", "Bookings, vehicle positions, live updates, access control"],
    ["Booking page / driver app", "twin/book.html, twin/driver.html", "Resident bookings; driver GPS and confirmations"],
    ["Deployment", "twin/deploy/", "AWS deployment, update, teardown and smoke tests"],
    ["Figures and results for this synopsis", "docs/", "Reproducible computation of every figure quoted"],
], widths=[1.7, 2.3, 2.5], size=9)

# fields (TOC, page numbers) are refreshed by docs/finalize_in_word.ps1

core = doc.core_properties
core.title = "EcoTrace — Project Synopsis"
core.subject = "Integrating Consumer Behaviour and Reverse Logistics to Model E-Waste Circularity"
core.author = "EcoTrace project team"
core.keywords = "e-waste; reverse logistics; digital twin; consumer behaviour"

out = HERE / "EcoTrace_Project_Synopsis.docx"
doc.save(out)
print("Saved", out, "| tables:", TABLE_NO[0], "| figures:", FIG_NO[0])


"""Builds docs/startup/EcoTrace_Startup_Research_Report.docx (incubator / startup-competition audience).

Every survey number comes from analysis.json / poc/data/survey_clean.json, every simulation number from
docs/results.json / ops.json, every cost number from economics.json, and every external figure from the
numbered references (verified 7 December 2026; see Appendix D). Placeholders the team must complete are
[in square brackets] and highlighted yellow.

Run (Python with python-docx), from the project root:
  python docs/startup/analysis.py && node docs/compute_results.js && node docs/startup/ops_metrics.js
  python docs/startup/economics.py && python docs/startup/make_figures.py && python docs/startup/build_report.py
  powershell -File docs/finalize_in_word.ps1 -Docx docs/startup/EcoTrace_Startup_Research_Report.docx
"""
import json
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Inches, RGBColor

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
TARGET = A["meta"]["target_n"]
NAVY = RGBColor(0x0E, 0x3D, 0x7E)
FONT = "Calibri"

doc = Document()


# ------------------------------------------------------------------ styles
def set_font(style, name=FONT, size=11, bold=None, color=None):
    style.font.name = name
    style.font.size = Pt(size)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts"); rpr.append(rfonts)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(a), name)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rfonts.get(qn(a)) is not None:
            del rfonts.attrib[qn(a)]
    if bold is not None:
        style.font.bold = bold
    if color is not None:
        style.font.color.rgb = color


set_font(doc.styles["Normal"], size=11)
doc.styles["Normal"].paragraph_format.space_after = Pt(6)
doc.styles["Normal"].paragraph_format.line_spacing = 1.15
for lvl, size in ((1, 16), (2, 12.5), (3, 11)):
    st = doc.styles[f"Heading {lvl}"]
    set_font(st, size=size, bold=True, color=NAVY)
    st.paragraph_format.space_before = Pt(16 if lvl == 1 else 10)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.keep_with_next = True
    st.font.italic = False
set_font(doc.styles["Caption"], size=9, bold=False, color=RGBColor(0x44, 0x44, 0x44))
doc.styles["Caption"].font.italic = True
for nm in ("List Bullet", "List Bullet 2"):
    set_font(doc.styles[nm], size=11)

sec = doc.sections[0]
sec.left_margin = sec.right_margin = Inches(0.95)
sec.top_margin, sec.bottom_margin = Inches(0.9), Inches(0.85)


# ------------------------------------------------------------------ helpers
def add_runs(p, text, bold=False, italic=False, size=None, color=None):
    """**bold** segments and [placeholder] (yellow) segments; reference markers like [R4] stay plain."""
    for part in re.split(r"(\*\*[^*]+\*\*|\[(?!R\d)[^\]]*\])", text):
        if not part:
            continue
        r = p.add_run(part[2:-2] if part.startswith("**") else part)
        r.bold = bold or part.startswith("**")
        r.italic = italic
        if size:
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = color
        if part.startswith("[") and part.endswith("]"):
            r.font.highlight_color = 7
    return p


def para(text="", bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.LEFT, size=None, after=None, color=None):
    p = doc.add_paragraph()
    p.alignment = align
    if text:
        add_runs(p, text, bold=bold, italic=italic, size=size, color=color)
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    return p


def bullet(text, level=0):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    p.paragraph_format.space_after = Pt(3)
    add_runs(p, text)
    return p


def shade(cell, hex_fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hex_fill)
    tcpr.append(shd)


def borders(cell, color="1B64BE", left_only=False):
    tcpr = cell._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for side in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{side}")
        if left_only and side != "left":
            e.set(qn("w:val"), "nil")
        else:
            e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "24" if left_only else "4"); e.set(qn("w:color"), color)
        b.append(e)
    tcpr.append(b)


def callout(title, lines, fill="EEF5FD"):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.rows[0].cells[0]
    shade(c, fill); borders(c, left_only=True)
    c.paragraphs[0].text = ""
    add_runs(c.paragraphs[0], title, bold=True, color=NAVY)
    for ln in lines:
        p = c.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(2)
        add_runs(p, ln, size=10.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def table(headers, rows, widths=None, size=9.5, align_right=()):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(size)
        shade(c, "CCE3FD")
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
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.0
        trp = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit"); cs.set(qn("w:val"), "true"); trp.append(cs)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); t.rows[0]._tr.get_or_add_trPr().append(th)
    if len(t.rows) <= 12:  # keep short tables on one page
        for row in t.rows[:-1]:
            for c in row.cells:
                for p in c.paragraphs:
                    p.paragraph_format.keep_with_next = True
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


TABLE_NO, FIG_NO = [0], [0]


def table_caption(text):
    TABLE_NO[0] += 1
    p = doc.add_paragraph(style="Caption")
    p.add_run(f"Table {TABLE_NO[0]}: {text}")
    p.paragraph_format.keep_with_next = True
    return TABLE_NO[0]


def figure(path, caption, width=6.3):
    FIG_NO[0] += 1
    doc.add_picture(str(path), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    p = doc.add_paragraph(style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(f"Figure {FIG_NO[0]}: {caption}")


def field(paragraph, instr, placeholder="1"):
    r = paragraph.add_run()
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin")
    i = OxmlElement("w:instrText"); i.set(qn("xml:space"), "preserve"); i.text = instr
    s = OxmlElement("w:fldChar"); s.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t"); t.text = placeholder
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end")
    for x in (b, i, s, t, e):
        r._r.append(x)


def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


def ci(o):
    return f"{pct(o['ci_low'])}–{pct(o['ci_high'])}"


def row_of(key, label):
    return next(r for r in S[key]["rows"] if r["label"] == label)


def fi(v):
    return f"{round(v):,}"


def inr_lakh(v):
    return f"₹{v / 1e5:,.2f} lakh"


# ------------------------------------------------------------------ references (verified 7 Dec 2026)
REFS = [
    ("GEM", "Baldé, C. P., et al. (2024). The Global E-waste Monitor 2024. ITU & UNITAR. Press release 20 March 2024: https://unitar.org/about/news-stories/press/global-e-waste-monitor-2024-electronic-waste-rising-five-times-faster-documented-e-waste-recycling ; report: https://www.itu.int/en/ITU-D/Environment/Documents/Publications/2025/d-gen-e_waste.01-2024-pdf-e.pdf"),
    ("CPCB_NGT", "Central Pollution Control Board (13 November 2025). Report on behalf of CPCB in E.A. No. 04/2024 in O.A. No. 512/2018 (Shailesh Singh vs State of U.P. & Ors.), National Green Tribunal. https://www.greentribunal.gov.in/sites/default/files/news_updates/Report%20on%20behalf%20of%20CPCB%20in%20EA%20NO%2004%20of%202024%20IN%20OA%20No.%20512%20of%202018%20(Shailesh%20Singh%20Vs.%20State%20of%20U.P.%20&%20Ors.).pdf"),
    ("RS1177", "Rajya Sabha Unstarred Question No. 1177, answered 1 August 2024 (Ministry of Environment, Forest and Climate Change), as transcribed by Toxics Link: https://toxicslink.org/?p=8929 (secondary transcription; official text not opened)."),
    ("MOHUA", "Ministry of Housing and Urban Affairs (March 2025). India’s Leadership in Circular Economy — background note, 12th High-Level Regional 3R and Circular Economy Forum in Asia and the Pacific, 3–5 March 2025. https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/mar/doc202536514301.pdf"),
    ("RULES22", "Ministry of Environment, Forest and Climate Change (2 November 2022). E-Waste (Management) Rules, 2022, G.S.R. 801(E). https://moef.gov.in/uploads/2022/11/E-Waste-Management-Rules-2022.pdf"),
    ("AMEND24", "Ministry of Environment, Forest and Climate Change (8 March 2024). E-Waste (Management) Amendment Rules, 2024, G.S.R. 164(E). https://egazette.gov.in/writeReadData/2024/252788.pdf"),
    ("CPCB_EC", "Central Pollution Control Board (August 2024). Guidelines for Environment Compensation (EC) under E-Waste (Management) Rules, 2022, Table 3. Copy hosted by Tamil Nadu PCB: https://www.tnpcb.gov.in/PDF/Waste_Mngt/E-waste/EnvironmentalCompensation.pdf"),
    ("JKPCC", "Jammu & Kashmir Pollution Control Committee (2024). Report in E.A. No. 04/2024 in O.A. No. 512/2018, National Green Tribunal (in compliance with NGT order of 12 March 2024), including “Inventorisation of E-waste (2019-20)”. https://www.greentribunal.gov.in/sites/default/files/news_updates/Report%20by%20J%26KPCC%20in%20EA%20No.%2004%20of%202024%20IN%20OA%20No.%20512%20of%202018%20(Shailesh%20Singh%20Vs.%20State%20of%20U.P.%20%26%20Ors.).pdf"),
    ("JMC_CSP", "Jammu Municipal Corporation (n.d., c. 2017). City Sanitation Plan. https://jmc.jk.gov.in/adminjmcpanel/noticefiles/26122017496771538.pdf"),
    ("JMC_PR", "Jammu Municipal Corporation (29 April 2026). Press release: flagging off of 16 garbage collection vehicles including 10 door-to-door e-waste collection vehicles (HDFC Bank CSR, Parivartan). https://jmc.jk.gov.in/newsdetail.aspx?id=685"),
    ("JMC_RRR", "Jammu Municipal Corporation (n.d.). Public notice: Establishment of E-Waste Collection Facility at RRR Centres. https://jmc.jk.gov.in/adminjmcpanel/noticefiles/1911202516581653.pdf"),
    ("RISING", "Rising Kashmir (24 July 2023). Property Tax not possible this year, most likely after ULBs elections. https://risingkashmir.com/property-tax-not-possible-this-year-most-likely-after-ulbs-elections"),
    ("DIST", "District Administration Jammu (NIC). Demography (Census 2011). https://jammu.nic.in/demography/"),
    ("WAGE", "Labour & Employment Department, Government of Jammu and Kashmir (12 October 2022). S.O. 513 — minimum rates of wages, in force from 17 October 2022. https://rgp.jk.gov.in/pdf/SRO/SRO-2022/S.%20O.%20%20513%20%202022%20%20%20PDF.pdf"),
    ("WAGE24", "News On AIR (4 February 2026). J&K Govt revises minimum wages across skill categories. https://www.newsonair.gov.in/jk-govt-revises-minimum-wages-across-skill-categories-to-address-rising-inflation/ (no rupee rates given)."),
    ("TREO_PR", "Mahindra (29 October 2020). Mahindra launches new Treo Zor electric 3-wheeler cargo (press release). https://www.mahindra.com/news-room/press-release/en/mahindra-launches-new-treo-zor-electric-3-wheeler-cargo"),
    ("TREO_PRICE", "DriveSpark. Mahindra Treo Zor price (listing; city and date not stated). https://www.drivespark.com/trucks/mahindra/treo-zor/"),
    ("KABADI_RATE", "The Kabadiwala. Scrap rates — Delhi (undated web page). https://www.thekabadiwala.com/scrap-rates/delhi"),
    ("ATTERO", "pv magazine India (31 July 2024). Attero launches e-waste consumer take-back platform. https://www.pv-magazine-india.com/2024/07/31/attero-launches-e-waste-consumer-take-back-platform/ ; Autocar Pro (25 August 2025). Selsmart expands operations to over 25 cities. https://www.autocarpro.in/news/selsmart-expands-operations-to-over-25-cities-aims-for-rs-500-crore-revenue-by-fy26-128224"),
    ("KAROS", "YourStory (13 February 2018). Karo Sambhav. https://yourstory.com/2018/02/e-waste-karo-sambhav"),
    ("SCRAPUNCLE", "Entrackr (28 January 2026). ScrapUncle raises Rs 22 Cr in pre-Series A round. https://entrackr.com/snippets/clean-tech-startup-scrapuncle-raises-rs-22-cr-in-pre-series-a-round-11036941"),
    ("KABADIWALA", "YourStory (17 December 2022). Bhopal startup helping people get rid of waste (The Kabadiwala). https://yourstory.com/2022/12/bhopal-startup-helping-people-get-rid-waste"),
    ("HULLADEK", "YourStory (14 January 2025). Hulladek Recycling. https://yourstory.com/2025/01/hulladek-recycling-beating-skepticism-waste-management-e-waste"),
    ("CASHIFY", "TechCrunch (22 June 2022). Cashify bags $90 million. https://techcrunch.com/2022/06/22/smartphone-re-commerce-platform-cashify-bags-90-million-in-new-funding ; Cashify store, Gandhi Nagar, Jammu: https://www.cashify.in/offline-stores/cashify-store-gandhi-nagar-jammu-store-in-jammu"),
    ("ECORECO", "The Better India (7 April 2021). Ecoreco — Book My Junk. https://thebetterindia.com/252476/mumbai-e-waste-recycling-discard-dead-laptops-mobile-phones-computer-keyboard-ecoreco-book-my-junk-environment-india-nor41"),
    ("RECYKAL", "YourStory (11 April 2024). Recykal bags $13M in pre-Series B funding. https://yourstory.com/2024/04/climate-tech-startup-recykal-bags-13m-in-pre-series-b-funding-round"),
    ("INFORMAL", "Informal-sector estimates: MAIT–GTZ study as reported in Business India (2008), https://indiaenvironmentportal.org.in/news-clippings/a-compu-hazard ; Material Recycling Association of India as reported by Newslaundry (15 April 2025), https://www.newslaundry.com/2025/04/15/a-corporate-mutiny-threatens-indias-e-wonderland-dream"),
    ("WILSON", "Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. Journal of the American Statistical Association, 22(158), 209–212."),
    ("EFRON", "Efron, B. (1979). Bootstrap methods: Another look at the jackknife. The Annals of Statistics, 7(1), 1–26."),
    ("MSBF", "Microsoft. Global ML Building Footprints (ODbL 1.0). https://github.com/microsoft/GlobalMLBuildingFootprints ; OpenStreetMap contributors / Nominatim, https://www.openstreetmap.org"),
]
REF_NO = {k: i + 1 for i, (k, _) in enumerate(REFS)}


def R_(*keys):
    return "[" + ", ".join(f"R{REF_NO[k]}" for k in keys) + "]"


# ------------------------------------------------------------------ derived numbers
fun = {f["step"]: f for f in A["funnel"]}
F_STORE, F_WILL, F_DOOR, F_DEF = A["funnel"][1], A["funnel"][2], A["funnel"][3], A["funnel"][4]
SD = A["stored_devices"]
SEG = A["segments"]
CH = A["current_channels"]
ROB = A["robustness_multiselect"]["rows"]
will = {"k": F_WILL["k"], "n": N}
k_will = sum(r["count"] for r in S["willingness"]["rows"] if r["label"] in ("Definitely yes", "Probably yes"))
door_pref = row_of("channel", "Free doorstep pickup")
priv = row_of("barrier", "I am concerned about personal data")
age1824 = row_of("age", "18–24")
JMC_HH, JMC_POP11, JMC_POP16 = 117479, 576195, 689203
JK_T, JK_PC = 13602.56, 0.90
EPR_OBL_2425 = 937653  # MT, CPCB NGT report Table 2
EPR_floor_lo, EPR_floor_hi = 22, 34
epr_lo_cr = EPR_OBL_2425 * 1000 * EPR_floor_lo / 1e7
epr_hi_cr = EPR_OBL_2425 * 1000 * EPR_floor_hi / 1e7
addr = {k: JMC_HH * F_DOOR[k] for k in ("share", "ci_low", "ci_high")}
stock = {"mean": JMC_HH * SD["mean"], "lo": JMC_HH * SD["boot_p2_5"], "hi": JMC_HH * SD["boot_p97_5"]}
city_flow_t = JMC_POP16 * JK_PC / 1000
H = E["headline"]
base_run = E["base_model_run"]
van_year_t = base_run["pickupsPerVanDay"] * base_run["kgPerPickup"] * 300 / 1000
sens = R["twin"]["sensitivity"]
boot = sens["bootstrap"]["devicesCollected"]
conv_row = next(r for r in sens["rows"] if r["label"].startswith("Stated willingness"))
sc = {s["id"]: s for s in R["poc"]["scenarios"]}
meta = SV["meta"]


def fmt_date(iso):
    import datetime as _dt
    d = _dt.date.fromisoformat(iso[:10])
    return f"{d.day} {d.strftime('%B %Y')}"


# ================================================================== TITLE PAGE
for _ in range(4):
    para("")
para("STARTUP RESEARCH REPORT", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=12, after=14, color=NAVY)
para("EcoTrace", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=30, after=4, color=NAVY)
para("Doorstep e-waste collection with certified data wiping for Jammu", bold=True,
     align=WD_ALIGN_PARAGRAPH.CENTER, size=15, after=6)
para("Customer discovery, market and regulatory context, unit economics and a 90-day pilot plan",
     italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=11.5, after=40)
para(f"Evidence base: {N} household survey responses ({fmt_date(meta['first_response'])} – {fmt_date(meta['last_response'])}), "
     "a Digital Twin of collection operations on real Jammu building footprints, and verified public sources.",
     align=WD_ALIGN_PARAGRAPH.CENTER, size=10.5, after=40)
para("Founding team", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("[Names, roles and contact details of the founding team]", align=WD_ALIGN_PARAGRAPH.CENTER, after=14)
para("Prepared for", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("[Incubator / competition name]", align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("[Institution, City]", align=WD_ALIGN_PARAGRAPH.CENTER, after=40)
para("December 2026", align=WD_ALIGN_PARAGRAPH.CENTER, after=4)
para("Confidential — prepared for evaluation purposes", italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=9.5)

body = doc.add_section(WD_SECTION.NEW_PAGE)
body.header.is_linked_to_previous = False
body.footer.is_linked_to_previous = False
hp = body.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hr = hp.add_run("EcoTrace — Startup Research Report"); hr.italic = True; hr.font.size = Pt(9)
fp = body.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
fp.add_run("Page ").font.size = Pt(9); field(fp, "PAGE")
doc.sections[0].different_first_page_header_footer = True

# ================================================================== CONTENTS
para("Contents", bold=True, size=16, after=10, color=NAVY)
for lvl, indent in ((1, 0), (2, 0.25)):
    try:
        ts = doc.styles[f"TOC {lvl}"]
    except KeyError:
        ts = doc.styles.add_style(f"TOC {lvl}", WD_STYLE_TYPE.PARAGRAPH)
    ts.base_style = doc.styles["Normal"]
    ts.paragraph_format.space_after = Pt(2)
    ts.paragraph_format.left_indent = Inches(indent)
field(doc.add_paragraph(), 'TOC \\o "1-2" \\h \\z \\u', "Right-click and choose Update Field to build the table of contents.")
doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

# ================================================================== EXECUTIVE SUMMARY
doc.add_heading("Executive Summary", level=1)
para(f"**The problem.** Households keep old phones, laptops, chargers and appliances at home because they worry about "
     f"personal data, think they may need them, or do not know where to take them. In our survey of {N} respondents, "
     f"{pct(CH['keep']['share'], 0)} usually keep old electronics at home and only {pct(CH['authorised']['share'], 0)} usually "
     f"give them to an authorised recycler. Jammu & Kashmir has **no CPCB-registered e-waste recycler** and one authorised "
     f"dismantler {R_('CPCB_NGT', 'JKPCC')}, so the formal route from a Jammu household to a recycler is long.")
para("**The solution.** EcoTrace is a booking app and pickup service: residents book a free doorstep pickup, receive "
     "certified data wiping and a status/certificate trail, and EcoTrace consolidates the material and delivers it to "
     "CPCB-registered recyclers outside the UT. A Digital Twin of the collection network, already built on real Jammu "
     "building footprints, plans routes, sizes the fleet and tests incentives before money is spent.")
callout("Evidence at a glance", [
    f"**{pct(k_will / N, 0)}** ({k_will}/{N}) would definitely or probably use a free, authorised local service; "
    f"**{pct(door_pref['share'], 0)}** prefer free doorstep pickup over any drop-off option.",
    f"**{pct(F_DOOR['share'], 0)}** of respondents (95% CI {ci(F_DOOR)}) are in our core segment: they store at least one "
    f"unused device, would use the service, and want doorstep pickup.",
    f"Respondents report about **{SD['mean']:.1f} stored devices per household** (bootstrap 95% CI {SD['boot_p2_5']:.1f}–"
    f"{SD['boot_p97_5']:.1f}).",
    f"The #1 barrier is **personal-data concern** ({pct(priv['share'], 0)}). Jammu Municipal Corporation’s own e-waste "
    f"notice asks citizens to delete data themselves {R_('JMC_RRR')} — a trust gap EcoTrace can fill.",
    f"Regulation creates money in the chain: producers must meet EPR recycling targets rising to 80% {R_('RULES22')}, "
    f"and EPR certificates carry a floor price of ₹22–34/kg for consumer and IT equipment {R_('AMEND24', 'CPCB_EC')}.",
    f"In our cost model, one electric pickup van breaks even at a net margin of about **₹{H['base']['margin']:.0f}/kg** "
    f"(base case) to **₹{H['pessimistic']['margin']:.0f}/kg** (pessimistic case) — the price gap between what recyclers "
    f"pay and what households receive. Recycler offtake prices are the #1 number still to be confirmed.",
])
para("**Competition and positioning.** Jammu Municipal Corporation (JMC) launched 10 door-to-door e-waste vehicles in "
     f"April 2026 under HDFC Bank CSR and accepts e-waste at its RRR centres {R_('JMC_PR', 'JMC_RRR')}; informal scrap "
     f"dealers pay cash; Cashify buys phones in Jammu {R_('CASHIFY')}. We found no evidence that any national doorstep e-waste platform "
     "covers Jammu. We therefore position EcoTrace as the **booking, data-wiping and logistics layer** that can work "
     "with JMC and with producers’ take-back programmes, rather than as a lone competitor to a free municipal service.")
para("**The ask.** A 90-day, one-van pilot in the five Jammu PIN codes with most responses, to measure the numbers our "
     "model cannot yet know: the share of willing households who actually book, kilograms per pickup, and the price "
     "registered recyclers will pay. We ask the incubator for [pilot funding amount — team to decide], introductions to "
     "registered recyclers / producer responsibility organisations and to JMC, and legal mentoring on the E-Waste Rules.")
para(f"**Main risks.** Stated intentions may not convert to bookings (this is now the largest uncertainty in the model); "
     f"out-of-UT freight and recycler prices are unconfirmed; JMC’s free service may set customer expectations; the survey "
     f"is a convenience sample ({pct(age1824['share'], 0)} aged 18–24).")

# ================================================================== 1 PROBLEM
doc.add_heading("1. The Problem", level=1)
doc.add_heading("1.1 E-waste is growing faster than formal recycling", level=2)
para(f"Worldwide, a record 62 million tonnes of e-waste was generated in 2022, and less than a quarter (22.3%) was "
     f"documented as properly collected and recycled; generation is projected to reach 82 million tonnes by 2030 {R_('GEM')}. "
     f"India’s official figures differ by method (Table {TABLE_NO[0] + 1}), but all show growth: CPCB’s estimate from its EPR portal rose from "
     f"11.49 lakh tonnes in FY2023-24 to 13.63 lakh tonnes in FY2024-25, with a projection of 31.66 lakh tonnes for 2029-30 "
     f"{R_('CPCB_NGT')}.")
table_caption("India’s e-waste figures from official sources (MT = metric tonnes)")
table(["Source", "Year", "Generated", "Collected / procured", "Recycled"], [
    [f"CPCB report to NGT (EPR-portal basis) {R_('CPCB_NGT')}", "FY2023-24", "11,49,059", "8,00,481 (procured by registered recyclers)", "7,69,431"],
    [f"CPCB report to NGT {R_('CPCB_NGT')}", "FY2024-25", "13,63,295", "—", "—"],
    [f"Rajya Sabha reply, 1 Aug 2024 (106 EEE types) {R_('RS1177')}", "FY2023-24", "17,51,236", "—", "7,60,663"],
    [f"MoHUA background note, Mar 2025 {R_('MOHUA')}", "FY2023-24", "—", "7,98,493", "7,68,406"],
], widths=[2.6, 0.85, 0.9, 1.45, 0.8], size=9, align_right=(2, 4))
para("The figures are not directly comparable: the Rajya Sabha reply covers 106 equipment types under the 2022 Rules, while "
     "the CPCB estimate is built from producers’ sales on the EPR portal. Whatever the base, a large share of India’s "
     "e-waste does not reach registered recyclers. Published estimates put the informal share at 75–95% (an industry "
     f"association figure of 79% in 2025 and a 2008 MAIT–GTZ study figure of 95%) {R_('INFORMAL')}; CPCB itself notes that "
     f"no sector-wise split is available on the EPR portal {R_('CPCB_NGT')}.", after=4)
doc.add_heading("1.2 In Jammu, the formal chain is thin", level=2)
bullet(f"**No registered recycler in the UT.** CPCB’s district-wise table (as on 31 October 2025) lists Jammu & Kashmir with "
       f"“Nil” registered recyclers, and J&K is among 16 States/UTs that “have no recycler” {R_('CPCB_NGT')}.")
bullet(f"**One authorised dismantler.** The J&K Pollution Control Committee told the NGT there is “only one authorized "
       f"Dismantler in J&K” and estimated UT e-waste generation at 13,602.56 MT in 2019-20 (0.90 kg per capita), noting that "
       f"the estimate omits some product categories {R_('JKPCC')}.")
bullet(f"**Municipal effort is new.** JMC accepts e-waste at RRR (Reduce-Reuse-Recycle) centres on working days, "
       f"10:30–16:00, and asks citizens to ensure personal data “is deleted or backed up” {R_('JMC_RRR')}; in April 2026 it added "
       f"10 door-to-door e-waste vehicles funded by ₹1 crore of HDFC Bank CSR {R_('JMC_PR')}.")
doc.add_heading("1.3 Households hold the stock", level=2)
para(f"Our survey shows the supply is sitting in homes: {pct(F_STORE['share'], 0)} of respondents store at least one unused, "
     f"damaged or unwanted device, {pct(CH['keep']['share'], 0)} say they usually keep old electronics at home, and "
     f"{pct(CH['bin']['share'], 0)} say they throw some away with regular waste (Section 3).")

# ================================================================== 2 MARKET
doc.add_heading("2. Market and Regulatory Opportunity", level=1)
doc.add_heading("2.1 Where the money comes from: Extended Producer Responsibility", level=2)
para(f"Under the E-Waste (Management) Rules, 2022 (in force from 1 April 2023), producers must meet annual recycling targets "
     f"set as a share of the equipment they placed on the market, and only manufacturers, producers, refurbishers and "
     f"recyclers register on CPCB’s portal {R_('RULES22')}. Producers “may also take help of third party organisations such as "
     f"producer responsibility organisations, collection centres, dealers etc.” (Rule 13(1)), while responsibility stays with "
     f"the producer. Dismantlers must hand material to registered recyclers only (Rule 6(10)) {R_('RULES22')}.")
table_caption(f"EPR recycling targets for producers, Schedule III {R_('RULES22')}")
table(["Year", "2023-24", "2024-25", "2025-26", "2026-27", "2027-28", "2028-29 onward"],
      [["Target (% by weight of EEE placed on market in year Y−X)", "60%", "60%", "70%", "70%", "80%", "80%"]],
      widths=[2.4, 0.6, 0.6, 0.6, 0.6, 0.6, 0.9], size=9)
para(f"Since 2024, CPCB fixes a ceiling and floor price for EPR certificates at 100% and 30% of the environmental "
     f"compensation rate {R_('AMEND24')}. The resulting prices (Table {TABLE_NO[0] + 1}) put a minimum value on each kilogram that a "
     f"registered recycler certifies {R_('CPCB_EC')}.")
table_caption(f"EPR certificate price band by category, ₹ per kg {R_('CPCB_EC')}")
table(["Category", "Ceiling", "Floor"], [
    ["IT & telecommunication equipment (incl. smartphones, laptops)", "112", "34"],
    ["Consumer electrical & electronics and PV panels", "74", "22"],
    ["Large & small electrical and electronic equipment", "76", "23"],
    ["Electrical & electronic tools", "82", "25"],
], widths=[4.2, 0.9, 0.9], size=9.5, align_right=(1, 2))
para(f"**Indicative market signal (our calculation).** CPCB reports producers’ EPR obligation for FY2024-25 at 9,37,653 MT "
     f"{R_('CPCB_NGT')}. Valued at the floor prices for consumer electronics (₹22/kg) and IT equipment (₹34/kg), "
     f"this obligation is worth roughly 9,37,653 t × 1,000 kg × ₹22 = **₹{epr_lo_cr:,.0f} crore** to 9,37,653 t × 1,000 kg × ₹34 = **₹{epr_hi_cr:,.0f} crore** "
     f"per year in certificates alone, before the material value of recovered metals. The true figure depends on the category mix "
     f"(category floors range from ₹10/kg for toys to ₹41/kg for medical and laboratory equipment). This is a national figure; EcoTrace "
     f"would capture only a collection margin from a small part of it, via the recyclers and producers it supplies.")
doc.add_heading("2.2 The Jammu market (indicative sizing)", level=2)
para(f"Table {TABLE_NO[0] + 1} sizes the first market from verified population counts and our survey shares. Because the survey is a "
     "convenience sample (Section 3.1), these are indicative ranges, not forecasts.")
table_caption("Indicative sizing for the Jammu Municipal Corporation area")
table(["Quantity", "Calculation", "Result"], [
    ["Households, JMC area (2011, incl. outgrowths)", f"JMC City Sanitation Plan {R_('JMC_CSP')}", f"{JMC_HH:,}"],
    ["Households in the core segment", f"{JMC_HH:,} × {pct(F_DOOR['share'])} (95% CI {ci(F_DOOR)})",
     f"≈ {fi(addr['share'])} ({fi(addr['ci_low'])}–{fi(addr['ci_high'])})"],
    ["Devices stored in homes (stock)", f"{JMC_HH:,} × {SD['mean']:.2f} devices (95% CI {SD['boot_p2_5']:.2f}–{SD['boot_p97_5']:.2f})",
     f"≈ {stock['mean']/1e5:.1f} lakh ({stock['lo']/1e5:.1f}–{stock['hi']/1e5:.1f} lakh)"],
    ["Annual e-waste flow, rough", f"JMC 2016 projected population {JMC_POP16:,} {R_('JMC_CSP')} × J&K 0.90 kg/capita (2019-20) {R_('JKPCC')}",
     f"≈ {city_flow_t:,.0f} t/year"],
], widths=[2.0, 3.1, 1.5], size=9)
para(f"The 2011 household count is the latest official figure we could verify; the city has since grown (JMC reported 75 "
     f"wards in 2023 {R_('RISING')}). The per-capita figure is a UT average that the J&K PCC itself describes as an underestimate {R_('JKPCC')}. "
     f"Beyond Jammu city, Jammu district had 15,29,958 people in 2011 {R_('DIST')}.")

# ================================================================== 3 CUSTOMER DISCOVERY
doc.add_heading("3. Customer Discovery: What 76 Households Told Us", level=1)
doc.add_heading("3.1 Method and sample", level=2)
geo = A["geography"]
para(f"A 12-question online questionnaire (Appendix B) collected {N} responses between {fmt_date(meta['first_response'])} and "
     f"{fmt_date(meta['last_response'])}. {geo['jammu_district']['k']} respondents ({pct(geo['jammu_district']['share'], 0)}) "
     f"gave a PIN code in Jammu district and {geo['jk_total']['k']} ({pct(geo['jk_total']['share'], 0)}) in J&K. The sample is "
     f"young: {pct(age1824['share'], 0)} are aged 18–24 and {pct(row_of('age', '25–34')['share'], 0)} aged 25–34. Proportions are "
     f"reported with Wilson 95% confidence intervals {R_('WILSON')} and the stored-device mean with a bootstrap interval "
     f"{R_('EFRON')}. Data-quality handling is described in Appendix A. The target sample is {TARGET} responses.")
doc.add_heading("3.2 Demand funnel", level=2)
para(f"Three conditions define our core customer: the household stores unused electronics, would use a free authorised "
     f"service, and wants doorstep pickup. {F_DOOR['k']} of {N} respondents ({pct(F_DOOR['share'])}, 95% CI {ci(F_DOOR)}) meet "
     f"all three; {F_DEF['k']} ({pct(F_DEF['share'])}) of them answered “Definitely yes”.")
figure(FIG / "fig1-funnel.png", f"Demand funnel (n = {N}). Each bar is a share of all respondents.")
doc.add_heading("3.3 What households do today", level=2)
para(f"Keeping devices at home ({pct(CH['keep']['share'], 0)}) and repairing them ({pct(row_of('habits', 'Repair and reuse')['share'], 0)}) "
     f"dominate. {pct(CH['scrap_dealers']['share'], 0)} sell to scrap dealers and {pct(CH['informal_or_resale']['share'], 0)} sell to "
     f"scrap dealers or second-hand buyers; only {CH['authorised']['k']} of {N} ({pct(CH['authorised']['share'])}) give devices to "
     f"authorised recyclers. The formal channel is almost absent from current behaviour — the gap EcoTrace targets.")
figure(FIG / "fig2-habits.png", "Current disposal behaviour (multiple answers allowed).")
doc.add_heading("3.4 Why devices stay at home", level=2)
para(f"Personal-data concern is the single largest barrier ({priv['count']} of {N}, {pct(priv['share'])}, CI {pct(priv['ci_low'])}–"
     f"{pct(priv['ci_high'])}), ahead of “I may need them in the future” ({pct(row_of('barrier', 'I may need them in the future')['share'])}). "
     f"Distance is rarely the main barrier ({pct(row_of('barrier', 'Collection centres are too far away')['share'])}), but convenience "
     f"is: most respondents want the device collected from the door (Section 3.6).")
figure(FIG / "fig3-barriers.png", "Main barrier to disposal or recycling (single answer).")
doc.add_heading("3.5 What would make them act", level=2)
para(f"Free doorstep collection is the leading motivator ({pct(row_of('motivators', 'Free doorstep collection')['share'], 0)}), and "
     f"booking a doorstep collection is the second most-wanted platform feature ({pct(row_of('features', 'Book doorstep collection')['share'], 0)}), "
     f"just behind locating the nearest centre ({pct(row_of('features', 'Locate nearest collection centre')['share'], 0)}). Cash or exchange "
     f"offers motivate {pct(SEG['cash_or_exchange']['share'], 0)}; secure data deletion is wanted as a motivator by "
     f"{pct(row_of('motivators', 'Secure personal data deletion')['share'], 0)} and as a feature by "
     f"{pct(row_of('features', 'Secure data deletion confirmation')['share'], 0)}.")
figure(FIG / "fig4-motivators-features.png", "Motivators (up to two) and platform features (up to three).", width=6.6)
rob_cash = ROB["motivators: Instant cash / UPI payment"]
rob_door = ROB["motivators: Free doorstep collection"]
rob_data = ROB["motivators: Secure personal data deletion"]
para(f"**Robustness check.** The form did not enforce the “choose up to” limits, and {A['robustness_multiselect']['respondents_over_limit']} "
     f"respondents ticked more options than allowed. Restricting to the {rob_door['within_limit_only']['n']} who stayed within the limits, "
     f"free doorstep collection stays the top motivator ({pct(rob_door['all']['share'], 0)} → {pct(rob_door['within_limit_only']['share'], 0)}), "
     f"but instant cash falls from {pct(rob_cash['all']['share'], 0)} to {pct(rob_cash['within_limit_only']['share'], 0)} and data deletion "
     f"from {pct(rob_data['all']['share'], 0)} to {pct(rob_data['within_limit_only']['share'], 0)}. Convenience is the robust finding; "
     f"the pull of cash payments is weaker than the headline numbers suggest.", after=4)
doc.add_heading("3.6 Channel preference and willingness", level=2)
figure(FIG / "fig5-willingness.png", "Willingness to use a free, authorised local collection service.")
figure(FIG / "fig6-channel.png", "Preferred collection method.")
para(f"{pct(door_pref['share'])} prefer free doorstep pickup (CI {pct(door_pref['ci_low'])}–{pct(door_pref['ci_high'])}); counting "
     f"those who answered “Prefer doorstep pickup” to the distance question as well, {pct(SEG['wants_doorstep']['share'], 0)} want doorstep "
     f"service. Among those willing to travel, most would go no further than 3 km.")
doc.add_heading("3.7 Insights for the product", level=2)
pg = SEG["privacy_barrier_group"]
callout("What the data supports — and what it does not", [
    "**Supported:** doorstep convenience is the core value proposition (top motivator, top channel, robust to the data-quality check).",
    f"**Supported:** the market is under-served by the formal channel ({pct(CH['authorised']['share'])} use authorised recyclers).",
    f"**Nuanced:** data concern is the top barrier, but respondents citing it were not more likely to pick data deletion as a "
    f"motivator ({pct(pg['motivator_data_deletion']['share'], 0)}, n = {pg['motivator_data_deletion']['n']}) than others "
    f"({pct(SEG['nonprivacy_group']['motivator_data_deletion']['share'], 0)}). We treat certified wiping as a trust feature that "
    f"removes a barrier, not as something people will pay for — to be tested in the pilot.",
    f"**Weak:** instant cash is a minority motivator once over-limit answers are removed ({pct(rob_cash['within_limit_only']['share'], 0)}).",
    f"**Not measured:** willingness to pay. Every question framed the service as free, so revenue must come from the "
    f"material and EPR side of the chain (Section 6).",
    f"**Not yet comparable:** willingness was similar for respondents familiar with e-waste ({pct(SEG['willing_by_familiarity']['familiar']['share'], 0)}, "
    f"n = {SEG['willing_by_familiarity']['familiar']['n']}) and less familiar ({pct(SEG['willing_by_familiarity']['less_familiar']['share'], 0)}, "
    f"n = {SEG['willing_by_familiarity']['less_familiar']['n']}); the sub-samples are too small to test.",
])

# ================================================================== 4 SOLUTION
doc.add_heading("4. Solution and Product", level=1)
para("EcoTrace combines a simple customer experience with an operations engine. Components not marked “to build” exist as "
     "working prototypes in this project and are deployed on Amazon Web Services (Mumbai region) for testing.")
table_caption("Product components and the survey evidence behind them")
table(["Component", "What it does", "Survey evidence"], [
    ["Booking page", "Resident books a doorstep pickup with location and device counts; private status link; no names or phone numbers stored",
     f"Book doorstep collection: {pct(row_of('features', 'Book doorstep collection')['share'], 0)}"],
    ["Certified data wiping (to build)", "Wipe on collection with a certificate per device", f"Top barrier: data concern {pct(priv['share'], 0)}"],
    ["Centre locator (to build)", "Shows JMC RRR centres and partner drop-off points", f"Locate nearest centre: {pct(row_of('features', 'Locate nearest collection centre')['share'], 0)}"],
    ["Tracking and certificate", "Status updates from booking to recycler delivery", f"Track status: {pct(row_of('features', 'Track collection and recycling status')['share'], 0)}"],
    ["Driver app", "Live van GPS, pickup confirmation", "—"],
    ["Digital Twin and dashboard", "Simulates households on real buildings, routes vans, sizes the fleet, tests incentives; shows live bookings", "Operations planning"],
], widths=[1.5, 3.3, 1.8], size=9)
figure(FIG / "fig8-twin.png", "The EcoTrace Digital Twin: synthetic households on real Jammu building footprints, two pickup vans "
       "on road routes, three optimised drop-off centres and live operating indicators (test run, simulated day 4).", width=6.5)

# ================================================================== 5 COMPETITION
doc.add_heading("5. Competitive Landscape", level=1)
table_caption("Selected players (facts as reported in the cited sources)")
table(["Player", "Model", "Scale / funding (as reported)", "In Jammu?"], [
    [f"Jammu Municipal Corporation {R_('JMC_PR', 'JMC_RRR')}", "Free drop-off at RRR centres; 10 door-to-door e-waste vehicles (Apr 2026)", "₹1 crore HDFC Bank CSR for vehicles", "Yes"],
    ["Local scrap dealers (kabadiwalas)", "Buy scrap for cash", f"Used by {pct(CH['scrap_dealers']['share'], 0)} of our respondents", "Yes"],
    [f"Cashify {R_('CASHIFY')}", "Buys and refurbishes used phones; stores", "$90 million round (2022)", "Store in Gandhi Nagar, Jammu"],
    [f"Attero / Selsmart {R_('ATTERO')}", "Recycler with consumer app: doorstep pickup, instant digital payment", "“over 30,000 orders a month”; 25+ cities (2025)", "Not verified"],
    [f"ScrapUncle {R_('SCRAPUNCLE')}", "App-booked doorstep scrap pickup incl. e-waste, Delhi NCR", "₹22 crore pre-Series A (2026); 3 lakh+ pickups", "Not verified"],
    [f"The Kabadiwala {R_('KABADIWALA', 'KABADI_RATE')}", "Doorstep scrap pickup, pays households; e-waste on rate card", "$2 million (2022)", "Not verified"],
    [f"Hulladek {R_('HULLADEK')}", "Household e-waste collection in 7 cities", "Bootstrapped; 2,050 t collected in 2023", "Not verified"],
    [f"Karo Sambhav {R_('KAROS')}", "Producer take-back / EPR programmes with brands", "National presence (2018)", "Not verified"],
    [f"Ecoreco {R_('ECORECO')}", "Recycler; free courier pickup (no payment)", "Listed company", "Not verified"],
    [f"Recykal {R_('RECYKAL')}", "B2B waste marketplace", "$35 million total raised", "Not consumer-facing"],
], widths=[1.6, 2.3, 1.7, 1.0], size=8.5)
para("**Positioning.** The free municipal service and the cash-paying scrap trade bracket the market. EcoTrace competes on what "
     "neither offers together: booking at a chosen time, certified data wiping, tracking, and a documented hand-over to a "
     "registered recycler. Because JMC now owns door-to-door e-waste vehicles, we see a partnership path — EcoTrace’s booking, "
     "routing and data-wiping layer could make those vehicles more productive — alongside a direct service for households and "
     "institutions. Whether JMC wants such a partner is an open question for the pilot.")

# ================================================================== 6 BUSINESS MODEL
doc.add_heading("6. Business Model and Unit Economics", level=1)
doc.add_heading("6.1 Revenue streams", level=2)
para("The service is free to households (that is what respondents were asked about), so revenue comes from the value of the "
     "collected material and from parties with collection obligations. Only the first stream is in the cost model below.")
table_caption("Revenue streams and their status")
table(["Stream", "Who pays", "Status"], [
    ["Sale of collected e-waste to CPCB-registered recyclers (per kg)", "Recyclers, who earn EPR certificates and recovered materials", "Core; price to be confirmed by written quotes"],
    ["Collection services for producers / producer responsibility organisations", "Producers meeting EPR targets (Rule 13(1) allows third parties)", "To explore"],
    ["Booking, routing and data-wiping layer for municipal e-waste collection", "JMC or other urban local bodies", "To explore with JMC"],
    ["Refurbishable devices to refurbishers / resale partners", "Refurbishers", "To explore; prices not verified"],
    ["Bulk pickups for colleges, offices and housing societies", "Institutions", "To explore"],
], widths=[2.6, 2.4, 1.6], size=9)
doc.add_heading("6.2 Cost of one pickup van", level=2)
inp = E["inputs"]
para(f"We model one electric cargo three-wheeler (550 kg payload {R_('TREO_PR')}) with a driver and a helper. Wages are the J&K "
     f"statutory minimum {R_('WAGE')} multiplied by {inp['wage_multiplier']['value']} (an assumption that also covers a 2024 revision "
     f"whose rates we could not verify {R_('WAGE24')}); the vehicle price is a current listing {R_('TREO_PRICE')}.")
para(f"Daily fixed cost: {E['daily_fixed_calc']}.")
para(f"Pickups per van-day ({base_run['pickupsPerVanDay']:.1f}), kilograms per pickup ({base_run['kgPerPickup']:.1f}) and "
     f"kilometres per pickup ({base_run['kmPerPickup']:.1f}) come from the Digital Twin with two vans and the default behaviour "
     f"assumptions. Kilograms per pickup is driven by an assumed 45 kg per fridge or washing machine, so we also test 5–20 kg. "
     f"Every collected kilogram must then travel to a registered recycler outside J&K; we assume ₹{inp['linehaul_per_kg']['value']:g}/kg for "
     f"aggregation and freight until quotes are obtained.")
doc.add_heading("6.3 Break-even", level=2)
para(f"The break-even net margin m* is the difference between what a recycler pays per kg and what EcoTrace pays the household "
     f"(zero for a free service) at which one van covers its own costs: {E['breakeven_formula']}.")
table_caption("Break-even net margin per kg for one van (₹/kg)")
pk = sorted({g["pickups_day"] for g in E["grid"]})
kg = sorted({g["kg_per_pickup"] for g in E["grid"]})
gl = {(g["pickups_day"], g["kg_per_pickup"]): g["breakeven_margin_per_kg"] for g in E["grid"]}
table(["Pickups per van-day"] + [f"{k:g} kg/pickup" for k in kg],
      [[f"{p:g}"] + [f"₹{gl[(p, k)]:.1f}" for k in kg] for p in pk], widths=[1.5] + [1.2] * len(kg), size=9.5,
      align_right=tuple(range(1, len(kg) + 1)))
figure(FIG / "fig9-breakeven.png", "Break-even net margin per kg as a function of pickups per van-day.")
para(f"**Reading the result.** In the base case one van breaks even at about ₹{H['base']['margin']:.1f}/kg; in a pessimistic case "
     f"(half the assumed conversion, giving {H['pessimistic']['pickups_day']:.1f} pickups per van-day, and 10 kg per pickup) it needs "
     f"₹{H['pessimistic']['margin']:.1f}/kg. Two reference points frame this: informal buyers already pay households ₹20/kg for "
     f"e-waste in Delhi {R_('KABADI_RATE')}, which implies that downstream buyers value it above that (our inference); and "
     f"recyclers earn EPR certificates with a floor of ₹22–34/kg on top of material value {R_('CPCB_EC')}. The unit economics look "
     f"plausible, but the deciding number — the delivered price a registered recycler will pay a Jammu aggregator — is not yet "
     f"known and is the first pilot task. Team salaries, storage space, marketing and data-wiping tools are not included.")
para(f"**Sanity check.** The base case implies one van collects {base_run['pickupsPerVanDay']:.1f} × {base_run['kgPerPickup']:.1f} kg × "
     f"300 days ≈ {van_year_t:,.0f} t a year, about {van_year_t / city_flow_t * 100:.0f}% of our rough estimate of Jammu city’s annual "
     f"e-waste flow (≈ {city_flow_t:,.0f} t). Early collections draw on stock accumulated over years, but the ratio warns that the "
     f"model’s kilograms per pickup is probably high; the 10 kg column is the safer planning basis.")

# ================================================================== 7 OPERATIONS
doc.add_heading("7. Operations Evidence from the Digital Twin", level=1)
cfg = R["poc"]["config"]
para(f"The Digital Twin is an agent-based simulation in which each household copies a real survey respondent; households are "
     f"placed on {R['twin']['buildings']['count']:,} real building footprints in the Jammu service area {R_('MSBF')}. Behavioural "
     f"conversions, speeds and device weights are assumptions (Appendix C), so results are illustrative.")
figure(FIG / "fig7-scenarios.png", f"Scenario comparison in the first-version model ({cfg['households']:,} households, "
       f"{cfg['horizonDays']} days, {cfg['runs']} runs).")
para(f"Adding doorstep pickup to three drop-off centres more than doubles collections in the model "
     f"({fi(sc['A']['devicesCollected']['mean'])} → {fi(sc['C']['devicesCollected']['mean'])} devices), far more than doubling the number "
     f"of centres ({fi(sc['B']['devicesCollected']['mean'])}). With incentives and one van, queues form (mean wait "
     f"{sc['D']['meanWaitDays']['mean']:.1f} days); a second van removes them.")
runs = {(r["vans"], r["pScale"]): r for r in OPS["runs"]}
table_caption("Fleet sizing in the Digital Twin (3,000 households, 30 days, default conversion)")
table(["Vans", "Pickups", "Pickups per van-day", "Van utilisation", "Mean wait (h)", "Cancelled"], [
    [str(v), fi(runs[(v, 1.0)]["served"]), f"{runs[(v, 1.0)]['pickupsPerVanDay']:.1f}", pct(runs[(v, 1.0)]["vanUtilisation"], 0),
     f"{runs[(v, 1.0)]['meanWaitH']:.1f}", fi(runs[(v, 1.0)]["cancelled"])] for v in (1, 2, 3)],
    widths=[0.6, 0.9, 1.3, 1.2, 1.1, 0.9], size=9.5, align_right=(1, 2, 3, 4, 5))
para(f"**The biggest unknown is conversion, not logistics.** Varying the assumed conversion from stated willingness to action "
     f"between ×0.5 and ×1.5 moves 30-day collections from {fi(conv_row['lowRes']['devicesCollected'])} to "
     f"{fi(conv_row['highRes']['devicesCollected'])} devices, a wider range than resampling the {N} survey responses "
     f"({fi(boot['p5'])}–{fi(boot['p95'])}, 5th–95th percentile) and far wider than any operational parameter. With {N} responses the "
     f"survey is no longer the main uncertainty; real booking data is. The pilot is designed to measure it.")

# ================================================================== 8 GTM / PILOT
doc.add_heading("8. Go-to-Market and 90-Day Pilot", level=1)
pins = [p for p in SV["pins"] if re.fullmatch(r"\d{6}", p["pin"])][:5]
para("**Beachhead.** Households in the Jammu PIN codes with the most survey responses: " +
     ", ".join(f"{p['pin']} ({p['count']})" for p in pins) + ". Young, digitally active households (our respondents) are the "
     "early adopters; institutions (colleges, offices, housing societies) give dense, larger pickups.")
para("**Channels.** Campus and resident-welfare-association drives, WhatsApp-shareable booking links, partner retailers, and — if "
     "agreed — JMC’s RRR centres and door-to-door vehicles.")
table_caption("Pilot KPIs: what we will measure and why")
table(["KPI", "Why it matters", "Model assumption it replaces"], [
    ["Bookings ÷ households reached", "Converts stated willingness into real demand", "Conversion ×1.0 (Definitely 0.8, Probably 0.5)"],
    ["Kg and devices per pickup, by type", "Drives revenue per stop", f"{base_run['kgPerPickup']:.1f} kg/pickup (assumed weights)"],
    ["Pickups per van-day; km per pickup", "Drives cost per kg", f"{base_run['pickupsPerVanDay']:.1f}/day; {base_run['kmPerPickup']:.1f} km"],
    ["Delivered price from ≥3 registered recyclers", "Decides break-even", "Not assumed — break-even computed instead"],
    ["Freight cost Jammu → recycler", "Out-of-UT logistics", f"₹{inp['linehaul_per_kg']['value']:g}/kg (assumed)"],
    ["Data-wipe uptake; free vs ₹-payout A/B test", "Tests the barrier and cash findings", "Lift per incentive 0.25 (assumed)"],
], widths=[2.2, 2.2, 2.2], size=9)
pb = E["pilot_90d_one_van"]
BUDGET_T = table_caption("Pilot budget lines that follow from the cost model (90 days, one van)")
table(["Line", "Basis", "Amount"], [
    ["Crew, vehicle running and sundries", pb["calc"], f"₹{pb['crew_vehicle_misc']:,.0f}"],
    ["Vehicle (if purchased; leasing may be cheaper)", f"Ex-showroom listing {R_('TREO_PRICE')}", f"₹{pb['vehicle_purchase_if_bought']:,.0f}"],
    ["Storage / aggregation space, insurance, data-wiping tools, marketing, legal review", "[Team to obtain quotes]", "[₹]"],
    ["Total", "", "[₹ — team to complete]"],
], widths=[2.6, 2.8, 1.2], size=9, align_right=(2,))

# ================================================================== 9 RISKS
doc.add_heading("9. Risks and Mitigations", level=1)
table_caption("Key risks")
table(["Risk", "Evidence", "Mitigation"], [
    ["Stated intentions do not convert into bookings", "Conversion is the dominant model uncertainty (Section 7)", "Measure in the pilot before scaling; low fixed costs (one van, leased)"],
    ["Recycler price below break-even; freight to recyclers outside J&K", f"No registered recycler in J&K {R_('CPCB_NGT')}", "Written quotes from ≥3 recyclers before launch; consolidate loads; target higher-value IT categories"],
    ["Free municipal service sets the price at zero", f"JMC door-to-door vehicles and RRR centres {R_('JMC_PR', 'JMC_RRR')}", "Partner rather than compete; differentiate on booking, data wiping and tracking"],
    ["Informal buyers pay cash", f"{pct(CH['scrap_dealers']['share'], 0)} sell to scrap dealers; ₹20/kg paid in Delhi {R_('KABADI_RATE')}", "A/B test small payouts; emphasise data safety and convenience"],
    ["Regulatory position of a collector", f"Collectors are not a registration category; producers bear EPR {R_('RULES22')}", "Operate as a collection partner of registered recyclers / producers; obtain legal advice"],
    ["Data-wiping liability", f"Data concern is the top barrier ({pct(priv['share'], 0)})", "Standard wiping process, certificates, insurance; physical destruction option"],
    ["Survey not representative", f"{pct(age1824['share'], 0)} aged 18–24; convenience sample", f"Complete N ≥ {TARGET} with quota sampling by age and locality"],
], widths=[1.8, 2.4, 2.4], size=9)

# ================================================================== 10 MILESTONES & ASK
doc.add_heading("10. Milestones and Ask", level=1)
table_caption("Milestones")
table(["When", "Milestone"], [
    ["Month 1", f"Survey to N ≥ {TARGET} with quotas; recycler and freight quotes; legal review; JMC meeting; data-wiping process defined"],
    ["Month 2", "Pilot launch in five PIN codes with one van; booking page and driver app in the field"],
    ["Month 3", "Pilot results: conversion, kg/pickup, cost per kg, recycler price; Digital Twin recalibrated with real data"],
    ["Month 4+", "Go / no-go on a second van and on institutional and municipal contracts"],
], widths=[1.0, 5.6], size=9.5)
para("**What we are asking for**", after=2)
bullet(f"[Pilot funding amount and form — grant / equity / in-kind — team to decide], based on the budget in Table {BUDGET_T}.")
bullet("Introductions to CPCB-registered recyclers and producer responsibility organisations serving North India.")
bullet("An introduction to Jammu Municipal Corporation’s e-waste programme.")
bullet("Mentoring on the E-Waste (Management) Rules and on data-wiping standards and liability.")

# ================================================================== 11 LIMITATIONS
doc.add_heading("11. Limitations of This Research", level=1)
for b in [f"**Sample.** {N} responses from a convenience sample, mostly young and from Jammu district; results are indicative until N ≥ {TARGET} with a broader profile.",
          "**Stated, not revealed, behaviour.** The survey measures intentions about a free service; there is no willingness-to-pay question.",
          "**Assumptions.** Conversion, incentive effects, device weights, wage premium, vehicle running costs and freight are assumptions (Appendix C).",
          "**External figures.** Official e-waste statistics differ by method (Table 1); market-signal calculations use national figures; rate cards and vehicle prices are undated listings; the 2024 J&K wage revision rates could not be verified.",
          "**Not legal advice.** Our reading of the E-Waste Rules should be confirmed by a qualified adviser."]:
    bullet(b)

# ================================================================== REFERENCES
doc.add_heading("References", level=1)
para("All web sources were accessed on 7 December 2026. How each was verified is listed in Appendix D.", italic=True, size=9.5)
for i, (_, ref) in enumerate(REFS, start=1):
    p = para(f"[R{i}] {ref}", size=9, after=3)
    p.paragraph_format.left_indent = Inches(0.45); p.paragraph_format.first_line_indent = Inches(-0.45)

# ================================================================== APPENDICES
doc.add_page_break()
doc.add_heading("Appendix A: Methodology and Data Quality", level=1)
q = SV["quality"]
pin_flags = [x for x in q if x["field"] == "pin"]
para(f"**Source file.** {meta['source_file']}, {N} responses. All statistics are computed by scripts in the project folder "
     f"(Appendix E) directly from the export.")
bullet(f"**Timestamps.** {len(meta.get('timestamp_repairs', []))} timestamps had day and month swapped by a spreadsheet locale "
       f"(e.g. 1 December stored as 12 January); they were repaired and each repair is logged. After repair all responses fall "
       f"between {fmt_date(meta['first_response'])} and {fmt_date(meta['last_response'])} in submission order.")
bullet(f"**Multi-select limits.** {A['robustness_multiselect']['respondents_over_limit']} respondents chose more options than allowed; "
       f"answers were kept and a robustness check excluding them is reported in Section 3.5.")
bullet(f"**PIN codes.** {len(pin_flags)} answers were not valid 6-digit PIN codes (" + ", ".join(f"‘{x['issue'].split(chr(39))[1]}’" for x in pin_flags) +
       "); they are kept for all questions except geography.")
bullet(f"**Stored devices.** Bands converted at midpoints (None 0, 1–2 → 1.5, 3–5 → 4, 6–10 → 8, more than 10 → 12, an "
       f"assumption); “Not sure” excluded ({SD['n_not_sure']} respondents). Calculation: {SD['calc']} = {SD['mean']:.2f}. Using 11 or 15 for "
       f"the top band gives {SD['mean_if_top_11']:.2f} or {SD['mean_if_top_15']:.2f}. Interval: {SD['bootstrap_samples']:,} bootstrap resamples, seed {SD['seed']}.")
bullet("**Intervals.** Wilson score 95% intervals for proportions; no significance tests were run on sub-groups because they are small.")

doc.add_heading("Appendix B: Questionnaire", level=1)
QUESTIONS = [
    ("age", "What is your age group?", "Single"),
    ("owned", "Which electronic products does your household currently own or use?", "Multiple"),
    ("stored", "Approximately how many unused, damaged or unwanted electronic products are currently stored in your household?", "Single"),
    ("habits", "What do you usually do with old, damaged or unused electronic products?", "Multiple"),
    ("barrier", "What is the biggest reason you do not dispose of or recycle your old electronic products?", "Single"),
    ("familiarity", "How familiar are you with e-waste and its environmental impact?", "Single"),
    ("motivators", "What would motivate you most to recycle your old electronic products? (Choose up to two)", "Up to 2"),
    ("channel", "Which e-waste collection method would you prefer?", "Single"),
    ("distance", "How far would you be willing to travel to dispose of your e-waste?", "Single"),
    ("willingness", "Would you use a free, authorised e-waste collection service available in your locality?", "Single"),
    ("features", "Which features would you find most useful in an e-waste collection platform? (Choose up to three)", "Up to 3"),
    (None, "What is your PIN code or locality?", "Text"),
]
table_caption("Questionnaire items and observed answers (count)")
table(["#", "Question", "Type", "Answers observed (count)"], [
    [str(i + 1), qt, ty, "; ".join(f"{r['label']} ({r['count']})" for r in S[k]["rows"]) if k else "Free text"]
    for i, (k, qt, ty) in enumerate(QUESTIONS)], widths=[0.3, 2.4, 0.7, 3.2], size=8.5)

doc.add_heading("Appendix C: Assumptions Register", level=1)
para("Values the team must replace with quotes or pilot measurements. CITED values are listed for completeness.", italic=True)
table_caption("Unit-economics inputs")
table(["Input", "Value", "Status", "Note"], [
    [k.replace("_", " "), f"{v['value']:,}" if isinstance(v["value"], int) else f"{v['value']:g}", v["status"], v["note"]]
    for k, v in E["inputs"].items()], widths=[1.4, 0.8, 0.8, 3.6], size=8.5)
table_caption("Digital Twin behaviour and operations assumptions (from twin/engine.js)")
table(["Parameter", "Default", "Sensitivity range"], [
    ["Probability of acting in 30 days: Definitely / Probably / Not sure / Probably not / Definitely not", "0.80 / 0.50 / 0.25 / 0.10 / 0.00", "×0.5 to ×1.5"],
    ["Lift per motivator offered; lift when main barrier removed", "0.25; 0.50", "0.10–0.40; 0.25–0.75"],
    ["Van speed; minutes per pickup; stops per trip; capacity", "18 km/h; 6; 12; 60 devices", "12–25; 4–10; 6–18"],
    ["Device weights (kg): phone 0.2, laptop 2.5, tablet 0.5, TV 10, fridge/washing machine 45, cables 0.2, batteries 0.3, other 2", "Illustrative", "Tested indirectly via 5–20 kg/pickup"],
    ["Doorstep patience before cancelling", "3 days", "1–7 days"],
], widths=[3.4, 1.7, 1.5], size=8.5)

doc.add_heading("Appendix D: Source Verification Log", level=1)
table_caption("How key external facts were verified")
table(["Fact used", "Verification"], [
    ["J&K has no registered recycler; 381 recyclers, 33,17,787.58 MT capacity; FY23-24/24-25 generation; FY23-24 procurement and recycling; 2029-30 projection",
     "Text extracted from the CPCB NGT report PDF (dated 13.11.2025) and read directly"],
    ["One authorised dismantler in J&K; 13,602.56 MT and 0.90 kg/capita (2019-20)", "Text extracted (OCR) from the J&K PCC NGT report PDF and read directly"],
    ["JMC door-to-door e-waste vehicles; RRR centre notice", "Press release page and notice PDF read directly"],
    ["JMC households 117,479; population 5,76,195 / 6,89,203", "Text extracted from the JMC City Sanitation Plan PDF"],
    ["J&K minimum wages ₹311 / ₹400", "Text extracted from the Gazette notification PDF"],
    ["FY23-24 collected 7,98,493 MT, recycled 7,68,406 MT", "Text extracted from the MoHUA background note PDF"],
    ["EPR targets; Rule 4(1), 6(10), 13(1); EPR price band; GEM 2024 figures; company facts; rate card; vehicle prices",
     "Read by a research assistant agent from the cited pages; quotations recorded. Not independently re-checked"],
    ["Rajya Sabha figure 17,51,236 MT", "Secondary transcription (Toxics Link); official reply not opened"],
], widths=[3.6, 3.0], size=8.5)

doc.add_heading("Appendix E: Reproducibility", level=1)
table_caption("Scripts that produce every number in this report")
table(["Step", "Script", "Output"], [
    ["Clean survey export", "poc/pipeline/build_data.py ewaste.xlsx", "poc/data/survey_clean.json"],
    ["Survey analytics", "docs/startup/analysis.py", "docs/startup/analysis.json"],
    ["Simulation results", "docs/compute_results.js; docs/startup/ops_metrics.js", "docs/results.json; docs/startup/ops.json"],
    ["Unit economics", "docs/startup/economics.py", "docs/startup/economics.json"],
    ["Figures", "docs/startup/make_figures.py", "docs/startup/figures/"],
    ["This report", "docs/startup/build_report.py; docs/finalize_in_word.ps1", ".docx and .pdf"],
], widths=[1.6, 3.0, 2.0], size=9)

core = doc.core_properties
core.title = "EcoTrace — Startup Research Report"
core.subject = "Doorstep e-waste collection with certified data wiping for Jammu"
core.author = "EcoTrace founding team"
core.keywords = "e-waste; startup; EPR; Jammu; reverse logistics; digital twin"
out = HERE / "EcoTrace_Startup_Research_Report.docx"
doc.save(out)
print("Saved", out, "| tables:", TABLE_NO[0], "| figures:", FIG_NO[0], "| refs:", len(REFS))

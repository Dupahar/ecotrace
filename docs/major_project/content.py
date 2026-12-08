"""Text of the EcoTrace major project report: front matter, chapter assembly and reference list.

Every number in this file and in parts_*.py was taken from project outputs:
  docs/startup/analysis.json, docs/results.json, docs/startup/ops.json, docs/startup/economics.json,
  docs/major_project/stats_extra.json, test runs of 8 Dec 2026, and the source code.
"""
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.shared import Pt, Inches

import parts_a
import parts_b
import parts_c

TITLE = "EcoTrace"
SUBTITLE_LINES = ["Integrating Consumer Behaviour and Reverse Logistics", "to Model E-Waste Circularity:", "A Survey-Driven Digital Twin of Household", "E-Waste Collection in Jammu"]
SUBTITLE = "Integrating Consumer Behaviour and Reverse Logistics to Model E-Waste Circularity: A Survey-Driven Digital Twin of Household E-Waste Collection in Jammu"


def build(rep):
    parts_a.build(rep)
    parts_b.build(rep)
    parts_c.build(rep)
    rep.unnumbered("References")
    rep.references(REFS)
    parts_c.appendices(rep)


# ======================================================================= front matter
def front_matter(rnd):
    d = rnd.doc
    C = WD_ALIGN_PARAGRAPH.CENTER

    def line(text, size=12, bold=False, italic=False, after=6, align=C):
        p = d.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.bold = bold
        r.italic = italic
        return p

    # ---------------- title page (section 1, no page number)
    line("A MAJOR PROJECT REPORT", 13, bold=True, after=14)
    line("ON", 12, after=14)
    line(TITLE.upper(), 26, bold=True, after=8)
    sub = line("", 14, bold=True, after=26)
    for i, part in enumerate(SUBTITLE_LINES):
        if i:
            sub.runs[-1].add_break()
        rr = sub.add_run(part)
        rr.font.size = Pt(14)
        rr.bold = True
    line("Submitted in partial fulfilment of the requirements for the award of the degree of", 12, italic=True, after=4)
    line("[Programme: Bachelor of Technology in (Branch) / Bachelor of Business Administration]", 13, bold=True, after=26)
    line("Submitted by", 12, italic=True, after=4)
    line("[Student Name 1] ([Roll No.])", 12, after=2)
    line("[Student Name 2] ([Roll No.])", 12, after=2)
    line("[Student Name 3] ([Roll No.])", 12, after=2)
    line("[Student Name 4] ([Roll No.])", 12, after=24)
    line("Under the guidance of", 12, italic=True, after=4)
    line("[Guide Name]", 12, bold=True, after=2)
    line("[Designation], [Department]", 12, after=30)
    line("[Institution logo]", 11, italic=True, after=24)
    line("[Department]", 13, bold=True, after=2)
    line("[University / College Name]", 13, bold=True, after=2)
    line("[City]", 12, after=2)
    line("December 2026", 12, bold=True, after=0)

    # ---------------- front matter section (roman numbering)
    rnd.start_front_matter()
    first = True

    def fhead(text, toc=True):
        nonlocal first
        p = d.add_paragraph(text, style="Front Heading" if toc else "Plain Heading")
        if first:
            p.paragraph_format.page_break_before = False
            first = False
        return p

    def body(text, after=8):
        p = d.add_paragraph()
        p.paragraph_format.space_after = Pt(after)
        from build_major_report import add_rich
        add_rich(p, text)
        return p

    def sign_block(left, right):
        t = d.add_table(rows=1, cols=2)
        for cell, lines in zip(t.rows[0].cells, (left, right)):
            cell.paragraphs[0].text = ""
            for i, ln in enumerate(lines):
                pp = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
                pp.paragraph_format.line_spacing = 1.15
                pp.paragraph_format.space_after = Pt(2)
                pp.alignment = WD_ALIGN_PARAGRAPH.LEFT
                r = pp.add_run(ln)
                r.bold = i == 1

    # Certificate
    fhead("Certificate")
    body("This is to certify that the major project report entitled <b>“EcoTrace: Integrating Consumer Behaviour and "
         "Reverse Logistics to Model E-Waste Circularity”</b>, submitted by [Student Name 1] ([Roll No.]), [Student Name 2] "
         "([Roll No.]), [Student Name 3] ([Roll No.]) and [Student Name 4] ([Roll No.]) in partial fulfilment of the requirements "
         "for the award of the degree of [Programme] of [University / College Name], is a record of bona fide work carried out "
         "by them under my supervision and guidance during the academic session [2026–27].")
    body("To the best of my knowledge, the matter embodied in this report has not been submitted, in part or in full, to any "
         "other university or institution for the award of any degree or diploma.", after=48)
    sign_block(["", "[Guide Name]", "[Designation]", "[Department]", "Signature: ____________________", "Date: ____________"],
               ["", "[Head of Department]", "[Department]", "[University / College Name]", "Signature: ____________________",
                "Date: ____________"])
    p = d.add_paragraph()
    p.paragraph_format.space_before = Pt(36)
    p.add_run("External Examiner: ____________________          Date: ____________")

    # Declaration
    fhead("Declaration")
    body("We, the undersigned, declare that this major project report titled <b>“EcoTrace: Integrating Consumer Behaviour "
         "and Reverse Logistics to Model E-Waste Circularity”</b> is a record of our own work, carried out under the guidance "
         "of [Guide Name], [Designation], [Department], [University / College Name].")
    body("The survey data reported here were collected by the project team. The software described in Chapters 4 to 6 was "
         "developed for this project, and every result in Chapters 6 and 7 can be regenerated from the scripts listed in "
         "Appendix B. Ideas, figures and data taken from other authors and organisations are acknowledged through citations "
         "and listed in the References. Where software tools, including AI-based writing or coding assistants, were used in "
         "preparing the code or this document, their use is disclosed below in line with the policy of the institution: "
         "[describe tool use, or write “None”].")
    body("This report has not been submitted, in part or in full, for the award of any other degree or diploma.", after=36)
    t = d.add_table(rows=5, cols=3)
    t.style = "Table Grid"
    for i, h in enumerate(["Name", "Roll No.", "Signature"]):
        t.rows[0].cells[i].text = h
        t.rows[0].cells[i].paragraphs[0].runs[0].bold = True
    for r in range(1, 5):
        t.rows[r].cells[0].text = f"[Student Name {r}]"
        t.rows[r].cells[1].text = "[Roll No.]"
    p = d.add_paragraph()
    p.paragraph_format.space_before = Pt(18)
    p.add_run("Place: [City]          Date: ____________")

    # Acknowledgement
    fhead("Acknowledgement")
    body("We thank our guide, [Guide Name], for steady advice through every stage of this work, from the first draft of the "
         "questionnaire to the final reading of this report. The questions our guide asked about sample size and about what "
         "the simulation could and could not claim shaped the way this report is written.")
    body("We are grateful to [Head of Department] and to the faculty of [Department] for the facilities and the encouragement "
         "to run a project that crossed the boundary between management and technology. Working as one BBA and B.Tech team "
         "taught us as much about each other's disciplines as about e-waste.")
    body("Our thanks also go to the 76 people who answered the survey, most of them from Jammu, who gave their time without any "
         "reward. Their answers are the foundation of every chart in this report.")
    body("We acknowledge the open data and open-source communities whose work made the prototype possible: the Microsoft "
         "Global ML Building Footprints dataset, OpenStreetMap and its Nominatim geocoder, the OSRM routing engine, MapLibre "
         "and CesiumJS. Public documents published by the Central Pollution Control Board, the Jammu & Kashmir Pollution "
         "Control Committee and the Jammu Municipal Corporation gave us the regional facts we needed.")
    body("Finally, we thank our families and friends for their patience while the survey link travelled through their phones.",
         after=24)
    p = d.add_paragraph("[Student Names]")
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    # Abstract
    fhead("Abstract")
    body("Households keep old phones, laptops, chargers and appliances long after they stop using them. This stock of "
         "electronic waste stays outside the formal recycling chain because owners worry about the personal data on their "
         "devices, think a device may be needed again, or do not know where to take it. The problem is sharp in Jammu, where "
         "the Union Territory had no recycler registered with the Central Pollution Control Board in late 2025. EcoTrace is a "
         "joint BBA and B.Tech project that studies this behaviour and turns it into a planning tool for collection.")
    body("The management component designed a 12-item questionnaire and collected 76 responses between 25 November and "
         "7 December 2026, 71% of them from Jammu district. This is 30% of the planned sample of 250, so every proportion is "
         "reported with a Wilson 95% confidence interval and the inferential tests are treated as exploratory. Three in four "
         "respondents (75.0%) store at least one unused device, with a mean of 3.7 devices per household (bootstrap 95% CI "
         "2.9–4.5). Only 5.3% usually give old devices to an authorised recycler. Concern about personal data is the most "
         "common barrier (30.3%). Free doorstep pickup is the preferred channel (57.9%) and the leading motivator (44.7%), and "
         "86.8% would use a free authorised service.")
    body("The technology component built a reproducible data pipeline, an agent-based Digital Twin in which each simulated "
         "household copies a real respondent and sits on one of 263,572 real building footprints, and an operating platform "
         "with resident booking, a driver app, an operations console and HMAC-signed collection records, deployed on Amazon Web "
         "Services. All 50 automated tests pass. In the model, adding doorstep pickup to three drop-off centres raises 90-day "
         "collections from about 1,700 to 4,472 devices, and the assumed conversion from stated willingness to action moves "
         "results more than any operational parameter. A cost model puts the break-even margin for one electric van at about "
         "₹6.4 per kg in the base case.")
    body("<b>Keywords:</b> e-waste, consumer behaviour, reverse logistics, digital twin, agent-based simulation, theory of "
         "planned behaviour, doorstep collection, data privacy, Jammu")

    # TOC / LOF / LOT
    fhead("Table of Contents", toc=False)
    p = d.add_paragraph()
    add_field_local(p, 'TOC \\o "1-3" \\h \\z \\u', "Right-click and choose Update Field to build the table of contents.")
    fhead("List of Figures")
    p = d.add_paragraph()
    add_field_local(p, 'TOC \\h \\z \\t "Figure Caption,1"', "Update field to build the list of figures.")
    fhead("List of Tables")
    p = d.add_paragraph()
    add_field_local(p, 'TOC \\h \\z \\t "Table Caption,1"', "Update field to build the list of tables.")

    # Abbreviations
    fhead("List of Abbreviations")
    abbr = [
        ("ABM", "Agent-Based Model / Modelling"), ("API", "Application Programming Interface"),
        ("AWS", "Amazon Web Services"), ("BBA", "Bachelor of Business Administration"),
        ("B.Tech", "Bachelor of Technology"), ("CI", "Confidence Interval"),
        ("CPCB", "Central Pollution Control Board"), ("CSP", "Content Security Policy"),
        ("CSV", "Comma-Separated Values"), ("DES", "Discrete-Event Simulation"),
        ("DPDP", "Digital Personal Data Protection (Act, 2023)"), ("EC2", "Elastic Compute Cloud (AWS)"),
        ("EEE", "Electrical and Electronic Equipment"), ("EPR", "Extended Producer Responsibility"),
        ("FIFO", "First In, First Out"), ("GPS", "Global Positioning System"),
        ("HMAC", "Hash-based Message Authentication Code"), ("HTTPS", "Hypertext Transfer Protocol Secure"),
        ("J&K", "Jammu and Kashmir"), ("JMC", "Jammu Municipal Corporation"),
        ("JSON", "JavaScript Object Notation"), ("KPI", "Key Performance Indicator"),
        ("MT", "Metric Tonnes"), ("NGT", "National Green Tribunal"),
        ("ODbL", "Open Data Commons Open Database Licence"), ("OSM", "OpenStreetMap"),
        ("OSRM", "Open Source Routing Machine"), ("PCC", "Pollution Control Committee"),
        ("PIN", "Postal Index Number"), ("P5 / P95", "5th / 95th percentile"),
        ("RQ", "Research Question"), ("RRR", "Reduce, Reuse, Recycle (JMC centres)"),
        ("S3", "Simple Storage Service (AWS)"), ("SQL", "Structured Query Language"),
        ("SSE", "Server-Sent Events"), ("SSM", "AWS Systems Manager"),
        ("TPB", "Theory of Planned Behaviour"), ("UPI", "Unified Payments Interface"),
        ("UT", "Union Territory"), ("WEEE", "Waste Electrical and Electronic Equipment"),
    ]
    t = d.add_table(rows=1, cols=2)
    t.style = "Table Grid"
    t.rows[0].cells[0].text = "Abbreviation"
    t.rows[0].cells[1].text = "Full form"
    for c in t.rows[0].cells:
        c.paragraphs[0].runs[0].bold = True
    for a, b in abbr:
        row = t.add_row().cells
        row[0].text = a
        row[1].text = b
    for row in t.rows:
        row.cells[0].width = Inches(1.4)
        row.cells[1].width = Inches(4.3)
        for c in row.cells:
            for pp in c.paragraphs:
                pp.paragraph_format.line_spacing = 1.0
                pp.paragraph_format.space_after = Pt(1)
                pp.alignment = WD_ALIGN_PARAGRAPH.LEFT
                for r in pp.runs:
                    r.font.size = Pt(10.5)


def add_field_local(p, instr, placeholder):
    from build_major_report import add_field
    add_field(p, instr, placeholder)


# ======================================================================= references (IEEE)
A = "Accessed: Dec. 7, 2026."
REFS = {
    "gem2024": "C. P. Baldé <i>et al.</i>, <i>The Global E-waste Monitor 2024</i>. Geneva, Switzerland and Bonn, Germany: "
               "International Telecommunication Union (ITU) and United Nations Institute for Training and Research (UNITAR), "
               "2024. [Online]. Available: https://www.itu.int/en/ITU-D/Environment/Documents/Publications/2025/"
               "d-gen-e_waste.01-2024-pdf-e.pdf " + A,
    "cpcb_ngt2025": "Central Pollution Control Board, “Report on behalf of CPCB in E.A. No. 04/2024 in O.A. No. 512/2018 "
                    "(Shailesh Singh vs State of U.P. & Ors.),” submitted to the National Green Tribunal, New Delhi, India, "
                    "Nov. 13, 2025. [Online]. Available: https://www.greentribunal.gov.in/sites/default/files/news_updates/"
                    "Report%20on%20behalf%20of%20CPCB%20in%20EA%20NO%2004%20of%202024%20IN%20OA%20No.%20512%20of%202018"
                    "%20(Shailesh%20Singh%20Vs.%20State%20of%20U.P.%20&%20Ors.).pdf " + A,
    "widmer2005": "R. Widmer, H. Oswald-Krapf, D. Sinha-Khetriwal, M. Schnellmann, and H. Böni, “Global perspectives on "
                  "e-waste,” <i>Environmental Impact Assessment Review</i>, vol. 25, no. 5, pp. 436–458, 2005, "
                  "doi: 10.1016/j.eiar.2005.04.001.",
    "robinson2009": "B. H. Robinson, “E-waste: An assessment of global production and environmental impacts,” "
                    "<i>Science of the Total Environment</i>, vol. 408, no. 2, pp. 183–191, 2009, "
                    "doi: 10.1016/j.scitotenv.2009.09.044.",
    "jkpcc2024": "Jammu & Kashmir Pollution Control Committee, “Report in E.A. No. 04/2024 in O.A. No. 512/2018, including "
                 "Inventorisation of E-waste (2019–20),” submitted to the National Green Tribunal, 2024. [Online]. "
                 "Available: https://www.greentribunal.gov.in/sites/default/files/news_updates/Report%20by%20J%26KPCC%20in"
                 "%20EA%20No.%2004%20of%202024%20IN%20OA%20No.%20512%20of%202018%20(Shailesh%20Singh%20Vs.%20State%20of"
                 "%20U.P.%20%26%20Ors.).pdf " + A,
    "jmc_rrr": "Jammu Municipal Corporation, “Public notice: Establishment of e-waste collection facility at RRR centres,” "
               "n.d. [Online]. Available: https://jmc.jk.gov.in/adminjmcpanel/noticefiles/1911202516581653.pdf " + A,
    "jmc_vehicles2026": "Jammu Municipal Corporation, “Flagging off of 16 garbage collection vehicles including 10 "
                        "door-to-door e-waste collection vehicles,” press release, Apr. 29, 2026. [Online]. Available: "
                        "https://jmc.jk.gov.in/newsdetail.aspx?id=685 " + A,
    "ewr2022": "Ministry of Environment, Forest and Climate Change, Government of India, “E-Waste (Management) Rules, "
               "2022,” G.S.R. 801(E), <i>Gazette of India: Extraordinary</i>, Nov. 2, 2022.",
    "ewr2024": "Ministry of Environment, Forest and Climate Change, Government of India, “E-Waste (Management) Amendment "
               "Rules, 2024,” G.S.R. 164(E), <i>Gazette of India: Extraordinary</i>, Mar. 8, 2024.",
    "cpcb_ec2024": "Central Pollution Control Board, “Guidelines for Environment Compensation (EC) under E-Waste "
                   "(Management) Rules, 2022,” Aug. 2024. [Online]. Available: https://www.tnpcb.gov.in/PDF/Waste_Mngt/"
                   "E-waste/EnvironmentalCompensation.pdf " + A,
    "dpdp2023": "Government of India, “The Digital Personal Data Protection Act, 2023 (No. 22 of 2023),” "
                "<i>Gazette of India: Extraordinary</i>, Aug. 11, 2023.",
    "ajzen1991": "I. Ajzen, “The theory of planned behavior,” <i>Organizational Behavior and Human Decision "
                 "Processes</i>, vol. 50, no. 2, pp. 179–211, 1991, doi: 10.1016/0749-5978(91)90020-T.",
    "saphores2006": "J.-D. M. Saphores, H. Nixon, O. A. Ogunseitan, and A. A. Shapiro, “Household willingness to recycle "
                    "electronic waste: An application to California,” <i>Environment and Behavior</i>, vol. 38, no. 2, "
                    "pp. 183–208, 2006, doi: 10.1177/0013916505279045.",
    "wang2011": "Z. Wang, B. Zhang, J. Yin, and X. Zhang, “Willingness and behavior towards e-waste recycling for "
                "residents in Beijing city, China,” <i>Journal of Cleaner Production</i>, vol. 19, no. 9–10, "
                "pp. 977–984, 2011, doi: 10.1016/j.jclepro.2010.09.016.",
    "dwivedy2013": "M. Dwivedy and R. K. Mittal, “Willingness of residents to participate in e-waste recycling in "
                   "India,” <i>Environmental Development</i>, vol. 6, pp. 48–68, 2013.",
    "kumar2019": "A. Kumar, “Exploring young adults’ e-waste recycling behaviour using an extended theory of planned "
                 "behaviour model: A cross-cultural study,” <i>Resources, Conservation and Recycling</i>, vol. 141, "
                 "pp. 378–389, 2019, doi: 10.1016/j.resconrec.2018.10.013.",
    "ylamella2015": "J. Ylä-Mella, R. L. Keiski, and E. Pongrácz, “Electronic waste recovery in Finland: "
                    "Consumers’ perceptions towards recycling and re-use of mobile phones,” <i>Waste Management</i>, "
                    "vol. 45, pp. 374–384, 2015.",
    "nist80088": "R. Kissel, A. Regenscheid, M. Scholl, and K. Stine, “Guidelines for media sanitization,” National "
                 "Institute of Standards and Technology, Gaithersburg, MD, USA, NIST Special Publication 800-88 Rev. 1, "
                 "Dec. 2014, doi: 10.6028/NIST.SP.800-88r1.",
    "rogers1999": "D. S. Rogers and R. S. Tibben-Lembke, <i>Going Backwards: Reverse Logistics Trends and Practices</i>. "
                  "Reno, NV, USA: Reverse Logistics Executive Council, 1999.",
    "fleischmann1997": "M. Fleischmann <i>et al.</i>, “Quantitative models for reverse logistics: A review,” "
                       "<i>European Journal of Operational Research</i>, vol. 103, no. 1, pp. 1–17, 1997, "
                       "doi: 10.1016/S0377-2217(97)00230-0.",
    "govindan2015": "K. Govindan, H. Soleimani, and D. Kannan, “Reverse logistics and closed-loop supply chain: A "
                    "comprehensive review to explore the future,” <i>European Journal of Operational Research</i>, "
                    "vol. 240, no. 3, pp. 603–626, 2015, doi: 10.1016/j.ejor.2014.07.012.",
    "grieves2017": "M. Grieves and J. Vickers, “Digital twin: Mitigating unpredictable, undesirable emergent behavior in "
                   "complex systems,” in <i>Transdisciplinary Perspectives on Complex Systems</i>, F.-J. Kahlen, "
                   "S. Flumerfelt, and A. Alves, Eds. Cham, Switzerland: Springer, 2017, pp. 85–113, "
                   "doi: 10.1007/978-3-319-38756-7_4.",
    "kritzinger2018": "W. Kritzinger, M. Karner, G. Traar, J. Henjes, and W. Sihn, “Digital twin in manufacturing: A "
                      "categorical literature review and classification,” <i>IFAC-PapersOnLine</i>, vol. 51, no. 11, "
                      "pp. 1016–1022, 2018, doi: 10.1016/j.ifacol.2018.08.474.",
    "tao2019": "F. Tao, H. Zhang, A. Liu, and A. Y. C. Nee, “Digital twin in industry: State-of-the-art,” "
               "<i>IEEE Transactions on Industrial Informatics</i>, vol. 15, no. 4, pp. 2405–2415, Apr. 2019, "
               "doi: 10.1109/TII.2018.2873186.",
    "bonabeau2002": "E. Bonabeau, “Agent-based modeling: Methods and techniques for simulating human systems,” "
                    "<i>Proceedings of the National Academy of Sciences</i>, vol. 99, suppl. 3, pp. 7280–7287, 2002, "
                    "doi: 10.1073/pnas.082080899.",
    "macal2010": "C. M. Macal and M. J. North, “Tutorial on agent-based modelling and simulation,” <i>Journal of "
                 "Simulation</i>, vol. 4, no. 3, pp. 151–162, 2010, doi: 10.1057/jos.2010.3.",
    "law2015": "A. M. Law, <i>Simulation Modeling and Analysis</i>, 5th ed. New York, NY, USA: McGraw-Hill Education, 2015.",
    "saltelli2008": "A. Saltelli <i>et al.</i>, <i>Global Sensitivity Analysis: The Primer</i>. Chichester, U.K.: Wiley, 2008.",
    "etikan2016": "I. Etikan, S. A. Musa, and R. S. Alkassim, “Comparison of convenience sampling and purposive "
                  "sampling,” <i>American Journal of Theoretical and Applied Statistics</i>, vol. 5, no. 1, pp. 1–4, "
                  "2016, doi: 10.11648/j.ajtas.20160501.11.",
    "cochran1977": "W. G. Cochran, <i>Sampling Techniques</i>, 3rd ed. New York, NY, USA: Wiley, 1977.",
    "wilson1927": "E. B. Wilson, “Probable inference, the law of succession, and statistical inference,” "
                  "<i>Journal of the American Statistical Association</i>, vol. 22, no. 158, pp. 209–212, 1927.",
    "efron1979": "B. Efron, “Bootstrap methods: Another look at the jackknife,” <i>The Annals of Statistics</i>, "
                 "vol. 7, no. 1, pp. 1–26, 1979.",
    "fisher1922": "R. A. Fisher, “On the interpretation of χ² from contingency tables, and the calculation of "
                  "P,” <i>Journal of the Royal Statistical Society</i>, vol. 85, no. 1, pp. 87–94, 1922.",
    "cramer1946": "H. Cramér, <i>Mathematical Methods of Statistics</i>. Princeton, NJ, USA: Princeton University Press, 1946.",
    "msbuildings": "Microsoft, “Global ML Building Footprints,” dataset, Open Data Commons Open Database License "
                   "(ODbL) 1.0. [Online]. Available: https://github.com/microsoft/GlobalMLBuildingFootprints " + A,
    "osm": "OpenStreetMap contributors, “OpenStreetMap” and “Nominatim geocoding service.” [Online]. "
           "Available: https://www.openstreetmap.org and https://nominatim.org " + A,
    "rosenkrantz1977": "D. J. Rosenkrantz, R. E. Stearns, and P. M. Lewis II, “An analysis of several heuristics for "
                       "the traveling salesman problem,” <i>SIAM Journal on Computing</i>, vol. 6, no. 3, "
                       "pp. 563–581, 1977.",
    "luxen2011": "D. Luxen and C. Vetter, “Real-time routing with OpenStreetMap data,” in <i>Proc. 19th ACM SIGSPATIAL "
                 "Int. Conf. Advances in Geographic Information Systems</i>, Chicago, IL, USA, 2011, pp. 513–516, "
                 "doi: 10.1145/2093973.2094062.",
    "arthur2007": "D. Arthur and S. Vassilvitskii, “k-means++: The advantages of careful seeding,” in <i>Proc. 18th "
                  "Annu. ACM-SIAM Symp. Discrete Algorithms (SODA)</i>, New Orleans, LA, USA, 2007, pp. 1027–1035.",
    "rfc7914": "C. Percival and S. Josefsson, “The scrypt password-based key derivation function,” Internet "
               "Engineering Task Force, RFC 7914, Aug. 2016, doi: 10.17487/RFC7914.",
    "rfc2104": "H. Krawczyk, M. Bellare, and R. Canetti, “HMAC: Keyed-hashing for message authentication,” Internet "
               "Engineering Task Force, RFC 2104, Feb. 1997, doi: 10.17487/RFC2104.",
    "maplibre": "MapLibre contributors, “MapLibre GL JS,” open-source software, BSD-3-Clause licence. [Online]. "
                "Available: https://maplibre.org " + A,
    "cesium": "Cesium GS, Inc., “CesiumJS,” open-source software, Apache License 2.0. [Online]. Available: "
              "https://cesium.com/platform/cesiumjs/ " + A,
    "jk_wages2022": "Labour and Employment Department, Government of Jammu and Kashmir, “S.O. 513: Minimum rates of "
                    "wages,” Official Gazette, Oct. 12, 2022.",
    "drivespark": "DriveSpark, “Mahindra Treo Zor price,” web listing, n.d. [Online]. Available: "
                  "https://www.drivespark.com/trucks/mahindra/treo-zor/ " + A,
    "kabadiwala_rates": "The Kabadiwala, “Scrap rates: Delhi,” web page, n.d. [Online]. Available: "
                        "https://www.thekabadiwala.com/scrap-rates/delhi " + A,
    "jmc_csp": "Jammu Municipal Corporation, “City Sanitation Plan,” n.d. (c. 2017). [Online]. Available: "
               "https://jmc.jk.gov.in/adminjmcpanel/noticefiles/26122017496771538.pdf " + A,
}

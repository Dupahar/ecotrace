"""Build the EcoTrace major project report (Word .docx; PDF is exported by finalize_report.ps1).

Run from the project root:
    python docs/major_project/stats_extra.py      # exploratory tests -> stats_extra.json
    python docs/major_project/make_figures.py     # charts and diagrams -> figures/
    python docs/major_project/build_major_report.py
    pwsh docs/major_project/finalize_report.ps1   # Word: update TOC/LOF/LOT fields, export PDF

The text lives in content.py. This file is the layout engine: styles, sections, page numbers,
automatic numbering of figures, tables and equations per chapter, and IEEE references numbered
in order of first citation.

In content.py:
  {c:key1,key2}  -> citation "[3], [7]"        {f:key} -> "Figure 4.2"
  {t:key}        -> "Table 6.1"                {e:key} -> "(4.3)"
  <b>..</b>, <i>..</i>, <c>..</c> -> bold, italic, inline code
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).parent
FIG = HERE / "figures"
OUT_DOCX = HERE / "EcoTrace_Major_Project_Report.docx"
SHORT_TITLE = "EcoTrace: Major Project Report"
TEXT_W = 8.27 - 1.5 - 1.0          # A4 width minus left 1.5" and right 1.0"


# ======================================================================= document model
class Report:
    def __init__(self):
        self.ops = []

    # structure
    def chapter(self, num, title):
        self.ops.append(("chapter", num, title))

    def appendix(self, letter, title):
        self.ops.append(("appendix", letter, title))

    def unnumbered(self, title):
        self.ops.append(("unnumbered", title))

    def h2(self, text):
        self.ops.append(("h2", text))

    def h3(self, text):
        self.ops.append(("h3", text))

    # content
    def p(self, text):
        self.ops.append(("p", text))

    def bullets(self, items):
        self.ops.append(("bullets", items))

    def numbered(self, items):
        self.ops.append(("numbered", items))

    def fig(self, key, file, caption, width=6.0):
        self.ops.append(("fig", key, file, caption, width))

    def table(self, key, caption, header, rows, widths=None, font=10, align=None):
        self.ops.append(("table", key, caption, header, rows, widths, font, align))

    def eq(self, key, text):
        self.ops.append(("eq", key, text))

    def code(self, text, source):
        self.ops.append(("code", text, source))

    def note(self, text):
        self.ops.append(("note", text))

    def references(self, refs):
        self.ops.append(("references", refs))


# ======================================================================= low-level helpers
def set_cell_shading(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def set_par_shading(par, hex_fill):
    pPr = par._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    pPr.append(shd)


def add_field(par, instr, placeholder=" "):
    """Insert a complex field (TOC, PAGE, ...) into a paragraph."""
    r1 = par.add_run()
    b = OxmlElement("w:fldChar")
    b.set(qn("w:fldCharType"), "begin")
    b.set(qn("w:dirty"), "true")
    r1._r.append(b)
    r2 = par.add_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = f" {instr} "
    r2._r.append(it)
    r3 = par.add_run()
    s = OxmlElement("w:fldChar")
    s.set(qn("w:fldCharType"), "separate")
    r3._r.append(s)
    par.add_run(placeholder)
    r5 = par.add_run()
    e = OxmlElement("w:fldChar")
    e.set(qn("w:fldCharType"), "end")
    r5._r.append(e)


def set_fonts(style_or_run_font, name="Times New Roman"):
    style_or_run_font.name = name
    rpr = style_or_run_font.element.get_or_add_rPr() if hasattr(style_or_run_font, "element") else None
    return rpr


def force_font(style, name="Times New Roman"):
    style.font.name = name
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rFonts.set(qn(a), name)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rFonts.get(qn(a)) is not None:
            del rFonts.attrib[qn(a)]


def set_outline(style, level):
    pPr = style.element.get_or_add_pPr()
    ol = OxmlElement("w:outlineLvl")
    ol.set(qn("w:val"), str(level))
    pPr.append(ol)


def page_number_format(section, fmt, start):
    sectPr = section._sectPr
    for old in sectPr.findall(qn("w:pgNumType")):
        sectPr.remove(old)
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:fmt"), fmt)
    pg.set(qn("w:start"), str(start))
    sectPr.append(pg)


def bottom_border(par, color="808080"):
    pPr = par._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    b.set(qn("w:val"), "single")
    b.set(qn("w:sz"), "4")
    b.set(qn("w:space"), "1")
    b.set(qn("w:color"), color)
    bdr.append(b)
    pPr.append(bdr)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    h = OxmlElement("w:tblHeader")
    h.set(qn("w:val"), "true")
    trPr.append(h)


def cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    c = OxmlElement("w:cantSplit")
    c.set(qn("w:val"), "true")
    trPr.append(c)


# ======================================================================= styles
def setup_styles(doc):
    st = doc.styles
    normal = st["Normal"]
    force_font(normal)
    normal.font.size = Pt(12)
    pf = normal.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(6)
    pf.space_before = Pt(0)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.widow_control = True

    h1 = st["Heading 1"]
    force_font(h1)
    h1.font.size = Pt(16)
    h1.font.bold = True
    h1.font.all_caps = True
    h1.font.color.rgb = RGBColor(0, 0, 0)
    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1.paragraph_format.space_before = Pt(0)
    h1.paragraph_format.space_after = Pt(24)
    h1.paragraph_format.line_spacing = 1.5
    h1.paragraph_format.page_break_before = True
    h1.paragraph_format.keep_with_next = True

    h2 = st["Heading 2"]
    force_font(h2)
    h2.font.size = Pt(14)
    h2.font.bold = True
    h2.font.color.rgb = RGBColor(0, 0, 0)
    h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h2.paragraph_format.space_before = Pt(14)
    h2.paragraph_format.space_after = Pt(6)
    h2.paragraph_format.line_spacing = 1.15
    h2.paragraph_format.keep_with_next = True

    h3 = st["Heading 3"]
    force_font(h3)
    h3.font.size = Pt(12)
    h3.font.bold = True
    h3.font.italic = False
    h3.font.color.rgb = RGBColor(0, 0, 0)
    h3.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h3.paragraph_format.space_before = Pt(10)
    h3.paragraph_format.space_after = Pt(4)
    h3.paragraph_format.line_spacing = 1.15
    h3.paragraph_format.keep_with_next = True

    # front-matter heading that appears in the TOC (outline level 1) without a chapter number
    fh = st.add_style("Front Heading", 1)
    fh.base_style = normal
    force_font(fh)
    fh.font.size = Pt(16)
    fh.font.bold = True
    fh.font.all_caps = True
    fh.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fh.paragraph_format.space_after = Pt(18)
    fh.paragraph_format.page_break_before = True
    fh.paragraph_format.keep_with_next = True
    set_outline(fh, 0)

    # heading that is NOT listed in the TOC (title of the TOC page itself)
    nh = st.add_style("Plain Heading", 1)
    nh.base_style = normal
    force_font(nh)
    nh.font.size = Pt(16)
    nh.font.bold = True
    nh.font.all_caps = True
    nh.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    nh.paragraph_format.space_after = Pt(18)
    nh.paragraph_format.page_break_before = True

    for name in ("Figure Caption", "Table Caption"):
        cs = st.add_style(name, 1)
        cs.base_style = normal
        force_font(cs)
        cs.font.size = Pt(11)
        cs.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cs.paragraph_format.line_spacing = 1.15
        cs.paragraph_format.space_before = Pt(4)
        cs.paragraph_format.space_after = Pt(12) if name == "Figure Caption" else Pt(4)
        if name == "Table Caption":
            cs.paragraph_format.keep_with_next = True

    cell = st.add_style("Cell", 1)
    cell.base_style = normal
    force_font(cell)
    cell.font.size = Pt(10)
    cell.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    cell.paragraph_format.line_spacing = 1.0
    cell.paragraph_format.space_after = Pt(1)
    cell.paragraph_format.space_before = Pt(1)

    code = st.add_style("Code Block", 1)
    code.base_style = normal
    force_font(code, "Consolas")
    code.font.size = Pt(8.5)
    code.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    code.paragraph_format.line_spacing = 1.0
    code.paragraph_format.space_after = Pt(0)
    code.paragraph_format.left_indent = Inches(0.15)

    ref = st.add_style("Reference", 1)
    ref.base_style = normal
    force_font(ref)
    ref.font.size = Pt(11)
    ref.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    ref.paragraph_format.line_spacing = 1.15
    ref.paragraph_format.left_indent = Inches(0.45)
    ref.paragraph_format.first_line_indent = Inches(-0.45)
    ref.paragraph_format.space_after = Pt(5)

    for toc_lvl in range(1, 4):
        name = f"TOC {toc_lvl}"
        try:
            ts = st[name]
        except KeyError:
            ts = st.add_style(name, 1)
        force_font(ts)
        ts.font.size = Pt(12 if toc_lvl == 1 else 11.5)
        ts.font.bold = toc_lvl == 1
        ts.paragraph_format.line_spacing = 1.15
        ts.paragraph_format.space_after = Pt(3 if toc_lvl > 1 else 6)
        ts.paragraph_format.left_indent = Inches(0.3 * (toc_lvl - 1))
        ts.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    lb = st["List Bullet"]
    force_font(lb)
    lb.font.size = Pt(12)
    lb.paragraph_format.line_spacing = 1.5
    lb.paragraph_format.space_after = Pt(3)
    lb.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


# ======================================================================= inline markup
TAG = re.compile(r"(<b>.*?</b>|<i>.*?</i>|<c>.*?</c>|<sub>.*?</sub>)")


def add_rich(par, text, size=None, bold=None):
    for part in TAG.split(text):
        if not part:
            continue
        if part.startswith("<b>"):
            r = par.add_run(part[3:-4]); r.bold = True
        elif part.startswith("<i>"):
            r = par.add_run(part[3:-4]); r.italic = True
        elif part.startswith("<sub>"):
            r = par.add_run(part[5:-6]); r.font.subscript = True
        elif part.startswith("<c>"):
            r = par.add_run(part[3:-4]); r.font.name = "Consolas"
            r.font.size = Pt(10.5 if size is None else max(size - 1.5, 7))
            continue
        else:
            r = par.add_run(re.sub(r"(?<=\w)'|'(?=\w)", "’", part) if "'" in part else part)
        if size:
            r.font.size = Pt(size)
        if bold:
            r.bold = True


# ======================================================================= renderer
class Renderer:
    def __init__(self, report: Report):
        self.r = report
        self.doc = Document()
        setup_styles(self.doc)
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
        sec.left_margin, sec.right_margin = Inches(1.5), Inches(1.0)
        sec.top_margin, sec.bottom_margin = Inches(1.0), Inches(1.0)
        sec.header_distance = sec.footer_distance = Inches(0.5)
        self.numbering()

    # ---------------------------------------------------------------- pass 1: numbers
    def numbering(self):
        self.fig_no, self.tab_no, self.eq_no = {}, {}, {}
        self.cite_order = []
        chap = None
        fcount = tcount = ecount = 0
        for op in self.r.ops:
            kind = op[0]
            if kind in ("chapter", "appendix"):
                chap = str(op[1])
                fcount = tcount = ecount = 0
            elif kind == "fig":
                fcount += 1
                self.fig_no[op[1]] = f"{chap}.{fcount}"
            elif kind == "table":
                tcount += 1
                self.tab_no[op[1]] = f"{chap}.{tcount}"
            elif kind == "eq":
                ecount += 1
                self.eq_no[op[1]] = f"{chap}.{ecount}"
        # citation order: scan all text in document order
        for op in self.r.ops:
            for s in self.texts_of(op):
                for m in re.finditer(r"\{c:([^}]+)\}", s):
                    for k in m.group(1).split(","):
                        k = k.strip()
                        if k not in self.cite_order:
                            self.cite_order.append(k)

    @staticmethod
    def texts_of(op):
        kind = op[0]
        if kind in ("p", "h2", "h3", "note"):
            return [op[1]]
        if kind in ("bullets", "numbered"):
            return list(op[1])
        if kind == "fig":
            return [op[3]]
        if kind == "table":
            out = [op[2]]
            for row in op[4]:
                out.extend(str(c) for c in row)
            return out
        return []

    def resolve(self, s):
        def cite(m):
            keys = [k.strip() for k in m.group(1).split(",")]
            nums = sorted(self.cite_order.index(k) + 1 for k in keys)
            return ", ".join(f"[{n}]" for n in nums)
        s = re.sub(r"\{c:([^}]+)\}", cite, s)
        s = re.sub(r"\{f:([^}]+)\}", lambda m: "Figure " + self.fig_no[m.group(1)], s)
        s = re.sub(r"\{t:([^}]+)\}", lambda m: "Table " + self.tab_no[m.group(1)], s)
        s = re.sub(r"\{e:([^}]+)\}", lambda m: "(" + self.eq_no[m.group(1)] + ")", s)
        return s

    # ---------------------------------------------------------------- sections
    def footer_page_number(self, section):
        section.footer.is_linked_to_previous = False
        f = section.footer.paragraphs[0]
        f.text = ""
        f.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_field(f, "PAGE", "1")
        for r in f.runs:
            r.font.size = Pt(11)
            r.font.name = "Times New Roman"

    def start_front_matter(self):
        sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        sec.header.is_linked_to_previous = False
        sec.header.paragraphs[0].text = ""
        self.footer_page_number(sec)
        page_number_format(sec, "lowerRoman", 1)

    def start_main(self):
        sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        sec.header.is_linked_to_previous = False
        hp = sec.header.paragraphs[0]
        hp.text = ""
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r = hp.add_run(SHORT_TITLE)
        r.italic = True
        r.font.size = Pt(10)
        r.font.name = "Times New Roman"
        bottom_border(hp)
        self.footer_page_number(sec)
        page_number_format(sec, "decimal", 1)
        self.first_main_heading = True

    # ---------------------------------------------------------------- primitives
    def para(self, text, style=None, align=None, size=None, bold=None, space_after=None, keep=False, line=None):
        p = self.doc.add_paragraph(style=style)
        add_rich(p, self.resolve(text), size=size, bold=bold)
        if align is not None:
            p.alignment = align
        if space_after is not None:
            p.paragraph_format.space_after = Pt(space_after)
        if line is not None:
            p.paragraph_format.line_spacing = line
        if keep:
            p.paragraph_format.keep_with_next = True
        return p

    def heading1(self, label, title):
        p = self.doc.add_paragraph(style="Heading 1")
        if getattr(self, "first_main_heading", False):
            p.paragraph_format.page_break_before = False   # the section break already starts a new page
            self.first_main_heading = False
        if label:
            p.add_run(label)
            p.add_run().add_break(WD_BREAK.LINE)
        p.add_run(title)
        return p

    def render_fig(self, key, file, caption, width):
        path = FIG / file
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        if file.startswith(("f1_", "f3_", "f6_tornado", "f6_fleet", "f7_")):
            width *= 0.88      # charts: a little smaller than screenshots and diagrams
        p.add_run().add_picture(str(path), width=Inches(min(width, TEXT_W)))
        cap = self.doc.add_paragraph(style="Figure Caption")
        r = cap.add_run(f"Figure {self.fig_no[key]}: ")
        r.bold = True
        add_rich(cap, self.resolve(caption))

    def render_table(self, key, caption, header, rows, widths, font, align):
        cap = self.doc.add_paragraph(style="Table Caption")
        r = cap.add_run(f"Table {self.tab_no[key]}: ")
        r.bold = True
        add_rich(cap, self.resolve(caption))
        ncol = len(header)
        t = self.doc.add_table(rows=1, cols=ncol)
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        if widths is None:
            widths = [TEXT_W / ncol] * ncol
        scale = min(1.0, TEXT_W / sum(widths))
        widths = [w * scale for w in widths]
        hdr = t.rows[0]
        repeat_header(hdr)
        for i, h in enumerate(header):
            c = hdr.cells[i]
            c.width = Inches(widths[i])
            set_cell_shading(c, "D9E2E7")
            c.paragraphs[0].style = "Cell"
            add_rich(c.paragraphs[0], self.resolve(h), size=font, bold=True)
        for row in rows:
            cells = t.add_row().cells
            cant_split(t.rows[-1])
            for i, v in enumerate(row):
                c = cells[i]
                c.width = Inches(widths[i])
                c.paragraphs[0].style = "Cell"
                add_rich(c.paragraphs[0], self.resolve(str(v)), size=font)
                if align and align[i] == "r":
                    c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
                elif align and align[i] == "c":
                    c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        # keep the caption with the table's first rows
        keep_rows = t.rows[:-1] if len(t.rows) <= 12 else t.rows[:3]
        for row in keep_rows:
            for c in row.cells:
                for pp in c.paragraphs:
                    pp.paragraph_format.keep_with_next = True
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(4)
        sp.paragraph_format.line_spacing = 1.0

    def render_eq(self, key, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.tab_stops.add_tab_stop(Inches(TEXT_W / 2), WD_TAB_ALIGNMENT.CENTER)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(TEXT_W), WD_TAB_ALIGNMENT.RIGHT)
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(8)
        p.add_run("\t")
        add_rich(p, self.resolve(text))
        p.add_run(f"\t({self.eq_no[key]})")

    def render_code(self, text, source):
        lines = text.strip("\n").split("\n")
        for i, line in enumerate(lines):
            p = self.doc.add_paragraph(style="Code Block")
            p.add_run(line if line else " ")
            set_par_shading(p, "F2F2F2")
            p.paragraph_format.keep_with_next = i < len(lines) - 1
            p.paragraph_format.keep_together = True
        s = self.doc.add_paragraph(style="Figure Caption")
        add_rich(s, f"<i>Source: {source}</i>", size=10)

    # ---------------------------------------------------------------- main loop
    def render_ops(self):
        for op in self.r.ops:
            k = op[0]
            if k == "chapter":
                self.heading1(f"Chapter {op[1]}", op[2])
            elif k == "appendix":
                self.heading1(f"Appendix {op[1]}", op[2])
            elif k == "unnumbered":
                self.heading1(None, op[1])
            elif k == "h2":
                self.doc.add_paragraph(self.resolve(op[1]), style="Heading 2")
            elif k == "h3":
                self.doc.add_paragraph(self.resolve(op[1]), style="Heading 3")
            elif k == "p":
                self.para(op[1])
            elif k == "note":
                p = self.para(op[1], size=10.5, line=1.15)
                p.paragraph_format.left_indent = Inches(0.25)
                p.paragraph_format.right_indent = Inches(0.25)
                set_par_shading(p, "F4F1EA")
            elif k == "bullets":
                for it in op[1]:
                    self.para(it, style="List Bullet")
            elif k == "numbered":
                for i, it in enumerate(op[1], 1):
                    p = self.para(f"{i}.\t" + it)
                    p.paragraph_format.left_indent = Inches(0.4)
                    p.paragraph_format.first_line_indent = Inches(-0.3)
                    p.paragraph_format.tab_stops.add_tab_stop(Inches(0.4))
                    p.paragraph_format.space_after = Pt(3)
            elif k == "fig":
                self.render_fig(*op[1:])
            elif k == "table":
                self.render_table(*op[1:])
            elif k == "eq":
                self.render_eq(op[1], op[2])
            elif k == "code":
                self.render_code(op[1], op[2])
            elif k == "references":
                refs = op[1]
                missing = [c for c in self.cite_order if c not in refs]
                if missing:
                    raise SystemExit(f"citations without a reference entry: {missing}")
                unused = [k2 for k2 in refs if k2 not in self.cite_order]
                if unused:
                    print("note: references never cited (left out):", unused)
                for i, key in enumerate(self.cite_order, 1):
                    p = self.doc.add_paragraph(style="Reference")
                    p.paragraph_format.tab_stops.add_tab_stop(Inches(0.45))
                    p.add_run(f"[{i}]\t")
                    add_rich(p, refs[key])

    def save(self):
        self.doc.save(OUT_DOCX)
        return OUT_DOCX


if __name__ == "__main__":
    import content
    rep = Report()
    rnd = None
    # front matter is written straight into the document; chapters go through the op list
    content.build(rep)
    rnd = Renderer(rep)
    content.front_matter(rnd)
    rnd.start_main()
    rnd.render_ops()
    path = rnd.save()
    print("wrote", path, "| figures:", len(rnd.fig_no), "| tables:", len(rnd.tab_no), "| references:", len(rnd.cite_order))

"""Compile MTV_manuscript_main_20261215_v2.md into a publication-ready Word (.docx).

Typography strictly enforces:
- English / Western text: Times New Roman (ascii, hAnsi, cs)
- East Asian / Chinese text: SimSun (宋体)
- Body paragraphs: 1.5x line spacing, justified alignment, clean spacing
- Tables: clean academic three-line tables with repeating headers
- Figures: 300 DPI reorganized Figures 1-6 embedded cleanly after Figure legends
"""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Mm, Pt, RGBColor
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CURATED = ROOT / "manuscripts/ydl_curated_20261215"
MD_PATH = CURATED / "MTV_manuscript_main_20261215_v2.md"
FIG_DIR = CURATED / "figures"
DOCX_PATH = CURATED / "MTV_manuscript_main_20261215_v2.docx"

INK_RGB = RGBColor(0x18, 0x22, 0x2D)
MUTED_RGB = RGBColor(0x45, 0x52, 0x5E)
ACCENT_RGB = RGBColor(0x1B, 0x36, 0x5D)


def set_rfonts(rPr_elem, latin="Times New Roman", east_asia="SimSun"):
    """Force explicit Latin and East Asian font names and strip theme attributes."""
    rFonts = rPr_elem.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr_elem.insert(0, rFonts)
    for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        key = qn(f"w:{attr}")
        if key in rFonts.attrib:
            del rFonts.attrib[key]
    rFonts.set(qn("w:ascii"), latin)
    rFonts.set(qn("w:hAnsi"), latin)
    rFonts.set(qn("w:cs"), latin)
    rFonts.set(qn("w:eastAsia"), east_asia)


def style_run(run, size_pt=11.0, bold=False, italic=False, color=INK_RGB,
              superscript=False, subscript=False):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color
    if superscript:
        run.font.superscript = True
    if subscript:
        run.font.subscript = True
    set_rfonts(run._r.get_or_add_rPr())
    return run


def configure_document_defaults(doc: Document):
    """Set A4 margins, clean global font defaults, and centered page numbers."""
    for sec in doc.sections:
        sec.page_width = Mm(210)
        sec.page_height = Mm(297)
        sec.top_margin = Mm(25.4)
        sec.bottom_margin = Mm(25.4)
        sec.left_margin = Mm(25.4)
        sec.right_margin = Mm(25.4)
        sec.different_first_page_header_footer = False

        # Centered page number in footer
        footer = sec.footer
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fp.paragraph_format.space_before = Pt(0)
        fp.paragraph_format.space_after = Pt(0)
        r1 = fp.add_run()
        style_run(r1, size_pt=9.5, color=MUTED_RGB)
        fld_begin = OxmlElement("w:fldChar")
        fld_begin.set(qn("w:fldCharType"), "begin")
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = " PAGE "
        fld_sep = OxmlElement("w:fldChar")
        fld_sep.set(qn("w:fldCharType"), "separate")
        fld_end = OxmlElement("w:fldChar")
        fld_end.set(qn("w:fldCharType"), "end")
        r1._r.append(fld_begin)
        r1._r.append(instr)
        r1._r.append(fld_sep)
        r1._r.append(fld_end)

    # DocDefaults rPrDefault
    styles_el = doc.styles.element
    doc_defaults = styles_el.find(qn("w:docDefaults"))
    if doc_defaults is not None:
        rPrDefault = doc_defaults.find(qn("w:rPrDefault"))
        if rPrDefault is not None:
            rPr = rPrDefault.find(qn("w:rPr"))
            if rPr is None:
                rPr = OxmlElement("w:rPr")
                rPrDefault.append(rPr)
            set_rfonts(rPr)

    # Normal style
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)
    normal.font.color.rgb = INK_RGB
    set_rfonts(normal.element.get_or_add_rPr())
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(6)

    # Heading 1 & Heading 2
    h1 = doc.styles["Heading 1"]
    h1.font.name = "Times New Roman"
    h1.font.size = Pt(14)
    h1.font.bold = True
    h1.font.color.rgb = ACCENT_RGB
    set_rfonts(h1.element.get_or_add_rPr())
    h1.paragraph_format.line_spacing = 1.3
    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h1.paragraph_format.space_before = Pt(14)
    h1.paragraph_format.space_after = Pt(6)
    h1.paragraph_format.keep_with_next = True

    h2 = doc.styles["Heading 2"]
    h2.font.name = "Times New Roman"
    h2.font.size = Pt(12)
    h2.font.bold = True
    h2.font.color.rgb = INK_RGB
    set_rfonts(h2.element.get_or_add_rPr())
    h2.paragraph_format.line_spacing = 1.35
    h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h2.paragraph_format.space_before = Pt(10)
    h2.paragraph_format.space_after = Pt(4)
    h2.paragraph_format.keep_with_next = True


def render_math_expr(p, expr: str, size_pt=11.0, bold=False, color=INK_RGB):
    """Convert clean inline LaTeX expressions into native Word text with super/subscripts."""
    s = expr.strip()
    replacements = [
        (r"\log_2(\text{TPM} + 1)", "log_2(TPM + 1)"),
        (r"\log_2(\text{TPM}+1)", "log_2(TPM + 1)"),
        (r"\text{ px}^2", " px^2"),
        (r"\text{ px}", " px"),
        (r"\text{top}", "top"),
        (r"\text{bot}", "bot"),
        (r"\max", "max"),
        (r"\min", "min"),
        (r"\ln", "ln"),
        (r"\times", "×"),
        (r"\le", "≤"),
        (r"\ge", "≥"),
        (r"\in", "∈"),
        (r"\dots", "…"),
        (r"\lfloor", "⌊"),
        (r"\rfloor", "⌋"),
        (r"\pi", "π"),
        (r"\theta", "θ"),
        (r"\alpha", "α"),
        (r"\cos", "cos"),
        (r"\sin", "sin"),
        (r"\cdot", "·"),
        (r"\;", " "),
        (r"\,", " "),
        (r"\,", " "),
        (r"\{", "{"),
        (r"\}", "}"),
        (r"^\circ", "°"),
    ]
    for old, new in replacements:
        s = s.replace(old, new)
    s = re.sub(r"\\text\{([^}]*)\}", r"\1", s)
    s = s.replace("-", "−") if re.fullmatch(r"10\^\{?-\d+\}?", s) else s

    # Emit tokens handling ^{...}, ^x, _{...}, _x
    pattern = re.compile(r"(\^\{[^}]+\}|\^[A-Za-z0-9−-]+|_\{[^}]+\}|_[A-Za-z0-9]+)")
    pos = 0
    for m in pattern.finditer(s):
        if m.start() > pos:
            style_run(p.add_run(s[pos:m.start()]), size_pt=size_pt, bold=bold, color=color)
        tok = m.group(0)
        is_sup = tok.startswith("^")
        inner = tok[2:-1] if tok[1] == "{" else tok[1:]
        inner = inner.replace("-", "−")
        style_run(p.add_run(inner), size_pt=size_pt, bold=bold, color=color,
                  superscript=is_sup, subscript=not is_sup)
        pos = m.end()
    if pos < len(s):
        style_run(p.add_run(s[pos:]), size_pt=size_pt, bold=bold, color=color)


def add_formatted_runs(p, text: str, size_pt=11.0, base_bold=False, base_italic=False, color=INK_RGB):
    """Parse inline **bold**, *italic*, `code`, and $math$ cleanly into styled runs."""
    text = text.replace(r"\*", "*")
    # Match bold (which may contain `code` with * inside), code spans, math spans, or italic
    token_re = re.compile(
        r"(\*\*(?:`[^`]+`|[^*]|(?<!\*)\*(?!\*))+?\*\*|`[^`]+`|\$[^$]+\$|\*[^*\s][^*]*?\*)"
    )
    pos = 0
    for m in token_re.finditer(text):
        if m.start() > pos:
            style_run(p.add_run(text[pos:m.start()]), size_pt=size_pt,
                      bold=base_bold, italic=base_italic, color=color)
        tok = m.group(0)
        if tok.startswith("**") and tok.endswith("**"):
            inner = tok[2:-2]
            add_formatted_runs(p, inner, size_pt=size_pt, base_bold=True,
                               base_italic=base_italic, color=color)
        elif tok.startswith("`") and tok.endswith("`"):
            style_run(p.add_run(tok[1:-1]), size_pt=size_pt,
                      bold=base_bold, italic=base_italic, color=color)
        elif tok.startswith("$") and tok.endswith("$"):
            render_math_expr(p, tok[1:-1], size_pt=size_pt, bold=base_bold, color=color)
        elif tok.startswith("*") and tok.endswith("*"):
            inner = tok[1:-1]
            add_formatted_runs(p, inner, size_pt=size_pt, base_bold=base_bold,
                               base_italic=True, color=color)
        pos = m.end()
    if pos < len(text):
        style_run(p.add_run(text[pos:]), size_pt=size_pt,
                  bold=base_bold, italic=base_italic, color=color)


def set_cell_shading(cell, fill_hex: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=60, bottom=60, left=100, right=100):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def apply_three_line_table_borders(table):
    """Apply clean academic three-line borders (top 1.5pt, header bottom 0.75pt, bottom 1.5pt)."""
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="12" w:space="0" w:color="18222D"/>'
        '<w:bottom w:val="single" w:sz="12" w:space="0" w:color="18222D"/>'
        '<w:left w:val="none"/>'
        '<w:right w:val="none"/>'
        '<w:insideH w:val="none"/>'
        '<w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)

    # Header row bottom line + repeat header across pages
    hdr_tr = table.rows[0]._tr
    trPr = hdr_tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    for cell in table.rows[0].cells:
        set_cell_shading(cell, "F2F5F8")
        tcPr = cell._tc.get_or_add_tcPr()
        tcBorders = parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="18222D"/>'
            '</w:tcBorders>'
        )
        tcPr.append(tcBorders)

    # Subtle row dividers only if many columns, keep clean cantSplit
    for row in table.rows:
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))


def add_markdown_table(doc: Document, table_lines: list[str]):
    rows = []
    for ln in table_lines:
        parts = [c.strip() for c in ln.strip().strip("|").split("|")]
        rows.append(parts)
    # Remove separator row (second row with ---)
    header = rows[0]
    body = rows[2:]
    ncols = len(header)
    tbl = doc.add_table(rows=1 + len(body), cols=ncols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = True
    apply_three_line_table_borders(tbl)

    # Header
    for c_idx, cell_text in enumerate(header):
        cell = tbl.rows[0].cells[c_idx]
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_margins(cell, top=80, bottom=80, left=90, right=90)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ncols >= 5 and c_idx >= 2 else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        add_formatted_runs(p, cell_text, size_pt=9.5, base_bold=True, color=INK_RGB)

    # Body
    for r_idx, rdata in enumerate(body, start=1):
        for c_idx, cell_text in enumerate(rdata):
            cell = tbl.rows[r_idx].cells[c_idx]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP if ncols == 4 else WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cell, top=65, bottom=65, left=90, right=90)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ncols >= 5 and c_idx >= 2 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.2
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            add_formatted_runs(p, cell_text, size_pt=9.2, base_bold=(c_idx == 0 and ncols == 4), color=INK_RGB)

    # Small spacer after table
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)
    sp.paragraph_format.line_spacing = 1.0


def add_author_line(doc: Document, raw: str):
    """Render author line with proper superscript affiliation numbers and correspondence asterisks."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.35
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    cleaned = raw.replace(r"\*", "*")
    # Match affiliation superscript blocks like 1,2,3,* or 4,* or 1
    parts = re.split(r"([0-9]+(?:,[0-9]+)*(?:,\*)?)", cleaned)
    for part in parts:
        if not part:
            continue
        if re.fullmatch(r"[0-9]+(?:,[0-9]+)*(?:,\*)?", part):
            style_run(p.add_run(part), size_pt=10.5, superscript=True, color=INK_RGB)
        else:
            style_run(p.add_run(part), size_pt=11.0, color=INK_RGB)


def embed_figures_section(doc: Document):
    """Append high-resolution Figures 1-6 cleanly at the end of the manuscript (one per page)."""
    fig_titles = [
        ("Figure 1", "Dual-module architecture, desktop interface, and cached rendering performance of Modern Tree View"),
        ("Figure 2", "Human interactive graphical editing, node snapping, and pixel-exact R code recovery"),
        ("Figure 3", "Rich declarative, free-form, and interactive annotations across the MTV duology"),
        ("Figure 4", "Comprehensive layout gallery across MTV-GUI and MTV-yytree"),
        ("Figure 5", "Parametric geometry and quantitative evaluation of the novel arch layout"),
        ("Figure 6", "Integrative evolutionary, multitrack expression, and graphical round-trip analysis of the human CYP57 superfamily"),
    ]
    max_w_mm = 158.0
    max_h_mm = 216.0
    for idx, (label, caption) in enumerate(fig_titles, start=1):
        doc.add_page_break()
        img_path = FIG_DIR / f"figure_{idx}.jpg"
        assert img_path.exists(), f"Missing {img_path}"
        with Image.open(img_path) as im:
            iw, ih = im.size
        # Fit within printable page keeping exact aspect ratio
        w_mm = max_w_mm
        h_mm = w_mm * ih / iw
        if h_mm > max_h_mm:
            h_mm = max_h_mm
            w_mm = h_mm * iw / ih

        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.line_spacing = 1.0
        p_img.paragraph_format.space_before = Pt(4)
        p_img.paragraph_format.space_after = Pt(8)
        p_img.paragraph_format.keep_with_next = True
        run = p_img.add_run()
        run.add_picture(str(img_path), width=Mm(w_mm))

        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_cap.paragraph_format.line_spacing = 1.35
        p_cap.paragraph_format.space_before = Pt(2)
        p_cap.paragraph_format.space_after = Pt(6)
        style_run(p_cap.add_run(f"{label}. "), size_pt=10.0, bold=True, color=INK_RGB)
        style_run(p_cap.add_run(caption), size_pt=10.0, color=MUTED_RGB)


def build_docx():
    lines = MD_PATH.read_text(encoding="utf-8").splitlines()
    doc = Document()
    configure_document_defaults(doc)

    # First block before "# Abstract" is title page metadata
    idx = 0
    in_section = "frontmatter"
    while idx < len(lines):
        line = lines[idx].strip()
        if not line:
            idx += 1
            continue

        # Level-1 heading
        if line.startswith("# "):
            title_txt = line[2:].strip()
            in_section = title_txt.lower()
            p = doc.add_paragraph(style="Heading 1")
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.3
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.keep_with_next = True
            style_run(p.add_run(title_txt), size_pt=13.5, bold=True, color=ACCENT_RGB)
            idx += 1
            continue

        # Level-2 heading
        if line.startswith("## "):
            sub_txt = line[3:].strip()
            p = doc.add_paragraph(style="Heading 2")
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.35
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            style_run(p.add_run(sub_txt), size_pt=11.5, bold=True, color=INK_RGB)
            idx += 1
            continue

        # Front matter handling (title, authors, affiliations, correspondence)
        if in_section == "frontmatter":
            if idx == 0:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.line_spacing = 1.3
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(8)
                style_run(p.add_run(line), size_pt=15.0, bold=True, color=INK_RGB)
            elif "Dalang Yu" in line and "Haipeng Li" in line and not line.startswith(r"\*"):
                add_author_line(doc, line)
            elif line.startswith(r"\* Correspondence") or line.startswith("* Correspondence"):
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.line_spacing = 1.35
                p.paragraph_format.space_before = Pt(4)
                p.paragraph_format.space_after = Pt(10)
                style_run(p.add_run(line.replace(r"\*", "*")), size_pt=9.5, italic=True, color=MUTED_RGB)
            else:
                # Affiliation line
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.line_spacing = 1.25
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(2)
                m_aff = re.match(r"^(\d+)\s+(.*)$", line)
                if m_aff:
                    style_run(p.add_run(m_aff.group(1)), size_pt=9.5, superscript=True, color=MUTED_RGB)
                    style_run(p.add_run(" " + m_aff.group(2)), size_pt=9.5, color=MUTED_RGB)
                else:
                    style_run(p.add_run(line), size_pt=9.5, color=MUTED_RGB)
            idx += 1
            continue

        # Markdown table block
        if line.startswith("|"):
            tbl_lines = []
            while idx < len(lines) and lines[idx].strip().startswith("|"):
                tbl_lines.append(lines[idx].strip())
                idx += 1
            add_markdown_table(doc, tbl_lines)
            continue

        # Numbered or bulleted list items
        if re.match(r"^(\d+\.|-)\s+", line):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.left_indent = Mm(6.5)
            p.paragraph_format.first_line_indent = Mm(-4.5)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(4)
            if line.startswith("- "):
                style_run(p.add_run("•  "), size_pt=11.0, bold=True, color=ACCENT_RGB)
                add_formatted_runs(p, line[2:].strip(), size_pt=11.0)
            else:
                add_formatted_runs(p, line, size_pt=11.0)
            idx += 1
            continue

        # Table captions (bold line starting with **Table )
        if line.startswith("**Table "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = 1.35
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, line, size_pt=10.5)
            idx += 1
            continue

        # Table notes or Alt text (italic metadata lines)
        if line.startswith("*Table ") or line.startswith("*Alt text:"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = 1.35
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(6)
            add_formatted_runs(p, line, size_pt=9.5, color=MUTED_RGB)
            idx += 1
            continue

        # References section: hanging indent, 1.35 line spacing, justified
        if in_section == "references":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = 1.35
            p.paragraph_format.left_indent = Mm(7.0)
            p.paragraph_format.first_line_indent = Mm(-7.0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(4)
            add_formatted_runs(p, line, size_pt=10.0)
            idx += 1
            continue

        # Standard body paragraph (1.5x line spacing, justified, 11pt Times New Roman / SimSun)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        add_formatted_runs(p, line, size_pt=11.0)
        idx += 1

    # Embed full-resolution Figures 1-6 cleanly at the end of the Word document
    embed_figures_section(doc)

    doc.save(str(DOCX_PATH))
    print(f"Saved Word manuscript: {DOCX_PATH} ({DOCX_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_docx()

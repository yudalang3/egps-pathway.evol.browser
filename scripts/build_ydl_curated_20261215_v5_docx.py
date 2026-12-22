"""Compile MTV_manuscript_main_20261215_v5.md into publication-ready Word (.docx) and vector-embedded PDF.

Upgrades over v4:
1. Cleanly transitions out of 'references' section before Table 1 (with a page break), fixing
   the hanging-indent spillover onto Table 2's introductory paragraph and keeping Table 1 intact.
2. Uses standard left-aligned hanging indent for References to eliminate wide DOI whitespace rivers,
   while strictly maintaining 1.5x line spacing and justified alignment across all body sections.
3. Replaces Word's rasterized figure previews in the exported PDF with pure vector figure_1..6.pdf
   overlays via PyMuPDF (fitz) so every figure zooms infinitely with searchable vector text.
"""

from __future__ import annotations

import re
from pathlib import Path

import fitz
from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Mm, Pt, RGBColor
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "manuscripts/ydl_curated_20261215"
MD_PATH = PKG / "MTV_manuscript_main_20261215_v5.md"
FIG_DIR = PKG / "figures"
DOCX_PATH = PKG / "MTV_manuscript_main_20261215_v5.docx"
PDF_PATH = PKG / "MTV_manuscript_main_20261215_v5.pdf"

INK_RGB = RGBColor(0x18, 0x22, 0x2D)
MUTED_RGB = RGBColor(0x45, 0x52, 0x5E)
ACCENT_RGB = RGBColor(0x1B, 0x36, 0x5D)


def set_rfonts(rPr_elem, latin="Times New Roman", east_asia="SimSun"):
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
    doc.settings.element.append(parse_xml(f'<w:doNotAutoCompressPictures {nsdecls("w")}/>'))
    for sec in doc.sections:
        sec.page_width = Mm(210)
        sec.page_height = Mm(297)
        sec.top_margin = Mm(25.4)
        sec.bottom_margin = Mm(25.4)
        sec.left_margin = Mm(25.4)
        sec.right_margin = Mm(25.4)
        sec.different_first_page_header_footer = False

        footer = sec.footer
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fp.paragraph_format.space_before = Pt(0)
        fp.paragraph_format.space_after = Pt(0)
        r1 = fp.add_run()
        style_run(r1, size_pt=9.5, color=MUTED_RGB)
        for tag, val in (("fldChar", "begin"), ("instrText", " PAGE "), ("fldChar", "separate"), ("fldChar", "end")):
            el = OxmlElement(f"w:{tag}")
            if tag == "fldChar":
                el.set(qn("w:fldCharType"), val)
            else:
                el.set(qn("xml:space"), "preserve")
                el.text = val
            r1._r.append(el)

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

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)
    normal.font.color.rgb = INK_RGB
    set_rfonts(normal.element.get_or_add_rPr())
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(6)

    for style_name, sz, clr, ls, sb, sa in (
        ("Heading 1", 14, ACCENT_RGB, 1.3, 14, 6),
        ("Heading 2", 12, INK_RGB, 1.35, 10, 4),
    ):
        st = doc.styles[style_name]
        st.font.name = "Times New Roman"
        st.font.size = Pt(sz)
        st.font.bold = True
        st.font.color.rgb = clr
        set_rfonts(st.element.get_or_add_rPr())
        st.paragraph_format.line_spacing = ls
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        st.paragraph_format.space_before = Pt(sb)
        st.paragraph_format.space_after = Pt(sa)
        st.paragraph_format.keep_with_next = True


def render_math_expr(p, expr: str, size_pt=11.0, bold=False, color=INK_RGB):
    s = expr.strip()
    replacements = [
        (r"\log_2(\text{TPM} + 1)", "log_2(TPM + 1)"),
        (r"\log_2(\text{TPM}+1)", "log_2(TPM + 1)"),
        (r"\log_2", "log_2"),
        (r"\log", "log"),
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
        (r"\{", "{"),
        (r"\}", "}"),
        (r"^\circ", "°"),
    ]
    for old, new in replacements:
        s = s.replace(old, new)
    s = re.sub(r"\\text\{([^}]*)\}", r"\1", s)
    assert "\\" not in s, f"Unconverted LaTeX macro remained: {s}"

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
    text = text.replace(r"\*", "*")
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
            add_formatted_runs(p, tok[2:-2], size_pt=size_pt, base_bold=True,
                               base_italic=base_italic, color=color)
        elif tok.startswith("`") and tok.endswith("`"):
            style_run(p.add_run(tok[1:-1]), size_pt=size_pt,
                      bold=base_bold, italic=base_italic, color=color)
        elif tok.startswith("$") and tok.endswith("$"):
            render_math_expr(p, tok[1:-1], size_pt=size_pt, bold=base_bold, color=color)
        elif tok.startswith("*") and tok.endswith("*"):
            add_formatted_runs(p, tok[1:-1], size_pt=size_pt, base_bold=base_bold,
                               base_italic=True, color=color)
        pos = m.end()
    if pos < len(text):
        style_run(p.add_run(text[pos:]), size_pt=size_pt,
                  bold=base_bold, italic=base_italic, color=color)


def set_cell_shading(cell, fill_hex: str):
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))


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
    table._tbl.tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="12" w:space="0" w:color="18222D"/>'
        '<w:bottom w:val="single" w:sz="12" w:space="0" w:color="18222D"/>'
        '<w:left w:val="none"/><w:right w:val="none"/>'
        '<w:insideH w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    ))
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    for cell in table.rows[0].cells:
        set_cell_shading(cell, "F2F5F8")
        cell._tc.get_or_add_tcPr().append(parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="18222D"/>'
            '</w:tcBorders>'
        ))
    for row in table.rows:
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def add_markdown_table(doc: Document, table_lines: list[str]):
    rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in table_lines]
    header, body = rows[0], rows[2:]
    ncols = len(header)
    tbl = doc.add_table(rows=1 + len(body), cols=ncols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = True
    apply_three_line_table_borders(tbl)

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

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)
    sp.paragraph_format.line_spacing = 1.0


def add_author_line(doc: Document, raw: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.35
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    cleaned = raw.replace(r"\*", "*")
    for part in re.split(r"([0-9]+(?:,[0-9]+)*(?:,\*)?)", cleaned):
        if not part:
            continue
        if re.fullmatch(r"[0-9]+(?:,[0-9]+)*(?:,\*)?", part):
            style_run(p.add_run(part), size_pt=10.5, superscript=True, color=INK_RGB)
        else:
            style_run(p.add_run(part), size_pt=11.0, color=INK_RGB)


def embed_figures_section(doc: Document, fig_titles: list[tuple[str, str]]):
    max_w_mm = 158.0
    max_h_mm = 216.0
    for idx, (label, caption) in enumerate(fig_titles, start=1):
        doc.add_page_break()
        img_path = FIG_DIR / f"figure_{idx}.jpg"
        assert img_path.exists(), f"Missing {img_path}"
        with Image.open(img_path) as im:
            iw, ih = im.size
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
        p_img.add_run().add_picture(str(img_path), width=Mm(w_mm))

        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_cap.paragraph_format.line_spacing = 1.35
        p_cap.paragraph_format.space_before = Pt(2)
        p_cap.paragraph_format.space_after = Pt(6)
        style_run(p_cap.add_run(f"{label}. "), size_pt=10.0, bold=True, color=INK_RGB)
        add_formatted_runs(p_cap, caption, size_pt=10.0, color=MUTED_RGB)


def inject_vector_figures_into_pdf(pdf_path: Path):
    """Replace Word's downsampled raster figure images on the final 6 pages with pure vector PDFs."""
    tmp_pdf = pdf_path.with_suffix(".vector_tmp.pdf")
    with fitz.open(pdf_path) as doc:
        fig_pages = list(doc)[-6:]
        for idx, page in enumerate(fig_pages, start=1):
            assert f"Figure {idx}." in page.get_text(), f"Expected Figure {idx} on page {page.number + 1}"
            imgs = page.get_images()
            assert len(imgs) == 1, f"Expected 1 raster placeholder on Figure {idx} page, found {len(imgs)}"
            img_info = imgs[0]
            rects = page.get_image_rects(img_info[0])
            assert len(rects) == 1
            box = rects[0]

            vec_path = FIG_DIR / f"figure_{idx}.pdf"
            assert vec_path.exists(), f"Missing vector PDF {vec_path}"
            with fitz.open(vec_path) as vec_doc:
                vrect = vec_doc[0].rect
                ratio_diff = abs((box.width / box.height) - (vrect.width / vrect.height))
                assert ratio_diff < 0.005, f"Aspect ratio mismatch for Figure {idx}: {ratio_diff}"
                target_op = b"/" + img_info[7].encode("ascii") + b" Do"
                replaced = False
                for xref in page.get_contents():
                    stream = doc.xref_stream(xref)
                    if target_op in stream:
                        doc.update_stream(xref, stream.replace(target_op, b""))
                        replaced = True
                assert replaced, f"Could not remove raster operator {target_op} on Figure {idx} page"
                page.show_pdf_page(box, vec_doc, 0)
                page.clean_contents()
        doc.save(tmp_pdf, garbage=4, deflate=True)
    tmp_pdf.replace(pdf_path)

    with fitz.open(pdf_path) as verified:
        for idx, p in enumerate(list(verified)[-6:], start=1):
            chars = len(p.get_text())
            assert chars > 250, f"Vector text missing after injection on Figure {idx} page ({chars} chars)"
    print(f"Injected pure vector Figures 1-6 into {pdf_path.name} ({pdf_path.stat().st_size:,} bytes)")


def export_pdf_via_word(docx_path: Path, pdf_path: Path) -> bool:
    try:
        import win32com.client  # type: ignore
    except Exception as exc:
        print(f"Skipping PDF export (win32com unavailable): {exc}")
        return False
    word = None
    doc = None
    try:
        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0
        doc = word.Documents.Open(str(docx_path.resolve()), ReadOnly=True)
        doc.ExportAsFixedFormat(
            OutputFileName=str(pdf_path.resolve()),
            ExportFormat=17,
            OpenAfterExport=False,
            OptimizeFor=0,
            CreateBookmarks=1,
        )
        print(f"Exported Word PDF: {pdf_path.name} ({pdf_path.stat().st_size:,} bytes)")
    except Exception as exc:
        print(f"Word COM PDF export unavailable ({exc}); .docx remains authoritative.")
        return False
    finally:
        if doc is not None:
            try:
                doc.Close(False)
            except Exception:
                pass
        if word is not None:
            try:
                word.Quit()
            except Exception:
                pass
    inject_vector_figures_into_pdf(pdf_path)
    return True


def build_docx():
    lines = MD_PATH.read_text(encoding="utf-8").splitlines()
    doc = Document()
    configure_document_defaults(doc)

    fig_titles: list[tuple[str, str]] = []
    idx = 0
    in_section = "frontmatter"
    while idx < len(lines):
        line = lines[idx].strip()
        if not line:
            idx += 1
            continue

        if line.startswith("# "):
            title_txt = line[2:].strip()
            if title_txt.lower() == "figure legends" and in_section == "tables":
                doc.add_page_break()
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

        if line.startswith("## "):
            sub_txt = line[3:].strip()
            if in_section == "figure legends":
                m_fig = re.match(r"^(Figure\s+\d+)\.\s+(.*)$", sub_txt)
                if m_fig:
                    fig_titles.append((m_fig.group(1), m_fig.group(2)))
            p = doc.add_paragraph(style="Heading 2")
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.35
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, sub_txt, size_pt=11.5, base_bold=True, color=INK_RGB)
            idx += 1
            continue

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
                cleaned = line.replace(r"\*", "*")
                style_run(p.add_run("*"), size_pt=9.5, superscript=True, italic=True, color=MUTED_RGB)
                style_run(p.add_run(cleaned[1:]), size_pt=9.5, italic=True, color=MUTED_RGB)
            else:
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

        # Transition cleanly into dedicated Tables block (each table starts on its own page, preventing splits & hanging-indent spillover)
        if line.startswith("**Table "):
            doc.add_page_break()
            in_section = "tables"
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.35
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, line, size_pt=10.5)
            idx += 1
            continue

        if line.startswith("|"):
            tbl_lines = []
            while idx < len(lines) and lines[idx].strip().startswith("|"):
                tbl_lines.append(lines[idx].strip())
                idx += 1
            add_markdown_table(doc, tbl_lines)
            continue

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

        if line.startswith("*Table ") or line.startswith("*Alt text:"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = 1.35
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(6)
            add_formatted_runs(p, line, size_pt=9.5, color=MUTED_RGB)
            idx += 1
            continue

        # References: standard left-aligned hanging indent (eliminates wide DOI rivers!)
        if in_section == "references":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.35
            p.paragraph_format.left_indent = Mm(7.0)
            p.paragraph_format.first_line_indent = Mm(-7.0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(4)
            add_formatted_runs(p, line, size_pt=10.0)
            idx += 1
            continue

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        if in_section == "tables":
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, line, size_pt=10.0, color=MUTED_RGB)
        else:
            add_formatted_runs(p, line, size_pt=11.0)
        idx += 1

    assert len(fig_titles) == 6, f"Expected 6 figure titles, found {len(fig_titles)}"
    embed_figures_section(doc, fig_titles)

    doc.save(str(DOCX_PATH))
    print(f"Saved Word manuscript: {DOCX_PATH.name} ({DOCX_PATH.stat().st_size:,} bytes)")
    export_pdf_via_word(DOCX_PATH, PDF_PATH)


if __name__ == "__main__":
    build_docx()

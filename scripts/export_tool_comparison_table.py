"""Export the §4.2 comparison table and its source notes as an editable DOCX."""

import argparse
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.shared import Mm, Pt


MARKUP = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))")


def add_text(paragraph, text):
    for part in MARKUP.split(text):
        if part.startswith("**") and part.endswith("**"):
            paragraph.add_run(part[2:-2]).bold = True
        elif part.startswith("`") and part.endswith("`"):
            paragraph.add_run(part[1:-1])
        elif match := re.fullmatch(r"\[([^\]]+)\]\(([^)]+)\)", part):
            label, target = match.groups()
            relation = paragraph.part.relate_to(target, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
            link = OxmlElement("w:hyperlink")
            link.set(qn("r:id"), relation)
            run = paragraph.add_run(label)
            run.underline = True
            link.append(run._r)
            paragraph._p.append(link)
        elif part:
            paragraph.add_run(part)


def format_style(style, size):
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    props = style.element.get_or_add_rPr()
    fonts = props.get_or_add_rFonts()
    fonts.set(qn("w:eastAsia"), "SimSun")
    style.paragraph_format.line_spacing = 1.5
    style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    style.paragraph_format.space_after = Pt(4)


def add_matrix(doc, rows):
    table = doc.add_table(rows=1, cols=len(rows[0]))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = [34, 55, 53, 62, 65]
    for col, width in zip(table.columns, widths, strict=True):
        col.width = Mm(width)

    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        border = OxmlElement(f"w:{edge}")
        border.set(qn("w:val"), "single" if edge in {"top", "bottom"} else "nil")
        border.set(qn("w:sz"), "8")
        border.set(qn("w:color"), "000000")
        borders.append(border)
    table._tbl.tblPr.append(borders)

    for index, values in enumerate(rows):
        row = table.rows[0] if index == 0 else table.add_row()
        row_props = row._tr.get_or_add_trPr()
        row_props.append(OxmlElement("w:cantSplit"))
        if index == 0:
            row_props.append(OxmlElement("w:tblHeader"))
        for cell, width, value in zip(row.cells, widths, values, strict=True):
            cell.width = Mm(width)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            paragraph = cell.paragraphs[0]
            paragraph.style = "Comparison Cell"
            add_text(paragraph, value)
            if index == 0:
                for run in paragraph.runs:
                    run.bold = True
                cell_borders = OxmlElement("w:tcBorders")
                bottom = OxmlElement("w:bottom")
                bottom.set(qn("w:val"), "single")
                bottom.set(qn("w:sz"), "4")
                bottom.set(qn("w:color"), "000000")
                cell_borders.append(bottom)
                cell._tc.get_or_add_tcPr().append(cell_borders)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manuscript", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = args.manuscript.read_text(encoding="utf-8")
    content = source.split("### 4.2 四个固定目标任务\n", 1)[1].split("\n### 4.3 ", 1)[0].strip()
    title, context, matrix, notes, evidence = content.split("\n\n", 4)
    rows = [
        [field.strip() for field in line.strip("|").split("|")]
        for line in matrix.splitlines() if not line.startswith("|---")
    ]
    assert len(rows) == 10 and all(len(row) == 5 for row in rows)

    doc = Document()
    section = doc.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = Mm(297), Mm(210)
    section.left_margin = section.right_margin = Mm(14)
    section.top_margin = section.bottom_margin = Mm(14)

    from docx.enum.style import WD_STYLE_TYPE

    for name, size in (("Normal", 10.5), ("Caption", 12), ("Comparison Cell", 9.5), ("Comparison Source", 9)):
        if name not in doc.styles:
            doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        style = doc.styles[name]
        format_style(style, size)
        if name in {"Caption", "Comparison Cell"}:
            style.paragraph_format.space_before = Pt(0)
        if name == "Caption":
            style.paragraph_format.keep_with_next = True
            style.font.italic = False
            style.font.color.rgb = doc.styles["Normal"].font.color.rgb
        if name == "Comparison Cell":
            style.paragraph_format.space_after = Pt(3)
        if name == "Comparison Source":
            style.paragraph_format.space_after = Pt(1)

    add_text(doc.add_paragraph(style="Caption"), title.replace("表  ", "表　", 1))
    add_text(doc.add_paragraph(), context)
    add_matrix(doc, rows)
    note = doc.add_paragraph()
    note.paragraph_format.space_before = Pt(5)
    add_text(note, notes)
    for line in evidence.splitlines():
        if line.startswith(("**原始证据", "- [")):
            paragraph = doc.add_paragraph(style="Comparison Source")
            if line.startswith("**原始证据"):
                paragraph.paragraph_format.keep_with_next = True
            add_text(paragraph, line.removeprefix("- "))
    doc.core_properties.title = "跨工具系统发育树可视化与编辑任务的实测结果"
    doc.core_properties.subject = "§4.2，T1–T4"
    doc.save(args.output)


if __name__ == "__main__":
    main()

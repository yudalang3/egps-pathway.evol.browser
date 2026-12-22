"""Append the English draft and the four figure plates to the manuscript copy."""

import argparse
import re
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from PIL import Image


MANUSCRIPTS = Path(__file__).resolve().parents[1] / "manuscripts"
MARKUP = re.compile(r"(\[[^\]]+\]\([^)]+\)|\*\*[^*]+\*\*|`[^`]+`|\$s\$|\bFig\. [1-4](?:[a-e](?:[–,][a-e])?)?)")
SUPERS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789−")
SUBS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")


def format_style(document, name, size, *, heading=False, centred=False):
    style = document.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    style.base_style = document.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    style.font.bold = heading
    style.font.color.rgb = RGBColor(0, 0, 0)
    style.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "SimSun")
    fmt = style.paragraph_format
    fmt.line_spacing = 1.5
    fmt.alignment = (WD_ALIGN_PARAGRAPH.CENTER if centred else
                     WD_ALIGN_PARAGRAPH.LEFT if heading else WD_ALIGN_PARAGRAPH.JUSTIFY)
    fmt.space_after = Pt(5)
    fmt.space_before = Pt(6 if heading else 0)
    fmt.keep_with_next = heading
    fmt.widow_control = True
    return name


def hyperlink(paragraph, label, target, *, internal=False):
    element = OxmlElement("w:hyperlink")
    if internal:
        element.set(qn("w:anchor"), target)
    else:
        element.set(qn("r:id"), paragraph.part.relate_to(target, RT.HYPERLINK, is_external=True))
    run = paragraph.add_run(label)
    run.underline = True
    run.font.color.rgb = RGBColor.from_string("234C6D")
    element.append(run._r)
    paragraph._p.append(element)


def bookmark(paragraph, name, identifier):
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(identifier))
    start.set(qn("w:name"), name)
    paragraph._p.insert(1, start)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(identifier))
    paragraph._p.append(end)


def add_runs(paragraph, text):
    text = text.replace(r"$5.68 \times 10^{-14}$", "5.68 × 10⁻¹⁴")
    for part in MARKUP.split(text):
        if match := re.fullmatch(r"\[([^\]]+)\]\(([^)]+)\)", part):
            hyperlink(paragraph, *match.groups())
        elif part.startswith("**") and part.endswith("**"):
            paragraph.add_run(part[2:-2]).bold = True
        elif part.startswith("`") and part.endswith("`"):
            paragraph.add_run(part[1:-1]).italic = True
        elif part == "$s$":
            paragraph.add_run("s").italic = True
        elif part.startswith("Fig. "):
            hyperlink(paragraph, part, f"DraftFigure{part[5]}", internal=True)
        else:
            for chunk in re.split(r"([⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+|[₀₁₂₃₄₅₆₇₈₉]+)", part):
                if chunk and chunk[0] in "⁰¹²³⁴⁵⁶⁷⁸⁹⁻":
                    paragraph.add_run(chunk.translate(SUPERS)).font.superscript = True
                elif chunk and chunk[0] in "₀₁₂₃₄₅₆₇₈₉":
                    paragraph.add_run(chunk.translate(SUBS)).font.subscript = True
                elif chunk:
                    paragraph.add_run(chunk)


def integrate(destination):
    document = Document(MANUSCRIPTS / "history" / "MTV_manualscripts_20261210.docx")
    major = format_style(document, "MTV Draft Section", 13, heading=True)
    minor = format_style(document, "MTV Draft Subsection", 12, heading=True)
    for name, level in [(major, 0), (minor, 1)]:
        tag = OxmlElement("w:outlineLvl")
        tag.set(qn("w:val"), str(level))
        document.styles[name].element.get_or_add_pPr().append(tag)
    body = format_style(document, "MTV Draft Body", 11)
    legend = format_style(document, "MTV Draft Legend", 11)
    plate = format_style(document, "MTV Draft Figure", 10.5, centred=True)
    draft, _ = (MANUSCRIPTS / "methods_results_draft_en.md").read_text(encoding="utf-8").split(
        "\n## Figure files and legends", 1
    )

    for block in draft.strip().split("\n\n"):
        if block.startswith("# "):
            paragraph = document.add_paragraph(block[2:], major)
            if block == "# Methods":
                paragraph.paragraph_format.page_break_before = True
        elif block.startswith("## "):
            document.add_paragraph(block[3:], minor)
        else:
            add_runs(document.add_paragraph(style=body), block)

    head = document.add_paragraph("Figure legends", major)
    head.paragraph_format.page_break_before = True
    titles = {}
    for number in range(1, 5):
        path = MANUSCRIPTS / "figures" / f"figure_{number}_caption.md"
        content = path.read_text(encoding="utf-8")
        title, caption = content.split("\n\n", 1)
        titles[number] = title[2:]
        paragraph = document.add_paragraph(titles[number], minor)
        bookmark(paragraph, f"DraftLegend{number}", 70 + number)
        # The evidence index stays in its own file. Its source paths are relative to the figure folder.
        caption_body = caption.split("\n## Source data", 1)[0].strip()
        for block in caption_body.split("\n\n"):
            add_runs(document.add_paragraph(style=legend), block)
        sources = document.add_paragraph(style=legend)
        hyperlink(sources, "Figure and source records", f"figures/figure_{number}_caption.md")

    for number in range(1, 5):
        title = document.add_paragraph(titles[number], major)
        title.paragraph_format.page_break_before = True
        bookmark(title, f"DraftFigure{number}", 80 + number)
        img = MANUSCRIPTS / "figures" / f"figure_{number}.jpg"
        with Image.open(img) as pixels:
            width = Mm(min(162, 210 * pixels.width / pixels.height))
        paragraph = document.add_paragraph(style=plate)
        shape = paragraph.add_run().add_picture(str(img), width=width)
        shape._inline.docPr.set("descr", titles[number])
        links = document.add_paragraph(style=plate)
        hyperlink(links, "Full legend", f"DraftLegend{number}", internal=True)
        links.add_run("    ")
        hyperlink(links, "Vector original (SVG)", f"figures/figure_{number}.svg")

    document.save(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    integrate(parser.parse_args().output)

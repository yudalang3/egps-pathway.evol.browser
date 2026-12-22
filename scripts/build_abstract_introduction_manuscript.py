"""Insert the English front sections and references in the latest manuscript."""

import argparse
from pathlib import Path

from docx import Document
from docx.shared import Mm

from build_methods_results_manuscript import MANUSCRIPTS, add_runs, format_style


def read_sections():
    source = (MANUSCRIPTS / "abstract_introduction_draft_en.md").read_text(encoding="utf-8")
    sections = {}
    for chunk in source.strip().removeprefix("# ").split("\n# "):
        heading, content = chunk.split("\n\n", 1)
        sections[heading] = content.strip().split("\n\n")
    return sections


def after_heading(document, heading):
    matches = [i for i, paragraph in enumerate(document.paragraphs) if paragraph.text == heading]
    assert len(matches) == 1, heading
    return document.paragraphs[matches[0] + 1]


def integrate(base, output):
    content = read_sections()
    document = Document(base)
    body = "MTV Draft Body"
    abstract = after_heading(document, "Abstract")
    intro_start = after_heading(document, "Introduction")
    assert abstract.text == "XXX In this research" and not intro_start.text.strip()
    assert len(content["Abstract"]) == 1
    abstract.clear()
    abstract.style = body
    add_runs(abstract, content["Abstract"][0])

    intro_start.style = body
    intro_start.paragraph_format.keep_together = True
    add_runs(intro_start, content["Introduction"][0])
    methods = next(paragraph for paragraph in document.paragraphs if paragraph.text == "Methods")
    for text in content["Introduction"][1:]:
        paragraph = methods.insert_paragraph_before(style=body)
        paragraph.paragraph_format.keep_together = True
        add_runs(paragraph, text)

    figure_legends = next(paragraph for paragraph in document.paragraphs if paragraph.text == "Figure legends")
    heading = figure_legends.insert_paragraph_before("References", "MTV Draft Section")
    heading.paragraph_format.page_break_before = True
    reference_style = format_style(document, "MTV Draft Reference", 11)
    fmt = document.styles[reference_style].paragraph_format
    fmt.left_indent = Mm(6)
    fmt.first_line_indent = Mm(-6)
    fmt.keep_together = True
    for reference in content["References"]:
        add_runs(figure_legends.insert_paragraph_before(style=reference_style), reference)

    document.save(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    integrate(args.base, args.output)

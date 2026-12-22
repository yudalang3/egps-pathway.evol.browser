"""Insert the availability statements and their citations into the Word draft."""

import argparse
from pathlib import Path

from docx import Document

from build_methods_results_manuscript import MANUSCRIPTS, add_runs


def integrate(base, output):
    source = (MANUSCRIPTS / "data_code_availability_draft_en.md").read_text(encoding="utf-8")
    statements, citations = source.split("\n# Resource citations\n", maxsplit=1)
    document = Document(base)
    paragraphs = document.paragraphs
    headings = [paragraph.text for paragraph in paragraphs]
    assert "Data Availability" not in headings and "Code Availability" not in headings
    references_index = headings.index("References")
    assert headings.index("Conclusion") < references_index < headings.index("Figure legends")
    references = paragraphs[references_index]

    for text in statements.strip().split("\n\n"):
        if text.startswith("# "):
            heading = references.insert_paragraph_before(text[2:], "MTV Draft Section")
            if text == "# Data Availability":
                heading.paragraph_format.page_break_before = True
        else:
            add_runs(references.insert_paragraph_before(style="MTV Draft Body"), text)

    bibliography = paragraphs[references_index + 1:headings.index("Figure legends")]
    for citation in citations.strip().split("\n\n"):
        anchor = next(paragraph for paragraph in bibliography if paragraph.text.casefold() > citation.casefold())
        add_runs(anchor.insert_paragraph_before(style="MTV Draft Reference"), citation)
    document.save(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    integrate(args.base, args.output)

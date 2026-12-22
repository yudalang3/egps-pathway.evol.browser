"""Insert the two English sections into the current Word draft."""

import argparse
from pathlib import Path

from docx import Document

from build_methods_results_manuscript import MANUSCRIPTS, add_runs


def integrate(base, output):
    source = (MANUSCRIPTS / "discussion_conclusion_draft_en.md").read_text(encoding="utf-8")
    document = Document(base)
    headings = [paragraph.text for paragraph in document.paragraphs]
    assert "Discussion" not in headings and "Conclusion" not in headings
    assert headings.index("Results") < headings.index("References") < headings.index("Figure legends")
    references = document.paragraphs[headings.index("References")]

    for text in source.strip().split("\n\n"):
        if text.startswith("# "):
            document_heading = references.insert_paragraph_before(text[2:], "MTV Draft Section")
            if text == "# Discussion":
                document_heading.paragraph_format.page_break_before = True
        elif text.startswith("## "):
            references.insert_paragraph_before(text[3:], "MTV Draft Subsection")
        else:
            add_runs(references.insert_paragraph_before(style="MTV Draft Body"), text)
    document.save(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    integrate(args.base, args.output)

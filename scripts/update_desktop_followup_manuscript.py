"""Apply the desktop follow-up to the existing manuscript and its Figure 4 plate."""

import argparse
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from PIL import Image

from build_methods_results_manuscript import MANUSCRIPTS, add_runs


def starting_with(items, prefix, content):
    matches = [item for item in items if content(item).startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"Expected one block beginning {prefix!r}, found {len(matches)}")
    return matches[0]


def integrate(base, figure, output):
    doc = Document(base)
    methods_results = (MANUSCRIPTS / "methods_results_draft_en.md").read_text(encoding="utf-8").split("\n\n")
    discussion = (MANUSCRIPTS / "discussion_conclusion_draft_en.md").read_text(encoding="utf-8").split("\n\n")
    legend = (MANUSCRIPTS / "figures/figure_4_caption.md").read_text(encoding="utf-8").split("\n\n")
    replacements = (
        ("The technical pilot covered", methods_results, "The technical pilot covered"),
        ("For the common T4 edit", methods_results, "For the common T4 edit"),
        ("Several other routes reached", methods_results, "The iTOL anonymous export"),
        ("The task matrix is most informative", discussion, "The cross-tool results depend"),
        ("The bird-order and tracing trials", discussion, "The bird-order tests show"),
        ("b Evidence from the T1", legend, "**b** T1 covers"),
    )
    for before, blocks, after in replacements:
        paragraph = starting_with(doc.paragraphs, before, lambda item: item.text)
        if before == "Several other routes reached":
            add_runs(paragraph.insert_paragraph_before(style=paragraph.style),
                     starting_with(methods_results, "TreeViewer's custom plotting modules", str))
        paragraph.clear()
        add_runs(paragraph, starting_with(blocks, after, str))

    assert len(doc.inline_shapes) == 4
    plate = doc.inline_shapes[-1]
    assert plate._inline.docPr.get("descr").startswith("Figure 4.")
    with Image.open(figure) as image:
        assert abs(plate.width / plate.height - image.width / image.height) < 1e-3
    image_relation = plate._inline.xpath(".//a:blip")[0]
    old_id = image_relation.get(qn("r:embed"))
    new_id, _ = doc.part.get_or_add_image(str(figure))
    image_relation.set(qn("r:embed"), new_id)
    doc.part.drop_rel(old_id)
    doc.save(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "figure", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    integrate(args.base, args.figure, args.output)

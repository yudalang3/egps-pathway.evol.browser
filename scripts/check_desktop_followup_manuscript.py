"""Verify Figure 4 and both Word deliverables against the existing manuscript."""

from hashlib import sha256
import json
from pathlib import Path

import fitz
from docx import Document
from docx.oxml.ns import qn
from PIL import Image, ImageChops

from build_methods_results_manuscript import MANUSCRIPTS
from check_methods_results_manuscript import proof_pages


ROOT = MANUSCRIPTS.parent
WORK = ROOT / "temp/manuscript_desktop_followup/20261211"
LOGS = ROOT / "logs/manuscript_desktop_followup/20261211"
BASE = MANUSCRIPTS / "history" / "MTV_manuscript_data_code_availability_20261211.docx"
WORD = MANUSCRIPTS / "history" / "MTV_manuscript_desktop_followup_20261211.docx"
TABLE = MANUSCRIPTS / "tool_task_comparison_zh_20261211.docx"
FIGURE = MANUSCRIPTS / "figures/figure_4.jpg"


def plate_bytes(document, shape):
    embed = shape._inline.xpath(".//a:blip")[0].get(qn("r:embed"))
    return document.part.related_parts[embed].blob


def retained_paragraphs(document):
    edited = ("The technical pilot covered", "For the common T4 edit",
              "Several other routes reached", "TreeViewer's custom plotting modules", "The iTOL anonymous export",
              "The task matrix is most informative", "The cross-tool results depend",
              "The bird-order and tracing trials", "The bird-order tests show",
              "b Evidence from the T1", "b T1 covers")
    return [paragraph._p.xml for paragraph in document.paragraphs
            if not paragraph.text.startswith(edited)
            and not paragraph._p.xpath('.//wp:docPr[starts-with(@descr, "Figure 4.")]')]


def check_figure():
    with Image.open(WORK / "baseline/figure_4.jpg") as original, Image.open(FIGURE) as final:
        assert final.size == original.size == (2125, 1582) and final.info["dpi"] == (300, 300)
        change = ImageChops.difference(original, final).getbbox()
    assert change and change[0] >= 1100 and change[3] <= 750, change
    reference = json.loads((ROOT / "logs/figure_4/20261210-225210/panel-data.json").read_text(encoding="utf-8"))
    evidence = json.loads((LOGS / "panel-data.json").read_text(encoding="utf-8"))
    for key in ("replay", "c5_identical_pairs", "performance", "cache_counts"):
        assert reference[key] == evidence[key], key
    figtree, treeviewer = evidence["task_matrix"][2:4]
    assert (figtree["label"], figtree["status"][3], figtree["markers"][3]) == ("FigTree", "P", "†")
    assert (treeviewer["label"], treeviewer["status"], treeviewer["markers"][3]) == (
        "TreeViewer", ["V*", "V*", "P", "P"], "‡")
    svg = FIGURE.with_suffix(".svg").read_text(encoding="utf-8")
    assert all(label in svg for label in ("P†", "P‡", "V*", "Selected-subtree export", "<text"))
    return change


def check_word():
    original, revised = Document(BASE), Document(WORD)
    assert retained_paragraphs(original) == retained_paragraphs(revised)
    assert len(original.inline_shapes) == len(revised.inline_shapes) == 4
    for previous, final in zip(list(original.inline_shapes)[:3], list(revised.inline_shapes)[:3], strict=True):
        assert plate_bytes(original, previous) == plate_bytes(revised, final)
    assert plate_bytes(revised, revised.inline_shapes[-1]) == FIGURE.read_bytes()
    references = [p for p in revised.paragraphs if p.text.startswith(("The technical pilot covered", "For the common T4 edit",
                                                                      "TreeViewer's custom plotting modules", "The bird-order tests show"))]
    assert len(references) == 4 and all(p.hyperlinks for p in references)
    for paragraph in references:
        for link in paragraph.hyperlinks:
            if link.url.startswith(("../", "methods_", "figures/")):
                assert (MANUSCRIPTS / link.address.split("#", 1)[0]).is_file(), link.address
    comparison = Document(TABLE)
    table, = comparison.tables
    assert len(table.rows) == 10 and len(table.columns) == 5
    assert "Selected Subtree" in table.cell(3, 4).text and "21.8" in table.cell(3, 4).text
    assert "171" in table.cell(4, 1).text and "原生 Text element" in table.cell(4, 2).text
    links = {link.address for paragraph in comparison.paragraphs for link in paragraph.hyperlinks}
    assert {
        "../logs/tool_tasks/20261211-desktop-followup/bird-validation.tsv",
        "../logs/tool_tasks/20261211-desktop-followup/treeviewer/cyp57-reopened.svg",
        "../logs/tool_tasks/20261211-desktop-followup/review.md",
    } <= links


def main():
    figure_change = check_figure()
    check_word()
    pdf = WORK / "word/preview.pdf"
    pages = proof_pages(pdf, pdf.parent)
    with fitz.open(ROOT / "temp/manuscript_data_code_availability/20261211/word-preview.pdf") as original:
        previous = {sha256(page.get_pixmap().samples).digest() for page in original}
    with fitz.open(pdf) as current:
        changed = [page.number + 1 for page in current if sha256(page.get_pixmap().samples).digest() not in previous]
    with fitz.open(WORK / "table/preview.pdf") as comparison:
        for page in comparison:
            assert page.get_text().strip()
            page.get_pixmap(dpi=120, alpha=False).save(WORK / f"table/page-{page.number + 1:02d}.png")
        table_pages = len(comparison)
        assert table_pages == 2
    print(json.dumps({"figure_jpg_change_region_px": figure_change, "word_pages": len(pages),
                      "word_changed_pages": changed, "table_pages": table_pages}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

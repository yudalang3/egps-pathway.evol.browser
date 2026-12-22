"""Synchronize checked manuscript text and legends and verify the Word deliverables."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

import fitz
from docx import Document
from docx.oxml.ns import qn
from PIL import Image

from build_methods_results_manuscript import MANUSCRIPTS, add_runs
from check_desktop_followup_manuscript import plate_bytes
from check_methods_results_manuscript import check_evidence, proof_pages
from render_figure_4 import tool_cells


ROOT = MANUSCRIPTS.parent
BASE = MANUSCRIPTS / "history" / "MTV_manuscript_desktop_followup_20261211.docx"
WORD = MANUSCRIPTS / "history" / "MTV_manuscript_presubmission_checked_20261211.docx"
TABLE = MANUSCRIPTS / "tool_task_comparison_zh_20261211.docx"
PLAN = MANUSCRIPTS / "methods_evidence_plan_zh.md"
WORK = ROOT / "temp/manuscript_presubmission/20261211"
LOGS = ROOT / "logs/manuscript_presubmission/20261211"
LINK = re.compile(r"\]\(([^)]+)\)")


def read(path):
    return path.read_text(encoding="utf-8").strip()


def position(paragraphs, title, style="MTV Draft Section"):
    index, = (index for index, paragraph in enumerate(paragraphs)
              if paragraph.text == title and paragraph.style.name == style)
    return index


def content_blocks(draft):
    return draft.split("\n\n")


def sync(document):
    paragraphs = document.paragraphs
    source = read(MANUSCRIPTS / "methods_results_draft_en.md")
    methods_and_results = source.split("\n## Figure files and legends", 1)[0].strip()
    discussion = read(MANUSCRIPTS / "discussion_conclusion_draft_en.md")
    sections = [
        (position(paragraphs, "Methods"), position(paragraphs, "Discussion"), methods_and_results),
        (position(paragraphs, "Discussion"), position(paragraphs, "Data Availability"), discussion),
    ]
    for number in range(1, 5):
        source = read(MANUSCRIPTS / "figures" / f"figure_{number}_caption.md")
        caption = source.split("\n## Source data", 1)[0].strip()
        heading = caption.splitlines()[0][2:]
        start = position(paragraphs, heading, "MTV Draft Subsection")
        end = start + len(content_blocks(caption))
        assert paragraphs[end].text == "Figure and source records"
        sections.append((start, end, caption))

    changed = []
    scratch = Document()
    for start, end, section in sections:
        for index, (paragraph, block) in enumerate(
                zip(paragraphs[start:end], content_blocks(section), strict=True), start):
            if block.startswith("#"):
                assert paragraph.text == block.lstrip("# ")
                continue
            generated = scratch.add_paragraph()
            add_runs(generated, block)
            if paragraph.text != generated.text or [link.url for link in paragraph.hyperlinks] != [
                    link.url for link in generated.hyperlinks]:
                changed.append(index)
                paragraph.clear()
                add_runs(paragraph, block)
    return changed


def check_links(document, directory):
    anchors = {element.get(qn("w:name")) for element in document.element.xpath(".//w:bookmarkStart")}
    checked = []
    for element in document.element.xpath(".//w:hyperlink"):
        if anchor := element.get(qn("w:anchor")):
            assert anchor in anchors, anchor
            continue
        relation = document.part.rels[element.get(qn("r:id"))]
        target = relation.target_ref
        if not target.startswith(("https://", "http://", "mailto:")):
            assert (directory / target.split("#", 1)[0]).is_file(), target
            checked.append(target)
    return len(checked)


def check_source_links():
    paths = [*MANUSCRIPTS.glob("*_draft_en.md"), *MANUSCRIPTS.glob("figures/figure_*_caption.md")]
    checked = {}
    for path in paths:
        links = set(LINK.findall(read(path)))
        local = {target for target in links if not target.startswith(("https://", "http://", "#"))}
        for target in local:
            assert (path.parent / target.split("#", 1)[0]).is_file(), (path, target)
        checked[str(path.relative_to(ROOT))] = len(local)
    return checked


def inspect_documents():
    original, manuscript, comparison = Document(BASE), Document(WORD), Document(TABLE)
    assert not sync(manuscript), "Word text or legends differ from Markdown"
    assert len(original.paragraphs) == len(manuscript.paragraphs)
    assert all(before._p.xml == after._p.xml for before, after in
               zip(original.paragraphs[:24], manuscript.paragraphs[:24], strict=True))
    for key in ("MTV Draft Body", "MTV Draft Legend", "MTV Draft Reference"):
        style = manuscript.styles[key]
        assert style.font.name == "Times New Roman"
        assert style.element.rPr.rFonts.get(qn("w:eastAsia")) == "SimSun"
        assert style.paragraph_format.line_spacing == 1.5

    plates = []
    for number, (old, new) in enumerate(zip(original.inline_shapes, manuscript.inline_shapes, strict=True), 1):
        figure = MANUSCRIPTS / "figures" / f"figure_{number}.jpg"
        picture = plate_bytes(manuscript, new)
        assert picture == plate_bytes(original, old) == figure.read_bytes()
        with Image.open(figure) as image:
            assert image.info["dpi"] == (300, 300)
            dimensions = image.size
        svg = figure.with_suffix(".svg")
        assert "<svg " in read(svg)
        plates.append({"figure": number, "jpg_sha256": sha256(picture).hexdigest(),
                       "svg_sha256": sha256(svg.read_bytes()).hexdigest(), "jpg_size_px": dimensions})
    assert len(plates) == 4

    table, = comparison.tables
    matrix_section = read(PLAN).split("### 4.2 四个固定目标任务", 1)[1].split("### 4.3", 1)[0]
    matrix_rows = [line.strip("|").split("|") for line in matrix_section.splitlines() if line.startswith("|")]
    del matrix_rows[1]
    assert len(matrix_rows) == len(table.rows) == 10 and len(table.columns) == 5
    for row, cells in zip(matrix_rows, table.rows, strict=True):
        assert [cell.strip().replace("**", "").replace("`", "") for cell in row] == [
            cell.text for cell in cells.cells]
    plotted = json.loads(read(ROOT / "logs/manuscript_desktop_followup/20261211/panel-data.json"))
    keys = ("label", "status", "markers")
    for current, archived in zip(tool_cells(), plotted["task_matrix"], strict=True):
        assert [current[key] for key in keys] == [archived[key] for key in keys]
    return {"figures": plates, "matrix_cells": 45, "manuscript_local_links": check_links(manuscript, MANUSCRIPTS),
            "table_local_links": check_links(comparison, TABLE.parent), "markdown_local_links": check_source_links()}


def inspect_proofs():
    word_proof = WORK / "word/preview.pdf"
    table_proof = WORK / "table/preview.pdf"
    pages = proof_pages(word_proof, word_proof.parent)
    with fitz.open(ROOT / "temp/manuscript_desktop_followup/20261211/word/preview.pdf") as original:
        previous = {sha256(page.get_pixmap().samples).digest() for page in original}
    with fitz.open(word_proof) as current:
        changed = [page.number + 1 for page in current if sha256(page.get_pixmap().samples).digest() not in previous]
    with fitz.open(table_proof) as comparison:
        for page in comparison:
            assert page.get_text().strip() and "\ufffd" not in page.get_text()
            page.get_pixmap(dpi=135, alpha=False).save(WORK / f"table/page-{page.number + 1:02d}.png")
        table_pages = len(comparison)
    return {"word_pages": pages, "changed_word_pages": changed, "table_pages": table_pages}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("build", "verify", "proof"))
    stage = parser.parse_args().stage
    LOGS.mkdir(parents=True, exist_ok=True)
    if stage == "build":
        document = Document(BASE)
        changed = sync(document)
        document.save(WORD)
        result = {"changed_paragraph_indices": changed}
    elif stage == "verify":
        result = {"comparison": inspect_documents(), "raw_checks": check_evidence()}
    else:
        result = inspect_proofs()
    (LOGS / f"{stage}.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

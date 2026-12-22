"""Check source links, retained Word content, and the rendered manuscript."""

import argparse
import csv
import json
import re
from hashlib import sha256
from pathlib import Path

import fitz
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

from build_methods_results_manuscript import MANUSCRIPTS
from check_abstract_introduction_manuscript import image_bytes
from check_methods_results_manuscript import proof_pages


def check_sources(review):
    project = MANUSCRIPTS.parent
    for target in re.findall(r"\]\((\.\.[^)]+)\)", review.read_text(encoding="utf-8")):
        assert (review.parent / target.split("#")[0]).is_file(), target
    provenance = json.loads((project / "logs/case_study_provenance.json").read_text(encoding="utf-8"))
    assert provenance["n_genes"] == 57 and len(provenance["sources"]["gtex"]["tissues"]) == 8
    assert len(provenance["outputs"]) == 6
    for output in provenance["outputs"].values():
        path = project / output["path"]
        assert sha256(path.read_bytes()).hexdigest() == output["sha256"], path
    with (project / provenance["outputs"]["human_cyp57_categorical.tsv"]["path"]).open(encoding="utf-8", newline="") as table:
        assert len({row["uniprot_acc"] for row in csv.DictReader(table, delimiter="\t")}) == 57
    with (project / "logs/layout_geometry/20261210-170145-275/fixed-with-rates.tsv").open(encoding="utf-8", newline="") as table:
        assert sum(1 for _ in csv.DictReader(table, delimiter="\t")) == 63


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("base", "draft", "base_pdf", "pdf", "logs"):
        parser.add_argument(argument, type=Path)
    args = parser.parse_args()
    source = (MANUSCRIPTS / "data_code_availability_draft_en.md").read_text(encoding="utf-8")
    original = Document(args.base)
    document = Document(args.draft)
    headings = [paragraph.text for paragraph in document.paragraphs]
    start, code, end = (headings.index(text) for text in ("Data Availability", "Code Availability", "References"))
    assert headings.index("Conclusion") < start < code < end < headings.index("Figure legends")
    reference_prefixes = ("GTEx Project.", "Paradis E, Schliep K.", "UniProt Consortium.")
    added_citations = [paragraph for paragraph in document.paragraphs[end + 1:headings.index("Figure legends")]
                       if paragraph.text.startswith(reference_prefixes)]
    assert len(added_citations) == 3
    added = document.paragraphs[start:end] + added_citations
    added_elements = {paragraph._p for paragraph in added}
    preserved = [paragraph for paragraph in document.paragraphs if paragraph._p not in added_elements]
    assert len(preserved) == len(original.paragraphs)
    assert all(before._p.xml == after._p.xml for before, after in zip(original.paragraphs, preserved, strict=True))
    assert image_bytes(args.base) == image_bytes(args.draft) and len(document.inline_shapes) == 4
    targets = re.findall(r"\]\((https://[^)]+)\)", source)
    saved_links = [document.part.rels[link.get(qn("r:id"))].target_ref
                   for paragraph in added for link in paragraph._p.xpath(".//w:hyperlink")]
    assert saved_links == targets
    for paragraph in added:
        style = paragraph.style
        assert style.font.name == "Times New Roman"
        assert style.element.rPr.rFonts.get(qn("w:eastAsia")) == "SimSun"
        assert style.paragraph_format.line_spacing == 1.5
        if style.name == "MTV Draft Body":
            assert style.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY

    check_sources(args.logs / "review.md")
    proof = proof_pages(args.pdf, args.pdf.parent)
    with fitz.open(args.base_pdf) as baseline, fitz.open(args.pdf) as rendered:
        original_pages = {sha256(page.get_pixmap().samples).digest() for page in baseline}
        changed_pages = [page.number + 1 for page in rendered
                         if sha256(page.get_pixmap().samples).digest() not in original_pages]
        links = {link.get("uri", "") for page in rendered for link in page.get_links()}
        assert set(targets) <= links, set(targets) - links
        unchanged_pages = len(rendered) - len(changed_pages)
        assert unchanged_pages >= len(baseline) - 1

    outcome = {
        "citations_added": len(added_citations), "links_in_added_text_and_references": len(targets),
        "local_cyp57_sha256_matches": 6, "layout_scenarios_checked": 63,
        "preserved_paragraphs": len(preserved), "preserved_figures": len(document.inline_shapes),
        "pixel_identical_pages": unchanged_pages, "pages_for_visual_review": changed_pages,
        "proof": proof,
    }
    (args.logs / "checks.json").write_text(json.dumps(outcome, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(proof)} pages, {unchanged_pages} pixel-identical, inspect pages {changed_pages}; {len(targets)} Word/PDF links")


if __name__ == "__main__":
    main()

"""Verify the added sections, retained manuscript, and rendered pages."""

import argparse
import json
import re
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

from build_methods_results_manuscript import MANUSCRIPTS
from check_abstract_introduction_manuscript import image_bytes, word_count
from check_methods_results_manuscript import check_evidence, proof_pages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("base", "draft", "pdf", "logs"):
        parser.add_argument(argument, type=Path)
    args = parser.parse_args()
    original = Document(args.base)
    document = Document(args.draft)
    headings = [paragraph.text for paragraph in document.paragraphs]
    intro_end = headings.index("Discussion")
    references_start = headings.index("References")
    assert headings.index("Results") < intro_end < headings.index("Conclusion") < references_start
    preserved = document.paragraphs[:intro_end] + document.paragraphs[references_start:]
    assert len(preserved) == len(original.paragraphs)
    assert all(before._p.xml == after._p.xml
               for before, after in zip(original.paragraphs, preserved, strict=True))
    assert image_bytes(args.base) == image_bytes(args.draft) and len(document.inline_shapes) == 4

    text = (MANUSCRIPTS / "discussion_conclusion_draft_en.md").read_text(encoding="utf-8")
    citation_pattern = r"([A-Z][\w-]+)(?: et al\.| and [A-Z][\w-]+) (20\d{2})"
    cited = set(re.findall(citation_pattern, text))
    bibliography = document.paragraphs[references_start + 1:headings.index("Figure legends")]
    available = {re.match(r"([^ ]+) .*?\b(20\d{2})\.", p.text).groups() for p in bibliography}
    assert len(cited) == 6 and cited <= available
    added = document.paragraphs[intro_end:references_start]
    targets = re.findall(r"\]\(([^)]+)\)", text)
    saved_links = [document.part.rels[link.get(qn("r:id"))].target_ref
                   for paragraph in added for link in paragraph._p.xpath(".//w:hyperlink")
                   if link.get(qn("r:id"))]
    assert saved_links == targets
    for target in targets:
        assert (MANUSCRIPTS / target.split("#")[0]).is_file(), target
    for paragraph in added:
        assert paragraph.style.font.name == "Times New Roman"
        assert paragraph.style.element.rPr.rFonts.get(qn("w:eastAsia")) == "SimSun"
        assert paragraph.style.paragraph_format.line_spacing == 1.5
        if paragraph.style.name == "MTV Draft Body":
            assert paragraph._p.xpath(".//w:hyperlink"), paragraph.text

    discussion, conclusion = text.split("\n# Conclusion\n", 1)
    counts = {key: word_count(re.sub(r"\[[^\]]+\]\([^)]+\)", "", value))
              for key, value in (("discussion", discussion), ("conclusion", conclusion))}
    proof = proof_pages(args.pdf, args.pdf.parent)
    outcome = {
        "words_excluding_links": counts, "references_reused": len(cited), "evidence_links": len(targets),
        "preserved_body_references_and_figures": True,
        "evidence_checks": check_evidence(), "proof": proof,
    }
    (args.logs / "checks.json").write_text(json.dumps(outcome, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(cited)} matched literature references, {len(targets)} evidence links, {len(proof)} rendered pages")


if __name__ == "__main__":
    main()

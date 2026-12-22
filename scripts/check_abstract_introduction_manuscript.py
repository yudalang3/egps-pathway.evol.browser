"""Check the front matter, reference list and preserved body in the Word draft."""

import argparse
import json
import re
from pathlib import Path
from zipfile import ZipFile

from docx import Document
from docx.oxml.ns import qn

from build_abstract_introduction_manuscript import read_sections
from check_methods_results_manuscript import check_evidence, proof_pages
from render_figure_4 import read_json, read_tsv


def image_bytes(path):
    with ZipFile(path) as docx:
        return {item: docx.read(item) for item in docx.namelist() if item.startswith("word/media/")}


def word_count(text):
    return len(re.findall(r"\b\w+(?:[-–.,]\w+)*\b", text))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("draft", type=Path)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("logs", type=Path)
    args = parser.parse_args()
    source = read_sections()
    original = Document(args.base)
    document = Document(args.draft)
    before = [p.text for p in original.paragraphs]
    after = [p.text for p in document.paragraphs]
    assert before[:15] == after[:15] and "XXX In this research" not in after
    assert after.count("Abstract") == after.count("Introduction") == after.count("References") == 1
    assert after[after.index("Abstract") + 1] == source["Abstract"][0]
    assert after.index("Abstract") < after.index("Introduction") < after.index("Methods")
    assert after.index("Results") < after.index("References") < after.index("Figure legends")
    for old, new in [
        (original.paragraphs[before.index("Methods"):before.index("Figure legends")],
         document.paragraphs[after.index("Methods"):after.index("References")]),
        (original.paragraphs[before.index("Figure legends"):],
         document.paragraphs[after.index("Figure legends"):]),
    ]:
        assert len(old) == len(new)
        assert all(a._p.xml == b._p.xml for a, b in zip(old, new, strict=True))
    assert image_bytes(args.base) == image_bytes(args.draft) and len(document.inline_shapes) == 4

    references = source["References"]
    names = {re.match(r"([^ ]+) .*?\b(20\d{2})\.", row).groups() for row in references}
    intro = " ".join(source["Introduction"])
    cited = set(re.findall(r"([A-Z][\w-]+)(?: et al\.| and [A-Z][\w-]+) (20\d{2})", intro))
    assert names == cited and len(names) == len(references) == 8, (names, cited)
    dois = set(re.findall(r"\]\((https://doi\.org/[^)]+)\)", "\n".join(references)))
    assert len(dois) == 8
    doi_links = [document.part.rels[link.get(qn("r:id"))].target_ref
                 for p in document.paragraphs[after.index("References"):after.index("Figure legends")]
                 for link in p._p.xpath(".//w:hyperlink")]
    assert len(doi_links) == 8 and set(doi_links) == dois
    for paragraph in document.paragraphs[after.index("Introduction") + 1:after.index("Methods")]:
        assert paragraph.style.font.name == "Times New Roman"
        assert paragraph.style.paragraph_format.line_spacing == 1.5

    abstract_words = word_count(source["Abstract"][0])
    assert abstract_words <= 250 and "doi:" not in source["Abstract"][0]
    evidence = check_evidence()
    runs = read_tsv(Path("logs/c6_performance/20261210-220850-500/timing-summary-ms.tsv"))
    hover = next(row for row in runs if row["leaves"] == "5000" and row["phase"] == "hover_to_paint")
    assert hover["runs"] == "5" and round(float(hover["median"]), 2) == 3.38
    anchors = {row["variant"]: row for row in read_tsv(Path("logs/tool_tasks/20261210-194151/yy-anchors.tsv"))}
    for variant in ("circle", "portrait"):
        row = anchors[variant]
        assert row["retained"] == "1"
        assert min(float(row["arrow_anchor_error_px"]), float(row["curve_anchor_error_px"])) > 1
    assert read_json(Path("logs/figure_3/20261211/pixel-check.json"))["changed_pixels"] == 0
    output = {
        "abstract_words": abstract_words, "introduction_words": word_count(intro),
        "references": sorted(dois), "previous_methods_results_figures_preserved": True,
        "footprint_and_replay_checks": evidence, "hover_median_5000_ms": round(float(hover["median"]), 2),
        "proof": proof_pages(args.pdf, args.pdf.parent),
    }
    (args.logs / "checks.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{abstract_words} abstract words, {len(dois)} DOI links, {len(output['proof'])} Word-rendered pages")


if __name__ == "__main__":
    main()

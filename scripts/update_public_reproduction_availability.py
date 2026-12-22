"""Compare local figure evidence with public Git blobs and refresh Word availability."""

import argparse
from collections import Counter
import csv
from hashlib import sha1, sha256
import json
from math import log2
from pathlib import Path
import re

import fitz
from docx import Document

from build_methods_results_manuscript import MANUSCRIPTS, add_runs
from check_methods_results_manuscript import proof_pages
from check_desktop_followup_manuscript import plate_bytes


ROOT = MANUSCRIPTS.parent
WORK = ROOT / "temp/public_reproduction_audit/20261211"
LOGS = ROOT / "logs/public_reproduction_audit/20261211"
BASE = MANUSCRIPTS / "history" / "MTV_manuscript_presubmission_checked_20261211.docx"
WORD = MANUSCRIPTS / "MTV_manuscript_public_sources_checked_20261211.docx"
SOURCE = MANUSCRIPTS / "data_code_availability_draft_en.md"
REPO = "https://github.com/yudalang3/egps-pathway.evol.browser"
BASELINE = "4da4b88b9290482c8c179df92423baea033934d2"
LINKS = re.compile(r"\]\(([^)]+)\)")
CYP = "data/case_study/human_cyp57"
EXAMPLES = "src/module/evolview/moderntreeviewer/examples"
ADDITIONAL = {
    1: ["scripts/test_yytree_free_shapes_replay.R", "scripts/replay_current_yytree_c1.ps1",
        "scripts/render_figure_1.py", "scripts/render_figure_1_workflow.py", "scripts/parse_figure_1_workflow.cjs",
        "scripts/CaptureFigure1Trace.java", "scripts/check_figure_1_trace.R",
        "scripts/measure_view_edit.ps1", "scripts/measure_view_edit.R", "scripts/MeasureViewEdit.java",
        "logs/figure_1/20261211/panel-data.json", "logs/unicode_transport/20261211/review.md"],
    2: [f"{EXAMPLES}/{name}" for name in ("04-bird-orders.nwk", "05-hiv-sequences.nwk", "SOURCES.txt")] + [
        f"{CYP}/human_cyp57_bionj.nwk", "scripts/measure_layout_geometry.ps1",
        "scripts/measure_layout_geometry.R", "scripts/MeasureLayoutGeometry.java",
        "logs/layout_geometry/20261210-170145-275/manifest.json"],
    3: [f"{CYP}/human_cyp57_{name}.fasta" for name in ("proteins", "aligned")] + [
        "scripts/prepare_case_study_data.py", "scripts/build_human_cyp57_tree.py", "scripts/prepare_figure_3.R",
        "scripts/CaptureFigure3.java", "scripts/render_figure_3.py", "scripts/render_case_study_preview.R",
        "logs/figure_3/20261211/inputs.json"],
    4: ["scripts/measure_yytree_performance.ps1", "scripts/measure_yytree_performance.R",
        "scripts/MeasureYyTreePerformance.java", "scripts/compare_tool_tasks.ps1", "scripts/compare_tool_tasks.R",
        "scripts/compare_ggtree_task.R", "scripts/compare_figtree_task.ps1", "scripts/compare_treeviewer_task.ps1",
        "scripts/replay_treeviewer_followup.ps1", "scripts/compare_itol_heatmap.py", "scripts/compare_heat_tree_task.mjs",
        "scripts/ProbeFigTreeBirdEditing.java", "scripts/TreeViewerCyp57Tracks.cs",
        "scripts/TreeViewerCyp57Marks.cs", "scripts/TreeViewerRestoreBird.cs", "scripts/TreeViewerBirdReferenceImage.cs",
        "logs/tool_tasks/20261210-194151/manifest.json", "logs/c6_performance/20261210-220850-500/manifest.json",
        "logs/c6_performance/20261211-140454-556/manifest.json", "logs/figure_reproduction/20261211/review.md"],
    "runtime": ["rPackage/DESCRIPTION", "rPackage/README.md", "scripts/build_yytree_bridge.ps1",
                "rPackage/dist/yytree_0.1.0.tar.gz", "rPackage/dist/yytree_0.1.0.zip",
                "rPackage/inst/java/yytree-bridge.jar", "dependency-egps/egps-base-0.0.1.jar",
                "dependency-egps/egps-shell-0.0.1.jar", "rPackage/java/src/main/java/api/rpython/yytree/YyTreeBridge.java"],
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def file_paths(number):
    caption = MANUSCRIPTS / "figures" / f"figure_{number}_caption.md"
    linked = [caption.parent / target.split("#", 1)[0]
              for target in LINKS.findall(caption.read_text(encoding="utf-8"))
              if not target.startswith(("https://", "http://", "#"))]
    paths = [caption, *linked, *(caption.with_name(f"figure_{number}.{extension}") for extension in ("jpg", "svg"))]
    return {*ADDITIONAL[number], *(path.resolve().relative_to(ROOT).as_posix() for path in paths)}


def git_blob(data):
    return sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def inventory():
    tree = read_json(WORK / "github-tree.json")
    assert not tree["truncated"], "GitHub returned an incomplete file list"
    public_blobs = {entry["path"]: entry["sha"] for entry in tree["tree"] if entry["type"] == "blob"}
    source_groups = {**{number: file_paths(number) for number in range(1, 5)}, "runtime": ADDITIONAL["runtime"]}
    rows = []
    for group, paths in source_groups.items():
        for path in sorted(paths):
            local = ROOT / path
            exists = local.is_file()
            data = local.read_bytes() if exists else None
            public_blob = public_blobs.get(path, "")
            if not exists:
                status = "local_path_missing"
            elif not public_blob:
                status = "local_only_in_checked_sources"
            elif git_blob(data) == public_blob:
                status = "public_exact_bytes"
            elif local.suffix.lower() in {".nwk", ".txt", ".md", ".java", ".ps1", ".r"} and (
                    git_blob(data.replace(b"\r\n", b"\n")) == public_blob):
                status = "public_matches_after_crlf_normalization"
            else:
                status = "public_path_has_different_bytes"
            rows.append({"group": group, "file": path, "status": status,
                         "sha256": sha256(data).hexdigest() if exists else "",
                         "public_git_blob": public_blob,
                         "public_url": f"{REPO}/blob/{BASELINE}/{path}" if public_blob else ""})
    with (LOGS / "figure_files.tsv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return {str(group): dict(Counter(row["status"] for row in rows if row["group"] == group))
            for group in source_groups}


def verify_gtex():
    provenance = read_json(ROOT / "logs/case_study_provenance.json")
    tissues = provenance["sources"]["gtex"]["tissues"]
    cache = read_json(ROOT / "temp/gtex_cyp_cache.json")
    assert len(tissues) == 8 and len(cache) == provenance["n_genes"] == 57
    outputs = provenance["outputs"]
    for output in outputs.values():
        assert sha256((ROOT / output["path"]).read_bytes()).hexdigest() == output["sha256"]
    counts = {}
    for name in ("tpm", "log2tpm"):
        tsv = ROOT / outputs[f"human_cyp57_expression_{name}.tsv"]["path"]
        with tsv.open(encoding="utf-8", newline="") as handle:
            table = csv.DictReader(handle, delimiter="\t")
            assert table.fieldnames == ["gene", *(site["column_label"] for site in tissues)]
            rows = list(table)
        assert len(rows) == 57 and {row["gene"] for row in rows} == set(cache)
        for row in rows:
            for site in tissues:
                median = cache[row["gene"]]["tissues"][site["tissueSiteDetailId"]]
                value = log2(median + 1) if name == "log2tpm" else median
                assert row[site["column_label"]] == f"{value:.4f}"
        counts[name] = len(rows) * len(tissues)
    return counts


def section(document, start, end):
    paragraphs = document.paragraphs
    names = [p.text for p in paragraphs]
    return paragraphs[names.index(start):names.index(end)]


def build():
    draft = Document(WORD)
    statements = SOURCE.read_text(encoding="utf-8").split("\n# Resource citations", 1)[0]
    for name, following in (("Data Availability", "Code Availability"), ("Code Availability", "References")):
        _, *current = section(draft, name, following)
        source = statements.split(f"# {name}\n", 1)[1].split("\n# ", 1)[0]
        replacements = source.strip().split("\n\n")
        for paragraph, block in zip(current, replacements):
            paragraph.clear()
            add_runs(paragraph, block)
        for paragraph in current[len(replacements):]:
            paragraph._element.getparent().remove(paragraph._element)
        if len(replacements) > len(current):
            next_heading, = (p for p in draft.paragraphs if p.text == following)
            for block in replacements[len(current):]:
                add_runs(next_heading.insert_paragraph_before(style="MTV Draft Body"), block)
    draft.save(WORD)


def verify_proof():
    original, revised = Document(BASE), Document(WORD)
    for doc in (original, revised):
        assert len(doc.inline_shapes) == 4
    assert [plate_bytes(original, shape) for shape in original.inline_shapes] == [
        plate_bytes(revised, shape) for shape in revised.inline_shapes]
    def preserved(doc):
        modified = {p._p for p in section(doc, "Data Availability", "References")}
        return [p._p.xml for p in doc.paragraphs if p._p not in modified]
    assert preserved(original) == preserved(revised)
    availability = section(revised, "Data Availability", "References")
    expected = LINKS.findall(SOURCE.read_text(encoding="utf-8").split("\n# Resource citations", 1)[0])
    assert [link.url for p in availability for link in p.hyperlinks] == expected
    pdf = WORK / "preview.pdf"
    pages = proof_pages(pdf, WORK)
    baseline = ROOT / "temp/manuscript_presubmission/20261211/word/preview.pdf"
    with fitz.open(baseline) as old, fitz.open(pdf) as new:
        assert len(old) == len(new)
        changed = [i for i, (a, b) in enumerate(zip(old, new, strict=True), 1)
                   if a.get_pixmap().samples != b.get_pixmap().samples]
        links = {link.get("uri") for page in new for link in page.get_links()}
        assert set(expected) <= links, set(expected) - links
    return {"pages": len(pages), "changed_pages": changed, "public_links_in_availability": len(expected),
            "preserved_figure_plates": 4}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("inventory", "build", "proof"))
    stage = parser.parse_args().stage
    LOGS.mkdir(parents=True, exist_ok=True)
    if stage == "build":
        build()
        return
    result = ({"public_file_check": inventory(), "matched_gtex_cells": verify_gtex()} if stage == "inventory"
              else verify_proof())
    (LOGS / f"{stage}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

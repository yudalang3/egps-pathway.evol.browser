"""Check draft evidence against run records and prepare the Word proof for review."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

import fitz
from docx import Document
from docx.oxml.ns import qn
from PIL import Image, ImageDraw

from build_methods_results_manuscript import MANUSCRIPTS
from render_figure_1 import c5_data
from render_figure_2 import audit_matrix
from render_figure_4 import performance_data, read_json, read_tsv, replay_counts, tool_cells


def check_evidence():
    counts, matches = replay_counts()
    assert counts == {platform: [[18, 18]] * 3 for platform in ("Windows", "WSL2")}
    events, error, replays, dimensions = c5_data()
    assert (len(events), replays, matches, dimensions) == (9, 27, 27, 63)
    assert abs(error - 5.68e-14) < 0.005e-14
    no_snap = [row["snap_off_node_distance_px"] for row in events.values()]
    assert (round(min(no_snap), 2), round(max(no_snap), 2)) == (4.16, 6.70)
    trace = read_tsv(Path("logs/figure_1/20261211/trace.tsv"))[0]
    edited = read_json(Path("logs/figure_1/20261211/trace-newick-check.json"))
    assert round(float(trace["error_px"]), 2) == 0.36
    assert edited["topology_equal"] and edited["tips"] == 4 and edited["unchanged_branches"] == 5
    assert (round(edited["edited_length"], 4), edited["target_length"]) == (2.7979, 2.80)

    geometry, summary = audit_matrix()
    assert [summary[key] for key in ("fixed_scenes", "fixed_overlap_scenes", "fixed_clipped_scenes",
                                     "search_trials", "search_track_clip_trials")] == [63, 23, 0, 1308, 24]
    assert all(row["labels_overlapping"] == 193 for key, row in geometry.items() if key[0] == 193)
    assert {key for key, row in geometry.items() if key[0] < 193 and row["labels_overlapping"]} == {
        (57, "fan180", "wide"), (57, "fan180", "tall")}
    assert all(geometry[57, "fan180", ratio]["labels_overlapping"] == 5 for ratio in ("wide", "tall"))
    assert [geometry[193, layout, "square"]["label_pairs"] for layout in ("arch", "circ", "rect", "fan180")] == [
        192, 193, 383, 383]
    minima = {(23, "rect", "tall"): 112_896, (57, "arch_align", "square"): 278_784,
              (57, "circ_align", "square"): 278_784, (193, "circ", "square"): 1_557_504,
              (193, "arch", "square"): 1_937_664, (193, "arch", "tall"): 2_073_600,
              (193, "circ", "tall"): 2_822_400}
    assert all(geometry[key]["min_area_px2"] == value for key, value in minima.items())

    case = read_json(Path("logs/figure_3/20261211/render-check.json"))["panels"]
    assert len(read_tsv(Path("logs/figure_3/20261211/clades.tsv"))) == 6
    for scene in case.values():
        assert scene["leaves"] == 57 and scene["highlights"] == scene["mrca_markers"] == 5
        assert sum(scene["cells"][key] for key in ("Clan", "Location", "Substrate")) == 171
        assert scene["cells"]["Expression"] == 456
    replay = read_json(Path("logs/figure_3/20261211/pixel-check.json"))
    assert replay["total_pixels"] == 1_660_000 and replay["changed_pixels"] == 0

    tasks = tool_cells()
    assert tasks[0]["status"] == ["V", "V", "V", "P"]
    assert tasks[1]["status"] == ["V", "V*", "V", "—"]
    t4 = read_tsv(Path("logs/tool_tasks/20261210-194151/mtv-validation.tsv"))
    assert len(t4) == 3 and all(row["matched"] == "22" and round(float(row["target_error"]), 6) == 0.007595
                                for row in t4)
    changed = read_tsv(Path("logs/tool_tasks/20261210-212634-followup/yy-exact-cell-changes.tsv"))
    assert len(changed) == 3
    performance, cache = performance_data()
    expected = {"first_prepare_layout": [66.85, 72.83, 110.17],
                "first_cache_ready": [142.78, 356.26, 912.65]}
    for phase, medians in expected.items():
        assert [round(performance[phase][size]["median"], 2) for size in (100, 1000, 5000)] == medians
    at_5000 = {"zoom_immediate_paint": 4.43, "zoom_cache_ready": 316.81, "hover_to_paint": 3.38,
               "heap_after_layout": 45.69, "heap_after_interaction": 92.17, "sampled_peak_working_set": 272.46}
    assert all(round(performance[phase][5000]["median"], 2) == value for phase, value in at_5000.items())
    assert cache == {"stable_frames": 600, "stable_base_redraws": 0, "zoom_updates": 60}
    return {"replay": counts, "navigation_views": len(events), "geometry": summary, "task_routes": len(tasks),
            "performance_cache_counts": cache}


def check_word(path):
    draft = Document(path)
    original = Document(MANUSCRIPTS / "history" / "MTV_manualscripts_20261210.docx")
    assert [p._p.xml for p in original.paragraphs] == [
        p._p.xml for p in draft.paragraphs[:len(original.paragraphs)]]
    assert len(draft.inline_shapes) == 4
    styles = [style for style in draft.styles if style.name.startswith("MTV Draft")]
    for style in styles:
        assert style.font.name == "Times New Roman" and style.paragraph_format.line_spacing == 1.5
        assert style.element.rPr.rFonts.get(qn("w:eastAsia")) == "SimSun"
    anchors = {mark.get(qn("w:name")) for mark in draft.element.xpath(".//w:bookmarkStart")}
    for link in draft.element.xpath(".//w:hyperlink"):
        if anchor := link.get(qn("w:anchor")):
            if anchor.startswith("Draft"):
                assert anchor in anchors, anchor
        else:
            target = draft.part.rels[link.get(qn("r:id"))].target_ref
            if not target.startswith(("http", "mailto:")):
                assert (path.parent / target.split("#")[0]).is_file(), target
    return {"native_images": len(draft.inline_shapes), "new_styles": len(styles), "original_paragraphs_preserved": True}


def proof_pages(pdf_path, work):
    pages = []
    thumbnails = []
    with fitz.open(pdf_path) as pdf:
        for page in pdf:
            body = page.get_text()
            assert body.strip() and "\ufffd" not in body, page.number + 1
            pix = page.get_pixmap(dpi=110, alpha=False)
            image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            image.save(work / f"page-{page.number + 1:02d}.png")
            image.thumbnail((475, 630))
            thumbnails.append(image)
            pages.append({"page": page.number + 1, "first_line": body.splitlines()[0],
                          "images": len(page.get_images()), "text_characters": len(body)})
    assert [page["images"] for page in pages[-4:]] == [1, 1, 1, 1]
    assert [page["first_line"].split(".")[0] for page in pages[-4:]] == [f"Figure {i}" for i in range(1, 5)]
    for start in range(0, len(thumbnails), 4):
        sheet = Image.new("RGB", (975, 1300), "#ECEFF1")
        draw = ImageDraw.Draw(sheet)
        for index, image in enumerate(thumbnails[start:start + 4]):
            x, y = 10 + 485 * (index % 2), 26 + 650 * (index // 2)
            sheet.paste(image, (x, y))
            draw.text((x, y - 16), str(start + index + 1), fill="black")
        sheet.save(work / f"proof-{start // 4 + 1}.jpg", quality=94)
    return pages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("docx", type=Path)
    parser.add_argument("proof", type=Path)
    parser.add_argument("logs", type=Path)
    args = parser.parse_args()
    source = MANUSCRIPTS / "methods_results_draft_en.md"
    draft = source.read_text(encoding="utf-8")
    methods, results = draft.split("\n# Results\n", 1)
    results = results.split("\n## Figure files and legends", 1)[0]
    words = {}
    for key, section in [("methods", methods), ("results", results)]:
        words[key] = len(re.findall(r"\b[\w×]+(?:[.−-][\w]+)*\b",
                                    re.sub(r"\[[^\]]+\]\([^)]+\)", "", section)))
    targets = re.findall(r"\]\(([^)]+)\)", draft)
    for target in set(targets):
        assert (source.parent / target.split("#")[0]).is_file(), target
    outcome = {"evidence": check_evidence(), "links": len(targets), "words_excluding_links": words,
               "word": check_word(args.docx), "proof": proof_pages(args.proof, args.proof.parent)}
    (args.logs / "checks.json").write_text(json.dumps(outcome, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Verified {len(targets)} source links and {len(outcome['proof'])} Word-rendered pages.")


if __name__ == "__main__":
    main()

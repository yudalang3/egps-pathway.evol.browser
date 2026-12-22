"""Stage all assets into manuscripts/ydl_curated_20261215/ so the directory is 100% self-contained.

This one-time staging script:
1. Moves prior drafts (v1/v2/v3 & legacy mapping) into previous_versions/ without deleting anything.
2. Copies and renames all 57 supplementary figures (plus 38 companion SVGs) into supp_figures/S01..S57
   following the new linear citation order of the v4 manuscript.
3. Copies all panel images and quantitative data files needed by Figures 1-6 into source_assets/.
4. Builds a cleanly reorganized MTV_source_data_20261215_v4.zip aligned to Figures 1-6 + Supplement,
   with README.txt and SHA256SUMS.txt.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "manuscripts/ydl_curated_20261215"
PREV_DIR = PKG / "previous_versions"
SUPP_DIR = PKG / "supp_figures"
ASSETS_DIR = PKG / "source_assets"
PANELS_DIR = ASSETS_DIR / "panels"
DATA_DIR = ASSETS_DIR / "data"

LEGACY_GALLERY = ROOT / "manuscripts/workthrough/p_innovation_points/appendix_figures_zh.md"
LEGACY_SD_ZIP = ROOT / "manuscripts/whole_manuscripts_20261214/MTV_source_data_20261214.zip"

LEGACY_PKG_FILES = [
    "MTV_manuscript_main_20261215_v1.docx",
    "MTV_manuscript_main_20261215_v2.md",
    "MTV_manuscript_main_20261215_v2.docx",
    "MTV_manuscript_main_20261215_v3.docx",
    "supplementary_figure_mapping_zh.md",
]

# New linear S01..S57 order -> (legacy 1-based gallery index, clean slug)
NEW_SUPP_SPEC = [
    # Result 1: Architecture & MTV-GUI workspace (S1)
    (1, "mtv_gui_workspace"),
    # Result 2: Interactive R code recovery & VOICE/JSONC reload (S2-S8)
    (48, "bird_multitrack_before_edit"),
    (49, "bird_preview_snap_arrow"),
    (50, "bird_editor_copy_code"),
    (51, "bird_fresh_r_replay"),
    (55, "primates_default_display"),
    (56, "primates_jsonc_restored"),
    (57, "mtv_gui_jsonc_editor"),
    # Result 3: Rich ggplot-style annotations, 9 free_* & hover cards (S9-S11)
    (52, "cyp_mito_nine_free_primitives"),
    (53, "hover_card_CYP11B1_adrenal"),
    (54, "hover_card_CYP46A1_brain"),
    # Result 4: Creative mode in MTV-GUI (S12-S15)
    (44, "creative_mode_node_menu"),
    (45, "creative_mode_four_tip_tracing"),
    (46, "bird_reference_tree_23tips"),
    (47, "bird_restored_newick_annotated"),
    # Result 4: MTV-GUI controls & 22 layouts (S16-S42)
    (2, "ctrl_tree_operation"),
    (3, "ctrl_rectangular_layout"),
    (4, "ctrl_circular_layout"),
    (5, "ctrl_spiral_layout"),
    (6, "ctrl_slant_layout"),
    (7, "ctrl_unrooted_layout"),
    (11, "gui_rect_phylo_left"),
    (12, "gui_rect_phylo_align2tip"),
    (13, "gui_rect_clado_aligned_left"),
    (14, "gui_rect_clado_equal_left"),
    (15, "gui_rect_inner_yaxis"),
    (10, "gui_circular_64_synthetic"),
    (17, "gui_outer_cir_phylo"),
    (18, "gui_outer_cir_phylo_aligned"),
    (19, "gui_outer_cir_clado_aligned"),
    (20, "gui_outer_cir_clado_equal"),
    (21, "gui_inner_cir_clado"),
    (22, "gui_arch_rect_half_circle"),
    (8, "gui_spiral_256_alpha_3turns"),
    (9, "gui_spiral_four_layouts_bird"),
    (16, "gui_slant_cladogram"),
    (23, "gui_unrooted_equal_angle_phylo"),
    (24, "gui_unrooted_equal_angle_clado"),
    (25, "gui_unrooted_equal_daylight_phylo"),
    (26, "gui_unrooted_equal_daylight_clado"),
    (27, "gui_unrooted_nbody_phylo"),
    (28, "gui_unrooted_nbody_clado"),
    # Result 4: MTV-yytree 7 multitrack layouts incl. 4-way slant (S43-S52)
    (29, "yytree_rect"),
    (30, "yytree_rect_align"),
    (31, "yytree_circ"),
    (32, "yytree_circ_align"),
    (33, "yytree_arch"),
    (34, "yytree_arch_align"),
    (35, "yytree_slant_right"),
    (36, "yytree_slant_down"),
    (37, "yytree_slant_left"),
    (38, "yytree_slant_up"),
    # Result 5: Arch layout on human CYP57 & shoulder transitions (S53-S55)
    (39, "cyp57_arch_align_full"),
    (40, "cyp57_arch_shoulder_detail"),
    (41, "cyp57_arch_align_shoulder_detail"),
    # Result 6: Human CYP57 rectangular & circular full views (S56-S57)
    (42, "cyp57_rect_align_full"),
    (43, "cyp57_circ_align_full"),
]

assert len(NEW_SUPP_SPEC) == 57
assert sorted(idx for idx, _ in NEW_SUPP_SPEC) == list(range(1, 58))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_if_exists(src: Path, dst: Path):
    assert src.exists(), f"Required source file missing: {src}"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def extract_from_zip(zf: zipfile.ZipFile, member: str, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(zf.read(member))


def main():
    PREV_DIR.mkdir(parents=True, exist_ok=True)
    SUPP_DIR.mkdir(parents=True, exist_ok=True)
    PANELS_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Archive legacy files without deleting anything
    moved = []
    for fname in LEGACY_PKG_FILES:
        src = PKG / fname
        dst = PREV_DIR / fname
        if src.exists():
            shutil.move(str(src), str(dst))
            moved.append(fname)
    print(f"Archived legacy files into previous_versions/: {moved}")

    # 2. Stage all 57 supplementary figures (+ companion SVGs) in new S01..S57 order
    legacy_paths = [
        (LEGACY_GALLERY.parent / p).resolve()
        for p in re.findall(r"!\[.*?\]\(([^)]+)\)", LEGACY_GALLERY.read_text(encoding="utf-8"))
    ]
    assert len(legacy_paths) == 57

    supp_manifest = []
    svg_count = 0
    for new_num, (old_num, slug) in enumerate(NEW_SUPP_SPEC, start=1):
        src_img = legacy_paths[old_num - 1]
        assert src_img.exists(), f"Missing gallery image #{old_num}: {src_img}"
        ext = src_img.suffix.lower()
        dst_img = SUPP_DIR / f"S{new_num:02d}_{slug}{ext}"
        shutil.copy2(src_img, dst_img)

        svg_rel = None
        src_svg = src_img.with_suffix(".svg")
        if src_svg.exists():
            dst_svg = SUPP_DIR / f"S{new_num:02d}_{slug}.svg"
            shutil.copy2(src_svg, dst_svg)
            svg_rel = str(dst_svg.relative_to(PKG)).replace("\\", "/")
            svg_count += 1

        supp_manifest.append({
            "number": new_num,
            "label": f"Supp. Fig. S{new_num}",
            "slug": slug,
            "image": str(dst_img.relative_to(PKG)).replace("\\", "/"),
            "svg": svg_rel,
            "bytes": dst_img.stat().st_size,
            "sha256": sha256_file(dst_img),
        })
    print(f"Staged 57 supplementary figures ({svg_count} with companion SVGs) in supp_figures/")

    # 3. Stage extra panel images needed for self-contained rendering of Figures 1-6
    panel_sources = {
        "creative_load_btn.png": ROOT / "temp/creative-mode/available.png",
        "trace_before.png": ROOT / "temp/figure_1/20261211/trace-before.png",
        "trace_after.png": ROOT / "temp/figure_1/20261211/trace-after.png",
        "z150_p96_72_snapshot.png": ROOT / "temp/c5_view_edit/20261210-215731-052/z150-p96-72-snapshot.png",
        "z150_p96_72_relative.png": ROOT / "temp/c5_view_edit/20261210-215731-052/z150-p96-72-relative.png",
        "cyp57_replayed.png": ROOT / "temp/figure_3/20261211/replayed.png",
        "figure_6_master.svg": ROOT / "manuscripts/figures/figure_3.svg",
        "figure_6_master.jpg": ROOT / "manuscripts/figures/figure_3.jpg",
    }
    panel_manifest = {}
    for dst_name, src_path in panel_sources.items():
        dst_path = PANELS_DIR / dst_name
        copy_if_exists(src_path, dst_path)
        panel_manifest[dst_name] = {
            "path": str(dst_path.relative_to(PKG)).replace("\\", "/"),
            "bytes": dst_path.stat().st_size,
            "sha256": sha256_file(dst_path),
        }
    print(f"Staged {len(panel_manifest)} extra figure panel assets in source_assets/panels/")

    # 4. Stage all quantitative/verification source data organized by NEW Figure 1-6 + Supplement
    # Direct log files needed by figure rendering + full source data archive
    direct_data = {
        # Figure 1: Architecture & rendering performance
        "Figure1_architecture_performance/timings.tsv": ROOT / "logs/c6_performance/20261210-220850-500/timings.tsv",
        "Figure1_architecture_performance/jvm-memory.tsv": ROOT / "logs/c6_performance/20261210-220850-500/jvm-memory.tsv",
        "Figure1_architecture_performance/working-set-peaks.tsv": ROOT / "logs/c6_performance/20261210-220850-500/working-set-peaks.tsv",
        "Figure1_architecture_performance/timing-summary-ms.tsv": ROOT / "logs/c6_performance/20261210-220850-500/timing-summary-ms.tsv",
        "Figure1_architecture_performance/memory-summary-mib.tsv": ROOT / "logs/c6_performance/20261210-220850-500/memory-summary-mib.tsv",
        # Figure 2: R code recovery, view-invariant snapping & VOICE/JSONC reload
        "Figure2_code_recovery_jsonc/Windows-replay.json": ROOT / "logs/blk040506-windows-native/replay.json",
        "Figure2_code_recovery_jsonc/WSL2-replay.json": ROOT / "logs/yytree-linux-validation.m3k3SR/replay.json",
        "Figure2_code_recovery_jsonc/events.json": ROOT / "logs/c5_view_edit/20261210-215731-052/events.json",
        "Figure2_code_recovery_jsonc/pixel-comparisons.tsv": ROOT / "logs/c5_view_edit/20261210-215731-052/pixel-comparisons.tsv",
        "Figure2_code_recovery_jsonc/export-dimensions.tsv": ROOT / "logs/c5_view_edit/20261210-215731-052/export-dimensions.tsv",
        # Figure 3: ggplot-style annotations, free_*, hover & cross-tool tasks
        "Figure3_annotations_comparison/panel-data.json": ROOT / "logs/manuscript_desktop_followup/20261211/panel-data.json",
        "Figure3_annotations_comparison/inputs.json": ROOT / "logs/figure_3/20261211/inputs.json",
        "Figure3_annotations_comparison/verification.json": ROOT / "logs/tool_tasks/20261211-desktop-followup/verification.json",
        # Figure 4: Creative mode tracing & bird-order restoration
        "Figure4_creative_mode_layouts/trace.tsv": ROOT / "logs/figure_1/20261211/trace.tsv",
        "Figure4_creative_mode_layouts/trace-newick-check.json": ROOT / "logs/figure_1/20261211/trace-newick-check.json",
        # Figure 5: Arch layout 63-scene & 1,308-trial geometric benchmark
        "Figure5_arch_benchmark/manifest.json": ROOT / "logs/layout_geometry/20261210-170145-275/manifest.json",
        "Figure5_arch_benchmark/fixed-with-rates.tsv": ROOT / "logs/layout_geometry/20261210-170145-275/fixed-with-rates.tsv",
        "Figure5_arch_benchmark/minima.tsv": ROOT / "logs/layout_geometry/20261210-170145-275/minima.tsv",
        "Figure5_arch_benchmark/area-search.tsv": ROOT / "logs/layout_geometry/20261210-170145-275/area-search.tsv",
        "Figure5_arch_benchmark/fixed-labels.tsv": ROOT / "logs/layout_geometry/20261210-170145-275/fixed-labels.tsv",
        "Figure5_arch_benchmark/fixed-events.tsv": ROOT / "logs/layout_geometry/20261210-170145-275/fixed-events.tsv",
    }
    for rel_dst, src_path in direct_data.items():
        copy_if_exists(src_path, DATA_DIR / rel_dst)

    # Extract remaining curated source-data records from legacy zip into the new Figure 1-6 hierarchy
    zip_mapping = {
        "Figure1/navigation.json": "Figure2_code_recovery_jsonc/navigation.json",
        "Figure1/r-replay.tsv": "Figure2_code_recovery_jsonc/r-replay.tsv",
        "Supplement/copied_free_shapes.R": "Figure2_code_recovery_jsonc/bird_copied_free_shapes.R",
        "Supplement/editing-check.json": "Figure2_code_recovery_jsonc/bird_editing-check.json",
        "Supplement/replay-check.json": "Figure2_code_recovery_jsonc/bird_replay-check.json",
        "Supplement/settings.json": "Figure2_code_recovery_jsonc/primates_jsonc_settings-check.json",
        "Figure4/tasks/table1.tsv": "Figure3_annotations_comparison/cross_tool_summary.tsv",
        "Figure4/tasks/mtv-validation.tsv": "Figure3_annotations_comparison/mtv-validation.tsv",
        "Figure4/tasks/treeviewer-t4-repeats.tsv": "Figure3_annotations_comparison/treeviewer-t4-repeats.tsv",
        "Figure4/tasks/itol-heatmap-cell-changes.tsv": "Figure3_annotations_comparison/itol-heatmap-cell-changes.tsv",
        "Figure4/tasks/yy-exact-cell-changes.tsv": "Figure3_annotations_comparison/yy-exact-cell-changes.tsv",
        "Figure4/tasks/within-renderer-replay.json": "Figure3_annotations_comparison/within-renderer-replay.json",
        "Figure1/trace-before.nwk": "Figure4_creative_mode_layouts/trace-before.nwk",
        "Figure1/trace-after.nwk": "Figure4_creative_mode_layouts/trace-after.nwk",
        "Figure1/trace-target.nwk": "Figure4_creative_mode_layouts/trace-target.nwk",
        "Figure4/tasks/bird-validation.tsv": "Figure4_creative_mode_layouts/bird-validation.tsv",
        "Figure4/tasks/mtv-reference-validation.tsv": "Figure4_creative_mode_layouts/mtv-reference-validation.tsv",
        "Figure3/clades.tsv": "Figure6_cyp57_case_study/clades.tsv",
        "Figure3/identifiers.tsv": "Figure6_cyp57_case_study/identifiers.tsv",
        "Figure3/input-provenance.json": "Figure6_cyp57_case_study/input-provenance.json",
        "Figure3/editor-code.R": "Figure6_cyp57_case_study/editor-code.R",
        "Figure3/editor-events.json": "Figure6_cyp57_case_study/editor-events.json",
        "Figure3/pixel-check.json": "Figure6_cyp57_case_study/pixel-check.json",
        "Figure3/r-replay.json": "Figure6_cyp57_case_study/r-replay.json",
        "Figure3/render-check.json": "Figure6_cyp57_case_study/render-check.json",
        "Figure4/tasks/yy-anchors.tsv": "Figure6_cyp57_case_study/table2_yy-anchors.tsv",
        "Figure4/tasks/yy-editor-code.R": "Figure6_cyp57_case_study/table2_yy-editor-code.R",
        "Figure4/tasks/ggtree-device-anchors.tsv": "Figure6_cyp57_case_study/table2_ggtree-device-anchors.tsv",
    }
    with zipfile.ZipFile(LEGACY_SD_ZIP, "r") as zf:
        for member, rel_dst in zip_mapping.items():
            extract_from_zip(zf, member, DATA_DIR / rel_dst)

    # Write clean self-contained README.txt and SHA256SUMS.txt inside DATA_DIR, then zip it
    readme_txt = (
        "Modern Tree View (MTV) — Self-Contained Source Data Package (v4)\n"
        "================================================================\n\n"
        "All files in this archive are organized to match the six main figures,\n"
        "two main tables, and 57 supplementary figures (Supp. Figs. S1-S57) of\n"
        "MTV_manuscript_main_20261215_v4.docx:\n\n"
        "- Figure1_architecture_performance/ : Offscreen Windows timing, cache redraw counts, and JVM/process memory logs (100-5,000 tips).\n"
        "- Figure2_code_recovery_jsonc/      : Windows & WSL2 replay audits (18/18), 3x3 view-invariance snapping & byte-identical R replays (27/27), export dimensions (63/63), bird-order round trip, and primate JSONC reload check.\n"
        "- Figure3_annotations_comparison/   : CYP57 heatmap palette/inputs, nine-tool fixed-task verification (T1-T4), and within-renderer replay logs.\n"
        "- Figure4_creative_mode_layouts/    : MTV-GUI Creative mode four-tip tracing geometry/Newick files and 23-tip bird-order branch restoration records.\n"
        "- Figure5_arch_benchmark/           : 63 equal-area scenes and 1,308 area-search trials across 7 layouts, 3 trees, and 3 canvas aspect ratios.\n"
        "- Figure6_cyp57_case_study/         : Human CYP57 clade membership, tip/GTEx identifier alignment, provenance, 1,660,000-pixel R round trip, and Table 2 revision placement errors.\n"
    )
    (DATA_DIR / "README.txt").write_text(readme_txt, encoding="utf-8")

    data_files = sorted(
        p for p in DATA_DIR.rglob("*")
        if p.is_file() and p.name != "SHA256SUMS.txt"
    )
    checksum_lines = []
    data_manifest = {}
    for f in data_files:
        rel = str(f.relative_to(DATA_DIR)).replace("\\", "/")
        digest = sha256_file(f)
        checksum_lines.append(f"{digest}  {rel}")
        data_manifest[rel] = {"bytes": f.stat().st_size, "sha256": digest}
    (DATA_DIR / "SHA256SUMS.txt").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")

    sd_zip_path = PKG / "MTV_source_data_20261215_v4.zip"
    with zipfile.ZipFile(sd_zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as out_zip:
        for f in sorted(p for p in DATA_DIR.rglob("*") if p.is_file()):
            arcname = str(f.relative_to(DATA_DIR)).replace("\\", "/")
            out_zip.write(f, arcname=arcname)
    print(f"Created {sd_zip_path.name}: {len(data_files) + 1} files ({sd_zip_path.stat().st_size:,} bytes)")

    manifest = {
        "package_version": "20261215_v4_self_contained",
        "supplementary_figures_count": len(supp_manifest),
        "supplementary_svgs_count": svg_count,
        "supplementary_figures": supp_manifest,
        "panel_assets": panel_manifest,
        "source_data_zip": sd_zip_path.name,
        "source_data_files_count": len(data_manifest),
        "source_data_files": data_manifest,
    }
    (ASSETS_DIR / "manifest_self_contained.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print("Wrote source_assets/manifest_self_contained.json successfully.")


if __name__ == "__main__":
    main()

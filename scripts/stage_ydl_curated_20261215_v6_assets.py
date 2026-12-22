"""Stage v6 self-contained assets, archive v5 top-level files, and build MTV_source_data_20261215_v6.zip.

1. Moves all 7 v5 top-level files safely into previous_versions/ (zero deletion).
2. Stages v6 visual assets locally inside manuscripts/ydl_curated_20261215/:
   - source_assets/panels/spiral_256_alpha.{png,svg} & spiral_256_beta.{png,svg}
   - source_assets/panels/rich_annotation_example28_run4.{png,svg,pdf}
   - source_assets/panels/run7_snap_mammals_gui.png
   - supp_figures/S34_gui_spiral_256_alpha_beta_3turns.{png,svg} (paired 256-tip Alpha + Beta plate)
3. Stages v6 scene JSONs & Snap-To-Point audit into source_assets/data/Figure3_annotations_comparison/.
4. Rebuilds README.txt, SHA256SUMS.txt, MTV_source_data_20261215_v6.zip, and manifest_self_contained.json.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "manuscripts/ydl_curated_20261215"
PREV_DIR = PKG / "previous_versions"
ASSETS_DIR = PKG / "source_assets"
PANELS_DIR = ASSETS_DIR / "panels"
DATA_DIR = ASSETS_DIR / "data"
SUPP_DIR = PKG / "supp_figures"
V6_TMP = ROOT / "temp/v6_assets"

V5_TOP_FILES = [
    "MTV_manuscript_main_20261215_v5.md",
    "MTV_manuscript_main_20261215_v5.docx",
    "MTV_manuscript_main_20261215_v5.pdf",
    "MTV_manuscript_supplement_20261215_v5.md",
    "MTV_manuscript_supplement_20261215_v5.docx",
    "MTV_manuscript_supplement_20261215_v5.pdf",
    "MTV_source_data_20261215_v5.zip",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_checked(src: Path, dst: Path):
    assert src.exists(), f"Missing required source file: {src}"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def main():
    PREV_DIR.mkdir(parents=True, exist_ok=True)
    PANELS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Move v5 artifacts safely into previous_versions/ (zero deletion!)
    moved = []
    for fname in V5_TOP_FILES:
        src = PKG / fname
        dst = PREV_DIR / fname
        if src.exists():
            shutil.move(str(src), str(dst))
            moved.append(fname)
    print(f"Archived v5 files into previous_versions/: {moved}")

    # 2. Stage new v6 visual panels locally
    panel_copies = [
        (V6_TMP / "spiral_256_alpha.png", PANELS_DIR / "spiral_256_alpha.png"),
        (V6_TMP / "spiral_256_alpha.svg", PANELS_DIR / "spiral_256_alpha.svg"),
        (V6_TMP / "spiral_256_beta.png", PANELS_DIR / "spiral_256_beta.png"),
        (V6_TMP / "spiral_256_beta.svg", PANELS_DIR / "spiral_256_beta.svg"),
        (V6_TMP / "rich_annotation_example28_run4.png", PANELS_DIR / "rich_annotation_example28_run4.png"),
        (V6_TMP / "rich_annotation_example28_run4.svg", PANELS_DIR / "rich_annotation_example28_run4.svg"),
        (V6_TMP / "rich_annotation_example28_run4.pdf", PANELS_DIR / "rich_annotation_example28_run4.pdf"),
        (V6_TMP / "run7_snap_mammals_gui.png", PANELS_DIR / "run7_snap_mammals_gui.png"),
    ]
    for src, dst in panel_copies:
        copy_checked(src, dst)
    print(f"Staged {len(panel_copies)} v6 panel assets into source_assets/panels/.")

    # Move superseded single-alpha S34 into previous_versions/supp_v5/ (zero deletion) & stage paired Alpha+Beta S34
    prev_supp = PREV_DIR / "supp_v5_superseded"
    prev_supp.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "svg"):
        old_s34 = SUPP_DIR / f"S34_gui_spiral_256_alpha_3turns.{ext}"
        if old_s34.exists():
            shutil.move(str(old_s34), str(prev_supp / old_s34.name))
        copy_checked(
            V6_TMP / f"spiral_256_alpha_beta_pair.{ext}",
            SUPP_DIR / f"S34_gui_spiral_256_alpha_beta_3turns.{ext}",
        )
    print("Updated S34 to paired 256-tip Alpha + Beta spiral plate (archived single-Alpha S34 safely).")

    # 3. Stage v6 scene JSONs and audit into Figure3_annotations_comparison/
    f3_data = DATA_DIR / "Figure3_annotations_comparison"
    copy_checked(V6_TMP / "rich_annotation_example28_run4.json", f3_data / "rich_annotation_example28_run4.json")
    copy_checked(V6_TMP / "run7_snap_mammals_audit.json", f3_data / "run7_snap_mammals_audit.json")
    copy_checked(ROOT / "temp/yytree-human-interaction/scene.json", f3_data / "run7_interaction_scene.json")
    print("Staged v6 Figure 3 scene JSONs & Snap-To-Point audit log.")

    # 4. Rebuild README.txt, SHA256SUMS.txt, MTV_source_data_20261215_v6.zip, and manifest_self_contained.json
    readme_txt = (
        "Modern Tree View (MTV) — Self-Contained Source Data Package (v6)\n"
        "================================================================\n\n"
        "All files in this archive are organized to match the six main figures,\n"
        "two main tables, and 57 supplementary figures (Supp. Figs. S1-S57) of\n"
        "MTV_manuscript_main_20261215_v6.docx:\n\n"
        "- Figure1_architecture_performance/ : Offscreen Windows timing, cache redraw counts, and JVM/process memory logs (100-5,000 tips).\n"
        "- Figure2_code_recovery_jsonc/      : Windows & WSL2 replay audits (18/18), 3x3 view-invariance snapping & byte-identical R replays (27/27),\n"
        "                                      export dimensions (63/63), bird-order round trip, and primate JSONC snapshot (primates.jsonc) + check.\n"
        "- Figure3_annotations_comparison/   : Rich ggplot-style '+' showcase scene (example28 + run4), human_test/run7 Snap-To-Point GUI scene &\n"
        "                                      audit log, CYP57 heatmap palette/inputs, nine-tool fixed-task verification (T1-T4), and replay logs.\n"
        "- Figure4_creative_mode_layouts/    : MTV-GUI Creative mode four-tip tracing geometry/Newick files and 23-tip bird-order branch restoration records.\n"
        "- Figure5_arch_benchmark/           : 63 equal-area scenes and 1,308 area-search trials across 7 layouts, 3 trees, and 3 canvas aspect ratios.\n"
        "- Figure6_cyp57_case_study/         : Complete 57-protein human CYP dataset (UniProtKB FASTA, FAMSA alignment, BioNJ Newick tree, 3-track categorical TSV,\n"
        "                                      GTEx v10 raw TPM & log2(TPM+1) matrices matching input-provenance.json SHA256s), 1,660,000-pixel R round trip,\n"
        "                                      and Table 2 revision placement errors.\n"
        "- Benchmark_trees_GPL3/             : Teaching and benchmark Newick trees (including ape::bird.orders and ape::hivtree.newick) isolated in a dedicated\n"
        "                                      directory with upstream attributions and GPL-3 license text (separate from Apache-2.0 software archives).\n"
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

    sd_zip_path = PKG / "MTV_source_data_20261215_v6.zip"
    with zipfile.ZipFile(sd_zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as out_zip:
        for f in sorted(p for p in DATA_DIR.rglob("*") if p.is_file()):
            arcname = str(f.relative_to(DATA_DIR)).replace("\\", "/")
            out_zip.write(f, arcname=arcname)
    print(f"Created {sd_zip_path.name}: {len(data_files) + 1} files ({sd_zip_path.stat().st_size:,} bytes)")

    manifest = json.loads((ASSETS_DIR / "manifest_self_contained.json").read_text(encoding="utf-8"))
    manifest["package_version"] = "20261215_v6_self_contained"
    for _, dst in panel_copies:
        manifest["panel_assets"][dst.name] = {
            "path": str(dst.relative_to(PKG)).replace("\\", "/"),
            "bytes": dst.stat().st_size,
            "sha256": sha256_file(dst),
        }
    manifest["source_data_zip"] = sd_zip_path.name
    manifest["source_data_files_count"] = len(data_manifest)
    manifest["source_data_files"] = data_manifest
    (ASSETS_DIR / "manifest_self_contained.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print("Updated source_assets/manifest_self_contained.json to v6 successfully.")


if __name__ == "__main__":
    main()

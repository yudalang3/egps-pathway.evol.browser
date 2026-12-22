"""Stage v5 self-contained assets, complete biological & tree datasets, and archive v4 files.

1. Moves all v4 top-level files into previous_versions/ without deleting anything.
2. Adds figure_6_master.pdf (pure vector PDF) into source_assets/panels/.
3. Adds all 6 human CYP57 biological dataset files into source_assets/data/Figure6_cyp57_case_study/
   and verifies every SHA256 against input-provenance.json.
4. Adds primates.jsonc and GPL-3-isolated benchmark/teaching trees (with SOURCES.txt & APE-DATA-GPL-3.txt).
5. Repackages MTV_source_data_20261215_v5.zip with updated README.txt and SHA256SUMS.txt.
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

V4_TOP_FILES = [
    "MTV_manuscript_main_20261215_v4.md",
    "MTV_manuscript_main_20261215_v4.docx",
    "MTV_manuscript_main_20261215_v4.pdf",
    "MTV_manuscript_supplement_20261215_v4.md",
    "MTV_manuscript_supplement_20261215_v4.docx",
    "MTV_manuscript_supplement_20261215_v4.pdf",
    "MTV_source_data_20261215_v4.zip",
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

    # 1. Move v4 artifacts safely into previous_versions/ (zero deletion!)
    moved = []
    for fname in V4_TOP_FILES:
        src = PKG / fname
        dst = PREV_DIR / fname
        if src.exists():
            shutil.move(str(src), str(dst))
            moved.append(fname)
    print(f"Archived v4 files into previous_versions/: {moved}")

    # 2. Stage pure vector PDF for Figure 6
    f6_pdf_src = ROOT / "temp/figure_3/20261211/figure_3.pdf"
    f6_pdf_dst = PANELS_DIR / "figure_6_master.pdf"
    copy_checked(f6_pdf_src, f6_pdf_dst)
    print(f"Staged pure vector figure_6_master.pdf ({f6_pdf_dst.stat().st_size:,} bytes)")

    # 3. Stage all 6 human CYP57 biological dataset files & verify SHA256 against input-provenance.json
    cyp_src_dir = ROOT / "data/case_study/human_cyp57"
    cyp_dst_dir = DATA_DIR / "Figure6_cyp57_case_study"
    prov = json.loads((cyp_dst_dir / "input-provenance.json").read_text(encoding="utf-8"))
    expected_hashes: dict[str, str] = prov["sha256"]
    for fname, exp_sha in expected_hashes.items():
        dst = cyp_dst_dir / fname
        copy_checked(cyp_src_dir / fname, dst)
        actual_sha = sha256_file(dst)
        assert actual_sha == exp_sha, f"CYP57 SHA256 mismatch for {fname}: {actual_sha} != {exp_sha}"
    print(f"Staged and SHA256-verified all {len(expected_hashes)} CYP57 biological dataset files.")

    # 4. Stage primates.jsonc and benchmark/teaching trees (with GPL-3 attribution isolation)
    copy_checked(
        ROOT / "manuscripts/workthrough/p_innovation_points/preview/appendix/innovation/primates.jsonc",
        DATA_DIR / "Figure2_code_recovery_jsonc/primates.jsonc",
    )

    ex_dir = ROOT / "src/module/evolview/moderntreeviewer/examples"
    trees_dst = DATA_DIR / "Benchmark_trees_GPL3"
    tree_files = [
        ex_dir / "01-great-apes.nwk",
        ex_dir / "02-primate-support.nwk",
        ex_dir / "04-bird-orders.nwk",
        ex_dir / "05-hiv-sequences.nwk",
        ex_dir / "11-grouped-64.nwk",
        ex_dir / "12-grouped-256.nwk",
        ex_dir / "SOURCES.txt",
        ex_dir / "APE-DATA-GPL-3.txt",
        ROOT / "manuscripts/workthrough/p_innovation_points/preview/appendix/layout_atlas/bird_orders_layout_demo.nwk",
    ]
    for tf in tree_files:
        copy_checked(tf, trees_dst / tf.name)
    print(f"Staged {len(tree_files)} benchmark/teaching tree files with GPL-3 attribution in Benchmark_trees_GPL3/.")

    # 5. Rebuild README.txt, SHA256SUMS.txt, MTV_source_data_20261215_v5.zip, and manifest_self_contained.json
    readme_txt = (
        "Modern Tree View (MTV) — Self-Contained Source Data Package (v5)\n"
        "================================================================\n\n"
        "All files in this archive are organized to match the six main figures,\n"
        "two main tables, and 57 supplementary figures (Supp. Figs. S1-S57) of\n"
        "MTV_manuscript_main_20261215_v5.docx:\n\n"
        "- Figure1_architecture_performance/ : Offscreen Windows timing, cache redraw counts, and JVM/process memory logs (100-5,000 tips).\n"
        "- Figure2_code_recovery_jsonc/      : Windows & WSL2 replay audits (18/18), 3x3 view-invariance snapping & byte-identical R replays (27/27),\n"
        "                                      export dimensions (63/63), bird-order round trip, and primate JSONC snapshot (primates.jsonc) + check.\n"
        "- Figure3_annotations_comparison/   : CYP57 heatmap palette/inputs, nine-tool fixed-task verification (T1-T4), and within-renderer replay logs.\n"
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

    sd_zip_path = PKG / "MTV_source_data_20261215_v5.zip"
    with zipfile.ZipFile(sd_zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as out_zip:
        for f in sorted(p for p in DATA_DIR.rglob("*") if p.is_file()):
            arcname = str(f.relative_to(DATA_DIR)).replace("\\", "/")
            out_zip.write(f, arcname=arcname)
    print(f"Created {sd_zip_path.name}: {len(data_files) + 1} files ({sd_zip_path.stat().st_size:,} bytes)")

    manifest = json.loads((ASSETS_DIR / "manifest_self_contained.json").read_text(encoding="utf-8"))
    manifest["package_version"] = "20261215_v5_self_contained"
    manifest["panel_assets"]["figure_6_master.pdf"] = {
        "path": str(f6_pdf_dst.relative_to(PKG)).replace("\\", "/"),
        "bytes": f6_pdf_dst.stat().st_size,
        "sha256": sha256_file(f6_pdf_dst),
    }
    manifest["source_data_zip"] = sd_zip_path.name
    manifest["source_data_files_count"] = len(data_manifest)
    manifest["source_data_files"] = data_manifest
    (ASSETS_DIR / "manifest_self_contained.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print("Updated source_assets/manifest_self_contained.json to v5 successfully.")


if __name__ == "__main__":
    main()

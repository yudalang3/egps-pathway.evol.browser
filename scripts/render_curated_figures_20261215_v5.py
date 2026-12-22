"""Render publication-ready Figures 1-6 for ydl_curated_20261215 (v5, 100% self-contained).

Upgrades over v4:
- Enforces US English spelling across all figure text ('4 clade colors' in Figure 4b).
- Outputs pure vector PDFs (figure_1..6.pdf, TrueType fonttype=42) alongside 300 DPI JPGs
  and editable-text SVGs so the compiled main PDF embeds infinite-resolution vector figures.
- Reads EXCLUSIVELY from manuscripts/ydl_curated_20261215/ internal folders.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import fitz
import matplotlib.pyplot as plt
from PIL import Image

import render_curated_figures_20261215_v4 as base

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "manuscripts/ydl_curated_20261215"
OUT_DIR = PKG / "figures"
PANELS_DIR = PKG / "source_assets/panels"
LOG_DIR = ROOT / "logs/ydl_curated_20261215"


def save_figure_v5(fig, stem: str):
    svg_path = OUT_DIR / f"{stem}.svg"
    pdf_path = OUT_DIR / f"{stem}.pdf"
    jpg_path = OUT_DIR / f"{stem}.jpg"
    fig.savefig(svg_path, format="svg", transparent=True)
    fig.savefig(pdf_path, format="pdf", facecolor="white", transparent=False)
    fig.savefig(
        jpg_path,
        format="jpeg",
        dpi=300,
        facecolor="white",
        transparent=False,
        pil_kwargs={"quality": 95, "subsampling": 0},
    )
    plt.close(fig)
    return svg_path, pdf_path, jpg_path


def build_figure_6_v5():
    src_svg = PANELS_DIR / "figure_6_master.svg"
    src_pdf = PANELS_DIR / "figure_6_master.pdf"
    src_jpg = PANELS_DIR / "figure_6_master.jpg"
    assert src_svg.exists() and src_pdf.exists() and src_jpg.exists(), "Local figure_6_master assets missing"
    dst_svg = OUT_DIR / "figure_6.svg"
    dst_pdf = OUT_DIR / "figure_6.pdf"
    dst_jpg = OUT_DIR / "figure_6.jpg"
    shutil.copy2(src_svg, dst_svg)
    shutil.copy2(src_jpg, dst_jpg)
    # Strip any internal hyperlink annotations from the vector PDF proof
    with fitz.open(src_pdf) as doc:
        page = doc[0]
        for link in list(page.get_links()):
            page.delete_link(link)
        doc.save(dst_pdf, garbage=4, deflate=True)
    return dst_svg, dst_pdf, dst_jpg


def main():
    # Ensure v4 module uses US spelling in Figure 4b and our v5 triple-format saver
    v4_src = Path(base.__file__).read_text(encoding="utf-8")
    if "4 clade colours" in v4_src:
        Path(base.__file__).write_text(v4_src.replace("4 clade colours", "4 clade colors"), encoding="utf-8")
        import importlib
        importlib.reload(base)

    base.save_figure = save_figure_v5
    base.set_paper_style(font="Arial", base_fontsize=8.0, dpi=300)

    manifest = {}
    for name, fn in (
        ("figure_1", base.build_figure_1),
        ("figure_2", base.build_figure_2),
        ("figure_3", base.build_figure_3),
        ("figure_4", base.build_figure_4),
        ("figure_5", base.build_figure_5),
        ("figure_6", build_figure_6_v5),
    ):
        svg_p, pdf_p, jpg_p = fn()
        with Image.open(jpg_p) as im:
            w, h = im.size
        with fitz.open(pdf_p) as pdoc:
            rect = pdoc[0].rect
            pdf_chars = len(pdoc[0].get_text())
        manifest[name] = {
            "svg": str(svg_p.relative_to(PKG)).replace("\\", "/"),
            "pdf": str(pdf_p.relative_to(PKG)).replace("\\", "/"),
            "jpg": str(jpg_p.relative_to(PKG)).replace("\\", "/"),
            "jpg_px": [w, h],
            "pdf_pt": [round(rect.width, 2), round(rect.height, 2)],
            "pdf_extractable_chars": pdf_chars,
            "svg_bytes": svg_p.stat().st_size,
            "pdf_bytes": pdf_p.stat().st_size,
            "jpg_bytes": jpg_p.stat().st_size,
        }
        print(
            f"Built {name}: {w}x{h} px, PDF={pdf_p.stat().st_size:,} B ({pdf_chars} chars), "
            f"SVG={svg_p.stat().st_size:,} B, JPG={jpg_p.stat().st_size:,} B"
        )
    (LOG_DIR / "figures_v5_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

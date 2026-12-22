"""Render reordered Figure 2 (a -> b -> c -> d) matching Result 2 chronological narrative.

Panel order:
  a (top-left):     MTV-GUI VOICE / JSONC parameter reload (old d; S02-S04)
  b (top-right):    Interactive preview with Snap To Point enabled (old a; S06)
  c (bottom-left):  Free-shape editor & generated R code (old b; S07)
  d (bottom-right): View-invariant snapping & pixel-exact R replay (old c)

Outputs:
  manuscripts/ydl_curated_20261215/figures/figure_2.{jpg,svg,pdf}
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from PIL import Image

BASE = Path(
    r"c:\Users\yudal\Documents\project\eGPS2\jars\egps2_collections\egps-pathway.evol.browser"
    r"\manuscripts\ydl_curated_20261215"
)
FIG_DIR = BASE / "figures"
SUPP_DIR = BASE / "supp_figures"
DATA_DIR = BASE / "source_assets" / "data"
PANELS_DIR = BASE / "source_assets" / "panels"

MM = 1.0 / 25.4
INK = "#16202A"
MUTED = "#4D5E6F"
VEIL = "#D8E1E8"
TEAL = "#1F8A70"
TEAL_DARK = "#125E4C"
TEAL_FILL = "#EAF6F2"


def set_paper_style(font: str = "Arial", base_fontsize: float = 8.0, dpi: int = 300) -> None:
    mpl.rcParams.update({
        "font.family": font,
        "font.size": base_fontsize,
        "axes.titlesize": base_fontsize + 1,
        "axes.labelsize": base_fontsize,
        "xtick.labelsize": base_fontsize - 0.5,
        "ytick.labelsize": base_fontsize - 0.5,
        "legend.fontsize": base_fontsize - 0.5,
        "axes.linewidth": 1.0,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
        "savefig.dpi": dpi,
        "savefig.transparent": False,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
    })


def mm_axes(fig, fig_w: float, fig_h: float, x: float, y: float, w: float, h: float):
    ax = fig.add_axes([x / fig_w, 1.0 - (y + h) / fig_h, w / fig_w, h / fig_h])
    ax.set_xlim(0, w)
    ax.set_ylim(h, 0)
    ax.axis("off")
    return ax


def draw_panel_header(ax, letter: str, title: str, x: float = 0.0, y: float = 2.6, size: float = 8.5) -> None:
    ax.text(x, y, letter, fontsize=size + 1.8, fontweight="bold", va="baseline", ha="left", color=INK)
    ax.text(x + 4.3, y, title, fontsize=size, fontweight="bold", va="baseline", ha="left", color=INK)


def draw_section_divider(fig, fig_w: float, fig_h: float, y_mm: float, x0_mm: float = 4.0, x1_mm: float = 176.0) -> None:
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=10)
    ax.set_xlim(0.0, fig_w)
    ax.set_ylim(fig_h, 0.0)
    ax.axis("off")
    ax.plot([x0_mm, x1_mm], [y_mm, y_mm], color=VEIL, lw=0.75, solid_capstyle="butt")


def paste_contain(ax, img: Image.Image, x: float, y: float, w: float, h: float,
                  frame: bool = True, frame_color: str = VEIL, lw: float = 0.6):
    iw, ih = img.size
    scale = min(w / iw, h / ih)
    dw, dh = iw * scale, ih * scale
    dx = x + (w - dw) / 2.0
    dy = y + (h - dh) / 2.0
    ax.imshow(img, extent=(dx, dx + dw, dy + dh, dy), interpolation="antialiased", zorder=2, aspect="auto")
    if frame:
        ax.add_patch(Rectangle((dx, dy), dw, dh, fill=False, ec=frame_color, lw=lw, zorder=3))
    return dx, dy, dw, dh


def main() -> None:
    set_paper_style()
    f2_data = DATA_DIR / "Figure2_code_recovery_jsonc"
    events = json.loads((f2_data / "events.json").read_text(encoding="utf-8"))
    pairs = {(row["zoom"], tuple(row["offset"])): row for row in events}
    max_snap_err = max(row[k] for row in events for k in ("start_error_px", "end_error_px"))

    fig_w, fig_h = 180.0, 190.0
    fig = plt.figure(figsize=(fig_w * MM, fig_h * MM), dpi=300, facecolor="white")

    # ==========================================================================
    # ROW 1 (y = 4..82 mm): Panel a (left, 78 mm) + Panel b (right, 90 mm)
    # ==========================================================================
    ax_a = mm_axes(fig, fig_w, fig_h, 4.0, 4.0, 78.0, 79.0)
    draw_panel_header(ax_a, "a", "MTV-GUI VOICE / JSONC parameter reload", size=8.2)

    ax_a.text(0.4, 7.6, "Dual-pane Advanced parameters editor (51 synced JSONC keys)",
              fontsize=6.15, fontweight="bold", color=INK)
    ed_img = Image.open(SUPP_DIR / "S04_mtv_gui_jsonc_editor.png").convert("RGB")
    paste_contain(ax_a, ed_img, 0.4, 9.8, 77.2, 29.0, frame=True, frame_color=VEIL, lw=0.6)

    ax_a.plot([0.4, 77.6], [41.8, 41.8], color=VEIL, lw=0.55)
    ax_a.text(0.4, 46.2, "11-tip primate tree: default vs reloaded JSONC snapshot",
              fontsize=6.15, fontweight="bold", color=INK)
    p_def = Image.open(SUPP_DIR / "S02_primates_default_display.png").convert("RGB")
    p_res = Image.open(SUPP_DIR / "S03_primates_jsonc_restored.png").convert("RGB")
    for lx, ttl, im in ((0.4, "Default settings", p_def), (39.8, "Reloaded from JSONC", p_res)):
        ax_a.text(lx + 18.8, 49.8, ttl, ha="center", va="center", fontsize=6.1, color=MUTED)
        paste_contain(ax_a, im, lx, 51.8, 37.6, 18.6, frame=True)

    ax_a.add_patch(FancyBboxPatch((0.4, 72.2), 77.2, 5.8, boxstyle="round,pad=0.18,rounding_size=1.0",
                                  fc=TEAL_FILL, ec=TEAL, lw=0.6))
    ax_a.text(39.0, 75.1,
              "Direct application vs JSONC reload: 0 / 1,343,680 px changed.",
              ha="center", va="center", fontsize=6.1, fontweight="bold", color=TEAL_DARK)

    ax_b = mm_axes(fig, fig_w, fig_h, 86.0, 4.0, 90.0, 79.0)
    draw_panel_header(ax_b, "b", "Interactive preview with Snap To Point enabled", size=8.2)
    prev_img = Image.open(SUPP_DIR / "S06_bird_preview_snap_arrow.png").convert("RGB")
    dx, dy, dw, dh = paste_contain(ax_b, prev_img, 0.4, 6.2, 89.2, 66.2, frame=True)
    ax_b.text(0.4, dy + dh + 3.4,
              "Arrow snaps to Passeriformes tip; status bar tracks all 3 coordinate modes.",
              fontsize=6.2, color=MUTED, va="center")

    # Section divider: clear >= 5.0 mm below Row 1 (82.0) and >= 6.0 mm above Row 2 header (93.0)
    draw_section_divider(fig, fig_w, fig_h, y_mm=87.5)

    # ==========================================================================
    # ROW 2 (y = 93.5..187.0 mm): Panel c (left, 73 mm) + Panel d (right, 96 mm)
    # ==========================================================================
    ax_c = mm_axes(fig, fig_w, fig_h, 4.0, 93.5, 73.0, 93.5)
    draw_panel_header(ax_c, "c", "Free-shape editor & generated R code", size=8.2)
    code_img = Image.open(SUPP_DIR / "S07_bird_editor_copy_code.png").convert("RGB")
    dx_c, dy_c, dw_c, dh_c = paste_contain(ax_c, code_img, 0.4, 8.0, 72.2, 56.0, frame=True)
    box_y = dy_c + dh_c + 4.5
    ax_c.add_patch(FancyBboxPatch((0.4, box_y), 72.2, 13.8, boxstyle="round,pad=0.2,rounding_size=1.2",
                                  fc=TEAL_FILL, ec=TEAL, lw=0.65))
    ax_c.text(2.5, box_y + 4.7, "Fresh R replay of bird demonstration scene:", fontsize=6.65, fontweight="bold", color=TEAL_DARK)
    ax_c.text(2.5, box_y + 9.9, "0 of 1,291,500 RGB pixels differed from edited export.", fontsize=6.45, color=INK)

    ax_d = mm_axes(fig, fig_w, fig_h, 80.5, 93.5, 95.5, 93.5)
    draw_panel_header(ax_d, "d", "View-invariant snapping & pixel-exact R replay", size=8.2)

    ax_d.text(0.5, 8.2, "Snap off · distance to tip (logical px)", fontsize=6.7, fontweight="bold")
    ax_d.text(27.5, 12.7, "Pan offset (viewport px)", fontsize=6.25, color=MUTED, ha="center")
    zooms = (1.0, 1.25, 1.5)
    offsets = ((0, 0), (48, 36), (96, 72))
    col_x = (11.5, 23.0, 34.5)
    cw, ch = 10.8, 5.8
    ax_d.text(0.5, 16.9, "Zoom", fontsize=6.25, fontweight="bold")
    for cx, off in zip(col_x, offsets, strict=True):
        ax_d.text(cx + cw / 2, 16.9, f"({off[0]}, {off[1]})", fontsize=6.1, color=MUTED, ha="center")
    for r_idx, zm in enumerate(zooms):
        ry = 20.0 + r_idx * 6.5
        ax_d.text(0.5, ry + ch / 2, f"{zm:.2f}×", fontsize=6.35, va="center")
        for cx, off in zip(col_x, offsets, strict=True):
            val = pairs[(zm, off)]["snap_off_node_distance_px"]
            t = (val - 3.6) / 3.5
            bg = plt.cm.Blues(0.22 + 0.25 * t)
            ax_d.add_patch(Rectangle((cx, ry), cw, ch, fc=bg, ec="white", lw=0.7))
            ax_d.text(cx + cw / 2, ry + ch / 2, f"{val:.2f}", ha="center", va="center",
                      fontsize=6.5, fontweight="bold", color=INK)

    sx = 48.8
    ax_d.text(sx, 8.2, "Snap on & replay audit", fontsize=6.7, fontweight="bold")
    summary_rows = [
        ("9/9", f"views snapped (≤{max_snap_err:.2e} px)"),
        ("18/18", "Win & WSL2 replay fixtures passed"),
        ("27/27", "R replays byte-identical PNGs"),
        ("63/63", "PNG/SVG/PDF/PPTX size checks"),
    ]
    for i, (num, desc) in enumerate(summary_rows):
        yy = 13.9 + i * 6.8
        ax_d.text(sx, yy, num, fontsize=7.3, fontweight="bold", color=TEAL_DARK, va="center")
        ax_d.text(sx + 10.6, yy, desc, fontsize=5.8, color=INK, va="center")

    ax_d.plot([0.5, 95.0], [43.5, 43.5], color=VEIL, lw=0.55)
    ax_d.text(0.5, 49.4, "Matched crops at 1.50× zoom, offset (96, 72) px (byte-identical PNG pair)",
              fontsize=6.6, fontweight="bold")
    snap_img = Image.open(PANELS_DIR / "z150_p96_72_snapshot.png").convert("RGB").crop((128, 119, 357, 282))
    repl_img = Image.open(PANELS_DIR / "z150_p96_72_relative.png").convert("RGB").crop((128, 119, 357, 282))
    for lx, title, im in ((0.5, "Edited snapshot", snap_img), (48.3, "Fresh R replay", repl_img)):
        ax_d.text(lx + 22.8, 54.4, title, ha="center", va="center", fontsize=6.5, color=MUTED)
        paste_contain(ax_d, im, lx, 56.8, 45.6, 33.5, frame=True, frame_color=VEIL, lw=0.65)

    for ext in ("jpg", "svg", "pdf"):
        out = FIG_DIR / f"figure_2.{ext}"
        kw = {"dpi": 300, "facecolor": "white"}
        if ext == "jpg":
            kw["pil_kwargs"] = {"quality": 95, "subsampling": 0}
        fig.savefig(out, **kw)
        print(f"Saved {out} ({out.stat().st_size:,} bytes)")
    plt.close(fig)


if __name__ == "__main__":
    main()

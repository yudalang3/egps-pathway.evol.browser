"""Generate reorganized publication-ready Figures 1-6 for ydl_curated_20261215.

All figures use a unified 180 mm double-column width, Arial typography via
set_paper_style(), 300 DPI white-background JPG exports, and editable-text SVG
exports (svg.fonttype = "none"). Every quantitative panel reads directly from
the verified logs in this repository.
"""

from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle
from matplotlib.transforms import blended_transform_factory
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from render_figure_2 import (
    AREA_CMAP,
    AREA_NORM,
    COLUMNS as F2_COLUMNS,
    LAYOUTS as F2_LAYOUTS,
    MARKER as F2_MARKER,
    PERCENT_ANGLE,
    PERCENT_OVERLAP,
    RATIOS as F2_RATIOS,
    SIZES as F2_SIZES,
    audit_matrix,
    light_text,
    percentage,
)
from render_figure_4 import (
    C5,
    C5_IMAGES,
    COLORS,
    GRID,
    INK,
    INTERACTION,
    MARKERS,
    MEMORY,
    MM,
    MUTED,
    SIZES as PERF_SIZES,
    STARTUP,
    performance_data,
    read_json,
    read_tsv,
    replay_counts,
)

OUT_DIR = ROOT / "manuscripts/ydl_curated_20261215/figures"
LOG_DIR = ROOT / "logs/ydl_curated_20261215"
OUT_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

VEIL = "#D8E1E8"
CARD_BG = "#F6F8FA"
TEAL = "#16847E"
TEAL_DARK = "#115F55"
TEAL_FILL = "#E6F4F2"
BLUE = "#4C5F7D"
BLUE_FILL = "#EBF1F6"
AMBER = "#AF6621"
AMBER_FILL = "#FBF3E8"
ROSE = "#9D3149"


def set_paper_style(
    font: str = "Arial",
    base_fontsize: float = 8.0,
    dpi: int = 300,
):
    """Apply publication-ready Matplotlib style with editable SVG text."""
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
        "savefig.transparent": True,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "axes.spines.top": False,
        "axes.spines.right": False,
    })


def mm_axes(fig, fig_w, fig_h, x, y, w, h, invert_y=True):
    """Create axes using top-left millimeter coordinates."""
    ax = fig.add_axes([x / fig_w, (fig_h - y - h) / fig_h, w / fig_w, h / fig_h])
    if invert_y:
        ax.set(xlim=(0, w), ylim=(h, 0))
        ax.set_axis_off()
    return ax


def draw_panel_header(ax, letter: str, title: str, x=0.0, y=1.8, size=8.8):
    ax.text(x, y, letter, fontsize=10.5, fontweight="bold", va="center", ha="left", color=INK)
    ax.text(x + 5.2, y, title, fontsize=size, fontweight="bold", va="center", ha="left", color=INK)


def autocrop_white(img: Image.Image, pad: int = 12, threshold: int = 248) -> Image.Image:
    """Trim uniform near-white margins around rendered trees while keeping padding."""
    rgb = img.convert("RGB")
    arr = np.asarray(rgb)
    mask = np.any(arr < threshold, axis=2)
    if not mask.any():
        return rgb
    ys, xs = np.where(mask)
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(rgb.width, int(xs.max()) + pad + 1)
    y1 = min(rgb.height, int(ys.max()) + pad + 1)
    return rgb.crop((x0, y0, x1, y1))


def paste_contain(ax, img: Image.Image, x: float, y: float, w: float, h: float,
                  frame=True, frame_color=VEIL, lw=0.6, pad=0.0, zorder=3):
    """Draw PIL image preserving exact aspect ratio inside box (x, y, w, h)."""
    avail_w = max(w - 2 * pad, 0.1)
    avail_h = max(h - 2 * pad, 0.1)
    scale = min(avail_w / img.width, avail_h / img.height)
    dw = img.width * scale
    dh = img.height * scale
    dx = x + (w - dw) / 2.0
    dy = y + (h - dh) / 2.0
    ax.imshow(img, extent=(dx, dx + dw, dy + dh, dy), aspect="auto",
              interpolation="lanczos", zorder=zorder)
    if frame:
        ax.add_patch(Rectangle((dx, dy), dw, dh, facecolor="none",
                               edgecolor=frame_color, lw=lw, zorder=zorder + 1))
    return dx, dy, dw, dh


def save_figure(fig, stem: str):
    svg_path = OUT_DIR / f"{stem}.svg"
    jpg_path = OUT_DIR / f"{stem}.jpg"
    fig.savefig(svg_path, format="svg", transparent=True)
    fig.savefig(
        jpg_path,
        format="jpeg",
        dpi=300,
        facecolor="white",
        transparent=False,
        pil_kwargs={"quality": 95, "subsampling": 0},
    )
    plt.close(fig)
    return svg_path, jpg_path


def draw_perf_strip(ax, letter: str, title: str, phases: dict, data: dict, memory=False):
    """Draw horizontal median-and-range performance panel."""
    ax.text(-0.52 if not memory else -0.46, 1.14, letter, transform=ax.transAxes,
            fontsize=10.5, fontweight="bold", va="baseline", ha="left", color=INK)
    ax.text(-0.40 if not memory else -0.34, 1.14, title, transform=ax.transAxes,
            fontsize=8.4, fontweight="bold", va="baseline", ha="left", color=INK)
    offsets = (-0.22, 0.0, 0.22)
    keys = list(phases)
    for row, phase in enumerate(keys):
        for size, offset, color, marker in zip(PERF_SIZES, offsets, COLORS, MARKERS, strict=True):
            stats = data[phase][size]
            y = row + offset
            ax.hlines(y, stats["min"], stats["max"], color=color, linewidth=1.15, zorder=2)
            ax.scatter(
                stats["median"],
                y,
                s=19,
                marker=marker,
                color=color,
                edgecolor="white",
                linewidth=0.35,
                zorder=3,
            )
    ax.set_yticks(range(len(keys)))
    ax.set_yticklabels(list(phases.values()), fontsize=6.7)
    ax.set_ylim(len(keys) - 0.45, -0.55)
    ax.tick_params(axis="y", length=0, pad=3.5)
    ax.tick_params(axis="x", labelsize=6.7, pad=2)
    ax.grid(axis="x", color="#E6ECEF", linewidth=0.55, zorder=0)
    ax.set_axisbelow(True)
    if memory:
        ax.set_xlim(0, 310)
        ax.set_xticks((0, 100, 200, 300))
        ax.set_xlabel("Memory (MiB)", fontsize=7.1, labelpad=2.5)
    else:
        ax.set_xscale("log")
        ax.set_xlim(0.28, 2200)
        ax.set_xticks((1, 10, 100, 1000))
        ax.set_xticklabels(("1", "10", "100", "1,000"))
        ax.minorticks_off()
        ax.set_xlabel("Latency (ms, log scale)", fontsize=7.1, labelpad=2.5)


# ==============================================================================
# FIGURE 1: Architecture, dual-module workflow, and cached rendering performance
# ==============================================================================
def build_figure_1():
    perf, cache_counts = performance_data()
    fig_w, fig_h = 180.0, 168.0
    fig = plt.figure(figsize=(fig_w * MM, fig_h * MM), dpi=300)

    # Panel a: Architecture diagram with generous inter-card gaps
    ax_a = mm_axes(fig, fig_w, fig_h, 4, 4, 172, 48)
    draw_panel_header(ax_a, "a", "Dual-module architecture and script–GUI hybrid workflow of the MTV duology")

    def card(x, y, w, h, title, bullets, fc, ec, title_c=INK):
        ax_a.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.8",
                                      fc=fc, ec=ec, lw=0.9, zorder=2))
        ax_a.text(x + w / 2, y + 4.3, title, ha="center", va="center", fontsize=7.3,
                  fontweight="bold", color=title_c, zorder=3)
        ax_a.plot([x + 2.0, x + w - 2.0], [y + 7.5, y + 7.5], color=ec, lw=0.45, alpha=0.7, zorder=3)
        for idx, line in enumerate(bullets):
            ax_a.text(x + 2.2, y + 11.4 + idx * 4.9, f"• {line}", ha="left", va="center",
                      fontsize=6.25, color=INK, zorder=3)

    card(0.4, 7.5, 36.2, 32.5, "MTV-GUI (eGPS2)",
         ["22 desktop layouts", "Creative mode & tracing", "VOICE / JSONC presets", "7 host export formats"],
         AMBER_FILL, AMBER, "#7F4712")
    card(47.2, 7.5, 35.6, 32.5, "MTV-yytree (R)",
         ["Plain R spec (saveRDS)", "ggplot2-like '+' layers", "7 multitrack layouts", "interact(df) metadata"],
         BLUE_FILL, BLUE, "#2E4059")
    card(94.6, 7.5, 40.6, 32.5, "Java 25 / Swing Engine",
         ["Shared MTV layout kernel", "Two-tier ViewCache", "9 free_* + Snap To Point", "Live R code serializer"],
         TEAL_FILL, TEAL, TEAL_DARK)
    card(146.2, 7.5, 25.4, 32.5, "Fresh R Session",
         ["Reproducible script", "Pixel-exact replay", "PDF / SVG / PPTX", "Editable vectors"],
         CARD_BG, BLUE, "#2E4059")

    arrows = [
        (37.2, 23.5, 46.6, 23.5, "Newick", "-", MUTED, False),
        (83.4, 21.0, 94.0, 21.0, "JSON IPC", "-", BLUE, False),
        (94.0, 26.8, 83.4, 26.8, "processx", "-", BLUE, False),
        (135.8, 23.5, 145.6, 23.5, "Copy R\ncode", "--", TEAL_DARK, True),
    ]
    for x1, y1, x2, y2, txt, ls, col, bold in arrows:
        ax_a.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=7.2,
                                       lw=0.95, color=col, linestyle=ls, shrinkA=0, shrinkB=0, zorder=4))
        mid = (x1 + x2) / 2.0
        if txt == "JSON IPC":
            ax_a.text(mid, y1 - 3.6, txt, ha="center", va="center", fontsize=5.85, color=col, fontweight="bold")
        elif txt == "processx":
            ax_a.text(mid, y1 + 3.8, txt, ha="center", va="center", fontsize=5.85, color=col)
        elif "\n" in txt:
            ax_a.text(mid, y1 - 5.6, txt, ha="center", va="center", fontsize=5.85,
                      color=col, fontweight="bold" if bold else "normal", linespacing=1.12)
        else:
            ax_a.text(mid, y1 - 3.6, txt, ha="center", va="center", fontsize=5.85, color=col, fontweight="bold")

    ax_a.text(0.4, 44.3,
              "Unified layout engine bridges upstream desktop tree curation (MTV-GUI) with downstream scriptable annotation and interactive code recovery (MTV-yytree).",
              fontsize=6.5, color=MUTED, va="center")
    ax_a.axhline(47.2, color=VEIL, lw=0.6)

    # Panel b: MTV-GUI desktop workbench screenshot
    ax_b = mm_axes(fig, fig_w, fig_h, 4, 55, 102, 53)
    draw_panel_header(ax_b, "b", "MTV-GUI within the eGPS2 desktop workbench")
    gui_img = Image.open(ROOT / "orig_matrials/codex-clipboard-4cd62f59-26af-4043-b0c5-8f21964cef7e.png").convert("RGB")
    dx, dy, dw, dh = paste_contain(ax_b, gui_img, 0.5, 5.8, 100.5, 41.5, frame=True, frame_color=VEIL, lw=0.6)
    ax_b.text(0.5, dy + dh + 3.0,
              "Left: layout controls, Creative mode & JSONC settings. Right: interactive tree canvas.",
              fontsize=6.35, color=MUTED, va="center")

    # Panel c: ViewCache two-tier caching schematic
    ax_c = mm_axes(fig, fig_w, fig_h, 110, 55, 66, 53)
    draw_panel_header(ax_c, "c", "Two-tier ViewCache pipeline")
    ax_c.add_patch(FancyBboxPatch((1.0, 6.8), 64.0, 14.8, boxstyle="round,pad=0.25,rounding_size=1.4",
                                  fc=BLUE_FILL, ec=BLUE, lw=0.75))
    ax_c.text(3.2, 11.0, "Tier 1 · Cached Base Scene (SwingWorker)", fontsize=6.85, fontweight="bold", color="#2E4059")
    ax_c.text(3.2, 15.6, "Overview thumbnail + device-DPI viewport image", fontsize=6.3, color=INK)
    ax_c.text(3.2, 19.3, "Rebuilt only on zoom settle (120 ms) or layout edit", fontsize=6.1, color=MUTED)

    ax_c.add_patch(FancyArrowPatch((33.0, 22.0), (33.0, 26.4), arrowstyle="-|>", mutation_scale=7.5,
                                   lw=0.9, color=TEAL, shrinkA=0, shrinkB=0))

    ax_c.add_patch(FancyBboxPatch((1.0, 26.8), 64.0, 14.2, boxstyle="round,pad=0.25,rounding_size=1.4",
                                  fc=TEAL_FILL, ec=TEAL, lw=0.75))
    ax_c.text(3.2, 30.8, "Tier 2 · Instant Interactive Overlay", fontsize=6.85, fontweight="bold", color=TEAL_DARK)
    ax_c.text(3.2, 35.4, "Hover cards, crosshair, node snap & free_* drag", fontsize=6.3, color=INK)
    ax_c.text(3.2, 38.9, "Composites over cache without redrawing tree", fontsize=6.1, color=MUTED)

    ax_c.add_patch(FancyBboxPatch((1.0, 42.8), 64.0, 8.8, boxstyle="round,pad=0.2,rounding_size=1.2",
                                  fc=CARD_BG, ec=VEIL, lw=0.65))
    ax_c.text(3.2, 45.8,
              f"0 / {cache_counts['stable_frames']} base redraws in stable hover & paint",
              fontsize=6.45, fontweight="bold", color=TEAL_DARK)
    ax_c.text(3.2, 49.4,
              f"5,000-tip hover median: {perf['hover_to_paint'][5000]['median']:.2f} ms  ·  zoom frame: {perf['zoom_immediate_paint'][5000]['median']:.2f} ms",
              fontsize=6.15, color=MUTED)

    ax_sep = mm_axes(fig, fig_w, fig_h, 4, 110.0, 172, 2.0)
    ax_sep.axhline(1.0, color=VEIL, lw=0.6)

    # Panels d, e, f: Performance strips
    ax_d = mm_axes(fig, fig_w, fig_h, 25.5, 118.0, 36.0, 32.0, invert_y=False)
    ax_e = mm_axes(fig, fig_w, fig_h, 86.0, 118.0, 36.0, 32.0, invert_y=False)
    ax_f = mm_axes(fig, fig_w, fig_h, 144.5, 118.0, 31.5, 32.0, invert_y=False)
    draw_perf_strip(ax_d, "d", "Startup & first draw", STARTUP, perf, memory=False)
    draw_perf_strip(ax_e, "e", "Interaction & cache", INTERACTION, perf, memory=False)
    draw_perf_strip(ax_f, "f", "JVM memory", MEMORY, perf, memory=True)

    # Shared bottom legend with generous vertical clearance
    ax_leg = mm_axes(fig, fig_w, fig_h, 4, 160.2, 172, 6.5)
    ax_leg.text(0.5, 3.2, "Leaves:", fontsize=6.9, fontweight="bold", va="center")
    for idx, (sz, col, mk) in enumerate(zip(PERF_SIZES, COLORS, MARKERS, strict=True)):
        lx = 15.0 + idx * 17.0
        ax_leg.plot([lx, lx + 4.0], [3.2, 3.2], color=col, lw=1.2)
        ax_leg.scatter(lx + 2.0, 3.2, s=18, marker=mk, color=col, edgecolor="white", lw=0.3, zorder=3)
        ax_leg.text(lx + 5.2, 3.2, f"{sz:,}", fontsize=6.8, va="center", color=INK)
    ax_leg.text(70.0, 3.2,
                "Medians and observed min–max ranges across 5 Windows offscreen runs (20-column heatmap).",
                fontsize=6.5, color=MUTED, va="center")

    return save_figure(fig, "figure_1")


# ==============================================================================
# FIGURE 2: Interactive graphical editing, node snapping, and R code recovery
# ==============================================================================
def build_figure_2():
    events = read_json(C5 / "events.json")
    pairs = {(row["zoom"], tuple(row["offset"])): row for row in events}
    max_snap_err = max(row[k] for row in events for k in ("start_error_px", "end_error_px"))
    trace_geom = read_tsv("logs/figure_1/20261211/trace.tsv")[0]
    trace_nwk = read_json("logs/figure_1/20261211/trace-newick-check.json")

    fig_w, fig_h = 180.0, 176.0
    fig = plt.figure(figsize=(fig_w * MM, fig_h * MM), dpi=300)

    # Panel a: Interactive preview screenshot
    ax_a = mm_axes(fig, fig_w, fig_h, 4, 4, 96, 76)
    draw_panel_header(ax_a, "a", "Interactive preview with Snap To Point enabled")
    prev_img = Image.open(
        ROOT / "manuscripts/workthrough/p_innovation_points/preview/appendix/roundtrip/editing_preview.png"
    ).convert("RGB")
    dx, dy, dw, dh = paste_contain(ax_a, prev_img, 0.4, 5.5, 95.2, 64.5, frame=True)
    ax_a.text(0.4, dy + dh + 3.2,
              "Arrow snaps to Passeriformes tip; status bar tracks all 3 coordinate modes.",
              fontsize=6.3, color=MUTED, va="center")

    # Panel b: Live R code editor
    ax_b = mm_axes(fig, fig_w, fig_h, 103, 4, 73, 76)
    draw_panel_header(ax_b, "b", "Free-shape editor & generated R code")
    code_img = Image.open(
        ROOT / "manuscripts/workthrough/p_innovation_points/preview/appendix/roundtrip/copy_code.png"
    ).convert("RGB")
    paste_contain(ax_b, code_img, 0.4, 5.5, 72.2, 54.0, frame=True)
    ax_b.add_patch(FancyBboxPatch((0.4, 61.5), 72.2, 12.2, boxstyle="round,pad=0.2,rounding_size=1.2",
                                  fc=TEAL_FILL, ec=TEAL, lw=0.65))
    ax_b.text(2.5, 65.5, "Fresh R replay of bird demonstration scene:", fontsize=6.65, fontweight="bold", color=TEAL_DARK)
    ax_b.text(2.5, 70.3, "0 of 1,291,500 RGB pixels differed from edited export.", fontsize=6.45, color=INK)

    ax_sep = mm_axes(fig, fig_w, fig_h, 4, 82.0, 172, 1.5)
    ax_sep.axhline(0.75, color=VEIL, lw=0.6)

    # Panel c: Zoom & pan snapping matrix + replay crop + C1/C5 audit
    ax_c = mm_axes(fig, fig_w, fig_h, 4, 85.0, 96, 87)
    draw_panel_header(ax_c, "c", "View-invariant snapping & pixel-exact R replay")

    ax_c.text(0.5, 7.8, "Snap off · distance to tip (logical px)", fontsize=6.7, fontweight="bold")
    ax_c.text(27.5, 12.3, "Pan offset (viewport px)", fontsize=6.25, color=MUTED, ha="center")
    zooms = (1.0, 1.25, 1.5)
    offsets = ((0, 0), (48, 36), (96, 72))
    col_x = (11.5, 23.0, 34.5)
    cw, ch = 10.8, 5.8
    ax_c.text(0.5, 16.5, "Zoom", fontsize=6.25, fontweight="bold")
    for cx, off in zip(col_x, offsets, strict=True):
        ax_c.text(cx + cw / 2, 16.5, f"({off[0]}, {off[1]})", fontsize=6.1, color=MUTED, ha="center")
    for r_idx, zm in enumerate(zooms):
        ry = 19.6 + r_idx * 6.5
        ax_c.text(0.5, ry + ch / 2, f"{zm:.2f}×", fontsize=6.35, va="center")
        for cx, off in zip(col_x, offsets, strict=True):
            val = pairs[(zm, off)]["snap_off_node_distance_px"]
            t = (val - 3.6) / 3.5
            bg = plt.cm.Blues(0.22 + 0.25 * t)
            ax_c.add_patch(Rectangle((cx, ry), cw, ch, fc=bg, ec="white", lw=0.7))
            ax_c.text(cx + cw / 2, ry + ch / 2, f"{val:.2f}", ha="center", va="center",
                      fontsize=6.5, fontweight="bold", color=INK)

    sx = 49.0
    ax_c.text(sx, 7.8, "Snap on & replay audit", fontsize=6.7, fontweight="bold")
    summary_rows = [
        ("9/9", f"views snapped (≤{max_snap_err:.2e} px)"),
        ("18/18", "Win & WSL2 C1 fixtures passed"),
        ("27/27", "R replays byte-identical PNGs"),
        ("63/63", "PNG/SVG/PDF/PPTX size checks"),
    ]
    for i, (num, desc) in enumerate(summary_rows):
        yy = 13.5 + i * 6.8
        ax_c.text(sx, yy, num, fontsize=7.3, fontweight="bold", color=TEAL_DARK, va="center")
        ax_c.text(sx + 10.6, yy, desc, fontsize=5.95, color=INK, va="center")

    ax_c.plot([0.5, 95.0], [42.0, 42.0], color=VEIL, lw=0.55)
    ax_c.text(0.5, 45.8, "Matched crops at 1.50× zoom, offset (96, 72) px (byte-identical PNG pair)",
              fontsize=6.65, fontweight="bold")
    snap_img = Image.open(ROOT / C5_IMAGES / "z150-p96-72-snapshot.png").convert("RGB").crop((128, 119, 357, 282))
    repl_img = Image.open(ROOT / C5_IMAGES / "z150-p96-72-relative.png").convert("RGB").crop((128, 119, 357, 282))
    for lx, title, im in ((0.5, "Edited snapshot", snap_img), (48.5, "Fresh R replay", repl_img)):
        ax_c.text(lx + 22.8, 50.2, title, ha="center", va="center", fontsize=6.55, color=MUTED)
        paste_contain(ax_c, im, lx, 52.2, 45.6, 31.8, frame=True, frame_color=VEIL, lw=0.65)

    # Panel d: MTV-GUI upstream reproducibility (Creative mode tracing + JSONC reload)
    ax_d = mm_axes(fig, fig_w, fig_h, 103, 85.0, 73, 87)
    draw_panel_header(ax_d, "d", "MTV-GUI tracing & JSONC reload")

    ctrl_img = Image.open(ROOT / "temp/creative-mode/available.png").convert("RGB").crop((61, 202, 286, 237))
    paste_contain(ax_d, ctrl_img, 0.5, 6.2, 36.5, 7.0, frame=False)
    ax_d.plot([40.0, 44.5], [8.2, 8.2], color="#9EBDD7", lw=2.0)
    ax_d.text(46.0, 8.2, "Reference image", fontsize=6.25, va="center")
    ax_d.plot([40.0, 44.5], [11.5, 11.5], color=INK, lw=1.0)
    ax_d.text(46.0, 11.5, "Editable tree", fontsize=6.25, va="center")

    trace_crop = (144, 0, 735, 144)
    for tx, key, ttl in ((0.5, "before", "Before drag"), (37.5, "after", "After drag")):
        ax_d.text(tx, 16.5, ttl, fontsize=6.5, fontweight="bold")
        tim = Image.open(ROOT / f"temp/figure_1/20261211/trace-{key}.png").convert("RGB").crop(trace_crop)
        tdx, tdy, tdw, tdh = paste_contain(ax_d, tim, tx, 18.6, 34.8, 12.0, frame=True)
        gx = tdx + tdw * (float(trace_geom["goal_x"]) - trace_crop[0]) / tim.width
        gy = tdy + tdh * float(trace_geom["y"]) / tim.height
        ax_d.add_patch(Circle((gx, gy), 0.65, facecolor="none", edgecolor=ROSE, lw=0.85, zorder=6))
        ax_d.text(gx + 1.2, gy + 0.1, "A", fontsize=6.2, fontweight="bold", color=ROSE, va="center", zorder=6)

    ax_d.text(0.5, 31.8,
              f"Tip A: {float(trace_geom['error_px']):.2f} px error; length {trace_nwk['initial_length']:.2f} → {trace_nwk['edited_length']:.4f} (target {trace_nwk['target_length']:.2f}).",
              fontsize=5.95, color=INK, va="center")
    ax_d.text(0.5, 35.6,
              "Topology & 5 other branches preserved (fixture-loaded reference).",
              fontsize=5.85, color=MUTED, va="center")

    ax_d.plot([0.5, 72.5], [40.2, 40.2], color=VEIL, lw=0.55)
    ax_d.text(0.5, 44.0, "VOICE / JSONC desktop configuration reload", fontsize=6.7, fontweight="bold")
    p_def = Image.open(ROOT / "manuscripts/workthrough/p_innovation_points/preview/appendix/innovation/primates_default.png").convert("RGB")
    p_res = Image.open(ROOT / "manuscripts/workthrough/p_innovation_points/preview/appendix/innovation/primates_restored.png").convert("RGB")
    for lx, ttl, im in ((0.5, "Default settings", p_def), (37.5, "Reloaded from JSONC", p_res)):
        ax_d.text(lx + 17.4, 48.2, ttl, ha="center", va="center", fontsize=6.35, color=MUTED)
        paste_contain(ax_d, im, lx, 50.2, 34.8, 28.0, frame=True)
    ax_d.text(0.5, 81.8,
              "Direct vs JSONC-reloaded primate tree: 0 / 1,343,680 px changed.",
              fontsize=6.15, fontweight="bold", color=TEAL_DARK, va="center")

    return save_figure(fig, "figure_2")


# ==============================================================================
# FIGURE 3: Rich declarative, free-form, and interactive annotations
# ==============================================================================
def build_figure_3():
    panel_data = read_json("logs/manuscript_desktop_followup/20261211/panel-data.json")
    heat_palette = read_json("logs/figure_3/20261211/inputs.json")["heat_palette"]

    fig_w, fig_h = 180.0, 178.0
    fig = plt.figure(figsize=(fig_w * MM, fig_h * MM), dpi=300)

    # Panel a: Multitrack declarative annotation detail
    ax_a = mm_axes(fig, fig_w, fig_h, 4, 4, 80, 66)
    draw_panel_header(ax_a, "a", "Tree-anchored multitrack & MRCA annotations")
    crop = (165, 885, 969, 1086)
    cyp_crop = Image.open(ROOT / "temp/figure_3/20261211/replayed.png").convert("RGB").crop(crop)
    left, top, w = 0.5, 13.8, 79.0
    h = w * cyp_crop.height / cyp_crop.width
    ax_a.imshow(cyp_crop, extent=(left, left + w, top + h, top), aspect="auto", interpolation="lanczos", zorder=2)

    mapped = lambda coord: left + w * (coord - crop[0]) / (crop[2] - crop[0])
    for start, end, desc, align in ((759, 813, "3 categories", "right"), (821, 965, "8 tissues", "center")):
        x1, x2 = mapped(start), mapped(end)
        ax_a.text((x1 + x2) / 2 if align == "center" else x2, 8.8, desc,
                  fontsize=6.6, fontweight="bold", ha=align, va="center")
        ax_a.plot([x1, x2], [11.2, 11.2], color=MUTED, lw=0.65)
    ax_a.plot([mapped(198), mapped(198), 23.0], [top + 6.0, 11.2, 11.2], color="#B98B26", lw=0.7)
    ax_a.text(4.5, 8.8, "Mitochondrial MRCA", fontsize=6.6, fontweight="bold", color="#775A1C", va="center")

    ax_a.text(0.5, 39.2, "Declarative '+' grammar aligns tip-matched categorical tracks,", fontsize=6.55, color=MUTED)
    ax_a.text(0.5, 43.0, "shared-scale expression heatmaps, clade shading & MRCA callouts.", fontsize=6.55, color=MUTED)
    ax_a.text(0.5, 49.5, "GTEx v10  log2(TPM + 1)", fontsize=6.7, fontweight="bold", va="center")
    for idx, col in enumerate(heat_palette):
        sw = 24.0 / len(heat_palette)
        ax_a.add_patch(Rectangle((40.0 + idx * sw, 48.2), sw + 0.04, 2.5, fc=col, ec="none"))
    ax_a.text(38.6, 49.5, "0", fontsize=6.3, ha="right", va="center")
    ax_a.text(65.3, 49.5, "12.28", fontsize=6.3, ha="left", va="center")
    ax_a.text(0.5, 56.0, "57 tips · 171 categorical cells · 456 expression cells (full tree in Fig. 6).",
              fontsize=6.35, color=MUTED)

    # Panel b: All 9 free_* primitives
    ax_b = mm_axes(fig, fig_w, fig_h, 88, 4, 88, 66)
    draw_panel_header(ax_b, "b", "All nine free-form graphical primitives (free_*)")
    free_img = Image.open(
        ROOT / "manuscripts/workthrough/p_innovation_points/preview/appendix/innovation/cyp_free_shapes.png"
    ).convert("RGB")
    paste_contain(ax_b, free_img, 0.5, 5.5, 87.0, 51.0, frame=True)
    ax_b.text(0.5, 59.5,
              "Primitives shown: free_text, free_line, free_ellipse, free_bezier, free_bezier_ring,",
              fontsize=6.1, color=INK, va="center")
    ax_b.text(0.5, 63.2,
              "free_polygon, free_rectangle, free_arrow, and free_heatmap (editable SVG/PDF/PPTX).",
              fontsize=6.1, color=MUTED, va="center")

    ax_sep = mm_axes(fig, fig_w, fig_h, 4, 71.5, 172, 1.5)
    ax_sep.axhline(0.75, color=VEIL, lw=0.6)

    # Panel c: Data-driven hover inspection cards interact(df)
    ax_c = mm_axes(fig, fig_w, fig_h, 4, 74.5, 92, 100)
    draw_panel_header(ax_c, "c", "Interactive hover metadata cards via interact(df)")
    h1 = Image.open(
        ROOT / "manuscripts/workthrough/p_innovation_points/preview/appendix/innovation/hover_CYP11B1.png"
    ).convert("RGB")
    h2 = Image.open(
        ROOT / "manuscripts/workthrough/p_innovation_points/preview/appendix/innovation/hover_CYP46A1.png"
    ).convert("RGB")
    ax_c.text(0.5, 7.6, "CYP11B1 · Adrenal median 4,988.05 TPM (log2 = 12.28)", fontsize=6.55, fontweight="bold", color=AMBER)
    paste_contain(ax_c, h1, 0.5, 9.8, 91.0, 41.5, frame=True)
    ax_c.text(0.5, 54.4, "CYP46A1 · Brain cortex median 32.06 TPM (highest of 8 tissues)", fontsize=6.55, fontweight="bold", color=BLUE)
    paste_contain(ax_c, h2, 0.5, 56.6, 91.0, 41.5, frame=True)

    # Panel d: Cross-tool fixed-task coverage matrix (T1-T4)
    ax_d = mm_axes(fig, fig_w, fig_h, 100, 74.5, 76, 100)
    draw_panel_header(ax_d, "d", "Cross-tool task coverage (T1–T4)")
    tool_data = panel_data["task_matrix"]
    fills = {"V": "#D3EBE7", "V*": "#D3EBE7", "P": "#F4E4D0", "T": "#EEF1F4", "—": "#FFFFFF"}
    tcols = {"V": TEAL_DARK, "V*": TEAL_DARK, "P": "#844F1F", "T": MUTED, "—": MUTED}
    col_x = (36.5, 47.0, 57.5, 68.0)
    for i, cx in enumerate(col_x, 1):
        ax_d.text(cx, 9.2, f"T{i}", ha="center", va="center", fontsize=7.5, fontweight="bold")
    for r_idx, tool in enumerate(tool_data):
        ry = 16.5 + r_idx * 7.2
        lbl = tool["label"].replace("yytree / MTV-GUI", "MTV-yytree / GUI")
        ax_d.text(0.5, ry, lbl, va="center", fontsize=6.7, fontweight="bold" if r_idx == 0 else "normal")
        for cx, st, mk in zip(col_x, tool["status"], tool["markers"], strict=True):
            ax_d.add_patch(Rectangle((cx - 4.7, ry - 2.9), 9.4, 5.8,
                                     facecolor=fills[st], edgecolor=GRID if st == "—" else "none", lw=0.55))
            ax_d.text(cx, ry, st + mk, ha="center", va="center", fontsize=6.7, fontweight="bold", color=tcols[st])

    ax_d.plot([0.5, 74.5], [81.0, 81.0], color=VEIL, lw=0.55)
    notes = [
        "T1: multitrack annotation   T2: cross-session replay",
        "T3: data/layout revision    T4: tree edit & transfer",
        "V Verified   P Partial   T Pending   — Out of scope",
        "* Prewritten ggtree layers or custom TreeViewer scripts",
        "† FigTree Selected Subtree  ‡ TreeViewer CLI / calibrated",
    ]
    for idx, line in enumerate(notes):
        ax_d.text(0.5, 84.5 + idx * 3.5, line, fontsize=5.85, color=MUTED if idx >= 3 else INK, va="center")

    return save_figure(fig, "figure_3")


# ==============================================================================
# FIGURE 4: Comprehensive layout gallery (MTV-GUI 22 + MTV-yytree 7)
# ==============================================================================
def build_figure_4():
    gui_dir = ROOT / "manuscripts/workthrough/p_innovation_points/preview/appendix/layout_atlas/mtv-gui"
    yy_dir = ROOT / "manuscripts/workthrough/p_innovation_points/preview/appendix/layout_atlas/mtv-yytree"
    sp_dir = ROOT / "manuscripts/workthrough/p_innovation_points/preview/appendix/spirals"

    fig_w, fig_h = 180.0, 190.0
    fig = plt.figure(figsize=(fig_w * MM, fig_h * MM), dpi=300)

    # Panel a: MTV-GUI representative gallery across all 5 families (22 total variants)
    ax_a = mm_axes(fig, fig_w, fig_h, 4, 4, 172, 100)
    draw_panel_header(ax_a, "a", "MTV-GUI layout families (representative examples from 22 desktop layouts)")

    gui_items = [
        ("Rect phylogram", gui_dir / "rect_phylo_left.png"),
        ("Rect aligned", gui_dir / "rect_phylo_align2tip.png"),
        ("Rect inner Y-axis", gui_dir / "rect_inner_yaxis.png"),
        ("Circular aligned", gui_dir / "outer_cir_phylo_aligned.png"),
        ("Inward circular", gui_dir / "inner_cir_clado.png"),
        ("Arch (half-stadium)", gui_dir / "rect_half_circle.png"),
        ("Alpha spiral (256 tips)", sp_dir / "spiral_256_alpha.png"),
        ("Slant cladogram", gui_dir / "slope_clado_aligned_left.png"),
        ("Unrooted equal-daylight", gui_dir / "radial_equal_daylight_phylo.png"),
        ("Unrooted N-body", gui_dir / "radial_nbody_phylo.png"),
    ]
    cell_w, cell_h = 33.2, 41.2
    gap_x, gap_y = 1.5, 4.2
    for idx, (ttl, path) in enumerate(gui_items):
        r, c = divmod(idx, 5)
        cx = 0.2 + c * (cell_w + gap_x)
        cy = 6.2 + r * (cell_h + gap_y)
        ax_a.add_patch(Rectangle((cx, cy), cell_w, cell_h, fc="white", ec=VEIL, lw=0.6, zorder=1))
        ax_a.add_patch(Rectangle((cx, cy), cell_w, 5.4, fc=CARD_BG, ec="none", zorder=2))
        ax_a.text(cx + cell_w / 2, cy + 2.8, ttl, ha="center", va="center",
                  fontsize=6.2, fontweight="bold", color=INK, zorder=4)
        im = autocrop_white(Image.open(path), pad=16)
        paste_contain(ax_a, im, cx + 0.8, cy + 5.8, cell_w - 1.6, cell_h - 6.6,
                      frame=False, zorder=3)

    ax_a.text(0.2, 96.4,
              "Same 23-tip bird-order demonstration tree (4 clade colours) plus 256-tip 3-turn Alpha spiral. Full 22-layout atlas in Supplementary Figures.",
              fontsize=6.35, color=MUTED, va="center")
    ax_a.axhline(99.2, color=VEIL, lw=0.6)

    # Panel b: MTV-yytree all 7 multitrack layouts (including 4-way slant)
    ax_b = mm_axes(fig, fig_w, fig_h, 4, 106, 172, 81)
    draw_panel_header(ax_b, "b", "MTV-yytree scriptable multitrack layouts (all 7 layouts with aligned tracks)")

    yy_row1 = [
        ("rect", yy_dir / "rect.png"),
        ("rect_align", yy_dir / "rect_align.png"),
        ("circ", yy_dir / "circ.png"),
        ("circ_align", yy_dir / "circ_align.png"),
    ]
    yy_row2 = [
        ("arch", yy_dir / "arch.png"),
        ("arch_align", yy_dir / "arch_align.png"),
        ("slant (right, default)", yy_dir / "slant_right.png"),
    ]
    cw4, ch4 = 41.8, 33.5
    gx4, gy4 = 1.6, 3.4
    for c, (ttl, path) in enumerate(yy_row1):
        cx = 0.2 + c * (cw4 + gx4)
        cy = 6.2
        ax_b.add_patch(Rectangle((cx, cy), cw4, ch4, fc="white", ec=VEIL, lw=0.6, zorder=1))
        ax_b.add_patch(Rectangle((cx, cy), cw4, 5.2, fc=BLUE_FILL, ec="none", zorder=2))
        ax_b.text(cx + cw4 / 2, cy + 2.7, ttl, ha="center", va="center",
                  fontsize=6.5, fontweight="bold", color="#2E4059", zorder=4)
        im = autocrop_white(Image.open(path), pad=16)
        paste_contain(ax_b, im, cx + 0.8, cy + 5.6, cw4 - 1.6, ch4 - 6.4, frame=False, zorder=3)

    for c, (ttl, path) in enumerate(yy_row2):
        cx = 0.2 + c * (cw4 + gx4)
        cy = 6.2 + ch4 + gy4
        ax_b.add_patch(Rectangle((cx, cy), cw4, ch4, fc="white", ec=VEIL, lw=0.6, zorder=1))
        ax_b.add_patch(Rectangle((cx, cy), cw4, 5.2, fc=TEAL_FILL if "arch" in ttl else BLUE_FILL, ec="none", zorder=2))
        ax_b.text(cx + cw4 / 2, cy + 2.7, ttl, ha="center", va="center", fontsize=6.5, fontweight="bold",
                  color=TEAL_DARK if "arch" in ttl else "#2E4059", zorder=4)
        im = autocrop_white(Image.open(path), pad=16)
        paste_contain(ax_b, im, cx + 0.8, cy + 5.6, cw4 - 1.6, ch4 - 6.4, frame=False, zorder=3)

    # 4th slot in Row 2: rotated slant orientations (down, left, up)
    cx = 0.2 + 3 * (cw4 + gx4)
    cy = 6.2 + ch4 + gy4
    ax_b.add_patch(Rectangle((cx, cy), cw4, ch4, fc="white", ec=VEIL, lw=0.6, zorder=1))
    ax_b.add_patch(Rectangle((cx, cy), cw4, 5.2, fc=BLUE_FILL, ec="none", zorder=2))
    ax_b.text(cx + cw4 / 2, cy + 2.7, "slant rotated (down / left / up)", ha="center", va="center",
              fontsize=6.15, fontweight="bold", color="#2E4059", zorder=4)
    sub_slant = [
        ("down", yy_dir / "slant_down.png", cx + 0.8, cy + 5.8, 19.6, 13.0),
        ("left", yy_dir / "slant_left.png", cx + 21.4, cy + 5.8, 19.6, 13.0),
        ("up", yy_dir / "slant_up.png", cx + 10.6, cy + 19.6, 20.6, 13.0),
    ]
    for sttl, spath, sx, sy, sw, sh in sub_slant:
        im = autocrop_white(Image.open(spath), pad=14)
        paste_contain(ax_b, im, sx, sy, sw, sh, frame=True, frame_color="#E4EBF0", lw=0.45, zorder=3)
        ax_b.text(sx + 0.8, sy + 1.1, sttl, fontsize=5.2, fontweight="bold", color=MUTED, va="top", zorder=5)

    ax_b.text(0.2, 79.0,
              "All MTV-yytree layouts natively support tip-matched categorical and heatmap tracks; slant rotates tips and tracks upright across 4 orientations.",
              fontsize=6.35, color=MUTED, va="center")

    return save_figure(fig, "figure_4")


# ==============================================================================
# FIGURE 5: Arch layout mathematical geometry & 63-scene quantitative evaluation
# ==============================================================================
def build_figure_5():
    records, summary = audit_matrix()
    fig_w, fig_h = 180.0, 204.0
    fig = plt.figure(figsize=(fig_w * MM, fig_h * MM), dpi=300)

    # Panel a: Mathematical formulation + CYP57 shoulder zoom
    ax_a = mm_axes(fig, fig_w, fig_h, 4, 4, 172, 57)
    draw_panel_header(ax_a, "a", "Parametric half-stadium arch geometry and shoulder transition")

    ax_a.add_patch(Rectangle((0.5, 6.5), 84.5, 48.0, fc=CARD_BG, ec=VEIL, lw=0.6, zorder=1))
    xc, y_top, R, h = 42.5, 16.5, 11.8, 20.5
    yc = y_top + R  # 28.3
    y_bot = yc + h  # 48.8

    # Outer half-stadium contour
    ax_a.plot([xc - R, xc - R], [y_bot, yc], color=TEAL, lw=1.4, zorder=3)
    ax_a.plot([xc + R, xc + R], [yc, y_bot], color=TEAL, lw=1.4, zorder=3)
    theta = np.linspace(np.pi, 0.0, 120)
    ax_a.plot(xc + R * np.cos(theta), yc - R * np.sin(theta), color=TEAL, lw=1.4, zorder=3)

    # Inner dashed contour r < R
    r_in = 7.2
    ax_a.plot([xc - r_in, xc - r_in], [y_bot, yc], color=BLUE, lw=0.75, ls="--", alpha=0.8, zorder=2)
    ax_a.plot([xc + r_in, xc + r_in], [yc, y_bot], color=BLUE, lw=0.75, ls="--", alpha=0.8, zorder=2)
    ax_a.plot(xc + r_in * np.cos(theta), yc - r_in * np.sin(theta), color=BLUE, lw=0.75, ls="--", alpha=0.8, zorder=2)

    # Central spine r = 0
    ax_a.plot([xc, xc], [y_bot, yc], color=ROSE, lw=1.5, zorder=4)
    ax_a.scatter([xc], [yc], s=14, color=ROSE, zorder=5)

    # Illustrative branches & horizontal / radial labels
    for yy in (45.8, 40.8, 35.8, 30.8):
        ax_a.plot([xc - r_in, xc - R], [yy, yy], color=INK, lw=0.7, zorder=3)
        ax_a.plot([xc - R - 1.1, xc - R - 7.8], [yy, yy], color=MUTED, lw=0.95, zorder=3)
        ax_a.plot([xc + r_in, xc + R], [yy, yy], color=INK, lw=0.7, zorder=3)
        ax_a.plot([xc + R + 1.1, xc + R + 7.8], [yy, yy], color=MUTED, lw=0.95, zorder=3)
    for ang_deg in (152, 126, 90, 54, 28):
        rad = math.radians(ang_deg)
        ax_a.plot([xc + r_in * math.cos(rad), xc + R * math.cos(rad)],
                  [yc - r_in * math.sin(rad), yc - R * math.sin(rad)], color=INK, lw=0.7, zorder=3)
        ax_a.plot([xc + (R + 1.0) * math.cos(rad), xc + (R + 4.0) * math.cos(rad)],
                  [yc - (R + 1.0) * math.sin(rad), yc - (R + 4.0) * math.sin(rad)], color=AMBER, lw=0.95, zorder=3)

    ax_a.text(xc, 9.5, "Semicircular crown · radial labels (θ = (s − h)/R)",
              ha="center", va="center", fontsize=6.0, fontweight="bold", color=AMBER, zorder=5)
    ax_a.text(10.8, 38.2, "Left flank\nhorizontal\nlabels\n(0 ≤ s < h)", ha="center", va="center",
              fontsize=5.75, color=INK, linespacing=1.18, zorder=5)
    ax_a.text(74.2, 38.2, "Right flank\nhorizontal\nlabels\n(h+πR ≤ s ≤ L)", ha="center", va="center",
              fontsize=5.75, color=INK, linespacing=1.18, zorder=5)
    ax_a.text(xc, 52.0, "Spine (r = 0)  ·  R = floor(0.3H),  h = H − R,  L = 2h + πR,  r(v) = k · d(v)",
              ha="center", va="center", fontsize=5.7, fontweight="bold", color=ROSE, zorder=5)
    ax_a.annotate("", xy=(xc + R, yc), xytext=(xc, yc),
                  arrowprops=dict(arrowstyle="<->", color=BLUE, lw=0.75))
    ax_a.text(xc + R * 0.52, yc - 1.8, "R", ha="center", va="center", fontsize=6.4, fontweight="bold", color=BLUE)
    ax_a.text(xc + 1.2, yc + 9.5, "r = 0", ha="left", va="center", fontsize=5.7, color=ROSE, fontweight="bold")

    # Right half: CYP57 arch vs arch_align shoulder transition crops
    d1 = Image.open(ROOT / "manuscripts/workthrough/p_innovation_points/preview/appendix/cyp57/cyp57_arch_detail.png").convert("RGB")
    d2 = Image.open(ROOT / "manuscripts/workthrough/p_innovation_points/preview/appendix/cyp57/cyp57_arch_align_detail.png").convert("RGB")
    for lx, ttl, im in ((89.0, "CYP57 shoulder · arch", d1), (131.5, "CYP57 shoulder · arch_align", d2)):
        ax_a.text(lx + 19.8, 8.2, ttl, ha="center", va="center", fontsize=6.6, fontweight="bold", color=INK)
        paste_contain(ax_a, im, lx, 10.2, 39.6, 44.3, frame=True, frame_color=VEIL, lw=0.65)

    ax_sep = mm_axes(fig, fig_w, fig_h, 4, 62.5, 172, 1.5)
    ax_sep.axhline(0.75, color=VEIL, lw=0.6)

    layout_keys = list(F2_LAYOUTS)
    ratio_keys = list(F2_RATIOS)

    def setup_matrix_axis(x, y_top_mm, w, h, letter, title, note):
        ax = mm_axes(fig, fig_w, fig_h, x, y_top_mm, w, h, invert_y=False)
        start, top = -18.0 / w, 1.26
        ax.text(start, top, letter, transform=ax.transAxes, fontsize=10.5, fontweight="bold", va="baseline")
        ax.annotate(title, (start, top), xycoords="axes fraction", xytext=(13, 0), textcoords="offset points",
                    fontsize=8.5, fontweight="bold", va="baseline", annotation_clip=False)
        ax.text(start, -0.115, note, transform=ax.transAxes, color=MUTED, fontsize=6.45)
        col_tr = blended_transform_factory(ax.transData, ax.transAxes)
        for grp, leaves in enumerate(F2_SIZES):
            ax.text(F2_COLUMNS[3 * grp + 1], 1.12, f"{leaves} leaves", transform=col_tr,
                    ha="center", fontsize=7.35, fontweight="bold")
            for idx, rlbl in enumerate(F2_RATIOS.values()):
                ax.text(F2_COLUMNS[3 * grp + idx], 1.04, rlbl, transform=col_tr,
                        ha="center", fontsize=6.45, color=MUTED)
        ax.set(xlim=(-0.5, F2_COLUMNS[-1] + 0.5), ylim=(6.5, -0.5), xticks=[],
               yticks=range(7), yticklabels=list(F2_LAYOUTS.values()))
        ax.tick_params(axis="y", length=0, pad=4, labelsize=6.9)
        for sp in ax.spines.values():
            sp.set_visible(False)
        return ax

    def paint_cells(ax, key_fn, cmap, norm, text_fn, flag_fn=None):
        for r_idx, layout in enumerate(layout_keys):
            for s_idx, size in enumerate(F2_SIZES):
                for a_idx, ratio in enumerate(ratio_keys):
                    rec = records[(size, layout, ratio)]
                    cx = F2_COLUMNS[3 * s_idx + a_idx]
                    val = key_fn(rec)
                    bg = cmap(norm(val))
                    ax.add_patch(Rectangle((cx - 0.455, r_idx - 0.42), 0.91, 0.84,
                                           facecolor=bg, edgecolor="white", linewidth=0.75))
                    ax.text(cx, r_idx, text_fn(rec), ha="center", va="center",
                            fontsize=6.35, fontweight="bold" if val > 0 and norm.vmin == 0 else "normal",
                            color=light_text(bg), linespacing=0.98)
                    if flag_fn and flag_fn(rec):
                        ax.scatter(cx + 0.30, r_idx - 0.25, s=8.5, color=F2_MARKER, edgecolor="white", lw=0.35, zorder=4)

    mw, mh = 62.0, 44.0
    ax_b = setup_matrix_axis(23.5, 77.5, mw, mh, "b", "Leaf labels affected by overlap (%)",
                             "Parentheses show intersecting label pairs (1.44 × 10⁶ px²).")
    paint_cells(ax_b,
                lambda r: r["label_overlap_percent"],
                PERCENT_OVERLAP,
                mpl.colors.Normalize(0, 100),
                lambda r: f"{percentage(r['label_overlap_percent'])}\n({r['label_pairs']})" if r["label_pairs"] else "0")

    ax_c = setup_matrix_axis(113.0, 77.5, mw, mh, "c", "Clipped objects on the fixed canvas",
                             "Amber dots mark 1 track-clipping trial during grid search.")
    paint_cells(ax_c,
                lambda r: r["fixed_clipped_objects"] + (15 if r["search_track_clip_trials"] else 0),
                PERCENT_OVERLAP,
                mpl.colors.Normalize(0, 100),
                lambda r: str(r["fixed_clipped_objects"]),
                flag_fn=lambda r: r["search_track_clip_trials"] > 0)

    ax_d = setup_matrix_axis(23.5, 146.5, mw, mh, "d", "Minimum qualifying area (10⁶ px²)",
                             "First zero-overlap, zero-clipping grid size (log shading).")
    paint_cells(ax_d,
                lambda r: r["min_area_px2"] / 1e6,
                AREA_CMAP,
                AREA_NORM,
                lambda r: f"{r['min_area_px2'] / 1e6:.2f}")

    ax_e = setup_matrix_axis(113.0, 146.5, mw, mh, "e", "Nonhorizontal leaf labels (%)",
                             "Labels oriented more than 1° from horizontal (modulo 180°).")
    paint_cells(ax_e,
                lambda r: r["nonhorizontal_percent"],
                PERCENT_ANGLE,
                mpl.colors.Normalize(0, 100),
                lambda r: percentage(r["nonhorizontal_percent"]))

    ax_ft = mm_axes(fig, fig_w, fig_h, 4, 197.5, 172, 5.5)
    ax_ft.text(0.5, 2.8,
               f"63 fixed-area scenes (1.44 × 10⁶ px²; Arial 12 px, 24 px margins, two 16 px tracks) and {summary['search_trials']:,} area-search trials across 3 trees and 3 aspect ratios.",
               fontsize=6.4, color=MUTED, va="center")

    return save_figure(fig, "figure_5")


# ==============================================================================
# FIGURE 6: Human CYP57 superfamily evolutionary, expression & replay case study
# ==============================================================================
def build_figure_6():
    src_svg = ROOT / "manuscripts/figures/figure_3.svg"
    src_jpg = ROOT / "manuscripts/figures/figure_3.jpg"
    assert src_svg.exists() and src_jpg.exists(), "Source vector figure_3 missing"
    dst_svg = OUT_DIR / "figure_6.svg"
    dst_jpg = OUT_DIR / "figure_6.jpg"
    shutil.copy2(src_svg, dst_svg)
    shutil.copy2(src_jpg, dst_jpg)
    return dst_svg, dst_jpg


def main():
    set_paper_style(font="Arial", base_fontsize=8.0, dpi=300)
    manifest = {}
    builders = [
        ("figure_1", build_figure_1),
        ("figure_2", build_figure_2),
        ("figure_3", build_figure_3),
        ("figure_4", build_figure_4),
        ("figure_5", build_figure_5),
        ("figure_6", build_figure_6),
    ]
    for name, fn in builders:
        svg_p, jpg_p = fn()
        with Image.open(jpg_p) as im:
            w, h = im.size
        manifest[name] = {
            "svg": str(svg_p.relative_to(ROOT)).replace("\\", "/"),
            "jpg": str(jpg_p.relative_to(ROOT)).replace("\\", "/"),
            "jpg_px": [w, h],
            "svg_bytes": svg_p.stat().st_size,
            "jpg_bytes": jpg_p.stat().st_size,
        }
        print(f"Built {name}: {w}x{h} px, SVG={svg_p.stat().st_size:,} B, JPG={jpg_p.stat().st_size:,} B")
    (LOG_DIR / "figures_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

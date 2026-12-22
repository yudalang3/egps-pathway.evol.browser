"""Render publication-ready Figures 1-6 for ydl_curated_20261215 (v6, 100% self-contained).

Upgrades over v5:
- Enforces generous whitespace around EVERY horizontal section divider across Figures 1-5
  (>=4.5 mm clear above each grey rule, >=5.0-6.5 mm clear below each rule to panel titles),
  eliminating the grey-line text collision in Figure 1 (panels d/e/f) and Figure 5 (panels b/c)
  and improving visual rhythm across Figures 2, 3, and 4.
- Upgrades Figure 3a with a full ggplot-style '+' rich-annotation showcase rendered directly
  from rPackage/examples/example28_complete_biological_figure.R + human_test/run4.
- Upgrades Figure 3c bottom with a live FlatLaf Swing GUI capture of human_test/run7 showing
  Show Crosshair + Snap To Point locking onto the internal MRCA node Mammals.
- Upgrades Figure 4b to display BOTH 256-tip 3-turn Alpha spiral AND Beta spiral side-by-side.
- Outputs 300 DPI JPG, editable-text SVG (svg.fonttype='none'), and pure vector PDF (pdf.fonttype=42).
- Reads EXCLUSIVELY from manuscripts/ydl_curated_20261215/ internal folders.
"""

from __future__ import annotations

import csv
import itertools
import json
import math
import shutil
from collections import Counter, defaultdict
from pathlib import Path

import fitz
import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, LogNorm, to_rgb
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle
from matplotlib.transforms import blended_transform_factory
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "manuscripts/ydl_curated_20261215"
OUT_DIR = PKG / "figures"
SUPP_DIR = PKG / "supp_figures"
PANELS_DIR = PKG / "source_assets/panels"
DATA_DIR = PKG / "source_assets/data"
LOG_DIR = ROOT / "logs/ydl_curated_20261215"

OUT_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

MM = 1 / 25.4
INK = "#182531"
MUTED = "#435463"
GRID = "#DDE4E9"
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

PERF_SIZES = (100, 1000, 5000)
PERF_COLORS = ("#4C5F7D", "#16847E", "#AF6621")
PERF_MARKERS = ("o", "s", "D")
STARTUP = {
    "jvm_cold_probe": "Cold JVM",
    "jvm_warm_probe": "Resident probe",
    "first_prepare_layout": "First layout",
    "first_cache_ready": "First cache ready",
    "first_cached_paint": "First cached frame",
}
INTERACTION = {
    "zoom_immediate_paint": "Zoom frame",
    "zoom_cache_ready": "Zoom cache ready",
    "hover_handler": "Hover handler",
    "hover_to_paint": "Hover frame",
    "stable_cache_paint": "Stable cache frame",
}
MEMORY = {
    "heap_after_layout": "Heap after layout",
    "heap_after_first_cache_and_paint": "Heap after cache",
    "heap_after_interaction": "Heap after interaction",
    "sampled_peak_working_set": "Peak working set",
}

F5_SIZES = (23, 57, 193)
F5_RATIOS = {"wide": "16:9", "square": "1:1", "tall": "9:16"}
F5_LAYOUTS = {
    "arch": "arch",
    "arch_align": "arch_align",
    "rect": "rect",
    "rect_align": "rect_align",
    "circ": "circ",
    "circ_align": "circ_align",
    "fan180": "180° circ",
}
F5_COLUMNS = (0, 1, 2, 3.19, 4.19, 5.19, 6.38, 7.38, 8.38)
F5_NEUTRAL = "#F1F4F6"
F5_MARKER = "#AE6C2A"
PERCENT_OVERLAP = LinearSegmentedColormap.from_list("overlap", (F5_NEUTRAL, "#F4DABA", "#975C34"))
PERCENT_ANGLE = LinearSegmentedColormap.from_list("angles", (F5_NEUTRAL, "#AEC6DC", "#355C7B"))
AREA_CMAP = LinearSegmentedColormap.from_list("area", ("#F2F9F5", "#B7D8C9", "#6DA993", "#246256"))
AREA_NORM = LogNorm(vmin=0.10, vmax=14)


def set_paper_style(font: str = "Arial", base_fontsize: float = 8.0, dpi: int = 300):
    """Publication-ready Matplotlib style with editable SVG/PDF text."""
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


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_tsv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def light_text(rgba):
    r, g, b = to_rgb(rgba)
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return "white" if lum < 0.48 else INK


def percentage(value: float) -> str:
    if value == 0:
        return "0"
    if abs(value - round(value)) < 1e-9:
        return f"{int(round(value))}"
    return f"{value:.1f}"


def load_performance_data():
    d = DATA_DIR / "Figure1_architecture_performance"
    timings = read_tsv(d / "timings.tsv")
    jvm_memory = read_tsv(d / "jvm-memory.tsv")
    working_set = read_tsv(d / "working-set-peaks.tsv")
    source_tables = {phase: timings for phase in (*STARTUP, *INTERACTION)}
    source_tables.update({
        phase: working_set if phase == "sampled_peak_working_set" else jvm_memory
        for phase in MEMORY
    })
    references = {
        row["phase"] + "/" + row["leaves"]: row
        for fname in ("timing-summary-ms.tsv", "memory-summary-mib.tsv")
        for row in read_tsv(d / fname)
    }
    result = {}
    for phase, table in source_tables.items():
        phase_data = {}
        for size in PERF_SIZES:
            size_rows = [row for row in table if int(row["leaves"]) == size and int(row["trial"]) > 0]
            if table is timings:
                rows = [row for row in size_rows if row["phase"] == phase]
                values = [float(row["ms"]) for row in rows]
            elif table is jvm_memory:
                rows = [row for row in size_rows if "heap_" + row["phase"] == phase]
                values = [int(row["heap_used_bytes"]) / 1024**2 for row in rows]
            else:
                rows = size_rows
                values = [int(row["sampled_peak_working_set_bytes"]) / 1024**2 for row in rows]
            runs = len({row["trial"] for row in rows})
            assert runs == 5 and values
            stats = dict(median=float(np.median(values)), min=min(values), max=max(values), runs=runs, samples=len(values))
            ref = references[f"{phase}/{size}"]
            for key, val in stats.items():
                assert np.isclose(val, float(ref[key]), rtol=1e-12, atol=1e-12)
            phase_data[size] = stats
        result[phase] = phase_data
    steady = [row for row in timings if int(row["trial"]) > 0 and row["phase"] in ("hover_to_paint", "stable_cache_paint")]
    zoom = [row for row in timings if int(row["trial"]) > 0 and row["phase"] == "zoom_cache_ready"]
    assert len(steady) == 600 and sum(int(row["base_draws"]) for row in steady) == 0
    assert len(zoom) == 60 and all(int(row["base_draws"]) == 1 for row in zoom)
    return result, dict(stable_frames=len(steady), stable_base_redraws=0, zoom_updates=len(zoom))


def load_arch_benchmark():
    d = DATA_DIR / "Figure5_arch_benchmark"
    manifest = read_json(d / "manifest.json")
    assert set(manifest["layouts"]) == set(F5_LAYOUTS) and tuple(manifest["trees"]) == F5_SIZES

    def sc(row):
        return int(row["size"]), row["layout"], row["ratio"]

    fixed = {sc(r): r for r in read_tsv(d / "fixed-with-rates.tsv")}
    minima = {sc(r): r for r in read_tsv(d / "minima.tsv")}
    search = defaultdict(list)
    for r in read_tsv(d / "area-search.tsv"):
        search[sc(r)].append(r)
    states = Counter(trial["status"] for rows in search.values() for trial in rows)
    assert states == {"cannot_fit": 273, "conflict": 972, "pass": 63}

    output = {}
    for key in itertools.product(F5_SIZES, F5_LAYOUTS, F5_RATIOS):
        row, minimum, cases = fixed[key], minima[key], search[key]
        drawn = [t for t in cases if t["status"] != "cannot_fit"]
        track_clip_trials = [t for t in drawn if int(t["tracks_clip_n"]) > 0]
        fixed_clipped = sum(int(row[f"{k}_clip_n"]) for k in ("labels", "tracks", "branches", "dashes"))
        output[key] = {
            "label_overlap_percent": float(row["ll_label_rate"]) * 100.0,
            "label_pairs": int(row["ll_pairs"]),
            "fixed_clipped_objects": fixed_clipped,
            "search_track_clip_trials": len(track_clip_trials),
            "min_area_px2": int(minimum["area"]),
            "nonhorizontal_percent": float(row["nonhorizontal_rate"]) * 100.0,
        }
    return output, {"search_trials": sum(states.values())}


def mm_axes(fig, fig_w, fig_h, x, y, w, h, invert_y=True):
    ax = fig.add_axes([x / fig_w, (fig_h - y - h) / fig_h, w / fig_w, h / fig_h])
    if invert_y:
        ax.set(xlim=(0, w), ylim=(h, 0))
        ax.set_axis_off()
    return ax


def draw_section_divider(fig, fig_w: float, fig_h: float, y_mm: float, x_mm: float = 4.0, w_mm: float = 172.0):
    """Draw a subtle full-width horizontal rule with guaranteed clean separation."""
    ax_sep = mm_axes(fig, fig_w, fig_h, x_mm, y_mm - 0.8, w_mm, 1.6)
    ax_sep.plot([0.0, w_mm], [0.8, 0.8], color=VEIL, lw=0.65, solid_capstyle="butt")
    return ax_sep


def draw_panel_header(ax, letter: str, title: str, x=0.0, y=1.8, size=8.7):
    ax.text(x, y, letter, fontsize=10.5, fontweight="bold", va="center", ha="left", color=INK)
    ax.text(x + 5.2, y, title, fontsize=size, fontweight="bold", va="center", ha="left", color=INK)


def autocrop_white(img: Image.Image, pad: int = 12, threshold: int = 248) -> Image.Image:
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


def draw_perf_strip(ax, letter: str, title: str, phases: dict, data: dict, memory=False):
    ax.text(-0.52 if not memory else -0.46, 1.14, letter, transform=ax.transAxes,
            fontsize=10.5, fontweight="bold", va="baseline", ha="left", color=INK)
    ax.text(-0.40 if not memory else -0.34, 1.14, title, transform=ax.transAxes,
            fontsize=8.4, fontweight="bold", va="baseline", ha="left", color=INK)
    offsets = (-0.22, 0.0, 0.22)
    keys = list(phases)
    for row, phase in enumerate(keys):
        for size, offset, color, marker in zip(PERF_SIZES, offsets, PERF_COLORS, PERF_MARKERS, strict=True):
            stats = data[phase][size]
            y = row + offset
            ax.hlines(y, stats["min"], stats["max"], color=color, linewidth=1.15, zorder=2)
            ax.scatter(stats["median"], y, s=19, marker=marker, color=color,
                       edgecolor="white", linewidth=0.35, zorder=3)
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
# FIGURE 1: Architecture, desktop interface & cached rendering performance
# ==============================================================================
def build_figure_1():
    perf, cache_counts = load_performance_data()
    fig_w, fig_h = 180.0, 182.0
    fig = plt.figure(figsize=(fig_w * MM, fig_h * MM), dpi=300)

    ax_a = mm_axes(fig, fig_w, fig_h, 4, 4, 172, 46.5)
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
         ["Plain R spec (saveRDS)", "ggplot-style '+' layers", "7 multitrack layouts", "interact(df) metadata"],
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

    ax_a.text(0.4, 44.0,
              "Unified layout engine bridges upstream desktop tree curation (MTV-GUI) with downstream scriptable annotation and interactive code recovery (MTV-yytree).",
              fontsize=6.5, color=MUTED, va="center")

    # Divider 1: >=5.0 mm clear below Panel a caption (48.0 mm) and >=5.5 mm clear above Panels b/c headers
    draw_section_divider(fig, fig_w, fig_h, y_mm=54.5)

    ax_b = mm_axes(fig, fig_w, fig_h, 4, 60.5, 102, 53.0)
    draw_panel_header(ax_b, "b", "MTV-GUI within the eGPS2 desktop workbench")
    gui_img = Image.open(SUPP_DIR / "S01_mtv_gui_workspace.png").convert("RGB")
    dx, dy, dw, dh = paste_contain(ax_b, gui_img, 0.5, 5.8, 100.5, 41.5, frame=True, frame_color=VEIL, lw=0.6)
    ax_b.text(0.5, dy + dh + 3.0,
              "Left: layout controls, Creative mode & JSONC settings. Right: interactive tree canvas.",
              fontsize=6.35, color=MUTED, va="center")

    ax_c = mm_axes(fig, fig_w, fig_h, 110, 60.5, 66, 53.0)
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

    # Divider 2: >=5.5 mm clear below Panels b/c (~112.1 mm) and >=6.0 mm clear above Panels d/e/f header top (~125.0 mm)
    draw_section_divider(fig, fig_w, fig_h, y_mm=118.5)

    ax_d = mm_axes(fig, fig_w, fig_h, 25.5, 132.5, 36.0, 32.0, invert_y=False)
    ax_e = mm_axes(fig, fig_w, fig_h, 86.0, 132.5, 36.0, 32.0, invert_y=False)
    ax_f = mm_axes(fig, fig_w, fig_h, 144.5, 132.5, 31.5, 32.0, invert_y=False)
    draw_perf_strip(ax_d, "d", "Startup & first draw", STARTUP, perf, memory=False)
    draw_perf_strip(ax_e, "e", "Interaction & cache", INTERACTION, perf, memory=False)
    draw_perf_strip(ax_f, "f", "JVM memory", MEMORY, perf, memory=True)

    ax_leg = mm_axes(fig, fig_w, fig_h, 4, 174.0, 172, 6.5)
    ax_leg.text(0.5, 3.2, "Leaves:", fontsize=6.9, fontweight="bold", va="center")
    for idx, (sz, col, mk) in enumerate(zip(PERF_SIZES, PERF_COLORS, PERF_MARKERS, strict=True)):
        lx = 15.0 + idx * 17.0
        ax_leg.plot([lx, lx + 4.0], [3.2, 3.2], color=col, lw=1.2)
        ax_leg.scatter(lx + 2.0, 3.2, s=18, marker=mk, color=col, edgecolor="white", lw=0.3, zorder=3)
        ax_leg.text(lx + 5.2, 3.2, f"{sz:,}", fontsize=6.8, va="center", color=INK)
    ax_leg.text(70.0, 3.2,
                "Medians and observed min–max ranges across 5 Windows offscreen runs (20-column heatmap).",
                fontsize=6.5, color=MUTED, va="center")

    return save_figure(fig, "figure_1")


# ==============================================================================
# FIGURE 2: Interactive graphical editing, R code recovery & JSONC reload
# ==============================================================================
def build_figure_2():
    f2_data = DATA_DIR / "Figure2_code_recovery_jsonc"
    events = read_json(f2_data / "events.json")
    pairs = {(row["zoom"], tuple(row["offset"])): row for row in events}
    max_snap_err = max(row[k] for row in events for k in ("start_error_px", "end_error_px"))

    fig_w, fig_h = 180.0, 190.0
    fig = plt.figure(figsize=(fig_w * MM, fig_h * MM), dpi=300)

    ax_a = mm_axes(fig, fig_w, fig_h, 4, 4, 96, 76)
    draw_panel_header(ax_a, "a", "Interactive preview with Snap To Point enabled")
    prev_img = Image.open(SUPP_DIR / "S03_bird_preview_snap_arrow.png").convert("RGB")
    dx, dy, dw, dh = paste_contain(ax_a, prev_img, 0.4, 5.5, 95.2, 64.5, frame=True)
    ax_a.text(0.4, dy + dh + 3.2,
              "Arrow snaps to Passeriformes tip; status bar tracks all 3 coordinate modes.",
              fontsize=6.3, color=MUTED, va="center")

    ax_b = mm_axes(fig, fig_w, fig_h, 103, 4, 73, 76)
    draw_panel_header(ax_b, "b", "Free-shape editor & generated R code")
    code_img = Image.open(SUPP_DIR / "S04_bird_editor_copy_code.png").convert("RGB")
    paste_contain(ax_b, code_img, 0.4, 5.5, 72.2, 54.0, frame=True)
    ax_b.add_patch(FancyBboxPatch((0.4, 61.5), 72.2, 12.2, boxstyle="round,pad=0.2,rounding_size=1.2",
                                  fc=TEAL_FILL, ec=TEAL, lw=0.65))
    ax_b.text(2.5, 65.5, "Fresh R replay of bird demonstration scene:", fontsize=6.65, fontweight="bold", color=TEAL_DARK)
    ax_b.text(2.5, 70.3, "0 of 1,291,500 RGB pixels differed from edited export.", fontsize=6.45, color=INK)

    # Divider: >=5.5 mm clear below Panels a/b and >=6.0 mm clear above Panels c/d
    draw_section_divider(fig, fig_w, fig_h, y_mm=84.5)

    ax_c = mm_axes(fig, fig_w, fig_h, 4, 90.5, 96, 95.5)
    draw_panel_header(ax_c, "c", "View-invariant snapping & pixel-exact R replay")

    ax_c.text(0.5, 8.2, "Snap off · distance to tip (logical px)", fontsize=6.7, fontweight="bold")
    ax_c.text(27.5, 12.7, "Pan offset (viewport px)", fontsize=6.25, color=MUTED, ha="center")
    zooms = (1.0, 1.25, 1.5)
    offsets = ((0, 0), (48, 36), (96, 72))
    col_x = (11.5, 23.0, 34.5)
    cw, ch = 10.8, 5.8
    ax_c.text(0.5, 16.9, "Zoom", fontsize=6.25, fontweight="bold")
    for cx, off in zip(col_x, offsets, strict=True):
        ax_c.text(cx + cw / 2, 16.9, f"({off[0]}, {off[1]})", fontsize=6.1, color=MUTED, ha="center")
    for r_idx, zm in enumerate(zooms):
        ry = 20.0 + r_idx * 6.5
        ax_c.text(0.5, ry + ch / 2, f"{zm:.2f}×", fontsize=6.35, va="center")
        for cx, off in zip(col_x, offsets, strict=True):
            val = pairs[(zm, off)]["snap_off_node_distance_px"]
            t = (val - 3.6) / 3.5
            bg = plt.cm.Blues(0.22 + 0.25 * t)
            ax_c.add_patch(Rectangle((cx, ry), cw, ch, fc=bg, ec="white", lw=0.7))
            ax_c.text(cx + cw / 2, ry + ch / 2, f"{val:.2f}", ha="center", va="center",
                      fontsize=6.5, fontweight="bold", color=INK)

    sx = 49.0
    ax_c.text(sx, 8.2, "Snap on & replay audit", fontsize=6.7, fontweight="bold")
    summary_rows = [
        ("9/9", f"views snapped (≤{max_snap_err:.2e} px)"),
        ("18/18", "Win & WSL2 replay fixtures passed"),
        ("27/27", "R replays byte-identical PNGs"),
        ("63/63", "PNG/SVG/PDF/PPTX size checks"),
    ]
    for i, (num, desc) in enumerate(summary_rows):
        yy = 13.9 + i * 6.8
        ax_c.text(sx, yy, num, fontsize=7.3, fontweight="bold", color=TEAL_DARK, va="center")
        ax_c.text(sx + 10.6, yy, desc, fontsize=5.85, color=INK, va="center")

    ax_c.plot([0.5, 95.0], [44.0, 44.0], color=VEIL, lw=0.55)
    ax_c.text(0.5, 50.2, "Matched crops at 1.50× zoom, offset (96, 72) px (byte-identical PNG pair)",
              fontsize=6.65, fontweight="bold")
    snap_img = Image.open(PANELS_DIR / "z150_p96_72_snapshot.png").convert("RGB").crop((128, 119, 357, 282))
    repl_img = Image.open(PANELS_DIR / "z150_p96_72_relative.png").convert("RGB").crop((128, 119, 357, 282))
    for lx, title, im in ((0.5, "Edited snapshot", snap_img), (48.5, "Fresh R replay", repl_img)):
        ax_c.text(lx + 22.8, 55.2, title, ha="center", va="center", fontsize=6.55, color=MUTED)
        paste_contain(ax_c, im, lx, 57.5, 45.6, 33.5, frame=True, frame_color=VEIL, lw=0.65)

    ax_d = mm_axes(fig, fig_w, fig_h, 103, 90.5, 73, 95.5)
    draw_panel_header(ax_d, "d", "MTV-GUI VOICE / JSONC parameter reload")

    ax_d.text(0.5, 8.2, "Dual-pane Advanced parameters editor (51 synced JSONC keys)",
              fontsize=6.2, fontweight="bold", color=INK)
    ed_img = Image.open(SUPP_DIR / "S08_mtv_gui_jsonc_editor.png").convert("RGB")
    paste_contain(ax_d, ed_img, 0.5, 10.8, 72.0, 31.2, frame=True, frame_color=VEIL, lw=0.6)

    ax_d.plot([0.5, 72.5], [46.5, 46.5], color=VEIL, lw=0.55)
    ax_d.text(0.5, 52.2, "11-tip primate tree: default vs reloaded JSONC snapshot",
              fontsize=6.25, fontweight="bold", color=INK)
    p_def = Image.open(SUPP_DIR / "S06_primates_default_display.png").convert("RGB")
    p_res = Image.open(SUPP_DIR / "S07_primates_jsonc_restored.png").convert("RGB")
    for lx, ttl, im in ((0.5, "Default settings", p_def), (37.5, "Reloaded from JSONC", p_res)):
        ax_d.text(lx + 17.4, 56.2, ttl, ha="center", va="center", fontsize=6.2, color=MUTED)
        paste_contain(ax_d, im, lx, 58.5, 34.8, 25.0, frame=True)

    ax_d.add_patch(FancyBboxPatch((0.5, 85.2), 72.0, 6.2, boxstyle="round,pad=0.18,rounding_size=1.0",
                                  fc=TEAL_FILL, ec=TEAL, lw=0.6))
    ax_d.text(36.5, 88.3,
              "Direct application vs JSONC reload: 0 / 1,343,680 px changed.",
              ha="center", va="center", fontsize=6.1, fontweight="bold", color=TEAL_DARK)

    return save_figure(fig, "figure_2")


# ==============================================================================
# FIGURE 3: Rich ggplot-style, free-form, and interactive annotations
# ==============================================================================
def build_figure_3():
    f3_data = DATA_DIR / "Figure3_annotations_comparison"
    panel_data = read_json(f3_data / "panel-data.json")

    fig_w, fig_h = 180.0, 198.0
    fig = plt.figure(figsize=(fig_w * MM, fig_h * MM), dpi=300)

    # Panel a: Full ggplot-style '+' rich-annotation showcase (example28 + human_test/run4)
    ax_a = mm_axes(fig, fig_w, fig_h, 4, 4, 83, 72.5)
    draw_panel_header(ax_a, "a", "Rich tree-anchored annotations (ggplot-style '+')", size=8.4)
    rich_img = autocrop_white(Image.open(PANELS_DIR / "rich_annotation_example28_run4.png"), pad=16)
    paste_contain(ax_a, rich_img, 0.4, 5.8, 82.2, 53.2, frame=True, frame_color=VEIL, lw=0.6)
    ax_a.add_patch(FancyBboxPatch((0.4, 60.6), 82.2, 10.6, boxstyle="round,pad=0.18,rounding_size=1.0",
                                  fc=CARD_BG, ec=VEIL, lw=0.55))
    ax_a.text(2.2, 64.0,
              "yytree(tree) + layout('slant') + leaf_label_render() + inner2leaf_highlight()",
              fontsize=5.35, fontweight="bold", color="#2E4059", va="center")
    ax_a.text(2.2, 68.3,
              "+ inner_node_annotation(rect/ellipse/triangle) + leaf_annotation_rect() + heatmap()",
              fontsize=5.25, color=MUTED, va="center")

    # Panel b: All nine free-form graphical primitives (free_*)
    ax_b = mm_axes(fig, fig_w, fig_h, 91, 4, 85, 72.5)
    draw_panel_header(ax_b, "b", "All nine free-form graphical primitives (free_*)", size=8.4)
    free_img = Image.open(SUPP_DIR / "S09_cyp_mito_nine_free_primitives.png").convert("RGB")
    paste_contain(ax_b, free_img, 0.4, 5.8, 84.2, 53.2, frame=True, frame_color=VEIL, lw=0.6)
    ax_b.text(0.4, 63.4,
              "Primitives shown: free_text, free_line, free_ellipse, free_bezier, free_bezier_ring,",
              fontsize=5.85, color=INK, va="center")
    ax_b.text(0.4, 67.6,
              "free_polygon, free_rectangle, free_arrow, and free_heatmap (editable SVG/PDF/PPTX).",
              fontsize=5.85, color=MUTED, va="center")

    # Divider: >=5.5 mm clear below Panels a/b and >=6.0 mm clear above Panels c/d
    draw_section_divider(fig, fig_w, fig_h, y_mm=81.5)

    # Panel c: Interactive Snap To Point & hover metadata cards (Leaf CYP11B1 + Internal MRCA Mammals from human_test/run7)
    ax_c = mm_axes(fig, fig_w, fig_h, 4, 87.5, 92, 106.5)
    draw_panel_header(ax_c, "c", "Interactive Snap To Point & hover cards via interact(df)", size=8.35)
    h1 = Image.open(SUPP_DIR / "S10_hover_card_CYP11B1_adrenal.png").convert("RGB")
    h2 = Image.open(PANELS_DIR / "run7_snap_mammals_gui.png").convert("RGB")
    ax_c.text(0.5, 8.2, "Leaf node · CYP11B1 (Adrenal median 4,988.05 TPM; log2 = 12.28)",
              fontsize=6.35, fontweight="bold", color=AMBER)
    paste_contain(ax_c, h1, 0.5, 10.6, 91.0, 42.2, frame=True)
    ax_c.text(0.5, 57.6, "Internal MRCA · Mammals (Show Crosshair + Snap To Point GUI)",
              fontsize=6.35, fontweight="bold", color=TEAL_DARK)
    paste_contain(ax_c, h2, 0.5, 60.0, 91.0, 43.2, frame=True)

    # Panel d: Cross-tool task coverage (T1–T4)
    ax_d = mm_axes(fig, fig_w, fig_h, 100, 87.5, 76, 106.5)
    draw_panel_header(ax_d, "d", "Cross-tool task coverage (T1–T4)", size=8.4)
    tool_data = panel_data["task_matrix"]
    fills = {"V": "#D3EBE7", "V*": "#D3EBE7", "P": "#F4E4D0", "T": "#EEF1F4", "—": "#FFFFFF"}
    tcols = {"V": TEAL_DARK, "V*": TEAL_DARK, "P": "#844F1F", "T": MUTED, "—": MUTED}
    col_x = (36.5, 47.0, 57.5, 68.0)
    for i, cx in enumerate(col_x, 1):
        ax_d.text(cx, 9.6, f"T{i}", ha="center", va="center", fontsize=7.5, fontweight="bold")
    for r_idx, tool in enumerate(tool_data):
        ry = 17.0 + r_idx * 7.2
        lbl = tool["label"].replace("yytree / MTV-GUI", "MTV-yytree / GUI")
        ax_d.text(0.5, ry, lbl, va="center", fontsize=6.7, fontweight="bold" if r_idx == 0 else "normal")
        for cx, st, mk in zip(col_x, tool["status"], tool["markers"], strict=True):
            ax_d.add_patch(Rectangle((cx - 4.7, ry - 2.9), 9.4, 5.8,
                                     facecolor=fills[st], edgecolor=GRID if st == "—" else "none", lw=0.55))
            ax_d.text(cx, ry, st + mk, ha="center", va="center", fontsize=6.7, fontweight="bold", color=tcols[st])

    ax_d.plot([0.5, 74.5], [82.0, 82.0], color=VEIL, lw=0.55)
    notes = [
        "T1: multitrack annotation   T2: cross-session replay",
        "T3: data/layout revision    T4: tree edit & transfer",
        "V Verified   P Partial   T Pending   — Out of scope",
        "* Prewritten ggtree layers or custom TreeViewer scripts",
        "† FigTree Selected Subtree  ‡ TreeViewer CLI / calibrated",
    ]
    for idx, line in enumerate(notes):
        ax_d.text(0.5, 87.5 + idx * 3.8, line, fontsize=5.85, color=MUTED if idx >= 3 else INK, va="center")

    return save_figure(fig, "figure_3")


# ==============================================================================
# FIGURE 4: Creative mode in MTV-GUI + 29-layout gallery (Alpha & Beta spirals!)
# ==============================================================================
def build_figure_4():
    f4_data = DATA_DIR / "Figure4_creative_mode_layouts"
    trace_geom = read_tsv(f4_data / "trace.tsv")[0]
    trace_nwk = read_json(f4_data / "trace-newick-check.json")

    fig_w, fig_h = 180.0, 250.0
    fig = plt.figure(figsize=(fig_w * MM, fig_h * MM), dpi=300)

    # Panel a: Creative mode in MTV-GUI
    ax_a = mm_axes(fig, fig_w, fig_h, 4, 4, 172, 51.5)
    draw_panel_header(ax_a, "a", "Creative mode in MTV-GUI: interactive tree building & reference tracing")

    cm_img = Image.open(SUPP_DIR / "S12_creative_mode_node_menu.png").convert("RGB")
    cm_h = 41.0
    cm_w = min(78.0, cm_h * cm_img.width / cm_img.height)
    paste_contain(ax_a, cm_img, 0.4, 5.6, cm_w, cm_h, frame=True, frame_color=VEIL, lw=0.6)
    ax_a.text(0.4, 49.4,
              "Blue toggle enables Creative mode; right-click edits nodes; Ctrl-drag shifts multiple branches.",
              fontsize=5.8, color=MUTED, va="center")

    rx = cm_w + 5.0
    rw = 171.6 - rx
    ctrl_img = Image.open(PANELS_DIR / "creative_load_btn.png").convert("RGB").crop((61, 202, 286, 237))
    paste_contain(ax_a, ctrl_img, rx, 5.8, 37.5, 6.8, frame=False)
    ax_a.plot([rx + 41.0, rx + 46.0], [7.8, 7.8], color="#9EBDD7", lw=2.0)
    ax_a.text(rx + 47.4, 7.8, "Reference image", fontsize=6.15, va="center")
    ax_a.plot([rx + 41.0, rx + 46.0], [10.9, 10.9], color=INK, lw=1.0)
    ax_a.text(rx + 47.4, 10.9, "Editable tree", fontsize=6.15, va="center")

    trace_crop = (144, 0, 735, 144)
    box_w = (rw - 2.4) / 2.0
    for idx_t, (key, ttl) in enumerate((("before", "Before drag"), ("after", "After drag"))):
        tx = rx + idx_t * (box_w + 2.4)
        ax_a.text(tx, 15.6, ttl, fontsize=6.35, fontweight="bold")
        tim = Image.open(PANELS_DIR / f"trace_{key}.png").convert("RGB").crop(trace_crop)
        tdx, tdy, tdw, tdh = paste_contain(ax_a, tim, tx, 17.4, box_w, 13.8, frame=True)
        gx = tdx + tdw * (float(trace_geom["goal_x"]) - trace_crop[0]) / tim.width
        gy = tdy + tdh * float(trace_geom["y"]) / tim.height
        ax_a.add_patch(Circle((gx, gy), 0.72, facecolor="none", edgecolor=ROSE, lw=0.85, zorder=6))
        ax_a.text(gx + 1.3, gy + 0.1, "A", fontsize=6.1, fontweight="bold", color=ROSE, va="center", zorder=6)

    ax_a.add_patch(FancyBboxPatch((rx, 32.6), rw, 14.0, boxstyle="round,pad=0.22,rounding_size=1.2",
                                  fc=TEAL_FILL, ec=TEAL, lw=0.6))
    ax_a.text(rx + 2.0, 36.2,
              f"• Four-tip trace: Tip A within {float(trace_geom['error_px']):.2f} px; length {trace_nwk['initial_length']:.2f} → {trace_nwk['edited_length']:.4f} (target {trace_nwk['target_length']:.2f});",
              fontsize=5.75, fontweight="bold", color=TEAL_DARK, va="center")
    ax_a.text(rx + 4.0, 39.8,
              "topology and all 5 other branches preserved (fixture-loaded reference).",
              fontsize=5.65, color=MUTED, va="center")
    ax_a.text(rx + 2.0, 43.8,
              "• 23-tip bird restoration: Ciconiiformes re-inserted to Newick (23/23 matched, max err 0.0063).",
              fontsize=5.65, color=INK, va="center")

    # Divider 1: >=5.0 mm clear below Panel a and >=5.5 mm clear above Panel b
    draw_section_divider(fig, fig_w, fig_h, y_mm=59.5)

    # Panel b: MTV-GUI representative gallery (2x5) with BOTH 256-tip Alpha spiral & Beta spiral side-by-side!
    ax_b = mm_axes(fig, fig_w, fig_h, 4, 65.5, 172, 93.5)
    draw_panel_header(ax_b, "b", "MTV-GUI layout families (representative examples from 22 desktop layouts)")

    gui_items = [
        ("Rect phylogram", SUPP_DIR / "S22_gui_rect_phylo_left.png"),
        ("Rect aligned", SUPP_DIR / "S23_gui_rect_phylo_align2tip.png"),
        ("Circular aligned", SUPP_DIR / "S29_gui_outer_cir_phylo_aligned.png"),
        ("Inward circular", SUPP_DIR / "S32_gui_inner_cir_clado.png"),
        ("Arch (half-stadium)", SUPP_DIR / "S33_gui_arch_rect_half_circle.png"),
        ("Alpha spiral (256 tips)", PANELS_DIR / "spiral_256_alpha.png"),
        ("Beta spiral (256 tips)", PANELS_DIR / "spiral_256_beta.png"),
        ("Slant cladogram", SUPP_DIR / "S36_gui_slant_cladogram.png"),
        ("Unrooted equal-daylight", SUPP_DIR / "S39_gui_unrooted_equal_daylight_phylo.png"),
        ("Unrooted N-body", SUPP_DIR / "S41_gui_unrooted_nbody_phylo.png"),
    ]
    cell_w, cell_h = 33.2, 39.2
    gap_x, gap_y = 1.5, 3.8
    for idx, (ttl, path) in enumerate(gui_items):
        r, c = divmod(idx, 5)
        cx = 0.2 + c * (cell_w + gap_x)
        cy = 5.8 + r * (cell_h + gap_y)
        is_spiral = "spiral" in ttl.lower()
        ax_b.add_patch(Rectangle((cx, cy), cell_w, cell_h, fc="white", ec=VEIL, lw=0.6, zorder=1))
        ax_b.add_patch(Rectangle((cx, cy), cell_w, 5.2, fc=TEAL_FILL if is_spiral else CARD_BG, ec="none", zorder=2))
        ax_b.text(cx + cell_w / 2, cy + 2.7, ttl, ha="center", va="center",
                  fontsize=6.15, fontweight="bold", color=TEAL_DARK if is_spiral else INK, zorder=4)
        im = autocrop_white(Image.open(path), pad=16)
        paste_contain(ax_b, im, cx + 0.8, cy + 5.6, cell_w - 1.6, cell_h - 6.3, frame=False, zorder=3)

    ax_b.text(0.2, 91.2,
              "Same 23-tip bird-order demonstration tree (4 clade colors) plus 256-tip 3-turn Alpha and Beta spirals. Full 22-layout atlas in Supp. Figs. S22–S42.",
              fontsize=6.1, color=MUTED, va="center")

    # Divider 2: >=5.0 mm clear below Panel b caption and >=5.5 mm clear above Panel c
    draw_section_divider(fig, fig_w, fig_h, y_mm=163.0)

    # Panel c: MTV-yytree all 7 multitrack layouts
    ax_c = mm_axes(fig, fig_w, fig_h, 4, 169.0, 172, 78.0)
    draw_panel_header(ax_c, "c", "MTV-yytree scriptable multitrack layouts (all 7 layouts with aligned tracks)")

    yy_row1 = [
        ("rect", SUPP_DIR / "S43_yytree_rect.png"),
        ("rect_align", SUPP_DIR / "S44_yytree_rect_align.png"),
        ("circ", SUPP_DIR / "S45_yytree_circ.png"),
        ("circ_align", SUPP_DIR / "S46_yytree_circ_align.png"),
    ]
    yy_row2 = [
        ("arch", SUPP_DIR / "S47_yytree_arch.png"),
        ("arch_align", SUPP_DIR / "S48_yytree_arch_align.png"),
        ("slant (right, default)", SUPP_DIR / "S49_yytree_slant_right.png"),
    ]
    cw4, ch4 = 41.8, 32.0
    gx4, gy4 = 1.6, 3.2
    for c, (ttl, path) in enumerate(yy_row1):
        cx = 0.2 + c * (cw4 + gx4)
        cy = 5.8
        ax_c.add_patch(Rectangle((cx, cy), cw4, ch4, fc="white", ec=VEIL, lw=0.6, zorder=1))
        ax_c.add_patch(Rectangle((cx, cy), cw4, 5.0, fc=BLUE_FILL, ec="none", zorder=2))
        ax_c.text(cx + cw4 / 2, cy + 2.6, ttl, ha="center", va="center",
                  fontsize=6.4, fontweight="bold", color="#2E4059", zorder=4)
        im = autocrop_white(Image.open(path), pad=16)
        paste_contain(ax_c, im, cx + 0.8, cy + 5.4, cw4 - 1.6, ch4 - 6.1, frame=False, zorder=3)

    for c, (ttl, path) in enumerate(yy_row2):
        cx = 0.2 + c * (cw4 + gx4)
        cy = 5.8 + ch4 + gy4
        ax_c.add_patch(Rectangle((cx, cy), cw4, ch4, fc="white", ec=VEIL, lw=0.6, zorder=1))
        ax_c.add_patch(Rectangle((cx, cy), cw4, 5.0, fc=TEAL_FILL if "arch" in ttl else BLUE_FILL, ec="none", zorder=2))
        ax_c.text(cx + cw4 / 2, cy + 2.6, ttl, ha="center", va="center", fontsize=6.4, fontweight="bold",
                  color=TEAL_DARK if "arch" in ttl else "#2E4059", zorder=4)
        im = autocrop_white(Image.open(path), pad=16)
        paste_contain(ax_c, im, cx + 0.8, cy + 5.4, cw4 - 1.6, ch4 - 6.1, frame=False, zorder=3)

    cx = 0.2 + 3 * (cw4 + gx4)
    cy = 5.8 + ch4 + gy4
    ax_c.add_patch(Rectangle((cx, cy), cw4, ch4, fc="white", ec=VEIL, lw=0.6, zorder=1))
    ax_c.add_patch(Rectangle((cx, cy), cw4, 5.0, fc=BLUE_FILL, ec="none", zorder=2))
    ax_c.text(cx + cw4 / 2, cy + 2.6, "slant rotated (down / left / up)", ha="center", va="center",
              fontsize=6.05, fontweight="bold", color="#2E4059", zorder=4)
    sub_slant = [
        ("down", SUPP_DIR / "S50_yytree_slant_down.png", cx + 0.8, cy + 5.5, 19.6, 12.4),
        ("left", SUPP_DIR / "S51_yytree_slant_left.png", cx + 21.4, cy + 5.5, 19.6, 12.4),
        ("up", SUPP_DIR / "S52_yytree_slant_up.png", cx + 10.6, cy + 18.6, 20.6, 12.4),
    ]
    for sttl, spath, sx, sy, sw, sh in sub_slant:
        im = autocrop_white(Image.open(spath), pad=14)
        paste_contain(ax_c, im, sx, sy, sw, sh, frame=True, frame_color="#E4EBF0", lw=0.45, zorder=3)
        ax_c.text(sx + 0.8, sy + 1.0, sttl, fontsize=5.1, fontweight="bold", color=MUTED, va="top", zorder=5)

    ax_c.text(0.2, 75.8,
              "All MTV-yytree layouts natively support tip-matched categorical and heatmap tracks; slant rotates tips and tracks upright across 4 orientations (Supp. Figs. S43–S52).",
              fontsize=6.05, color=MUTED, va="center")

    return save_figure(fig, "figure_4")


# ==============================================================================
# FIGURE 5: Arch layout mathematical geometry & 63-scene quantitative evaluation
# ==============================================================================
def build_figure_5():
    records, summary = load_arch_benchmark()
    fig_w, fig_h = 180.0, 218.0
    fig = plt.figure(figsize=(fig_w * MM, fig_h * MM), dpi=300)

    ax_a = mm_axes(fig, fig_w, fig_h, 4, 4, 172, 56.5)
    draw_panel_header(ax_a, "a", "Parametric half-stadium arch geometry and shoulder transition")

    ax_a.add_patch(Rectangle((0.5, 6.5), 84.5, 48.0, fc=CARD_BG, ec=VEIL, lw=0.6, zorder=1))
    xc, y_top, R, h = 42.5, 16.5, 11.8, 20.5
    yc = y_top + R
    y_bot = yc + h

    ax_a.plot([xc - R, xc - R], [y_bot, yc], color=TEAL, lw=1.4, zorder=3)
    ax_a.plot([xc + R, xc + R], [yc, y_bot], color=TEAL, lw=1.4, zorder=3)
    theta = np.linspace(np.pi, 0.0, 120)
    ax_a.plot(xc + R * np.cos(theta), yc - R * np.sin(theta), color=TEAL, lw=1.4, zorder=3)

    r_in = 7.2
    ax_a.plot([xc - r_in, xc - r_in], [y_bot, yc], color=BLUE, lw=0.75, ls="--", alpha=0.8, zorder=2)
    ax_a.plot([xc + r_in, xc + r_in], [yc, y_bot], color=BLUE, lw=0.75, ls="--", alpha=0.8, zorder=2)
    ax_a.plot(xc + r_in * np.cos(theta), yc - r_in * np.sin(theta), color=BLUE, lw=0.75, ls="--", alpha=0.8, zorder=2)

    ax_a.plot([xc, xc], [y_bot, yc], color=ROSE, lw=1.5, zorder=4)
    ax_a.scatter([xc], [yc], s=14, color=ROSE, zorder=5)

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

    d1 = Image.open(SUPP_DIR / "S54_cyp57_arch_shoulder_detail.png").convert("RGB")
    d2 = Image.open(SUPP_DIR / "S55_cyp57_arch_align_shoulder_detail.png").convert("RGB")
    for lx, ttl, im in ((89.0, "CYP57 shoulder · arch", d1), (131.5, "CYP57 shoulder · arch_align", d2)):
        ax_a.text(lx + 19.8, 8.2, ttl, ha="center", va="center", fontsize=6.6, fontweight="bold", color=INK)
        paste_contain(ax_a, im, lx, 10.2, 39.6, 44.3, frame=True, frame_color=VEIL, lw=0.65)

    # Divider: >=5.5 mm clear below Panel a (~58.5 mm) and >=6.0 mm clear above Panels b/c header top (~70.5 mm)
    draw_section_divider(fig, fig_w, fig_h, y_mm=64.0)

    layout_keys = list(F5_LAYOUTS)
    ratio_keys = list(F5_RATIOS)

    def setup_matrix_axis(x, y_top_mm, w, h_mm, letter, title, note):
        ax = mm_axes(fig, fig_w, fig_h, x, y_top_mm, w, h_mm, invert_y=False)
        start, top = -18.0 / w, 1.26
        ax.text(start, top, letter, transform=ax.transAxes, fontsize=10.5, fontweight="bold", va="baseline")
        ax.annotate(title, (start, top), xycoords="axes fraction", xytext=(13, 0), textcoords="offset points",
                    fontsize=8.5, fontweight="bold", va="baseline", annotation_clip=False)
        ax.text(start, -0.115, note, transform=ax.transAxes, color=MUTED, fontsize=6.45)
        col_tr = blended_transform_factory(ax.transData, ax.transAxes)
        for grp, leaves in enumerate(F5_SIZES):
            ax.text(F5_COLUMNS[3 * grp + 1], 1.12, f"{leaves} leaves", transform=col_tr,
                    ha="center", fontsize=7.35, fontweight="bold")
            for idx, rlbl in enumerate(F5_RATIOS.values()):
                ax.text(F5_COLUMNS[3 * grp + idx], 1.04, rlbl, transform=col_tr,
                        ha="center", fontsize=6.45, color=MUTED)
        ax.set(xlim=(-0.5, F5_COLUMNS[-1] + 0.5), ylim=(6.5, -0.5), xticks=[],
               yticks=range(7), yticklabels=list(F5_LAYOUTS.values()))
        ax.tick_params(axis="y", length=0, pad=4, labelsize=6.9)
        for sp in ax.spines.values():
            sp.set_visible(False)
        return ax

    def paint_cells(ax, key_fn, cmap, norm, text_fn, flag_fn=None):
        for r_idx, layout in enumerate(layout_keys):
            for s_idx, size in enumerate(F5_SIZES):
                for a_idx, ratio in enumerate(ratio_keys):
                    rec = records[(size, layout, ratio)]
                    cx = F5_COLUMNS[3 * s_idx + a_idx]
                    val = key_fn(rec)
                    bg = cmap(norm(val))
                    ax.add_patch(Rectangle((cx - 0.455, r_idx - 0.42), 0.91, 0.84,
                                           facecolor=bg, edgecolor="white", linewidth=0.75))
                    ax.text(cx, r_idx, text_fn(rec), ha="center", va="center",
                            fontsize=6.35, fontweight="bold" if val > 0 and norm.vmin == 0 else "normal",
                            color=light_text(bg), linespacing=0.98)
                    if flag_fn and flag_fn(rec):
                        ax.scatter(cx + 0.30, r_idx - 0.25, s=8.5, color=F5_MARKER, edgecolor="white", lw=0.35, zorder=4)

    mw, mh = 62.0, 44.0
    ax_b = setup_matrix_axis(23.5, 85.5, mw, mh, "b", "Leaf labels affected by overlap (%)",
                             "Parentheses show intersecting label pairs (1.44 × 10⁶ px²).")
    paint_cells(ax_b, lambda r: r["label_overlap_percent"], PERCENT_OVERLAP, mpl.colors.Normalize(0, 100),
                lambda r: f"{percentage(r['label_overlap_percent'])}\n({r['label_pairs']})" if r["label_pairs"] else "0")

    ax_c = setup_matrix_axis(113.0, 85.5, mw, mh, "c", "Clipped objects on the fixed canvas",
                             "Amber dots mark 1 track-clipping trial during grid search.")
    paint_cells(ax_c, lambda r: r["fixed_clipped_objects"] + (15 if r["search_track_clip_trials"] else 0),
                PERCENT_OVERLAP, mpl.colors.Normalize(0, 100), lambda r: str(r["fixed_clipped_objects"]),
                flag_fn=lambda r: r["search_track_clip_trials"] > 0)

    ax_d = setup_matrix_axis(23.5, 156.5, mw, mh, "d", "Minimum qualifying area (10⁶ px²)",
                             "First zero-overlap, zero-clipping grid size (log shading).")
    paint_cells(ax_d, lambda r: r["min_area_px2"] / 1e6, AREA_CMAP, AREA_NORM,
                lambda r: f"{r['min_area_px2'] / 1e6:.2f}")

    ax_e = setup_matrix_axis(113.0, 156.5, mw, mh, "e", "Nonhorizontal leaf labels (%)",
                             "Labels oriented more than 1° from horizontal (modulo 180°).")
    paint_cells(ax_e, lambda r: r["nonhorizontal_percent"], PERCENT_ANGLE, mpl.colors.Normalize(0, 100),
                lambda r: percentage(r["nonhorizontal_percent"]))

    ax_ft = mm_axes(fig, fig_w, fig_h, 4, 210.0, 172, 5.5)
    ax_ft.text(0.5, 2.8,
               f"63 fixed-area scenes (1.44 × 10⁶ px²; Arial 12 px, 24 px margins, two 16 px tracks) and {summary['search_trials']:,} area-search trials across 3 trees and 3 aspect ratios.",
               fontsize=6.4, color=MUTED, va="center")

    return save_figure(fig, "figure_5")


# ==============================================================================
# FIGURE 6: Human CYP57 superfamily case study (pure vector PDF + SVG + JPG)
# ==============================================================================
def build_figure_6():
    src_svg = PANELS_DIR / "figure_6_master.svg"
    src_pdf = PANELS_DIR / "figure_6_master.pdf"
    src_jpg = PANELS_DIR / "figure_6_master.jpg"
    assert src_svg.exists() and src_pdf.exists() and src_jpg.exists(), "Local figure_6_master assets missing"
    dst_svg = OUT_DIR / "figure_6.svg"
    dst_pdf = OUT_DIR / "figure_6.pdf"
    dst_jpg = OUT_DIR / "figure_6.jpg"
    shutil.copy2(src_svg, dst_svg)
    shutil.copy2(src_jpg, dst_jpg)
    with fitz.open(src_pdf) as doc:
        page = doc[0]
        for link in list(page.get_links()):
            page.delete_link(link)
        doc.save(dst_pdf, garbage=4, deflate=True)
    return dst_svg, dst_pdf, dst_jpg


def main():
    set_paper_style(font="Arial", base_fontsize=8.0, dpi=300)
    manifest = {}
    for name, fn in (
        ("figure_1", build_figure_1),
        ("figure_2", build_figure_2),
        ("figure_3", build_figure_3),
        ("figure_4", build_figure_4),
        ("figure_5", build_figure_5),
        ("figure_6", build_figure_6),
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
    (LOG_DIR / "figures_v6_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

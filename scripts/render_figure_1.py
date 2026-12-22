"""Assemble the workflow and evidence for Figure 1 from local records."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle
from PIL import Image

from render_figure_4 import C5, INK, MM, MUTED, ROOT, read_json, read_tsv, replay_counts, set_paper_style
from render_figure_1_workflow import main as parse_workflow


WIDTH, HEIGHT = 180, 171
VEIL = "#E4E9EE"
TEAL = "#226C61"
ARCHIVE = ROOT / "temp/figure_3/20261211"
TRACE_CONTROLS = ROOT / "temp/creative-mode/available.png"
ZOOMS = (1.0, 1.25, 1.5)
OFFSETS = ((0, 0), (48, 36), (96, 72))


def label(ax, x, y, content, size=7.4, bold=False, color=INK, align="left", **kwargs):
    return ax.text(x, y, content, fontsize=size, va="center", ha=align,
                   fontweight="bold" if bold else "normal", color=color, **kwargs)


def panel(figure, letter, title, x, y, w, h):
    ax = figure.add_axes((x / WIDTH, (HEIGHT - y - h) / HEIGHT, w / WIDTH, h / HEIGHT))
    ax.set(xlim=(0, w), ylim=(h, 0))
    ax.set_axis_off()
    label(ax, 0, 1.6, letter, 11, True, gid="panel-label")
    label(ax, 6.5, 1.6, title, 9, True)
    return ax


def paste(ax, image, x, y, width, frame=False):
    height = width * image.height / image.width
    ax.imshow(image, extent=(x, x + width, y + height, y), aspect="auto", interpolation="none")
    if frame:
        ax.add_patch(Rectangle((x, y), width, height, facecolor="none", edgecolor=VEIL, lw=0.55))
    return height


def workflow(ax, mermaid, replay):
    # The official Mermaid parser supplies all nodes, links, and labels.
    # Fix their physical positions to match the manuscript's panel width.
    boxes = {"desktop": (0.2, 28.0), "compose": (43.2, 32.6),
             "preview": (92.5, 28.5), "replay": (146.5, 23.3)}
    assert set(boxes) == set(mermaid["nodes"])
    for identifier, node in mermaid["nodes"].items():
        x, w = boxes[identifier]
        role, detail = node["text"].split("<br/>")
        styles = dict(item.split(":", 1) for item in mermaid["styles"][node["classes"][0]]["styles"])
        ax.add_patch(Rectangle((x, 10.1), w, 13.5, fc=styles["fill"], ec=styles["stroke"], lw=0.75))
        label(ax, x + w/2, 14.5, role, 8.0, True, align="center")
        label(ax, x + w/2, 19.6, detail, 6.9, align="center")
    assert len(mermaid["edges"]) == 3
    for edge in mermaid["edges"]:
        assert edge["type"] == "arrow_point"
        left, w = boxes[edge["start"]]
        right = boxes[edge["end"]][0]
        start, end = left + w + 1.1, right - 1.1
        manual = "manually" in edge["text"]
        ax.add_patch(FancyArrowPatch((start, 17.7), (end, 17.7), arrowstyle="-|>",
                                     mutation_scale=8.5, lw=0.9, color=TEAL if manual else MUTED,
                                     linestyle="--" if manual else "-", shrinkA=0, shrinkB=0))
        text = edge["text"].replace(" code manually", " code\nmanually")
        label(ax, (start + end)/2, 11.1 if manual else 13.45, text, 6.7, manual,
              color=TEAL if manual else MUTED, align="center", linespacing=1.15)
    win, wsl = (replay[name][0] for name in ("Windows", "WSL2"))
    label(ax, 0, 31, "C1 replay checks", 7.3, True)
    label(ax, 28, 31, f"{win[0]}/{win[1]} Windows and {wsl[0]}/{wsl[1]} WSL2 fixtures passed "
          "R execution, layer checks and pixel comparison.", 7.3, color=MUTED)
    ax.axhline(37.4, color=VEIL, linewidth=0.65)


def annotations(ax, panel_data):
    verified = panel_data["panels"]["a"]
    counts = verified["cells"]
    assert verified["leaves"] == 57 and counts == {"Clan": 57, "Location": 57, "Substrate": 57, "Expression": 456}
    crop = (165, 885, 969, 1086)
    image = Image.open(ARCHIVE / "replayed.png").convert("RGB").crop(crop)
    left, top, w = 0.25, 16.0, 80
    paste(ax, image, left, top, w)
    mapped = lambda coord: left + w * (coord - crop[0]) / (crop[2] - crop[0])
    # Endpoints of the contiguous category and tissue blocks in the source SVG.
    for start, end, description, align in [(759, 813, "3 categories", "right"),
                                           (821, 965, "8 tissues", "center")]:
        x1, x2 = mapped(start), mapped(end)
        label(ax, (x1 + x2)/2 if align == "center" else x2 - 0.1, 10.1,
              description, 6.9, True, align=align)
        ax.plot([x1, x2], [12.6, 12.6], color=MUTED, lw=0.65)
    ax.plot([mapped(198), mapped(198), 22.0], [22.08, 12.6, 12.6], color="#B98B26", lw=0.65)
    label(ax, 4, 9.9, "Mitochondrial MRCA", 7.0, True, color="#775A1C")
    label(ax, 0.25, 43, "Clan, location and substrate precede the expression tracks.", 7.2, color=MUTED)
    label(ax, 0.25, 48, "GTEx v10  log2(TPM + 1)", 7.2, True)
    palette = read_json(Path("logs/figure_3/20261211/inputs.json"))["heat_palette"]
    for index, color in enumerate(palette):
        swatch = 21 / len(palette)
        ax.add_patch(Rectangle((45 + index * swatch, 47.0), swatch + 0.022, 2.05, fc=color, ec="none"))
    label(ax, 43.8, 48, "0", 6.7, align="right")
    label(ax, 67.1, 48, "12.28", 6.7)
    label(ax, 0.25, 54.0, "CYP57 detail · full annotation and tissue order in Fig. 3", 7.1, color=MUTED)
    return crop


def tracing(ax, work, geometry, newick):
    controls_crop = (61, 202, 286, 237)
    control = Image.open(TRACE_CONTROLS).convert("RGB").crop(controls_crop)
    paste(ax, control, 0, 6.2, 44.5)
    ax.plot([49.4, 53.9], [8.9, 8.9], color="#9EBDD7", lw=2.0)
    label(ax, 55.2, 8.9, "Reference image", 6.9)
    ax.plot([49.4, 53.9], [12.4, 12.4], color=INK, lw=1)
    label(ax, 55.2, 12.4, "Editable tree", 6.9)

    crop = (144, 0, 735, 144)
    for plot_x, key, title in [(0, "before", "Before drag"), (42, "after", "After drag")]:
        label(ax, plot_x, 19.0, title, 7.4, True)
        image = Image.open(work / f"trace-{key}.png").convert("RGB").crop(crop)
        paste(ax, image, plot_x, 22.5, 38.5, frame=True)
        x = plot_x + 38.5 * (float(geometry["goal_x"]) - crop[0]) / image.width
        y = 22.5 + 38.5 * float(geometry["y"]) / image.width
        ax.add_patch(Circle((x, y), 0.6, facecolor="none", edgecolor="#9D3149", lw=0.85))
        label(ax, x + 1.3, y + 0.15, "A", 6.8, True, color="#9D3149")

    label(ax, 0, 36.8, f"Tip A ended {float(geometry['error_px']):.2f} px from its target.", 7.3, True)
    label(ax, 0, 42.1, f"Newick branch length   {newick['initial_length']:.2f} to "
          f"{newick['edited_length']:.4f}   (target {newick['target_length']:.2f})", 7.2)
    label(ax, 0, 47.6, f"Same four-tip topology and {newick['unchanged_branches']} other branch lengths.", 7.1, color=MUTED)
    label(ax, 0, 53.6, "Fixture-loaded image. Clipboard and operator timing pending.", 6.8, color=MUTED)
    return {"controls": controls_crop, "trace": crop}


def c5_data():
    events = read_json(C5 / "events.json")
    pairs = {(row["zoom"], tuple(row["offset"])): row for row in events}
    assert len(events) == len(pairs) == 9
    assert set(pairs) == {(zoom, offset) for zoom in ZOOMS for offset in OFFSETS}
    assert all(event["snap_off_mouse_error_px"] == 0 for event in events)
    errors = [row[key] for row in events for key in ("start_error_px", "end_error_px")]
    assert len(errors) == 18 and max(errors) < 1e-9
    exports = read_tsv(C5 / "export-dimensions.tsv")
    assert len(exports) == 63
    dimensions = (("snapshot PNG", "px", 1000, 800), ("SVG", "px", 1000, 800),
                  ("PDF MediaBox", "pt", 1000, 800), ("PPTX slide", "EMU", 12_700_000, 10_160_000),
                  *((f"replay PNG {mode}", "px", 1000, 800) for mode in ("percent", "relative", "pixel")))
    for event in events:
        measurements = [r for r in exports if r["scenario"] == event["id"]]
        assert {(r["format"], r["unit"], int(r["width"]), int(r["height"])) for r in measurements} == set(dimensions)
    replay = read_tsv(C5 / "r-replay.tsv")
    assert len(replay) == 27 and all(r["rds_equal"] == r["base_equal"] == r["style_equal"] == "TRUE" for r in replay)
    return pairs, max(errors), len(replay), len(exports)


def navigation(ax, pairs, error, matches, exports):
    label(ax, 0, 8.1, "Snapping off · distance to target tip (logical px)", 7.4, True)
    label(ax, 49.3, 13.4, "Pan offset (view px)", 7, color=MUTED, align="center")
    label(ax, 0, 20.1, "Zoom", 7.0, True)
    for col, offset in enumerate(OFFSETS):
        x = 19.0 + col * 21.0
        label(ax, x + 10.0, 20.1, f"({offset[0]}, {offset[1]})", 7.0, align="center")
        for row, zoom in enumerate(ZOOMS):
            y = 23.7 + row * 6.55
            value = pairs[zoom, offset]["snap_off_node_distance_px"]
            color = mpl.colormaps["Blues"](0.09 + 0.3 * value / 7)
            ax.add_patch(Rectangle((x, y), 20, 5.9, facecolor=color, edgecolor="none"))
            label(ax, x + 10, y + 2.95, f"{value:.2f}", 7.8, True, align="center")
            if col == 0:
                label(ax, 0, y + 2.95, f"{zoom:.2f}×", 7.5)
    label(ax, 0, 46.6, "Offsets and zooms applied through the Swing viewport.", 7.0, color=MUTED)

    label(ax, 94, 8.1, "Snapping on", 7.4, True)
    for index, (number, title, detail) in enumerate([
        (f"{len(pairs)}/{len(pairs)}", "views snapped both endpoints",
         f"Maximum endpoint error {error:.2e} logical px"),
        (f"{matches}/{matches}", "R replays produced identical PNGs",
         "Percent, relative and pixel coordinates"),
        (f"{exports}/{exports}", "export dimensions matched",
         "PNG, SVG, PDF and PPTX"),
    ]):
        y = 15.8 + index * 11.6
        label(ax, 94, y, number, 11, True, color=TEAL)
        label(ax, 110.4, y, title, 7.7, True)
        label(ax, 110.4, y + 4.0, detail, 6.7, color=MUTED)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    parser.add_argument("--audit-scripts", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.audit_scripts.resolve()))
    from audit_panel_alignment import require_matplotlib_panel_alignment

    work = ROOT / "temp/figure_1" / args.run
    logs = ROOT / "logs/figure_1" / args.run
    outputs = ROOT / "manuscripts/figures"
    parse_workflow(args.run)
    mermaid = read_json(logs / "mermaid.json")
    replay, pixel_pairs = replay_counts()
    matrix, error, matches, exports = c5_data()
    assert matches == pixel_pairs and all(len(set(counts[0])) == 1 and counts[0] == counts[1] == counts[2]
                                         for counts in replay.values())
    trace = read_tsv(logs / "trace.tsv")[0]
    newick = read_json(logs / "trace-newick-check.json")
    assert newick["topology_equal"] and trace["background"] == "fixture" and float(trace["error_px"]) < 0.51

    set_paper_style()
    fig = plt.figure(figsize=(WIDTH * MM, HEIGHT * MM), facecolor="white")
    a = panel(fig, "a", "R and GUI workflow", 5, 5, 170, 38)
    b = panel(fig, "b", "Multitrack annotation", 5, 48, 81, 57)
    c = panel(fig, "c", "Tracing a reference image", 94, 48, 81, 57)
    d = panel(fig, "d", "Editing under zoom and pan", 5, 114, 170, 50)
    workflow(a, mermaid, replay)
    b_crop = annotations(b, read_json(Path("logs/figure_3/20261211/render-check.json")))
    c_crops = tracing(c, work, trace, newick)
    navigation(d, matrix, error, matches, exports)
    fig.add_artist(mpl.lines.Line2D([5 / WIDTH, 175 / WIDTH], [1 - 109 / HEIGHT] * 2,
                                    transform=fig.transFigure, color=VEIL, lw=0.65))
    require_matplotlib_panel_alignment(
        fig, axes=[a, b, c, d], panel_ids=list("abcd"), row_groups=[["b", "c"]],
        column_groups=[], strict=True, require_panel_labels=True,
        json_out=logs / "alignment.json", overlay_svg=work / "alignment.svg",
    )
    figure_files = [work / "figure_1.pdf", outputs / "figure_1.svg", outputs / "figure_1.jpg"]
    fig.savefig(figure_files[0], facecolor="white", transparent=False)
    fig.savefig(figure_files[1], facecolor="white", transparent=False)
    fig.savefig(figure_files[2], dpi=300, facecolor="white", transparent=False,
                pil_kwargs={"quality": 96, "subsampling": 0})
    plt.close(fig)
    with Image.open(figure_files[2]) as jpg:
        assert jpg.info["dpi"] == (300, 300)
        size = jpg.size
        jpg.thumbnail((1150, 1100))
        jpg.save(work / "figure_1_review.jpg", quality=91)
    sources = [ARCHIVE / "replayed.png", TRACE_CONTROLS, work / "trace-before.png", work / "trace-after.png",
               ROOT / "scripts/figure_1_workflow.mmd", ROOT / C5 / "events.json"]
    (logs / "panel-data.json").write_text(json.dumps({
        "workflow_checks": replay, "multitrack_crop": b_crop, "tracing_crops": c_crops,
        "trace": trace, "trace_newick": newick, "C5_runs": list(matrix.values()), "C5_max_snap_error_px": error,
        "C5_replay_matches": matches, "C5_dimensions": exports, "matplotlib": mpl.__version__,
        "dimensions_mm": [WIDTH, HEIGHT], "raster_px": size,
        "sha256": {str(file.relative_to(ROOT)).replace("\\", "/"): hashlib.sha256(file.read_bytes()).hexdigest()
                   for file in sources + figure_files},
    }, indent=2) + "\n", encoding="utf-8")
    print(f"Figure 1 exported at {WIDTH} × {HEIGHT} mm and {size[0]} × {size[1]} px at 300 dpi")


if __name__ == "__main__":
    main()

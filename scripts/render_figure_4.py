"""Render Figure 4 from the archived replay, task and performance records."""

import argparse
import csv
import json
import re
import sys
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle


ROOT = Path(__file__).resolve().parents[1]
WINDOWS_REPLAY = Path("logs/blk040506-windows-native/replay.json")
WSL_REPLAY = Path("logs/yytree-linux-validation.m3k3SR/replay.json")
C5 = Path("logs/c5_view_edit/20261210-215731-052")
C5_IMAGES = Path("temp/c5_view_edit/20261210-215731-052")
C6 = Path("logs/c6_performance/20261210-220850-500")
METHODS = Path("manuscripts/methods_evidence_plan_zh.md")
DESKTOP_FOLLOWUP = Path("logs/tool_tasks/20261211-desktop-followup")
SIZES = (100, 1000, 5000)
COLORS = ("#4C5F7D", "#16847E", "#AF6621")
MARKERS = ("o", "s", "D")
INK = "#182531"
MUTED = "#435463"
GRID = "#DDE4E9"
MM = 1 / 25.4
WIDTH, HEIGHT = 180, 134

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


def set_paper_style(font: str = "Arial", base_fontsize: float = 8.0, dpi: int = 300):
    """Apply the manuscript's editable-text and publication raster defaults."""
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


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


def read_tsv(path):
    with (ROOT / path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def replay_counts():
    field_names = ("layer1_clean_session_exec", "layer2_object_tolerance_passed", "layer3_pixel_passed")
    data = {}
    reports = {name: read_json(path) for name, path in (("Windows", WINDOWS_REPLAY), ("WSL2", WSL_REPLAY))}
    for name, report in reports.items():
        scenarios = list(report["scenarios"].values())
        assert len(scenarios) == report["scenario_count"] and report["all_passed"]
        data[name] = [[sum(item[field] for item in scenarios), len(scenarios)] for field in field_names]
    assert reports["Windows"]["git_commit"] == reports["WSL2"]["git_commit"]
    assert list(reports["Windows"]["scenarios"]) == list(reports["WSL2"]["scenarios"])
    c5 = read_tsv(C5 / "pixel-comparisons.tsv")
    matched = sum(row["byte_equal"] == "true" and float(row["mean_abs_rgb_diff"]) == 0
                  and int(row["max_channel_diff"]) == 0 for row in c5)
    assert len(c5) == 27 and matched == len(c5)
    return data, matched


def tool_cells():
    section = (ROOT / METHODS).read_text(encoding="utf-8-sig").split("### 4.2 四个固定目标任务", 1)[1]
    section = section.split("### 4.3 ", 1)[0]
    table_rows = [
        [cell.strip() for cell in line.strip("|").split("|")]
        for line in section.splitlines()
        if line.startswith("|") and ("**" in line or " | — |" in line)
    ]
    labels = ("yytree / MTV-GUI", "ggtree + ggtreeExtra", "FigTree", "TreeViewer", "iTOL",
              "Heat-tree", "Evolview v3", "tvBOT", "ETE 4 / TreeProfiler")
    checks = ("yytree", "ggtree", "FigTree", "TreeViewer", "iTOL", "Heat-tree", "Evolview", "tvBOT", "ETE")
    state_codes = {"已验证": "V", "已验证脚本重放": "V*", "已验证脚本成图": "V*",
                   "已验证脚本工程重放": "V*", "部分验证": "P", "待测试": "T"}
    output = []
    for row, label, prefix in zip(table_rows, labels, checks, strict=True):
        assert len(row) == 5 and row[0].lstrip(chr(96)).startswith(prefix)
        coded = [state_codes[re.match(r"\*\*([^*]+)\*\*", cell)[1]] if cell != "—" else "—" for cell in row[1:]]
        markers = [""] * len(coded)
        if label == "FigTree":
            markers[3] = "†"
        elif label == "TreeViewer":
            markers[3] = "‡"
        output.append({"label": label, "status": coded, "markers": markers, "details": row[1:]})
    evidence = read_json(DESKTOP_FOLLOWUP / "verification.json")
    figtree, treeviewer = output[2:4]
    assert figtree["status"][3] == treeviewer["status"][3] == "P"
    assert treeviewer["status"][:2] == ["V*", "V*"]
    cyp57 = evidence["cyp57"]
    assert (cyp57["tip_labels"], cyp57["category_cells"], cyp57["heatmap_cells"]) == (57, 171, 456)
    assert cyp57["reopen_marks"] == ["text", "arrow", "bezier"]
    assert cyp57["reopened_svg_equal_after_uuid_normalization"] and cyp57["native_text_reopen_equal_after_uuid_normalization"]
    selected, restored = evidence["bird"]["newick_checks"][1], evidence["bird"]["newick_checks"][-1]
    assert selected["artifact"] == "figtree/selected-exclusion.nwk" and selected["leaves"] == "22"
    assert restored["artifact"] == "treeviewer/bird-restored.nwk" and restored["matched"] == "23"
    return output


def performance_data():
    result = {}
    timings = read_tsv(C6 / "timings.tsv")
    jvm_memory = read_tsv(C6 / "jvm-memory.tsv")
    working_set = read_tsv(C6 / "working-set-peaks.tsv")
    source_tables = {phase: timings for phase in (*STARTUP, *INTERACTION)}
    source_tables.update({phase: working_set if phase == "sampled_peak_working_set" else jvm_memory
                          for phase in MEMORY})
    references = {
        row["phase"] + "/" + row["leaves"]: row
        for path in ("timing-summary-ms.tsv", "memory-summary-mib.tsv")
        for row in read_tsv(C6 / path)
    }
    for phase, table in source_tables.items():
        phase_data = {}
        for size in SIZES:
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
            assert runs == 5 and len(values) > 0 and min(values) > 0
            stats = dict(median=float(np.median(values)), min=min(values), max=max(values), runs=runs, samples=len(values))
            reference = references[f"{phase}/{size}"]
            for key, value in stats.items():
                assert np.isclose(value, float(reference[key]), rtol=1e-12, atol=1e-12), (phase, size, key)
            phase_data[size] = stats
        result[phase] = phase_data
    steady = [row for row in timings if int(row["trial"]) > 0 and
              row["phase"] in ("hover_to_paint", "stable_cache_paint")]
    zoom = [row for row in timings if int(row["trial"]) > 0 and row["phase"] == "zoom_cache_ready"]
    assert len(steady) == 600 and sum(int(row["base_draws"]) for row in steady) == 0
    assert len(zoom) == 60 and all(int(row["base_draws"]) == 1 for row in zoom)
    return result, dict(stable_frames=len(steady), stable_base_redraws=0, zoom_updates=len(zoom))


def axes_mm(figure, x, y, width, height):
    return figure.add_axes([x / WIDTH, y / HEIGHT, width / WIDTH, height / HEIGHT])


def heading(ax, label, title, left=0, y=1.135):
    ax.text(left, y, label, transform=ax.transAxes, fontweight="bold", fontsize=11, va="baseline")
    ax.annotate(title, (left, y), xycoords="axes fraction", xytext=(14, 0),
                textcoords="offset points", fontsize=9, fontweight="bold", va="baseline", annotation_clip=False)


def draw_replay(ax, counts, count_c5):
    ax.set_axis_off()
    heading(ax, "a", "Free-shape replay")
    images = [
        C5_IMAGES / "z150-p96-72-snapshot.png",
        C5_IMAGES / "z150-p96-72-relative.png",
    ]
    assert (ROOT / images[0]).read_bytes() == (ROOT / images[1]).read_bytes()
    for left, image, title in zip((0.015, 0.515), images, ("Edited snapshot", "Fresh R replay"), strict=True):
        pixels = plt.imread(ROOT / image)
        assert pixels.shape[:2] == (800, 1000)
        tile = ax.inset_axes([left, 0.385, 0.47, 0.56])
        tile.imshow(pixels[119:282, 128:357], interpolation="none")
        tile.set_xticks([])
        tile.set_yticks([])
        for spine in tile.spines.values():
            spine.set_visible(True)
            spine.set_color(GRID)
            spine.set_linewidth(0.7)
        ax.text(left + 0.235, 0.968, title, ha="center", fontsize=7.4)
    ax.text(0.5, 0.32, f"C5 arrow test    {count_c5}/{count_c5} byte-identical PNG pairs",
            ha="center", fontsize=7.3, color=MUTED)
    ax.plot([0, 1], [0.27, 0.27], transform=ax.transAxes, color=GRID, linewidth=0.7)
    ax.text(0.01, 0.22, "C1 replay checks", fontweight="bold", fontsize=7.2)
    for column, name in zip((0.705, 0.90), counts, strict=True):
        ax.text(column, 0.22, name, ha="center", fontweight="bold", fontsize=7.2)
        for row_index, (passed, total) in enumerate(counts[name]):
            ax.text(column, 0.153 - 0.065 * row_index, f"{passed}/{total}", ha="center",
                    fontsize=7.1, color=COLORS[1], fontweight="bold")
    for row_index, label in enumerate(("R execution", "Layer equivalence", "PNG equivalence")):
        ax.text(0.01, 0.153 - 0.065 * row_index, label, fontsize=7.1)
    ax.set(xlim=(0, 1), ylim=(0, 1))


def draw_tasks(ax, tool_data):
    ax.set_axis_off()
    heading(ax, "b", "Evidence across tools")
    fills = {"V": "#D3EBE7", "V*": "#D3EBE7", "P": "#F4E4D0", "T": "#EEF1F4", "—": "#FFFFFF"}
    text_colors = {"V": "#115F55", "V*": "#115F55", "P": "#844F1F", "T": MUTED, "—": MUTED}
    positions = (0.48, 0.625, 0.77, 0.915)
    for index, x in enumerate(positions, 1):
        ax.text(x, 0.953, f"T{index}", ha="center", va="center", fontsize=8, fontweight="bold")
    for row, tool in enumerate(tool_data):
        y = 0.875 - row * 0.076
        ax.text(0.004, y, tool["label"], va="center", fontsize=7.25)
        for x, state, marker in zip(positions, tool["status"], tool["markers"], strict=True):
            ax.add_patch(Rectangle((x - 0.064, y - 0.032), 0.128, 0.064,
                                   facecolor=fills[state], edgecolor=GRID if state == "—" else "none",
                                   linewidth=0.5))
            ax.text(x, y, state + marker, ha="center", va="center", fontsize=7.1,
                    fontweight="bold", color=text_colors[state])
    ax.text(0.004, 0.165, "V  Verified     P  Partial     T  Pending     —  Not scheduled", fontsize=7.1)
    ax.text(0.004, 0.098, "* Prewritten layers or custom script modules", fontsize=7.05, color=MUTED)
    ax.text(0.004, 0.033, "† Selected-subtree export     ‡ Native edit and scripted recovery",
            fontsize=7.05, color=MUTED)
    ax.set(xlim=(0, 1), ylim=(0, 1))


def draw_ranges(ax, label, title, phases, data, memory=False):
    heading(ax, label, title, left=-0.33)
    positions = np.arange(len(phases))[::-1]
    for index, phase in enumerate(phases):
        for j, (size, color, marker) in enumerate(zip(SIZES, COLORS, MARKERS, strict=True)):
            stats = data[phase][size]
            mid = stats["median"]
            ax.errorbar(mid, positions[index] + (1-j)*0.235,
                        xerr=[[mid - stats["min"]], [stats["max"] - mid]],
                        fmt=marker, markersize=3.45, color=color, elinewidth=0.95,
                        capsize=1.6, capthick=0.75, markeredgewidth=0, zorder=3)
    ax.set(yticks=positions, yticklabels=list(phases.values()), ylim=(-0.50, len(phases)-0.5))
    ax.tick_params(axis="y", length=0, pad=3, labelsize=6.8)
    ax.tick_params(axis="x", length=2.8, pad=2, labelsize=6.8)
    ax.tick_params(axis="x", which="minor", bottom=False)
    ax.grid(axis="x", color=GRID, linewidth=0.55)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color("#82939E")
    if memory:
        ax.set(xlim=(0, 305), xticks=[0, 100, 200, 300], xlabel="Memory (MiB)")
    else:
        ax.set_xscale("log")
        ax.set(xlim=(0.27, 2280), xticks=[1, 10, 100, 1000], xticklabels=["1", "10", "100", "1,000"],
               xlabel="Latency (ms, log scale)")
    ax.xaxis.label.set_size(7.25)
    ax.xaxis.labelpad = 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "manuscripts/figures")
    parser.add_argument("--temp", type=Path, required=True)
    parser.add_argument("--logs", type=Path, required=True)
    parser.add_argument("--audit-scripts", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.audit_scripts.resolve()))
    from audit_panel_alignment import require_matplotlib_panel_alignment

    for path in (args.output, args.logs, args.temp):
        path.mkdir(parents=True, exist_ok=True)
    set_paper_style()
    counts, matched_c5 = replay_counts()
    tools = tool_cells()
    performance, cache = performance_data()

    figure = plt.figure(figsize=(WIDTH * MM, HEIGHT * MM), facecolor="white")
    a = axes_mm(figure, 5, 72, 80, 48)
    b = axes_mm(figure, 95, 72, 80, 48)
    c, d, e = [axes_mm(figure, x, 28, 30.5, 33) for x in (25.0, 84.0, 143.0)]
    draw_replay(a, counts, matched_c5)
    draw_tasks(b, tools)
    draw_ranges(c, "c", "Startup and first draw", STARTUP, performance)
    draw_ranges(d, "d", "Interaction and cache", INTERACTION, performance)
    draw_ranges(e, "e", "JVM memory", MEMORY, performance, memory=True)

    sizes_legend = [Line2D([0], [0], marker=marker, color=color, markersize=4.0, lw=1.0,
                           label=f"{size:,}", markeredgewidth=0)
                    for size, marker, color in zip(SIZES, MARKERS, COLORS, strict=True)]
    figure.legend(handles=sizes_legend, title="Leaves", loc="center left", bbox_to_anchor=(0.026, 0.113),
                  ncol=3, frameon=False, fontsize=7.2, title_fontsize=7.2,
                  handlelength=1.2, columnspacing=1.15, borderaxespad=0)
    figure.text(0.315, 0.111, "Dots and ranges show medians and observed minima–maxima.", fontsize=7.1)
    figure.text(0.315, 0.078, f"Stable view    {cache['stable_base_redraws']}/{cache['stable_frames']} frames redrew the tree base.",
                fontsize=7.1, color=MUTED)
    source = figure.text(0.028, 0.024, "Source data in the figure legend    Replay audits (a) · Task records (b) · Windows benchmark (c–e)",
                         fontsize=6.6, color=MUTED)
    source.set_url("figure_4_caption.md#source-data")

    require_matplotlib_panel_alignment(
        figure, axes=[a, b, c, d, e], panel_ids=list("abcde"), row_groups=[["a", "b"], ["c", "d", "e"]],
        column_groups=[], json_out=args.logs / "alignment.json", overlay_svg=args.temp / "alignment.svg",
        tolerance_pt=1.5, gutter_tolerance_pt=1.5, require_panel_labels=True, strict=True,
    )
    (args.logs / "panel-data.json").write_text(json.dumps({
        "replay": counts, "c5_identical_pairs": matched_c5, "task_matrix": tools,
        "performance": performance, "cache_counts": cache,
        "sources": [path.as_posix() for path in (WINDOWS_REPLAY, WSL_REPLAY, C5, METHODS,
                                               DESKTOP_FOLLOWUP / "verification.json", C6)],
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    figure.savefig(args.temp / "figure_4.pdf", facecolor="white", transparent=False)
    figure.savefig(args.output / "figure_4.svg", facecolor="white", transparent=False)
    figure.savefig(args.output / "figure_4.jpg", dpi=300, facecolor="white", transparent=False,
                   pil_kwargs={"quality": 96, "subsampling": 0})
    plt.close(figure)


if __name__ == "__main__":
    main()

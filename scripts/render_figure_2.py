"""Audit the archived layout geometry matrix and render manuscript Figure 2."""

import argparse
from collections import Counter, defaultdict
import csv
import itertools
import json
import math
from pathlib import Path
import sys

from render_figure_4 import INK, MUTED, ROOT, set_paper_style

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm, to_rgb
from matplotlib.patches import Rectangle
from matplotlib.transforms import blended_transform_factory


DATA = ROOT / "logs/layout_geometry/20261210-170145-275"
WIDTH, HEIGHT = 180, 134
SIZES = (23, 57, 193)
RATIOS = {"wide": "16:9", "square": "1:1", "tall": "9:16"}
LAYOUTS = {
    "arch": "arch", "arch_align": "arch_align",
    "rect": "rect", "rect_align": "rect_align",
    "circ": "circ", "circ_align": "circ_align", "fan180": "180° circ",
}
FACTORS = {"wide": (16, 9), "square": (12, 12), "tall": (9, 16)}
OBJECTS = ("labels", "tracks", "branches", "dashes")
NEUTRAL = "#F1F4F6"
MARKER = "#AE6C2A"
PERCENT_OVERLAP = LinearSegmentedColormap.from_list("overlap", (NEUTRAL, "#F4DABA", "#975C34"))
PERCENT_ANGLE = LinearSegmentedColormap.from_list("angles", (NEUTRAL, "#AEC6DC", "#355C7B"))
AREA_CMAP = LinearSegmentedColormap.from_list("area", ("#F2F9F5", "#B7D8C9", "#6DA993", "#246256"))
AREA_NORM = LogNorm(vmin=0.10, vmax=14)
COLUMNS = (0, 1, 2, 3.19, 4.19, 5.19, 6.38, 7.38, 8.38)


def read_tsv(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def scenario(row):
    return int(row["size"]), row["layout"], row["ratio"]


def grouped(rows):
    result = defaultdict(list)
    for row in rows:
        result[scenario(row)].append(row)
    return result


def indexed(rows, expected):
    result = {scenario(row): row for row in rows}
    assert len(rows) == len(result) and result.keys() == expected
    return result


def audit_matrix():
    manifest = json.loads((DATA / "manifest.json").read_text(encoding="utf-8-sig"))
    assert set(manifest["layouts"]) == set(LAYOUTS) and tuple(manifest["trees"]) == SIZES
    assert manifest["baseScale"] == 100 and manifest["nonhorizontalThresholdDegrees"] == 1
    assert manifest["areaTolerancePx2"] == 0.25
    keys = set(itertools.product(SIZES, LAYOUTS, RATIOS))
    fixed = indexed(read_tsv("fixed-with-rates.tsv"), keys)
    minima = indexed(read_tsv("minima.tsv"), keys)
    search = grouped(read_tsv("area-search.tsv"))
    labels = grouped(read_tsv("fixed-labels.tsv"))
    events = grouped(read_tsv("fixed-events.tsv"))
    assert search.keys() == keys and labels.keys() == keys and events.keys() <= keys
    states = Counter(trial["status"] for rows in search.values() for trial in rows)
    assert states == {"cannot_fit": 273, "conflict": 972, "pass": 63}

    output = {}
    for size, layout, ratio in itertools.product(SIZES, LAYOUTS, RATIOS):
        key = size, layout, ratio
        row, minimum, cases = fixed[key], minima[key], search[key]
        leaf_rows = labels[key]
        assert len(leaf_rows) == int(row["labels_n"]) == size
        assert {int(leaf["leaf_id"]) for leaf in leaf_rows} == set(range(1, size + 1))
        nonhorizontal = sum(leaf["nonhorizontal"] == "true" for leaf in leaf_rows)
        assert nonhorizontal == sum(abs((float(leaf["degrees"]) + 90) % 180 - 90) > 1
                                    for leaf in leaf_rows)
        assert nonhorizontal == int(row["nonhorizontal_n"])

        pairs = [(int(event["first_id"]), int(event["second_id"])) for event in events[key]]
        affected = len({leaf for pair in pairs for leaf in pair})
        assert len(pairs) == len(set(pairs)) == int(row["ll_pairs"]) and affected == int(row["ll_affected"])
        assert all(event["metric"] == "ll" and float(event["area"]) > 0.25 for event in events[key])
        assert all(int(row[metric + "_pairs"]) == 0 for metric in ("lt", "lb", "ld", "tt", "tb", "td"))
        assert math.isclose(affected / size, float(row["ll_label_rate"]), abs_tol=1e-12)
        assert math.isclose(nonhorizontal / size, float(row["nonhorizontal_rate"]), abs_tol=1e-12)

        fixed_clipped = {kind: int(row[f"{kind}_clip_n"]) for kind in OBJECTS}
        assert sum(fixed_clipped.values()) == 0
        fixed_width, fixed_height = (int(row[field]) for field in ("width", "height"))
        assert (fixed_width, fixed_height) == tuple(100 * factor for factor in FACTORS[ratio])
        assert row["status"] == ("conflict" if pairs else "pass")
        s_min = int(minimum["s"])
        width_min, height_min, area = (int(minimum[field]) for field in ("width", "height", "area"))
        assert minimum["status"] == "minimum" and (width_min, height_min) == tuple(
            s_min * factor for factor in FACTORS[ratio]
        )
        assert area == width_min * height_min == 144 * s_min**2
        ordered = sorted(cases, key=lambda trial: int(trial["s"]))
        assert [int(trial["s"]) for trial in ordered] == list(range(16, s_min + 1, 4))
        assert [int(trial["s"]) for trial in ordered if trial["status"] == "pass"] == [s_min]
        assert int(ordered[-1]["width"]) == width_min and int(ordered[-1]["height"]) == height_min
        drawn = [trial for trial in ordered if trial["status"] != "cannot_fit"]
        track_clip_trials = [trial for trial in drawn if int(trial["tracks_clip_n"]) > 0]
        assert len(track_clip_trials) <= 1
        assert all(int(trial[f"{kind}_clip_n"]) == 0 for kind in ("labels", "branches", "dashes")
                   for trial in drawn)
        output[key] = {
            "leaves": size, "layout": layout, "ratio": ratio,
            "fixed_width_px": fixed_width, "fixed_height_px": fixed_height,
            "labels_overlapping": affected, "label_overlap_percent": 100 * affected / size,
            "label_pairs": len(pairs), "fixed_clipped_objects": sum(fixed_clipped.values()),
            **{f"fixed_{kind}_clipped": count for kind, count in fixed_clipped.items()},
            "search_track_clip_trials": len(track_clip_trials),
            "track_clip_trial_s": track_clip_trials[0]["s"] if track_clip_trials else "",
            "min_s": s_min, "min_width_px": width_min, "min_height_px": height_min, "min_area_px2": area,
            "nonhorizontal_labels": nonhorizontal, "nonhorizontal_percent": 100 * nonhorizontal / size,
        }
    summary = {
        "fixed_scenes": len(output),
        "fixed_overlap_scenes": sum(row["labels_overlapping"] > 0 for row in output.values()),
        "fixed_clipped_scenes": sum(row["fixed_clipped_objects"] > 0 for row in output.values()),
        "fixed_label_rows": sum(map(len, labels.values())),
        "fixed_label_pairs": sum(row["label_pairs"] for row in output.values()),
        "search_trials": states.total(),
        "search_status_counts": states,
        "search_track_clip_trials": sum(row["search_track_clip_trials"] for row in output.values()),
        "min_area_range_px2": [min(row["min_area_px2"] for row in output.values()),
                               max(row["min_area_px2"] for row in output.values())],
    }
    assert (summary["fixed_scenes"], summary["fixed_overlap_scenes"], summary["fixed_label_rows"],
            summary["fixed_label_pairs"], summary["search_track_clip_trials"]) == (63, 23, 5733, 6143, 24)
    return output, summary


def axes_mm(figure, x, y, width, height):
    return figure.add_axes([x / WIDTH, y / HEIGHT, width / WIDTH, height / HEIGHT])


def labels_for_axis(ax, letter, title, note):
    start, top = -18 / 62, 1.27
    ax.text(start, top, letter, transform=ax.transAxes, fontsize=11, fontweight="bold", va="baseline")
    ax.annotate(title, (start, top), xycoords="axes fraction", xytext=(14, 0), textcoords="offset points",
                fontsize=9, fontweight="bold", va="baseline", annotation_clip=False)
    ax.text(start, -0.105, note, transform=ax.transAxes, color=MUTED, fontsize=6.65)
    column_text = blended_transform_factory(ax.transData, ax.transAxes)
    for group, leaves in enumerate(SIZES):
        ax.text(COLUMNS[3 * group + 1], 1.12, f"{leaves} leaves", transform=column_text, ha="center",
                fontsize=7.6, fontweight="bold")
        for index, label in enumerate(RATIOS.values()):
            ax.text(COLUMNS[3 * group + index], 1.04, label, transform=column_text, ha="center",
                    fontsize=6.7, color=MUTED)
    ax.set(xlim=(-0.5, COLUMNS[-1] + 0.5), ylim=(6.5, -0.5), xticks=[],
           yticks=range(7), yticklabels=list(LAYOUTS.values()))
    ax.tick_params(axis="y", length=0, pad=4, labelsize=7.1)
    for edge in ax.spines.values():
        edge.set_visible(False)


def percentage(value):
    return f"{value:.1f}".removesuffix(".0")


def light_text(background):
    red, green, blue = to_rgb(background)
    components = [val / 12.92 if val <= 0.04045 else ((val + 0.055) / 1.055)**2.4
                  for val in (red, green, blue)]
    luminance = sum(value * weight for value, weight in zip(components, (0.2126, 0.7152, 0.0722), strict=True))
    return "white" if luminance < 0.24 else INK


def draw_metric(ax, matrix, metric):
    cells = []
    for j, layout in enumerate(LAYOUTS):
        for i, (size, ratio) in zip(COLUMNS, itertools.product(SIZES, RATIOS), strict=True):
            row = matrix[(size, layout, ratio)]
            extra = ""
            marked = False
            if metric == "overlap":
                value = row["label_overlap_percent"]
                text = percentage(value)
                color = PERCENT_OVERLAP(value / 100)
                if row["label_pairs"]:
                    extra = f"({row['label_pairs']})"
            elif metric == "clipping":
                text = str(row["fixed_clipped_objects"])
                marked = row["search_track_clip_trials"] > 0
                color = "#F6E7D5" if marked else NEUTRAL
            elif metric == "area":
                value = row["min_area_px2"] / 1e6
                assert 0.10 <= value <= 14
                text = f"{value:.2f}"
                color = AREA_CMAP(AREA_NORM(value))
            else:
                value = row["nonhorizontal_percent"]
                text = percentage(value)
                color = PERCENT_ANGLE(value / 100)
            tile = ax.add_patch(Rectangle((i - 0.46, j - 0.445), 0.92, 0.89, facecolor=color, edgecolor="none"))
            text_color = light_text(color) if text != "0" else MUTED
            labels = [ax.text(i, j - 0.181 if extra else j, text, ha="center", va="center",
                              fontsize=6.5 if metric == "area" else 7.15,
                              color=text_color, fontweight="bold" if extra else "normal")]
            if extra:
                labels.append(ax.text(i, j + 0.226, extra, ha="center", va="center", fontsize=5.9, color=text_color))
            if marked:
                ax.plot(i + 0.30, j - 0.27, marker="o", markersize=2.5, markeredgewidth=0,
                        color=MARKER, linestyle="none", zorder=4)
            cells.append((tile, labels))
    return cells


def check_cell_spacing(figure, cells):
    figure.canvas.draw()
    renderer = figure.canvas.get_renderer()
    clearances = []
    for tile, labels in cells:
        outer = tile.get_window_extent(renderer)
        for label in labels:
            box = label.get_window_extent(renderer)
            spacing = min(box.x0 - outer.x0, outer.x1 - box.x1, box.y0 - outer.y0, outer.y1 - box.y1)
            assert spacing > 0, label.get_text()
            clearances.append(spacing * 72 / figure.dpi)
        if len(labels) == 2:
            left, right = (label.get_window_extent(renderer) for label in labels)
            assert not left.overlaps(right), [label.get_text() for label in labels]
    return {"cells_checked": len(cells), "minimum_text_to_cell_edge_pt": min(clearances)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "manuscripts/figures")
    parser.add_argument("--temp", type=Path, required=True)
    parser.add_argument("--logs", type=Path, required=True)
    parser.add_argument("--audit-scripts", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.audit_scripts.resolve()))
    from audit_panel_alignment import require_matplotlib_panel_alignment

    for path in (args.output, args.temp, args.logs):
        path.mkdir(parents=True, exist_ok=True)
    set_paper_style()
    summary_data, audit = audit_matrix()
    with (args.logs / "panel-data.tsv").open("w", encoding="utf-8", newline="") as stream:
        fields = list(next(iter(summary_data.values())))
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary_data.values())
    (args.logs / "geometry-audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")

    figure = plt.figure(figsize=(WIDTH / 25.4, HEIGHT / 25.4), facecolor="white")
    a, b, c, d = [axes_mm(figure, x, y, 62, 40) for y in (78, 18) for x in (23, 113)]
    specifications = (
        (a, "a", "Leaf labels affected by overlap (%)", "Parentheses show intersecting label pairs.", "overlap"),
        (b, "b", "Clipped objects on the fixed canvas", "Amber marks one track-clipping trial in the area search.", "clipping"),
        (c, "c", "Minimum grid area (10⁶ px²)", "Cell shading uses a logarithmic scale.", "area"),
        (d, "d", "Nonhorizontal leaf labels (%)", "Labels more than 1° from horizontal.", "angle"),
    )
    cells = []
    for ax, letter, title, note, metric in specifications:
        labels_for_axis(ax, letter, title, note)
        cells.extend(draw_metric(ax, summary_data, metric))
    figure.text(5 / WIDTH, 4 / HEIGHT, "Fixed canvas area in a, b and d is 1.44 × 10⁶ px².",
                fontsize=6.65, color=MUTED)
    source = figure.text(95 / WIDTH, 4 / HEIGHT, "Source data in the figure legend and §3.3.",
                         fontsize=6.65, color=MUTED)
    source.set_url("figure_2_caption.md#source-data")

    (args.logs / "cell-spacing.json").write_text(
        json.dumps(check_cell_spacing(figure, cells), indent=2) + "\n", encoding="utf-8"
    )
    require_matplotlib_panel_alignment(
        figure, axes=[a, b, c, d], panel_ids=list("abcd"),
        row_groups=[["a", "b"], ["c", "d"]], column_groups=[["a", "c"], ["b", "d"]],
        json_out=args.logs / "alignment.json", overlay_svg=args.temp / "alignment.svg",
        tolerance_pt=1.5, gutter_tolerance_pt=1.5, require_panel_labels=True, strict=True,
    )
    figure.savefig(args.temp / "figure_2.pdf", facecolor="white", transparent=False)
    figure.savefig(args.temp / "figure_2.png", facecolor="white", transparent=False)
    figure.savefig(args.output / "figure_2.svg", facecolor="white", transparent=False)
    figure.savefig(args.output / "figure_2.jpg", dpi=300, facecolor="white", transparent=False,
                   pil_kwargs={"quality": 96, "subsampling": 0})
    print(json.dumps(audit, indent=2))
    print(f"Matplotlib {mpl.__version__}. Exported Figure 2 at {WIDTH} × {HEIGHT} mm.")
    plt.close(figure)


if __name__ == "__main__":
    main()

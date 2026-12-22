"""Assemble the CYP57 yytree vectors, shared keys and measured replay proof."""

import argparse
import csv
import hashlib
import json
import platform
import re
from collections import Counter
from copy import deepcopy
from itertools import combinations
from pathlib import Path

import fitz
import matplotlib.pyplot as plt
import numpy as np
from lxml import etree as xml
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from PIL import Image

from render_figure_4 import INK, MM, MUTED, ROOT, set_paper_style


SVG = "http://www.w3.org/2000/svg"
WIDTH, HEIGHT = 180, 231
PT = 72 * MM
TRACKS = ("Clan", "Location", "Substrate")
LAYOUTS = {
    "a": ("replayed", "Aligned rectangular", (5, 13, 89, 147.74)),
    "b": ("arch_align", "Aligned arch", (99, 13, 76, 65.2)),
    "c": ("circ_align", "Aligned circular", (99, 84.74, 76, 76)),
}


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def tag(name):
    return f"{{{SVG}}}{name}"


def color(value):
    if value.startswith("rgb("):
        return "#" + "".join(f"{int(part):02x}" for part in re.findall(r"\d+", value))
    return value.lower()


def load_scene(path, audit):
    source = xml.parse(path).getroot()
    genes = set(audit["genes"])
    texts = [(node, node.text.strip()) for node in source.iter(tag("text"))]
    assert Counter(label for _, label in texts if label in genes) == Counter(genes), path
    titles = set(TRACKS) | set(audit["tissues"])
    track_colors = {
        **{name: {color(value) for value in palette.values()}
           for name, palette in audit["palette"].items()},
        "Expression": {value[:7].lower() for value in audit["heat_palette"]},
    }
    counts = dict.fromkeys(track_colors, 0)
    mrcas = []
    highlights = 0
    for shape in source.iter(tag("rect"), tag("path"), tag("circle")):
        parent = shape.getparent()
        fill = color(shape.get("fill", parent.get("fill", "")))
        opacity = float(shape.get("fill-opacity", parent.get("fill-opacity", 1)))
        if shape.tag == tag("circle") and shape.get("r") == "7":
            mrcas.append(fill)
        elif opacity < 1 and fill != "none":
            highlights += 1
        elif shape.get("stroke") == "none":
            for name, colors in track_colors.items():
                counts[name] += fill in colors
    assert counts == dict(zip(track_colors, (57, 57, 57, 456))), (path, counts)
    assert highlights == 5 and mrcas == [
        audit["palette"]["Clan"][clan].lower() for clan in audit["highlighted"]
    ], (path, highlights, mrcas)
    for node, label in texts:
        if label in titles:
            node.getparent().remove(node)
    return source, {"leaves": 57, "cells": counts, "mrca_markers": len(mrcas), "highlights": highlights}


def embed(root, key, source, box, crop=None):
    x, y, width, height = (value * PT for value in box)
    frame = xml.SubElement(root, tag("g"), id=f"panel-{key}")
    left, top, native_width, native_height = crop or (0, 0, float(source.get("width")),
                                                    float(source.get("height")))
    scale = width / native_width
    assert abs(scale * native_height - height) < 0.01, (key, scale * native_height, height)
    vector = xml.SubElement(frame, tag("g"), transform=f"translate({x-left*scale} {y-top*scale}) scale({scale})")
    for name, value in source.attrib.items():
        if name not in {"width", "height", "viewBox", "version"}:
            vector.set(name, value)
    for child in source:
        if child.tag != tag("defs"):
            vector.append(child)
    for text in vector.iter(tag("text")):
        text.set("style", "font-family: Arial, Helvetica, sans-serif")


def arrow_detail(source, leaf_y):
    """Keep the original vector primitives for the target row and its annotation."""
    shell = xml.Element(source.tag, attrib=dict(source.attrib))
    detail = xml.SubElement(shell, tag("g"))
    counts = Counter()
    for group in source.find(tag("g")).iterchildren(tag("g")):
        subset = xml.SubElement(detail, tag("g"), attrib=dict(group.attrib))
        for item in group:
            if item.tag == tag("text") and item.text.strip() in {"CYP46A1", "Review"}:
                subset.append(deepcopy(item))
                counts["labels"] += 1
            if item.tag == tag("rect") and item.get("width") == "18":
                y = float(item.get("y"))
                if y <= leaf_y < y + float(item.get("height")):
                    subset.append(deepcopy(item))
                    counts["cells"] += 1
            if group.get("stroke") == "rgb(157,49,73)" and item.tag in {tag("line"), tag("path")}:
                if group.find(tag("line")) is not None:
                    subset.append(deepcopy(item))
                    counts["arrow"] += 1
        if not len(subset):
            detail.remove(subset)
    assert counts == {"labels": 2, "cells": 11, "arrow": 2}, counts
    return shell


def compare_replay(work, logs):
    edited = work / "edited.png"
    reopened = work / "replayed.png"
    with Image.open(edited) as a, Image.open(reopened) as b:
        assert a.size == b.size == (1000, 1660)
        first, second = np.asarray(a.convert("RGB")), np.asarray(b.convert("RGB"))
    diff = np.abs(first.astype(np.int16) - second)
    record = {
        "canvas_px": [1000, 1660],
        "total_pixels": 1660000,
        "changed_pixels": int(np.count_nonzero(np.any(diff, axis=-1))),
        "maximum_channel_delta": int(diff.max()),
        "png_sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in (edited, reopened)},
    }
    save_json(logs / "pixel-check.json", record)
    assert record["changed_pixels"] == 0, record
    return record


def page_design(audit, clades, evidence, work, fragment):
    set_paper_style()
    fig = plt.figure(figsize=(WIDTH * MM, HEIGHT * MM), facecolor="white")

    def label(x, y, value, size=7, bold=False, fill=INK, **kwargs):
        fig.text(x / WIDTH, 1 - y / HEIGHT, value, fontsize=size, color=fill,
                 fontweight="bold" if bold else "normal", va="center", **kwargs)

    def rect(x, y, w, h, **style):
        fig.add_artist(Rectangle((x / WIDTH, 1 - (y + h) / HEIGHT), w / WIDTH, h / HEIGHT,
                                 transform=fig.transFigure, **style))

    def rule(y):
        fig.add_artist(Line2D([5 / WIDTH, 175 / WIDTH], [1 - y / HEIGHT] * 2, transform=fig.transFigure,
                              color="#CBD4DC", lw=0.55))

    for letter, (_, title, (x, y, _, _)) in LAYOUTS.items():
        label(x, y - 4.6, letter, 11, bold=True)
        label(x + 6, y - 4.6, title, 8.5, bold=True)
    label(94, 8.4, "57 genes", 7, fill=MUTED, ha="right")

    rule(162.0)
    label(5, 166.3, "d", 11, bold=True)
    label(11, 166.3, "Free-shape round trip", 8.5, bold=True)
    for x, title in [(5, "Edited snapshot"), (58, "Fresh R replay")]:
        label(x, 171.4, title, 7, bold=True)
        rect(x, 174, 49, 11.564, fc="white", ec="#DCE3E9", lw=0.55)
    label(112, 171.4, "Editor-generated R", 7, bold=True)
    functions = re.findall(r"\b(free_[a-z]+)\(", fragment)
    assert functions == ["free_text", "free_arrow", "free_bezier"]
    label(112, 175.8, " + ".join(f"{name}(…)" for name in functions), 6.3)
    label(112, 180.2, f"{evidence['changed_pixels']:,} of {evidence['total_pixels']:,} pixels changed", 7, bold=True)
    label(112, 184.5, "Arrow snapped to CYP46A1; curve to Clan 2 MRCA.", 6.5, fill=MUTED)

    rule(189.6)
    label(5, 193.9, "Track order from leaf tips outward", 7, bold=True)
    label(52, 193.9, "Clan, location, substrate, then eight GTEx tissues in the order below.", 7, fill=MUTED)
    for name, x in zip(TRACKS, (5, 53, 87)):
        label(x, 199.8, name, 7.5, bold=True)
        colors = audit["palette"][name]
        for i, (value, fill) in enumerate(colors.items()):
            cx = x + (29 if name == "Clan" and i >= 5 else 0)
            cy = 204.4 + 3.5 * (i % 5 if name == "Clan" else i)
            rect(cx, cy - 0.91, 1.9, 1.82, fc=fill, ec="none")
            title = value.replace("/", " / ")
            if name == "Clan" and i < 5:
                title = f"{i+1}  {value} ({clades[value]})"
            label(cx + 2.9, cy, title, 6.45)
    label(5, 224.1, "Numbered nodes mark the most recent common ancestors of shaded clades.", 6.45, fill=MUTED)
    label(128, 199.8, "GTEx v10 median expression", 7.5, bold=True)
    label(128, 204.4, "log2(TPM + 1)", 7)
    colors = audit["heat_palette"]
    for i, fill in enumerate(colors):
        stripe = 27 / len(colors)
        rect(147 + i * stripe, 203.5, stripe + 0.02, 1.8, fc=fill, ec="none")
    low, high = audit["expr_range"]
    for x, value, alignment in [(147, f"{low:g}", "left"), (160.5, f"{(low + high)/2:.2f}", "center"),
                                (174, f"{high:.2f}", "right")]:
        label(x, 207.1, value, 6.0, ha=alignment)
    for i, tissue in enumerate(audit["tissues"]):
        label(128 + (24 if i >= 4 else 0), 211.8 + (i % 4) * 3.5,
              f"{i+1}  {tissue}", 6.45)

    frame = work / "page.svg"
    fig.savefig(frame, format="svg", transparent=False, metadata={
        "Title": "Figure 3. Multitrack annotation and graphical round trip of human CYP57",
        "Date": None,
    })
    plt.close(fig)
    return xml.parse(frame).getroot()


def panel_manifest():
    panels = []
    spans = {"a": (0, 2, 0, 1), "b": (0, 1, 1, 2), "c": (1, 2, 1, 2)}
    for key, (_, _, (x, y, w, h)) in LAYOUTS.items():
        row_start, row_stop, col_start, col_stop = spans[key]
        panels.append({"id": key, "bbox_pt": [x * PT, (HEIGHT - y - h) * PT,
                                              (x + w) * PT, (HEIGHT - y) * PT],
                       "grid_id": "trees", "row_start": row_start, "row_stop": row_stop,
                       "col_start": col_start, "col_stop": col_stop,
                       "panel_label_anchor_pt": [x * PT, (HEIGHT - y + 4.6) * PT]})
    return {"schema_version": 1, "figure": {"width_pt": WIDTH * PT, "height_pt": HEIGHT * PT},
            "panels": panels, "column_groups": [["b", "c"]]}


def verify_leaf_labels(page, genes):
    """Check oriented cap-glyph bounds in the final PDF."""
    font = fitz.Font("helv")
    verification = {}
    for key, (_, _, (x, y, w, h)) in LAYOUTS.items():
        clip = fitz.Rect(x * PT, y * PT, (x + w) * PT, (y + h) * PT)
        labels = {}
        sizes = []
        for block in page.get_text("dict", clip=clip)["blocks"]:
            for line in block.get("lines", []):
                for span in line["spans"]:
                    if span["text"] not in genes:
                        continue
                    quad = fitz.recover_quad(line["dir"], span)
                    assert span["text"] not in labels, (key, span["text"])
                    assert span["font"] == "NimbusSans-Regular", span
                    dx, dy = line["dir"]
                    axis, up = np.array([dx, dy]), np.array([dy, -dx])
                    start = np.array(span["origin"])
                    end = start + quad.width * axis
                    glyphs = [font.glyph_bbox(ord(letter)) for letter in span["text"]]
                    top = max(glyph.y1 for glyph in glyphs) * span["size"] * up
                    bottom = min(glyph.y0 for glyph in glyphs) * span["size"] * up
                    corners = np.array([start + top, end + top, end + bottom, start + bottom])
                    bounds = fitz.Rect(*corners.min(axis=0), *corners.max(axis=0))
                    assert page.rect.contains(bounds), (key, span["text"], bounds)
                    labels[span["text"]] = corners
                    sizes.append(span["size"])
        assert set(labels) == set(genes) and min(sizes) >= 5, (key, len(labels))
        intersections = []
        for (first, a), (second, b) in combinations(labels.items(), 2):
            # Project both rotated rectangles onto their four separating axes.
            edges = np.vstack([a[1:3] - a[:2], b[1:3] - b[:2]])
            axes = edges[:, ::-1] * [-1, 1] / np.linalg.norm(edges, axis=1)[:, None]
            p, q = a @ axes.T, b @ axes.T
            overlaps = np.minimum(p.max(axis=0), q.max(axis=0)) - np.maximum(p.min(axis=0), q.min(axis=0))
            if np.all(overlaps > 0.3):
                intersections.append({"labels": [first, second], "min_projection_overlap_pt": float(min(overlaps))})
        verification[key] = {
            "leaf_labels": len(labels), "min_leaf_font_pt": min(sizes), "clipped_labels": 0,
            "rotated_cap_box_pairs_overlapping_by_more_than_0.3_pt": intersections,
        }
        assert not intersections, (key, intersections)
    return verification


def main(run):
    work = ROOT / "temp/figure_3" / run
    logs = ROOT / "logs/figure_3" / run
    outputs = ROOT / "manuscripts/figures"
    audit = load_json(logs / "inputs.json")
    events = load_json(logs / "editor-events.json")
    replay = load_json(logs / "r-replay.json")
    assert replay["base_scene_equal"] and replay["layers"] == ["text", "arrow", "bezier"]
    evidence = compare_replay(work, logs)
    with (logs / "clades.tsv").open(encoding="utf-8", newline="") as file:
        clades = {row["clan"]: int(row["count"]) for row in csv.DictReader(file, delimiter="\t")}
    root = page_design(audit, clades, evidence, work, (logs / "editor-code.R").read_text(encoding="utf-8"))
    panel_counts = {}
    for key, (name, _, box) in LAYOUTS.items():
        source, panel_counts[key] = load_scene(work / f"{name}.svg", audit)
        embed(root, key, source, box)

    x, y = events["leaf_xy"]
    # Identical windows showing the selected gene row and its original SVG annotation.
    crop = (x - 243, y - 82, 600, 141.6)
    for key, name, left in [("d-editor", "edited", 5), ("d-replay", "replayed", 58)]:
        source, _ = load_scene(work / f"{name}.svg", audit)
        embed(root, key, arrow_detail(source, y), (left, 174, 49, 11.564), crop=crop)
    save_json(logs / "panel-layout.json", panel_manifest())
    save_json(logs / "render-check.json", {"panels": panel_counts, "replay_crop_px": crop})
    xml.SubElement(root, tag("desc")).text = (
        "Source data: CYP57 Newick and annotation tables, GTEx v10 median TPM, "
        "and the editor-generated R round trip, indexed in figure_3_caption.md."
    )
    svg = outputs / "figure_3.svg"
    xml.ElementTree(root).write(svg, encoding="utf-8", xml_declaration=True)
    with fitz.open(svg) as drawing:
        pdf_bytes = drawing.convert_to_pdf()
    (work / "figure_3.pdf").write_bytes(pdf_bytes)
    with fitz.open(stream=pdf_bytes, filetype="pdf") as pdf:
        page = pdf[0]
        save_json(logs / "final-leaf-labels.json", verify_leaf_labels(page, audit["genes"]))
        pixels = page.get_pixmap(dpi=300, alpha=False)
        Image.frombytes("RGB", (pixels.width, pixels.height), pixels.samples).save(
            outputs / "figure_3.jpg", quality=96, subsampling=0, dpi=(300, 300), optimize=True)
    save_json(logs / "figure-files.json", {
        "python": platform.python_version(), "matplotlib": plt.matplotlib.__version__,
        "mupdf": fitz.VersionFitz, "physical_size_mm": [WIDTH, HEIGHT],
        "jpg_size_px": [pixels.width, pixels.height], "jpg_dpi": 300,
        "sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                   for path in (svg, outputs / "figure_3.jpg", Path(__file__))},
    })
    print(f"Figure 3: {pixels.width} x {pixels.height}, 300 dpi; complete three-layout source and pixel replay")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", help="matching run directories in temp/figure_3 and logs/figure_3")
    main(parser.parse_args().run)

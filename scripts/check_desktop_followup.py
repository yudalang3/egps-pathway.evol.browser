"""Verify the saved TreeViewer tracks and geometry against the task data."""

import argparse
from base64 import b64decode
from io import BytesIO
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops

from check_desktop_tool_tasks import ROOT, SVG, labels, normalized, tsv


def check_tracks(path, rows, legend, scale):
    svg = ET.parse(path).getroot()
    elements = {element.get("id"): element for element in svg.iter() if element.get("id")}
    text = labels(svg)
    expected_cells = {
        f"cell-{row['gene']}-{field}": colour[:7].upper()
        for row in rows for field, colour in row.items() if field != "gene"
    }
    rendered_cells = {key: element.get("fill").upper() for key, element in elements.items() if key.startswith("cell-")}
    assert expected_cells == rendered_cells
    assert all(text[row["gene"]] == 1 for row in rows)
    for field in list(rows[0])[1:]:
        assert text[field] >= 1
    for key, expected in (("mrca-1", "Clan 2 (n=21)"), ("mrca-2", "Mitochondrial (n=7)")):
        assert " ".join("".join(elements[key].itertext()).split()) == expected
        assert elements[f"clade-{key[-1]}"].tag == f"{SVG}path"
    legend_entries = [row for row in legend if row["group"] != "Expression"]
    for field in ("Clan", "Location", "Substrate"):
        entries = [row for row in legend_entries if row["group"] == field]
        for number, row in enumerate(entries, 1):
            assert elements[f"legend-{field}-{number}"].get("fill").upper() == row["colour"][:7].upper()
            assert any(" ".join(value.split()) == row["label"] for value in text)
    assert any("Expression" in value for value in text)
    assert all(value in text for value in scale.values())
    return svg, elements, len(rendered_cells), len(legend_entries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("logs", type=Path)
    args = parser.parse_args()
    treeviewer = args.logs / "treeviewer"
    rows, legend, scale = (tsv(args.work / name) for name in ("cyp57-tracks.tsv", "cyp57-colours.tsv", "cyp57-scale.tsv"))
    base = treeviewer / "cyp57-before.svg"
    reopened = treeviewer / "cyp57-reopened.svg"
    for path in (treeviewer / "cyp57-tracks.svg", base, reopened):
        svg, elements, cells, entries = check_tracks(path, rows, legend, scale[0])
    assert normalized(base) == normalized(reopened)
    assert " ".join("".join(elements["replay-text"].itertext()).split()) == "CYP57 review"
    assert " L " in elements["replay-arrow"].get("d")
    assert elements["replay-arrow-head"].get("d").strip().endswith("Z")
    assert " C " in elements["replay-bezier"].get("d")
    native = treeviewer / "native-text.svg"
    native_reopened = treeviewer / "native-text-reopened.svg"
    native_labels = labels(ET.parse(native_reopened).getroot())
    assert sum(count for label, count in native_labels.items() if " ".join(label.split()) == "CYP57 review") == 1
    assert normalized(native) == normalized(native_reopened)

    images = list(ET.parse(treeviewer / "bird-with-reference.svg").iter(f"{SVG}image"))
    assert len(images) == 1
    href = images[0].get("{http://www.w3.org/1999/xlink}href")
    embedded = Image.open(BytesIO(b64decode(href.split(",", 1)[1]))).convert("RGB")
    original = Image.open(ROOT / "logs/tool_tasks/20261210-194151/bird-reference.png").convert("RGB")
    assert embedded.size == original.size and ImageChops.difference(embedded, original).getbbox() is None

    birds = tsv(args.logs / "bird-validation.tsv")
    assert [row["leaves"] for row in birds] == ["23", "22", "23", "23", "21", "22", "23"]
    assert birds[1]["tinamiformes_length"] == birds[3]["tinamiformes_length"] == "21.8"
    assert birds[-1]["matched"] == "23"
    annotated = ET.parse(args.logs / "bird-restored-annotated.svg").getroot()
    assert labels(annotated)["Ciconiiformes"] == 1
    summary = {
        "cyp57": {
            "tip_labels": len(rows), "category_cells": 3 * len(rows), "heatmap_cells": cells - 3 * len(rows),
            "category_legend_entries": entries, "colour_scale": scale[0], "mrca_labels": 2, "clade_highlights": 2,
            "viewBox": svg.get("viewBox"), "reopen_marks": ["text", "arrow", "bezier"],
            "reopened_svg_equal_after_uuid_normalization": True,
            "native_text_reopen_equal_after_uuid_normalization": True,
        },
        "bird": {"newick_checks": birds, "reference_image_size_px": embedded.size, "reference_image_pixel_equal": True},
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

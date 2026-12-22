"""Join rectangular iTOL SVG heatmap paths to leaf and tissue labels."""

import argparse
import csv
import re
import xml.etree.ElementTree as ET
from pathlib import Path


NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)"
START = re.compile(rf"M({NUMBER}),({NUMBER})")
CELL = re.compile(rf"{START.pattern}v({NUMBER})h({NUMBER})v{NUMBER}h{NUMBER}")
SVG = {"svg": "http://www.w3.org/2000/svg"}


def heatmap_cells(file):
    root = ET.parse(file).getroot()
    tree = root.find(".//*[@id='treeHolder']")
    holder = root.find(".//*[@id='datasetHolder']")
    labels_by_y = {}
    for group in tree.findall("svg:g", SVG):
        label = group.find("svg:text", SVG)
        if label is not None:
            guide = group.find("svg:path", SVG)
            _, y = START.match(guide.attrib["d"]).groups()
            labels_by_y[float(y)] = label.text

    heatmap, = (
        group for group in holder.findall("svg:g", SVG)
        if len(group.findall("svg:text", SVG)) == 8
    )
    tissues = [
        label.text for label in sorted(
            heatmap.findall("svg:text", SVG), key=lambda label: float(label.attrib["y"])
        )
    ]
    paths = [
        (*map(float, CELL.fullmatch(path.attrib["d"]).groups()), path.attrib["fill"])
        for path in heatmap.findall("svg:path", SVG)
    ]
    x_values = sorted({path[0] for path in paths})
    assert len(tissues) == len(x_values) == len(set(tissues)) == 8
    assert len(labels_by_y) == len(set(labels_by_y.values())) == 57
    tissue_by_x = dict(zip(x_values, tissues))
    cells = {
        (labels_by_y[y + height / 2], tissue_by_x[x]): color
        for x, y, height, _, color in paths
    }
    assert len(cells) == len(paths) == 456
    return cells


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("updated", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    base = heatmap_cells(args.base)
    updated = heatmap_cells(args.updated)
    assert base.keys() == updated.keys()
    changes = [
        (gene, tissue, color, updated[gene, tissue])
        for (gene, tissue), color in base.items()
        if color != updated[gene, tissue]
    ]
    with args.output.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, delimiter="\t", lineterminator="\n")
        writer.writerow(["gene", "tissue", "before", "after"])
        writer.writerows(sorted(changes))
    print(f"{len(changes)} of {len(base)} mapped heatmap cells changed")


if __name__ == "__main__":
    main()

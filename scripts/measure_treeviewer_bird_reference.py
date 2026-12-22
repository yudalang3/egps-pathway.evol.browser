"""Recover branch lengths from the original T4 reference SVG and its pruned input."""

import argparse
import csv
from pathlib import Path
import re
import xml.etree.ElementTree as ET


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("reference", type=Path)
parser.add_argument("input_tree", type=Path)
parser.add_argument("measurements", type=Path)
args = parser.parse_args()

tips = re.findall(r"([A-Za-z]+):([0-9.]+)", args.input_tree.read_text(encoding="utf-8"))
names = [name for name, _ in tips]
assert len(tips) == 22 and "Ciconiiformes" not in names
lines = [tuple(float(node.get(key)) for key in ("x1", "x2", "y1", "y2"))
         for node in ET.parse(args.reference).iter("{http://www.w3.org/2000/svg}line")]
horizontals = [(y1, x1, x2) for x1, x2, y1, y2 in lines if y1 == y2]
right = max(max(x1, x2) for _, x1, x2 in horizontals)
terminals = sorted(line for line in horizontals if line[2] == right)
assert len(terminals) == 23

# Ciconiiformes is the missing sister of Gruiformes in the task instructions.
survivor_row = names.index("Gruiformes")
keep, missing = terminals[survivor_row:survivor_row + 2]
assert keep[1:] == missing[1:]
split_y = (keep[0] + missing[0]) / 2
stem, = [line for line in horizontals if abs(line[0] - split_y) < 0.001 and line[2] == keep[1]]
calibration = names.index("Tinamiformes")
control = terminals[calibration]
scale = (control[2] - control[1]) / float(dict(tips)["Tinamiformes"])
raw_stem = (stem[2] - stem[1]) / scale
raw_tip = (missing[2] - missing[1]) / scale
stem_length, tip_length = round(raw_stem, 1), round(raw_tip, 1)
assert max(abs(raw_stem - stem_length), abs(raw_tip - tip_length)) * scale < 1
assert abs(stem_length + tip_length - float(dict(tips)["Gruiformes"])) < 1e-10

measurements = {"stem": stem_length, "surviving_tip": tip_length, "new_tip": tip_length,
                "model_scale_px": scale, "raw_stem": raw_stem, "raw_tip": raw_tip}
with args.measurements.open("w", encoding="utf-8", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=measurements, delimiter="\t")
    writer.writeheader()
    writer.writerow(measurements)

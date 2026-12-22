"""Embed the measured input tables in the scripts saved with TreeViewer projects."""

import argparse
import json
from pathlib import Path

from PIL import Image


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("work", type=Path)
args = parser.parse_args()
scripts = Path(__file__).resolve().parent
reference = args.work / "bird-reference.rgb"
with Image.open(scripts.parent / "logs/tool_tasks/20261210-194151/bird-reference.png") as image:
    assert image.size == (1600, 1400)
    reference.write_bytes(image.convert("RGB").tobytes())
fixtures = {
    "TreeViewerCyp57Tracks.cs": {
        "__TRACK_TABLE__": (args.work / "cyp57-tracks.tsv").read_text(encoding="utf-8").strip(),
        "__LEGEND_TABLE__": (args.work / "cyp57-colours.tsv").read_text(encoding="utf-8").strip(),
        "__SCALE_TABLE__": (args.work / "cyp57-scale.tsv").read_text(encoding="utf-8").strip(),
    },
    "TreeViewerRestoreBird.cs": {
        "__BIRD_LENGTHS__": (args.work / "bird-reference-lengths.tsv").read_text(encoding="utf-8").splitlines()[1]
    },
    "TreeViewerBirdReferenceImage.cs": {
        "__REFERENCE_RGB__": reference.as_posix()
    },
}
for name, values in fixtures.items():
    source = (scripts / name).read_text(encoding="utf-8")
    for token, value in values.items():
        placeholder = f'"{token}"'
        assert source.count(placeholder) == 1
        source = source.replace(placeholder, json.dumps(value))
    (args.work / name).write_text(source, encoding="utf-8")

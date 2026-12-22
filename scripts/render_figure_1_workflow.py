"""Parse the manuscript workflow with Typora's bundled Mermaid and export its graph."""

import hashlib
import json
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TYPORA = Path("C:/Program Files/Typora/resources/lib.asar")


def mermaid_script():
    with TYPORA.open("rb") as archive:
        _, header_size, _, json_size = struct.unpack("<4I", archive.read(16))
        header = json.loads(archive.read(json_size))
        entry = header["files"]["diagram"]["files"]["mermaid.min.js"]
        archive.seek(8 + header_size + int(entry["offset"]))
        script = archive.read(entry["size"])
    assert hashlib.sha256(script).hexdigest() == entry["integrity"]["hash"]
    return script


def main(run):
    work = ROOT / "temp/figure_1" / run
    logs = ROOT / "logs/figure_1" / run
    source = ROOT / "scripts/figure_1_workflow.mmd"
    script = mermaid_script()
    bundle = work / "mermaid.min.js"
    bundle.write_bytes(script)
    result = subprocess.run(["node", str(ROOT / "scripts/parse_figure_1_workflow.cjs"),
                             str(bundle), str(source)], capture_output=True, encoding="utf-8",
                            timeout=10, check=True)
    graph = json.loads(result.stdout)
    (logs / "mermaid.json").write_text(json.dumps({
        "source": "scripts/figure_1_workflow.mmd", "renderer": "Mermaid bundled with Typora",
        "bundle_sha256": hashlib.sha256(script).hexdigest(),
        **graph,
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])

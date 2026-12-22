"""Check the FigTree and TreeViewer rerun against the same task inputs."""

import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
SVG = "{http://www.w3.org/2000/svg}"
UUID = re.compile(r"\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b", re.IGNORECASE)


def tsv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def labels(svg):
    return Counter("".join(node.itertext()).strip() for node in svg.iter(f"{SVG}text"))


def branch_styles(root, stroke=None):
    style = dict(field.strip().split(":", 1) for field in root.get("style", "").split(";") if ":" in field)
    stroke = style.get("stroke", stroke)
    if root.tag == f"{SVG}path":
        yield root.get("d"), stroke
    for child in root:
        yield from branch_styles(child, stroke)


def normalized(svg_path):
    names = {}
    return UUID.sub(lambda token: names.setdefault(token.group(), f"id-{len(names)}"),
                    svg_path.read_text(encoding="utf-8-sig"))


def check_figtree(run, old, genes):
    folder = run / "figtree"
    variants = {"base": (1600, 1400), "data": (1600, 1400),
                "circle": (1600, 1400), "portrait": (1400, 1600), "reopened": (1600, 1400)}
    trees = {}
    summary = {}
    for variant, dimensions in variants.items():
        name = f"figtree-{variant}"
        svg = ET.parse(folder / f"{name}.svg").getroot()
        trees[variant] = svg
        text = labels(svg)
        assert all(text[gene] == 1 for gene in genes)
        assert all(text[name] == 1 for name in ("Clan 2 (n=21)", "Mitochondrial (n=7)", "Liver"))
        assert (float(svg.get("width")), float(svg.get("height"))) == dimensions
        summary[variant] = {
            "tips": len(genes), "mrca_text_labels": 2, "dimensions_px": dimensions,
            "historical_png_sha256_equal": checksum(old / f"{name}.png") == checksum(folder / f"{name}.png"),
        }
        if variant != "reopened":
            assert checksum(old / f"{name}.nex") == checksum(folder / f"{name}.nex")
    liver_values = {}
    for variant in ("base", "data"):
        nexus = (folder / f"figtree-{variant}.nex").read_text(encoding="utf-8")
        liver_values[variant] = dict(re.findall(r"(\w+)\[&Liver=([-+eE.0-9]+)\]", nexus))
        assert set(liver_values[variant]) == genes
    changed = sorted(gene for gene in genes if liver_values["base"][gene] != liver_values["data"][gene])
    assert changed == ["CYP1A1", "CYP2E1"]
    base, updated = (list(branch_styles(trees[variant])) for variant in ("base", "data"))
    base_paths, updated_paths = dict(base), dict(updated)
    assert len(base_paths) == len(base) and len(updated_paths) == len(updated)
    assert base_paths.keys() == updated_paths.keys()
    recolored = sum(base_paths[key] != updated_paths[key] for key in base_paths)
    assert recolored > 0
    replay = json.loads((folder / "figtree-replay.json").read_text(encoding="utf-8-sig"))
    assert replay["max_channel_diff"] == 0 and replay["mean_abs_diff"] == 0
    return {"exports": summary, "changed_liver_values": changed, "changed_path_strokes": recolored,
            "paths_compared": len(base_paths), "reopen": replay}


def check_treeviewer(run, genes):
    folder = run / "treeviewer"
    circular = folder / "treeviewer-cyp57-circular.svg"
    reopen = folder / "reopened.svg"
    assert normalized(circular) == normalized(reopen)
    reopened_modules = (folder / "reopen.log").read_text(encoding="utf-8-sig")
    for module in ("Circular", "Branches", "Labels"):
        assert re.search(rf"^\s+#\d+\s+{module}\s+[0-9a-f-]+$", reopened_modules, flags=re.MULTILINE)
    panels = {}
    for path in (folder / "treeviewer-cyp57-rectangular.svg", circular, reopen):
        svg = ET.parse(path).getroot()
        text = labels(svg)
        assert set(text) == genes and all(count == 1 for count in text.values())
        panels[path.name] = {"tips": len(text), "paths": len(list(svg.iter(f"{SVG}path"))),
                             "viewBox": svg.get("viewBox")}
    verified = tsv(folder / "treeviewer-t4-validation.tsv")
    assert len(verified) == 3
    original_tree = ROOT / "logs/tool_tasks/20261210-194151/treeviewer-edited.nwk"
    old_digest = checksum(original_tree)
    bird_input = ROOT / "src/module/evolview/moderntreeviewer/examples/04-bird-orders.nwk"
    expected_birds = set(re.findall(r"([A-Za-z]+):", bird_input.read_text(encoding="utf-8"))) - {"Ciconiiformes"}
    assert len(expected_birds) == 22
    for trial in verified:
        identifier = trial["trial"]
        assert trial["leaves"] == trial["matched"] == "22" and float(trial["terminal_length"]) == 20.8
        assert trial["topology_equal"] == "TRUE" and float(trial["target_error"]) == float(trial["other_max_error"]) == 0
        tree = folder / f"t4-{identifier}/treeviewer-edited.nwk"
        trial["historical_newick_sha256_equal"] = checksum(tree) == old_digest
        assert trial["historical_newick_sha256_equal"]
        annotated = ET.parse(folder / f"treeviewer-{identifier}-annotated.svg").getroot()
        bird_labels = labels(annotated)
        assert set(bird_labels) == expected_birds | {"Group", "Index"}
        assert all(count == 1 for count in bird_labels.values())
    cyp_results = tsv(folder / "treeviewer-cyp57-validation.tsv")
    assert len(cyp_results) == 2 and all(row["topology_equal"] == "TRUE" for row in cyp_results)
    return {"exports": panels, "reopened_svg_equal_after_uuid_normalization": True,
            "reopened_svg_raw_equal": checksum(circular) == checksum(reopen),
            "cyp57_newick": cyp_results, "bird_trials": verified}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    genes = {row["gene"] for row in tsv(ROOT / "data/case_study/human_cyp57/human_cyp57_categorical.tsv")}
    assert len(genes) == 57
    result = {"figtree": check_figtree(args.run, ROOT / "logs/tool_tasks/20261210-212634-followup", genes),
              "treeviewer": check_treeviewer(args.run, genes)}
    print(json.dumps(result, indent=2))

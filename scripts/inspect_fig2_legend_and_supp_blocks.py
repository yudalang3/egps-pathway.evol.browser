"""Inspect Fig. 2 legend/image in main v7.docx and S1-S9 XML blocks in supplement v7.docx."""
from __future__ import annotations

import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

BASE = Path(
    r"c:\Users\yudal\Documents\project\eGPS2\jars\egps2_collections\egps-pathway.evol.browser"
    r"\manuscripts\ydl_curated_20261215"
)
MAIN_DOCX = BASE / "MTV_manuscript_main_20261215_v7.docx"
SUPP_DOCX = BASE / "MTV_manuscript_supplement_20261215_v7.docx"
W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
A_NS = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def el_text(el: ET.Element) -> str:
    return "".join(t.text or "" for t in el.iter(f"{W_NS}t")).strip()


def el_blips(el: ET.Element, rels: dict[str, str]) -> list[str]:
    out = []
    for b in el.iter(f"{A_NS}blip"):
        rid = b.attrib.get(f"{R_NS}embed", "")
        if rid:
            out.append(f"{rid}->{rels.get(rid, '?')}")
    return out


def read_rels(zf: zipfile.ZipFile) -> dict[str, str]:
    root = ET.fromstring(zf.read("word/_rels/document.xml.rels"))
    return {r.attrib["Id"]: r.attrib["Target"] for r in root}


def main() -> None:
    print("=== MAIN DOCX: PARAGRAPHS 130..140 ===")
    with zipfile.ZipFile(MAIN_DOCX) as zf:
        rels = read_rels(zf)
        body = ET.fromstring(zf.read("word/document.xml")).find(f"{W_NS}body")
        for i, el in enumerate(body):
            if 127 <= i <= 145:
                tag = el.tag.split("}")[-1]
                blips = el_blips(el, rels)
                print(f"[Main #{i:03d} <{tag}>] blips={blips} | {el_text(el)}")

    print("\n=== SUPP DOCX: BODY ELEMENTS 0..55 ===")
    with zipfile.ZipFile(SUPP_DOCX) as zf:
        rels = read_rels(zf)
        body = ET.fromstring(zf.read("word/document.xml")).find(f"{W_NS}body")
        for i, el in enumerate(body):
            if i > 55:
                break
            tag = el.tag.split("}")[-1]
            blips = el_blips(el, rels)
            txt = el_text(el).replace("\n", " ")
            print(f"[Supp #{i:03d} <{tag}>] blips={blips} | {txt[:140]}")


if __name__ == "__main__":
    main()

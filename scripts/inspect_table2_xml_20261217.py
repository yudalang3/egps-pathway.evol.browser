"""Inspect exact XML elements around Table 2, P052, P055, P083, P088 in v7.docx."""
from __future__ import annotations

import zipfile
from pathlib import Path
from lxml import etree as ET

DOCX = Path(
    r"c:\Users\yudal\Documents\project\eGPS2\jars\egps2_collections\egps-pathway.evol.browser"
    r"\manuscripts\ydl_curated_20261215\MTV_manuscript_main_20261215_v7.docx"
)
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def main() -> None:
    with zipfile.ZipFile(DOCX) as zf:
        body = ET.fromstring(zf.read("word/document.xml")).find(f"{W}body")
    for idx in [51, 52, 53, 55, 83, 88, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127]:
        el = body[idx]
        tag = el.tag.split("}")[-1]
        pb = len(el.findall(f".//{W}pageBreakBefore"))
        br = len(el.findall(f".//{W}br"))
        txt = "".join(el.itertext()).strip()
        print(f"#{idx:03d} <{tag}> pb={pb} br={br} | {txt[:180]!r}")
        if idx in (52, 55, 83, 120, 121, 124):
            runs = ["".join(t.text or "" for t in r.findall(f"{W}t")) for r in el.findall(f"{W}r")]
            print("    runs:", runs)


if __name__ == "__main__":
    main()

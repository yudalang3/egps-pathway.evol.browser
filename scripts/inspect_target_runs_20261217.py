"""Inspect exact XML runs of Main P029, P030, P133, P134, P135 and image2 dimensions."""
from __future__ import annotations

import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

MAIN_DOCX = Path(
    r"c:\Users\yudal\Documents\project\eGPS2\jars\egps2_collections\egps-pathway.evol.browser"
    r"\manuscripts\ydl_curated_20261215\MTV_manuscript_main_20261215_v7.docx"
)
W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def main() -> None:
    with zipfile.ZipFile(MAIN_DOCX) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    body = root.find(f"{W_NS}body")
    for idx in (29, 30, 132, 133, 134, 135):
        p = body[idx]
        print(f"=== MAIN P{idx:03d} ===")
        for ci, c in enumerate(p):
            tag = c.tag.split("}")[-1]
            if tag == "r":
                txt = "".join(t.text or "" for t in c.iter(f"{W_NS}t"))
                instr = "".join(t.text or "" for t in c.iter(f"{W_NS}instrText"))
                fld = [f.attrib.get(f"{W_NS}fldCharType") for f in c.iter(f"{W_NS}fldChar")]
                rpr = c.find(f"{W_NS}rPr")
                rpr_s = ET.tostring(rpr, encoding="unicode") if rpr is not None else ""
                bold = "w:b" in rpr_s
                italic = "w:i" in rpr_s
                if instr:
                    print(f"  [{ci:02d}] <r> INSTR({len(instr)} chars): {instr[:60]!r}")
                elif fld:
                    print(f"  [{ci:02d}] <r> FLDCHAR={fld}")
                elif txt:
                    print(f"  [{ci:02d}] <r> b={bold} i={italic} txt={txt!r}")
                else:
                    print(f"  [{ci:02d}] <r> (drawing/other)")
            elif tag != "pPr":
                print(f"  [{ci:02d}] <{tag}>")


if __name__ == "__main__":
    main()

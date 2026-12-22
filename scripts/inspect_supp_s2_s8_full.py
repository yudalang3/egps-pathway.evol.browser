"""Dump full XML text of Supp #000..#038 and search ALL paragraphs+tables for S2-S8 / Fig. 2."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

SUPP_DOCX = Path(
    r"c:\Users\yudal\Documents\project\eGPS2\jars\egps2_collections\egps-pathway.evol.browser"
    r"\manuscripts\ydl_curated_20261215\MTV_manuscript_supplement_20261215_v7.docx"
)
W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def ptxt(el: ET.Element) -> str:
    return "".join(t.text or "" for t in el.iter(f"{W_NS}t")).strip()


def main() -> None:
    with zipfile.ZipFile(SUPP_DOCX) as zf:
        body = ET.fromstring(zf.read("word/document.xml")).find(f"{W_NS}body")
    print("=== SUPP ELEMENTS 0..38 ===")
    for i, el in enumerate(body):
        if i <= 38:
            tag = el.tag.split("}")[-1]
            if tag == "tbl":
                print(f"[{i:03d} <tbl>]")
                for r_idx, tr in enumerate(el.findall(f"{W_NS}tr")):
                    for c_idx, tc in enumerate(tr.findall(f"{W_NS}tc")):
                        for p_idx, p in enumerate(tc.findall(f"{W_NS}p")):
                            t = ptxt(p)
                            if t:
                                print(f"    row{r_idx} col{c_idx} p{p_idx}: {t}")
            else:
                print(f"[{i:03d} <{tag}>] {ptxt(el)}")
        else:
            # check all remaining elements (including tables!) for S2-S8 or Fig. 2
            t = ptxt(el)
            if re.search(r"\b(?:S[2-8]|Fig(?:ure)?\.?\s*2)\b", t):
                print(f"[LATER MATCH #{i:03d}] {t}")


if __name__ == "__main__":
    main()

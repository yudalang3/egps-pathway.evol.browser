"""Inspect every occurrence of Fig. 2 / S2-S8 / Tables / Videos in main and supplement v7.docx."""
from __future__ import annotations

import re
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


def get_paras(path: Path) -> list[tuple[int, str]]:
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    body = root.find(f"{W_NS}body")
    out = []
    for i, el in enumerate(body):
        if el.tag != f"{W_NS}p":
            continue
        parts = []
        for t in el.iter(f"{W_NS}t"):
            if t.text:
                parts.append(t.text)
        txt = "".join(parts).strip()
        if txt:
            out.append((i, txt))
    return out


def main() -> None:
    print("========== MAIN DOCX: ALL Fig. 2 / S2-S8 / Table / Video MENTIONS ==========")
    for i, t in get_paras(MAIN_DOCX):
        if re.search(r"(?:Fig(?:ure)?\.?\s*2\b|S[2-8]\b|Table\s+\d|Video\s+S?\d|Supplementary\s+(?:Table|Video|Note|Data))", t, re.I):
            print(f"[Main P{i:03d}] {t}\n")

    print("========== SUPP DOCX: FIRST 60 NON-EMPTY PARAGRAPHS ==========")
    supp_paras = get_paras(SUPP_DOCX)
    print(f"Total non-empty paragraphs in SUPP: {len(supp_paras)}")
    for i, t in supp_paras[:60]:
        print(f"[Supp P{i:03d}] {t[:160]}")

    print("\n========== SUPP DOCX: ALL MENTIONS OF Fig. 2 or S2-S8 AFTER P60 ==========")
    for i, t in supp_paras[60:]:
        if re.search(r"(?:Fig(?:ure)?\.?\s*2\b|S[2-8]\b)", t, re.I):
            print(f"[Supp P{i:03d}] {t[:180]}")


if __name__ == "__main__":
    main()

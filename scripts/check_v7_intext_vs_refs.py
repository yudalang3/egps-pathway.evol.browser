"""Check every in-text author-year citation in v7.docx against the References list."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

DOCX = Path(
    r"c:\Users\yudal\Documents\project\eGPS2\jars\egps2_collections\egps-pathway.evol.browser"
    r"\manuscripts\ydl_curated_20261215\MTV_manuscript_main_20261215_v7.docx"
)
W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def para_text_accepted(p: ET.Element) -> str:
    parts: list[str] = []

    def walk(el: ET.Element) -> None:
        if el.tag == f"{W_NS}del":
            return
        if el.tag == f"{W_NS}t" and el.text:
            parts.append(el.text)
            return
        for c in el:
            walk(c)

    walk(p)
    return "".join(parts).strip()


def main() -> None:
    with zipfile.ZipFile(DOCX) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    body = root.find(f"{W_NS}body")
    assert body is not None

    body_texts = []
    for p in body.findall(f"{W_NS}p"):
        t = para_text_accepted(p)
        if t == "References":
            break
        if t:
            body_texts.append(t)

    full = "\n".join(body_texts)
    # Match patterns like "Author 2024", "Author and Author 2024", "Author et al. 2024", "GTEx Project 2024", "UniProt Consortium 2025"
    pat = re.compile(
        r"([A-Z][A-Za-zÀ-ÖØ-öø-ÿ\-]+(?:\s+(?:and\s+[A-Z][A-Za-zÀ-ÖØ-öø-ÿ\-]+|et al\.|Consortium|Project))?\s+(?:19|20)\d{2}[a-z]?)"
    )
    found = sorted(set(pat.findall(full)))
    print(f"Found {len(found)} unique author-year citation tokens before References:")
    for f in found:
        print("  -", f)


if __name__ == "__main__":
    main()

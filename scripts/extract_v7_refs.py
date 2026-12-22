"""Extract references and citations directly from MTV_manuscript_main_20261215_v7.docx."""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

DOCX = Path(
    r"c:\Users\yudal\Documents\project\eGPS2\jars\egps2_collections\egps-pathway.evol.browser"
    r"\manuscripts\ydl_curated_20261215\MTV_manuscript_main_20261215_v7.docx"
)
OUT = Path(
    r"c:\Users\yudal\Documents\project\eGPS2\jars\egps2_collections\egps-pathway.evol.browser"
    r"\logs\ydl_curated_20261215\v7_extracted_refs.json"
)
OUT.parent.mkdir(parents=True, exist_ok=True)

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def para_text_accepted(p: ET.Element) -> str:
    """Return text as it appears with all revisions accepted (skip w:del)."""
    parts: list[str] = []

    def walk(el: ET.Element) -> None:
        tag = el.tag
        if tag == f"{W_NS}del":
            return
        if tag == f"{W_NS}t":
            if el.text:
                parts.append(el.text)
            return
        if tag == f"{W_NS}tab":
            parts.append("\t")
            return
        if tag == f"{W_NS}br":
            parts.append("\n")
            return
        for child in el:
            walk(child)

    walk(p)
    return "".join(parts).strip()


def para_has_revisions(p: ET.Element) -> bool:
    for el in p.iter():
        if el.tag in (f"{W_NS}ins", f"{W_NS}del"):
            return True
    return False


def para_style(p: ET.Element) -> str:
    ppr = p.find(f"{W_NS}pPr")
    if ppr is None:
        return ""
    ps = ppr.find(f"{W_NS}pStyle")
    if ps is None:
        return ""
    return ps.attrib.get(f"{W_NS}val", "")


def main() -> None:
    with zipfile.ZipFile(DOCX) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    body = root.find(f"{W_NS}body")
    assert body is not None

    in_refs = False
    refs: list[dict] = []
    all_paras: list[dict] = []

    for idx, child in enumerate(body):
        if child.tag != f"{W_NS}p":
            continue
        style = para_style(child)
        text = para_text_accepted(child)
        if not text:
            continue
        all_paras.append({"idx": idx, "style": style, "text": text})
        if text == "References":
            in_refs = True
            continue
        if in_refs:
            if style in ("Heading1", "1") or text.startswith("Figure legends") or text.startswith("Figure "):
                in_refs = False
                continue
            refs.append({
                "index": len(refs) + 1,
                "para_idx": idx,
                "style": style,
                "has_revisions": para_has_revisions(child),
                "text": text,
            })

    # Find occurrences of Yu D / github / biorxiv / 2026 across whole document
    mentions = []
    for p in all_paras:
        low = p["text"].lower()
        if any(k in low for k in ("yu d", "yu et al", "biorxiv", "github.com", "yudalang", "egps", "2026")):
            mentions.append(p)

    payload = {
        "docx": str(DOCX),
        "ref_count": len(refs),
        "references": refs,
        "mentions_count": len(mentions),
        "mentions": mentions,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Extracted {len(refs)} references -> {OUT}")
    for r in refs:
        print(f"[{r['index']:02d}] {r['text']}")


if __name__ == "__main__":
    main()

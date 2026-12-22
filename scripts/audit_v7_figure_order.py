"""Audit exact appearance order of all Main Figures (with panels), Tables, and Supp Figs
in MTV_manuscript_main_20261215_v7.docx and MTV_manuscript_supplement_20261215_v7.docx.
"""
from __future__ import annotations

import json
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
OUT_JSON = Path(
    r"c:\Users\yudal\Documents\project\eGPS2\jars\egps2_collections\egps-pathway.evol.browser"
    r"\logs\ydl_curated_20261215\v7_figure_order_audit.json"
)
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def para_text_accepted(p: ET.Element) -> str:
    parts: list[str] = []

    def walk(el: ET.Element) -> None:
        if el.tag == f"{W_NS}del":
            return
        if el.tag == f"{W_NS}t" and el.text:
            parts.append(el.text)
            return
        if el.tag == f"{W_NS}tab":
            parts.append("\t")
            return
        for c in el:
            walk(c)

    walk(p)
    return "".join(parts).strip()


def para_style(p: ET.Element) -> str:
    ppr = p.find(f"{W_NS}pPr")
    if ppr is None:
        return ""
    ps = ppr.find(f"{W_NS}pStyle")
    return ps.attrib.get(f"{W_NS}val", "") if ps is not None else ""


def inspect_docx_meta(path: Path) -> dict:
    with zipfile.ZipFile(path) as zf:
        doc_xml = zf.read("word/document.xml").decode("utf-8", errors="replace")
        settings_xml = zf.read("word/settings.xml").decode("utf-8", errors="replace") if "word/settings.xml" in zf.namelist() else ""
        has_endnote = "ADDIN EN." in doc_xml
        ins_cnt = doc_xml.count("<w:ins ")
        del_cnt = doc_xml.count("<w:del ")
        track_on = "trackRevisions" in settings_xml
        embeds = [n for n in zf.namelist() if n.startswith("word/media/")]
    return {
        "size": path.stat().st_size,
        "mtime": path.stat().st_mtime,
        "has_endnote_fields": has_endnote,
        "track_revisions_on": track_on,
        "ins_count": ins_cnt,
        "del_count": del_cnt,
        "media_count": len(embeds),
    }


def expand_panel_spec(fig_num: int, spec: str) -> list[str]:
    """Expand 'a,b' or 'd–f' or 'a–c' into ['1a', '1b'] etc."""
    spec = spec.strip()
    if not spec:
        return [str(fig_num)]
    out = []
    # split by comma
    for chunk in re.split(r"\s*,\s*", spec):
        m_range = re.match(r"^([a-z])\s*[–\-]\s*([a-z])$", chunk)
        if m_range:
            c1, c2 = ord(m_range.group(1)), ord(m_range.group(2))
            for c in range(c1, c2 + 1):
                out.append(f"{fig_num}{chr(c)}")
        elif re.match(r"^[a-z]$", chunk):
            out.append(f"{fig_num}{chunk}")
        else:
            out.append(f"{fig_num}{chunk}")
    return out


def expand_supp_spec(spec: str) -> list[int]:
    """Expand 'S6–S8' or 'S2–S3' or 'S1' or 'S20, S21' into [6, 7, 8]."""
    out: list[int] = []
    # Match ranges like S6–S8 or S6-S8 or S6–8
    for m in re.finditer(r"S(\d+)(?:\s*[–\-]\s*S?(\d+))?", spec):
        a = int(m.group(1))
        b = int(m.group(2)) if m.group(2) else a
        out.extend(range(a, b + 1))
    return out


def audit_main() -> dict:
    with zipfile.ZipFile(MAIN_DOCX) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    body = root.find(f"{W_NS}body")
    assert body is not None

    section = "Frontmatter"
    in_legends = False
    body_mentions = []
    legend_mentions = []

    # Regexes for main figures (not preceded by Supp. / Supplementary)
    # Capture both Fig. / Figs. / Figure / Figures
    main_fig_re = re.compile(
        r"(?<!Supp\.\s)(?<!Supplementary\s)\b(?:Figs?\.|Figures?)\s+(\d+)([a-z](?:\s*(?:[–\-]|,)\s*[a-z])*)?"
    )
    supp_fig_re = re.compile(
        r"\b(?:Supp\.\s+Figs?\.|Supplementary\s+Figures?)\s+(S\d+(?:\s*(?:[–\-]|,)\s*S?\d+)*)"
    )
    table_re = re.compile(r"\b(Supp\.\s+Tables?|Supplementary\s+Tables?|Tables?)\s+(S?\d+(?:\s*[–\-]\s*S?\d+)?)")
    video_re = re.compile(r"\b(Supp\.\s+Videos?|Supplementary\s+Videos?|Videos?)\s+(S?\d+(?:\s*[–\-]\s*S?\d+)?)")

    for idx, child in enumerate(body):
        if child.tag != f"{W_NS}p":
            continue
        style = para_style(child)
        text = para_text_accepted(child)
        if not text:
            continue
        if style in ("Heading1", "1", "Heading2", "2") or text in (
            "Abstract", "Introduction", "Results", "Discussion",
            "Materials and Methods", "Conclusion", "Data Availability",
            "Code Availability", "References", "Figure legends",
        ):
            section = text
            if text.lower().startswith("figure legend"):
                in_legends = True

        # Find all matches in document order by character offset
        events = []
        for m in main_fig_re.finditer(text):
            # double check it's not preceded by "Supp. " or "Supplementary "
            prefix = text[max(0, m.start() - 16):m.start()]
            if re.search(r"(?:Supp\.|Supplementary)\s+$", prefix):
                continue
            fnum = int(m.group(1))
            panels = expand_panel_spec(fnum, m.group(2) or "")
            events.append((m.start(), "MAIN_FIG", m.group(0), fnum, panels))
        for m in supp_fig_re.finditer(text):
            nums = expand_supp_spec(m.group(1))
            events.append((m.start(), "SUPP_FIG", m.group(0), None, [f"S{n}" for n in nums]))
        for m in table_re.finditer(text):
            events.append((m.start(), "TABLE", m.group(0), None, [m.group(2)]))
        for m in video_re.finditer(text):
            events.append((m.start(), "VIDEO", m.group(0), None, [m.group(2)]))

        events.sort(key=lambda x: x[0])
        for pos, kind, raw, fnum, items in events:
            rec = {
                "para_idx": idx,
                "section": section,
                "kind": kind,
                "raw": raw,
                "fig_num": fnum,
                "items": items,
                "snippet": text[max(0, pos - 40):min(len(text), pos + 60)],
            }
            if in_legends or section == "References":
                legend_mentions.append(rec)
            else:
                body_mentions.append(rec)

    # First appearance tables (BODY ONLY, before Figure legends)
    first_main_fig = []
    seen_main_fig = set()
    first_panel_by_fig: dict[int, list[dict]] = {}
    seen_panels = set()
    first_supp = []
    seen_supp = set()

    for m in body_mentions:
        if m["kind"] == "MAIN_FIG":
            fn = m["fig_num"]
            if fn not in seen_main_fig:
                seen_main_fig.add(fn)
                first_main_fig.append({"fig": fn, "para_idx": m["para_idx"], "section": m["section"], "raw": m["raw"]})
            for item in m["items"]:
                if item != str(fn) and item not in seen_panels:
                    seen_panels.add(item)
                    first_panel_by_fig.setdefault(fn, []).append({
                        "panel": item,
                        "para_idx": m["para_idx"],
                        "section": m["section"],
                        "raw": m["raw"],
                        "snippet": m["snippet"],
                    })
        elif m["kind"] == "SUPP_FIG":
            for item in m["items"]:
                n = int(item[1:])
                if n not in seen_supp:
                    seen_supp.add(n)
                    first_supp.append({
                        "supp": item,
                        "num": n,
                        "para_idx": m["para_idx"],
                        "section": m["section"],
                        "raw": m["raw"],
                    })

    # Detect out-of-order main panels
    panel_issues = []
    for fn, plist in sorted(first_panel_by_fig.items()):
        letters = [p["panel"][len(str(fn)):] for p in plist]
        if letters != sorted(letters):
            panel_issues.append({"fig": fn, "observed_order": letters, "details": plist})

    # Detect out-of-order supp figs (in main body)
    supp_seq = [x["num"] for x in first_supp]
    supp_inversions = []
    max_so_far = 0
    for x in first_supp:
        if x["num"] < max_so_far:
            supp_inversions.append({"supp": x["supp"], "appeared_after_max": f"S{max_so_far}", **x})
        else:
            max_so_far = x["num"]

    # Also check missing S1..S57 in main body
    missing_in_body = [f"S{i}" for i in range(1, 58) if i not in seen_supp]

    return {
        "main_meta": inspect_docx_meta(MAIN_DOCX),
        "supp_meta": inspect_docx_meta(SUPP_DOCX),
        "first_main_fig": first_main_fig,
        "first_panel_by_fig": first_panel_by_fig,
        "panel_order_issues": panel_issues,
        "first_supp_order_count": len(first_supp),
        "first_supp_order": first_supp,
        "supp_inversions_in_body": supp_inversions,
        "supp_missing_in_body": missing_in_body,
        "body_mentions": body_mentions,
    }


def audit_supp_docx() -> dict:
    with zipfile.ZipFile(SUPP_DOCX) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    body = root.find(f"{W_NS}body")
    assert body is not None

    captions = []
    for idx, child in enumerate(body):
        if child.tag != f"{W_NS}p":
            continue
        t = para_text_accepted(child)
        if re.match(r"^(?:Supplementary\s+Figure|Supp\.\s+Fig\.)\s+S\d+", t):
            m = re.match(r"^(?:Supplementary\s+Figure|Supp\.\s+Fig\.)\s+S(\d+)", t)
            captions.append({"para_idx": idx, "num": int(m.group(1)), "text": t[:120]})
    return {"supp_caption_count": len(captions), "captions": captions}


def main() -> None:
    res = audit_main()
    res["supp_docx"] = audit_supp_docx()
    OUT_JSON.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=== DOCX META ===")
    print("MAIN:", res["main_meta"])
    print("SUPP:", res["supp_meta"])
    print("\n=== MAIN FIGURE FIRST APPEARANCE ===")
    for x in res["first_main_fig"]:
        print(f"  Fig. {x['fig']} -> para {x['para_idx']} ({x['section'][:45]}): {x['raw']}")

    print("\n=== MAIN FIGURE PANEL FIRST APPEARANCE ===")
    for fn, plist in sorted(res["first_panel_by_fig"].items()):
        seq = [p["panel"] for p in plist]
        ok = "OK" if seq == sorted(seq) else "OUT-OF-ORDER!!!"
        print(f"  Fig. {fn}: {seq}  [{ok}]")
        if ok != "OK":
            for p in plist:
                print(f"      {p['panel']} @ para {p['para_idx']} ({p['section'][:40]}): {p['raw']} | ...{p['snippet']}...")

    print("\n=== SUPP FIGURE FIRST APPEARANCE IN MAIN BODY ===")
    for x in res["first_supp_order"]:
        print(f"  {x['supp']:>3s} @ para {x['para_idx']:3d} ({x['section'][:40]}): {x['raw']}")

    print("\n=== SUPP FIGURE INVERSIONS IN BODY ===")
    if not res["supp_inversions_in_body"]:
        print("  None! Strictly monotonic!")
    else:
        for inv in res["supp_inversions_in_body"]:
            print(f"  OUT-OF-ORDER: {inv['supp']} appeared after {inv['appeared_after_max']} @ para {inv['para_idx']} ({inv['section'][:40]}) [{inv['raw']}]")

    print("\n=== SUPP FIGS MISSING FROM MAIN BODY ===")
    print(" ", res["supp_missing_in_body"])
    print(f"\n=== SUPP DOCX CAPTIONS COUNT: {res['supp_docx']['supp_caption_count']} ===")


if __name__ == "__main__":
    main()

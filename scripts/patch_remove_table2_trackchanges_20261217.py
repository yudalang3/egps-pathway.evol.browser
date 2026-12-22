"""Surgical OOXML Track Changes patch (Option 1): remove Table 2 & T3 pixel-error paragraph
directly on top of current manuscripts/ydl_curated_20261215/MTV_manuscript_main_20261215_v7.docx.

Preserves:
  - 100% of existing Track Changes from the Figure 2 / S2-S8 order fix
  - 100% of all 29 EndNote ADDIN EN.CITE fields and user formatting
  - Pre-patch backup archived in previous_versions/pre_remove_table2_20261217/
"""
from __future__ import annotations

import copy
import shutil
import zipfile
from pathlib import Path

from lxml import etree as ET

BASE = Path(
    r"c:\Users\yudal\Documents\project\eGPS2\jars\egps2_collections\egps-pathway.evol.browser"
    r"\manuscripts\ydl_curated_20261215"
)
DOCX = BASE / "MTV_manuscript_main_20261215_v7.docx"
BACKUP_DIR = BASE / "previous_versions" / "pre_remove_table2_20261217"
BACKUP_DOCX = BACKUP_DIR / "MTV_manuscript_main_20261215_v7.docx"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
XML_NS = "http://www.w3.org/XML/1998/namespace"
W = f"{{{W_NS}}}"
XML_SPACE = f"{{{XML_NS}}}space"

REV_AUTHOR = "MTV Remove Table 2"
REV_DATE = "2026-12-17T18:36:00Z"


class RevCounter:
    def __init__(self, root: ET._Element) -> None:
        max_id = 0
        for el in root.iter():
            vid = el.attrib.get(f"{W}id")
            if vid and vid.isdigit():
                max_id = max(max_id, int(vid))
        self._id = max_id + 10

    def next_id(self) -> str:
        self._id += 1
        return str(self._id)


def make_run(text: str, rpr: ET._Element | None, is_del: bool = False) -> ET._Element:
    r = ET.Element(f"{W}r")
    if rpr is not None:
        r.append(copy.deepcopy(rpr))
    t = ET.SubElement(r, f"{W}delText" if is_del else f"{W}t")
    t.set(XML_SPACE, "preserve")
    t.text = text
    return r


def make_del(runs: list[ET._Element], rc: RevCounter) -> ET._Element:
    d = ET.Element(f"{W}del")
    d.set(f"{W}id", rc.next_id())
    d.set(f"{W}author", REV_AUTHOR)
    d.set(f"{W}date", REV_DATE)
    for r in runs:
        d.append(r)
    return d


def make_ins(runs: list[ET._Element], rc: RevCounter) -> ET._Element:
    ins = ET.Element(f"{W}ins")
    ins.set(f"{W}id", rc.next_id())
    ins.set(f"{W}author", REV_AUTHOR)
    ins.set(f"{W}date", REV_DATE)
    for r in runs:
        ins.append(r)
    return ins


def mark_para_mark_deleted(p: ET._Element, rc: RevCounter) -> None:
    """Mark paragraph mark (pilcrow) as deleted in <w:pPr><w:rPr><w:del .../></w:rPr></w:pPr>."""
    ppr = p.find(f"{W}pPr")
    if ppr is None:
        ppr = ET.Element(f"{W}pPr")
        p.insert(0, ppr)
    rpr = ppr.find(f"{W}rPr")
    if rpr is None:
        rpr = ET.SubElement(ppr, f"{W}rPr")
    if rpr.find(f"{W}del") is None:
        d = ET.SubElement(rpr, f"{W}del")
        d.set(f"{W}id", rc.next_id())
        d.set(f"{W}author", REV_AUTHOR)
        d.set(f"{W}date", REV_DATE)


def delete_entire_para(p: ET._Element, rc: RevCounter, delete_pilcrow: bool = True) -> None:
    """Wrap all runs in paragraph into <w:del> (converting <w:t> to <w:delText>) and optionally delete pilcrow."""
    ppr = p.find(f"{W}pPr")
    non_ppr = [c for c in list(p) if c is not ppr]
    del_runs: list[ET._Element] = []
    for c in non_ppr:
        p.remove(c)
        if c.tag == f"{W}r":
            r_copy = copy.deepcopy(c)
            for t in list(r_copy.findall(f"{W}t")):
                t.tag = f"{W}delText"
                t.set(XML_SPACE, "preserve")
            del_runs.append(r_copy)
    if del_runs:
        p.append(make_del(del_runs, rc))
    if delete_pilcrow:
        mark_para_mark_deleted(p, rc)


def delete_entire_table(tbl: ET._Element, rc: RevCounter) -> None:
    """Mark every row of <w:tbl> as deleted (<w:trPr><w:del/></w:trPr>) and delete all cell text."""
    for tr in tbl.findall(f"{W}tr"):
        trpr = tr.find(f"{W}trPr")
        if trpr is None:
            trpr = ET.Element(f"{W}trPr")
            tr.insert(0, trpr)
        d = ET.SubElement(trpr, f"{W}del")
        d.set(f"{W}id", rc.next_id())
        d.set(f"{W}author", REV_AUTHOR)
        d.set(f"{W}date", REV_DATE)
        for tc in tr.findall(f"{W}tc"):
            for p in tc.findall(f"{W}p"):
                delete_entire_para(p, rc, delete_pilcrow=False)


def run_text(r: ET._Element) -> str:
    return "".join(t.text or "" for t in r.findall(f"{W}t"))


def replace_exact_run_del(p: ET._Element, old_text: str, rc: RevCounter) -> None:
    for child in list(p):
        if child.tag == f"{W}r" and run_text(child) == old_text:
            rpr = child.find(f"{W}rPr")
            pos = list(p).index(child)
            p.remove(child)
            p.insert(pos, make_del([make_run(old_text, rpr, is_del=True)], rc))
            return
    raise RuntimeError(f"Exact run not found: {old_text!r}")


def replace_substring_in_run(p: ET._Element, old_sub: str, new_sub: str, rc: RevCounter) -> None:
    for child in list(p):
        if child.tag != f"{W}r":
            continue
        if child.find(f"{W}fldChar") is not None or child.find(f"{W}instrText") is not None:
            continue
        txt = run_text(child)
        if old_sub in txt:
            rpr = child.find(f"{W}rPr")
            before, after = txt.split(old_sub, 1)
            pos = list(p).index(child)
            p.remove(child)
            cur = pos
            if before:
                p.insert(cur, make_run(before, rpr, is_del=False))
                cur += 1
            p.insert(cur, make_del([make_run(old_sub, rpr, is_del=True)], rc))
            cur += 1
            if new_sub:
                p.insert(cur, make_ins([make_run(new_sub, rpr, is_del=False)], rc))
                cur += 1
            if after:
                p.insert(cur, make_run(after, rpr, is_del=False))
            return
    raise RuntimeError(f"Substring not found: {old_sub!r}")


def main() -> None:
    # 1. Back up current v7.docx (idempotent)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    if not BACKUP_DOCX.exists():
        shutil.copy2(DOCX, BACKUP_DOCX)
        print(f"Backed up pre-Table2-removal v7.docx -> {BACKUP_DOCX}")

    with zipfile.ZipFile(BACKUP_DOCX, "r") as zin:
        doc_root = ET.fromstring(zin.read("word/document.xml"))
        settings_root = ET.fromstring(zin.read("word/settings.xml"))
        if settings_root.find(f"{W}trackRevisions") is None:
            settings_root.insert(0, ET.Element(f"{W}trackRevisions"))
        settings_bytes = ET.tostring(settings_root, xml_declaration=True, encoding="UTF-8", standalone=True)

        body = doc_root.find(f"{W}body")
        assert body is not None
        rc = RevCounter(doc_root)

        # --- Edit 1: Result 6 final paragraph (#052) -> tracked delete entire paragraph ---
        p52 = body[52]
        assert "Finally, revision task" in "".join(p52.itertext()) and "(Table 2)" in "".join(p52.itertext())
        delete_entire_para(p52, rc, delete_pilcrow=True)

        # --- Edit 2: Discussion (#055) -> remove "the T3 revision contrast reveals" & "(Table 2)" ---
        p55 = body[55]
        assert "fundamental distinction between canvas coordinates and node identity (Table 2)" in "".join(p55.itertext())
        # Runs in p55: [0] '...However, the ', [1] 'T3', [2] ' revision contrast reveals a fundamental ... (Table 2). ...'
        replace_substring_in_run(p55, "the ", "interactive graphical refinement introduces ", rc)
        replace_exact_run_del(p55, "T3", rc)
        replace_substring_in_run(p55, " revision contrast reveals ", "", rc)
        replace_substring_in_run(p55, " (Table 2)", "", rc)

        # --- Edit 3: Materials & Methods (#083) -> tighten T3 description (aligned with Fig. 3d, no Table 2 pixel scoring) ---
        p83 = body[83]
        assert "scoring text, arrow-tip, and curve-end drift" in "".join(p83.itertext())
        # Runs around T3 end: '...resized to portrait (1,400 × 1,600 ', 'px', '), scoring text, arrow-tip, and curve-end drift against a 1 ', 'px', ' tolerance. '
        replace_substring_in_run(
            p83,
            ", scoring text, arrow-tip, and curve-end drift against a 1 ",
            " to test annotation retention under data and geometry revisions",
            rc,
        )
        # Delete the trailing 'px' run right before ' tolerance. ' and ' tolerance' inside that run
        # Find the run ' tolerance. ' and the 'px' right before it
        children = list(p83)
        tol_idx = next(i for i, c in enumerate(children) if c.tag == f"{W}r" and run_text(c).startswith(" tolerance."))
        # Walk backwards to find the 'px' run right before tol_idx
        px_el = None
        for j in range(tol_idx - 1, -1, -1):
            if children[j].tag == f"{W}r" and run_text(children[j]) == "px":
                px_el = children[j]
                break
        assert px_el is not None
        px_pos = list(p83).index(px_el)
        px_rpr = px_el.find(f"{W}rPr")
        p83.remove(px_el)
        p83.insert(px_pos, make_del([make_run("px", px_rpr, is_del=True)], rc))
        replace_substring_in_run(p83, " tolerance", "", rc)

        # --- Edit 4: Entire Table 2 block (#119 page break, #120 title, #121 subtitle, #122 tbl, #123 blank, #124 notes) ---
        assert len(body[119].findall(f".//{W}br")) == 1
        assert "Table 2." in "".join(body[120].itertext())
        assert body[122].tag == f"{W}tbl"
        assert "Table 2 notes:" in "".join(body[124].itertext())

        delete_entire_para(body[119], rc, delete_pilcrow=True)
        delete_entire_para(body[120], rc, delete_pilcrow=True)
        delete_entire_para(body[121], rc, delete_pilcrow=True)
        delete_entire_table(body[122], rc)
        delete_entire_para(body[123], rc, delete_pilcrow=True)
        delete_entire_para(body[124], rc, delete_pilcrow=True)

        new_doc_bytes = ET.tostring(doc_root, xml_declaration=True, encoding="UTF-8", standalone=True)

        with zipfile.ZipFile(DOCX, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "word/document.xml":
                    zout.writestr(item, new_doc_bytes)
                elif item.filename == "word/settings.xml":
                    zout.writestr(item, settings_bytes)
                else:
                    zout.writestr(item, zin.read(item.filename))

    print(f"Patched Table 2 removal (Track Changes ON) -> {DOCX} ({DOCX.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()

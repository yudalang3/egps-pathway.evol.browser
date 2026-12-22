"""Direct surgical OOXML patcher with native Word Track Changes for:
  1) manuscripts/ydl_curated_20261215/MTV_manuscript_main_20261215_v7.docx
  2) manuscripts/ydl_curated_20261215/MTV_manuscript_supplement_20261215_v7.docx

NEVER rebuilds from Markdown or previous generator scripts.
Reads from the untouched pre-fix backups in previous_versions/pre_figorder_fix_20261217/,
preserves 100% of EndNote field codes (ADDIN EN.CITE), tables, styles, comments,
and every untouched paragraph byte-for-byte, enables <w:trackRevisions/>, and emits
native OOXML <w:del>/<w:ins> revisions ONLY where Figure 2 / S2-S8 ordering changes.
"""
from __future__ import annotations

import copy
import zipfile
from pathlib import Path

from lxml import etree as ET

BASE = Path(
    r"c:\Users\yudal\Documents\project\eGPS2\jars\egps2_collections\egps-pathway.evol.browser"
    r"\manuscripts\ydl_curated_20261215"
)
BACKUP = BASE / "previous_versions" / "pre_figorder_fix_20261217"
NEW_FIG2_JPG = BASE / "figures" / "figure_2.jpg"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
XML_NS = "http://www.w3.org/XML/1998/namespace"
W = f"{{{W_NS}}}"
XML_SPACE = f"{{{XML_NS}}}space"

REV_AUTHOR = "MTV Figure Order Fix"
REV_DATE = "2026-12-17T18:00:00Z"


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


def run_text(r: ET._Element) -> str:
    return "".join(t.text or "" for t in r.findall(f"{W}t"))


def clone_rpr_with_font(rpr: ET._Element | None, bold: bool | None = None, vert_align: str | None = None) -> ET._Element:
    out = copy.deepcopy(rpr) if rpr is not None else ET.Element(f"{W}rPr")
    if bold is True and out.find(f"{W}b") is None:
        ET.SubElement(out, f"{W}b")
        ET.SubElement(out, f"{W}bCs")
    elif bold is False:
        for tag in (f"{W}b", f"{W}bCs"):
            el = out.find(tag)
            if el is not None:
                out.remove(el)
    if vert_align is not None:
        va = out.find(f"{W}vertAlign")
        if va is None:
            va = ET.SubElement(out, f"{W}vertAlign")
        va.set(f"{W}val", vert_align)
    return out


def replace_exact_run_in_para(
    p: ET._Element,
    old_text: str,
    new_text: str,
    rc: RevCounter,
    occurrence: int = 1,
) -> None:
    """Replace the N-th <w:r> whose exact <w:t> text equals old_text with <w:del>+<w:ins>."""
    seen = 0
    for idx, child in enumerate(list(p)):
        if child.tag != f"{W}r":
            continue
        # Never touch field runs
        if child.find(f"{W}fldChar") is not None or child.find(f"{W}instrText") is not None:
            continue
        if run_text(child) == old_text:
            seen += 1
            if seen == occurrence:
                rpr = child.find(f"{W}rPr")
                del_el = make_del([make_run(old_text, rpr, is_del=True)], rc)
                ins_el = make_ins([make_run(new_text, rpr, is_del=False)], rc)
                pos = list(p).index(child)
                p.remove(child)
                p.insert(pos, del_el)
                p.insert(pos + 1, ins_el)
                return
    raise RuntimeError(f"Could not find occurrence #{occurrence} of exact run {old_text!r}")


def replace_substring_in_run(
    p: ET._Element,
    old_sub: str,
    new_sub: str,
    rc: RevCounter,
    occurrence: int = 1,
) -> None:
    """Replace a substring inside a single <w:r> cleanly with prefix + <w:del> + <w:ins> + suffix."""
    seen = 0
    for child in list(p):
        if child.tag != f"{W}r":
            continue
        if child.find(f"{W}fldChar") is not None or child.find(f"{W}instrText") is not None:
            continue
        txt = run_text(child)
        if old_sub in txt:
            seen += 1
            if seen == occurrence:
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
                p.insert(cur, make_ins([make_run(new_sub, rpr, is_del=False)], rc))
                cur += 1
                if after:
                    p.insert(cur, make_run(after, rpr, is_del=False))
                return
    raise RuntimeError(f"Could not find substring {old_sub!r} (occ {occurrence}) in paragraph")


def replace_whole_para_with_tracked_runs(
    p: ET._Element,
    new_specs: list[tuple[str, ET._Element | None]],
    rc: RevCounter,
    keep_prefix_runs: int = 0,
) -> None:
    """Wrap existing non-pPr runs (after keep_prefix_runs) in <w:del> and insert new_specs in <w:ins>."""
    ppr = p.find(f"{W}pPr")
    children = [c for c in list(p) if c is not ppr]
    kept = children[:keep_prefix_runs]
    old_children = children[keep_prefix_runs:]

    del_runs: list[ET._Element] = []
    for c in old_children:
        if c.tag == f"{W}r":
            txt = run_text(c)
            if txt:
                del_runs.append(make_run(txt, c.find(f"{W}rPr"), is_del=True))

    ins_runs = [make_run(txt, rpr, is_del=False) for txt, rpr in new_specs if txt]

    for c in old_children:
        p.remove(c)
    if del_runs:
        p.append(make_del(del_runs, rc))
    if ins_runs:
        p.append(make_ins(ins_runs, rc))


def enable_track_revisions(settings_bytes: bytes) -> bytes:
    root = ET.fromstring(settings_bytes)
    if root.find(f"{W}trackRevisions") is None:
        tr = ET.Element(f"{W}trackRevisions")
        root.insert(0, tr)
    return ET.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def patch_main_docx() -> None:
    src = BACKUP / "MTV_manuscript_main_20261215_v7.docx"
    dst = BASE / "MTV_manuscript_main_20261215_v7.docx"
    new_img_bytes = NEW_FIG2_JPG.read_bytes()

    with zipfile.ZipFile(src, "r") as zin:
        doc_root = ET.fromstring(zin.read("word/document.xml"))
        settings_bytes = enable_track_revisions(zin.read("word/settings.xml"))

        body = doc_root.find(f"{W}body")
        assert body is not None
        rc = RevCounter(doc_root)

        # --- 1. Main P029 (Result 2, para 1): surgical run-level replacements (EndNote field untouched!) ---
        p29 = body[29]
        assert "Advanced parameters" in "".join(p29.itertext())
        for old, new in [
            ("2d", "2a"),
            ("S6", "S2"),
            ("S8", "S4"),
            ("a,b", "b,c"),
            ("2a", "2b"),
            ("S2", "S5"),
            ("S3", "S6"),
            ("2b", "2c"),
            ("S4", "S7"),
        ]:
            # Careful: after replacing S6->S2, the next S2 is occurrence 1 among direct <w:r> children
            # (because previously replaced S6->S2 is wrapped inside <w:ins>, NOT a direct <w:r> child!).
            replace_exact_run_in_para(p29, old, new, rc, occurrence=1)

        # --- 2. Main P030 (Result 2, para 2): surgical run-level replacements ---
        p30 = body[30]
        assert "Replay fidelity was verified" in "".join(p30.itertext())
        for old, new in [
            ("2c", "2d"),
            ("a,b", "b,c"),
            ("S2", "S5"),
            ("S5", "S8"),
            ("2c", "2d"),
        ]:
            replace_exact_run_in_para(p30, old, new, rc, occurrence=1)

        # --- 3. Main P133 (Figure 2 title) ---
        p133 = body[133]
        assert "Figure 2." in "".join(p133.itertext())
        title_rpr = p133.find(f"{W}r/{W}rPr")
        replace_whole_para_with_tracked_runs(
            p133,
            [("Figure 2. Desktop JSONC parameter reload, interactive graphical editing, and pixel-exact R code recovery", title_rpr)],
            rc,
            keep_prefix_runs=0,
        )

        # --- 4. Main P134 (Figure 2 legend: reorder a -> b -> c -> d preserving exact bold/sup rPr!) ---
        p134 = body[134]
        assert "MTV-yytree preview" in "".join(p134.itertext())
        # Grab reference rPr for bold panel letter ('a'), regular body text, and superscript ('−14')
        bold_rpr = None
        reg_rpr = None
        sup_rpr = None
        for r in p134.findall(f"{W}r"):
            t = run_text(r)
            if t == "a" and bold_rpr is None:
                bold_rpr = r.find(f"{W}rPr")
            elif t.startswith(" preview on a three-track") and reg_rpr is None:
                reg_rpr = r.find(f"{W}rPr")
            elif t == "−14" and sup_rpr is None:
                sup_rpr = r.find(f"{W}rPr")
        assert bold_rpr is not None and reg_rpr is not None and sup_rpr is not None

        new_legend_specs = [
            ("a", bold_rpr),
            (" Upstream MTV-GUI configuration reproducibility: dual-pane Advanced parameters JSONC editor (top, 51 synced keys) and 11-tip primate tree comparing default settings against reloaded JSONC (bottom; 0 of 1,343,680 pixels differed from direct application). ", reg_rpr),
            ("b", bold_rpr),
            (" MTV-yytree preview on a three-track 23-tip bird-order tree with Snap To Point locking a red arrow onto the aligned Passeriformes tip; the status bar displays relative, percent, and pixel coordinates. ", reg_rpr),
            ("c", bold_rpr),
            (" Free-shape editor listing all nine free_* primitives, active layer stack, live R code (+ free_text(...) + free_arrow(...)), and Copy code (fresh R replay matched all 1,291,500 RGB pixels). ", reg_rpr),
            ("d", bold_rpr),
            (" View-invariance matrix (3 zooms × 3 pan offsets): snap-off distances (left), snap-on and replay audit summary (9/9 views ≤ 5.68 × 10", reg_rpr),
            ("−14", sup_rpr),
            (" px; 18/18 Windows & WSL2 replay fixtures; 27/27 byte-identical R replays; 63/63 export dimension checks; right), and matched crops at 1.50× zoom and (96, 72) px offset (bottom).", reg_rpr),
        ]
        replace_whole_para_with_tracked_runs(p134, new_legend_specs, rc, keep_prefix_runs=0)

        # --- 5. Main P135 (Figure 2 Alt text) ---
        p135 = body[135]
        assert "Alt text:" in "".join(p135.itertext())
        alt_bold_rpr = p135.findall(f"{W}r")[0].find(f"{W}rPr")
        alt_reg_rpr = p135.findall(f"{W}r")[1].find(f"{W}rPr")
        replace_whole_para_with_tracked_runs(
            p135,
            [
                (" Four-panel figure showing the MTV-GUI JSONC editor and primate-tree reload comparison, the yytree preview with snapped arrow, live R code generator, and 3-by-3 zoom-and-pan replay matrix with matched crops.", alt_reg_rpr),
            ],
            rc,
            keep_prefix_runs=1,  # keep "Alt text:" untouched!
        )

        new_doc_bytes = ET.tostring(doc_root, xml_declaration=True, encoding="UTF-8", standalone=True)

        with zipfile.ZipFile(dst, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "word/document.xml":
                    zout.writestr(item, new_doc_bytes)
                elif item.filename == "word/settings.xml":
                    zout.writestr(item, settings_bytes)
                elif item.filename == "word/media/image2.jpg":
                    zout.writestr(item, new_img_bytes)
                else:
                    zout.writestr(item, zin.read(item.filename))

    print(f"Patched MAIN docx -> {dst} ({dst.stat().st_size:,} bytes)")


def update_seq_cached_number(p: ET._Element, old_num: str, new_num: str) -> None:
    """Update the cached display number inside a Word SEQ field directly (never put <w:del> inside a dynamic field)."""
    in_sep = False
    for child in list(p):
        if child.tag != f"{W}r":
            continue
        fc = child.find(f"{W}fldChar")
        if fc is not None:
            ftype = fc.attrib.get(f"{W}fldCharType")
            if ftype == "separate":
                in_sep = True
            elif ftype == "end":
                in_sep = False
            continue
        if in_sep and run_text(child) == old_num:
            t_el = child.find(f"{W}t")
            assert t_el is not None
            t_el.text = new_num
            return
    raise RuntimeError(f"Could not find SEQ cached result {old_num!r} in paragraph: {''.join(p.itertext())[:80]!r}")


def set_page_break_before(p: ET._Element, enable: bool) -> None:
    ppr = p.find(f"{W}pPr")
    if ppr is None:
        ppr = ET.Element(f"{W}pPr")
        p.insert(0, ppr)
    pb = ppr.find(f"{W}pageBreakBefore")
    if enable and pb is None:
        ET.SubElement(ppr, f"{W}pageBreakBefore")
    elif not enable and pb is not None:
        ppr.remove(pb)


def patch_supp_docx() -> None:
    src = BACKUP / "MTV_manuscript_supplement_20261215_v7.docx"
    dst = BASE / "MTV_manuscript_supplement_20261215_v7.docx"

    with zipfile.ZipFile(src, "r") as zin:
        doc_root = ET.fromstring(zin.read("word/document.xml"))
        settings_bytes = enable_track_revisions(zin.read("word/settings.xml"))

        body = doc_root.find(f"{W}body")
        assert body is not None
        rc = RevCounter(doc_root)

        # --- 1. Index page updates (#002, #004, #005) ---
        p2 = body[2]
        assert "v6" in "".join(p2.itertext())
        replace_exact_run_in_para(p2, "v6", "v7", rc)

        p4 = body[4]  # old: <hyperlink FiguresS2>S2–S5</hyperlink> Interactive free-shape...
        p5 = body[5]  # old: <hyperlink FiguresS6>S6–S8</hyperlink> Saving and reloading...
        assert "S2–S5" in "".join(p4.itertext()) and "S6–S8" in "".join(p5.itertext())

        def replace_hyperlink_label(p: ET._Element, old_lbl: str, new_lbl: str) -> None:
            hl = p.find(f"{W}hyperlink")
            assert hl is not None, f"Missing hyperlink in TOC line {old_lbl}"
            replace_exact_run_in_para(hl, old_lbl, new_lbl, rc, occurrence=1)

        replace_hyperlink_label(p5, "S6–S8", "S2–S4")
        replace_hyperlink_label(p4, "S2–S5", "S5–S8")
        # Swap p5 before p4 so TOC order is S1 -> S2–S4 -> S5–S8 -> S9–S11 (keeping live bookmarks intact!)
        body.remove(p5)
        body.insert(list(body).index(p4), p5)

        # --- 2. Extract Block A (#13..#30: old S2-S5) and Block B (#31..#36: old S6-S8) ---
        block_a = [body[i] for i in range(13, 31)]  # 18 elements: #13..#21(Port), #22..#25(Land), #26..#30(Port)
        block_b = [body[i] for i in range(31, 37)]  # 6 elements: #31..#36 (originally Landscape!)

        assert "Matching three annotation tracks" in "".join(block_a[0].itertext())
        assert "Saving and reloading tree display settings" in "".join(block_b[0].itertext())

        # Clone exact Portrait sectPr breaker (from #30) and Landscape sectPr breaker (from #25)
        # so orientation stays:
        #   TOC+S1 (Portrait) -> [port_break] -> Block B S2-S4 (Landscape) -> [land_break]
        #   -> Block A S5-S6 (Portrait) -> S7 (Landscape) -> S8 (Portrait) -> S9+ (Landscape)
        port_break = copy.deepcopy(body[30])
        land_break = copy.deepcopy(body[25])
        # Remove extra pageBreakBefore on block_b[0] and block_a[0] since the section breaks already start new pages
        set_page_break_before(block_b[0], False)
        set_page_break_before(block_a[0], False)

        # --- 3. Update numbers INSIDE Block B (old S6–S8 -> new S2–S4) ---
        tbl_s67 = block_b[2]  # <w:tbl> containing S6 (row1 col0) and S7 (row1 col1)
        assert tbl_s67.tag == f"{W}tbl"
        rows = tbl_s67.findall(f"{W}tr")
        p_s6 = rows[1].findall(f"{W}tc")[0].findall(f"{W}p")[0]
        p_s7 = rows[1].findall(f"{W}tc")[1].findall(f"{W}p")[0]
        update_seq_cached_number(p_s6, "6", "2")
        update_seq_cached_number(p_s7, "7", "3")

        p_s8 = block_b[5]  # old #36: Supp. Fig. S8 ... applied in S7.
        update_seq_cached_number(p_s8, "8", "4")
        replace_substring_in_run(p_s8, "in S7.", "in S3.", rc)

        # --- 4. Update numbers INSIDE Block A (old S2–S5 -> new S5–S8) ---
        replace_substring_in_run(block_a[1], "S2–S5", "S5–S8", rc)   # old #14
        update_seq_cached_number(block_a[3], "2", "5")               # old #16
        update_seq_cached_number(block_a[7], "3", "6")               # old #20
        update_seq_cached_number(block_a[11], "4", "7")              # old #24
        replace_substring_in_run(block_a[14], "from S2", "from S5", rc)  # old #27
        replace_substring_in_run(block_a[14], "in S4.", "in S7.", rc)    # old #27
        update_seq_cached_number(block_a[16], "5", "8")              # old #29

        # --- 5. Physically move Block B (wrapped in Landscape section) before Block A ---
        for el in block_b:
            body.remove(el)
        insert_pos = list(body).index(block_a[0])
        moved_sequence = [port_break] + block_b + [land_break]
        for offset, el in enumerate(moved_sequence):
            body.insert(insert_pos + offset, el)

        new_doc_bytes = ET.tostring(doc_root, xml_declaration=True, encoding="UTF-8", standalone=True)

        with zipfile.ZipFile(dst, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "word/document.xml":
                    zout.writestr(item, new_doc_bytes)
                elif item.filename == "word/settings.xml":
                    zout.writestr(item, settings_bytes)
                else:
                    zout.writestr(item, zin.read(item.filename))

    print(f"Patched SUPP docx -> {dst} ({dst.stat().st_size:,} bytes)")


def main() -> None:
    patch_main_docx()
    patch_supp_docx()


if __name__ == "__main__":
    main()

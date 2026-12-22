"""Comprehensive 14-gate verification for MTV v6 self-contained manuscript package.

Gates 1-12: Inherited v5 editorial, evolutionary-biology, typography, vector-PDF,
            linear Supp. Fig. S1-S57, narrow-column gap, and biological source-data audits.
Gate 13 (NEW): Geometric bounding-box clearance check verifying EVERY full-width grey divider
               line across figures/figure_1..5.pdf has generous whitespace above (>=9 pt) and
               below (>=11 pt) before any adjacent text.
Gate 14 (NEW): Native Word Track Changes OOXML + Word COM audit verifying <w:trackRevisions/>,
               <w:ins>/<w:del> font compliance (Times New Roman + SimSun), and Word COM opening
               with TrackRevisions=True & Revisions.Count > 0 on both main and supplement .docx.
"""

from __future__ import annotations

import hashlib
import json
import re
import zipfile
from pathlib import Path

import fitz
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "manuscripts/ydl_curated_20261215"
PREV_V3 = PKG / "previous_versions/MTV_manuscript_main_20261215_v3.docx"
PREV_V4 = PKG / "previous_versions/MTV_manuscript_main_20261215_v4.docx"
PREV_V5 = PKG / "previous_versions/MTV_manuscript_main_20261215_v5.docx"
MAIN_MD = PKG / "MTV_manuscript_main_20261215_v6.md"
MAIN_DOCX = PKG / "MTV_manuscript_main_20261215_v6.docx"
MAIN_PDF = PKG / "MTV_manuscript_main_20261215_v6.pdf"
SUPP_MD = PKG / "MTV_manuscript_supplement_20261215_v6.md"
SUPP_DOCX = PKG / "MTV_manuscript_supplement_20261215_v6.docx"
SUPP_PDF = PKG / "MTV_manuscript_supplement_20261215_v6.pdf"
README_MD = PKG / "README_zh.md"
SD_ZIP = PKG / "MTV_source_data_20261215_v6.zip"
LOG_PATH = ROOT / "logs/ydl_curated_20261215/v6_verification_report.json"

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}

EXPECTED_RESULTS_H2 = [
    "The architecture of MTV orchestrates the strengths of standalone GUIs and R communities",
    "Human interactive edited graphics are recoverable from R code",
    "The rich annotation operations with ggplot-style grammar provided by the MTV duology",
    "Creative mode in MTV-GUI and diverse layout choices for different types of trees across MTV-GUI and MTV-yytree",
    "A novel arch layout combines the advantages of circular and rectangular layout",
    "Application of the MTV duology to human cytochrome P450 protein evolution",
]

REQUIRED_EDITORIAL_AND_BIOLOGY_PHRASES = [
    "classic rectangular layouts are suitable for interpretation",
    "accommodate large numbers of tips",
    "Applied to 57 human cytochrome P450 proteins",
    "distinguishing canvas-anchored callouts from identifier-anchored tree annotations",
    "facilitate easy interpretation of the tree",
    "rotate most tip labels away from horizontal",
    "Complementarily, MTV-yytree",
    "60 entries",
    "58 known human CYP pseudogenes",
    "all 10 human CYP clans",
    "visualization scaffold",
    "should not be used for branch-length-dependent comparative inference",
    "Genotype-Tissue Expression (GTEx) Project",
    "leaf_label_render",
    "Mammals",
    "Alpha and Beta",
    "MTV_source_data_20261215_v6.zip",
]

REQUIRED_NUMBERS = [
    "1,291,500", "1,343,680", "1,660,000", "3.38", "4.43", "272.46",
    "5.68", "18/18", "27/27", "63/63", "0.36", "2.7979", "0.006329",
    "1,308", "4,988.05", "32.06", "566.40", "517.71", "833.49",
]

FORBIDDEN_EXTERNAL_REFS = [
    "manuscripts/workthrough/",
    "manuscripts/mtv_mbe_20261214",
    "temp/figure_3/",
    "temp/appendix-",
    "temp/v6_assets",
    "data/case_study/",
]


def get_h1_list(docx_path: Path) -> list[str]:
    doc = Document(str(docx_path))
    return [p.text.strip() for p in doc.paragraphs if p.style.name == "Heading 1"]


def extract_accepted_text_from_xml(docx_path: Path) -> str:
    """Extract final accepted text (excluding w:del, including w:ins) from OOXML."""
    with zipfile.ZipFile(docx_path) as zf:
        root = etree.fromstring(zf.read("word/document.xml"))
    # Remove w:del subtrees on a copy to read accepted text cleanly
    for del_el in root.xpath(".//w:del", namespaces=NS):
        del_el.getparent().remove(del_el)
    return "\n".join("".join(p.xpath(".//w:t/text()", namespaces=NS)) for p in root.xpath(".//w:p", namespaces=NS))


def count_words_by_h1_accepted(docx_path: Path) -> dict[str, int]:
    with zipfile.ZipFile(docx_path) as zf:
        root = etree.fromstring(zf.read("word/document.xml"))
    for del_el in root.xpath(".//w:del", namespaces=NS):
        del_el.getparent().remove(del_el)
    counts: dict[str, int] = {}
    cur = "Frontmatter"
    for p in root.xpath(".//w:body/w:p", namespaces=NS):
        style_vals = p.xpath("./w:pPr/w:pStyle/@w:val", namespaces=NS)
        style_name = style_vals[0] if style_vals else ""
        txt = "".join(p.xpath(".//w:t/text()", namespaces=NS)).strip()
        if style_name in ("Heading1", "1"):
            cur = txt
            counts.setdefault(cur, 0)
            continue
        if txt:
            counts[cur] = counts.get(cur, 0) + len(txt.split())
    return counts


def check_fonts_and_revisions_strict(docx_path: Path) -> dict:
    """Verify Times New Roman + SimSun across EVERY w:r (normal, w:ins, AND w:del) + <w:trackRevisions/>."""
    with zipfile.ZipFile(docx_path) as zf:
        settings_xml = etree.fromstring(zf.read("word/settings.xml"))
        doc_xml = etree.fromstring(zf.read("word/document.xml"))

    has_track_rev = len(settings_xml.xpath("//w:trackRevisions", namespaces=NS)) > 0
    assert has_track_rev, f"Missing <w:trackRevisions/> in {docx_path.name} settings.xml!"

    ins_nodes = doc_xml.xpath("//w:ins", namespaces=NS)
    del_nodes = doc_xml.xpath("//w:del", namespaces=NS)
    assert len(ins_nodes) > 0 and len(del_nodes) > 0, (
        f"Expected both <w:ins> and <w:del> tracked revisions in {docx_path.name}, "
        f"got ins={len(ins_nodes)}, del={len(del_nodes)}"
    )

    checked_runs = 0
    rev_runs = 0
    bad = []
    for r in doc_xml.xpath("//w:r", namespaces=NS):
        txt = "".join(r.xpath("./w:t/text() | ./w:delText/text()", namespaces=NS))
        if not txt.strip():
            continue
        checked_runs += 1
        parent_tag = etree.QName(r.getparent()).localname
        if parent_tag in ("ins", "del"):
            rev_runs += 1
        rFonts_list = r.xpath("./w:rPr/w:rFonts", namespaces=NS)
        if not rFonts_list:
            bad.append(("missing_rFonts", parent_tag, txt[:30]))
            continue
        rf = rFonts_list[0]
        asc = rf.get(f"{{{NS['w']}}}ascii")
        ea = rf.get(f"{{{NS['w']}}}eastAsia")
        if asc != "Times New Roman" or ea != "SimSun":
            bad.append((asc, ea, parent_tag, txt[:30]))
    assert not bad, f"Non-compliant fonts in {docx_path.name}: {bad[:10]}"
    return {
        "track_revisions_flag": has_track_rev,
        "ins_nodes": len(ins_nodes),
        "del_nodes": len(del_nodes),
        "total_compliant_runs": checked_runs,
        "revision_compliant_runs": rev_runs,
    }


def check_supp_fig_linearity(md_text: str) -> list[int]:
    results_block = md_text.split("# Results", 1)[1].split("# Discussion", 1)[0]
    pattern = re.compile(r"Supp\.\s+Figs?\.\s+([S0-9–\-,\s]+)")
    seen: list[int] = []
    seen_set: set[int] = set()
    for m in pattern.finditer(results_block):
        expr = m.group(1)
        for token in re.split(r",\s*", expr.strip()):
            token = token.strip().rstrip(".;)")
            if not token:
                continue
            r_match = re.fullmatch(r"S?(\d+)[–-]S?(\d+)", token)
            s_match = re.fullmatch(r"S?(\d+)", token)
            if r_match:
                for k in range(int(r_match.group(1)), int(r_match.group(2)) + 1):
                    if k not in seen_set:
                        seen.append(k)
                        seen_set.add(k)
            elif s_match:
                k = int(s_match.group(1))
                if k not in seen_set:
                    seen.append(k)
                    seen_set.add(k)
    assert seen == list(range(1, 58)), f"Non-linear or incomplete Supp. Fig. citations: {seen}"
    return seen


def check_divider_clearance_pdfs() -> dict:
    """Gate 13: Verify every full-width grey divider line in figure_1..5.pdf has clean spacing above & below."""
    clearance_report = {}
    for idx in range(1, 6):
        pdf_p = PKG / f"figures/figure_{idx}.pdf"
        with fitz.open(pdf_p) as d:
            page = d[0]
            pw = page.rect.width
            words = page.get_text("words")
            dividers = []
            for drw in page.get_drawings():
                rect = drw["rect"]
                col = drw.get("color")
                if rect.width > 0.75 * pw and rect.height < 2.0 and col is not None:
                    # Match light grey VEIL (#D8E1E8 ~= (0.847, 0.882, 0.910))
                    if col[0] > 0.78 and col[1] > 0.80 and col[2] > 0.82:
                        dividers.append(round((rect.y0 + rect.y1) / 2.0, 2))
            dividers = sorted(set(dividers))
            assert len(dividers) >= 1, f"Expected >=1 full-width section divider in figure_{idx}.pdf"
            fig_entries = []
            for y_line in dividers:
                above_gaps = [y_line - w[3] for w in words if w[3] <= y_line + 0.5]
                below_gaps = [w[1] - y_line for w in words if w[1] >= y_line - 0.5]
                min_above = round(min(above_gaps), 2) if above_gaps else 999.0
                min_below = round(min(below_gaps), 2) if below_gaps else 999.0
                assert min_above >= 9.0, f"figure_{idx}.pdf divider y={y_line} too close to text above ({min_above} pt)"
                assert min_below >= 11.0, f"figure_{idx}.pdf divider y={y_line} too close to text below ({min_below} pt)"
                fig_entries.append({"y_pt": y_line, "clear_above_pt": min_above, "clear_below_pt": min_below})
            clearance_report[f"figure_{idx}"] = fig_entries
    return clearance_report


def verify_track_changes_in_word_com() -> dict:
    import win32com.client  # type: ignore

    results = {}
    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        for label, path in (("main_v6", MAIN_DOCX), ("supplement_v6", SUPP_DOCX)):
            doc = word.Documents.Open(str(path.resolve()), ReadOnly=True)
            try:
                tr = bool(doc.TrackRevisions)
                rc = int(doc.Revisions.Count)
                assert tr, f"Word COM reported TrackRevisions=False for {path.name}"
                assert rc > 0, f"Word COM reported 0 revisions for {path.name}"
                results[label] = {"track_revisions": tr, "revisions_count": rc}
            finally:
                doc.Close(False)
    finally:
        word.Quit()
    return results


def main():
    # Gate 1: Dynamic H1 alignment with v3.docx
    v3_h1 = get_h1_list(PREV_V3)
    v6_h1 = get_h1_list(MAIN_DOCX)
    assert v6_h1 == v3_h1, f"H1 mismatch vs v3:\nv3={v3_h1}\nv6={v6_h1}"

    # Gate 2: Results H2 headings
    main_doc = Document(str(MAIN_DOCX))
    h2_list = [p.text.strip() for p in main_doc.paragraphs if p.style.name == "Heading 2"]
    results_h2 = h2_list[:6]
    assert results_h2 == EXPECTED_RESULTS_H2, f"Results H2 mismatch: {results_h2}"

    # Gate 3: Editorial, evolutionary biology & v6 visual update phrases present in accepted text
    main_full = extract_accepted_text_from_xml(MAIN_DOCX)
    supp_full = extract_accepted_text_from_xml(SUPP_DOCX)
    for phrase in REQUIRED_EDITORIAL_AND_BIOLOGY_PHRASES:
        assert phrase in main_full, f"Missing required editorial/biology/v6 phrase: '{phrase}'"

    # Gate 4 + Gate 14 (OOXML part): Strict fonts across ALL runs (incl. w:ins & w:del) + <w:trackRevisions/>
    main_font_rev = check_fonts_and_revisions_strict(MAIN_DOCX)
    supp_font_rev = check_fonts_and_revisions_strict(SUPP_DOCX)

    in_body = {"abstract", "introduction", "results", "discussion", "materials and methods",
               "conclusion", "data availability", "code availability"}
    cur_sec = "frontmatter"
    body_checked = 0
    bad_fmt = []
    t2_intro_checked = False
    for p in main_doc.paragraphs:
        txt = "".join(p._p.xpath(".//w:t/text()")).strip()
        if p.style.name == "Heading 1":
            cur_sec = txt.lower()
            continue
        if txt.startswith("Table 1."):
            cur_sec = "tables"
            continue
        if p.style.name == "Heading 2" or not txt:
            continue
        if txt.startswith("Each revision started from the same base drawing"):
            t2_intro_checked = True
            assert p.paragraph_format.left_indent is None and p.paragraph_format.first_line_indent is None, \
                "Table 2 intro paragraph has hanging indent!"
        if cur_sec in in_body:
            body_checked += 1
            if p.paragraph_format.line_spacing != 1.5:
                bad_fmt.append(("spacing", p.paragraph_format.line_spacing, txt[:40]))
            if p.alignment != WD_ALIGN_PARAGRAPH.JUSTIFY:
                bad_fmt.append(("align", str(p.alignment), txt[:40]))
    assert t2_intro_checked, "Could not locate Table 2 intro paragraph"
    assert body_checked >= 25 and not bad_fmt, f"Body formatting errors: {bad_fmt[:10]}"

    # Gate 5: Zero LaTeX/Markdown/symbol leakage
    for name, txt in (("main", main_full), ("supplement", supp_full)):
        assert "$" not in txt, f"Raw '$' leaked in {name}"
        assert "\\log" not in txt, f"Raw '\\log' leaked in {name}"
        assert "`" not in txt, f"Raw backtick leaked in {name}"
        assert "**" not in txt, f"Raw '**' leaked in {name}"

    # Gate 6: Consistent US English spelling across prose, supplement, and SVGs
    main_no_refs = MAIN_MD.read_text(encoding="utf-8").split("# References", 1)[0] + \
                   MAIN_MD.read_text(encoding="utf-8").split("**Table 1.", 1)[1]
    for label, txt in (("main_prose", main_no_refs), ("supplement", SUPP_MD.read_text(encoding="utf-8"))):
        uk_hits = re.findall(r"\b(colours?|coloured|grey|visualise[ds]?|unlabelled|labelled)\b", txt, re.I)
        assert not uk_hits, f"UK spelling remained in {label}: {uk_hits}"
    for svg_p in sorted((PKG / "figures").glob("*.svg")):
        uk_svg = re.findall(r"\b(colours?|coloured|grey)\b", svg_p.read_text(encoding="utf-8"), re.I)
        assert not uk_svg, f"UK spelling remained in {svg_p.name}: {uk_svg}"

    # Gate 7: 100% Self-Contained & zero external path references
    scan_files = [
        MAIN_MD, SUPP_MD, README_MD,
        ROOT / "scripts/render_curated_figures_20261215_v6.py",
        ROOT / "scripts/build_ydl_curated_20261215_v6_docx.py",
        ROOT / "scripts/build_ydl_curated_20261215_v6_supplement.py",
    ]
    for fpath in scan_files:
        content = fpath.read_text(encoding="utf-8")
        for bad_ref in FORBIDDEN_EXTERNAL_REFS:
            assert bad_ref not in content, f"External path reference '{bad_ref}' found in {fpath.name}"
    for md_f in (SUPP_MD, README_MD):
        for target in re.findall(r"\]\((\./[^)#]+)\)", md_f.read_text(encoding="utf-8")):
            assert (PKG / target).exists(), f"Broken local link '{target}' in {md_f.name}"

    # Gate 8: Main figures (6x3 formats) & Supplement S1..S57 linear order
    for i in range(1, 7):
        for ext in ("jpg", "svg", "pdf"):
            assert (PKG / f"figures/figure_{i}.{ext}").exists(), f"Missing figure_{i}.{ext}"
    supp_order = check_supp_fig_linearity(MAIN_MD.read_text(encoding="utf-8"))

    # Gate 9: Main PDF pure vector figure verification
    vector_fig_chars = {}
    with fitz.open(MAIN_PDF) as mpdf:
        main_pdf_pages = len(mpdf)
        for idx, page in enumerate(list(mpdf)[-6:], start=1):
            c_len = len(page.get_text())
            assert c_len > 900, f"Figure {idx} PDF page lacks vector text ({c_len} chars)"
            vector_fig_chars[f"Figure_{idx}_page_{page.number + 1}"] = c_len

    # Gate 10: Supplement PDF narrow-column word-gap verification
    with fitz.open(SUPP_PDF) as spdf:
        supp_pdf_pages = len(spdf)
        assert supp_pdf_pages == 36, f"Expected 36 supplement pages, got {supp_pdf_pages}"
        p17_words = spdf[16].get_text("words")
        by_line: dict[tuple[int, int], list[tuple[float, float, str]]] = {}
        for x0, y0, x1, y1, w, bno, lno, wno in p17_words:
            by_line.setdefault((bno, lno), []).append((x0, x1, w))
        p17_max_gap = 0.0
        for ws in by_line.values():
            ws.sort()
            for i in range(len(ws) - 1):
                if ws[i][2] == "|" or ws[i + 1][2] == "|":
                    continue
                gap = ws[i + 1][0] - ws[i][1]
                if gap < 80:
                    p17_max_gap = max(p17_max_gap, gap)
        assert p17_max_gap < 8.0, f"Wide word gap still present on Supp Page 17: {p17_max_gap:.2f} pt"

    # Gate 11: Source Data ZIP biological & v6 completeness + SHA256 audit
    with zipfile.ZipFile(SD_ZIP, "r") as zf:
        names = set(zf.namelist())
        prov = json.loads(zf.read("Figure6_cyp57_case_study/input-provenance.json").decode("utf-8"))
        for bio_file, exp_sha in prov["sha256"].items():
            member = f"Figure6_cyp57_case_study/{bio_file}"
            assert member in names, f"Missing biological dataset {member} in source data zip"
            assert hashlib.sha256(zf.read(member)).hexdigest() == exp_sha, f"SHA256 mismatch for {member}"
        for req_member in (
            "Figure2_code_recovery_jsonc/primates.jsonc",
            "Figure3_annotations_comparison/rich_annotation_example28_run4.json",
            "Figure3_annotations_comparison/run7_interaction_scene.json",
            "Figure3_annotations_comparison/run7_snap_mammals_audit.json",
            "Benchmark_trees_GPL3/APE-DATA-GPL-3.txt",
            "Benchmark_trees_GPL3/SOURCES.txt",
        ):
            assert req_member in names, f"Missing required source-data member: {req_member}"

        checksum_lines = [ln.strip() for ln in zf.read("SHA256SUMS.txt").decode("utf-8").splitlines() if ln.strip()]
        for ln in checksum_lines:
            expected_hex, rel_path = ln.split("  ", 1)
            actual_hex = hashlib.sha256(zf.read(rel_path)).hexdigest()
            assert actual_hex == expected_hex, f"SHA256 mismatch in zip for {rel_path}"

    # Gate 12: Scientific metrics & tables
    for num in REQUIRED_NUMBERS:
        assert num in main_full, f"Missing required metric: {num}"
    assert len(main_doc.tables) == 2

    # Gate 13 (NEW): Geometric divider-line clearance across Figures 1-5 PDFs
    divider_clearance = check_divider_clearance_pdfs()

    # Gate 14 (NEW): Live Word COM Track Changes verification
    word_com_revisions = verify_track_changes_in_word_com()

    v3_wc = count_words_by_h1_accepted(PREV_V3)
    v5_wc = count_words_by_h1_accepted(PREV_V5)
    v6_wc = count_words_by_h1_accepted(MAIN_DOCX)
    main_sections = ("Abstract", "Introduction", "Results", "Discussion", "Materials and Methods", "Conclusion")

    report = {
        "status": "PASSED",
        "package_version": "v6_visual_upgrade_and_track_changes",
        "gates_passed": 14,
        "h1_headings_matching_v3": v6_h1,
        "results_h2_headings": results_h2,
        "main_docx_fonts_and_revisions": main_font_rev,
        "supp_docx_fonts_and_revisions": supp_font_rev,
        "word_com_track_changes_verified": word_com_revisions,
        "main_body_paragraphs_1_5x_justified": body_checked,
        "table2_intro_hanging_indent_fixed": True,
        "divider_clearance_pt": divider_clearance,
        "supp_page17_max_word_gap_pt": round(p17_max_gap, 2),
        "main_pdf_pages": main_pdf_pages,
        "supp_pdf_pages": supp_pdf_pages,
        "vector_figure_pdf_extractable_chars": vector_fig_chars,
        "supp_fig_linear_citations_verified": len(supp_order),
        "source_data_zip_files_sha256_verified": len(checksum_lines),
        "cyp57_biological_datasets_sha256_verified": len(prov["sha256"]),
        "word_counts_v3_v5_v6": {
            sec: {"v3": v3_wc.get(sec, 0), "v5": v5_wc.get(sec, 0), "v6": v6_wc.get(sec, 0)}
            for sec in (*main_sections, "Data Availability", "Code Availability", "Figure legends")
        },
        "main_text_totals": {
            "v3": sum(v3_wc.get(s, 0) for s in main_sections),
            "v5": sum(v5_wc.get(s, 0) for s in main_sections),
            "v6": sum(v6_wc.get(s, 0) for s in main_sections),
        },
    }
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

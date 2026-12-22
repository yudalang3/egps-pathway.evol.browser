"""Comprehensive 12-gate editorial, biological, typesetting, and vector-PDF audit for v5 package."""

from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import fitz
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "manuscripts/ydl_curated_20261215"
PREV_V3 = PKG / "previous_versions/MTV_manuscript_main_20261215_v3.docx"
PREV_V4 = PKG / "previous_versions/MTV_manuscript_main_20261215_v4.docx"
MAIN_MD = PKG / "MTV_manuscript_main_20261215_v5.md"
MAIN_DOCX = PKG / "MTV_manuscript_main_20261215_v5.docx"
MAIN_PDF = PKG / "MTV_manuscript_main_20261215_v5.pdf"
SUPP_MD = PKG / "MTV_manuscript_supplement_20261215_v5.md"
SUPP_DOCX = PKG / "MTV_manuscript_supplement_20261215_v5.docx"
SUPP_PDF = PKG / "MTV_manuscript_supplement_20261215_v5.pdf"
README_MD = PKG / "README_zh.md"
SD_ZIP = PKG / "MTV_source_data_20261215_v5.zip"
LOG_PATH = ROOT / "logs/ydl_curated_20261215/v5_verification_report.json"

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
    "MTV_source_data_20261215_v5.zip",
]

REQUIRED_NUMBERS = [
    "3.38 ms", "5,000", "18/18", "27/27", "63/63", "5.68",
    "1,291,500", "1,343,680", "1,660,000", "2.07", "2.82",
    "278,784", "112,896", "4,988.05", "32.06", "272.46",
    "0.36", "2.7979", "0.006329", "0.007595",
]

FORBIDDEN_EXTERNAL_REFS = [
    "orig_matrials",
    "workthrough",
    "whole_manuscripts_20261214",
    "temp/",
    "logs/c5_",
    "logs/c6_",
    "logs/figure_",
    "logs/layout_geometry",
    "../",
]


def get_h1_list(docx_path: Path) -> list[str]:
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    with zipfile.ZipFile(docx_path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    h1s = []
    for p in root.findall(".//w:body/w:p", ns):
        pPr = p.find("w:pPr", ns)
        pStyle = pPr.find("w:pStyle", ns) if pPr is not None else None
        val = pStyle.attrib.get(f"{{{ns['w']}}}val", "") if pStyle is not None else ""
        if val in ("Heading1", "1"):
            txt = "".join(t.text or "" for t in p.findall(".//w:t", ns)).strip()
            if txt:
                h1s.append(txt)
    return h1s


def count_words_by_h1(docx_path: Path) -> dict[str, int]:
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    with zipfile.ZipFile(docx_path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    totals: dict[str, int] = {}
    cur = "Frontmatter"
    for p in root.findall(".//w:body/w:p", ns):
        txt = "".join(t.text or "" for t in p.findall(".//w:t", ns)).strip()
        if not txt:
            continue
        pPr = p.find("w:pPr", ns)
        pStyle = pPr.find("w:pStyle", ns) if pPr is not None else None
        val = pStyle.attrib.get(f"{{{ns['w']}}}val", "") if pStyle is not None else ""
        if val in ("Heading1", "1"):
            cur = txt
            continue
        if val in ("Heading2", "21"):
            continue
        totals[cur] = totals.get(cur, 0) + len(txt.split())
    return totals


def check_fonts_strict(docx_path: Path) -> int:
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    with zipfile.ZipFile(docx_path) as zf:
        xml_root = ET.fromstring(zf.read("word/document.xml"))
    bad = []
    run_count = 0
    for r in xml_root.findall(".//w:r", ns):
        txt = "".join(t.text or "" for t in r.findall(".//w:t", ns))
        if not txt:
            continue
        run_count += 1
        rPr = r.find("w:rPr", ns)
        rFonts = rPr.find("w:rFonts", ns) if rPr is not None else None
        if rFonts is None:
            bad.append(("missing_rFonts", txt[:30]))
        else:
            asc = rFonts.attrib.get(f"{{{ns['w']}}}ascii")
            ea = rFonts.attrib.get(f"{{{ns['w']}}}eastAsia")
            if asc != "Times New Roman" or ea != "SimSun":
                bad.append(((asc, ea), txt[:30]))
    assert not bad, f"{docx_path.name}: non-compliant fonts found: {bad[:10]}"
    return run_count


def extract_full_text(docx_path: Path) -> str:
    doc = Document(str(docx_path))
    chunks = [p.text for p in doc.paragraphs]
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                chunks.append(cell.text)
    return "\n".join(chunks)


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


def main():
    # Gate 1: Dynamic H1 alignment with v3.docx
    v3_h1 = get_h1_list(PREV_V3)
    v5_h1 = get_h1_list(MAIN_DOCX)
    assert v5_h1 == v3_h1, f"H1 mismatch vs v3:\nv3={v3_h1}\nv5={v5_h1}"

    # Gate 2: Results H2 headings
    main_doc = Document(str(MAIN_DOCX))
    h2_list = [p.text.strip() for p in main_doc.paragraphs if p.style.name == "Heading 2"]
    results_h2 = h2_list[:6]
    assert results_h2 == EXPECTED_RESULTS_H2, f"Results H2 mismatch: {results_h2}"

    # Gate 3: Editorial & evolutionary biology fixes present
    main_full = extract_full_text(MAIN_DOCX)
    supp_full = extract_full_text(SUPP_DOCX)
    for phrase in REQUIRED_EDITORIAL_AND_BIOLOGY_PHRASES:
        assert phrase in main_full, f"Missing required editorial/biology fix phrase: '{phrase}'"

    # Gate 4: Strict typography + Table 2 intro paragraph zero hanging-indent bug check
    main_runs = check_fonts_strict(MAIN_DOCX)
    supp_runs = check_fonts_strict(SUPP_DOCX)

    in_body = {"abstract", "introduction", "results", "discussion", "materials and methods",
               "conclusion", "data availability", "code availability"}
    cur_sec = "frontmatter"
    body_checked = 0
    bad_fmt = []
    t2_intro_checked = False
    for p in main_doc.paragraphs:
        txt = p.text.strip()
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
                "Table 2 intro paragraph still has hanging indent!"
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

    # Gate 6: Consistent US English spelling across prose, supplement, and SVGs (excluding reference titles)
    main_no_refs = MAIN_MD.read_text(encoding="utf-8").split("# References", 1)[0] + \
                   MAIN_MD.read_text(encoding="utf-8").split("**Table 1.", 1)[1]
    for label, txt in (("main_prose", main_no_refs), ("supplement", SUPP_MD.read_text(encoding="utf-8"))):
        uk_hits = re.findall(r"\b(colours?|coloured|grey|visualise[ds]?|labelled)\b", txt, re.I)
        assert not uk_hits, f"UK spelling remained in {label}: {uk_hits}"
    for svg_p in sorted((PKG / "figures").glob("*.svg")):
        uk_svg = re.findall(r"\b(colours?|coloured|grey)\b", svg_p.read_text(encoding="utf-8"), re.I)
        assert not uk_svg, f"UK spelling remained in {svg_p.name}: {uk_svg}"

    # Gate 7: 100% Self-Contained & zero external path references
    scan_files = [
        MAIN_MD, SUPP_MD, README_MD,
        ROOT / "scripts/render_curated_figures_20261215_v5.py",
        ROOT / "scripts/build_ydl_curated_20261215_v5_docx.py",
        ROOT / "scripts/build_ydl_curated_20261215_v5_supplement.py",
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
        # Page 17 (3-col rectangular cladograms) previously had >25 pt inter-word gaps; verify <= 8 pt now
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

    # Gate 11: Source Data ZIP biological completeness & SHA256 audit
    with zipfile.ZipFile(SD_ZIP, "r") as zf:
        names = set(zf.namelist())
        prov = json.loads(zf.read("Figure6_cyp57_case_study/input-provenance.json").decode("utf-8"))
        for bio_file, exp_sha in prov["sha256"].items():
            member = f"Figure6_cyp57_case_study/{bio_file}"
            assert member in names, f"Missing biological dataset {member} in source data zip"
            assert hashlib.sha256(zf.read(member)).hexdigest() == exp_sha, f"SHA256 mismatch for {member}"
        assert "Figure2_code_recovery_jsonc/primates.jsonc" in names
        assert "Benchmark_trees_GPL3/APE-DATA-GPL-3.txt" in names
        assert "Benchmark_trees_GPL3/SOURCES.txt" in names

        checksum_lines = [ln.strip() for ln in zf.read("SHA256SUMS.txt").decode("utf-8").splitlines() if ln.strip()]
        for ln in checksum_lines:
            expected_hex, rel_path = ln.split("  ", 1)
            actual_hex = hashlib.sha256(zf.read(rel_path)).hexdigest()
            assert actual_hex == expected_hex, f"SHA256 mismatch in zip for {rel_path}"

    # Gate 12: Scientific metrics, tables, and word counts across v3 -> v4 -> v5
    for num in REQUIRED_NUMBERS:
        assert num in main_full, f"Missing required metric: {num}"
    assert len(main_doc.tables) == 2

    v3_wc = count_words_by_h1(PREV_V3)
    v4_wc = count_words_by_h1(PREV_V4)
    v5_wc = count_words_by_h1(MAIN_DOCX)
    main_sections = ("Abstract", "Introduction", "Results", "Discussion", "Materials and Methods", "Conclusion")

    report = {
        "status": "PASSED",
        "package_version": "v5_editorial_and_biology_audited",
        "h1_headings_matching_v3": v5_h1,
        "results_h2_headings": results_h2,
        "main_docx_compliant_runs": main_runs,
        "supp_docx_compliant_runs": supp_runs,
        "main_body_paragraphs_1_5x_justified": body_checked,
        "table2_intro_hanging_indent_fixed": True,
        "supp_page17_max_word_gap_pt": round(p17_max_gap, 2),
        "main_pdf_pages": main_pdf_pages,
        "supp_pdf_pages": supp_pdf_pages,
        "vector_figure_pdf_extractable_chars": vector_fig_chars,
        "supp_fig_linear_citations_verified": len(supp_order),
        "source_data_zip_files_sha256_verified": len(checksum_lines),
        "cyp57_biological_datasets_sha256_verified": len(prov["sha256"]),
        "word_counts_v3_v4_v5": {
            sec: {"v3": v3_wc.get(sec, 0), "v4": v4_wc.get(sec, 0), "v5": v5_wc.get(sec, 0)}
            for sec in (*main_sections, "Data Availability", "Code Availability", "Figure legends")
        },
        "main_text_totals": {
            "v3": sum(v3_wc.get(s, 0) for s in main_sections),
            "v4": sum(v4_wc.get(s, 0) for s in main_sections),
            "v5": sum(v5_wc.get(s, 0) for s in main_sections),
        },
    }
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

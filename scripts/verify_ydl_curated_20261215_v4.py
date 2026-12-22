"""Comprehensive 9-gate automated audit for the self-contained v4 MTV manuscript package."""

from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "manuscripts/ydl_curated_20261215"
PREV_V3 = PKG / "previous_versions/MTV_manuscript_main_20261215_v3.docx"
MAIN_MD = PKG / "MTV_manuscript_main_20261215_v4.md"
MAIN_DOCX = PKG / "MTV_manuscript_main_20261215_v4.docx"
MAIN_PDF = PKG / "MTV_manuscript_main_20261215_v4.pdf"
SUPP_MD = PKG / "MTV_manuscript_supplement_20261215_v4.md"
SUPP_DOCX = PKG / "MTV_manuscript_supplement_20261215_v4.docx"
SUPP_PDF = PKG / "MTV_manuscript_supplement_20261215_v4.pdf"
README_MD = PKG / "README_zh.md"
SD_ZIP = PKG / "MTV_source_data_20261215_v4.zip"
LOG_PATH = ROOT / "logs/ydl_curated_20261215/v4_verification_report.json"

EXPECTED_RESULTS_H2 = [
    "The architecture of MTV orchestrates the strengths of standalone GUIs and R communities",
    "Human interactive edited graphics are recoverable from R code",
    "The rich annotation operations with ggplot-style grammar provided by the MTV duology",
    "Creative mode in MTV-GUI and diverse layout choices for different types of trees across MTV-GUI and MTV-yytree",
    "A novel arch layout combines the advantages of circular and rectangular layout",
    "Application of the MTV duology to human cytochrome P450 protein evolution",
]

REQUIRED_NUMBERS = [
    "3.38 ms",
    "5,000",
    "18/18",
    "27/27",
    "63/63",
    "5.68",
    "1,291,500",
    "1,343,680",
    "1,660,000",
    "2.07",
    "2.82",
    "278,784",
    "112,896",
    "4,988.05",
    "32.06",
    "272.46",
    "0.36",
    "2.7979",
    "0.006329",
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
    """Extract level-1 headings from Word XML (handles both English 'Heading 1' and localized '1')."""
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


def get_paragraphs_before_results(docx_path: Path) -> list[str]:
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    with zipfile.ZipFile(docx_path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    paras = []
    for p in root.findall(".//w:body/w:p", ns):
        txt = "".join(t.text or "" for t in p.findall(".//w:t", ns)).strip()
        if not txt:
            continue
        pPr = p.find("w:pPr", ns)
        pStyle = pPr.find("w:pStyle", ns) if pPr is not None else None
        val = pStyle.attrib.get(f"{{{ns['w']}}}val", "") if pStyle is not None else ""
        if val in ("Heading1", "1") and txt == "Results":
            break
        paras.append(txt)
    return paras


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
    """Verify Supp. Figs. S1..S57 are cited in strictly increasing first-appearance order in Results."""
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
                a, b = int(r_match.group(1)), int(r_match.group(2))
                for k in range(a, b + 1):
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
    # Gate 1: Exact verbatim preservation before Results vs v3.docx
    v3_pre = get_paragraphs_before_results(PREV_V3)
    v4_pre = get_paragraphs_before_results(MAIN_DOCX)
    assert len(v3_pre) == len(v4_pre), f"Pre-Results paragraph count mismatch: v3={len(v3_pre)} vs v4={len(v4_pre)}"
    for idx, (a, b) in enumerate(zip(v3_pre, v4_pre), 1):
        assert a == b, f"Pre-Results paragraph {idx} altered!\nv3: {a}\nv4: {b}"

    # Gate 2: Dynamic H1 alignment with v3.docx (never hardcoded!)
    v3_h1 = get_h1_list(PREV_V3)
    v4_h1 = get_h1_list(MAIN_DOCX)
    assert v4_h1 == v3_h1, f"H1 order mismatch vs v3:\nv3: {v3_h1}\nv4: {v4_h1}"

    # Gate 3: Updated Results H2 headings
    main_doc = Document(str(MAIN_DOCX))
    h2_list = [p.text.strip() for p in main_doc.paragraphs if p.style.name == "Heading 2"]
    results_h2 = h2_list[:6]
    assert results_h2 == EXPECTED_RESULTS_H2, f"Results H2 mismatch:\n{results_h2}"

    # Gate 4: Strict typography across BOTH Main and Supplement DOCX
    main_runs = check_fonts_strict(MAIN_DOCX)
    supp_runs = check_fonts_strict(SUPP_DOCX)

    in_body = {"abstract", "introduction", "results", "discussion", "materials and methods",
               "conclusion", "data availability", "code availability"}
    cur_sec = "frontmatter"
    body_checked = 0
    bad_fmt = []
    for p in main_doc.paragraphs:
        if p.style.name == "Heading 1":
            cur_sec = p.text.strip().lower()
            continue
        if p.style.name == "Heading 2" or not p.text.strip():
            continue
        if cur_sec in in_body:
            body_checked += 1
            if p.paragraph_format.line_spacing != 1.5:
                bad_fmt.append(("spacing", p.paragraph_format.line_spacing, p.text[:40]))
            if p.alignment != WD_ALIGN_PARAGRAPH.JUSTIFY:
                bad_fmt.append(("align", str(p.alignment), p.text[:40]))
    assert body_checked >= 25 and not bad_fmt, f"Body formatting errors: {bad_fmt[:10]}"

    # Gate 5: Zero LaTeX/Markdown/symbol leakage in both DOCX files
    main_full = extract_full_text(MAIN_DOCX)
    supp_full = extract_full_text(SUPP_DOCX)
    for name, txt in (("main", main_full), ("supplement", supp_full)):
        assert "$" not in txt, f"Raw '$' leaked in {name}"
        assert "\\log" not in txt, f"Raw '\\log' leaked in {name}"
        assert "`" not in txt, f"Raw backtick leaked in {name}"
        assert "**" not in txt, f"Raw '**' leaked in {name}"

    # Gate 6: 100% Self-Contained & zero external path references
    scan_files = [
        MAIN_MD,
        SUPP_MD,
        README_MD,
        ROOT / "scripts/render_curated_figures_20261215_v4.py",
        ROOT / "scripts/build_ydl_curated_20261215_v4_docx.py",
        ROOT / "scripts/build_ydl_curated_20261215_v4_supplement.py",
    ]
    for fpath in scan_files:
        content = fpath.read_text(encoding="utf-8")
        for bad_ref in FORBIDDEN_EXTERNAL_REFS:
            assert bad_ref not in content, f"External path reference '{bad_ref}' found in {fpath.name}"
    # Verify every relative Markdown link/image in SUPP_MD and README_MD resolves inside PKG
    for md_f in (SUPP_MD, README_MD):
        for target in re.findall(r"\]\((\./[^)#]+)\)", md_f.read_text(encoding="utf-8")):
            assert (PKG / target).exists(), f"Broken local link '{target}' in {md_f.name}"

    # Gate 7: Main figures (6), Supplement figures (57 lossless + strict linear S1..S57), PDFs
    for i in range(1, 7):
        assert (PKG / f"figures/figure_{i}.jpg").exists()
        assert (PKG / f"figures/figure_{i}.svg").exists()
    with zipfile.ZipFile(MAIN_DOCX) as zf:
        main_media = [n for n in zf.namelist() if n.startswith("word/media/")]
        assert len(main_media) == 6, f"Expected 6 main embedded figures, found {len(main_media)}"
    with zipfile.ZipFile(SUPP_DOCX) as zf:
        supp_media = [n for n in zf.namelist() if n.startswith("word/media/")]
        assert len(supp_media) == 57, f"Expected 57 supp embedded figures, found {len(supp_media)}"
    supp_order = check_supp_fig_linearity(MAIN_MD.read_text(encoding="utf-8"))
    pdf_status = {
        "main_pdf_exists": MAIN_PDF.exists() and MAIN_PDF.stat().st_size > 100_000,
        "supp_pdf_exists": SUPP_PDF.exists() and SUPP_PDF.stat().st_size > 100_000,
    }
    assert pdf_status["main_pdf_exists"] and pdf_status["supp_pdf_exists"], f"PDF missing: {pdf_status}"

    # Gate 8: Source Data ZIP integrity & SHA256 verification
    with zipfile.ZipFile(SD_ZIP, "r") as zf:
        names = set(zf.namelist())
        assert "README.txt" in names and "SHA256SUMS.txt" in names
        for fig_prefix in (
            "Figure1_architecture_performance/",
            "Figure2_code_recovery_jsonc/",
            "Figure3_annotations_comparison/",
            "Figure4_creative_mode_layouts/",
            "Figure5_arch_benchmark/",
            "Figure6_cyp57_case_study/",
        ):
            assert any(n.startswith(fig_prefix) for n in names), f"Missing {fig_prefix} in source_data zip"
        checksum_lines = [ln.strip() for ln in zf.read("SHA256SUMS.txt").decode("utf-8").splitlines() if ln.strip()]
        for ln in checksum_lines:
            expected_hex, rel_path = ln.split("  ", 1)
            actual_hex = hashlib.sha256(zf.read(rel_path)).hexdigest()
            assert actual_hex == expected_hex, f"SHA256 mismatch in zip for {rel_path}"

    # Gate 9: Scientific numbers, citations, tables, and v3 -> v4 word count delta
    for num in REQUIRED_NUMBERS:
        assert num in main_full, f"Missing required metric in main DOCX: {num}"
    for i in range(1, 7):
        assert f"Fig. {i}" in main_full and f"Figure {i}." in main_full
    for i in (1, 2):
        assert f"Table {i}" in main_full
    assert len(main_doc.tables) == 2

    v3_wc = count_words_by_h1(PREV_V3)
    v4_wc = count_words_by_h1(MAIN_DOCX)
    main_sections = ("Abstract", "Introduction", "Results", "Discussion", "Materials and Methods", "Conclusion")
    v3_main_total = sum(v3_wc.get(s, 0) for s in main_sections)
    v4_main_total = sum(v4_wc.get(s, 0) for s in main_sections)
    v3_post_intro = sum(v3_wc.get(s, 0) for s in ("Results", "Discussion", "Materials and Methods", "Conclusion"))
    v4_post_intro = sum(v4_wc.get(s, 0) for s in ("Results", "Discussion", "Materials and Methods", "Conclusion"))

    report = {
        "status": "PASSED",
        "pre_results_verbatim_paragraphs_verified": len(v4_pre),
        "h1_headings_matching_v3": v4_h1,
        "results_h2_headings": results_h2,
        "main_docx_compliant_runs": main_runs,
        "supp_docx_compliant_runs": supp_runs,
        "main_body_paragraphs_1_5x_justified": body_checked,
        "main_embedded_figures": len(main_media),
        "supp_embedded_figures": len(supp_media),
        "supp_fig_citation_order_count": len(supp_order),
        "source_data_zip_files_sha256_verified": len(checksum_lines),
        "pdf_outputs": pdf_status,
        "word_count_comparison": {
            sec: {
                "v3": v3_wc.get(sec, 0),
                "v4": v4_wc.get(sec, 0),
                "delta_pct": round((v4_wc.get(sec, 0) - v3_wc.get(sec, 0)) / max(1, v3_wc.get(sec, 0)) * 100, 1),
            }
            for sec in (*main_sections, "Data Availability", "Code Availability", "Figure legends")
        },
        "summary_totals": {
            "main_text_v3_words": v3_main_total,
            "main_text_v4_words": v4_main_total,
            "main_text_reduction_pct": round((v4_main_total - v3_main_total) / v3_main_total * 100, 1),
            "results_and_below_v3_words": v3_post_intro,
            "results_and_below_v4_words": v4_post_intro,
            "results_and_below_reduction_pct": round((v4_post_intro - v3_post_intro) / v3_post_intro * 100, 1),
        },
    }
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

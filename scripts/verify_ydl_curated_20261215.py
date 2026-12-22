"""Automated audit of the reorganized ydl_curated_20261215 manuscript, figures, and Word file."""

from __future__ import annotations

import json
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
CURATED = ROOT / "manuscripts/ydl_curated_20261215"
MD_PATH = CURATED / "MTV_manuscript_main_20261215_v2.md"
DOCX_PATH = CURATED / "MTV_manuscript_main_20261215_v2.docx"
FIG_DIR = CURATED / "figures"
LOG_PATH = ROOT / "logs/ydl_curated_20261215/verification_report.json"

EXPECTED_H1 = [
    "Abstract",
    "Introduction",
    "Results",
    "Materials and Methods",
    "Discussion",
    "Conclusion",
    "Data Availability",
    "Code Availability",
    "References",
    "Figure legends",
]

EXPECTED_RESULTS_H2 = [
    "The architecture of MTV orchestrates the strengths of standalone GUIs and R communities",
    "Human interactive edited graphics are recoverable from R code",
    "Rich annotation operations provided by the MTV duology",
    "Diverse layout choices for different types of trees across MTV-GUI and MTV-yytree",
    "A novel arch layout combines the advantages of circular and rectangular layout",
    "Application of the MTV duology to human cytochrome P450 protein evolution",
]

BANNED_LEGACY_STRINGS = [
    "Windows replay audit",
    "WSL2 replay audit",
    "Trace coordinates",
    "Endpoint measurements",
    "Replay pixels",
    "First qualifying dimensions",
    "ARM64 macOS acceptance remain open",
    "Final-package R validation",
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
]


def main():
    md_text = MD_PATH.read_text(encoding="utf-8")
    doc = Document(str(DOCX_PATH))

    # 1. Verify top-level H1 outline matches v1.docx strictly
    h1_list = [p.text.strip() for p in doc.paragraphs if p.style.name == "Heading 1"]
    assert h1_list == EXPECTED_H1, f"H1 mismatch: {h1_list} vs {EXPECTED_H1}"

    # 2. Verify Results 6 H2 headings
    h2_list = [p.text.strip() for p in doc.paragraphs if p.style.name == "Heading 2"]
    results_h2 = h2_list[:6]
    assert results_h2 == EXPECTED_RESULTS_H2, f"Results H2 mismatch:\n{results_h2}\nvs\n{EXPECTED_RESULTS_H2}"

    # 3. Verify all 6 figures exist (both JPG and SVG) and are embedded in DOCX
    fig_stats = {}
    for i in range(1, 7):
        jpg = FIG_DIR / f"figure_{i}.jpg"
        svg = FIG_DIR / f"figure_{i}.svg"
        assert jpg.exists() and jpg.stat().st_size > 100_000, f"Invalid {jpg}"
        assert svg.exists() and svg.stat().st_size > 50_000, f"Invalid {svg}"
        fig_stats[f"figure_{i}"] = {"jpg_bytes": jpg.stat().st_size, "svg_bytes": svg.stat().st_size}

    with zipfile.ZipFile(DOCX_PATH) as zf:
        media = sorted(n for n in zf.namelist() if n.startswith("word/media/"))
        assert len(media) == 6, f"Expected 6 embedded figures, found {media}"
        xml_root = ET.fromstring(zf.read("word/document.xml"))

    # 4. Verify typography: every run in DOCX uses Times New Roman (ascii/hAnsi) and SimSun (eastAsia)
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    bad_fonts = []
    run_count = 0
    for r in xml_root.findall(".//w:r", ns):
        txt = "".join(t.text or "" for t in r.findall(".//w:t", ns))
        if not txt:
            continue
        run_count += 1
        rPr = r.find("w:rPr", ns)
        rFonts = rPr.find("w:rFonts", ns) if rPr is not None else None
        if rFonts is None:
            bad_fonts.append(("missing_rFonts", txt[:30]))
        else:
            asc = rFonts.attrib.get(f"{{{ns['w']}}}ascii")
            ea = rFonts.attrib.get(f"{{{ns['w']}}}eastAsia")
            if asc != "Times New Roman" or ea != "SimSun":
                bad_fonts.append(((asc, ea), txt[:30]))
    assert not bad_fonts, f"Found non-compliant fonts: {bad_fonts[:10]}"

    # 5. Verify body paragraph line spacing = 1.5 and justified alignment
    in_body_sections = {"abstract", "introduction", "results", "materials and methods",
                        "discussion", "conclusion", "data availability", "code availability"}
    cur_sec = "frontmatter"
    body_checked = 0
    bad_spacing = []
    for p in doc.paragraphs:
        if p.style.name == "Heading 1":
            cur_sec = p.text.strip().lower()
            continue
        if p.style.name == "Heading 2" or not p.text.strip():
            continue
        if cur_sec in in_body_sections:
            body_checked += 1
            if p.paragraph_format.line_spacing != 1.5:
                bad_spacing.append(("spacing", p.paragraph_format.line_spacing, p.text[:40]))
            if p.alignment != WD_ALIGN_PARAGRAPH.JUSTIFY:
                bad_spacing.append(("align", str(p.alignment), p.text[:40]))
    assert body_checked >= 25 and not bad_spacing, f"Body formatting issues: {bad_spacing[:10]}"

    # 6. Verify no raw LaTeX dollars, backticks, or markdown bold markers leaked into DOCX text
    full_docx_text = "\n".join(p.text for p in doc.paragraphs)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                full_docx_text += "\n" + cell.text
    assert "$" not in full_docx_text, "Raw LaTeX '$' leaked into DOCX!"
    assert "`" not in full_docx_text, "Raw Markdown backtick '`' leaked into DOCX!"
    assert "**" not in full_docx_text, "Raw Markdown '**' leaked into DOCX!"
    for banned in BANNED_LEGACY_STRINGS:
        assert banned not in full_docx_text, f"Banned legacy string found: {banned}"

    # 7. Verify all key experimental numbers, Fig. 1-6, Table 1-2 citations exist
    for num in REQUIRED_NUMBERS:
        assert num in full_docx_text, f"Missing verified metric: {num}"
    for i in range(1, 7):
        assert f"Fig. {i}" in full_docx_text or f"Figure {i}" in full_docx_text, f"Missing Fig. {i} citation"
    for i in (1, 2):
        assert f"Table {i}" in full_docx_text, f"Missing Table {i} citation"
    assert len(doc.tables) == 2, f"Expected 2 tables, found {len(doc.tables)}"

    # 8. Abstract word count
    abs_match = re.search(r"# Abstract\s+(.*?)\s+\*\*Keywords:", md_text, flags=re.S)
    assert abs_match, "Could not locate Abstract block"
    abstract_words = len(abs_match.group(1).split())
    assert abstract_words <= 250, f"Abstract exceeds MBE 250-word limit: {abstract_words} words"

    report = {
        "status": "PASSED",
        "h1_headings": h1_list,
        "results_h2_headings": results_h2,
        "abstract_word_count": abstract_words,
        "tables_count": len(doc.tables),
        "embedded_figures_count": len(media),
        "verified_runs_font_compliant": run_count,
        "verified_body_paragraphs_1_5x_justified": body_checked,
        "figures": fig_stats,
    }
    LOG_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

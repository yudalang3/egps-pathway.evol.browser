"""Verify Option 1 Table 2 removal in MTV_manuscript_main_20261215_v7.docx via Word COM.

Checks both:
  - Markup view (redline PDF + PNG screenshots)
  - Accepted view (in-memory AcceptAllRevisions, SaveChanges=False):
      * Tables.Count == 1
      * 0 occurrences of 'Table 2'
      * Clean prose in Discussion and Methods
      * 29/29 EndNote ADDIN EN.CITE fields + '<Zhang, 2026 #966}' preserved
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import fitz
import win32com.client as win32

ROOT = Path(
    r"c:\Users\yudal\Documents\project\eGPS2\jars\egps2_collections\egps-pathway.evol.browser"
)
DOCX = ROOT / "manuscripts" / "ydl_curated_20261215" / "MTV_manuscript_main_20261215_v7.docx"
TEMP = ROOT / "temp" / "remove_table2_verify_20261217"
TEMP.mkdir(parents=True, exist_ok=True)
LOG = ROOT / "logs" / "ydl_curated_20261215" / "remove_table2_verification_20261217.json"


def main() -> None:
    with zipfile.ZipFile(DOCX) as zf:
        xml = zf.read("word/document.xml").decode("utf-8", errors="replace")
    en_count = xml.count("ADDIN EN.CITE")
    lt_zhang = xml.count("&lt;Zhang")
    assert en_count == 29, f"EndNote count changed: {en_count}"
    assert lt_zhang == 1, f"Unformatted <Zhang changed: {lt_zhang}"
    print(f"[OK] EndNote fields intact: {en_count}/29; <Zhang intact: {lt_zhang}")

    word = win32.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    redline_pdf = TEMP / "main_redline.pdf"
    accepted_pdf = TEMP / "main_accepted.pdf"
    try:
        doc = word.Documents.Open(str(DOCX), ReadOnly=True, AddToRecentFiles=False)
        try:
            tr = bool(doc.TrackRevisions)
            rev_count = int(doc.Revisions.Count)
            tbl_before = int(doc.Tables.Count)
            assert tr and rev_count > 0, f"tr={tr}, rev_count={rev_count}"
            doc.ExportAsFixedFormat(
                OutputFileName=str(redline_pdf),
                ExportFormat=17,
                OpenAfterExport=False,
                OptimizeFor=0,
                Range=0,
                Item=7,  # with markup
            )

            # Simulate AcceptAllRevisions in memory (never save!)
            doc.TrackRevisions = False
            doc.AcceptAllRevisions()
            tbl_after = int(doc.Tables.Count)
            full_text = doc.Content.Text
            assert tbl_after == 1, f"Expected 1 table after AcceptAll, got {tbl_after}"
            assert "Table 2" not in full_text, "'Table 2' still present after AcceptAll!"
            assert "interactive graphical refinement introduces a fundamental distinction between canvas coordinates and node identity." in full_text
            assert "resized to portrait (1,400 × 1,600 px) to test annotation retention under data and geometry revisions." in full_text
            doc.ExportAsFixedFormat(
                OutputFileName=str(accepted_pdf),
                ExportFormat=17,
                OpenAfterExport=False,
                OptimizeFor=0,
                Range=0,
                Item=0,  # clean document
            )
            print(f"[OK] Word COM: TrackRevisions={tr}, Revisions={rev_count}, Tables {tbl_before} -> {tbl_after} after AcceptAll")
            print("[OK] Zero 'Table 2' mentions remain; Discussion & Methods prose verified clean!")
        finally:
            doc.Close(SaveChanges=False)
    finally:
        word.Quit()

    # Render key redline pages + accepted Table 1 -> Main figures pages
    previews = {}
    pdf_r = fitz.open(redline_pdf)
    for i in range(len(pdf_r)):
        t = pdf_r[i].get_text()
        if "Finally, revision task T3" in t or "interactive graphical refinement introduces" in t:
            out = TEMP / f"redline_res6_disc_p{i+1}.png"
            pdf_r[i].get_pixmap(dpi=150).save(out)
            previews[f"redline_p{i+1}"] = str(out)
        if "Table 2. Placement errors" in t:
            out = TEMP / f"redline_table2_p{i+1}.png"
            pdf_r[i].get_pixmap(dpi=150).save(out)
            previews[f"redline_table2_p{i+1}"] = str(out)
    pdf_r.close()

    pdf_a = fitz.open(accepted_pdf)
    acc_pages = len(pdf_a)
    for i in range(len(pdf_a)):
        t = pdf_a[i].get_text()
        if "Table 1." in t or "Main figures" in t:
            out = TEMP / f"accepted_p{i+1}.png"
            pdf_a[i].get_pixmap(dpi=130).save(out)
            previews[f"accepted_p{i+1}"] = str(out)
    pdf_a.close()

    LOG.write_text(
        json.dumps(
            {
                "status": "PASSED",
                "endnote_fields": en_count,
                "track_revisions": tr,
                "revision_count": rev_count,
                "tables_before_accept": tbl_before,
                "tables_after_accept": tbl_after,
                "accepted_page_count": acc_pages,
                "previews": previews,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    for k, v in previews.items():
        print(f"  Preview {k}: {v}")


if __name__ == "__main__":
    main()

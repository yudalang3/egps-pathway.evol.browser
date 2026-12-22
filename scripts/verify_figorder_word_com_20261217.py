"""Verify patched main + supplement v7.docx via OOXML invariants and Microsoft Word COM.

Checks:
  1. Exact EndNote ADDIN EN.CITE count unchanged vs pre-fix backup.
  2. Word COM opens both docs cleanly with TrackRevisions=True and exact revision counts.
  3. Exports Track-Changes markup PDFs to temp/ and rasterizes key pages to PNG for visual QA.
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
BASE = ROOT / "manuscripts" / "ydl_curated_20261215"
BACKUP = BASE / "previous_versions" / "pre_figorder_fix_20261217"
TEMP_DIR = ROOT / "temp" / "figorder_verify_20261217"
TEMP_DIR.mkdir(parents=True, exist_ok=True)
LOG_JSON = ROOT / "logs" / "ydl_curated_20261215" / "figorder_fix_verification_20261217.json"


def count_endnote(path: Path) -> int:
    with zipfile.ZipFile(path) as zf:
        xml = zf.read("word/document.xml").decode("utf-8", errors="replace")
    return xml.count("ADDIN EN.CITE")


def main() -> None:
    main_old = BACKUP / "MTV_manuscript_main_20261215_v7.docx"
    main_new = BASE / "MTV_manuscript_main_20261215_v7.docx"
    supp_new = BASE / "MTV_manuscript_supplement_20261215_v7.docx"

    en_old = count_endnote(main_old)
    en_new = count_endnote(main_new)
    assert en_old == en_new and en_new > 0, f"EndNote field count mismatch: old={en_old}, new={en_new}"
    print(f"[OK] EndNote ADDIN EN.CITE fields preserved 100%: {en_old} == {en_new}")

    word = win32.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    results = {
        "endnote_fields_old": en_old,
        "endnote_fields_new": en_new,
    }

    try:
        for label, doc_path, out_pdf in (
            ("main", main_new, TEMP_DIR / "main_redline.pdf"),
            ("supp", supp_new, TEMP_DIR / "supp_redline.pdf"),
        ):
            doc = word.Documents.Open(str(doc_path), ReadOnly=True, AddToRecentFiles=False)
            try:
                tr = bool(doc.TrackRevisions)
                revs = int(doc.Revisions.Count)
                assert tr, f"{label}: TrackRevisions is False!"
                assert revs > 0, f"{label}: Revisions.Count is 0!"
                # wdExportFormatPDF = 17, wdExportDocumentWithMarkup = 7
                doc.ExportAsFixedFormat(
                    OutputFileName=str(out_pdf),
                    ExportFormat=17,
                    OpenAfterExport=False,
                    OptimizeFor=0,
                    Range=0,
                    Item=7,  # with Track Changes markup!
                    IncludeDocProps=True,
                    KeepIRM=True,
                    CreateBookmarks=0,
                )
                results[label] = {
                    "track_revisions": tr,
                    "revision_count": revs,
                    "redline_pdf": str(out_pdf),
                }
                print(f"[OK] Word COM {label}: TrackRevisions={tr}, Revisions={revs}")
            finally:
                doc.Close(SaveChanges=False)
    finally:
        word.Quit()

    # Rasterize key pages for visual inspection
    main_pdf = fitz.open(TEMP_DIR / "main_redline.pdf")
    rendered = {}
    for pno in range(len(main_pdf)):
        txt = main_pdf[pno].get_text()
        if "Advanced parameters editor" in txt or "Replay fidelity was verified" in txt:
            out_png = TEMP_DIR / f"main_result2_p{pno+1}.png"
            main_pdf[pno].get_pixmap(dpi=150).save(out_png)
            rendered["main_result2"] = str(out_png)
        if "Figure 2." in txt and ("Desktop JSONC" in txt or "Interactive graphical editing" in txt):
            out_png = TEMP_DIR / f"main_fig2_p{pno+1}.png"
            main_pdf[pno].get_pixmap(dpi=150).save(out_png)
            rendered["main_fig2"] = str(out_png)
    main_pdf.close()

    supp_pdf = fitz.open(TEMP_DIR / "supp_redline.pdf")
    for pno in range(min(6, len(supp_pdf))):
        out_png = TEMP_DIR / f"supp_p{pno+1}.png"
        supp_pdf[pno].get_pixmap(dpi=130).save(out_png)
        rendered[f"supp_p{pno+1}"] = str(out_png)
    supp_pdf.close()

    results["rendered_previews"] = rendered
    LOG_JSON.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved verification log -> {LOG_JSON}")
    for k, v in rendered.items():
        print(f"  Preview {k}: {v}")


if __name__ == "__main__":
    main()

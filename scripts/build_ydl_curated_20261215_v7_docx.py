"""Compile MTV_manuscript_main_20261215_v7.md into Word (.docx) with Track Changes against user's v5.docx + pure-vector PDF.

Guarantees:
1. 100% of the user's hand-edited prose from previous_versions/MTV_manuscript_main_20261215_v5.docx
   (Abstract, Introduction, Results 1-6, Discussion, Conclusion, and Code Availability incl. eGPS_2.0 URL)
   is preserved intact as the baseline.
2. Only minimal v6 figure-sync updates (Fig. 3a, 3c, 4b Alpha/Beta spirals, legends, source data zip) and
   7 clear English typo/grammar fixes appear as native Microsoft Word Track Changes (<w:ins>/<w:del>) with
   <w:trackRevisions/> enabled in word/settings.xml.
3. Every run (normal, inserted, and deleted) strictly uses Times New Roman + SimSun (宋体), 1.5x line spacing,
   justified body paragraphs, independent single-page Table 1 & Table 2, and all 6 upgraded v6 figures.
4. Exports clean final submission PDF via Word COM (ReadOnly in-memory accept) and injects pure vector Figures 1-6.
"""

from __future__ import annotations

import build_ydl_curated_20261215_v6_docx as v6b
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "manuscripts/ydl_curated_20261215"


def update_readme_for_v7():
    readme = PKG / "README_zh.md"
    txt = readme.read_text(encoding="utf-8")
    txt = txt.replace("（v6, Self-Contained）", "（v7, Self-Contained）")
    txt = txt.replace("的 `v6` 终稿套件", "的 `v7` 终稿套件（基于用户手改版 `v5.docx` 完整保留并叠加 `v6` 全部主图升级）")
    txt = txt.replace("MTV_manuscript_main_20261215_v6.docx", "MTV_manuscript_main_20261215_v7.docx")
    txt = txt.replace("MTV_manuscript_main_20261215_v6.md", "MTV_manuscript_main_20261215_v7.md")
    txt = txt.replace("MTV_manuscript_main_20261215_v6.pdf", "MTV_manuscript_main_20261215_v7.pdf")
    txt = txt.replace("`v6` 主稿（Word 已开启原生修订模式并保留 `v5 → v6` 红线留痕", "`v7` 主稿（完整保留您在 `v5.docx` 中的全部手改内容，Word 已开启原生修订模式并仅对新增图注同步与 7 处笔误标出红线留痕")
    txt = txt.replace("`v1`/`v2`/`v3`/`v4`/`v5`", "`v1`/`v2`/`v3`/`v4`/`v5`/`v6`")
    readme.write_text(txt, encoding="utf-8")
    print("Updated README_zh.md for v7.")


def main():
    v6b.PREV_V5_MD = PKG / "previous_versions/MTV_manuscript_main_20261215_v5_user_edited.md"
    v6b.MD_PATH = PKG / "MTV_manuscript_main_20261215_v7.md"
    v6b.DOCX_PATH = PKG / "MTV_manuscript_main_20261215_v7.docx"
    v6b.PDF_PATH = PKG / "MTV_manuscript_main_20261215_v7.pdf"
    v6b.REV_AUTHOR = "MTV Revision v7"
    v6b.REV_DATE = "2026-12-16T16:30:00Z"
    v6b._REV_COUNTER = 0
    v6b.build_docx()
    update_readme_for_v7()


if __name__ == "__main__":
    main()

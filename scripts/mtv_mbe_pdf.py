"""Prepare figure pages from the original vector proofs, then typeset them into Word's PDF."""
from collections import Counter
from pathlib import Path
import sys

import fitz

ROOT = Path(__file__).resolve().parents[1]
TEMP = ROOT / "temp"
WORK = TEMP / "mtv_mbe_20261214"
WORK.mkdir(parents=True, exist_ok=True)
OUT = ROOT / "manuscripts/whole_manuscripts_20261214"
NAME = "MTV_manuscript_MBE_20261214.pdf"
ART = [
    "figure_1/20261211/figure_1.pdf",
    "figure_2/20261211-072953/final/figure_2.pdf",
    "figure_3/20261211/figure_3.pdf",
    "manuscript_desktop_followup/20261211/figure/figure_4.pdf",
]
LABELS = {
    "C1 replay checks": "Replay checks",
    "C5 arrow test    27/27 byte-identical PNG pairs": "Arrow test    27/27 byte-identical PNG pairs",
    "Fixture-loaded image. Clipboard and operator timing pending.": "Simulated drag on a fixed reference image.",
    "Source data in the figure legend and §3.3.": "Source data    Figure2 / minima.tsv and fixed-with-rates.tsv",
    "Source data in the figure legend    Replay audits (a) · Task records (b) · Windows benchmark (c–e)":
        "Source data    Figure1 / replay checks (a)     Figure4 / task records (b) and Windows benchmark (c, d, e)",
}


def spans(page):
    return [s for b in page.get_text("dict", flags=fitz.TEXTFLAGS_TEXT)["blocks"]
            for l in b["lines"] for s in l["spans"]]


def prepare():
    for i, file in enumerate(ART, 1):
        with fitz.open(TEMP / file) as d:
            page = d[0]
            for link in page.get_links():
                page.delete_link(link)
            original = spans(page)
            edits = [s for s in original if s["text"] in LABELS]
            assert len(edits) == [2, 1, 0, 3][i-1]
            for s in edits:
                page.add_redact_annot(fitz.Rect(s["bbox"]) + (0, 1, 0, -1), fill=False)
            if edits:
                page.apply_redactions(images=0, graphics=0)
            for s in edits:
                face = "hebo" if s["text"].startswith("C1 ") else "helv"
                page.insert_text(s["origin"], LABELS[s["text"]], fontsize=s["size"], fontname=face,
                                 color=fitz.sRGB_to_pdf(s["color"]))
            # Every scientific label and measurement must survive the editorial changes.
            missing = Counter(x["text"] for x in original if x not in edits) - Counter(x["text"] for x in spans(page))
            assert not missing, missing
            d.save(WORK / f"fig{i}.pdf", garbage=4, deflate=True)
            page.get_pixmap(dpi=350).save(WORK / f"fig{i}.png")
            print("Figure", i, "labels updated", len(edits))


def assemble():
    with fitz.open(WORK / NAME) as d:
        for i, page in enumerate(list(d)[-4:], 1):
            assert f"Figure {i}." in page.get_text() and "Alt text:" in page.get_text()
            image, = page.get_images()
            box, = page.get_image_rects(image[0])
            with fitz.open(WORK / f"fig{i}.pdf") as vector:
                assert abs(box.width / box.height - vector[0].rect.width / vector[0].rect.height) < .002
                # Replace just the downsampled Word illustration in its original frame.
                target = b"/" + image[7].encode() + b" Do"
                stream = page.read_contents()
                assert stream.count(target) == 1
                ref, = page.get_contents()
                d.update_stream(ref, stream.replace(target, b""))
                page.show_pdf_page(box, vector, 0)
                page.clean_contents()
        d.save(OUT / NAME, garbage=4, deflate=True)
    with fitz.open(OUT / NAME) as final:
        for i, p in enumerate(list(final)[-4:], 1):
            words = p.get_text()
            assert "§3.3" not in words and "C1 replay" not in words and "C5 arrow" not in words
            assert len(words) > 530
            print("Figure", i, len(words), "extractable characters")


if __name__ == "__main__":
    {"prepare": prepare, "assemble": assemble}[sys.argv[1]]()

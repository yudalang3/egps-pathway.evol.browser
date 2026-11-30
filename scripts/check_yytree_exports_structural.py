"""Cross-platform structural (and optional pixel) verification for PDF, SVG, and PPTX exports."""
import argparse
import json
import math
import shutil
import subprocess
from pathlib import Path
from zipfile import ZipFile
from lxml import etree
from PIL import Image, ImageChops, ImageStat
from pypdf import PdfReader
from pypdf.generic import ContentStream


POSITIONS = ("left", "right", "top", "bottom", "topleft", "topright", "bottomleft", "bottomright")
PPTX_NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
}


def inspect_pdf_stream(stream, resources, reader, seen):
    counts = {"path": 0, "text": 0}
    for _operands, operator in ContentStream(stream, reader).operations:
        assert operator != b"INLINE IMAGE", "Inline raster image found"
        counts["path"] += operator in (b"m", b"l", b"c", b"re")
        counts["text"] += operator in (b"Tj", b"TJ")
    for reference in resources.get("/Font", {}).values():
        font = reference.get_object()
        assert "/ToUnicode" in font, "Missing /ToUnicode mapping in PDF font"
        for descendant in font.get("/DescendantFonts", [font]):
            descriptor = descendant.get_object().get("/FontDescriptor")
            assert descriptor is not None, "Missing /FontDescriptor"
            assert any(k in descriptor for k in ("/FontFile", "/FontFile2", "/FontFile3")), (
                "Non-embedded PDF font found"
            )
    for reference in resources.get("/XObject", {}).values():
        obj = reference.get_object()
        assert obj["/Subtype"] != "/Image", "Raster XObject image found in PDF"
        if obj["/Subtype"] == "/Form" and reference.idnum not in seen:
            seen.add(reference.idnum)
            nested = inspect_pdf_stream(obj, obj.get("/Resources", resources), reader, seen)
            counts["path"] += nested["path"]
            counts["text"] += nested["text"]
    return counts


def check_pdf(root: Path, index: int, pdftoppm_bin: str | None, require_pixels: bool):
    pdf_path = root / f"{index}.pdf"
    ref_png = root / f"{index}.png"
    reader = PdfReader(pdf_path)
    page = reader.pages[0]
    counts = inspect_pdf_stream(page.get_contents(), page["/Resources"], reader, set())
    assert counts["path"] > 0 and counts["text"] > 0, (pdf_path, counts)
    extracted = page.extract_text() or ""
    assert "test 中文" in extracted, (pdf_path, "missing 'test 中文'", extracted[:200])
    assert extracted.count("中文") >= 2 and "English" in extracted, (pdf_path, "missing leaf labels")

    pixel_error = None
    if pdftoppm_bin:
        rendered_prefix = root / f"{index}-verified"
        subprocess.run(
            [pdftoppm_bin, "-r", "72", "-png", "-singlefile", str(pdf_path), str(rendered_prefix)],
            check=True,
        )
        with Image.open(rendered_prefix.with_suffix(".png")) as actual, Image.open(ref_png) as reference:
            actual, reference = actual.convert("RGB"), reference.convert("RGB")
            assert actual.size == reference.size, (pdf_path, actual.size, reference.size)
            pixel_error = sum(ImageStat.Stat(ImageChops.difference(actual, reference)).mean) / (3 * 255)
            assert pixel_error < 0.03, (pdf_path, "PDF/PNG visual difference", pixel_error)
            for x, y in ((0.175, 0.875), (0.325, 0.875), (0.175, 0.925), (0.325, 0.925), (0.85, 0.85)):
                pt = (int(x * actual.width), int(y * actual.height))
                diff = max(abs(a - b) for a, b in zip(actual.getpixel(pt), reference.getpixel(pt)))
                assert diff < 8, (pdf_path, pt, diff)
    elif require_pixels:
        raise RuntimeError("pdftoppm not found but --require-pdf-pixels was requested.")
    return {"counts": counts, "pixel_error": pixel_error}


def check_svg(root: Path, index: int):
    svg_path = root / f"{index}.svg"
    tree = etree.parse(str(svg_path))
    doc = tree.getroot()
    assert doc.tag.endswith("svg"), (svg_path, doc.tag)
    forbidden = doc.xpath("//*[local-name()='image' or local-name()='foreignObject']")
    assert not forbidden, (svg_path, "Found raster/foreignObject in SVG")
    shapes = doc.xpath("//*[local-name()='path' or local-name()='rect' or local-name()='polygon']")
    assert len(shapes) > 10, (svg_path, len(shapes))
    texts = ["".join(el.itertext()).strip() for el in doc.xpath("//*[local-name()='text']")]
    assert "test 中文" in texts and "中文" in texts and "English" in texts, (svg_path, texts[:20])
    return {"shape_count": len(shapes), "text_count": len(texts)}


def check_pptx(root: Path, index: int):
    pptx_path = root / f"{index}.pptx"
    with ZipFile(pptx_path) as archive:
        assert not any(n.startswith("ppt/media/") for n in archive.namelist()), (pptx_path, "media found")
        slide = etree.fromstring(archive.read("ppt/slides/slide1.xml"))
        assert not slide.xpath("//p:pic", namespaces=PPTX_NS), (pptx_path, "p:pic found")
        texts = slide.xpath("//a:t/text()", namespaces=PPTX_NS)
        assert "test 中文" in texts and "中文" in texts and "English" in texts, (pptx_path, texts[:20])
        for pos in POSITIONS:
            assert f"Node-{pos}" in texts, (pptx_path, f"missing Node-{pos}")
    return {"text_count": len(texts)}


MULTILINE_GROUPS = (
    ("left", 80, "Left line 1", "Left 中文 3"),
    ("center", 450, "Center line 1", "Center wider 中文 2"),
    ("right", 820, "Right 1", "Right longer 中文 2"),
)
MULTILINE_FILES = tuple(f"multiline-text.{suffix}" for suffix in ("pdf", "svg", "pptx", "png"))


def require_multiline_files(root: Path):
    missing = [name for name in MULTILINE_FILES if not (root / name).is_file()]
    if missing:
        raise FileNotFoundError(f"{root}: missing required multiline fixture files: {', '.join(missing)}")


def check_multiline_positions(svg_rows, pptx_rows):
    def close(actual, expected, description):
        assert math.isclose(actual, expected, rel_tol=0, abs_tol=2), (description, actual, expected)

    gaps = {"SVG": [], "PPTX": []}
    for alignment, anchor, first, last in MULTILINE_GROUPS:
        for line in (first, last):
            svg_x, _ = svg_rows[line]
            pptx_x, _, width = pptx_rows[line]
            assert math.isfinite(width) and width > 0, (line, width)
            advance = {"left": 0, "center": width / 2, "right": width}[alignment]
            close(svg_x, pptx_x, f"{line}: SVG/PPTX row origin")
            close(svg_x + advance, anchor, f"{line}: SVG {alignment} anchor")
            close(pptx_x + advance, anchor, f"{line}: PPTX {alignment} anchor")
        for format_name, rows in (("SVG", svg_rows), ("PPTX", pptx_rows)):
            gaps[format_name].append(rows[last][1] - rows[first][1])
    for format_name, (left, center, right) in gaps.items():
        assert center > 10 and right > 10, (format_name, "invalid line spacing", center, right)
        close(center, right, f"{format_name}: single line advance")
        close(left, 2 * center, f"{format_name}: blank row advance")
    for svg_gap, pptx_gap in zip(gaps["SVG"], gaps["PPTX"]):
        close(svg_gap, pptx_gap, "SVG/PPTX row spacing")


def check_multiline_exports(root: Path, pdftoppm_bin: str | None, require_pixels: bool):
    require_multiline_files(root)
    expected_lines = {line for _, _, first, last in MULTILINE_GROUPS for line in (first, last)}
    pdf_path = root / "multiline-text.pdf"
    ref_png = root / "multiline-text.png"
    reader = PdfReader(pdf_path)
    page = reader.pages[0]
    inspect_pdf_stream(page.get_contents(), page["/Resources"], reader, set())
    extracted = page.extract_text() or ""
    for line in expected_lines:
        assert line in extracted, (pdf_path, f"missing multiline line '{line}'", extracted[:300])
    pixel_error = None
    if pdftoppm_bin:
        rendered_prefix = root / "multiline-text-verified"
        subprocess.run(
            [pdftoppm_bin, "-r", "72", "-png", "-singlefile", str(pdf_path), str(rendered_prefix)],
            check=True,
        )
        with Image.open(rendered_prefix.with_suffix(".png")) as actual, Image.open(ref_png) as reference:
            actual, reference = actual.convert("RGB"), reference.convert("RGB")
            assert actual.size == reference.size, (pdf_path, actual.size, reference.size)
            pixel_error = sum(ImageStat.Stat(ImageChops.difference(actual, reference)).mean) / (3 * 255)
            assert pixel_error < 0.03, (pdf_path, "Multiline PDF/PNG visual difference", pixel_error)
    elif require_pixels:
        raise RuntimeError("pdftoppm not found but --require-pdf-pixels was requested.")

    svg_path = root / "multiline-text.svg"
    svg_doc = etree.parse(str(svg_path)).getroot()
    assert not svg_doc.xpath("//*[local-name()='image' or local-name()='foreignObject']"), svg_path
    svg_texts = svg_doc.xpath("//*[local-name()='text']")
    svg_by_text = {}
    for el in svg_texts:
        txt = "".join(el.itertext()).strip()
        if txt in expected_lines:
            assert txt not in svg_by_text, (svg_path, f"duplicate row {txt!r}")
            svg_by_text[txt] = float(el.attrib["x"]), float(el.attrib["y"])
    for line in expected_lines:
        assert line in svg_by_text, (svg_path, f"missing SVG text '{line}'")

    pptx_path = root / "multiline-text.pptx"
    with ZipFile(pptx_path) as archive:
        assert not any(n.startswith("ppt/media/") for n in archive.namelist()), pptx_path
        slide = etree.fromstring(archive.read("ppt/slides/slide1.xml"))
        assert not slide.xpath("//p:pic", namespaces=PPTX_NS), pptx_path
        pptx_rows = {}
        for sp in slide.xpath("//p:sp", namespaces=PPTX_NS):
            txt = "".join(sp.xpath(".//a:t/text()", namespaces=PPTX_NS)).strip()
            if txt not in expected_lines:
                continue
            assert txt not in pptx_rows, (pptx_path, f"duplicate row {txt!r}")
            transform = sp.find("p:spPr/a:xfrm", namespaces=PPTX_NS)
            off = transform.find("a:off", namespaces=PPTX_NS)
            ext = transform.find("a:ext", namespaces=PPTX_NS)
            # PptxExport nests text inside a group with identical outer and inner coordinates.
            group = sp.getparent().find("p:grpSpPr/a:xfrm", namespaces=PPTX_NS)
            for outer, inner in (("off", "chOff"), ("ext", "chExt")):
                assert group.find(f"a:{outer}", namespaces=PPTX_NS).attrib == group.find(
                    f"a:{inner}", namespaces=PPTX_NS).attrib, (pptx_path, "non-identity group transform")
            pptx_rows[txt] = tuple(int(value) / 12700 for value in (off.get("x"), off.get("y"), ext.get("cx")))
        for line in expected_lines:
            assert line in pptx_rows, (pptx_path, f"missing PPTX text '{line}'")
    check_multiline_positions(svg_by_text, pptx_rows)
    return {"pdf_pixel_error": pixel_error, "svg_lines": len(svg_by_text), "pptx_lines": len(pptx_rows)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default="temp/yytree-pdf-vector")
    parser.add_argument("--pdftoppm", default="")
    parser.add_argument("--require-pdf-pixels", action="store_true")
    parser.add_argument("--report", default="")
    args = parser.parse_args()

    root = Path(args.dir)
    require_multiline_files(root)
    pdftoppm_bin = args.pdftoppm or shutil.which("pdftoppm")
    summary = {"dir": str(root), "pdftoppm": pdftoppm_bin, "cases": {}}
    mixed = PdfReader(root / "mixed-script.pdf")
    page = mixed.pages[0]
    inspect_pdf_stream(page.get_contents(), page["/Resources"], mixed, set())
    # Use decoded text runs so the reader's bidi aggregation cannot hide an LTR run.
    text_runs = []
    page.extract_text(visitor_text=lambda text, *_: text_runs.append(text))
    extracted = "".join("".join(text_runs).split())
    assert "Aא中B" in extracted and "中文" in extracted, ("mixed-script.pdf", extracted)
    summary["mixed_script_text_passed"] = True
    for i in range(1, 11):
        pdf_res = check_pdf(root, i, pdftoppm_bin, args.require_pdf_pixels)
        svg_res = check_svg(root, i)
        pptx_res = check_pptx(root, i)
        summary["cases"][str(i)] = {"pdf": pdf_res, "svg": svg_res, "pptx": pptx_res}
        print(
            f"Case {i:2d}: PDF(paths={pdf_res['counts']['path']}, text={pdf_res['counts']['text']}, "
            f"px_err={pdf_res['pixel_error']}), SVG(shapes={svg_res['shape_count']}), "
            f"PPTX(texts={pptx_res['text_count']}) PASS"
        )
    summary["multiline_text"] = check_multiline_exports(root, pdftoppm_bin, args.require_pdf_pixels)
    print(f"Multiline text: PDF(px_err={summary['multiline_text']['pdf_pixel_error']}), SVG/PPTX PASS")
    if args.report:
        report_path = Path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("All 10 PDF/SVG/PPTX structural checks passed.")


if __name__ == "__main__":
    main()

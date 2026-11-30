"""Exercise the multiline verifier against damaged copies of the native exports."""

from io import BytesIO
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from lxml import etree

from check_yytree_exports_structural import MULTILINE_FILES, MULTILINE_GROUPS, PPTX_NS, check_multiline_exports


EXPECTED_ROWS = {line for _, _, first, last in MULTILINE_GROUPS for line in (first, last)}


def break_positions(rows, coordinate, zero_x):
    if zero_x:
        for row in rows.values():
            row.set("x", "0")
    else:
        origin = float(rows["Left line 1"].get("y"))
        advance = float(rows["Center wider 中文 2"].get("y")) - float(rows["Center line 1"].get("y"))
        rows["Left 中文 3"].set("y", coordinate(origin + advance))


def damage_svg(path, zero_x):
    svg = etree.parse(str(path))
    rows = {}
    for node in svg.xpath("//*[local-name()='text']"):
        text = "".join(node.itertext()).strip()
        if text in EXPECTED_ROWS:
            rows[text] = node
    break_positions(rows, str, zero_x)
    svg.write(str(path), encoding="UTF-8")


def damage_pptx(path, zero_x):
    slide_name = "ppt/slides/slide1.xml"
    with ZipFile(BytesIO(path.read_bytes())) as original, ZipFile(path, "w") as modified:
        for entry in original.infolist():
            contents = original.read(entry)
            if entry.filename == slide_name:
                slide = etree.fromstring(contents)
                rows = {}
                for shape in slide.xpath("//p:sp", namespaces=PPTX_NS):
                    text = "".join(shape.xpath(".//a:t/text()", namespaces=PPTX_NS)).strip()
                    if text in EXPECTED_ROWS:
                        rows[text] = shape.find("p:spPr/a:xfrm/a:off", namespaces=PPTX_NS)
                break_positions(rows, lambda y: str(round(y)), zero_x)
                contents = etree.tostring(slide)
            modified.writestr(entry, contents)


def main(fixtures):
    with TemporaryDirectory(dir=fixtures.parent) as directory:
        scratch = Path(directory)
        for name in MULTILINE_FILES:
            shutil.copyfile(fixtures / name, scratch / name)
        check_multiline_exports(scratch, None, False)
        for name in MULTILINE_FILES:
            (scratch / name).unlink()
            try:
                check_multiline_exports(scratch, None, False)
            except FileNotFoundError as failure:
                assert name in str(failure)
            else:
                raise AssertionError(f"Verifier accepted a missing {name}")
            shutil.copyfile(fixtures / name, scratch / name)
        for suffix, damage in (("svg", damage_svg), ("pptx", damage_pptx)):
            name = f"multiline-text.{suffix}"
            for zero_x, error in ((True, "row origin"), (False, "blank row advance")):
                damage(scratch / name, zero_x)
                try:
                    check_multiline_exports(scratch, None, False)
                except AssertionError as failure:
                    assert error in str(failure), failure
                else:
                    raise AssertionError(f"Verifier accepted damaged {suffix}: {error}")
                shutil.copyfile(fixtures / name, scratch / name)
    print("Rejected four missing files and four SVG/PPTX position regressions.")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

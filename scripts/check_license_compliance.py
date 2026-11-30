"""Verify Apache-2.0 / GPL-3 license compatibility, upstream attribution, and yytree isolation (BLK-06)."""

import argparse
from pathlib import Path
import re
import zipfile


FORBIDDEN_IN_YYTREE = re.compile(
    r"(?:04-bird-orders|05-hiv-sequences|bird\.orders|hivtree|APE-DATA-GPL|\.rda$)",
    re.IGNORECASE,
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def check_repo(root: Path) -> None:
    license_text = (root / "LICENSE").read_text(encoding="utf-8")
    require("Apache License" in license_text and "Version 2.0" in license_text, "Root LICENSE must be Apache-2.0")

    notice_text = (root / "NOTICE").read_text(encoding="utf-8")
    for token in (
        "Apache License",
        "04-bird-orders.nwk",
        "05-hiv-sequences.nwk",
        "GPL-3",
        "APE-DATA-GPL-3.txt",
        "Emmanuel Paradis",
        "Sibley",
        "Strimmer",
    ):
        require(token in notice_text, f"Root NOTICE missing expected attribution/license token: {token}")

    for readme_name in ("README.md", "README_zh.md"):
        readme_text = (root / readme_name).read_text(encoding="utf-8")
        require("NOTICE" in readme_text and "GPL-3" in readme_text and "APE-DATA-GPL-3.txt" in readme_text,
                f"{readme_name} missing NOTICE / GPL-3 third-party data disclosure")

    examples_dir = root / "src/module/evolview/moderntreeviewer/examples"
    require((examples_dir / "APE-DATA-GPL-3.txt").is_file(), "Missing APE-DATA-GPL-3.txt")
    require(not (examples_dir / "APE-DATA-GPL-2.txt").exists(), "Stale APE-DATA-GPL-2.txt still in examples/")
    gpl3_text = (examples_dir / "APE-DATA-GPL-3.txt").read_text(encoding="utf-8")
    require("GNU GENERAL PUBLIC LICENSE" in gpl3_text and "Version 3" in gpl3_text,
            "APE-DATA-GPL-3.txt must contain verbatim GPL-3 text")

    sources_text = (examples_dir / "SOURCES.txt").read_text(encoding="utf-8")
    require("GPL version 3" in sources_text and "APE-DATA-GPL-3.txt" in sources_text
            and "APE-DATA-GPL-2.txt" not in sources_text,
            "SOURCES.txt must specify GPL-3 and APE-DATA-GPL-3.txt")

    for rel in (
        "src/module/evolview/moderntreeviewer/ModernTreeExamples.java",
        "src/module/evolview/moderntreeviewer/manual_en.html",
        "src/module/evolview/moderntreeviewer/manual_zh.html",
        "scripts/generate_modern_tree_examples.R",
    ):
        txt = (root / rel).read_text(encoding="utf-8")
        require("GPL-3" in txt and "APE-DATA-GPL-3.txt" in txt, f"{rel} missing GPL-3 / APE-DATA-GPL-3.txt")
        require("APE-DATA-GPL-2.txt" not in txt, f"{rel} still references APE-DATA-GPL-2.txt")

    desc_text = (root / "rPackage/DESCRIPTION").read_text(encoding="utf-8")
    require(re.search(r"(?m)^License:\s*Apache License \(== 2\.0\)\s*$", desc_text) is not None,
            "rPackage/DESCRIPTION must declare Apache License (== 2.0)")

    for directory in (root / "rPackage/R", root / "rPackage/inst", root / "rPackage/man", root / "rPackage/tests"):
        for path in directory.rglob("*"):
            if path.is_file():
                rel = path.relative_to(root).as_posix()
                require(not FORBIDDEN_IN_YYTREE.search(rel), f"Forbidden GPL/MTV data file in rPackage: {rel}")


def check_jar(jar_path: Path) -> None:
    require(jar_path.is_file(), f"Missing JAR: {jar_path}")
    with zipfile.ZipFile(jar_path) as jar:
        names = set(jar.namelist())
        for required in (
            "META-INF/LICENSE",
            "META-INF/NOTICE",
            "module/evolview/moderntreeviewer/examples/APE-DATA-GPL-3.txt",
            "module/evolview/moderntreeviewer/examples/SOURCES.txt",
        ):
            require(required in names, f"JAR {jar_path} missing {required}")
        require("module/evolview/moderntreeviewer/examples/APE-DATA-GPL-2.txt" not in names,
                f"JAR {jar_path} still contains APE-DATA-GPL-2.txt")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--jar", type=Path, default=None)
    args = parser.parse_args()
    check_repo(args.root)
    if args.jar is not None:
        check_jar(args.jar)
    print("License compatibility, upstream attribution, and yytree isolation checks passed.")


if __name__ == "__main__":
    main()

"""Verify Apache-2.0 / GPL-3 license compatibility, upstream attribution, and yytree isolation (BLK-06)."""

import argparse
import hashlib
import io
from pathlib import Path
import re
import zipfile


FORBIDDEN_IN_YYTREE = re.compile(
    r"(?:04-bird-orders|05-hiv-sequences|bird\.orders|hivtree|APE-DATA-GPL|\.rda$)",
    re.IGNORECASE,
)
EXAMPLES = "module/evolview/moderntreeviewer/examples"
MODULE_JAR_PREFIX = "egps-pathway.browser"
SHELL_JAR_PREFIX = "egps-shell"
EGPS_JAR_PREFIXES = (
    "egps-base",
    "egps-shell",
    "egps-chorddiagram",
    "egps-heatmap",
    "egps-sanky-venn",
    "egps-SeqTools",
    "egps-pathway.browser",
    "egps-mutationPre",
)
MODULE_JAR = f"{MODULE_JAR_PREFIX}-0.0.1.jar"
SHELL_JAR = f"{SHELL_JAR_PREFIX}-0.0.1.jar"
ITEXT_JAR = "itextpdf-5.1.3.jar"


def module_jar_name(egps_version: str = "0.0.1") -> str:
    return f"{MODULE_JAR_PREFIX}-{egps_version}.jar"


def shell_jar_name(egps_version: str = "0.0.1") -> str:
    return f"{SHELL_JAR_PREFIX}-{egps_version}.jar"


def match_egps_jar_prefix(jar_name: str) -> str | None:
    lowered = jar_name.lower()
    if not lowered.endswith(".jar"):
        return None
    for prefix in EGPS_JAR_PREFIXES:
        if lowered.startswith(prefix.lower() + "-"):
            return prefix
    return None
ITEXT_LICENSES = tuple(f"com/itextpdf/text/{name}.txt" for name in ("AGPL", "LICENSE", "NOTICE"))
PUBLIC_REPOS = (
    "https://github.com/EvolGenLab/eGPS_2.0",
    "https://github.com/yudalang3/egps-pathway.evol.browser",
    "https://github.com/yudalang3/egps-mutationPre",
)
FORBIDDEN_PROPRIETARY_TERMS = (
    "reverse engineer, decompile",
    "commercial software hosting",
    "sinh reserves all other rights",
)
REMOVED_LEGACY_JARS = re.compile(r"^(?:activation|javax\.mail)(?:-|\.jar)", re.IGNORECASE)
UNIX_EXEC_SUFFIXES = ("/start.sh", "/launch.sh", "/script", "/jre/bin/java", "/Home/bin/java", "/lib/jspawnhelper")
JAVA_PACKAGE_RE = re.compile(r"(?m)^\s*package\s+([A-Za-z_][\w.]*)\s*;")
JAVA_TOP_LEVEL_TYPE_RE = re.compile(
    r"(?m)^(?:(?:public|final|abstract|sealed|non-sealed|strictfp)\s+)*(?:class|interface|enum|record)\s+([A-Za-z_]\w*)\b"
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
        "AGPLv3",
        "04-bird-orders.nwk",
        "05-hiv-sequences.nwk",
        "GPL-3",
        "APE-DATA-GPL-3.txt",
        "Emmanuel Paradis",
        "Sibley",
        "Strimmer",
        *PUBLIC_REPOS,
    ):
        require(token in notice_text, f"Root NOTICE missing expected attribution/license token: {token}")

    for readme_name in ("README.md", "README_zh.md"):
        readme_text = (root / readme_name).read_text(encoding="utf-8")
        require("NOTICE" in readme_text and "GPL-3" in readme_text and "APE-DATA-GPL-3.txt" in readme_text,
                f"{readme_name} missing NOTICE / GPL-3 third-party data disclosure")
        require("AGPLv3" in readme_text and all(repo in readme_text for repo in PUBLIC_REPOS),
                f"{readme_name} missing integrated AGPLv3 disclosure or public source URLs")

    release_lic_dir = root / "packaging/egps-release-licenses"
    agpl_text = (release_lic_dir / "AGPL-3.0.txt").read_text(encoding="utf-8")
    require("GNU AFFERO GENERAL PUBLIC LICENSE" in agpl_text and "Version 3, 19 November 2007" in agpl_text,
            "packaging/egps-release-licenses/AGPL-3.0.txt must contain verbatim AGPLv3 text")
    for name in ("NOTICE.txt", "eGPS_licenseTerms.txt"):
        txt = (release_lic_dir / name).read_text(encoding="utf-8")
        require("AGPLv3" in txt and "Apache" in txt and all(repo in txt for repo in PUBLIC_REPOS),
                f"packaging/egps-release-licenses/{name} missing AGPLv3 / Apache-2.0 / repo URLs")
        lowered = txt.lower()
        for bad in FORBIDDEN_PROPRIETARY_TERMS:
            require(bad not in lowered, f"Forbidden proprietary clause {bad!r} in {name}")

    yytree_lic = (root / "rPackage/inst/licenses/Apache-2.0.txt").read_bytes()
    require(yytree_lic.replace(b"\r\n", b"\n") == (root / "LICENSE").read_bytes().replace(b"\r\n", b"\n"),
            "rPackage/inst/licenses/Apache-2.0.txt must match root LICENSE")
    yytree_notice = (root / "rPackage/inst/licenses/NOTICE").read_text(encoding="utf-8")
    require("Apache License" in yytree_notice and "AGPLv3" in yytree_notice,
            "rPackage/inst/licenses/NOTICE missing Apache-2.0 / AGPLv3 notice")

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


def module_resources(root: Path) -> dict[str, Path]:
    return {
        "META-INF/LICENSE": root / "LICENSE",
        "META-INF/NOTICE": root / "NOTICE",
        **{f"{EXAMPLES}/{name}": root / "src" / EXAMPLES / name for name in (
            "APE-DATA-GPL-3.txt", "SOURCES.txt", "04-bird-orders.nwk", "05-hiv-sequences.nwk"
        )},
    }


def unique_member(archive: zipfile.ZipFile, members: list[str], description: str) -> bytes:
    require(len(members) == 1, f"Expected one {description}, found {len(members)}")
    content = archive.read(members[0])
    require(bool(content.strip()), f"Empty {description}")
    return content


def test_class_prefixes(root: Path) -> set[str]:
    prefixes: set[str] = {"ReleaseLaunchProbe"}
    test_root = root / "src/test"
    if not test_root.is_dir():
        return prefixes
    for java_file in test_root.rglob("*.java"):
        text = java_file.read_text(encoding="utf-8", errors="ignore")
        pkg_match = JAVA_PACKAGE_RE.search(text)
        pkg_prefix = f"{pkg_match.group(1).replace('.', '/')}/" if pkg_match else ""
        prefixes.add(f"{pkg_prefix}{java_file.stem}")
        for type_name in JAVA_TOP_LEVEL_TYPE_RE.findall(text):
            prefixes.add(f"{pkg_prefix}{type_name}")
    return prefixes


def check_jar(root: Path, contents: bytes, source: str) -> None:
    forbidden_test_prefixes = test_class_prefixes(root)
    with zipfile.ZipFile(io.BytesIO(contents)) as jar:
        names = jar.namelist()
        for entry in names:
            if not entry.endswith(".class"):
                continue
            top_level = entry[:-6].split("$", 1)[0]
            is_test_only = entry.startswith("test/") or top_level in forbidden_test_prefixes
            require(not is_test_only, f"JAR {source} contains test-only entry {entry}")
        require(not any(name.rsplit("/", 1)[-1] == "APE-DATA-GPL-2.txt" for name in names),
                f"JAR {source} still contains APE-DATA-GPL-2.txt")
        for entry, canonical in module_resources(root).items():
            actual = unique_member(jar, [name for name in names if name == entry], f"{source}!{entry}")
            # Text resources may have been built from a checkout with different line endings.
            require(actual.replace(b"\r\n", b"\n") == canonical.read_bytes().replace(b"\r\n", b"\n"),
                    f"JAR {source} does not match source resource {entry}")
    print(f"Verified module JAR {source} (SHA-256 {hashlib.sha256(contents).hexdigest()})")


def check_itext(contents: bytes, source: str) -> None:
    with zipfile.ZipFile(io.BytesIO(contents)) as jar:
        for entry in ITEXT_LICENSES:
            unique_member(jar, [name for name in jar.namelist() if name == entry], f"{source}!{entry}")
    print(f"Found iText license files in {source} (SHA-256 {hashlib.sha256(contents).hexdigest()})")


def check_shell_jar(root: Path, contents: bytes, source: str) -> None:
    with zipfile.ZipFile(io.BytesIO(contents)) as jar:
        names = jar.namelist()
        require(not any(name.endswith("MailUtil.class") for name in names),
                f"Shell JAR {source} still contains legacy MailUtil.class")
        for name in names:
            if name.endswith(".class"):
                bytecode = jar.read(name)
                require(b"javax/mail" not in bytecode and b"javax/activation" not in bytecode,
                        f"Shell JAR class {source}!{name} still references javax.mail or javax.activation")
        about_bytes = unique_member(jar, [n for n in names if n == "egps2/frame/html/about.html"], f"{source}!about.html")
        about_text = about_bytes.decode("utf-8")
        for token in ("AGPL", "Apache", *PUBLIC_REPOS):
            require(token in about_text, f"{source}!about.html missing open-source notice token: {token}")
        terms_bytes = unique_member(
            jar, [n for n in names if n == "egps2/panels/eGPS_licenseTerms.txt"], f"{source}!eGPS_licenseTerms.txt"
        )
        canonical_terms = (root / "packaging/egps-release-licenses/eGPS_licenseTerms.txt").read_bytes()
        require(terms_bytes.replace(b"\r\n", b"\n") == canonical_terms.replace(b"\r\n", b"\n"),
                f"{source}!eGPS_licenseTerms.txt does not match canonical release terms")
        for bad in FORBIDDEN_PROPRIETARY_TERMS:
            require(bad not in terms_bytes.decode("utf-8", errors="ignore").lower(),
                    f"Forbidden proprietary clause {bad!r} in {source}!eGPS_licenseTerms.txt")
        meta_lic = unique_member(jar, [n for n in names if n == "META-INF/LICENSE"], f"{source}!META-INF/LICENSE")
        require("Apache License" in meta_lic.decode("utf-8", errors="ignore"),
                f"{source}!META-INF/LICENSE must be Apache-2.0")
        unique_member(jar, [n for n in names if n == "META-INF/NOTICE"], f"{source}!META-INF/NOTICE")
    print(f"Verified shell JAR {source} (SHA-256 {hashlib.sha256(contents).hexdigest()})")


def check_dependency_jar_clean(contents: bytes, source: str) -> None:
    with zipfile.ZipFile(io.BytesIO(contents)) as jar:
        for entry in jar.namelist():
            if entry.rsplit("/", 1)[-1] == "APE-DATA-GPL-2.txt":
                raise AssertionError(f"JAR {source} still contains APE-DATA-GPL-2.txt")
            if entry.lower().endswith(("license", "license.txt", "license.md")):
                text = jar.read(entry).decode("utf-8", errors="ignore")
                require("COMMON DEVELOPMENT AND DISTRIBUTION LICENSE" not in text,
                        f"Incompatible CDDL license text found in {source}!{entry}")


def check_egps_zip(root: Path, path: Path, egps_version: str = "0.0.1") -> None:
    module_jar = module_jar_name(egps_version)
    shell_jar = shell_jar_name(egps_version)
    release_lic_dir = root / "packaging/egps-release-licenses"
    expected_licenses = {
        name: (release_lic_dir / name).read_bytes().replace(b"\r\n", b"\n")
        for name in ("AGPL-3.0.txt", "NOTICE.txt", "eGPS_licenseTerms.txt")
    }
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        top_dirs = {name.split("/", 1)[0] for name in names if "/" in name}
        require(len(top_dirs) == 1, f"{path}: expected single top-level dir, found {sorted(top_dirs)}")
        top = next(iter(top_dirs))

        for info in infos:
            if not info.is_dir() and any(info.filename.endswith(suffix) for suffix in UNIX_EXEC_SUFFIXES):
                mode = (info.external_attr >> 16) & 0o777
                require(mode & 0o111 != 0, f"{path}!{info.filename} lost Unix executable permission bits")
            if not info.is_dir() and (
                "/license/" in f"/{info.filename.lower()}" or info.filename.endswith(("/AGPL-3.0.txt", "/NOTICE.txt"))
            ) and info.filename.lower().endswith(".txt"):
                lowered = archive.read(info).decode("utf-8", errors="ignore").lower()
                for bad in FORBIDDEN_PROPRIETARY_TERMS:
                    require(bad not in lowered, f"Forbidden proprietary clause {bad!r} in {path}!{info.filename}")

        required_entries = {
            f"{top}/AGPL-3.0.txt": expected_licenses["AGPL-3.0.txt"],
            f"{top}/NOTICE.txt": expected_licenses["NOTICE.txt"],
            f"{top}/license/AGPL-3.0.txt": expected_licenses["AGPL-3.0.txt"],
            f"{top}/license/NOTICE.txt": expected_licenses["NOTICE.txt"],
            f"{top}/license/eGPS_licenseTerms.txt": expected_licenses["eGPS_licenseTerms.txt"],
        }
        for rel_entry, expected_bytes in required_entries.items():
            actual = unique_member(archive, [n for n in names if n == rel_entry], f"{path}!{rel_entry}")
            require(actual.replace(b"\r\n", b"\n") == expected_bytes,
                    f"{path}!{rel_entry} does not match canonical release license file")

        jar_entries = [n for n in names if n.endswith(".jar") and "/dependency-egps/" in f"/{n}"]
        require(bool(jar_entries), f"{path}: no dependency-egps JARs found")
        seen_egps_prefixes: dict[tuple[str, str], str] = {}
        version_check_entries = [
            n for n in names
            if n.endswith(".jar") and ("/dependency-egps/" in f"/{n}" or "/eGPS_lib/" in f"/{n}")
        ]
        for je in version_check_entries:
            parent_dir, jar_name = je.rsplit("/", 1) if "/" in je else ("", je)
            prefix = match_egps_jar_prefix(jar_name)
            if prefix is not None:
                expected_name = f"{prefix}-{egps_version}.jar"
                require(
                    jar_name == expected_name,
                    f"{path}!{je}: unexpected eGPS module JAR version/name; expected {expected_name}",
                )
                key = (parent_dir, prefix)
                require(
                    key not in seen_egps_prefixes,
                    f"{path}!{je}: duplicate eGPS module JAR for {prefix} in {parent_dir}",
                )
                seen_egps_prefixes[key] = je

        for je in jar_entries:
            jar_name = je.rsplit("/", 1)[-1]
            require(not REMOVED_LEGACY_JARS.search(jar_name),
                    f"{path}!{je}: forbidden legacy email dependency still present")
            jar_bytes = archive.read(je)
            check_dependency_jar_clean(jar_bytes, f"{path}!{je}")
            if jar_name == ITEXT_JAR:
                check_itext(jar_bytes, f"{path}!{je}")
            elif jar_name == module_jar:
                check_jar(root, jar_bytes, f"{path}!{je}")
            elif jar_name == shell_jar:
                check_shell_jar(root, jar_bytes, f"{path}!{je}")

        for filename in (ITEXT_JAR, module_jar, shell_jar):
            suffix = f"dependency-egps/{filename}"
            members = [name for name in names if name == suffix or name.endswith("/" + suffix)]
            unique_member(archive, members, f"{path}!{suffix}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--jar", type=Path, default=None)
    parser.add_argument("--shell-jar", type=Path, default=None)
    parser.add_argument("--egps-zip", type=Path, default=None)
    parser.add_argument("--egps-version", default="0.0.1")
    parser.add_argument("--itext-jar", type=Path, default=None)
    args = parser.parse_args()
    try:
        check_repo(args.root)
        if args.jar is not None:
            check_jar(args.root, args.jar.read_bytes(), str(args.jar))
        if args.shell_jar is not None:
            check_shell_jar(args.root, args.shell_jar.read_bytes(), str(args.shell_jar))
        if args.egps_zip is not None:
            check_egps_zip(args.root, args.egps_zip, egps_version=args.egps_version)
        if args.itext_jar is not None:
            check_itext(args.itext_jar.read_bytes(), str(args.itext_jar))
    except (AssertionError, OSError, zipfile.BadZipFile) as error:
        parser.exit(1, f"{error}\n")
    print("License file, upstream attribution, and yytree isolation checks passed.")


if __name__ == "__main__":
    main()

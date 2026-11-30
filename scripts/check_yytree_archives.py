"""Check yytree distribution members and the packaged bridge."""

import argparse
import hashlib
import io
from pathlib import Path, PurePosixPath
import re
import tarfile
import zipfile


LOCAL_PATH = re.compile(rb"C:[/\\](?:Users[/\\]yudal|R_envs)(?:[/\\]|\b)", re.IGNORECASE)
FORBIDDEN_GPL_OR_DATA = re.compile(
    r"(?:04-bird-orders|05-hiv-sequences|bird\.orders|hivtree|APE-DATA-GPL|moderntreeviewer/examples|orig_matrials|\.rda$)",
    re.IGNORECASE,
)
BRIDGE = Path("rPackage/inst/java/yytree-bridge.jar")
ROOT = Path(__file__).resolve().parents[1]
LICENSE = ROOT / "LICENSE"
NOTICE = ROOT / "rPackage/inst/licenses/NOTICE"
LICENSE_ENTRY = "licenses/Apache-2.0.txt"
NOTICE_ENTRY = "licenses/NOTICE"


def verify_canonical_text(content: bytes | None, expected: Path, label: str, source: str) -> None:
    if content is None or content.replace(b"\r\n", b"\n") != expected.read_bytes().replace(b"\r\n", b"\n"):
        raise ValueError(f"Missing or mismatched {label}: {source}")


def verify_bridge_jar(jar_bytes: bytes, source: str) -> None:
    with zipfile.ZipFile(io.BytesIO(jar_bytes)) as jar:
        licenses = [entry for entry in jar.infolist() if entry.filename == "META-INF/LICENSE"]
        if len(licenses) != 1:
            raise ValueError(f"Expected one META-INF/LICENSE inside bridge JAR ({source})")
        verify_canonical_text(jar.read(licenses[0]), LICENSE, "Apache-2.0 license", f"{source}!META-INF/LICENSE")
        notices = [entry for entry in jar.infolist() if entry.filename == "META-INF/NOTICE"]
        if len(notices) != 1:
            raise ValueError(f"Expected one META-INF/NOTICE inside bridge JAR ({source})")
        verify_canonical_text(jar.read(notices[0]), NOTICE, "NOTICE", f"{source}!META-INF/NOTICE")
        for entry in jar.infolist():
            normalized = entry.filename.replace("\\", "/")
            if FORBIDDEN_GPL_OR_DATA.search(normalized):
                raise ValueError(f"Forbidden data/license file inside bridge JAR ({source}): {normalized}")
            if entry.is_dir():
                continue
            if not (normalized.startswith("META-INF/") or normalized.startswith("api/rpython/yytree/")):
                raise ValueError(f"Unexpected entry inside bridge JAR ({source}): {normalized}")


def verify_members(
    members,
    bridge_entry: str,
    bridge_hash: str,
    description_entry: str,
    license_entry: str,
    notice_entry: str,
) -> None:
    found_bridge = False
    found_description = False
    found_license = False
    found_notice = False
    for name, content in members:
        normalized = name.replace("\\", "/")
        if "human_test" in PurePosixPath(normalized).parts:
            raise ValueError(f"Private scratch path in archive: {name}")
        if FORBIDDEN_GPL_OR_DATA.search(normalized):
            raise ValueError(f"Forbidden GPL or MTV data resource in yytree archive: {name}")
        if content is not None and LOCAL_PATH.search(content):
            raise ValueError(f"Local machine path in archive member: {name}")
        if normalized == license_entry:
            if found_license:
                raise ValueError(f"Duplicate license: {name}")
            verify_canonical_text(content, LICENSE, "Apache-2.0 license", name)
            found_license = True
        if normalized == notice_entry:
            if found_notice:
                raise ValueError(f"Duplicate NOTICE: {name}")
            verify_canonical_text(content, NOTICE, "NOTICE", name)
            found_notice = True
        if normalized == description_entry:
            found_description = True
            text = (content or b"").decode("utf-8", errors="replace")
            if not re.search(r"(?m)^License:\s*Apache License \(== 2\.0\)\s*$", text):
                raise ValueError(f"Unexpected License field in {description_entry}")
        if normalized == bridge_entry:
            found_bridge = True
            if content is None:
                raise ValueError(f"Empty bridge entry: {bridge_entry}")
            if hashlib.sha256(content).hexdigest() != bridge_hash:
                raise ValueError(f"Bridge differs from {BRIDGE}: {name}")
            verify_bridge_jar(content, bridge_entry)
    if not found_description:
        raise ValueError(f"Missing DESCRIPTION: {description_entry}")
    if not found_bridge:
        raise ValueError(f"Missing bridge: {bridge_entry}")
    if not found_license:
        raise ValueError(f"Missing license: {license_entry}")
    if not found_notice:
        raise ValueError(f"Missing NOTICE: {notice_entry}")


def verify_archive(path: Path, bridge_hash: str) -> None:
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            members = ((item.filename, None if item.is_dir() else archive.read(item))
                       for item in archive.infolist())
            verify_members(
                members,
                "yytree/java/yytree-bridge.jar",
                bridge_hash,
                "yytree/DESCRIPTION",
                f"yytree/{LICENSE_ENTRY}",
                f"yytree/{NOTICE_ENTRY}",
            )
    else:
        with tarfile.open(path) as archive:
            members = ((item.name, archive.extractfile(item).read() if item.isfile() else None)
                       for item in archive)
            verify_members(
                members,
                "yytree/inst/java/yytree-bridge.jar",
                bridge_hash,
                "yytree/DESCRIPTION",
                f"yytree/inst/{LICENSE_ENTRY}",
                f"yytree/inst/{NOTICE_ENTRY}",
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", nargs="+", type=Path)
    bridge_hash = hashlib.sha256(BRIDGE.read_bytes()).hexdigest()
    for path in parser.parse_args().archives:
        try:
            verify_archive(path, bridge_hash)
        except (ValueError, OSError, tarfile.TarError, zipfile.BadZipFile) as error:
            parser.exit(1, f"{path}: {error}\n")
        print(f"{path}: archive checks passed (bridge SHA-256 {bridge_hash})")


if __name__ == "__main__":
    main()

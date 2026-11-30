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


def verify_bridge_jar(jar_bytes: bytes, source: str) -> None:
    with zipfile.ZipFile(io.BytesIO(jar_bytes)) as jar:
        for entry in jar.infolist():
            normalized = entry.filename.replace("\\", "/")
            if FORBIDDEN_GPL_OR_DATA.search(normalized):
                raise ValueError(f"Forbidden data/license file inside bridge JAR ({source}): {normalized}")
            if entry.is_dir():
                continue
            if not (normalized.startswith("META-INF/") or normalized.startswith("api/rpython/yytree/")):
                raise ValueError(f"Unexpected entry inside bridge JAR ({source}): {normalized}")


def verify_members(members, bridge_entry: str, bridge_hash: str, description_entry: str) -> None:
    found_bridge = False
    found_description = False
    for name, content in members:
        normalized = name.replace("\\", "/")
        if "human_test" in PurePosixPath(normalized).parts:
            raise ValueError(f"Private scratch path in archive: {name}")
        if FORBIDDEN_GPL_OR_DATA.search(normalized):
            raise ValueError(f"Forbidden GPL or MTV data resource in yytree archive: {name}")
        if content is not None and LOCAL_PATH.search(content):
            raise ValueError(f"Local machine path in archive member: {name}")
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


def verify_archive(path: Path, bridge_hash: str) -> None:
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            members = ((item.filename, None if item.is_dir() else archive.read(item))
                       for item in archive.infolist())
            verify_members(members, "yytree/java/yytree-bridge.jar", bridge_hash, "yytree/DESCRIPTION")
    else:
        with tarfile.open(path) as archive:
            members = ((item.name, archive.extractfile(item).read() if item.isfile() else None)
                       for item in archive)
            verify_members(members, "yytree/inst/java/yytree-bridge.jar", bridge_hash, "yytree/DESCRIPTION")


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

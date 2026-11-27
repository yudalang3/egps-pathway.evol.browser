"""Check yytree distribution members and the packaged bridge."""

import argparse
import hashlib
from pathlib import Path, PurePosixPath
import re
import tarfile
import zipfile


LOCAL_PATH = re.compile(rb"C:[/\\](?:Users[/\\]yudal|R_envs)(?:[/\\]|\b)", re.IGNORECASE)
BRIDGE = Path("rPackage/inst/java/yytree-bridge.jar")


def verify_members(members, bridge_entry: str, bridge_hash: str) -> None:
    found_bridge = False
    for name, content in members:
        if "human_test" in PurePosixPath(name.replace("\\", "/")).parts:
            raise ValueError(f"Private scratch path in archive: {name}")
        if content is not None and LOCAL_PATH.search(content):
            raise ValueError(f"Local machine path in archive member: {name}")
        if name == bridge_entry:
            found_bridge = True
            if hashlib.sha256(content).hexdigest() != bridge_hash:
                raise ValueError(f"Bridge differs from {BRIDGE}: {name}")
    if not found_bridge:
        raise ValueError(f"Missing bridge: {bridge_entry}")


def verify_archive(path: Path, bridge_hash: str) -> None:
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            members = ((item.filename, None if item.is_dir() else archive.read(item))
                       for item in archive.infolist())
            verify_members(members, "yytree/java/yytree-bridge.jar", bridge_hash)
    else:
        with tarfile.open(path) as archive:
            members = ((item.name, archive.extractfile(item).read() if item.isfile() else None)
                       for item in archive)
            verify_members(members, "yytree/inst/java/yytree-bridge.jar", bridge_hash)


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

"""Repackage the four eGPS2 platform ZIPs with BLK-06 open-source license and JAR updates.

Updates performed per archive:
1. Backs up each untouched original ZIP into `--backup-dir` (never overwriting an
   existing pre-fix backup).
2. Removes legacy CDDL-1.0 / GPLv2-only mail JARs (`activation-1.1.jar` and
   `javax.mail-1.6.2.jar`) from `dependency-egps/`.
3. Replaces `egps-pathway.browser-0.0.1.jar` and `egps-shell-0.0.1.jar` in
   `dependency-egps/` with the verified builds.
4. Writes canonical `AGPL-3.0.txt`, `NOTICE.txt`, and `eGPS_licenseTerms.txt` from
   `packaging/egps-release-licenses/` (preserving all original ZipInfo Unix
   permissions, timestamps, and symlinks).
"""

from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import os
from pathlib import Path
import shutil
import stat
import zipfile
import json
import plistlib
import tempfile
import io

from check_egps_launchers import check_launchers, require_arm64
from check_license_compliance import (
    MODULE_JAR_PREFIX,
    SHELL_JAR_PREFIX,
    check_egps_zip,
    check_jar,
    check_shell_jar,
    match_egps_jar_prefix,
    module_jar_name,
    shell_jar_name,
)

PROJECTS = ("egps-base", "egps-shell", "egps-chorddiagram", "egps-heatmap",
            "egps-sanky-venn", "egps-SeqTools", "egps-pathway.evol.browser", "egps-mutationPre")


def project_jar_prefix(project: str) -> str:
    return MODULE_JAR_PREFIX if project == "egps-pathway.evol.browser" else project


def project_jar_name(project: str, egps_version: str = "0.0.1") -> str:
    return f"{project_jar_prefix(project)}-{egps_version}.jar"


def _prefix_to_target(jars: dict[str, bytes]) -> dict[str, tuple[str, bytes]]:
    mapping: dict[str, tuple[str, bytes]] = {}
    for name, payload in jars.items():
        prefix = match_egps_jar_prefix(name)
        if prefix is None:
            raise ValueError(f"Unrecognized eGPS module JAR name: {name}")
        if prefix in mapping:
            raise ValueError(f"Duplicate eGPS module JAR for prefix {prefix}: {mapping[prefix][0]} vs {name}")
        mapping[prefix] = (name, payload)
    return mapping


def _infer_version_from_jars(jars: dict[str, bytes]) -> str:
    prefix_map = _prefix_to_target(jars)
    shell_name, _ = prefix_map[SHELL_JAR_PREFIX]
    return shell_name[len(SHELL_JAR_PREFIX) + 1 : -len(".jar")]


def macos_jars(collections: Path, egps_version: str = "0.0.1") -> dict[str, bytes]:
    jars = {}
    for project in PROJECTS:
        name = project_jar_name(project, egps_version)
        payload = (collections / project / name).read_bytes()
        with zipfile.ZipFile(io.BytesIO(payload)) as jar:
            if jar.testzip() is not None:
                raise ValueError(f"Corrupt source JAR: {name}")
        jars[name] = payload
    return jars


def check_macos_jars(root, baseline, candidate, jars, egps_version: str | None = None):
    prefix_map = _prefix_to_target(jars)
    ver = egps_version or _infer_version_from_jars(jars)
    with zipfile.ZipFile(baseline) as old, zipfile.ZipFile(candidate) as new:
        old_infos = old.infolist()
        new_infos = new.infolist()
        if len(old_infos) != len(new_infos) or old.comment != new.comment:
            raise ValueError("macOS archive membership count or comment changed")
        counts = {name: 0 for name in jars}
        for before, after in zip(old_infos, new_infos):
            for attr in ("date_time", "compress_type", "comment", "extra", "create_system",
                         "create_version", "extract_version", "flag_bits", "internal_attr", "external_attr", "volume"):
                if getattr(before, attr) != getattr(after, attr):
                    raise ValueError(f"macOS member metadata changed: {before.filename}: {attr}")
            parent, name = before.filename.rsplit("/", 1) if "/" in before.filename else ("", before.filename)
            prefix = match_egps_jar_prefix(name)
            in_lib_dir = any(f"/Resources/{folder}/" in before.filename for folder in ("dependency-egps", "eGPS_lib"))
            is_module = in_lib_dir and prefix is not None and prefix in prefix_map
            if is_module:
                target_name, expected = prefix_map[prefix]
                expected_filename = f"{parent}/{target_name}" if parent else target_name
                if after.filename != expected_filename:
                    raise ValueError(f"macOS member rename mismatch: {after.filename} != {expected_filename}")
                if new.read(after) != expected:
                    raise ValueError(f"macOS member payload mismatch: {after.filename}")
                counts[target_name] += 1
            else:
                if before.filename != after.filename:
                    raise ValueError(f"macOS non-module member renamed: {before.filename} -> {after.filename}")
                if new.read(after) != old.read(before):
                    raise ValueError(f"macOS member payload mismatch: {before.filename}")
        if any(count == 0 for count in counts.values()):
            raise ValueError(f"Missing macOS module JARs: {counts}")
        for entry in new.namelist():
            if not any(f"/Resources/{folder}/" in entry for folder in ("dependency-egps", "eGPS_lib")):
                continue
            entry_name = entry.rsplit("/", 1)[-1]
            prefix = match_egps_jar_prefix(entry_name)
            if prefix is not None and entry_name != f"{prefix}-{ver}.jar":
                raise ValueError(f"Stale or mismatched macOS module JAR left in archive: {entry}")
        if new.testzip() is not None:
            raise ValueError("Corrupt macOS candidate ZIP")
    check_jar(root, jars[module_jar_name(ver)], "macOS module")
    check_shell_jar(root, jars[shell_jar_name(ver)], "macOS shell")


def update_macos_jars(baseline, candidate, jars):
    prefix_map = _prefix_to_target(jars)
    with zipfile.ZipFile(baseline) as old, zipfile.ZipFile(candidate, "w", allowZip64=True) as new:
        new.comment = old.comment
        for info in old.infolist():
            parent, name = info.filename.rsplit("/", 1) if "/" in info.filename else ("", info.filename)
            prefix = match_egps_jar_prefix(name)
            in_lib_dir = any(f"/Resources/{folder}/" in info.filename for folder in ("dependency-egps", "eGPS_lib"))
            if in_lib_dir and prefix is not None and prefix in prefix_map:
                target_name, payload = prefix_map[prefix]
                new_filename = f"{parent}/{target_name}" if parent else target_name
                new.writestr(clone_zipinfo(info, filename=new_filename), payload)
            else:
                new.writestr(clone_zipinfo(info), old.read(info))


def publish_candidates(asserts, candidates, names, run_dir, validate, metadata=None):
    """Validate the complete batch before making any published file changes."""
    for name in names:
        validate(candidates / name)
    originals = run_dir / "published-originals"
    originals.mkdir()
    existed = {}
    for name in names:
        existed[name] = (asserts / name).exists()
        if existed[name]:
            shutil.copy2(asserts / name, originals / name)
    hashes = {name: hashlib.sha256((candidates / name).read_bytes()).hexdigest() for name in names}
    attempted = []
    try:
        for name in names:
            attempted.append(name)
            os.replace(candidates / name, asserts / name)
        manifest = {**(metadata or {}), "output_sha256": hashes,
                    "input_sha256": {name: hashlib.sha256((originals / name).read_bytes()).hexdigest()
                                     for name in names if existed[name]}}
        (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    except BaseException:
        for name in reversed(attempted):
            if existed[name]:
                recovery = asserts / ("." + name + ".restore")
                shutil.copy2(originals / name, recovery)
                os.replace(recovery, asserts / name)
            else:
                (asserts / name).unlink(missing_ok=True)
        raise
    return hashes


DEFAULT_ZIPS = (
    "eGPS_v2_windows_x64.zip",
    "eGPS_v2_windows_x64_noJRE.zip",
    "eGPS_v2_ubuntu_x64.zip",
    "eGPS_v2_macOS_AArch64.zip",
)
REMOVED_JARS = {"activation-1.1.jar", "javax.mail-1.6.2.jar"}
LICENSE_FILES = ("AGPL-3.0.txt", "NOTICE.txt", "eGPS_licenseTerms.txt")


def clone_zipinfo(src: zipfile.ZipInfo, filename: str | None = None) -> zipfile.ZipInfo:
    dst = zipfile.ZipInfo(filename=filename if filename is not None else src.filename, date_time=src.date_time)
    dst.compress_type = src.compress_type
    dst.comment = src.comment
    dst.extra = src.extra
    dst.create_system = src.create_system
    dst.create_version = src.create_version
    dst.extract_version = src.extract_version
    dst.flag_bits = src.flag_bits
    dst.internal_attr = src.internal_attr
    dst.external_attr = src.external_attr
    dst.volume = src.volume
    return dst


def make_unix_info(name: str, is_dir: bool = False, now: tuple[int, int, int, int, int, int] | None = None) -> zipfile.ZipInfo:
    if now is None:
        now = datetime.now().timetuple()[:6]
    info = zipfile.ZipInfo(filename=name, date_time=now)
    info.create_system = 3
    if is_dir:
        info.compress_type = zipfile.ZIP_STORED
        info.external_attr = (stat.S_IFDIR | 0o755) << 16 | 0x10
    else:
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = (stat.S_IFREG | 0o644) << 16
    return info


def detect_layout(names: list[str]) -> tuple[str, str | None]:
    top_dirs = {name.split("/", 1)[0] for name in names if "/" in name}
    if len(top_dirs) != 1:
        raise ValueError(f"Expected single top-level directory in archive, found: {sorted(top_dirs)}")
    top = next(iter(top_dirs))
    app_resources = f"{top}/eGPS_v2_macOS.app/Contents/Resources"
    has_mac_app = any(name.startswith(app_resources + "/") for name in names)
    return top, (app_resources if has_mac_app else None)


def desired_license_targets(top: str, mac_resources: str | None) -> dict[str, str]:
    targets = {
        f"{top}/AGPL-3.0.txt": "AGPL-3.0.txt",
        f"{top}/NOTICE.txt": "NOTICE.txt",
        f"{top}/license/AGPL-3.0.txt": "AGPL-3.0.txt",
        f"{top}/license/NOTICE.txt": "NOTICE.txt",
        f"{top}/license/eGPS_licenseTerms.txt": "eGPS_licenseTerms.txt",
    }
    if mac_resources is not None:
        for fname in LICENSE_FILES:
            targets[f"{mac_resources}/license/{fname}"] = fname
    return targets


def repackage_zip(
    zip_path: Path,
    backup_dir: Path,
    license_dir: Path,
    pathway_jar: bytes,
    shell_jar: bytes,
    macos_launcher: bytes | None = None,
    egps_version: str = "0.0.1",
) -> tuple[str, dict[str, int]]:
    if not zip_path.is_file():
        raise FileNotFoundError(f"Missing release ZIP: {zip_path}")

    backup_dir.mkdir(parents=True, exist_ok=True)
    backup_path = backup_dir / zip_path.name
    if not backup_path.exists():
        shutil.copy2(zip_path, backup_path)

    license_payloads = {name: (license_dir / name).read_bytes() for name in LICENSE_FILES}
    replacements = {
        MODULE_JAR_PREFIX: (module_jar_name(egps_version), pathway_jar),
        SHELL_JAR_PREFIX: (shell_jar_name(egps_version), shell_jar),
    }

    stats = {"copied": 0, "replaced_jars": 0, "removed_jars": 0, "written_licenses": 0}
    tmp_path = zip_path.with_name(f".{zip_path.name}.tmp")
    now = datetime.now().timetuple()[:6]

    try:
        with zipfile.ZipFile(zip_path, "r") as zin:
            infos = zin.infolist()
            names = [info.filename for info in infos]
            top, mac_resources = detect_layout(names)
            template_dir = Path(__file__).resolve().parents[1] / "packaging/egps-launchers"
            launch_targets = {}
            if mac_resources:
                if macos_launcher is None:
                    raise ValueError("--macos-launcher is required for macOS ZIPs")
                require_arm64(macos_launcher)
                app = f"{top}/eGPS_v2_macOS.app/Contents"
                plist = plistlib.loads(zin.read(f"{app}/Info.plist"))
                executable = plist["CFBundleExecutable"]
                if Path(executable).name != executable:
                    raise ValueError("Invalid CFBundleExecutable")
                launch_targets = {
                    f"{top}/launch.sh": (template_dir / "macos/launch.sh").read_bytes(),
                    f"{mac_resources}/script": (template_dir / "macos/script").read_bytes(),
                    f"{app}/MacOS/{executable}": macos_launcher,
                }
            elif "windows" in top:
                launch_targets = {f"{top}/{name}": (template_dir / "windows" / name).read_bytes()
                                  for name in ("start.bat", "start_noJRE.bat")}
            license_targets = desired_license_targets(top, mac_resources)
            dir_targets = [f"{top}/license/"]
            if mac_resources is not None:
                dir_targets.append(f"{mac_resources}/license/")

            with zipfile.ZipFile(tmp_path, "w", allowZip64=True) as zout:
                seen: set[str] = set()
                for info in infos:
                    name = info.filename
                    if name in license_targets or name in launch_targets:
                        continue
                    if not info.is_dir() and "/dependency-egps/" in f"/{name}":
                        parent_dir, jar_name = name.rsplit("/", 1) if "/" in name else ("", name)
                        if jar_name in REMOVED_JARS:
                            stats["removed_jars"] += 1
                            continue
                        jar_prefix = match_egps_jar_prefix(jar_name)
                        if jar_prefix in replacements:
                            target_jar_name, target_payload = replacements[jar_prefix]
                            new_name = f"{parent_dir}/{target_jar_name}" if parent_dir else target_jar_name
                            zout.writestr(clone_zipinfo(info, filename=new_name), target_payload)
                            seen.add(new_name)
                            stats["replaced_jars"] += 1
                            continue
                    if name in seen:
                        continue
                    payload = b"" if info.is_dir() else zin.read(info)
                    zout.writestr(clone_zipinfo(info), payload)
                    seen.add(name)
                    stats["copied"] += 1

                for dir_name in dir_targets:
                    if dir_name not in seen:
                        zout.writestr(make_unix_info(dir_name, is_dir=True, now=now), b"")
                        seen.add(dir_name)

                for target_name, source_name in license_targets.items():
                    zout.writestr(make_unix_info(target_name, is_dir=False, now=now), license_payloads[source_name])
                    seen.add(target_name)
                    stats["written_licenses"] += 1

                for target_name, payload in launch_targets.items():
                    info = make_unix_info(target_name, now=now)
                    if mac_resources:
                        info.external_attr = (stat.S_IFREG | 0o755) << 16
                    zout.writestr(info, payload)

        check_egps_zip(Path(__file__).resolve().parents[1], tmp_path, egps_version=egps_version)
        # Preserve the edition name for the no-JRE check.
        validation_path = tmp_path.with_name(zip_path.name + ".validated.zip")
        os.replace(tmp_path, validation_path)
        try:
            check_launchers(validation_path)
        finally:
            os.replace(validation_path, tmp_path)
        os.replace(tmp_path, zip_path)
    finally:
        if tmp_path.exists():
            shutil.move(str(tmp_path), str(backup_dir / f"failed_{tmp_path.name}"))

    sha256 = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    return sha256, stats


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--asserts-dir",
        type=Path,
        default=root.parents[2] / "asserts",
    )
    parser.add_argument("--backup-dir", type=Path, default=None)
    parser.add_argument("--zips", nargs="*", default=list(DEFAULT_ZIPS))
    parser.add_argument(
        "--license-dir",
        type=Path,
        default=root / "packaging/egps-release-licenses",
    )
    parser.add_argument(
        "--pathway-jar",
        type=Path,
        default=root / "temp/blk06-release/egps-pathway.browser-0.0.1.jar",
    )
    parser.add_argument(
        "--shell-jar",
        type=Path,
        default=root / "temp/blk06-release/egps-shell-0.0.1.jar",
    )
    parser.add_argument("--sha256-out", type=Path, default=None)
    parser.add_argument("--macos-launcher", type=Path)
    parser.add_argument("--platform-source-commit", default=None)
    parser.add_argument("--candidate-dir", type=Path, help="Publish a batch of prebuilt candidates")
    parser.add_argument("--collections-dir", type=Path, default=root.parent)
    parser.add_argument("--egps-version", default="0.0.1")
    args = parser.parse_args()

    backup_dir = args.backup_dir or (args.asserts_dir / "backup_pre_blk06")
    needs_repackage = args.candidate_dir is None and (args.macos_launcher is not None or any("macOS" not in name for name in args.zips))
    pathway_bytes = args.pathway_jar.read_bytes() if needs_repackage else None
    shell_bytes = args.shell_jar.read_bytes() if needs_repackage else None
    sha_lines = []

    if not args.zips or len(set(args.zips)) != len(args.zips):
        parser.error("Select at least one unique ZIP name")
    if any(Path(name).name != name for name in args.zips):
        parser.error("ZIP names must be basenames")
    backup_dir.mkdir(parents=True, exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix="release-", dir=backup_dir))
    originals = run_dir / "originals"
    candidates = run_dir / "candidates"
    originals.mkdir()
    candidates.mkdir()
    launcher = args.macos_launcher.read_bytes() if args.macos_launcher else None
    use_macos_baseline = args.candidate_dir is None and any("macOS" in name for name in args.zips) and launcher is None
    jars = macos_jars(args.collections_dir, egps_version=args.egps_version) if use_macos_baseline else None
    for name in args.zips:
        if use_macos_baseline and "macOS" in name:
            update_macos_jars(args.asserts_dir / name, candidates / name, jars)
        elif args.candidate_dir is not None:
            shutil.copy2(args.candidate_dir / name, candidates / name)
        else:
            shutil.copy2(args.asserts_dir / name, originals / name)
            shutil.copy2(originals / name, candidates / name)
            repackage_zip(candidates / name, run_dir / "inputs", args.license_dir,
                                     pathway_bytes, shell_bytes, launcher, egps_version=args.egps_version)
    def validate(path):
        if use_macos_baseline and "macOS" in path.name:
            check_macos_jars(root, args.asserts_dir / path.name, path, jars, egps_version=args.egps_version)
        else:
            check_egps_zip(root, path, egps_version=args.egps_version)
            check_launchers(path)
    macos_policy = "jars-only" if use_macos_baseline else ("direct-zip" if args.candidate_dir is not None else "native-or-unselected")
    hashes = publish_candidates(args.asserts_dir, candidates, args.zips, run_dir, validate,
        {"platform_source_commit": args.platform_source_commit,
         "egps_version": args.egps_version,
         "macos_policy": macos_policy,
         "macos_source_jars_sha256": {name: hashlib.sha256(payload).hexdigest() for name, payload in (jars or {}).items()}})
    sha_lines = [f"{digest}  {args.asserts_dir / name}" for name, digest in hashes.items()]
    print(f"Published {len(hashes)} validated ZIPs. Manifest: {run_dir / 'manifest.json'}")

    if args.sha256_out is not None:
        args.sha256_out.parent.mkdir(parents=True, exist_ok=True)
        args.sha256_out.write_text("\n".join(sha_lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

"""Regression tests for release launchers and replacement safety."""

from pathlib import Path
from tempfile import TemporaryDirectory
import struct
import sys
import os
import shutil
import subprocess
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

from check_egps_launchers import check_launchers, require_arm64
import repackage_egps_release_zips as release
from test_license_compliance import EgpsZipComplianceTest, make_jar_bytes


class ReleaseTest(unittest.TestCase):
    @unittest.skipUnless(os.name == "posix", "Bash integration runs on Linux/WSL")
    def test_bash_entry_rolls_back_second_publication_failure(self):
        root = Path(__file__).resolve().parents[1]
        entry = root.parent / "build_all_and_deploy.sh"
        if not entry.exists():
            self.skipTest("Platform deployment entry is in the parent repository")
        with TemporaryDirectory() as directory:
            release_root = Path(directory)
            collections = release_root / "jars/egps2_collections"
            collections.mkdir(parents=True)
            script = collections / "build_all_and_deploy.sh"
            text = entry.read_text().replace('PATHWAY_ROOT="$SCRIPT_DIR/egps-pathway.evol.browser"', f'PATHWAY_ROOT="{root}"')
            script.write_text(text)
            fixture = release_root / "fixture.zip"
            EgpsZipComplianceTest().build_valid_zip(root, fixture)
            windows = release_root / "eGPS_v2_windows_x64"
            windows.mkdir()
            with ZipFile(fixture) as archive:
                for name in archive.namelist():
                    relative = name.split("/", 1)[1]
                    target = windows / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(archive.read(name))
            (windows / "jre/bin").mkdir(parents=True)
            (windows / "jre/bin/java.exe").write_bytes(b"fixture runtime")
            (windows / "eGPS2.args").write_bytes(b"# arguments")
            asserts = release_root / "asserts"
            asserts.mkdir()
            names = ["eGPS_v2_windows_x64.zip", "eGPS_v2_windows_x64_noJRE.zip"]
            for name in names:
                (asserts / name).write_bytes(b"original " + name.encode())
            shim = release_root / "python-shim"
            shim.write_text('''#!/usr/bin/env python3
import os, runpy, sys
from unittest.mock import patch
if len(sys.argv) > 1 and sys.argv[1].endswith("repackage_egps_release_zips.py"):
    script = sys.argv.pop(1)
    sys.path.insert(0, os.path.dirname(script))
    real_replace = os.replace
    def replace(source, destination):
        if str(source).endswith("candidates/eGPS_v2_windows_x64_noJRE.zip"):
            raise OSError("injected second publication failure")
        return real_replace(source, destination)
    with patch("os.replace", side_effect=replace):
        runpy.run_path(script, run_name="__main__")
else:
    os.execv(sys.executable, [sys.executable, *sys.argv[1:]])
''')
            shim.chmod(0o755)
            result = subprocess.run(["bash", str(script), "--only-zip", "--platforms", "windows"],
                env={**os.environ, "PYTHON_BIN": str(shim)}, capture_output=True, text=True, timeout=120)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("injected second publication failure", result.stdout + result.stderr)
            for name in names:
                self.assertEqual((asserts / name).read_bytes(), b"original " + name.encode())

    def test_publish_rollback_after_second_replace_fails(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            output, candidates, run = (folder / name for name in ("output", "candidates", "run"))
            for path in (output, candidates, run):
                path.mkdir()
            names = ["first.zip", "second.zip"]
            for name in names:
                (output / name).write_bytes(b"old")
                (candidates / name).write_bytes(b"new")
            real_replace = os.replace
            def failing_replace(source, destination):
                if Path(source) == candidates / "second.zip":
                    raise OSError("simulated replacement failure")
                return real_replace(source, destination)
            with patch.object(release.os, "replace", side_effect=failing_replace):
                with self.assertRaises(OSError):
                    release.publish_candidates(output, candidates, names, run, lambda path: None)
            for name in names:
                self.assertEqual((output / name).read_bytes(), b"old")
            self.assertFalse((run / "manifest.json").exists())

    def test_validation_failure_changes_no_outputs(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "first.zip").write_bytes(b"old")
            def reject(path):
                if path.name == "second.zip":
                    raise ValueError("bad candidate")
            with self.assertRaises(ValueError):
                release.publish_candidates(folder, folder, ["first.zip", "second.zip"], folder, reject)
            self.assertEqual((folder / "first.zip").read_bytes(), b"old")

    def test_successful_batch_records_hashes(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            output, candidates, run = (folder / name for name in ("output", "candidates", "run"))
            for path in (output, candidates, run):
                path.mkdir()
            (output / "one.zip").write_bytes(b"old")
            (candidates / "one.zip").write_bytes(b"new")
            hashes = release.publish_candidates(output, candidates, ["one.zip"], run, lambda path: None)
            self.assertEqual((output / "one.zip").read_bytes(), b"new")
            self.assertIn(hashes["one.zip"], (run / "manifest.json").read_text())

    def test_macos_preserves_members_and_metadata(self):
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            fixture = folder / "fixture.zip"
            EgpsZipComplianceTest().build_valid_zip(root, fixture)
            with ZipFile(fixture) as archive:
                jars = {name.rsplit("/", 1)[-1]: archive.read(name) for name in archive.namelist() if name.endswith(".jar")}
            jars.pop("itextpdf-5.1.3.jar")
            for project in release.PROJECTS:
                name = project + "-0.0.1.jar"
                if project != "egps-pathway.evol.browser":
                    jars.setdefault(name, make_jar_bytes({"payload": b"new"}))
            baseline, candidate = folder / "baseline.zip", folder / "candidate.zip"
            with ZipFile(baseline, "w") as archive:
                archive.comment = b"original comment"
                for location in ("dependency-egps", "eGPS_lib"):
                    for name in jars:
                        archive.writestr(f"mac/eGPS_v2_macOS.app/Contents/Resources/{location}/{name}", b"old")
                link = ZipInfo("mac/link")
                link.create_system = 3
                link.external_attr = (0o120777 << 16)
                archive.writestr(link, b"relative/target")
                archive.writestr("mac/launch.sh", b"original launcher")
            release.update_macos_jars(baseline, candidate, jars)
            release.check_macos_jars(root, baseline, candidate, jars)

    def test_architecture(self):
        header = struct.pack("<8I", 0xfeedfacf, 0x100000c, 0, 2, 1, 16, 0, 0)
        require_arm64(header + struct.pack("<4I", 0x1d, 16, 48, 8) + b"signature")
        for payload in (b"", b"\xcf\xfa\xed\xfe" + struct.pack("<I", 0x1000007)):
            with self.assertRaises(ValueError):
                require_arm64(payload)

    def test_invalid_jar_keeps_original(self):
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as directory:
            archive = Path(directory) / "ubuntu.zip"
            EgpsZipComplianceTest().build_valid_zip(root, archive)
            before = archive.read_bytes()
            with self.assertRaises(Exception):
                release.repackage_zip(archive, Path(directory) / "backups",
                                      root / "packaging/egps-release-licenses", b"invalid", b"invalid")
            self.assertEqual(before, archive.read_bytes())

    def test_launch_permissions_and_missing_java(self):
        with TemporaryDirectory() as directory:
            archive = Path(directory) / "ubuntu.zip"
            for mode, java in ((0o755, True), (0o644, True), (0o755, False)):
                with ZipFile(archive, "w") as out:
                    for name in ["start.sh", "eGPS2.args"] + (["jre/bin/java"] if java else []):
                        info = ZipInfo("eGPS_v2_ubuntu_x64/" + name)
                        info.external_attr = mode << 16
                        out.writestr(info, b"test")
                if mode == 0o755 and java:
                    check_launchers(archive)
                else:
                    with self.assertRaises(ValueError):
                        check_launchers(archive)

    def test_batch_failure_preserves_both_inputs(self):
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            for name in ("first.zip", "second.zip", "module.jar", "shell.jar"):
                (folder / name).write_bytes(name.encode())
            inputs = {name: (folder / name).read_bytes() for name in ("first.zip", "second.zip")}
            args = ["release", "--asserts-dir", str(folder), "--zips", *inputs,
                    "--pathway-jar", str(folder / "module.jar"), "--shell-jar", str(folder / "shell.jar")]
            with patch.object(sys, "argv", args), patch.object(release, "repackage_zip", side_effect=[("digest", {}), ValueError("invalid second candidate")]):
                with self.assertRaises(ValueError):
                    release.main()
            for name, before in inputs.items():
                self.assertEqual(before, (folder / name).read_bytes())


if __name__ == "__main__":
    unittest.main()

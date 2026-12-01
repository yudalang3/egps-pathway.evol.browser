"""Regression tests for release launchers and replacement safety."""

from pathlib import Path
from tempfile import TemporaryDirectory
import struct
import sys
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

from check_egps_launchers import check_launchers, require_arm64
import repackage_egps_release_zips as release
from test_license_compliance import EgpsZipComplianceTest


class ReleaseTest(unittest.TestCase):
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

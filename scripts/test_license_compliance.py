import io
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile, ZipInfo

from check_license_compliance import (
    EXAMPLES,
    ITEXT_LICENSES,
    PUBLIC_REPOS,
    check_egps_zip,
    check_jar,
    module_resources,
)


def make_jar_bytes(entries: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with ZipFile(buf, "w") as jar:
        for name, content in entries.items():
            jar.writestr(name, content)
    return buf.getvalue()


class ModuleJarLicenseTest(unittest.TestCase):
    def test_rejects_test_only_classes_and_allows_production_test_named_classes(self):
        root = Path(__file__).resolve().parents[1]
        resources = {name: path.read_bytes() for name, path in module_resources(root).items()}
        forbidden_entries = (
            "ReleaseLaunchProbe.class",
            "ReleaseLaunchProbe$1.class",
            "test/AdHocHelper.class",
            "test/module/evoltreio/FormatAwareNewickParserTest.class",
            "module/evolview/moderntreeviewer/ModernTreeExamplesTest.class",
            "module/evolview/moderntreeviewer/CreativeModeRegressionTest$MainFace.class",
        )
        for entry in forbidden_entries:
            with self.subTest(entry=entry):
                with self.assertRaises(AssertionError) as error:
                    self.check_resources(root, {**resources, entry: b"test-only bytecode"})
                self.assertIn(f"test-only entry {entry}", str(error.exception))

        allowed_production_entries = {
            "api/rpython/TestJFrame.class": b"prod bytecode",
            "module/remnant/datapanel/informationArea/JTableDefaultTableModelTest.class": b"prod bytecode",
            "module/remnant/datapanel/informationArea/JTableDefaultTableModelTest$1.class": b"prod bytecode",
        }
        self.check_resources(root, {**resources, **allowed_production_entries})

    def test_valid_and_invalid_resource_payloads(self):
        root = Path(__file__).resolve().parents[1]
        resources = {name: path.read_bytes() for name, path in module_resources(root).items()}
        self.check_resources(root, resources)
        for entry in resources:
            for replacement in (None, b"", b"incorrect"):
                with self.subTest(entry=entry, replacement=replacement):
                    modified = resources.copy()
                    if replacement is None:
                        del modified[entry]
                    else:
                        modified[entry] = replacement
                    with self.assertRaisesRegex(AssertionError, entry):
                        self.check_resources(root, modified)
        resources[f"{EXAMPLES}/APE-DATA-GPL-2.txt"] = b"obsolete"
        with self.assertRaisesRegex(AssertionError, "APE-DATA-GPL-2"):
            self.check_resources(root, resources)

    def check_resources(self, root, resources):
        check_jar(root, make_jar_bytes(resources), "test module JAR")


class EgpsZipComplianceTest(unittest.TestCase):
    def build_valid_zip(
        self,
        root: Path,
        out_path: Path,
        *,
        egps_version: str = "0.0.1",
        shell_overrides: dict[str, bytes] | None = None,
        extra_jars: dict[str, bytes] | None = None,
        zip_overrides: dict[str, bytes | None] | None = None,
        exec_mode: int = 0o755,
    ) -> None:
        top = "eGPS_v2_ubuntu_x64"
        release_lic_dir = root / "packaging/egps-release-licenses"
        module_jar = make_jar_bytes({name: path.read_bytes() for name, path in module_resources(root).items()})
        shell_entries = {
            "META-INF/LICENSE": (root / "LICENSE").read_bytes(),
            "META-INF/NOTICE": (release_lic_dir / "NOTICE.txt").read_bytes(),
            "egps2/frame/html/about.html": (
                "<html><body>GNU AGPLv3 / Apache-2.0 " + " ".join(PUBLIC_REPOS) + "</body></html>"
            ).encode("utf-8"),
            "egps2/panels/eGPS_licenseTerms.txt": (release_lic_dir / "eGPS_licenseTerms.txt").read_bytes(),
            "egps2/Demo.class": b"cafebabe",
        }
        if shell_overrides:
            for k, v in shell_overrides.items():
                if v is None:
                    shell_entries.pop(k, None)
                else:
                    shell_entries[k] = v
        shell_jar = make_jar_bytes(shell_entries)
        itext_jar = make_jar_bytes({entry: f"text:{entry}".encode("utf-8") for entry in ITEXT_LICENSES})

        entries: dict[str, bytes] = {
            f"{top}/AGPL-3.0.txt": (release_lic_dir / "AGPL-3.0.txt").read_bytes(),
            f"{top}/NOTICE.txt": (release_lic_dir / "NOTICE.txt").read_bytes(),
            f"{top}/license/AGPL-3.0.txt": (release_lic_dir / "AGPL-3.0.txt").read_bytes(),
            f"{top}/license/NOTICE.txt": (release_lic_dir / "NOTICE.txt").read_bytes(),
            f"{top}/license/eGPS_licenseTerms.txt": (release_lic_dir / "eGPS_licenseTerms.txt").read_bytes(),
            f"{top}/dependency-egps/egps-pathway.browser-{egps_version}.jar": module_jar,
            f"{top}/dependency-egps/egps-shell-{egps_version}.jar": shell_jar,
            f"{top}/dependency-egps/itextpdf-5.1.3.jar": itext_jar,
        }
        if extra_jars:
            for k, v in extra_jars.items():
                entries[f"{top}/dependency-egps/{k}"] = v
        if zip_overrides:
            for k, v in zip_overrides.items():
                key = f"{top}/{k}"
                if v is None:
                    entries.pop(key, None)
                else:
                    entries[key] = v

        with ZipFile(out_path, "w") as archive:
            for name, payload in entries.items():
                archive.writestr(name, payload)
            sh_info = ZipInfo(f"{top}/start.sh")
            sh_info.create_system = 3
            sh_info.external_attr = (stat.S_IFREG | exec_mode) << 16
            archive.writestr(sh_info, b"#!/bin/bash\n")

    def test_accepts_valid_and_rejects_violations(self):
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as tmp:
            valid_zip = Path(tmp, "valid.zip")
            self.build_valid_zip(root, valid_zip)
            check_egps_zip(root, valid_zip)

            cases = (
                ("missing AGPL-3.0.txt", dict(zip_overrides={"AGPL-3.0.txt": None}), "AGPL-3.0.txt"),
                ("proprietary clause", dict(zip_overrides={"license/old.txt": b"You may not reverse engineer, decompile"}), "reverse engineer"),
                ("legacy activation JAR", dict(extra_jars={"activation-1.1.jar": b"dummy"}), "legacy email"),
                ("CDDL JAR", dict(extra_jars={"evil-1.0.jar": make_jar_bytes({"META-INF/LICENSE.txt": b"COMMON DEVELOPMENT AND DISTRIBUTION LICENSE"})}), "CDDL"),
                ("MailUtil class left", dict(shell_overrides={"egps2/panels/bugreporter/MailUtil.class": b"cafe"}), "MailUtil"),
                ("javax/mail bytecode", dict(shell_overrides={"egps2/Bad.class": b"Ljavax/mail/Session;"}), "javax.mail"),
                ("missing URL in about", dict(shell_overrides={"egps2/frame/html/about.html": b"<html>AGPL Apache</html>"}), "EvolGenLab"),
                ("lost +x on start.sh", dict(exec_mode=0o644), "executable permission"),
            )
            for label, kwargs, expected_msg in cases:
                with self.subTest(label=label):
                    bad_zip = Path(tmp, "bad.zip")
                    self.build_valid_zip(root, bad_zip, **kwargs)
                    with self.assertRaisesRegex(AssertionError, expected_msg):
                        check_egps_zip(root, bad_zip)

    def test_custom_egps_version_and_stale_jar_rejection(self):
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as tmp:
            v2_zip = Path(tmp, "v2.zip")
            self.build_valid_zip(root, v2_zip, egps_version="2.0.1")
            check_egps_zip(root, v2_zip, egps_version="2.0.1")

            for stale_name in ("egps-shell-0.0.1.jar", "egps-base-0.0.1.jar"):
                with self.subTest(stale_name=stale_name):
                    stale_zip = Path(tmp, f"stale_{stale_name}.zip")
                    self.build_valid_zip(
                        root,
                        stale_zip,
                        egps_version="2.0.1",
                        extra_jars={stale_name: make_jar_bytes({"a": b"1"})},
                    )
                    with self.assertRaisesRegex(AssertionError, "unexpected eGPS module JAR version"):
                        check_egps_zip(root, stale_zip, egps_version="2.0.1")

    def test_macos_top_level_licenses_and_jspawnhelper_exec_bit(self):
        root = Path(__file__).resolve().parents[1]
        release_lic_dir = root / "packaging/egps-release-licenses"
        with TemporaryDirectory() as tmp:
            mac_zip = Path(tmp, "mac.zip")
            self.build_valid_zip(root, mac_zip, egps_version="2.0.1")
            with ZipFile(mac_zip, "a") as archive:
                # Presence of .app/Contents/Resources must not require duplicate Resources/license/.
                script_info = ZipInfo("eGPS_v2_ubuntu_x64/eGPS_v2_macOS.app/Contents/Resources/script")
                script_info.create_system = 3
                script_info.external_attr = (stat.S_IFREG | 0o755) << 16
                archive.writestr(script_info, b"echo ok\n")
                info = ZipInfo("eGPS_v2_ubuntu_x64/eGPS_v2_macOS.app/Contents/Resources/jre/Contents/Home/lib/jspawnhelper")
                info.create_system = 3
                info.external_attr = (stat.S_IFREG | 0o755) << 16
                archive.writestr(info, b"helper")
            check_egps_zip(root, mac_zip, egps_version="2.0.1")

            bad_mac_zip = Path(tmp, "bad_mac.zip")
            self.build_valid_zip(root, bad_mac_zip, egps_version="2.0.1")
            with ZipFile(bad_mac_zip, "a") as archive:
                info = ZipInfo("eGPS_v2_ubuntu_x64/eGPS_v2_macOS.app/Contents/Resources/jre/Contents/Home/lib/jspawnhelper")
                info.create_system = 3
                info.external_attr = (stat.S_IFREG | 0o644) << 16
                archive.writestr(info, b"helper")
            with self.assertRaisesRegex(AssertionError, "executable permission"):
                check_egps_zip(root, bad_mac_zip, egps_version="2.0.1")


if __name__ == "__main__":
    unittest.main()

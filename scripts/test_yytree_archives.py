import io
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import unittest
import zipfile

from check_yytree_archives import BRIDGE


class ArchiveCheckTest(unittest.TestCase):
    def test_rejects_leaked_members_and_paths(self):
        bridge = BRIDGE.read_bytes()
        valid_desc = b"Package: yytree\nVersion: 0.1.0\nLicense: Apache License (== 2.0)\n"
        bad_desc = b"Package: yytree\nVersion: 0.1.0\nLicense: GPL-2\n"
        bad_jar_buf = io.BytesIO()
        with zipfile.ZipFile(bad_jar_buf, "w") as jar:
            jar.writestr("api/rpython/yytree/Dummy.class", b"cafe")
            jar.writestr("module/evolview/moderntreeviewer/examples/04-bird-orders.nwk", b"(A:1,B:1);")
        bad_jar = bad_jar_buf.getvalue()

        cases = (
            ("yytree/README", b"portable", valid_desc, bridge, 0),
            ("yytree/human_test/local.R", b"private", valid_desc, bridge, 1),
            ("yytree/README", b"C:/" + b"Users/yudal/Documents", valid_desc, bridge, 1),
            ("yytree/README", b"C:" + rb"\R_envs\R-4.5.2", valid_desc, bridge, 1),
            ("yytree/inst/04-bird-orders.nwk", b"(A:1,B:1);", valid_desc, bridge, 1),
            ("yytree/inst/APE-DATA-GPL-3.txt", b"GNU GENERAL PUBLIC LICENSE", valid_desc, bridge, 1),
            ("yytree/data/bird.orders.rda", b"rda", valid_desc, bridge, 1),
            ("yytree/README", b"portable", bad_desc, bridge, 1),
            ("yytree/README", b"portable", valid_desc, bad_jar, 1),
        )
        with TemporaryDirectory() as temp:
            for name, content, desc, jar_bytes, expected_status in cases:
                with self.subTest(name=name, content=content, expected_status=expected_status):
                    tar_path = Path(temp, "test.tar.gz")
                    with tarfile.open(tar_path, "w:gz") as archive:
                        for member, data in (
                            ("yytree/DESCRIPTION", desc),
                            ("yytree/inst/java/yytree-bridge.jar", jar_bytes),
                            (name, content),
                        ):
                            info = tarfile.TarInfo(member)
                            info.size = len(data)
                            archive.addfile(info, io.BytesIO(data))
                    zip_path = Path(temp, "test.zip")
                    with zipfile.ZipFile(zip_path, "w") as archive:
                        archive.writestr("yytree/DESCRIPTION", desc)
                        archive.writestr("yytree/java/yytree-bridge.jar", jar_bytes)
                        archive.writestr(name, content)
                    for path in (tar_path, zip_path):
                        result = subprocess.run(
                            [sys.executable, "scripts/check_yytree_archives.py", str(path)],
                            capture_output=True, text=True, check=False,
                        )
                        self.assertEqual(result.returncode, expected_status, result.stderr)


if __name__ == "__main__":
    unittest.main()

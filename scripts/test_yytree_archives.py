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
        cases = (
            ("yytree/README", b"portable", 0),
            ("yytree/human_test/local.R", b"private", 1),
            ("yytree/README", b"C:/" + b"Users/yudal/Documents", 1),
            ("yytree/README", b"C:" + rb"\R_envs\R-4.5.2", 1),
        )
        with TemporaryDirectory() as temp:
            for name, content, expected_status in cases:
                with self.subTest(name=name, content=content):
                    tar_path = Path(temp, "test.tar.gz")
                    with tarfile.open(tar_path, "w:gz") as archive:
                        for member, data in (("yytree/inst/java/yytree-bridge.jar", bridge), (name, content)):
                            info = tarfile.TarInfo(member)
                            info.size = len(data)
                            archive.addfile(info, io.BytesIO(data))
                    zip_path = Path(temp, "test.zip")
                    with zipfile.ZipFile(zip_path, "w") as archive:
                        archive.writestr("yytree/java/yytree-bridge.jar", bridge)
                        archive.writestr(name, content)
                    for path in (tar_path, zip_path):
                        result = subprocess.run(
                            [sys.executable, "scripts/check_yytree_archives.py", str(path)],
                            capture_output=True, text=True, check=False,
                        )
                        self.assertEqual(result.returncode, expected_status, result.stderr)


if __name__ == "__main__":
    unittest.main()

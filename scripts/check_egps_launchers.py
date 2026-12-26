"""Check the launch entry points in an eGPS release ZIP."""

import argparse
from pathlib import Path
import plistlib
import struct
from zipfile import ZipFile


def require_arm64(payload):
    if len(payload) < 32 or payload[:4] != b"\xcf\xfa\xed\xfe" or struct.unpack_from("<I", payload, 4)[0] != 0x100000c:
        raise ValueError("Expected a native ARM64 Mach-O launcher")
    count, command_bytes = struct.unpack_from("<II", payload, 16)
    end = 32 + command_bytes
    if end > len(payload):
        raise ValueError("Truncated Mach-O load commands")
    offset = 32
    signed = False
    for _ in range(count):
        if offset + 8 > end:
            raise ValueError("Invalid Mach-O load command")
        command, size = struct.unpack_from("<II", payload, offset)
        if size < 8 or offset + size > end:
            raise ValueError("Invalid Mach-O load command size")
        if command == 0x1d and size >= 16:
            data_offset, data_size = struct.unpack_from("<II", payload, offset + 8)
            signed = data_size > 0 and data_offset >= end and data_offset + data_size <= len(payload)
        offset += size
    if not signed:
        raise ValueError("ARM64 launcher is missing its embedded code signature")


def require_macho(payload):
    if len(payload) < 8:
        raise ValueError("Expected a valid macOS Mach-O launcher")
    magic4 = payload[:4]
    if magic4 in (b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca", b"\xca\xfe\xba\xbf", b"\xbf\xba\xfe\xca"):
        return
    if magic4 == b"\xcf\xfa\xed\xfe" and len(payload) >= 32:
        cputype = struct.unpack_from("<I", payload, 4)[0]
        if cputype in (0x100000c, 0x1000007):
            _count, command_bytes = struct.unpack_from("<II", payload, 16)
            if 32 + command_bytes <= len(payload):
                return
    raise ValueError("Expected a valid macOS Mach-O launcher (ARM64, x86_64, or Universal)")


def check_launchers(path):
    templates = Path(__file__).resolve().parents[1] / "packaging/egps-launchers"
    with ZipFile(path) as archive:
        names = archive.namelist()
        top = names[0].split("/")[0]

        def required(name, executable=False):
            member = f"{top}/{name}"
            if names.count(member) != 1:
                raise ValueError(f"Missing or duplicate launcher resource: {member}")
            info = archive.getinfo(member)
            if executable and not (info.external_attr >> 16) & 0o111:
                raise ValueError(f"Missing executable permissions: {member}")
            payload = archive.read(member)
            if not payload:
                raise ValueError(f"Empty launcher resource: {member}")
            return payload

        def template(target, source, executable=False):
            if required(target, executable).replace(b"\r\n", b"\n") != (templates / source).read_bytes().replace(b"\r\n", b"\n"):
                raise ValueError(f"Launcher differs from canonical template: {target}")

        if any(".app/Contents/" in name for name in names):
            app = "eGPS_v2_macOS.app/Contents"
            required("launch.sh", True)
            required(f"{app}/Resources/script", True)
            required(f"{app}/Resources/jre/Contents/Home/bin/java", True)
            required(f"{app}/Resources/jre/Contents/Home/lib/jspawnhelper", True)
            plist = plistlib.loads(required(f"{app}/Info.plist"))
            executable = plist["CFBundleExecutable"]
            if Path(executable).name != executable:
                raise ValueError("Invalid CFBundleExecutable")
            require_macho(required(f"{app}/MacOS/{executable}", True))
        elif "windows" in top:
            template("start.bat", "windows/start.bat")
            template("start_noJRE.bat", "windows/start_noJRE.bat")
            required("eGPS2.args")
            # The two Windows editions share the same internal root directory.
            if "nojre" not in Path(path).name.lower():
                required("jre/bin/java.exe")
        else:
            required("start.sh", True)
            required("jre/bin/java", True)
            required("eGPS2.args")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--egps-zip", type=Path, required=True)
    check_launchers(parser.parse_args().egps_zip)

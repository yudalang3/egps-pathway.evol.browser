"""Observe a real production main window from an extracted release."""

import argparse
import os
from pathlib import Path
import platform
import signal
import subprocess
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--egps-home", type=Path, required=True)
    parser.add_argument("--report-dir", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    report = args.report_dir.resolve()
    report.mkdir(parents=True, exist_ok=True)
    classes = report / "classes"
    classes.mkdir(exist_ok=True)
    jdk = Path(os.environ["JAVA_HOME"]) / "bin"
    home = args.egps_home.resolve()
    resources = home / "eGPS_v2_macOS.app/Contents/Resources" if platform.system() == "Darwin" else home
    subprocess.run([str(jdk / "javac"), "-cp", str(resources / "dependency-egps/*"), "-d", str(classes), str(root / "src/test/ReleaseLaunchProbe.java")], check=True)
    agent = resources / "dependency-egps/release-startup-probe.jar"
    if agent.exists():
        raise RuntimeError(f"Probe already exists: {agent}")
    with zipfile.ZipFile(agent, "w") as archive:
        archive.write(classes / "ReleaseLaunchProbe.class", "ReleaseLaunchProbe.class")
    try:
        run_entries(home, report)
    finally:
        agent.unlink()


def run_entries(home, report):
    if platform.system() == "Darwin":
        entries = [("script", ["/bin/sh", str(home / "launch.sh")]),
                   ("finder", ["open", "-n", "-W", str(home / "eGPS_v2_macOS.app")])]
    elif os.name == "nt":
        entries = [(name, ["cmd", "/d", "/c", str(home / name)]) for name in ("start.bat", "start_noJRE.bat")]
    else:
        entries = [("script", ["/bin/sh", str(home / "start.sh")])]
    for name, command in entries:
        output = report / name
        output.mkdir(exist_ok=True)
        marker = output / "passed.properties"
        marker.unlink(missing_ok=True)
        environment = os.environ.copy()
        environment["EGPS_LAUNCH_REPORT"] = str(output)
        user_home = report / "home"
        user_home.mkdir(exist_ok=True)
        environment["JAVA_TOOL_OPTIONS"] = f'"-Duser.home={user_home.as_posix()}"'
        if name == "finder":
            command[1:1] = ["--env", f"EGPS_LAUNCH_REPORT={output}", "--env", f"JAVA_TOOL_OPTIONS={environment['JAVA_TOOL_OPTIONS']}"]
            command.extend(["--args", "ReleaseLaunchProbe"])
        else:
            command.append("ReleaseLaunchProbe")
        with (output / "launch.log").open("w", encoding="utf-8") as log:
            process = subprocess.Popen(command, env=environment, cwd=report, stdout=log,
                                       stderr=subprocess.STDOUT, start_new_session=os.name != "nt")
            try:
                status = process.wait(timeout=150)
            except subprocess.TimeoutExpired:
                if os.name == "nt":
                    subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], check=False)
                else:
                    os.killpg(process.pid, signal.SIGKILL)
                process.wait()
                raise
            if status:
                raise subprocess.CalledProcessError(status, command)
        if not marker.exists() or not (output / "window.png").exists():
            raise RuntimeError(f"No main-window evidence from {name}")
        evidence = marker.read_text(encoding="latin-1")
        java_home = next(line.split("=", 1)[1] for line in evidence.splitlines() if line.startswith("java.home="))
        java_home = java_home.replace("\\:", ":").replace("\\\\", "\\")
        bundled = home / "jre"
        if platform.system() == "Darwin":
            bundled = home / "eGPS_v2_macOS.app/Contents/Resources/jre/Contents/Home"
        expected = bundled if bundled.exists() else Path(os.environ["JAVA_HOME"])
        if Path(java_home).resolve() != expected.resolve():
            raise RuntimeError(f"Unexpected runtime: {java_home}, expected {expected}")
        if platform.system() == "Darwin" and "os.arch=aarch64" not in evidence:
            raise RuntimeError("macOS JVM did not run as ARM64")


if __name__ == "__main__":
    main()

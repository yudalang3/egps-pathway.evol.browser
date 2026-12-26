"""Verify a JAR-only macOS update against its backed-up ZIP baseline."""
import argparse
import hashlib
import json
from pathlib import Path
from repackage_egps_release_zips import macos_jars, check_macos_jars


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--collections-dir", type=Path, default=root.parent)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--egps-version", default="0.0.1")
    args = parser.parse_args()
    jars = macos_jars(args.collections_dir, egps_version=args.egps_version)
    check_macos_jars(root, args.baseline, args.candidate, jars, egps_version=args.egps_version)
    report = {
        "baseline_sha256": hashlib.sha256(args.baseline.read_bytes()).hexdigest(),
        "output_sha256": hashlib.sha256(args.candidate.read_bytes()).hexdigest(),
        "source_jars_sha256": {name: hashlib.sha256(data).hexdigest() for name, data in jars.items()},
        "other_members_unchanged": True,
        "passed": True,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

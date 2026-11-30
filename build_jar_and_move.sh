#!/bin/bash
set -euo pipefail

if [ "$#" -ne 0 ] && { [ "$#" -ne 2 ] || [ "$1" != --build-only ]; }; then
    echo "Usage: $0 [--build-only OUTPUT_JAR]" >&2
    exit 2
fi
if [ "$#" -eq 2 ]; then
    mkdir -p -- "$(dirname "$2")"
    output="$(cd -- "$(dirname "$2")" && pwd)/$(basename -- "$2")"
fi

cd "$(dirname "$0")"
mkdir -p temp
work="$(mktemp -d "$(pwd)/temp/pathway-jar.XXXXXX")"
trap 'rm -rf -- "$work"' EXIT

jar_name="egps-pathway.browser-0.0.1.jar"
candidate="$work/$jar_name"
bash compile.sh "$work/classes"
jar --create --file "$candidate" -C "$work/classes" .
"${PYTHON_BIN:-python3}" scripts/check_license_compliance.py --jar "$candidate"

if [ "$#" -eq 2 ]; then
    cp -- "$candidate" "$output"
    echo "Verified module JAR saved to $output"
    exit
fi

egps_project="$(cd ../../.. && pwd)"
for target in \
    "$egps_project/eGPS_v2_windows_x64/dependency-egps" \
    "$egps_project/eGPS_v2_windows_x64_selfTest/dependency-egps"
do
    if [ -d "$target" ]; then
        cp -- "$candidate" "$target/$jar_name"
        echo "Deployed to $target/$jar_name"
    else
        echo "Deployment directory absent, skipping $target" >&2
    fi
done

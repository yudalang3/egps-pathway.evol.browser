#!/bin/sh
set -eu
cd "$(dirname "$0")/eGPS_v2_macOS.app/Contents/Resources"
exec /bin/sh ./script "$@"

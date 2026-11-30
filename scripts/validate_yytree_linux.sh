#!/usr/bin/env bash
set -euo pipefail

# Cross-platform Linux validation runner for yytree (BLK-02 & BLK-03).
# Usage:
#   EGPS_HOME=/path/to/eGPS_v2_ubuntu_x64 bash scripts/validate_yytree_linux.sh
# Optional environment overrides:
#   R_BIN         (default: R on PATH)
#   RSCRIPT_BIN   (default: Rscript on PATH)
#   PYTHON_BIN    (default: python3 on PATH)
#   PDFTOPPM_BIN  (default: pdftoppm on PATH if available)
#   R_EXTRA_LIBS  (optional extra R library path, e.g. containing ape)
#   YYTREE_SOURCE_ARCHIVE (optional source archive to check and install instead of building one)
#   YYTREE_FONT_DIR (optional TrueType CJK font directory for iText 5.1.3 PDF embedding)

EGPS_HOME="${EGPS_HOME:-${1:-}}"
if [ -z "$EGPS_HOME" ] || [ ! -d "$EGPS_HOME" ]; then
  echo "ERROR: Set EGPS_HOME or pass the Linux eGPS2 directory as argv[1]." >&2
  exit 1
fi

R_BIN="${R_BIN:-$(command -v R || true)}"
RSCRIPT_BIN="${RSCRIPT_BIN:-$(command -v Rscript || true)}"
PYTHON_BIN="${PYTHON_BIN:-$(command -v python3 || true)}"
PDFTOPPM_BIN="${PDFTOPPM_BIN:-$(command -v pdftoppm || true)}"

if [ -z "$R_BIN" ] || [ -z "$RSCRIPT_BIN" ]; then
  echo "ERROR: R / Rscript not found. Set R_BIN and RSCRIPT_BIN or put them on PATH." >&2
  exit 1
fi
if [ -z "$PYTHON_BIN" ]; then
  echo "ERROR: python3 not found. Set PYTHON_BIN or put python3 on PATH." >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_DIR"
if [ -n "${YYTREE_SOURCE_ARCHIVE:-}" ]; then
  YYTREE_SOURCE_ARCHIVE="$(realpath -e -- "$YYTREE_SOURCE_ARCHIVE")"
fi

export LC_ALL="${LC_ALL:-C.UTF-8}"
export LANG="${LANG:-C.UTF-8}"
export EGPS_HOME
if [ -n "${R_EXTRA_LIBS:-}" ]; then
  export R_LIBS_USER="${R_EXTRA_LIBS}${R_LIBS_USER:+:$R_LIBS_USER}"
fi

mkdir -p temp logs
WORK_DIR="$(mktemp -d "$PROJECT_DIR/temp/yytree-linux-validation.XXXXXX")"
LOG_DIR="$(mktemp -d "$PROJECT_DIR/logs/yytree-linux-validation.XXXXXX")"
LOG_FILE="$LOG_DIR/validation.log"
if [ -z "$PDFTOPPM_BIN" ]; then
  echo "ERROR: Install Poppler or set PDFTOPPM_BIN for the full PDF pixel check." >&2
  exit 1
fi

(
  cd "$WORK_DIR"
  if [ -n "${YYTREE_SOURCE_ARCHIVE:-}" ]; then
    archive="$YYTREE_SOURCE_ARCHIVE"
  else
    "$R_BIN" CMD build "$PROJECT_DIR/rPackage"
    archives=(yytree_*.tar.gz)
    archive="${archives[0]}"
  fi
  "$R_BIN" CMD check --no-manual --no-build-vignettes "$archive"
  cp yytree.Rcheck/00check.log "$LOG_DIR/00check.log"
  grep -q '^Status: OK$' "$LOG_DIR/00check.log"
) 2>&1 | tee "$LOG_FILE"
archives=("$WORK_DIR"/yytree_*.tar.gz)
archive="${YYTREE_SOURCE_ARCHIVE:-${archives[0]}}"
"$PYTHON_BIN" scripts/check_yytree_archives.py "$archive" 2>&1 | tee -a "$LOG_FILE"
"$RSCRIPT_BIN" --vanilla scripts/validate_yytree_runtime.R \
  "$EGPS_HOME" "$archive" "$PYTHON_BIN" "$PDFTOPPM_BIN" "$LOG_DIR" 2>&1 | tee -a "$LOG_FILE"
echo "Linux validation passed. Reports: $LOG_DIR" | tee -a "$LOG_FILE"

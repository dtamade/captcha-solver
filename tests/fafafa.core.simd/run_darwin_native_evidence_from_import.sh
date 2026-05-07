#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
IMPORT_SCRIPT="${ROOT}/import_darwin_native_evidence_artifacts.sh"
DEFAULT_BATCH_ID="SIMD-DARWIN-$(date '+%Y%m%d')-IMPORT"
BATCH_ID="${DEFAULT_BATCH_ID}"
FIRST_ARG="${1:-}"
BATCH_DIR="${SIMD_DARWIN_CLOSEOUT_BATCH_DIR:-${ROOT}/logs/darwin-closeout/${BATCH_ID}}"
BATCH_VERIFY_TXT="${BATCH_DIR}/darwin_native_evidence.txt"
BATCH_VERIFY_JSON="${BATCH_DIR}/darwin_native_evidence.json"
BATCH_FREEZE_JSON="${BATCH_DIR}/freeze_status.json"
BATCH_SUMMARY_MD="${BATCH_DIR}/darwin_native_closeout_summary.md"
BATCH_SOURCES_TXT="${BATCH_DIR}/source_paths.txt"
CANONICAL_VERIFY_TXT="${ROOT}/logs/darwin_native_evidence.txt"
CANONICAL_VERIFY_JSON="${ROOT}/logs/darwin_native_evidence.json"
CANONICAL_FREEZE_JSON="${ROOT}/logs/freeze_status.json"

print_usage() {
  cat <<'EOF'
Usage: run_darwin_native_evidence_from_import.sh [batch-id] <source-dir> [source-dir...]

If no positional <source-dir> is provided, the script reads whitespace-separated
source directories from:
  SIMD_DARWIN_EVIDENCE_IMPORT_SOURCES

Each source directory may be a direct evidence-darwin-native-* directory or a
parent directory that contains one or more evidence-darwin-native-* children.
The script imports the evidence into fixtures/, re-runs verifier, and executes
Darwin-required freeze-status.
EOF
}

require_cmd() {
  local aCmd
  aCmd="${1:-}"
  if ! command -v "${aCmd}" >/dev/null 2>&1; then
    echo "[DARWIN-EVIDENCE-IMPORT] Missing command: ${aCmd}"
    exit 2
  fi
}

paths_equal() {
  local aLeft
  local aRight

  aLeft="$1"
  aRight="$2"

  python3 - "${aLeft}" "${aRight}" <<'PY'
from pathlib import Path
import os
import sys


def normalize(value: str) -> str:
    path = Path(value).expanduser()
    try:
        return str(path.resolve(strict=False))
    except Exception:
        return os.path.abspath(os.path.expanduser(str(path)))


sys.exit(0 if normalize(sys.argv[1]) == normalize(sys.argv[2]) else 1)
PY
}

copy_if_distinct() {
  local aSource
  local aDestination

  aSource="$1"
  aDestination="$2"

  if [[ ! -f "${aSource}" ]]; then
    return 0
  fi

  mkdir -p "$(dirname "${aDestination}")"
  if paths_equal "${aSource}" "${aDestination}"; then
    return 0
  fi

  cp "${aSource}" "${aDestination}"
}

if [[ "${FIRST_ARG}" == "-h" || "${FIRST_ARG}" == "--help" ]]; then
  print_usage
  exit 0
fi
if [[ -n "${FIRST_ARG}" && ! -d "${FIRST_ARG}" ]]; then
  BATCH_ID="${FIRST_ARG}"
  shift || true
fi
BATCH_DIR="${SIMD_DARWIN_CLOSEOUT_BATCH_DIR:-${ROOT}/logs/darwin-closeout/${BATCH_ID}}"
BATCH_VERIFY_TXT="${BATCH_DIR}/darwin_native_evidence.txt"
BATCH_VERIFY_JSON="${BATCH_DIR}/darwin_native_evidence.json"
BATCH_FREEZE_JSON="${BATCH_DIR}/freeze_status.json"
BATCH_SUMMARY_MD="${BATCH_DIR}/darwin_native_closeout_summary.md"
BATCH_SOURCES_TXT="${BATCH_DIR}/source_paths.txt"

require_cmd bash
require_cmd python3

if [[ ! -f "${IMPORT_SCRIPT}" ]]; then
  echo "[DARWIN-EVIDENCE-IMPORT] Missing import script: ${IMPORT_SCRIPT}"
  exit 2
fi

declare -a LSources
LSources=("$@")
if [[ "${#LSources[@]}" -eq 0 && -n "${SIMD_DARWIN_EVIDENCE_IMPORT_SOURCES:-}" ]]; then
  read -r -a LSources <<< "${SIMD_DARWIN_EVIDENCE_IMPORT_SOURCES}"
fi

if [[ "${#LSources[@]}" -eq 0 ]]; then
  echo "[DARWIN-EVIDENCE-IMPORT] Missing source directories"
  print_usage
  exit 2
fi

mkdir -p "${BATCH_DIR}"
printf '%s\n' "${LSources[@]}" > "${BATCH_SOURCES_TXT}"

LImportDest="${SIMD_DARWIN_EVIDENCE_IMPORT_DEST:-${ROOT}/fixtures/darwin-native-evidence}"

echo "[DARWIN-EVIDENCE-IMPORT] Import Darwin native evidence into: ${LImportDest}"
SIMD_DARWIN_NATIVE_EVIDENCE_IMPORT_DEST="${LImportDest}" \
  bash "${IMPORT_SCRIPT}" "${LSources[@]}"

echo "[DARWIN-EVIDENCE-IMPORT] Verify imported Darwin native evidence"
SIMD_DARWIN_NATIVE_EVIDENCE_ROOT="${LImportDest}" \
  bash "${ROOT}/BuildOrTest.sh" verify-darwin-native-evidence

copy_if_distinct "${CANONICAL_VERIFY_TXT}" "${BATCH_VERIFY_TXT}"
copy_if_distinct "${CANONICAL_VERIFY_JSON}" "${BATCH_VERIFY_JSON}"

echo "[DARWIN-EVIDENCE-IMPORT] Run freeze-status with Darwin native evidence required"
FAFAFA_BUILD_MODE="${FAFAFA_BUILD_MODE:-Release}" \
SIMD_DARWIN_NATIVE_EVIDENCE_ROOT="${LImportDest}" \
SIMD_FREEZE_DARWIN_NATIVE_EVIDENCE_ROOT="${LImportDest}" \
SIMD_FREEZE_STATUS_JSON_FILE="${BATCH_FREEZE_JSON}" \
SIMD_FREEZE_REQUIRE_DARWIN_NATIVE_EVIDENCE="${SIMD_FREEZE_REQUIRE_DARWIN_NATIVE_EVIDENCE:-1}" \
SIMD_FREEZE_REQUIRE_DARWIN_NATIVE_AARCH64="${SIMD_FREEZE_REQUIRE_DARWIN_NATIVE_AARCH64:-1}" \
SIMD_FREEZE_REQUIRE_DARWIN_COMPILE_SMOKE="${SIMD_FREEZE_REQUIRE_DARWIN_COMPILE_SMOKE:-1}" \
SIMD_FREEZE_REQUIRE_DARWIN_AARCH64="${SIMD_FREEZE_REQUIRE_DARWIN_AARCH64:-1}" \
SIMD_FREEZE_REQUIRE_QEMU_EXPERIMENTAL_COMPILER_READY="${SIMD_FREEZE_REQUIRE_QEMU_EXPERIMENTAL_COMPILER_READY:-1}" \
SIMD_FREEZE_REQUIRE_CPUINFO_LAZY_REPEAT="${SIMD_FREEZE_REQUIRE_CPUINFO_LAZY_REPEAT:-1}" \
  bash "${ROOT}/BuildOrTest.sh" freeze-status

copy_if_distinct "${BATCH_FREEZE_JSON}" "${CANONICAL_FREEZE_JSON}"

{
  echo "# SIMD Darwin Native Import Closeout"
  echo
  echo "- Batch: ${BATCH_ID}"
  echo "- Import root: ${LImportDest}"
  echo "- Source paths:"
  while IFS= read -r LSource; do
    [[ -n "${LSource}" ]] || continue
    echo "  - ${LSource}"
  done < "${BATCH_SOURCES_TXT}"
  echo "- Verify text: ${BATCH_VERIFY_TXT}"
  echo "- Verify json: ${BATCH_VERIFY_JSON}"
  echo "- Freeze json: ${BATCH_FREEZE_JSON}"
} > "${BATCH_SUMMARY_MD}"

echo "[DARWIN-EVIDENCE-IMPORT] OK"
echo "[DARWIN-EVIDENCE-IMPORT] batch=${BATCH_ID}"
echo "[DARWIN-EVIDENCE-IMPORT] summary=${BATCH_SUMMARY_MD}"

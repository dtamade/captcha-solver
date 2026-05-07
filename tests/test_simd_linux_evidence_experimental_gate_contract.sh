#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
EVIDENCE_RUNNER="${REPO_ROOT}/tests/fafafa.core.simd/collect_linux_simd_evidence.sh"
GATE_RUNNER="${REPO_ROOT}/tests/fafafa.core.simd/BuildOrTest.sh"
DOC_FILE="${REPO_ROOT}/tests/fafafa.core.simd/docs/intrinsics_coverage_workflow.md"

fail() {
  echo "[FAIL] $*" >&2
  exit 1
}

require_pattern() {
  local aFile
  local aPattern

  aFile="$1"
  aPattern="$2"
  if ! rg -n --fixed-strings "${aPattern}" "${aFile}" >/dev/null; then
    fail "missing pattern in ${aFile}: ${aPattern}"
  fi
}

for LFile in "${EVIDENCE_RUNNER}" "${GATE_RUNNER}" "${DOC_FILE}"; do
  if [[ ! -f "${LFile}" ]]; then
    fail "missing contract target: ${LFile}"
  fi
done

require_pattern "${EVIDENCE_RUNNER}" 'GATE_EXPERIMENTAL_TESTS="${SIMD_EVIDENCE_GATE_EXPERIMENTAL_TESTS:-0}"'
require_pattern "${EVIDENCE_RUNNER}" 'SIMD_GATE_EXPERIMENTAL_TESTS="${GATE_EXPERIMENTAL_TESTS}"'
if rg -n --fixed-strings 'SIMD_GATE_EXPERIMENTAL_TESTS=0' "${EVIDENCE_RUNNER}" >/dev/null; then
  fail "evidence runner still hardcodes SIMD_GATE_EXPERIMENTAL_TESTS=0"
fi

require_pattern "${GATE_RUNNER}" 'SIMD_GATE_EXPERIMENTAL_TESTS="${SIMD_GATE_EXPERIMENTAL_TESTS:-1}" \'
require_pattern "${DOC_FILE}" '`SIMD_EVIDENCE_GATE_EXPERIMENTAL_TESTS=0`'
require_pattern "${DOC_FILE}" '`SIMD_GATE_EXPERIMENTAL_TESTS=1`'

echo "[PASS] SIMD Linux evidence experimental-tests wrapper contract verified"

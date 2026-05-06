#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SHELL_RUNNER="${REPO_ROOT}/tests/fafafa.core.simd/BuildOrTest.sh"
BATCH_RUNNER="${REPO_ROOT}/tests/fafafa.core.simd/buildOrTest.bat"

fail() {
  echo "[FAIL] $*" >&2
  exit 1
}

if [[ ! -f "${SHELL_RUNNER}" ]]; then
  fail "missing shell runner: ${SHELL_RUNNER}"
fi
if [[ ! -f "${BATCH_RUNNER}" ]]; then
  fail "missing batch runner: ${BATCH_RUNNER}"
fi

require_pattern() {
  local aFile
  local aPattern

  aFile="$1"
  aPattern="$2"
  if ! rg -n --fixed-strings "${aPattern}" "${aFile}" >/dev/null; then
    fail "missing pattern in ${aFile}: ${aPattern}"
  fi
}

require_pattern "${SHELL_RUNNER}" 'bash "${LTestsRoot}/fafafa.core.simd.cpuinfo/BuildOrTest.sh" test --suite=TTestCase_LazyCPUInfo'
require_pattern "${SHELL_RUNNER}" 'call "%TESTS_ROOT%\fafafa.core.simd.cpuinfo\buildOrTest.bat" test --suite=TTestCase_LazyCPUInfo'
require_pattern "${SHELL_RUNNER}" 'list + platform-specific + lazy passed'

require_pattern "${BATCH_RUNNER}" 'call "%TESTS_ROOT%\fafafa.core.simd.cpuinfo\buildOrTest.bat" test --suite=TTestCase_LazyCPUInfo'

echo "[PASS] SIMD cpuinfo portable gate contract includes LazyCPUInfo suite"

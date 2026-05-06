#!/usr/bin/env bash
set -euo pipefail

LTestsRoot="${1:-}"
LHostRootUnix="${2:-}"
LStatusFile="${3:-}"
LSummaryStatusFile="${4:-}"
LTempLog="${5:-}"
LSummaryExportLog="${6:-}"
LMainRc=0
LSummaryRc=0

if [[ -z "${LTestsRoot}" || -z "${LHostRootUnix}" || -z "${LStatusFile}" || -z "${LSummaryStatusFile}" || -z "${LTempLog}" || -z "${LSummaryExportLog}" ]]; then
  exit 2
fi

set +e
cd "${LTestsRoot}" || LMainRc=1
if [[ "${LMainRc}" -eq 0 ]]; then
  SIMD_GATE_PUBLICABI_SMOKE=0 SIMD_GATE_REQUIRE_WINDOWS_EVIDENCE=0 bash "${LHostRootUnix}/BuildOrTest.sh" gate >> "${LTempLog}" 2>&1
  LMainRc=$?
  SIMD_GATE_SUMMARY_JSON=1 bash "${LHostRootUnix}/BuildOrTest.sh" gate-summary > "${LSummaryExportLog}" 2>&1
  LSummaryRc=$?
fi

printf '%s\n' "${LSummaryRc}" > "${LSummaryStatusFile}"
printf '%s\n' "${LMainRc}" > "${LStatusFile}"

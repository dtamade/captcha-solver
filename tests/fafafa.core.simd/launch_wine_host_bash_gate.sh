#!/usr/bin/env bash
set -euo pipefail

# Invoked from `start /wait /unix ...` under Wine. It stays a Unix helper on
# purpose and only launches the host-side async worker plus status files.

LLauncherRoot="$(cd "$(dirname "$0")" && pwd)"
LHostRootUnix="${1:-}"
if [[ -z "${LHostRootUnix}" ]]; then
  echo "[B07] HostLaunch ERROR: missing host root unix path"
  exit 2
fi

if [[ ! -d "${LHostRootUnix}" ]]; then
  echo "[B07] HostLaunch ERROR: missing host root: ${LHostRootUnix}"
  exit 2
fi

if [[ ! -f "${LHostRootUnix}/BuildOrTest.sh" ]]; then
  echo "[B07] HostLaunch ERROR: missing BuildOrTest.sh under ${LHostRootUnix}"
  exit 2
fi

LTestsRoot="$(cd "${LHostRootUnix}/.." && pwd)"
LLogDir="${LHostRootUnix}/logs"
LStatusFile="${LLogDir}/windows_b07_bash_gate.status"
LSummaryStatusFile="${LLogDir}/windows_b07_bash_gate_summary_export.status"
LTempLog="${LLogDir}/windows_b07_gate.tmp"
LSummaryExportLog="${LLogDir}/windows_b07_gate_summary_export.log"
LRunAllSummary="${LTestsRoot}/run_all_tests_summary_sh.txt"
LAsyncScript="${LLauncherRoot}/run_wine_host_bash_gate_async.sh"

mkdir -p "${LLogDir}"
rm -f "${LStatusFile}" "${LSummaryStatusFile}" "${LRunAllSummary}"

if [[ ! -x "${LAsyncScript}" ]]; then
  echo "[B07] HostLaunch ERROR: missing async script: ${LAsyncScript}"
  exit 2
fi

nohup "${LAsyncScript}" \
  "${LTestsRoot}" \
  "${LHostRootUnix}" \
  "${LStatusFile}" \
  "${LSummaryStatusFile}" \
  "${LTempLog}" \
  "${LSummaryExportLog}" >/dev/null 2>&1 &

echo "[B07] HostLaunchMode: async-status-poll"
echo "[B07] HostLaunchRootUnix: ${LHostRootUnix}"
echo "[B07] HostLaunchStatus: ${LStatusFile}"
echo "[B07] HostLaunchSummaryStatus: ${LSummaryStatusFile}"
exit 0

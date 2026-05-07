#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
WORKFLOW_FILE="${SIMD_DARWIN_EVIDENCE_WORKFLOW_FILE:-simd-macos-runtime-evidence.yml}"
LOOKBACK_LIMIT="${SIMD_DARWIN_PREFLIGHT_LOOKBACK_LIMIT:-6}"
BILLING_WINDOW_HOURS="${SIMD_DARWIN_PREFLIGHT_BILLING_WINDOW_HOURS:-24}"
PREFLIGHT_LOG_DIR="${SIMD_DARWIN_PREFLIGHT_LOG_DIR:-${ROOT}/logs}"
PREFLIGHT_JSON_FILE="${SIMD_DARWIN_PREFLIGHT_JSON_FILE:-}"
PREFLIGHT_MD_FILE="${SIMD_DARWIN_PREFLIGHT_MD_FILE:-}"
HOSTED_X64_RUNS_ON_JSON_DEFAULT='["macos-15-intel"]'
HOSTED_AARCH64_RUNS_ON_JSON_DEFAULT='["macos-14"]'
SELF_HOSTED_X64_RUNS_ON_JSON_DEFAULT='["self-hosted","macOS","X64"]'
SELF_HOSTED_AARCH64_RUNS_ON_JSON_DEFAULT='["self-hosted","macOS","ARM64"]'
HOSTED_PREFLIGHT_JSON_BASENAME="darwin_preflight_latest.json"
HOSTED_PREFLIGHT_MD_BASENAME="darwin_preflight_latest.md"
SELF_HOSTED_PREFLIGHT_JSON_BASENAME="darwin_preflight_self_hosted_latest.json"
SELF_HOSTED_PREFLIGHT_MD_BASENAME="darwin_preflight_self_hosted_latest.md"

LRepo=""
GH_RETRY_LAST_ERROR=""

print_usage() {
  cat <<EOF
Usage: $0 [--workflow <filename>] [--lookback <n>] [--billing-window-hours <hours>]

Default workflow: simd-macos-runtime-evidence.yml

Exit codes:
  0   PASS
  20  missing command
  21  gh auth required
  22  workflow not found
  23  workflow disabled
  24  preflight api/parse error
  31  recent billing/runner block detected
  32  self-hosted macOS runner not available for requested labels

Outputs:
  JSON: ${PREFLIGHT_JSON_FILE}
  MD:   ${PREFLIGHT_MD_FILE}

Environment:
  SIMD_DARWIN_EVIDENCE_REPO                     Override target GH repo as owner/name
  SIMD_DARWIN_EVIDENCE_RUNNER_MODE              hosted|self-hosted (default: hosted)
  SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON         JSON array for x86_64 runs-on labels
  SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON     JSON array for aarch64 runs-on labels
EOF
}

json_escape() {
  printf '%s' "${1:-}" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' | tr '\n' '\r' | sed -e 's/\r/\\n/g'
}

write_report() {
  local aStatus
  local aCode
  local aExitCode
  local aMessage
  local LTs
  local LRepoSafe
  local LMessageEscaped

  aStatus="$1"
  aCode="$2"
  aExitCode="$3"
  aMessage="$4"

  mkdir -p "${PREFLIGHT_LOG_DIR}"
  LTs="$(date -u '+%Y-%m-%dT%H:%M:%SZ')"
  LRepoSafe="${LRepo:-}"
  LMessageEscaped="$(json_escape "${aMessage}")"

  cat > "${PREFLIGHT_JSON_FILE}" <<EOF
{
  "checked_at_utc": "${LTs}",
  "status": "${aStatus}",
  "code": "${aCode}",
  "exit_code": ${aExitCode},
  "workflow_file": "$(json_escape "${WORKFLOW_FILE}")",
  "repo": "$(json_escape "${LRepoSafe}")",
  "lookback_limit": ${LOOKBACK_LIMIT},
  "billing_window_hours": ${BILLING_WINDOW_HOURS},
  "message": "${LMessageEscaped}"
}
EOF

  cat > "${PREFLIGHT_MD_FILE}" <<EOF
# SIMD Darwin Native Evidence Preflight (latest)

- Checked (UTC): ${LTs}
- Status: ${aStatus}
- Code: ${aCode}
- Exit: ${aExitCode}
- Workflow: ${WORKFLOW_FILE}
- Repo: ${LRepoSafe:-N/A}
- Lookback: ${LOOKBACK_LIMIT}
- Billing Window (hours): ${BILLING_WINDOW_HOURS}

## Detail

${aMessage}
EOF
}

fail_with() {
  local aExitCode
  local aCode
  local aMessage

  aExitCode="$1"
  aCode="$2"
  aMessage="$3"

  write_report "FAIL" "${aCode}" "${aExitCode}" "${aMessage}"
  echo "[DARWIN-PREFLIGHT] STATUS=FAIL CODE=${aCode} EXIT=${aExitCode}"
  echo "[DARWIN-PREFLIGHT] ${aMessage}"
  echo "[DARWIN-PREFLIGHT] report-json=${PREFLIGHT_JSON_FILE}"
  echo "[DARWIN-PREFLIGHT] report-md=${PREFLIGHT_MD_FILE}"
  exit "${aExitCode}"
}

pass_with() {
  local aCode
  local aMessage

  aCode="$1"
  aMessage="$2"

  write_report "PASS" "${aCode}" 0 "${aMessage}"
  echo "[DARWIN-PREFLIGHT] STATUS=PASS CODE=${aCode} EXIT=0"
  echo "[DARWIN-PREFLIGHT] ${aMessage}"
  echo "[DARWIN-PREFLIGHT] report-json=${PREFLIGHT_JSON_FILE}"
  echo "[DARWIN-PREFLIGHT] report-md=${PREFLIGHT_MD_FILE}"
  exit 0
}

extract_billing_block_message() {
  local aText

  aText="${1:-}"
  python3 - "${aText}" <<'PY'
import re
import sys

patterns = [
    r"billing\s*&\s*plans",
    r"spending limit needs to be increased",
    r"recent account payments have failed",
    r"job was not started",
]

text = sys.argv[1] if len(sys.argv) > 1 else ""
for line in text.splitlines():
    low = line.lower()
    if any(re.search(pattern, low) for pattern in patterns):
        print(line.strip())
        sys.exit(0)
sys.exit(1)
PY
}

resolve_repo_from_origin() {
  local LRemoteUrl

  LRemoteUrl="$(git remote get-url origin 2>/dev/null || true)"
  if [[ -z "${LRemoteUrl}" ]]; then
    return 1
  fi

  python3 - "${LRemoteUrl}" <<'PY'
import re
import sys

value = sys.argv[1].strip()
patterns = [
    r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?$",
]
for pattern in patterns:
    match = re.search(pattern, value)
    if match:
        print(f"{match.group(1)}/{match.group(2)}")
        sys.exit(0)
sys.exit(1)
PY
}

validate_repo_slug() {
  local aRepo

  aRepo="${1:-}"
  [[ "${aRepo}" =~ ^[^[:space:]/]+/[^[:space:]/]+$ ]]
}

gh_api_retry_into() {
  local aVarName
  local aPath
  local LAttempts
  local LSleepSeconds
  local LOutput

  aVarName="${1:-}"
  aPath="${2:-}"
  LAttempts="${GH_API_RETRY_ATTEMPTS:-3}"
  LSleepSeconds="${GH_API_RETRY_SLEEP_SECONDS:-2}"
  GH_RETRY_LAST_ERROR=""

  for ((LTry = 1; LTry <= LAttempts; LTry++)); do
    if LOutput="$(gh api "${aPath}" 2>&1)"; then
      printf -v "${aVarName}" '%s' "${LOutput}"
      GH_RETRY_LAST_ERROR=""
      return 0
    fi
    GH_RETRY_LAST_ERROR="${LOutput}"
    if ((LTry < LAttempts)); then
      sleep "${LSleepSeconds}"
    fi
  done

  printf -v "${aVarName}" '%s' ""
  return 1
}

normalize_runs_on_json() {
  local aRawJson

  aRawJson="${1:-}"

  python3 - "${aRawJson}" <<'PY'
import json
import sys

raw = sys.argv[1].strip()
if not raw:
    raise SystemExit(2)

data = json.loads(raw)
if not isinstance(data, list) or not data:
    raise SystemExit(2)
for item in data:
    if not isinstance(item, str) or not item.strip():
        raise SystemExit(2)
print(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
PY
}

json_array_contains() {
  local aRawJson
  local aNeedle

  aRawJson="${1:-}"
  aNeedle="${2:-}"

  python3 - "${aRawJson}" "${aNeedle}" <<'PY'
import json
import sys

data = json.loads(sys.argv[1])
needle = sys.argv[2].strip().lower()

if not isinstance(data, list):
    raise SystemExit(1)

for item in data:
    if isinstance(item, str) and item.strip().lower() == needle:
        raise SystemExit(0)

raise SystemExit(1)
PY
}

effective_runs_on_json() {
  local aArch
  local LMode
  local LCandidate

  aArch="${1:-}"
  LMode="${SIMD_DARWIN_EVIDENCE_RUNNER_MODE:-hosted}"

  case "${aArch}" in
    x64)
      LCandidate="${SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON:-}"
      if [[ -z "${LCandidate}" ]]; then
        if [[ "${LMode}" == "self-hosted" ]]; then
          LCandidate="${SELF_HOSTED_X64_RUNS_ON_JSON_DEFAULT}"
        else
          LCandidate="${HOSTED_X64_RUNS_ON_JSON_DEFAULT}"
        fi
      fi
      ;;
    aarch64)
      LCandidate="${SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON:-}"
      if [[ -z "${LCandidate}" ]]; then
        if [[ "${LMode}" == "self-hosted" ]]; then
          LCandidate="${SELF_HOSTED_AARCH64_RUNS_ON_JSON_DEFAULT}"
        else
          LCandidate="${HOSTED_AARCH64_RUNS_ON_JSON_DEFAULT}"
        fi
      fi
      ;;
    *)
      fail_with 24 "INVALID_RUNS_ON_ARCH" "unsupported runs-on arch: ${aArch}"
      ;;
  esac

  if ! normalize_runs_on_json "${LCandidate}"; then
    fail_with 24 "INVALID_RUNS_ON_JSON" "invalid ${aArch} runs-on JSON: ${LCandidate}"
  fi
}

resolve_runner_mode() {
  local aX64Json
  local aAArch64Json
  local LExplicitMode
  local LX64SelfHosted
  local LAArch64SelfHosted

  aX64Json="${1:-}"
  aAArch64Json="${2:-}"
  LExplicitMode="${SIMD_DARWIN_EVIDENCE_RUNNER_MODE:-}"

  case "${LExplicitMode}" in
    ""|hosted|self-hosted)
      ;;
    *)
      fail_with 24 "INVALID_RUNNER_MODE" "unsupported SIMD_DARWIN_EVIDENCE_RUNNER_MODE: ${LExplicitMode}"
      ;;
  esac

  if [[ "${LExplicitMode}" == "self-hosted" ]]; then
    if ! json_array_contains "${aX64Json}" "self-hosted" || ! json_array_contains "${aAArch64Json}" "self-hosted"; then
      fail_with 24 "INVALID_SELF_HOSTED_LABELS" "self-hosted mode requires both runs-on JSON arrays to include self-hosted"
    fi
    echo "self-hosted"
    return 0
  fi

  if [[ "${LExplicitMode}" == "hosted" ]]; then
    if json_array_contains "${aX64Json}" "self-hosted" || json_array_contains "${aAArch64Json}" "self-hosted"; then
      fail_with 24 "INVALID_HOSTED_LABELS" "hosted mode conflicts with runs-on JSON arrays that include self-hosted"
    fi
    echo "hosted"
    return 0
  fi

  LX64SelfHosted=0
  LAArch64SelfHosted=0
  if json_array_contains "${aX64Json}" "self-hosted"; then
    LX64SelfHosted=1
  fi
  if json_array_contains "${aAArch64Json}" "self-hosted"; then
    LAArch64SelfHosted=1
  fi

  if [[ "${LX64SelfHosted}" != "${LAArch64SelfHosted}" ]]; then
    fail_with 24 "MIXED_RUNNER_MODE_UNSUPPORTED" "mixed hosted/self-hosted runs-on JSON is unsupported; make both arch lanes hosted or both self-hosted"
  fi

  if [[ "${LX64SelfHosted}" == "1" ]]; then
    echo "self-hosted"
  else
    echo "hosted"
  fi
}

self_hosted_runner_summary() {
  local aRepo
  local aX64Json
  local aAArch64Json
  local LRunnersJson

  aRepo="${1:-}"
  aX64Json="${2:-}"
  aAArch64Json="${3:-}"

  LRunnersJson=""
  if ! gh_api_retry_into LRunnersJson "repos/${aRepo}/actions/runners?per_page=100"; then
    fail_with 24 "RUNNER_QUERY_FAILED" "failed to query self-hosted runners: ${GH_RETRY_LAST_ERROR:-unknown error}"
  fi

  python3 - "${aX64Json}" "${aAArch64Json}" "${LRunnersJson}" <<'PY'
import json
import sys

x64_labels = [item.strip().lower() for item in json.loads(sys.argv[1])]
arm_labels = [item.strip().lower() for item in json.loads(sys.argv[2])]
obj = json.loads(sys.argv[3])
runners = obj.get("runners", []) or []

online = []
for row in runners:
    status = str(row.get("status", "")).strip().lower()
    if status != "online":
        continue
    labels = []
    for label in row.get("labels", []) or []:
        name = str(label.get("name", "")).strip()
        if name:
            labels.append(name.lower())
    online.append({
        "name": str(row.get("name", "")).strip() or "unnamed-runner",
        "labels": labels,
    })

def match(required):
    hits = []
    required_set = set(required)
    for row in online:
        if required_set.issubset(set(row["labels"])):
            hits.append(row["name"])
    return hits

x64_hits = match(x64_labels)
arm_hits = match(arm_labels)

parts = [
    f"online={len(online)}",
    "x64_labels=" + json.dumps(x64_labels, ensure_ascii=False, separators=(",", ":")),
    "x64_matches=" + json.dumps(x64_hits, ensure_ascii=False, separators=(",", ":")),
    "aarch64_labels=" + json.dumps(arm_labels, ensure_ascii=False, separators=(",", ":")),
    "aarch64_matches=" + json.dumps(arm_hits, ensure_ascii=False, separators=(",", ":")),
]

if not online:
    print("FAIL\tNO_ONLINE_RUNNERS\t" + "; ".join(parts))
    raise SystemExit(0)
if not x64_hits:
    print("FAIL\tX64_LABELS_UNMATCHED\t" + "; ".join(parts))
    raise SystemExit(0)
if not arm_hits:
    print("FAIL\tAARCH64_LABELS_UNMATCHED\t" + "; ".join(parts))
    raise SystemExit(0)

print("OK\tSELF_HOSTED_READY\t" + "; ".join(parts))
PY
}

raw_runs_on_json_mentions_self_hosted() {
  local aRawJson
  local LNormalized

  aRawJson="${1:-}"
  if [[ -z "${aRawJson}" ]]; then
    return 1
  fi

  LNormalized="$(printf '%s' "${aRawJson}" | tr '[:upper:]' '[:lower:]')"
  [[ "${LNormalized}" == *"self-hosted"* ]]
}

guess_runner_mode_for_output_defaults() {
  local LExplicitMode

  LExplicitMode="${SIMD_DARWIN_EVIDENCE_RUNNER_MODE:-}"
  case "${LExplicitMode}" in
    self-hosted)
      echo "self-hosted"
      return 0
      ;;
    hosted)
      echo "hosted"
      return 0
      ;;
  esac

  if raw_runs_on_json_mentions_self_hosted "${SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON:-}" || \
     raw_runs_on_json_mentions_self_hosted "${SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON:-}"; then
    echo "self-hosted"
  else
    echo "hosted"
  fi
}

init_preflight_output_files() {
  local LMode

  LMode="$(guess_runner_mode_for_output_defaults)"
  if [[ -z "${PREFLIGHT_JSON_FILE}" ]]; then
    if [[ "${LMode}" == "self-hosted" ]]; then
      PREFLIGHT_JSON_FILE="${PREFLIGHT_LOG_DIR}/${SELF_HOSTED_PREFLIGHT_JSON_BASENAME}"
    else
      PREFLIGHT_JSON_FILE="${PREFLIGHT_LOG_DIR}/${HOSTED_PREFLIGHT_JSON_BASENAME}"
    fi
  fi

  if [[ -z "${PREFLIGHT_MD_FILE}" ]]; then
    if [[ "${LMode}" == "self-hosted" ]]; then
      PREFLIGHT_MD_FILE="${PREFLIGHT_LOG_DIR}/${SELF_HOSTED_PREFLIGHT_MD_BASENAME}"
    else
      PREFLIGHT_MD_FILE="${PREFLIGHT_LOG_DIR}/${HOSTED_PREFLIGHT_MD_BASENAME}"
    fi
  fi
}

init_preflight_output_files

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help)
      print_usage
      exit 0
      ;;
    --workflow)
      if [[ $# -lt 2 ]]; then
        fail_with 24 "INVALID_ARGS" "missing value for --workflow"
      fi
      WORKFLOW_FILE="$2"
      shift 2
      ;;
    --lookback)
      if [[ $# -lt 2 ]]; then
        fail_with 24 "INVALID_ARGS" "missing value for --lookback"
      fi
      LOOKBACK_LIMIT="$2"
      shift 2
      ;;
    --billing-window-hours)
      if [[ $# -lt 2 ]]; then
        fail_with 24 "INVALID_ARGS" "missing value for --billing-window-hours"
      fi
      BILLING_WINDOW_HOURS="$2"
      shift 2
      ;;
    *)
      fail_with 24 "INVALID_ARGS" "unsupported argument: $1"
      ;;
  esac
done

if ! [[ "${LOOKBACK_LIMIT}" =~ ^[1-9][0-9]*$ ]]; then
  fail_with 24 "INVALID_ARGS" "lookback must be positive integer: ${LOOKBACK_LIMIT}"
fi

if ! [[ "${BILLING_WINDOW_HOURS}" =~ ^[0-9]+([.][0-9]+)?$ ]]; then
  fail_with 24 "INVALID_ARGS" "billing-window-hours must be numeric: ${BILLING_WINDOW_HOURS}"
fi

for LCmd in gh python3 git; do
  if ! command -v "${LCmd}" >/dev/null 2>&1; then
    fail_with 20 "MISSING_COMMAND" "missing command: ${LCmd}"
  fi
done

if ! gh auth status >/dev/null 2>&1; then
  fail_with 21 "AUTH_REQUIRED" "gh auth required"
fi

if [[ -n "${SIMD_DARWIN_EVIDENCE_REPO:-}" ]] && ! validate_repo_slug "${SIMD_DARWIN_EVIDENCE_REPO}"; then
  fail_with 24 "INVALID_REPO_OVERRIDE" "invalid SIMD_DARWIN_EVIDENCE_REPO: ${SIMD_DARWIN_EVIDENCE_REPO}"
fi

LRepo="${SIMD_DARWIN_EVIDENCE_REPO:-}"
if [[ -z "${LRepo}" ]]; then
  LRepo="$(resolve_repo_from_origin 2>/dev/null || true)"
fi
if [[ -z "${LRepo}" ]]; then
  fail_with 24 "REPO_RESOLVE_FAILED" "failed to resolve repository from git remote origin"
fi

LWorkflowJson=""
if ! gh_api_retry_into LWorkflowJson "repos/${LRepo}/actions/workflows?per_page=200"; then
  fail_with 24 "WORKFLOW_QUERY_FAILED" "failed to query workflow list: ${GH_RETRY_LAST_ERROR:-unknown error}"
fi

read -r LWorkflowId LWorkflowState LWorkflowPath < <(
  python3 - "${WORKFLOW_FILE}" "${LWorkflowJson}" <<'PY'
import json
import sys

target = sys.argv[1].strip().lower()
obj = json.loads(sys.argv[2])
rows = obj.get("workflows", [])

def match(row):
    path = str(row.get("path", "")).strip()
    name = str(row.get("name", "")).strip()
    path_lower = path.lower()
    name_lower = name.lower()
    if path_lower.endswith("/" + target):
        return True
    if path_lower == target:
        return True
    if name_lower == target:
        return True
    return False

for row in rows:
    if match(row):
        print(f"{row.get('id','')} {row.get('state','')} {row.get('path','')}")
        sys.exit(0)

print("  ")
PY
)

if [[ -z "${LWorkflowId}" ]]; then
  fail_with 22 "WORKFLOW_NOT_FOUND" "workflow not found: ${WORKFLOW_FILE}"
fi

if [[ "${LWorkflowState}" != "active" ]]; then
  fail_with 23 "WORKFLOW_DISABLED" "workflow state is not active: ${LWorkflowState} (${LWorkflowPath})"
fi

LX64RunsOnJson="$(effective_runs_on_json x64)"
LAArch64RunsOnJson="$(effective_runs_on_json aarch64)"
LRunnerMode="$(resolve_runner_mode "${LX64RunsOnJson}" "${LAArch64RunsOnJson}")"

if [[ "${LRunnerMode}" == "self-hosted" ]]; then
  read -r LRunnerStatusCode LRunnerStatusReason LRunnerStatusDetail < <(
    self_hosted_runner_summary "${LRepo}" "${LX64RunsOnJson}" "${LAArch64RunsOnJson}"
  )
  if [[ "${LRunnerStatusCode}" != "OK" ]]; then
    fail_with 32 "${LRunnerStatusReason:-SELF_HOSTED_UNAVAILABLE}" "workflow=${WORKFLOW_FILE}; repo=${LRepo}; mode=self-hosted; ${LRunnerStatusDetail}"
  fi
  pass_with "SELF_HOSTED_READY" "workflow=${WORKFLOW_FILE}; repo=${LRepo}; mode=self-hosted; ${LRunnerStatusDetail}"
fi

LRunsJson=""
if ! gh_api_retry_into LRunsJson "repos/${LRepo}/actions/workflows/${WORKFLOW_FILE}/runs?per_page=${LOOKBACK_LIMIT}"; then
  fail_with 24 "RUN_QUERY_FAILED" "failed to query workflow runs: ${GH_RETRY_LAST_ERROR:-unknown error}"
fi

mapfile -t LCandidateRuns < <(
  python3 - "${BILLING_WINDOW_HOURS}" "${LRunsJson}" <<'PY'
import json
import sys
from datetime import datetime, timezone

window_hours = float(sys.argv[1])
obj = json.loads(sys.argv[2])
rows = obj.get("workflow_runs", [])
now = datetime.now(timezone.utc)

for row in rows:
    run_id = row.get("databaseId") or row.get("id")
    created = row.get("createdAt") or row.get("created_at") or ""
    status = (row.get("status") or "").lower()
    conclusion = (row.get("conclusion") or "").lower()
    url = row.get("html_url") or row.get("url") or ""
    if not run_id or not created:
        continue
    created_dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
    age_hours = (now - created_dt).total_seconds() / 3600.0
    if age_hours > window_hours:
        continue
    if status != "completed" or conclusion != "failure":
        continue
    print(f"{run_id}\t{age_hours:.2f}\t{url}")
PY
)

if [[ "${#LCandidateRuns[@]}" -eq 0 ]]; then
  pass_with "OK" "workflow=${WORKFLOW_FILE}, repo=${LRepo}, note=no failed run in ${BILLING_WINDOW_HOURS}h window"
fi

for LRunRow in "${LCandidateRuns[@]}"; do
  IFS=$'\t' read -r LRunId LAgeHours LRunUrl <<<"${LRunRow}"
  LRunViewText="$(gh run view "${LRunId}" 2>/dev/null || true)"
  LBillingMsg="$(extract_billing_block_message "${LRunViewText}" || true)"
  if [[ -n "${LBillingMsg}" ]]; then
    fail_with 31 "RECENT_BILLING_BLOCK" "workflow=${WORKFLOW_FILE}; run=${LRunId}; age_hours=${LAgeHours}; url=${LRunUrl}; message=${LBillingMsg}"
  fi
done

pass_with "OK" "workflow=${WORKFLOW_FILE}, repo=${LRepo}, note=no billing annotation detected in recent failed runs"

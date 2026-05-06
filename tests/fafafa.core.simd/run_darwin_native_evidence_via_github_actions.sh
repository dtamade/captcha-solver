#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${ROOT}/../.." && pwd)"
WORKFLOW_FILE="${SIMD_DARWIN_EVIDENCE_WORKFLOW_FILE:-simd-macos-runtime-evidence.yml}"
ARTIFACT_X64="${SIMD_DARWIN_EVIDENCE_ARTIFACT_X64:-simd-macos-x64-runtime-evidence}"
ARTIFACT_AARCH64="${SIMD_DARWIN_EVIDENCE_ARTIFACT_AARCH64:-simd-macos-arm64-runtime-evidence}"
HOSTED_X64_RUNS_ON_JSON_DEFAULT='["macos-15-intel"]'
HOSTED_AARCH64_RUNS_ON_JSON_DEFAULT='["macos-14"]'
SELF_HOSTED_X64_RUNS_ON_JSON_DEFAULT='["self-hosted","macOS","X64"]'
SELF_HOSTED_AARCH64_RUNS_ON_JSON_DEFAULT='["self-hosted","macOS","ARM64"]'
BATCH_ID="${1:-SIMD-DARWIN-$(date '+%Y%m%d')-001}"
RUN_ID_INPUT="${2:-}"
PREFLIGHT_SCRIPT="${ROOT}/preflight_darwin_native_evidence_gh.sh"
IMPORT_SCRIPT="${ROOT}/import_darwin_native_evidence_artifacts.sh"
SOURCE_HEAD_VERIFY_SCRIPT="${ROOT}/verify_darwin_downloaded_source_head.py"
BATCH_DIR="${SIMD_DARWIN_CLOSEOUT_BATCH_DIR:-${ROOT}/logs/darwin-closeout/${BATCH_ID}}"
BATCH_DOWNLOAD_DIR="${BATCH_DIR}/artifacts"
BATCH_VERIFY_TXT="${BATCH_DIR}/darwin_native_evidence.txt"
BATCH_VERIFY_JSON="${BATCH_DIR}/darwin_native_evidence.json"
BATCH_FREEZE_JSON="${BATCH_DIR}/freeze_status.json"
BATCH_SUMMARY_MD="${BATCH_DIR}/darwin_native_closeout_summary.md"
CANONICAL_VERIFY_TXT="${ROOT}/logs/darwin_native_evidence.txt"
CANONICAL_VERIFY_JSON="${ROOT}/logs/darwin_native_evidence.json"
CANONICAL_FREEZE_JSON="${ROOT}/logs/freeze_status.json"
LRepo=""
GH_RETRY_LAST_ERROR=""

print_usage() {
  cat <<EOF
Usage: $0 [batch-id] [run-id]

Default batch-id: SIMD-DARWIN-YYYYMMDD-001
Default run-id: auto workflow_dispatch + auto-detect latest workflow_dispatch run for current HEAD
Explicit run-id: skip workflow dispatch and reuse an existing GH Actions run for download/import/verify/freeze

Environment:
  SIMD_DARWIN_EVIDENCE_REPO                     Override target GH repo as owner/name
  SIMD_DARWIN_EVIDENCE_REF                       Git ref used for workflow dispatch (default: current branch)
  SIMD_DARWIN_EVIDENCE_ARTIFACT_X64             Artifact name for x86_64 evidence (default: simd-macos-x64-runtime-evidence)
  SIMD_DARWIN_EVIDENCE_ARTIFACT_AARCH64         Artifact name for aarch64 evidence (default: simd-macos-arm64-runtime-evidence)
  SIMD_DARWIN_EVIDENCE_RUNNER_MODE              hosted|self-hosted (default: hosted)
  SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON         JSON array for x86_64 runs-on labels
  SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON     JSON array for aarch64 runs-on labels
  SIMD_DARWIN_EVIDENCE_POLL_SECONDS             Poll interval in seconds (default: 5)
  SIMD_DARWIN_EVIDENCE_POLL_MAX_TRIES           Poll retries (default: 60)
  SIMD_DARWIN_EVIDENCE_PREFLIGHT                1=enable preflight before dispatch (default: 1)
  SIMD_DARWIN_EVIDENCE_EXPECT_SOURCE_HEAD       Expected source_head_sha/git_commit in downloaded evidence (default: local HEAD)
  SIMD_DARWIN_EVIDENCE_SKIP_SOURCE_HEAD_CHECK   1=skip downloaded evidence source head verification
  SIMD_DARWIN_EVIDENCE_IMPORT_DEST              Import root (default: tests/fafafa.core.simd/fixtures/darwin-native-evidence)
  SIMD_FREEZE_REQUIRE_DARWIN_NATIVE_EVIDENCE    Freeze flag (default: 1)
  SIMD_FREEZE_REQUIRE_DARWIN_NATIVE_AARCH64     Freeze flag (default: 1)
EOF
}

if [[ "${BATCH_ID}" == "-h" || "${BATCH_ID}" == "--help" ]]; then
  print_usage
  exit 0
fi

require_cmd() {
  local aCmd
  aCmd="$1"
  if ! command -v "${aCmd}" >/dev/null 2>&1; then
    echo "[DARWIN-EVIDENCE-GH] Missing command: ${aCmd}"
    exit 2
  fi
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
      echo "[DARWIN-EVIDENCE-GH] Unsupported runs-on arch: ${aArch}" >&2
      return 2
      ;;
  esac

  normalize_runs_on_json "${LCandidate}"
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
      echo "[DARWIN-EVIDENCE-GH] Unsupported SIMD_DARWIN_EVIDENCE_RUNNER_MODE: ${LExplicitMode}" >&2
      return 2
      ;;
  esac

  if [[ "${LExplicitMode}" == "self-hosted" ]]; then
    if ! json_array_contains "${aX64Json}" "self-hosted" || ! json_array_contains "${aAArch64Json}" "self-hosted"; then
      echo "[DARWIN-EVIDENCE-GH] self-hosted mode requires both runs-on JSON arrays to include \"self-hosted\"" >&2
      return 2
    fi
    echo "self-hosted"
    return 0
  fi

  if [[ "${LExplicitMode}" == "hosted" ]]; then
    if json_array_contains "${aX64Json}" "self-hosted" || json_array_contains "${aAArch64Json}" "self-hosted"; then
      echo "[DARWIN-EVIDENCE-GH] hosted mode conflicts with runs-on JSON arrays that include \"self-hosted\"" >&2
      return 2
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
    echo "[DARWIN-EVIDENCE-GH] mixed hosted/self-hosted runs-on JSON is unsupported; make both arch lanes hosted or both self-hosted" >&2
    return 2
  fi

  if [[ "${LX64SelfHosted}" == "1" ]]; then
    echo "self-hosted"
  else
    echo "hosted"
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

is_billing_block_output() {
  local aText
  local LNormalized

  aText="${1:-}"
  if [[ -z "${aText}" ]]; then
    return 1
  fi

  LNormalized="$(printf '%s' "${aText}" | tr '[:upper:]' '[:lower:]')"
  if [[ "${LNormalized}" == *"recent account payments have failed"* ]] ||
     [[ "${LNormalized}" == *"spending limit needs to be increased"* ]] ||
     [[ "${LNormalized}" == *"billing & plans"* ]]; then
    return 0
  fi

  return 1
}

resolve_repo_from_origin() {
  local LRemoteUrl

  LRemoteUrl="$(git -C "${REPO_ROOT}" remote get-url origin 2>/dev/null || true)"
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

wait_for_run_completion() {
  local aRunId
  local aPollSeconds
  local aPollMaxTries
  local LJson
  local LStatus
  local LConclusion
  local LRunViewText

  aRunId="$1"
  aPollSeconds="$2"
  aPollMaxTries="$3"

  for ((LTry = 1; LTry <= aPollMaxTries; LTry++)); do
    LJson=""
    if ! gh_api_retry_into LJson "repos/${LRepo}/actions/runs/${aRunId}"; then
      echo "[DARWIN-EVIDENCE-GH] Failed to query run status: ${GH_RETRY_LAST_ERROR:-unknown error}"
      return 24
    fi
    if [[ -n "${LJson}" ]]; then
      read -r LStatus LConclusion < <(python3 - "${LJson}" <<'PY'
import json
import sys

raw = sys.argv[1].strip()
if not raw:
    print(" ")
    sys.exit(0)

obj = json.loads(raw)
status = obj.get("status", "") or ""
conclusion = obj.get("conclusion", "") or ""
print(f"{status} {conclusion}")
PY
)

      if [[ "${LStatus}" == "completed" ]]; then
        if [[ "${LConclusion}" == "success" ]]; then
          return 0
        fi
        echo "[DARWIN-EVIDENCE-GH] Workflow failed: run=${aRunId}, conclusion=${LConclusion}"
        LRunViewText="$(gh run view "${aRunId}" -R "${LRepo}" 2>&1 || true)"
        if [[ -n "${LRunViewText}" ]]; then
          echo "${LRunViewText}"
        fi
        if is_billing_block_output "${LRunViewText}"; then
          echo "[DARWIN-EVIDENCE-GH] Billing/runner block detected (exit=31)"
          return 31
        fi
        return 1
      fi
    fi
    sleep "${aPollSeconds}"
  done

  echo "[DARWIN-EVIDENCE-GH] Timeout waiting for workflow run completion: ${aRunId}"
  return 1
}

resolve_expected_source_head() {
  if [[ -n "${SIMD_DARWIN_EVIDENCE_EXPECT_SOURCE_HEAD:-}" ]]; then
    printf '%s\n' "${SIMD_DARWIN_EVIDENCE_EXPECT_SOURCE_HEAD}"
    return 0
  fi

  git -C "${REPO_ROOT}" rev-parse HEAD 2>/dev/null || true
}

verify_downloaded_source_head() {
  local aRoot
  local aExpectedHead

  aRoot="${1:-}"
  aExpectedHead="${2:-}"

  if [[ ! -f "${SOURCE_HEAD_VERIFY_SCRIPT}" ]]; then
    echo "[DARWIN-EVIDENCE-GH] Missing source-head verifier: ${SOURCE_HEAD_VERIFY_SCRIPT}"
    exit 2
  fi

  python3 "${SOURCE_HEAD_VERIFY_SCRIPT}" --root "${aRoot}" --expected-head "${aExpectedHead}"
}

find_latest_run_id_for_dispatch() {
  local aHeadSha
  local aHeadBranch
  local aDispatchEpoch
  local LJson

  aHeadSha="$1"
  aHeadBranch="$2"
  aDispatchEpoch="$3"
  LJson=""
  if ! gh_api_retry_into LJson "repos/${LRepo}/actions/workflows/${WORKFLOW_FILE}/runs?per_page=30"; then
    return 0
  fi

  python3 - "${aHeadSha}" "${aHeadBranch}" "${aDispatchEpoch}" "${LJson}" <<'PY'
import json
import sys
from datetime import datetime

head_sha = sys.argv[1].strip().lower()
head_branch = sys.argv[2].strip()
dispatch_epoch = int(sys.argv[3] or "0")
raw = sys.argv[4].strip()
if not raw:
    sys.exit(0)

obj = json.loads(raw)
rows = obj.get("workflow_runs", [])
best = None

def to_epoch(created_at: str) -> int:
    if not created_at:
        return 0
    try:
        if created_at.endswith("Z"):
            created_at = created_at[:-1] + "+00:00"
        return int(datetime.fromisoformat(created_at).timestamp())
    except Exception:
        return 0

for row in rows:
    if row.get("event") != "workflow_dispatch":
        continue

    run_id = row.get("databaseId") or row.get("id")
    if run_id is None:
        continue

    row_sha = str(row.get("headSha") or row.get("head_sha") or "").strip().lower()
    row_branch = str(row.get("headBranch") or row.get("head_branch") or "").strip()
    row_epoch = to_epoch(str(row.get("createdAt") or row.get("created_at") or "").strip())

    if head_sha and row_sha == head_sha:
        score = 0
    elif head_branch and row_branch == head_branch:
        score = 1
    elif dispatch_epoch > 0 and row_epoch >= dispatch_epoch - 10:
        score = 2
    else:
        continue

    candidate = (score, -row_epoch, int(run_id))
    if best is None or candidate < best:
        best = candidate

if best is not None:
    print(best[2])
PY
}

require_cmd gh
require_cmd python3
require_cmd git

if ! gh auth status >/dev/null 2>&1; then
  echo "[DARWIN-EVIDENCE-GH] gh auth required"
  exit 2
fi

LLocalRepo="$(resolve_repo_from_origin 2>/dev/null || true)"
if [[ -n "${SIMD_DARWIN_EVIDENCE_REPO:-}" ]] && ! validate_repo_slug "${SIMD_DARWIN_EVIDENCE_REPO}"; then
  echo "[DARWIN-EVIDENCE-GH] Invalid SIMD_DARWIN_EVIDENCE_REPO: ${SIMD_DARWIN_EVIDENCE_REPO}"
  exit 2
fi
LRepo="${SIMD_DARWIN_EVIDENCE_REPO:-${LLocalRepo}}"
if [[ -z "${LRepo}" ]]; then
  echo "[DARWIN-EVIDENCE-GH] Failed to resolve repository from git remote origin"
  exit 2
fi
LUsingExternalRepo=0
if [[ -n "${LLocalRepo}" && "${LRepo}" != "${LLocalRepo}" ]]; then
  LUsingExternalRepo=1
fi

LPollSeconds="${SIMD_DARWIN_EVIDENCE_POLL_SECONDS:-5}"
LPollMaxTries="${SIMD_DARWIN_EVIDENCE_POLL_MAX_TRIES:-60}"
LX64RunsOnJson="$(effective_runs_on_json x64)"
LAArch64RunsOnJson="$(effective_runs_on_json aarch64)"
LRunnerMode="$(resolve_runner_mode "${LX64RunsOnJson}" "${LAArch64RunsOnJson}")"
LRunId="${RUN_ID_INPUT}"
LDispatchEpoch=0
LRunUrl=""

if [[ -z "${LRunId}" ]]; then
  if [[ "${LUsingExternalRepo}" == "1" ]]; then
    echo "[DARWIN-EVIDENCE-GH] Refuse dispatch: external repo override requires explicit run-id."
    echo "[DARWIN-EVIDENCE-GH] Push the exported relay snapshot to ${LRepo}, trigger the workflow there, then rerun with that run-id."
    exit 2
  fi

  LRef="${SIMD_DARWIN_EVIDENCE_REF:-$(git -C "${REPO_ROOT}" branch --show-current || true)}"
  if [[ -z "${LRef}" ]]; then
    LRef="$(git -C "${REPO_ROOT}" rev-parse HEAD)"
  fi
  LHeadShaLocal="$(git -C "${REPO_ROOT}" rev-parse "${LRef}" 2>/dev/null || true)"
  LHeadShaRemote="$(git -C "${REPO_ROOT}" ls-remote --heads origin "${LRef}" 2>/dev/null | awk '{print $1}' | head -n 1 || true)"
  LHeadSha="${LHeadShaRemote:-${LHeadShaLocal}}"

  if [[ -n "$(git -C "${REPO_ROOT}" status --short --untracked-files=no)" ]]; then
    echo "[DARWIN-EVIDENCE-GH] Refuse dispatch: local worktree has uncommitted changes."
    echo "[DARWIN-EVIDENCE-GH] Commit/push or stash local SIMD changes before using GH Darwin evidence."
    exit 2
  fi

  if [[ -n "${LHeadShaRemote}" && -n "${LHeadShaLocal}" && "${LHeadShaRemote}" != "${LHeadShaLocal}" ]]; then
    echo "[DARWIN-EVIDENCE-GH] Refuse dispatch: remote ref does not match local HEAD."
    echo "[DARWIN-EVIDENCE-GH] ref=${LRef} local=${LHeadShaLocal} remote=${LHeadShaRemote}"
    echo "[DARWIN-EVIDENCE-GH] Push the local closeout fixes first, then rerun darwin-evidence-via-gh."
    exit 2
  fi

  if [[ "${SIMD_DARWIN_EVIDENCE_PREFLIGHT:-1}" != "0" ]]; then
    if [[ ! -f "${PREFLIGHT_SCRIPT}" ]]; then
      echo "[DARWIN-EVIDENCE-GH] Missing preflight script: ${PREFLIGHT_SCRIPT}"
      exit 2
    fi
    echo "[DARWIN-EVIDENCE-GH] Preflight before dispatch"
    SIMD_DARWIN_EVIDENCE_RUNNER_MODE="${LRunnerMode}" \
    SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON="${LX64RunsOnJson}" \
    SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON="${LAArch64RunsOnJson}" \
      "${PREFLIGHT_SCRIPT}" --workflow "${WORKFLOW_FILE}"
  fi

  echo "[DARWIN-EVIDENCE-GH] Dispatch workflow: ${WORKFLOW_FILE} (ref=${LRef}, head=${LHeadSha}, mode=${LRunnerMode})"
  echo "[DARWIN-EVIDENCE-GH] x64 runs-on: ${LX64RunsOnJson}"
  echo "[DARWIN-EVIDENCE-GH] aarch64 runs-on: ${LAArch64RunsOnJson}"
  LDispatchEpoch="$(date +%s)"
  LDispatchArgs=(
    --ref "${LRef}"
    -f "x64_runs_on_json=${LX64RunsOnJson}"
    -f "aarch64_runs_on_json=${LAArch64RunsOnJson}"
  )
    if ! LDispatchOutput="$(gh workflow run "${WORKFLOW_FILE}" -R "${LRepo}" "${LDispatchArgs[@]}" 2>&1)"; then
    echo "${LDispatchOutput}"
    if printf '%s' "${LDispatchOutput}" | tr '[:upper:]' '[:lower:]' | grep -q '404'; then
      echo "[DARWIN-EVIDENCE-GH] workflow_dispatch is unavailable for this workflow/ref right now."
      echo "[DARWIN-EVIDENCE-GH] If the workflow file is not on the default branch yet, use the branch push trigger or pass an existing run-id."
      exit 24
    fi
    exit 1
  fi
  if [[ -n "${LDispatchOutput}" ]]; then
    echo "${LDispatchOutput}"
  fi

  for ((LTry = 1; LTry <= LPollMaxTries; LTry++)); do
    LRunId="$(find_latest_run_id_for_dispatch "${LHeadSha}" "${LRef}" "${LDispatchEpoch}")"
    if [[ -n "${LRunId}" ]]; then
      break
    fi
    sleep "${LPollSeconds}"
  done
else
  echo "[DARWIN-EVIDENCE-GH] Reuse existing workflow run: ${LRunId}"
fi

if [[ -z "${LRunId}" ]]; then
  echo "[DARWIN-EVIDENCE-GH] Failed to locate workflow run id"
  exit 1
fi

echo "[DARWIN-EVIDENCE-GH] Watching run: ${LRunId}"
wait_for_run_completion "${LRunId}" "${LPollSeconds}" "${LPollMaxTries}" || {
  LWaitRc=$?
  exit "${LWaitRc}"
}

LRunUrl=""
gh_api_retry_into LRunUrl "repos/${LRepo}/actions/runs/${LRunId}" || true
if [[ -n "${LRunUrl}" ]]; then
  LRunUrl="$(python3 - "${LRunUrl}" <<'PY'
import json
import sys

raw = sys.argv[1].strip()
if not raw:
    sys.exit(0)
obj = json.loads(raw)
print(obj.get("html_url", "") or "")
PY
)"
fi

LTempDir="$(mktemp -d)"
cleanup() {
  rm -rf "${LTempDir}"
}
trap cleanup EXIT

mkdir -p "${BATCH_DIR}" "${BATCH_DOWNLOAD_DIR}"

echo "[DARWIN-EVIDENCE-GH] Download artifact: ${ARTIFACT_X64}"
gh run download "${LRunId}" -R "${LRepo}" -n "${ARTIFACT_X64}" -D "${LTempDir}"
echo "[DARWIN-EVIDENCE-GH] Download artifact: ${ARTIFACT_AARCH64}"
gh run download "${LRunId}" -R "${LRepo}" -n "${ARTIFACT_AARCH64}" -D "${LTempDir}"

cp -a "${LTempDir}/." "${BATCH_DOWNLOAD_DIR}/"
echo "[DARWIN-EVIDENCE-GH] Batch artifact snapshot: ${BATCH_DOWNLOAD_DIR}"

LExpectedSourceHead="$(resolve_expected_source_head)"
if [[ "${SIMD_DARWIN_EVIDENCE_SKIP_SOURCE_HEAD_CHECK:-0}" != "1" && -n "${LExpectedSourceHead}" ]]; then
  verify_downloaded_source_head "${LTempDir}" "${LExpectedSourceHead}"
else
  echo "[DARWIN-EVIDENCE-GH] SKIP source head verification"
fi

LImportDest="${SIMD_DARWIN_EVIDENCE_IMPORT_DEST:-${ROOT}/fixtures/darwin-native-evidence}"
if [[ ! -f "${IMPORT_SCRIPT}" ]]; then
  echo "[DARWIN-EVIDENCE-GH] Missing import script: ${IMPORT_SCRIPT}"
  exit 2
fi

echo "[DARWIN-EVIDENCE-GH] Import Darwin native evidence into: ${LImportDest}"
SIMD_DARWIN_NATIVE_EVIDENCE_IMPORT_DEST="${LImportDest}" \
  bash "${IMPORT_SCRIPT}" "${LTempDir}"

echo "[DARWIN-EVIDENCE-GH] Verify imported Darwin native evidence"
SIMD_DARWIN_NATIVE_EVIDENCE_ROOT="${LImportDest}" \
  bash "${ROOT}/BuildOrTest.sh" verify-darwin-native-evidence

copy_if_distinct "${CANONICAL_VERIFY_TXT}" "${BATCH_VERIFY_TXT}"
copy_if_distinct "${CANONICAL_VERIFY_JSON}" "${BATCH_VERIFY_JSON}"

echo "[DARWIN-EVIDENCE-GH] Run freeze-status with Darwin native evidence required"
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

cat > "${BATCH_SUMMARY_MD}" <<EOF
# SIMD Darwin Native GH Closeout

- Batch: ${BATCH_ID}
- Repo: ${LRepo}
- Workflow: ${WORKFLOW_FILE}
- Run ID: ${LRunId}
- Run URL: ${LRunUrl:-N/A}
- Artifact x86_64: ${ARTIFACT_X64}
- Artifact aarch64: ${ARTIFACT_AARCH64}
- Runner mode: ${LRunnerMode}
- x64 runs-on JSON: ${LX64RunsOnJson}
- aarch64 runs-on JSON: ${LAArch64RunsOnJson}
- Batch artifact snapshot: ${BATCH_DOWNLOAD_DIR}
- Import root: ${LImportDest}
- Verify text: ${BATCH_VERIFY_TXT}
- Verify json: ${BATCH_VERIFY_JSON}
- Freeze json: ${BATCH_FREEZE_JSON}
EOF

echo "[DARWIN-EVIDENCE-GH] OK"
echo "[DARWIN-EVIDENCE-GH] batch=${BATCH_ID}"
echo "[DARWIN-EVIDENCE-GH] summary=${BATCH_SUMMARY_MD}"

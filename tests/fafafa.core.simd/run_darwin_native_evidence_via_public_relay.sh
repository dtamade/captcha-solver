#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${ROOT}/../.." && pwd)"
PREPARE_SCRIPT="${ROOT}/prepare_darwin_public_relay_worktree.sh"
GH_EVIDENCE_SCRIPT="${ROOT}/run_darwin_native_evidence_via_github_actions.sh"
WORKFLOW_FILE="${SIMD_DARWIN_EVIDENCE_WORKFLOW_FILE:-simd-macos-runtime-evidence.yml}"
WORKFLOW_NAME="${SIMD_DARWIN_EVIDENCE_WORKFLOW_NAME:-SIMD macOS Runtime Evidence}"
PREFLIGHT_ONLY=0
BATCH_ID_DEFAULT="SIMD-DARWIN-$(date '+%Y%m%d')-relay-001"
BATCH_ID="${BATCH_ID_DEFAULT}"
RELAY_REPO_PATH_INPUT=""
RELAY_REPO_SLUG_INPUT=""
SOURCE_REF_INPUT=""
BRANCH_INPUT=""
RELAY_REPO_PATH=""
RELAY_REPO_SLUG=""
SOURCE_REF=""
BRANCH_NAME=""
SOURCE_HEAD_SHA=""
RELAY_HEAD_SHA=""
WORKTREE_DIR=""
KEEP_WORKTREE="${SIMD_DARWIN_PUBLIC_RELAY_KEEP_WORKTREE:-0}"
DELETE_REMOTE_BRANCH="${SIMD_DARWIN_PUBLIC_RELAY_DELETE_REMOTE_BRANCH:-0}"
POLL_SECONDS="${SIMD_DARWIN_PUBLIC_RELAY_POLL_SECONDS:-5}"
POLL_MAX_TRIES="${SIMD_DARWIN_PUBLIC_RELAY_POLL_MAX_TRIES:-60}"
RUN_SUCCEEDED=0
REMOTE_BRANCH_PUSHED=0
LOCAL_WORKTREE_READY=0
LOCAL_BRANCH_READY=0
GH_RETRY_LAST_ERROR=""

print_usage() {
  cat <<EOF
Usage: $0 [--preflight-only] [batch-id] [relay-repo-path] [relay-repo-slug] [source-ref] [branch]

Automate the Darwin public relay path:
1. prepare a disposable relay worktree with a committed fafafa.core snapshot
2. push that relay branch to a public GitHub repository
3. wait for the macOS workflow run to appear
4. reuse the existing darwin-evidence-via-gh importer/verifier/freeze chain

Environment:
  SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1      Required. Acknowledge public publication.
  SIMD_DARWIN_PUBLIC_RELAY_REPO_PATH            Local checkout path of the public relay repository
  SIMD_DARWIN_PUBLIC_RELAY_REPO                 Relay repo slug owner/name
  SIMD_DARWIN_PUBLIC_RELAY_SOURCE_REF           Source ref to export (default: HEAD)
  SIMD_DARWIN_PUBLIC_RELAY_BRANCH               Relay branch override
  SIMD_DARWIN_PUBLIC_RELAY_WORKTREE_DIR         Worktree path override
  SIMD_DARWIN_PUBLIC_RELAY_KEEP_WORKTREE=1      Keep local relay worktree/branch after exit
  SIMD_DARWIN_PUBLIC_RELAY_DELETE_REMOTE_BRANCH=1
                                                Delete pushed remote relay branch after success
  SIMD_DARWIN_PUBLIC_RELAY_POLL_SECONDS         Run-id poll interval in seconds (default: 5)
  SIMD_DARWIN_PUBLIC_RELAY_POLL_MAX_TRIES       Run-id poll retries (default: 60)
  SIMD_DARWIN_EVIDENCE_WORKFLOW_FILE            Workflow file name (default: simd-macos-runtime-evidence.yml)
  SIMD_DARWIN_EVIDENCE_WORKFLOW_NAME            Workflow display name (default: SIMD macOS Runtime Evidence)
EOF
}

require_cmd() {
  local aCmd

  aCmd="${1:-}"
  if ! command -v "${aCmd}" >/dev/null 2>&1; then
    echo "[DARWIN-PUBLIC-RELAY] Missing command: ${aCmd}"
    exit 2
  fi
}

validate_repo_slug() {
  local aRepo

  aRepo="${1:-}"
  [[ "${aRepo}" =~ ^[^[:space:]/]+/[^[:space:]/]+$ ]]
}

resolve_repo_slug_from_remote() {
  local aRepoPath
  local LRemoteUrl

  aRepoPath="${1:-}"
  LRemoteUrl="$(git -C "${aRepoPath}" remote get-url origin 2>/dev/null || true)"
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

resolve_default_branch_name() {
  local aShortSha

  aShortSha="${1:-}"
  printf 'simd-darwin-relay-%s-%s\n' "${aShortSha}" "$(date '+%Y%m%d%H%M%S')"
}

resolve_worktree_dir() {
  if [[ -n "${SIMD_DARWIN_PUBLIC_RELAY_WORKTREE_DIR:-}" ]]; then
    printf '%s\n' "${SIMD_DARWIN_PUBLIC_RELAY_WORKTREE_DIR}"
    return 0
  fi

  mktemp -d "${TMPDIR:-/tmp}/simd-darwin-public-relay.XXXXXX"
}

check_workflow_branch_contract() {
  if ! grep -F 'simd-darwin-relay-*' "${REPO_ROOT}/.github/workflows/${WORKFLOW_FILE}" >/dev/null 2>&1; then
    echo "[DARWIN-PUBLIC-RELAY] Workflow push.branches must include simd-darwin-relay-* before public relay automation can work."
    exit 2
  fi
}

resolve_inputs() {
  local LShortSha

  RELAY_REPO_PATH="${RELAY_REPO_PATH_INPUT:-${SIMD_DARWIN_PUBLIC_RELAY_REPO_PATH:-}}"
  RELAY_REPO_SLUG="${RELAY_REPO_SLUG_INPUT:-${SIMD_DARWIN_PUBLIC_RELAY_REPO:-}}"
  SOURCE_REF="${SOURCE_REF_INPUT:-${SIMD_DARWIN_PUBLIC_RELAY_SOURCE_REF:-HEAD}}"

  if [[ -z "${RELAY_REPO_PATH}" ]]; then
    echo "[DARWIN-PUBLIC-RELAY] Missing relay repo path."
    echo "[DARWIN-PUBLIC-RELAY] Provide it as argument 2 or SIMD_DARWIN_PUBLIC_RELAY_REPO_PATH."
    exit 2
  fi
  if [[ ! -d "${RELAY_REPO_PATH}/.git" && ! -f "${RELAY_REPO_PATH}/.git" ]]; then
    echo "[DARWIN-PUBLIC-RELAY] Not a git repository: ${RELAY_REPO_PATH}"
    exit 2
  fi
  if ! git -C "${RELAY_REPO_PATH}" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo "[DARWIN-PUBLIC-RELAY] Not a usable relay work tree: ${RELAY_REPO_PATH}"
    exit 2
  fi

  if [[ -z "${RELAY_REPO_SLUG}" ]]; then
    RELAY_REPO_SLUG="$(resolve_repo_slug_from_remote "${RELAY_REPO_PATH}" 2>/dev/null || true)"
  fi
  if [[ -z "${RELAY_REPO_SLUG}" ]]; then
    echo "[DARWIN-PUBLIC-RELAY] Missing relay repo slug."
    echo "[DARWIN-PUBLIC-RELAY] Provide it as argument 3 or SIMD_DARWIN_PUBLIC_RELAY_REPO."
    exit 2
  fi
  if ! validate_repo_slug "${RELAY_REPO_SLUG}"; then
    echo "[DARWIN-PUBLIC-RELAY] Invalid relay repo slug: ${RELAY_REPO_SLUG}"
    exit 2
  fi

  if ! git -C "${REPO_ROOT}" rev-parse "${SOURCE_REF}^{commit}" >/dev/null 2>&1; then
    echo "[DARWIN-PUBLIC-RELAY] Unknown source ref: ${SOURCE_REF}"
    exit 2
  fi

  SOURCE_HEAD_SHA="$(git -C "${REPO_ROOT}" rev-parse "${SOURCE_REF}^{commit}")"
  LShortSha="$(printf '%s' "${SOURCE_HEAD_SHA}" | cut -c1-12)"
  BRANCH_NAME="${BRANCH_INPUT:-${SIMD_DARWIN_PUBLIC_RELAY_BRANCH:-$(resolve_default_branch_name "${LShortSha}")}}"
}

preflight() {
  local LRepoJson
  local LActionsJson

  if [[ "${SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH:-0}" != "1" ]]; then
    echo "[DARWIN-PUBLIC-RELAY] Refuse run: set SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1 only after confirming public publication is acceptable."
    exit 2
  fi

  require_cmd bash
  require_cmd git
  require_cmd gh
  require_cmd python3
  require_cmd mktemp

  if [[ ! -f "${PREPARE_SCRIPT}" ]]; then
    echo "[DARWIN-PUBLIC-RELAY] Missing prepare helper: ${PREPARE_SCRIPT}"
    exit 2
  fi
  if [[ ! -f "${GH_EVIDENCE_SCRIPT}" ]]; then
    echo "[DARWIN-PUBLIC-RELAY] Missing GH evidence helper: ${GH_EVIDENCE_SCRIPT}"
    exit 2
  fi
  if [[ ! -f "${REPO_ROOT}/.github/workflows/${WORKFLOW_FILE}" ]]; then
    echo "[DARWIN-PUBLIC-RELAY] Missing workflow file: ${REPO_ROOT}/.github/workflows/${WORKFLOW_FILE}"
    exit 2
  fi

  if ! gh auth status >/dev/null 2>&1; then
    echo "[DARWIN-PUBLIC-RELAY] gh auth required"
    exit 2
  fi

  resolve_inputs
  check_workflow_branch_contract

  LRepoJson=""
  gh_api_retry_into LRepoJson "repos/${RELAY_REPO_SLUG}" || true
  if [[ -z "${LRepoJson}" ]]; then
    echo "[DARWIN-PUBLIC-RELAY] Failed to inspect relay repo: ${RELAY_REPO_SLUG}"
    echo "[DARWIN-PUBLIC-RELAY] gh api error: ${GH_RETRY_LAST_ERROR:-unknown error}"
    exit 2
  fi

  LActionsJson=""
  gh_api_retry_into LActionsJson "repos/${RELAY_REPO_SLUG}/actions/permissions" || true
  if [[ -z "${LActionsJson}" ]]; then
    echo "[DARWIN-PUBLIC-RELAY] Failed to inspect relay Actions permissions: ${RELAY_REPO_SLUG}"
    echo "[DARWIN-PUBLIC-RELAY] gh api error: ${GH_RETRY_LAST_ERROR:-unknown error}"
    exit 2
  fi

  echo "[DARWIN-PUBLIC-RELAY] PRECHECK OK"
  echo "[DARWIN-PUBLIC-RELAY] relay_repo_path=${RELAY_REPO_PATH}"
  echo "[DARWIN-PUBLIC-RELAY] relay_repo=${RELAY_REPO_SLUG}"
  echo "[DARWIN-PUBLIC-RELAY] source_ref=${SOURCE_REF}"
  echo "[DARWIN-PUBLIC-RELAY] source_head_sha=${SOURCE_HEAD_SHA}"
  echo "[DARWIN-PUBLIC-RELAY] branch=${BRANCH_NAME}"
  echo "[DARWIN-PUBLIC-RELAY] workflow=${WORKFLOW_FILE}"
}

find_latest_push_run_id() {
  local aBranchName
  local aRelayHeadSha
  local aPushEpoch
  local LJson

  aBranchName="${1:-}"
  aRelayHeadSha="${2:-}"
  aPushEpoch="${3:-0}"

  LJson=""
  if ! gh_api_retry_into LJson "repos/${RELAY_REPO_SLUG}/actions/runs?per_page=50&branch=${aBranchName}"; then
    return 0
  fi

  python3 - "${WORKFLOW_FILE}" "${WORKFLOW_NAME}" "${aRelayHeadSha}" "${aPushEpoch}" "${LJson}" <<'PY'
import json
import sys
from datetime import datetime

workflow_file = sys.argv[1].strip()
workflow_name = sys.argv[2].strip()
relay_head_sha = sys.argv[3].strip().lower()
push_epoch = int(sys.argv[4] or "0")
raw = sys.argv[5].strip()
if not raw:
    sys.exit(0)

obj = json.loads(raw)
rows = obj.get("workflow_runs", [])
best = None

def to_epoch(value: str) -> int:
    if not value:
        return 0
    try:
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        return int(datetime.fromisoformat(value).timestamp())
    except Exception:
        return 0

for row in rows:
    if row.get("event") != "push":
        continue
    row_sha = str(row.get("head_sha") or row.get("headSha") or "").strip().lower()
    row_name = str(row.get("name") or "").strip()
    row_path = str(row.get("path") or "").strip()
    row_epoch = to_epoch(str(row.get("created_at") or row.get("createdAt") or "").strip())
    run_id = row.get("databaseId") or row.get("id")
    if run_id is None:
        continue

    if workflow_name and row_name != workflow_name and workflow_file not in row_path:
        continue
    if relay_head_sha and row_sha != relay_head_sha:
        continue
    if push_epoch > 0 and row_epoch < push_epoch - 10:
        continue

    candidate = (-row_epoch, int(run_id))
    if best is None or candidate < best:
        best = candidate

if best is not None:
    print(best[1])
PY
}

cleanup() {
  local LExitCode

  LExitCode=$?

  if [[ "${DELETE_REMOTE_BRANCH}" == "1" && "${RUN_SUCCEEDED}" == "1" && "${REMOTE_BRANCH_PUSHED}" == "1" ]]; then
    git -C "${RELAY_REPO_PATH}" push origin --delete "${BRANCH_NAME}" >/dev/null 2>&1 || true
  fi

  if [[ "${KEEP_WORKTREE}" != "1" && "${LOCAL_WORKTREE_READY}" == "1" ]]; then
    git -C "${RELAY_REPO_PATH}" worktree remove --force "${WORKTREE_DIR}" >/dev/null 2>&1 || true
  fi
  if [[ "${KEEP_WORKTREE}" != "1" && "${LOCAL_BRANCH_READY}" == "1" ]]; then
    git -C "${RELAY_REPO_PATH}" branch -D "${BRANCH_NAME}" >/dev/null 2>&1 || true
  fi

  exit "${LExitCode}"
}

if [[ "${1:-}" == "--preflight-only" ]]; then
  PREFLIGHT_ONLY=1
  shift
fi

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  print_usage
  exit 0
fi

if [[ -n "${1:-}" ]]; then
  BATCH_ID="${1}"
  shift
fi
RELAY_REPO_PATH_INPUT="${1:-}"
RELAY_REPO_SLUG_INPUT="${2:-}"
SOURCE_REF_INPUT="${3:-}"
BRANCH_INPUT="${4:-}"

preflight
if [[ "${PREFLIGHT_ONLY}" == "1" ]]; then
  exit 0
fi

WORKTREE_DIR="$(resolve_worktree_dir)"
trap cleanup EXIT

echo "[DARWIN-PUBLIC-RELAY] Prepare relay worktree"
SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1 \
  bash "${PREPARE_SCRIPT}" "${RELAY_REPO_PATH}" "${WORKTREE_DIR}" "${SOURCE_REF}" "${BRANCH_NAME}" >/dev/null
LOCAL_WORKTREE_READY=1
LOCAL_BRANCH_READY=1
RELAY_HEAD_SHA="$(git -C "${WORKTREE_DIR}" rev-parse HEAD)"

echo "[DARWIN-PUBLIC-RELAY] Push relay branch: repo=${RELAY_REPO_SLUG} branch=${BRANCH_NAME}"
git -C "${WORKTREE_DIR}" push -u origin "${BRANCH_NAME}"
REMOTE_BRANCH_PUSHED=1

LPushEpoch="$(date +%s)"
LRunId=""
for ((LTry = 1; LTry <= POLL_MAX_TRIES; LTry++)); do
  LRunId="$(find_latest_push_run_id "${BRANCH_NAME}" "${RELAY_HEAD_SHA}" "${LPushEpoch}")"
  if [[ -n "${LRunId}" ]]; then
    break
  fi
  sleep "${POLL_SECONDS}"
done

if [[ -z "${LRunId}" ]]; then
  echo "[DARWIN-PUBLIC-RELAY] Failed to discover workflow run id after push."
  echo "[DARWIN-PUBLIC-RELAY] repo=${RELAY_REPO_SLUG} branch=${BRANCH_NAME} head=${RELAY_HEAD_SHA}"
  exit 1
fi

echo "[DARWIN-PUBLIC-RELAY] Workflow run detected: ${LRunId}"
SIMD_DARWIN_EVIDENCE_REPO="${RELAY_REPO_SLUG}" \
SIMD_DARWIN_EVIDENCE_EXPECT_SOURCE_HEAD="${SOURCE_HEAD_SHA}" \
SIMD_DARWIN_EVIDENCE_PREFLIGHT=0 \
  bash "${GH_EVIDENCE_SCRIPT}" "${BATCH_ID}" "${LRunId}"
RUN_SUCCEEDED=1

echo "[DARWIN-PUBLIC-RELAY] OK"
echo "[DARWIN-PUBLIC-RELAY] batch=${BATCH_ID}"
echo "[DARWIN-PUBLIC-RELAY] relay_repo=${RELAY_REPO_SLUG}"
echo "[DARWIN-PUBLIC-RELAY] branch=${BRANCH_NAME}"
echo "[DARWIN-PUBLIC-RELAY] run_id=${LRunId}"

#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
EXPORT_SCRIPT="${SCRIPT_DIR}/export_darwin_public_relay_snapshot.sh"
RELAY_REPO="${1:-}"
WORKTREE_DIR="${2:-}"
SOURCE_REF="${3:-HEAD}"
BRANCH_NAME_INPUT="${4:-}"
AUTO_COMMIT="${SIMD_DARWIN_RELAY_AUTO_COMMIT:-1}"
WORKTREE_CREATED=0
BRANCH_CREATED=0
TMP_EXPORT_DIR=""
SOURCE_BRANCH_HINT=""

print_usage() {
  cat <<'EOF'
Usage: prepare_darwin_public_relay_worktree.sh <relay-repo-path> <worktree-dir> [source-ref] [branch-name]

Prepare a disposable relay worktree for pushing a committed fafafa.core snapshot
into a public GitHub repository without touching the relay repo's primary
working tree.

The script:
- creates a new git worktree on a fresh branch
- exports the requested fafafa.core committed snapshot into that worktree
- stages the relay snapshot
- by default creates a local commit but does not push
- if branch-name is omitted, defaults to the source branch name when available,
  so the exported `simd-macos-runtime-evidence.yml` push trigger can fire

Environment:
  SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1  Acknowledge that this prepares a
                                            committed source snapshot for a
                                            public GitHub relay repository
  SIMD_DARWIN_RELAY_AUTO_COMMIT=1|0         Create local commit in relay worktree (default: 1)
  SIMD_DARWIN_RELAY_COMMIT_MESSAGE          Override local commit message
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

require_public_publish_ack() {
  if [[ "${SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH:-0}" == "1" ]]; then
    return 0
  fi

  echo "[DARWIN-PUBLIC-RELAY] Refuse prepare: this helper stages a committed snapshot intended for a public GitHub repository."
  echo "[DARWIN-PUBLIC-RELAY] Re-run with SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1 only after confirming public publication is acceptable."
  exit 2
}

cleanup_on_error() {
  local LExitCode

  LExitCode=$?
  if [[ "${LExitCode}" -eq 0 ]]; then
    return 0
  fi

  if [[ -n "${TMP_EXPORT_DIR}" && -d "${TMP_EXPORT_DIR}" ]]; then
    rm -rf "${TMP_EXPORT_DIR}"
  fi

  if [[ "${WORKTREE_CREATED}" == "1" ]]; then
    git -C "${RELAY_REPO}" worktree remove --force "${WORKTREE_DIR}" >/dev/null 2>&1 || true
  fi
  if [[ "${BRANCH_CREATED}" == "1" ]]; then
    git -C "${RELAY_REPO}" branch -D "${BRANCH_NAME}" >/dev/null 2>&1 || true
  fi
  exit "${LExitCode}"
}
trap cleanup_on_error EXIT

if [[ -z "${RELAY_REPO}" || -z "${WORKTREE_DIR}" || "${RELAY_REPO}" == "-h" || "${RELAY_REPO}" == "--help" ]]; then
  print_usage
  exit 0
fi

require_cmd git
require_cmd bash
require_cmd rm
require_cmd cp
require_cmd mktemp

if [[ ! -f "${EXPORT_SCRIPT}" ]]; then
  echo "[DARWIN-PUBLIC-RELAY] Missing export helper: ${EXPORT_SCRIPT}"
  exit 2
fi

if [[ ! -d "${RELAY_REPO}/.git" && ! -f "${RELAY_REPO}/.git" ]]; then
  echo "[DARWIN-PUBLIC-RELAY] Not a git repository: ${RELAY_REPO}"
  exit 2
fi

if ! git -C "${RELAY_REPO}" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "[DARWIN-PUBLIC-RELAY] Not a usable git work tree: ${RELAY_REPO}"
  exit 2
fi

if ! git -C "${REPO_ROOT}" rev-parse "${SOURCE_REF}^{commit}" >/dev/null 2>&1; then
  echo "[DARWIN-PUBLIC-RELAY] Unknown source ref: ${SOURCE_REF}"
  exit 2
fi

require_public_publish_ack

resolve_source_branch_hint() {
  local LBranch

  LBranch="$(git -C "${REPO_ROOT}" rev-parse --abbrev-ref "${SOURCE_REF}" 2>/dev/null || true)"
  if [[ -n "${LBranch}" && "${LBranch}" != "HEAD" ]]; then
    printf '%s\n' "${LBranch}"
    return 0
  fi

  if [[ "${SOURCE_REF}" == "HEAD" ]]; then
    LBranch="$(git -C "${REPO_ROOT}" branch --show-current 2>/dev/null || true)"
    if [[ -n "${LBranch}" ]]; then
      printf '%s\n' "${LBranch}"
      return 0
    fi
  fi

  return 1
}

SOURCE_HEAD_SHA="$(git -C "${REPO_ROOT}" rev-parse "${SOURCE_REF}^{commit}")"
SHORT_SHA="$(printf '%s' "${SOURCE_HEAD_SHA}" | cut -c1-12)"
SOURCE_BRANCH_HINT="$(resolve_source_branch_hint || true)"
BRANCH_NAME="${BRANCH_NAME_INPUT:-${SOURCE_BRANCH_HINT:-simd-darwin-relay-${SHORT_SHA}}}"
COMMIT_MESSAGE="${SIMD_DARWIN_RELAY_COMMIT_MESSAGE:-relay: darwin snapshot ${SHORT_SHA}}"

if git -C "${RELAY_REPO}" show-ref --verify --quiet "refs/heads/${BRANCH_NAME}"; then
  echo "[DARWIN-PUBLIC-RELAY] Branch already exists in relay repo: ${BRANCH_NAME}"
  exit 2
fi

if [[ -e "${WORKTREE_DIR}" ]]; then
  if [[ ! -d "${WORKTREE_DIR}" ]]; then
    echo "[DARWIN-PUBLIC-RELAY] Worktree path exists and is not a directory: ${WORKTREE_DIR}"
    exit 2
  fi
  if find "${WORKTREE_DIR}" -mindepth 1 -print -quit | grep -q .; then
    echo "[DARWIN-PUBLIC-RELAY] Worktree path must be empty: ${WORKTREE_DIR}"
    exit 2
  fi
else
  mkdir -p "${WORKTREE_DIR}"
fi

echo "[DARWIN-PUBLIC-RELAY] Create worktree: repo=${RELAY_REPO} branch=${BRANCH_NAME} dir=${WORKTREE_DIR}"
git -C "${RELAY_REPO}" worktree add -b "${BRANCH_NAME}" "${WORKTREE_DIR}"
WORKTREE_CREATED=1
BRANCH_CREATED=1

TMP_EXPORT_DIR="$(mktemp -d "${TMPDIR:-/tmp}/simd-darwin-relay-worktree.XXXXXX")"
bash "${EXPORT_SCRIPT}" "${TMP_EXPORT_DIR}" "${SOURCE_REF}" >/dev/null

git -C "${WORKTREE_DIR}" rm -rf . >/dev/null 2>&1 || true
git -C "${WORKTREE_DIR}" clean -fdx >/dev/null 2>&1 || true
cp -a "${TMP_EXPORT_DIR}/." "${WORKTREE_DIR}/"
rm -rf "${TMP_EXPORT_DIR}"
TMP_EXPORT_DIR=""

git -C "${WORKTREE_DIR}" add -A

if [[ "${AUTO_COMMIT}" == "1" ]]; then
  git -C "${WORKTREE_DIR}" commit -m "${COMMIT_MESSAGE}" >/dev/null
  echo "[DARWIN-PUBLIC-RELAY] Local relay commit created"
else
  echo "[DARWIN-PUBLIC-RELAY] SKIP local commit (SIMD_DARWIN_RELAY_AUTO_COMMIT=0)"
fi

echo "[DARWIN-PUBLIC-RELAY] OK"
echo "[DARWIN-PUBLIC-RELAY] relay_repo=${RELAY_REPO}"
echo "[DARWIN-PUBLIC-RELAY] worktree_dir=${WORKTREE_DIR}"
echo "[DARWIN-PUBLIC-RELAY] branch=${BRANCH_NAME}"
if [[ -n "${SOURCE_BRANCH_HINT}" ]]; then
  echo "[DARWIN-PUBLIC-RELAY] source_branch_hint=${SOURCE_BRANCH_HINT}"
fi
echo "[DARWIN-PUBLIC-RELAY] source_head_sha=${SOURCE_HEAD_SHA}"
echo "[DARWIN-PUBLIC-RELAY] push_hint=git -C ${WORKTREE_DIR} push origin ${BRANCH_NAME}"

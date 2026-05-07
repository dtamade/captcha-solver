#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${ROOT}/../.." && pwd)"
IMPORT_CLOSEOUT_SCRIPT="${ROOT}/run_darwin_native_evidence_from_import.sh"
DEFAULT_BATCH_ID="SIMD-DARWIN-$(date '+%Y%m%d')-SSH"
BATCH_ID="${DEFAULT_BATCH_ID}"
FIRST_ARG="${1:-}"
BATCH_DIR="${SIMD_DARWIN_CLOSEOUT_BATCH_DIR:-${ROOT}/logs/darwin-closeout/${BATCH_ID}}"
BATCH_DOWNLOAD_DIR="${BATCH_DIR}/ssh-drop"
BATCH_REMOTE_META="${BATCH_DIR}/ssh_targets.txt"
REMOTE_LOG_DIR="${BATCH_DIR}/remote-logs"
REMOTE_TMP_BASE="${SIMD_DARWIN_EVIDENCE_REMOTE_TMP_BASE:-/tmp/simd-darwin-evidence}"

print_usage() {
  cat <<'EOF'
Usage: run_darwin_native_evidence_via_ssh.sh [batch-id] <ssh-target=remote-repo-root> [ssh-target=remote-repo-root...]

If no positional specs are provided, the script reads whitespace-separated specs from:
  SIMD_DARWIN_EVIDENCE_SSH_SPECS

Each spec must point to a macOS host that already has the fafafa.core repo at
the given remote-repo-root and whose HEAD matches the local HEAD. The script
collects native Darwin evidence remotely, copies the resulting evidence-* dirs
back via scp, then delegates to run_darwin_native_evidence_from_import.sh.
EOF
}

require_cmd() {
  local aCmd
  aCmd="${1:-}"
  if ! command -v "${aCmd}" >/dev/null 2>&1; then
    echo "[DARWIN-EVIDENCE-SSH] Missing command: ${aCmd}"
    exit 2
  fi
}

sanitize_label() {
  printf '%s' "${1:-unknown}" | tr '/:@ .' '_----'
}

if [[ "${FIRST_ARG}" == "-h" || "${FIRST_ARG}" == "--help" ]]; then
  print_usage
  exit 0
fi
if [[ -n "${FIRST_ARG}" && "${FIRST_ARG}" != *=* ]]; then
  BATCH_ID="${FIRST_ARG}"
  shift || true
fi
BATCH_DIR="${SIMD_DARWIN_CLOSEOUT_BATCH_DIR:-${ROOT}/logs/darwin-closeout/${BATCH_ID}}"
BATCH_DOWNLOAD_DIR="${BATCH_DIR}/ssh-drop"
BATCH_REMOTE_META="${BATCH_DIR}/ssh_targets.txt"
REMOTE_LOG_DIR="${BATCH_DIR}/remote-logs"

require_cmd bash
require_cmd git
require_cmd ssh
require_cmd scp

if [[ ! -f "${IMPORT_CLOSEOUT_SCRIPT}" ]]; then
  echo "[DARWIN-EVIDENCE-SSH] Missing import closeout script: ${IMPORT_CLOSEOUT_SCRIPT}"
  exit 2
fi

declare -a LSpecs
LSpecs=("$@")
if [[ "${#LSpecs[@]}" -eq 0 && -n "${SIMD_DARWIN_EVIDENCE_SSH_SPECS:-}" ]]; then
  read -r -a LSpecs <<< "${SIMD_DARWIN_EVIDENCE_SSH_SPECS}"
fi

if [[ "${#LSpecs[@]}" -eq 0 ]]; then
  echo "[DARWIN-EVIDENCE-SSH] Missing SSH target specs"
  print_usage
  exit 2
fi

LLocalHead="$(git -C "${REPO_ROOT}" rev-parse HEAD 2>/dev/null || true)"
if [[ -z "${LLocalHead}" ]]; then
  echo "[DARWIN-EVIDENCE-SSH] Failed to resolve local HEAD"
  exit 2
fi

mkdir -p "${BATCH_DIR}" "${BATCH_DOWNLOAD_DIR}" "${REMOTE_LOG_DIR}"
: > "${BATCH_REMOTE_META}"

for LSpec in "${LSpecs[@]}"; do
  if [[ "${LSpec}" != *=* ]]; then
    echo "[DARWIN-EVIDENCE-SSH] Invalid spec (expect ssh-target=remote-repo-root): ${LSpec}"
    exit 2
  fi

  LTarget="${LSpec%%=*}"
  LRemoteRoot="${LSpec#*=}"
  if [[ -z "${LTarget}" || -z "${LRemoteRoot}" ]]; then
    echo "[DARWIN-EVIDENCE-SSH] Invalid spec (empty target/root): ${LSpec}"
    exit 2
  fi

  LLabel="$(sanitize_label "${LTarget}")"
  LRemoteHead="$(ssh "${LTarget}" /bin/bash -s -- "${LRemoteRoot}" <<'EOF'
set -euo pipefail
cd "$1"
git rev-parse HEAD
EOF
)"
  if [[ "${LRemoteHead}" != "${LLocalHead}" ]]; then
    echo "[DARWIN-EVIDENCE-SSH] Refuse remote collection: HEAD mismatch"
    echo "[DARWIN-EVIDENCE-SSH] target=${LTarget} local=${LLocalHead} remote=${LRemoteHead:-<empty>}"
    exit 2
  fi

  read -r LRemoteCpu LRemoteOs < <(ssh "${LTarget}" /bin/bash -s -- "${LRemoteRoot}" <<'EOF'
set -euo pipefail
cd "$1"
printf '%s %s\n' \
  "$(fpc -iTP 2>/dev/null | tr '[:upper:]' '[:lower:]')" \
  "$(fpc -iTO 2>/dev/null | tr '[:upper:]' '[:lower:]')"
EOF
)
  if [[ "${LRemoteOs}" != "darwin" ]]; then
    echo "[DARWIN-EVIDENCE-SSH] Target is not a Darwin host: target=${LTarget} cpu=${LRemoteCpu:-unknown} os=${LRemoteOs:-unknown}"
    exit 2
  fi

  case "${LRemoteCpu}" in
    x86_64|amd64)
      LArch="x86_64"
      ;;
    aarch64|arm64)
      LArch="aarch64"
      ;;
    *)
      echo "[DARWIN-EVIDENCE-SSH] Unsupported Darwin target CPU: target=${LTarget} cpu=${LRemoteCpu:-unknown}"
      exit 2
      ;;
  esac

  LRemoteOutputRoot="${REMOTE_TMP_BASE}/${BATCH_ID}-${LArch}"
  LRemoteLog="${REMOTE_LOG_DIR}/${LLabel}-${LArch}.log"
  echo "${LTarget} ${LArch} ${LRemoteRoot}" >> "${BATCH_REMOTE_META}"

  ssh "${LTarget}" /bin/bash -s -- "${LRemoteRoot}" "${LRemoteOutputRoot}" "${FAFAFA_BUILD_MODE:-Release}" <<'EOF' 2>&1 | tee "${LRemoteLog}"
set -euo pipefail
cd "$1"
rm -rf "$2"
mkdir -p "$2"
FAFAFA_BUILD_MODE="$3" SIMD_OUTPUT_ROOT="$2" bash tests/fafafa.core.simd/BuildOrTest.sh evidence-darwin-native
EOF

  LRemoteArtifactDir="$(ssh "${LTarget}" /bin/bash -s -- "${LRemoteOutputRoot}" <<'EOF'
set -euo pipefail
find "$1/logs" -maxdepth 1 -mindepth 1 -type d -name 'evidence-darwin-native-*' | sort | tail -n 1
EOF
)"
  if [[ -z "${LRemoteArtifactDir}" ]]; then
    echo "[DARWIN-EVIDENCE-SSH] Missing remote evidence directory: target=${LTarget} output_root=${LRemoteOutputRoot}"
    exit 1
  fi

  echo "[DARWIN-EVIDENCE-SSH] Copy remote evidence: ${LTarget}:${LRemoteArtifactDir}"
  scp -rq "${LTarget}:${LRemoteArtifactDir}" "${BATCH_DOWNLOAD_DIR}/"
done

SIMD_DARWIN_CLOSEOUT_BATCH_DIR="${BATCH_DIR}" \
SIMD_DARWIN_EVIDENCE_IMPORT_SOURCES="${BATCH_DOWNLOAD_DIR}" \
  bash "${IMPORT_CLOSEOUT_SCRIPT}" "${BATCH_ID}"

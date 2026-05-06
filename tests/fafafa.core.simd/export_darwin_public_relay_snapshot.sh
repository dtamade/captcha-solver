#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
DEST_DIR="${1:-}"
SOURCE_REF="${2:-HEAD}"
MANIFEST_FILE_BASENAME=".simd-darwin-relay-source.env"
README_FILE_BASENAME="DARWIN_PUBLIC_RELAY.md"

print_usage() {
  cat <<'EOF'
Usage: export_darwin_public_relay_snapshot.sh <dest-dir> [source-ref]

Export a committed fafafa.core snapshot for a public GitHub relay repo that can
run .github/workflows/simd-macos-runtime-evidence.yml on free public macOS
runners. The exported snapshot contains:

- the committed tree at [source-ref] (default: HEAD)
- .simd-darwin-relay-source.env with source_head_sha/source_ref metadata
- DARWIN_PUBLIC_RELAY.md with the recommended relay workflow

Environment:
  SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1  Acknowledge that this exports a
                                            committed source snapshot intended
                                            for a public GitHub repository

The destination directory must not already contain files.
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
  local aSourceOrigin

  aSourceOrigin="${1:-}"
  if [[ "${SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH:-0}" == "1" ]]; then
    return 0
  fi

  echo "[DARWIN-PUBLIC-RELAY] Refuse export: this helper writes a committed snapshot intended for a public GitHub repository."
  if [[ -n "${aSourceOrigin}" ]]; then
    echo "[DARWIN-PUBLIC-RELAY] source_origin=${aSourceOrigin}"
  fi
  echo "[DARWIN-PUBLIC-RELAY] Re-run with SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1 only after confirming public publication is acceptable."
  exit 2
}

if [[ -z "${DEST_DIR}" || "${DEST_DIR}" == "-h" || "${DEST_DIR}" == "--help" ]]; then
  print_usage
  exit 0
fi

require_cmd git
require_cmd tar

if ! git -C "${REPO_ROOT}" rev-parse "${SOURCE_REF}^{commit}" >/dev/null 2>&1; then
  echo "[DARWIN-PUBLIC-RELAY] Unknown source ref: ${SOURCE_REF}"
  exit 2
fi

SOURCE_HEAD_SHA="$(git -C "${REPO_ROOT}" rev-parse "${SOURCE_REF}^{commit}")"
SOURCE_REPO_ORIGIN="$(git -C "${REPO_ROOT}" remote get-url origin 2>/dev/null || true)"
SOURCE_REF_NAME="$(git -C "${REPO_ROOT}" rev-parse --abbrev-ref "${SOURCE_REF}" 2>/dev/null || true)"
if [[ -z "${SOURCE_REF_NAME}" || "${SOURCE_REF_NAME}" == "HEAD" ]]; then
  SOURCE_REF_NAME="${SOURCE_REF}"
fi

require_public_publish_ack "${SOURCE_REPO_ORIGIN}"

if [[ -e "${DEST_DIR}" ]]; then
  if [[ ! -d "${DEST_DIR}" ]]; then
    echo "[DARWIN-PUBLIC-RELAY] Destination exists and is not a directory: ${DEST_DIR}"
    exit 2
  fi
  if find "${DEST_DIR}" -mindepth 1 -print -quit | grep -q .; then
    echo "[DARWIN-PUBLIC-RELAY] Destination must be empty: ${DEST_DIR}"
    exit 2
  fi
else
  mkdir -p "${DEST_DIR}"
fi

TMP_ARCHIVE="$(mktemp "${TMPDIR:-/tmp}/simd-darwin-relay.XXXXXX.tar")"
cleanup() {
  rm -f "${TMP_ARCHIVE}"
}
trap cleanup EXIT

git -C "${REPO_ROOT}" archive --format=tar --output "${TMP_ARCHIVE}" "${SOURCE_REF}"
tar -xf "${TMP_ARCHIVE}" -C "${DEST_DIR}"

cat > "${DEST_DIR}/${MANIFEST_FILE_BASENAME}" <<EOF
source_repo_origin=${SOURCE_REPO_ORIGIN}
source_head_sha=${SOURCE_HEAD_SHA}
source_ref=${SOURCE_REF_NAME}
exported_at_utc=$(date -u '+%Y-%m-%dT%H:%M:%SZ')
EOF

cat > "${DEST_DIR}/${README_FILE_BASENAME}" <<EOF
# SIMD Darwin Public Relay Snapshot

- Source repo origin: ${SOURCE_REPO_ORIGIN:-N/A}
- Source ref: ${SOURCE_REF_NAME}
- Source head sha: ${SOURCE_HEAD_SHA}
- This snapshot contains the committed source tree, not only build artifacts.
- If the source repo is private, pushing this snapshot to a public relay repo will disclose source code.

## Recommended Flow

1. Push this snapshot to a public GitHub repository only after confirming publication is acceptable.
2. In that public repository, run \`.github/workflows/simd-macos-runtime-evidence.yml\`.
3. Record the workflow run id.
4. Back in the private/source repo, import the artifacts with:

\`\`\`bash
SIMD_DARWIN_EVIDENCE_REPO=<owner/public-repo> \\
FAFAFA_BUILD_MODE=Release \\
bash tests/fafafa.core.simd/BuildOrTest.sh darwin-evidence-via-gh SIMD-DARWIN-YYYYMMDD-001 <run-id>
\`\`\`

The private/source repo helper will verify that the downloaded Darwin evidence
still declares source_head_sha=${SOURCE_HEAD_SHA} before accepting it.
EOF

echo "[DARWIN-PUBLIC-RELAY] OK"
echo "[DARWIN-PUBLIC-RELAY] dest=${DEST_DIR}"
echo "[DARWIN-PUBLIC-RELAY] source_ref=${SOURCE_REF_NAME}"
echo "[DARWIN-PUBLIC-RELAY] source_head_sha=${SOURCE_HEAD_SHA}"

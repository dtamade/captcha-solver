#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
DEST_ROOT="${SIMD_DARWIN_NATIVE_EVIDENCE_IMPORT_DEST:-${ROOT}/fixtures/darwin-native-evidence}"
VERIFY_SCRIPT="${ROOT}/verify_darwin_native_evidence.py"
REQUESTED_ARCH="all"

print_usage() {
  cat <<'EOF'
Usage: import_darwin_native_evidence_artifacts.sh [--arch x86_64|aarch64|all] <source-dir> [source-dir...]

Import externally collected Darwin native evidence directories into:
- tests/fafafa.core.simd/fixtures/darwin-native-evidence

Each <source-dir> may be:
- a directory that directly matches evidence-darwin-native-x86_64-*
- a directory that directly matches evidence-darwin-native-aarch64-*
- a parent directory containing one or more evidence-darwin-native-x86_64-*/evidence-darwin-native-aarch64-* directories
- an already imported directory under tests/fafafa.core.simd/fixtures/darwin-native-evidence (import becomes a verify-only no-op)

After import, the script runs verify_darwin_native_evidence.py against the destination root.
EOF
}

require_dir() {
  local aDir
  aDir="${1:-}"
  if [[ -z "${aDir}" ]]; then
    echo "[DARWIN-IMPORT] Missing source directory"
    print_usage
    exit 2
  fi
  if [[ ! -d "${aDir}" ]]; then
    echo "[DARWIN-IMPORT] Missing source directory: ${aDir}"
    exit 2
  fi
}

resolve_dir_path() {
  local aDir
  aDir="${1:-}"
  require_dir "${aDir}"
  (
    cd "${aDir}"
    pwd -P
  )
}

paths_equal() {
  local aLeft
  local aRight
  aLeft="${1:-}"
  aRight="${2:-}"
  if [[ -z "${aLeft}" || -z "${aRight}" ]]; then
    return 1
  fi
  [[ "$(resolve_dir_path "${aLeft}")" == "$(resolve_dir_path "${aRight}")" ]]
}

resolve_latest_arch_dir() {
  local aArch
  local aSource
  local LSource
  local LBaseName
  local LCandidate
  local -a LMatches

  aArch="${1:-}"
  shift || true
  LMatches=()

  for aSource in "$@"; do
    require_dir "${aSource}"
    LSource="$(cd "${aSource}" && pwd)"
    LBaseName="$(basename "${LSource}")"
    if [[ "${LBaseName}" == evidence-darwin-native-${aArch}-* ]]; then
      LMatches+=("${LSource}")
      continue
    fi

    while IFS= read -r -d '' LCandidate; do
      LMatches+=("${LCandidate}")
    done < <(find "${LSource}" -type d -name "evidence-darwin-native-${aArch}-*" -print0 | sort -z)
  done

  if [[ "${#LMatches[@]}" -eq 0 ]]; then
    return 1
  fi

  printf '%s\n' "${LMatches[@]}" | sort | tail -n 1
}

verify_source_dir_integrity() {
  local aArch
  local aSourceDir
  local LResolvedSource
  local LSummary
  local LHeader
  local LStamp
  local LHeaderArch
  local LDirStamp

  aArch="${1:-}"
  aSourceDir="${2:-}"
  LResolvedSource="$(resolve_dir_path "${aSourceDir}")"
  LSummary="${LResolvedSource}/summary.md"
  LDirStamp="$(basename "${LResolvedSource}")"
  LDirStamp="${LDirStamp#evidence-darwin-native-${aArch}-}"

  if [[ ! -f "${LSummary}" ]]; then
    echo "[DARWIN-IMPORT] Missing summary.md in ${LResolvedSource}"
    exit 1
  fi
  if [[ ! -f "${LResolvedSource}/environment.txt" ]]; then
    echo "[DARWIN-IMPORT] Missing environment.txt in ${LResolvedSource}"
    exit 1
  fi
  if [[ ! -f "${LResolvedSource}/toolchain.txt" ]]; then
    echo "[DARWIN-IMPORT] Missing toolchain.txt in ${LResolvedSource}"
    exit 1
  fi
  if [[ ! -f "${LResolvedSource}/source_revision.txt" ]]; then
    echo "[DARWIN-IMPORT] Missing source_revision.txt in ${LResolvedSource}"
    exit 1
  fi

  LHeader="$(sed -n '1p' "${LSummary}")"
  if [[ ! "${LHeader}" =~ ^#\ SIMD\ Darwin\ Native\ Evidence\ \((x86_64|aarch64)-darwin\ /\ ([0-9]{8}-[0-9]{6})\)$ ]]; then
    echo "[DARWIN-IMPORT] Invalid summary header in ${LSummary}: ${LHeader}"
    exit 1
  fi
  LHeaderArch="${BASH_REMATCH[1]}"
  LStamp="${BASH_REMATCH[2]}"

  if [[ "${LHeaderArch}" != "${aArch}" ]]; then
    echo "[DARWIN-IMPORT] Summary arch mismatch in ${LSummary}: ${LHeaderArch} vs ${aArch}"
    exit 1
  fi
  if [[ "${LStamp}" != "${LDirStamp}" ]]; then
    echo "[DARWIN-IMPORT] Summary stamp mismatch in ${LSummary}: ${LStamp} vs ${LDirStamp}"
    exit 1
  fi
}

purge_arch_dirs() {
  local aArch
  local LExisting

  aArch="${1:-}"
  mkdir -p "${DEST_ROOT}"

  while IFS= read -r -d '' LExisting; do
    rm -rf "${LExisting}"
    echo "[DARWIN-IMPORT] remove: ${LExisting}"
  done < <(find "${DEST_ROOT}" -maxdepth 1 -mindepth 1 -type d -name "evidence-darwin-native-${aArch}-*" -print0 | sort -z)
}

copy_arch_dir() {
  local aArch
  local aSourceDir
  local LResolvedSource
  local LTargetDir

  aArch="${1:-}"
  aSourceDir="${2:-}"
  LResolvedSource="$(resolve_dir_path "${aSourceDir}")"
  LTargetDir="${DEST_ROOT}/$(basename "${LResolvedSource}")"

  verify_source_dir_integrity "${aArch}" "${LResolvedSource}"

  if [[ -d "${LTargetDir}" ]] && paths_equal "${LResolvedSource}" "${LTargetDir}"; then
    echo "[DARWIN-IMPORT] keep: ${LResolvedSource} already lives under ${DEST_ROOT}"
    return 0
  fi

  purge_arch_dirs "${aArch}"
  cp -a "${LResolvedSource}" "${DEST_ROOT}/"
  echo "[DARWIN-IMPORT] copy: ${LResolvedSource} -> ${DEST_ROOT}/$(basename "${LResolvedSource}")"
}

while [[ "$#" -gt 0 ]]; do
  case "${1}" in
    --arch)
      shift || true
      REQUESTED_ARCH="${1:-}"
      ;;
    --help|-h)
      print_usage
      exit 0
      ;;
    --*)
      echo "[DARWIN-IMPORT] Unknown option: ${1}"
      print_usage
      exit 2
      ;;
    *)
      break
      ;;
  esac
  shift || true
done

if [[ "$#" -lt 1 ]]; then
  print_usage
  exit 2
fi

case "${REQUESTED_ARCH}" in
  all|x86_64|aarch64)
    ;;
  *)
    echo "[DARWIN-IMPORT] Unsupported arch: ${REQUESTED_ARCH}"
    print_usage
    exit 2
    ;;
esac

mkdir -p "${DEST_ROOT}"
DEST_ROOT="$(cd "${DEST_ROOT}" && pwd -P)"

if [[ "${REQUESTED_ARCH}" == "all" || "${REQUESTED_ARCH}" == "x86_64" ]]; then
  LX64Source="$(resolve_latest_arch_dir x86_64 "$@")" || {
    echo "[DARWIN-IMPORT] Missing evidence-darwin-native-x86_64-* under: $*"
    exit 1
  }
  copy_arch_dir x86_64 "${LX64Source}"
fi

if [[ "${REQUESTED_ARCH}" == "all" || "${REQUESTED_ARCH}" == "aarch64" ]]; then
  LA64Source="$(resolve_latest_arch_dir aarch64 "$@")" || {
    echo "[DARWIN-IMPORT] Missing evidence-darwin-native-aarch64-* under: $*"
    exit 1
  }
  copy_arch_dir aarch64 "${LA64Source}"
fi

if [[ ! -f "${VERIFY_SCRIPT}" ]]; then
  echo "[DARWIN-IMPORT] Missing verifier: ${VERIFY_SCRIPT}"
  exit 2
fi
if ! command -v python3 >/dev/null 2>&1; then
  echo "[DARWIN-IMPORT] FAILED (python3 runtime not found; verify_darwin_native_evidence.py is required after import)"
  exit 2
fi

echo "[DARWIN-IMPORT] verify: python3 ${VERIFY_SCRIPT} --root ${DEST_ROOT} --arch ${REQUESTED_ARCH} --summary-line"
python3 "${VERIFY_SCRIPT}" --root "${DEST_ROOT}" --arch "${REQUESTED_ARCH}" --summary-line
echo "[DARWIN-IMPORT] OK dest=${DEST_ROOT} arch=${REQUESTED_ARCH}"

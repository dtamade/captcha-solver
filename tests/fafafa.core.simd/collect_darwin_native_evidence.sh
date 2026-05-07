#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
OUTPUT_ROOT="${SIMD_OUTPUT_ROOT:-${SCRIPT_DIR}}"
TS="$(date +%Y%m%d-%H%M%S)"
RELAY_SOURCE_MANIFEST="${SIMD_DARWIN_RELAY_SOURCE_MANIFEST:-${ROOT_DIR}/.simd-darwin-relay-source.env}"

TARGET_CPU="$(fpc -iTP 2>/dev/null | tr '[:upper:]' '[:lower:]' || true)"
TARGET_OS="$(fpc -iTO 2>/dev/null | tr '[:upper:]' '[:lower:]' || true)"
TARGET_ARCH=""
TARGET_ARCH_SUITE=""

if [[ "${TARGET_OS}" != "darwin" ]]; then
  echo "[DARWIN-EVIDENCE] FAILED: native evidence requires darwin host (current target_os=${TARGET_OS:-unknown})"
  exit 2
fi

case "${TARGET_CPU}" in
  x86_64|amd64)
    TARGET_ARCH="x86_64"
    TARGET_ARCH_SUITE="TTestCase_DirectDispatch"
    ;;
  aarch64|arm64)
    TARGET_ARCH="aarch64"
    TARGET_ARCH_SUITE="TTestCase_NonX86BackendParity,TTestCase_NonX86IEEE754"
    ;;
  *)
    echo "[DARWIN-EVIDENCE] FAILED: unsupported darwin cpu target=${TARGET_CPU:-unknown}"
    exit 2
    ;;
esac

TARGET_TRIPLET="${TARGET_ARCH}-${TARGET_OS}"
OUT_DIR="${OUTPUT_ROOT}/logs/evidence-darwin-native-${TARGET_ARCH}-${TS}"
RUN_OUTPUT_ROOT="${OUT_DIR}/run"
RUN_TMPDIR="${OUT_DIR}/tmp"
RUNNER_LOG="${OUT_DIR}/_runner.log"
SUMMARY_FILE="${OUT_DIR}/summary.md"
ENV_FILE="${OUT_DIR}/environment.txt"
REVISION_FILE="${OUT_DIR}/source_revision.txt"

mkdir -p "${OUT_DIR}" "${RUN_OUTPUT_ROOT}" "${RUN_TMPDIR}"

run_step() {
  local a_name="$1"
  shift
  local a_log_file="${OUT_DIR}/${a_name}.log"
  echo "[DARWIN-EVIDENCE] >>> ${a_name}" | tee -a "${RUNNER_LOG}"
  (
    cd "${ROOT_DIR}"
    "$@"
  ) 2>&1 | tee "${a_log_file}"
}

write_toolchain_snapshot() {
  {
    echo "uname:"
    uname -a
    echo
    echo "sw_vers:"
    sw_vers
    echo
    echo "fpc-version: $(fpc -iV 2>/dev/null || echo unknown)"
    echo "fpc-cpu: ${TARGET_CPU:-unknown}"
    echo "fpc-os: ${TARGET_OS:-unknown}"
    echo
    echo "cc-version:"
    cc --version
  } > "${OUT_DIR}/toolchain.txt"
}

write_environment_snapshot() {
  {
    echo "host_arch=${TARGET_ARCH}"
    echo "target_triplet=${TARGET_TRIPLET}"
    echo "arch_suite=${TARGET_ARCH_SUITE}"
    echo "output_root=${RUN_OUTPUT_ROOT}"
    echo "tmpdir=${RUN_TMPDIR}"
    echo "fa_build_mode=${FAFAFA_BUILD_MODE:-Release}"
    echo "runner_kind=canonical"
    echo "kernel=$(uname -srmo 2>/dev/null || true)"
    echo "fpc=$(command -v fpc || true)"
    echo "fpc_version=$(fpc -iV 2>/dev/null || true)"
    echo "fpc_target_cpu=$(fpc -iTP 2>/dev/null || true)"
    echo "fpc_target_os=$(fpc -iTO 2>/dev/null || true)"
    echo "cc=$(command -v cc || true)"
  } > "${ENV_FILE}"
}

write_source_revision() {
  {
    echo "git_commit=$(git -C "${ROOT_DIR}" rev-parse HEAD 2>/dev/null || true)"
    echo "git_ref_hint=$(git -C "${ROOT_DIR}" rev-parse --abbrev-ref HEAD 2>/dev/null || true)"
    if [[ -f "${RELAY_SOURCE_MANIFEST}" ]]; then
      while IFS='=' read -r LKey LValue; do
        case "${LKey}" in
          source_repo_origin|source_head_sha|source_ref|exported_at_utc)
            echo "${LKey}=${LValue}"
            ;;
        esac
      done < "${RELAY_SOURCE_MANIFEST}"
      echo "relay_source_manifest=${RELAY_SOURCE_MANIFEST}"
    fi
    echo "collected_at_utc=$(date -u '+%Y-%m-%dT%H:%M:%SZ')"
  } > "${REVISION_FILE}"
}

run_arch_specific_suite() {
  run_step simd_arch_specific \
    env SIMD_OUTPUT_ROOT="${OUT_DIR}/simd-arch-specific" \
    bash tests/fafafa.core.simd/docker/run_fpc_tests.sh --suite="${TARGET_ARCH_SUITE}"
}

write_toolchain_snapshot
write_environment_snapshot
write_source_revision

run_step simd_list_suites \
  env SIMD_OUTPUT_ROOT="${OUT_DIR}/simd-list-suites" \
  bash tests/fafafa.core.simd/docker/run_fpc_tests.sh --list-suites

run_step simd_core \
  env SIMD_OUTPUT_ROOT="${OUT_DIR}/simd-core" \
  bash tests/fafafa.core.simd/docker/run_fpc_tests.sh --suite=TTestCase_RuntimeAPI,TTestCase_DataPlane,TTestCase_BackendSmoke,TTestCase_DispatchAPI,TTestCase_PublicAbi

run_arch_specific_suite

run_step cpuinfo_check \
  env SIMD_OUTPUT_ROOT="${OUT_DIR}/cpuinfo-check" \
  bash tests/fafafa.core.simd.cpuinfo/BuildOrTest.sh check

run_step cpuinfo_platform \
  env SIMD_OUTPUT_ROOT="${OUT_DIR}/cpuinfo-platform" \
  bash tests/fafafa.core.simd.cpuinfo/BuildOrTest.sh test --suite=TTestCase_Global,TTestCase_PlatformSpecific

run_step cpuinfo_lazy \
  env SIMD_OUTPUT_ROOT="${OUT_DIR}/cpuinfo-lazy" \
  bash tests/fafafa.core.simd.cpuinfo/BuildOrTest.sh test --suite=TTestCase_LazyCPUInfo

run_step publicabi \
  env SIMD_OUTPUT_ROOT="${OUT_DIR}/publicabi" \
  bash tests/fafafa.core.simd.publicabi/BuildOrTest.sh test

{
  echo "# SIMD Darwin Native Evidence (${TARGET_TRIPLET} / ${TS})"
  echo
  echo "- Root: ${ROOT_DIR}"
  echo "- Output: ${OUT_DIR}"
  echo "- Target: ${TARGET_TRIPLET}"
  echo "- Arch Suite: ${TARGET_ARCH_SUITE}"
  echo
  echo "## Toolchain"
  sed -n '1,80p' "${OUT_DIR}/toolchain.txt" || true
  echo
  echo "## Source Revision"
  sed -n '1,80p' "${REVISION_FILE}" || true
  echo
  echo "## SIMD list suites"
  grep -E '^[A-Za-z].*:|^\[BUILD\]|^\[CHECK\]|^\[TEST\]|^\[LEAK\]' "${OUT_DIR}/simd_list_suites.log" || true
  echo
  echo "## SIMD core"
  grep -E '\[BUILD\]|\[CHECK\]|\[TEST\]|\[LEAK\]' "${OUT_DIR}/simd_core.log" || true
  echo
  echo "## SIMD arch specific"
  grep -E '\[BUILD\]|\[CHECK\]|\[TEST\]|\[LEAK\]' "${OUT_DIR}/simd_arch_specific.log" || true
  echo
  echo "## CPUInfo check"
  grep -E '\[BUILD\]|\[CHECK\]' "${OUT_DIR}/cpuinfo_check.log" || true
  echo
  echo "## CPUInfo platform"
  grep -E '\[BUILD\]|\[CHECK\]|\[TEST\]|\[LEAK\]' "${OUT_DIR}/cpuinfo_platform.log" || true
  echo
  echo "## CPUInfo lazy"
  grep -E '\[BUILD\]|\[CHECK\]|\[TEST\]|\[LEAK\]' "${OUT_DIR}/cpuinfo_lazy.log" || true
  echo
  echo "## Public ABI"
  grep -E '\[BUILD\]|\[EXPORT\]|\[TEST\]|\[PUBLICABI\]' "${OUT_DIR}/publicabi.log" || true
} > "${SUMMARY_FILE}"

echo "[DARWIN-EVIDENCE] DONE: ${OUT_DIR}"
echo "[DARWIN-EVIDENCE] SUMMARY: ${SUMMARY_FILE}"

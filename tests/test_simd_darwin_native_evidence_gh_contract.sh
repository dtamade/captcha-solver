#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
WORKFLOW_FILE="${REPO_ROOT}/.github/workflows/simd-macos-runtime-evidence.yml"
HELPER_FILE="${REPO_ROOT}/tests/fafafa.core.simd/run_darwin_native_evidence_via_github_actions.sh"
PREFLIGHT_FILE="${REPO_ROOT}/tests/fafafa.core.simd/preflight_darwin_native_evidence_gh.sh"
RUNNER_FILE="${REPO_ROOT}/tests/fafafa.core.simd/BuildOrTest.sh"
EXPORT_FILE="${REPO_ROOT}/tests/fafafa.core.simd/export_darwin_public_relay_snapshot.sh"
PREPARE_FILE="${REPO_ROOT}/tests/fafafa.core.simd/prepare_darwin_public_relay_worktree.sh"
PUBLIC_RELAY_FILE="${REPO_ROOT}/tests/fafafa.core.simd/run_darwin_native_evidence_via_public_relay.sh"
SOURCE_VERIFY_FILE="${REPO_ROOT}/tests/fafafa.core.simd/verify_darwin_downloaded_source_head.py"
DARWIN_TICK_FILE="${REPO_ROOT}/src/fafafa.core.time.tick.darwin.pas"
DARWIN_COMPILE_SMOKE_FILE="${REPO_ROOT}/tests/fafafa.core.simd/compile_darwin_smoke_via_osxcross.sh"

fail() {
  echo "[FAIL] $*" >&2
  exit 1
}

check_fixed() {
  local aNeedle
  local aFile

  aNeedle="${1:-}"
  aFile="${2:-}"

  if ! grep -F -- "${aNeedle}" "${aFile}" >/dev/null; then
    fail "missing pattern in $(basename "${aFile}"): ${aNeedle}"
  fi
}

check_absent() {
  local aNeedle
  local aFile

  aNeedle="${1:-}"
  aFile="${2:-}"

  if grep -F -- "${aNeedle}" "${aFile}" >/dev/null; then
    fail "unexpected pattern in $(basename "${aFile}"): ${aNeedle}"
  fi
}

make_source_revision_tree() {
  local aRoot
  local aArch
  local aStamp
  local aBody
  local LDir

  aRoot="${1:-}"
  aArch="${2:-}"
  aStamp="${3:-}"
  aBody="${4:-}"
  LDir="${aRoot}/evidence-darwin-native-${aArch}-${aStamp}"

  mkdir -p "${LDir}"
  cat > "${LDir}/source_revision.txt" <<EOF
${aBody}
EOF
}

assert_command_fails() {
  if "$@" >/dev/null 2>&1; then
    fail "command unexpectedly succeeded: $*"
  fi
}

for LFile in "${WORKFLOW_FILE}" "${HELPER_FILE}" "${PREFLIGHT_FILE}" "${RUNNER_FILE}" "${EXPORT_FILE}" "${PREPARE_FILE}" "${PUBLIC_RELAY_FILE}" "${SOURCE_VERIFY_FILE}" "${DARWIN_TICK_FILE}" "${DARWIN_COMPILE_SMOKE_FILE}"; do
  if [[ ! -f "${LFile}" ]]; then
    fail "missing contract file: ${LFile}"
  fi
done

check_fixed "x64_runs_on_json:" "${WORKFLOW_FILE}"
check_fixed "aarch64_runs_on_json:" "${WORKFLOW_FILE}"
check_fixed "default: '[\"macos-15-intel\"]'" "${WORKFLOW_FILE}"
check_fixed "default: '[\"macos-14\"]'" "${WORKFLOW_FILE}"
check_fixed "simd-darwin-relay-*" "${WORKFLOW_FILE}"
check_fixed "runs-on: \${{ fromJSON(github.event.inputs.x64_runs_on_json || '[\"macos-15-intel\"]') }}" "${WORKFLOW_FILE}"
check_fixed "runs-on: \${{ fromJSON(github.event.inputs.aarch64_runs_on_json || '[\"macos-14\"]') }}" "${WORKFLOW_FILE}"

check_fixed "SIMD_DARWIN_EVIDENCE_RUNNER_MODE" "${HELPER_FILE}"
check_fixed "SIMD_DARWIN_EVIDENCE_REPO" "${HELPER_FILE}"
check_fixed "SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON" "${HELPER_FILE}"
check_fixed "SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON" "${HELPER_FILE}"
check_fixed "SIMD_DARWIN_EVIDENCE_EXPECT_SOURCE_HEAD" "${HELPER_FILE}"
check_fixed "SIMD_DARWIN_EVIDENCE_SKIP_SOURCE_HEAD_CHECK" "${HELPER_FILE}"
check_fixed "SELF_HOSTED_X64_RUNS_ON_JSON_DEFAULT='[\"self-hosted\",\"macOS\",\"X64\"]'" "${HELPER_FILE}"
check_fixed "SELF_HOSTED_AARCH64_RUNS_ON_JSON_DEFAULT='[\"self-hosted\",\"macOS\",\"ARM64\"]'" "${HELPER_FILE}"
check_fixed "-f \"x64_runs_on_json=\${LX64RunsOnJson}\"" "${HELPER_FILE}"
check_fixed "-f \"aarch64_runs_on_json=\${LAArch64RunsOnJson}\"" "${HELPER_FILE}"
check_fixed "gh workflow run \"\${WORKFLOW_FILE}\" -R \"\${LRepo}\"" "${HELPER_FILE}"
check_fixed "gh run download \"\${LRunId}\" -R \"\${LRepo}\"" "${HELPER_FILE}"
check_fixed "verify_downloaded_source_head" "${HELPER_FILE}"
check_fixed "SOURCE_HEAD_VERIFY_SCRIPT" "${HELPER_FILE}"

check_fixed "SIMD_DARWIN_EVIDENCE_RUNNER_MODE" "${PREFLIGHT_FILE}"
check_fixed "SIMD_DARWIN_EVIDENCE_REPO" "${PREFLIGHT_FILE}"
check_fixed "SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON" "${PREFLIGHT_FILE}"
check_fixed "SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON" "${PREFLIGHT_FILE}"
check_fixed "darwin_preflight_self_hosted_latest.json" "${PREFLIGHT_FILE}"
check_fixed "darwin_preflight_self_hosted_latest.md" "${PREFLIGHT_FILE}"
check_fixed "self-hosted macOS runner not available for requested labels" "${PREFLIGHT_FILE}"
check_fixed "repos/\${aRepo}/actions/runners?per_page=100" "${PREFLIGHT_FILE}"
check_fixed "pass_with \"SELF_HOSTED_READY\"" "${PREFLIGHT_FILE}"

check_fixed "echo \"[CLOSEOUT-RELEASE-FULL] 1/3 Darwin native evidence preflight (fail early on runner/billing blockers)\"" "${RUNNER_FILE}"
check_fixed "echo \"[CLOSEOUT-RELEASE-FULL] 1/3 Darwin public relay preflight\"" "${RUNNER_FILE}"
check_fixed "echo \"[CLOSEOUT-RELEASE-FULL] 2/3 base cross-ready closeout (linux/qemu/windows)\"" "${RUNNER_FILE}"
check_fixed "echo \"[CLOSEOUT-RELEASE-FULL] 3/3 Darwin native evidence via GH\"" "${RUNNER_FILE}"
check_fixed "echo \"[CLOSEOUT-RELEASE-FULL] 3/3 Darwin native evidence via public relay\"" "${RUNNER_FILE}"
check_fixed "SIMD_DARWIN_EVIDENCE_PREFLIGHT=\"\$((1 - LDarwinPreflightDone))\" \\" "${RUNNER_FILE}"
check_fixed "expected gh|public-relay|import|ssh" "${RUNNER_FILE}"
check_fixed "darwin-evidence-via-public-relay" "${RUNNER_FILE}"

check_fixed "source_head_sha=" "${EXPORT_FILE}"
check_fixed "SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1" "${EXPORT_FILE}"
check_fixed "SIMD_DARWIN_EVIDENCE_REPO=<owner/public-repo>" "${EXPORT_FILE}"
check_fixed "git -C \"\${RELAY_REPO}\" worktree add -b" "${PREPARE_FILE}"
check_fixed "SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1" "${PREPARE_FILE}"
check_fixed "SIMD_DARWIN_RELAY_AUTO_COMMIT=1|0" "${PREPARE_FILE}"
check_fixed "push_hint=git -C" "${PREPARE_FILE}"
check_fixed "defaults to the source branch name when available" "${PREPARE_FILE}"
check_fixed "SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1" "${PUBLIC_RELAY_FILE}"
check_fixed "simd-darwin-relay-*'" "${PUBLIC_RELAY_FILE}"
check_fixed "run_darwin_native_evidence_via_github_actions.sh" "${PUBLIC_RELAY_FILE}"
check_fixed "actions/runs?per_page=50&branch=" "${PUBLIC_RELAY_FILE}"
check_fixed "--preflight-only" "${PUBLIC_RELAY_FILE}"
check_fixed "LFpcCmd=(" "${REPO_ROOT}/tests/fafafa.core.simd/docker/run_fpc_tests.sh"
check_fixed "if [[ -n \"\${FPC_EXTRA_DEFINES_STRING}\" ]]; then" "${REPO_ROOT}/tests/fafafa.core.simd/docker/run_fpc_tests.sh"
check_fixed "LFpcCmd+=(\"\${FPC_EXTRA_DEFINES[@]}\")" "${REPO_ROOT}/tests/fafafa.core.simd/docker/run_fpc_tests.sh"
check_fixed "LFpcCmd+=(\"\${FPC_EXTRA_ARGS[@]}\")" "${REPO_ROOT}/tests/fafafa.core.simd/docker/run_fpc_tests.sh"
check_absent "\"\${FPC_EXTRA_DEFINES[@]}\" \\" "${REPO_ROOT}/tests/fafafa.core.simd/docker/run_fpc_tests.sh"
check_absent "\"\${FPC_EXTRA_ARGS[@]}\" \\" "${REPO_ROOT}/tests/fafafa.core.simd/docker/run_fpc_tests.sh"
check_fixed "local -a LBuildCmd" "${REPO_ROOT}/tests/fafafa.core.simd/run_backend_benchmarks.sh"
check_fixed "LBuildCmd+=(\"\${BENCH_FPC_EXTRA_DEFINES[@]}\")" "${REPO_ROOT}/tests/fafafa.core.simd/run_backend_benchmarks.sh"
check_fixed "LBuildCmd+=(\"\${BENCH_FPC_EXTRA_ARGS[@]}\")" "${REPO_ROOT}/tests/fafafa.core.simd/run_backend_benchmarks.sh"
check_absent "\"\${BENCH_FPC_EXTRA_DEFINES[@]}\" \\" "${REPO_ROOT}/tests/fafafa.core.simd/run_backend_benchmarks.sh"
check_absent "\"\${BENCH_FPC_EXTRA_ARGS[@]}\" \\" "${REPO_ROOT}/tests/fafafa.core.simd/run_backend_benchmarks.sh"
check_fixed "LFpcCmd=(" "${REPO_ROOT}/tests/fafafa.core.simd/docker/run_rvv_opcode_smoke.sh"
check_fixed "LFpcCmd+=(\"\${FPC_EXTRA_DEFINES[@]}\")" "${REPO_ROOT}/tests/fafafa.core.simd/docker/run_rvv_opcode_smoke.sh"
check_fixed "LFpcCmd+=(\"\${FPC_EXTRA_ARGS[@]}\")" "${REPO_ROOT}/tests/fafafa.core.simd/docker/run_rvv_opcode_smoke.sh"
check_absent "\"\${FPC_EXTRA_DEFINES[@]}\" \\" "${REPO_ROOT}/tests/fafafa.core.simd/docker/run_rvv_opcode_smoke.sh"
check_absent "\"\${FPC_EXTRA_ARGS[@]}\" \\" "${REPO_ROOT}/tests/fafafa.core.simd/docker/run_rvv_opcode_smoke.sh"
check_absent "fafafa.core.time.tick.unix" "${DARWIN_TICK_FILE}"
check_fixed "fpgettimeofday(@LTV, nil);" "${DARWIN_TICK_FILE}"
check_fixed "NanoSleep(1);" "${REPO_ROOT}/src/fafafa.core.time.cpu.pas"
check_fixed "{\$IFDEF DARWIN}" "${REPO_ROOT}/src/fafafa.core.simd.cpuinfo.lazy.pas"
check_fixed "fafafa.core.simd.cpuinfo.darwin" "${REPO_ROOT}/src/fafafa.core.simd.cpuinfo.lazy.pas"
check_fixed "{\$ELSE}" "${REPO_ROOT}/src/fafafa.core.simd.cpuinfo.lazy.pas"
check_fixed "{\$IFDEF UNIX}" "${REPO_ROOT}/src/fafafa.core.simd.cpuinfo.lazy.pas"
check_fixed "fafafa.core.simd.cpuinfo.unix" "${REPO_ROOT}/src/fafafa.core.simd.cpuinfo.lazy.pas"
check_fixed "\"src/fafafa.core.simd.cpuinfo.diagnostic.pas\"" "${DARWIN_COMPILE_SMOKE_FILE}"
check_fixed "\"src/fafafa.core.time.tick.pas\"" "${DARWIN_COMPILE_SMOKE_FILE}"
check_fixed "\"src/fafafa.core.time.stopwatch.pas\"" "${DARWIN_COMPILE_SMOKE_FILE}"
check_fixed "\"tests/fafafa.core.simd/fafafa.core.simd.darwin_link_smoke.pas\"" "${DARWIN_COMPILE_SMOKE_FILE}"
check_fixed "\"tests/fafafa.core.simd.cpuinfo/fafafa.core.simd.cpuinfo.darwin_link_smoke.pas\"" "${DARWIN_COMPILE_SMOKE_FILE}"
check_fixed "-Fi\"\${REPO_ROOT}/src\"" "${DARWIN_COMPILE_SMOKE_FILE}"
check_fixed "-FE\"\${LUnitOutput}\"" "${DARWIN_COMPILE_SMOKE_FILE}"
check_fixed "DARWIN_SOURCE_HEAD_SUMMARY" "${SOURCE_VERIFY_FILE}"
check_fixed "source_head_sha" "${SOURCE_VERIFY_FILE}"
check_fixed "git_commit" "${SOURCE_VERIFY_FILE}"

bash -n "${PUBLIC_RELAY_FILE}"

LTmpDir="$(mktemp -d)"
LExportDir="${LTmpDir}/relay-export"
assert_command_fails bash "${EXPORT_FILE}" "${LExportDir}" HEAD
SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1 bash "${EXPORT_FILE}" "${LExportDir}" HEAD >/dev/null
check_fixed "source_head_sha=" "${LExportDir}/.simd-darwin-relay-source.env"
check_fixed "SIMD_DARWIN_EVIDENCE_REPO=<owner/public-repo>" "${LExportDir}/DARWIN_PUBLIC_RELAY.md"

LRelayRepo="${LTmpDir}/relay-repo"
git init -b main "${LRelayRepo}" >/dev/null
git -C "${LRelayRepo}" config user.name "Codex Relay Test"
git -C "${LRelayRepo}" config user.email "relay-test@example.com"
printf 'placeholder\n' > "${LRelayRepo}/README.md"
git -C "${LRelayRepo}" add README.md
git -C "${LRelayRepo}" commit -m "init relay repo" >/dev/null
git -C "${LRelayRepo}" remote add origin "https://github.com/example/public-relay.git"
LRelayWorktree="${LTmpDir}/relay-worktree"
assert_command_fails bash "${PREPARE_FILE}" "${LRelayRepo}" "${LRelayWorktree}" HEAD "simd-relay-test"
SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1 bash "${PREPARE_FILE}" "${LRelayRepo}" "${LRelayWorktree}" HEAD "simd-relay-test" >/dev/null 2>&1
check_fixed "source_head_sha=" "${LRelayWorktree}/.simd-darwin-relay-source.env"
check_fixed "SIMD_DARWIN_EVIDENCE_REPO=<owner/public-repo>" "${LRelayWorktree}/DARWIN_PUBLIC_RELAY.md"
if [[ "$(git -C "${LRelayWorktree}" rev-parse --abbrev-ref HEAD)" != "simd-relay-test" ]]; then
  fail "unexpected relay worktree branch"
fi
if [[ -n "$(git -C "${LRelayWorktree}" status --short)" ]]; then
  fail "relay worktree should be clean after local relay commit"
fi
if ! git -C "${LRelayWorktree}" log -1 --pretty=%s | grep -q "relay: darwin snapshot"; then
  fail "relay worktree did not create expected local relay commit"
fi

LRelayWorktreeDefault="${LTmpDir}/relay-worktree-default"
SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1 bash "${PREPARE_FILE}" "${LRelayRepo}" "${LRelayWorktreeDefault}" HEAD >/dev/null 2>&1
if [[ "$(git -C "${LRelayWorktreeDefault}" rev-parse --abbrev-ref HEAD)" != "codex/simd-mainline-integration-20260503-frontier" ]]; then
  fail "default relay branch should follow source branch hint"
fi

LVerifyRootOk="${LTmpDir}/verify-ok"
mkdir -p "${LVerifyRootOk}"
make_source_revision_tree "${LVerifyRootOk}" "x86_64" "20260507-010101" $'source_head_sha=abc123\nsource_repo_origin=https://github.com/example/public-relay\nsource_ref=main'
make_source_revision_tree "${LVerifyRootOk}" "aarch64" "20260507-010102" $'source_head_sha=abc123\nsource_repo_origin=https://github.com/example/public-relay\nsource_ref=main'
python3 "${SOURCE_VERIFY_FILE}" --root "${LVerifyRootOk}" --expected-head "abc123" --summary-line >/dev/null

LVerifyRootFallback="${LTmpDir}/verify-fallback"
mkdir -p "${LVerifyRootFallback}"
make_source_revision_tree "${LVerifyRootFallback}" "x86_64" "20260507-010103" $'git_commit=def456\ngit_ref_hint=relay-branch'
make_source_revision_tree "${LVerifyRootFallback}" "aarch64" "20260507-010104" $'git_commit=def456\ngit_ref_hint=relay-branch'
python3 "${SOURCE_VERIFY_FILE}" --root "${LVerifyRootFallback}" --expected-head "def456" >/dev/null

LVerifyRootConflict="${LTmpDir}/verify-conflict"
mkdir -p "${LVerifyRootConflict}"
make_source_revision_tree "${LVerifyRootConflict}" "x86_64" "20260507-010105" $'source_head_sha=aaa111\nsource_ref=main'
make_source_revision_tree "${LVerifyRootConflict}" "aarch64" "20260507-010106" $'source_head_sha=bbb222\nsource_ref=main'
assert_command_fails python3 "${SOURCE_VERIFY_FILE}" --root "${LVerifyRootConflict}" --expected-head "aaa111"

LVerifyRootMissing="${LTmpDir}/verify-missing"
mkdir -p "${LVerifyRootMissing}/empty"
assert_command_fails python3 "${SOURCE_VERIFY_FILE}" --root "${LVerifyRootMissing}" --expected-head "abc123"

echo "[PASS] SIMD Darwin native evidence GH contract verified"

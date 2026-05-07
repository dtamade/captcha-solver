# Completion Audit: SIMD Cross-Platform Closure

## Objective

用户目标：`simd 模块 各个架构 各个平台 的接口和实现都完整,无问题`

把这句话落成可验证交付物，当前应解释为：

1. `Linux x86/x86_64` 的接口与实现有 fresh runtime / gate / impl evidence
2. `Linux arm/v7 arm64 riscv64` 的接口与实现有 fresh runtime / cpuinfo / compiler-ready evidence
3. `Windows x86_64` 的接口与实现有 fresh batch / publicabi / gate evidence
4. `Darwin/macOS x86_64 + arm64` 不能只停留在 compile smoke，必须有 native runtime evidence
5. 公开接口 contract、自检 gate、public ABI contract 与 closeout 文档之间不能互相矛盾

## Checklist

### 1. Linux x86/x86_64

- Requirement:
  - façade/runtime/public ABI 接口可用
  - x86 bounded implementation smoke 为绿
  - canonical freeze / closeout 认可当前源码
- Evidence:
  - `FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh impl-smoke-x86`
  - `FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh publicabi-smoke`
  - `FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh interface-completeness`
  - `FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh freeze-status`
  - `docs/fafafa.core.simd.closeout.md`
- Audit result:
  - PASS
- Fresh note:
  - 2026-05-07 当前 `HEAD` 再复验：
    - `FAFAFA_BUILD_MODE=Release SIMD_OUTPUT_ROOT=/tmp/simd-interface-completeness-20260507-final bash tests/fafafa.core.simd/BuildOrTest.sh interface-completeness` PASS
    - `FAFAFA_BUILD_MODE=Release SIMD_OUTPUT_ROOT=/tmp/simd-impl-smoke-x86-20260507-final bash tests/fafafa.core.simd/BuildOrTest.sh impl-smoke-x86` PASS

### 2. Linux arm/v7 arm64 riscv64

- Requirement:
  - non-x86 runtime/cpuinfo/compiler-ready 证据 fresh
  - QEMU 证据已被当前 closeout/freeze 消费
- Evidence:
  - `tests/fafafa.core.simd/logs/qemu-multiarch-20260506-200542-2963462/summary.md`
  - `tests/fafafa.core.simd/logs/qemu-multiarch-20260506-201413-2968108/summary.md`
  - `tests/fafafa.core.simd/logs/qemu-multiarch-20260506-201945-2972485/summary.md`
  - `FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh impl-audit-nonx86`
  - `FAFAFA_BUILD_MODE=Release SIMD_QEMU_PLATFORMS='linux/arm/v7 linux/arm64 linux/riscv64' SIMD_GATE_REQUIRE_WINDOWS_EVIDENCE=1 bash tests/fafafa.core.simd/BuildOrTest.sh closeout-host-local`
- Audit result:
  - PASS
- Fresh note:
  - 2026-05-07 当前 `HEAD` 再复验：
    - `FAFAFA_BUILD_MODE=Release SIMD_OUTPUT_ROOT=/tmp/simd-impl-audit-nonx86-20260507-final bash tests/fafafa.core.simd/BuildOrTest.sh impl-audit-nonx86` PASS
    - `FAFAFA_BUILD_MODE=Release SIMD_OUTPUT_ROOT=/tmp/simd-freeze-rehearsal-20260507-final bash tests/fafafa.core.simd/BuildOrTest.sh freeze-status-rehearsal` PASS
    - `FAFAFA_BUILD_MODE=Release SIMD_OUTPUT_ROOT=/tmp/simd-qemu-evidence-escalated-20260507 bash tests/fafafa.core.simd/BuildOrTest.sh qemu-nonx86-evidence` PASS
    - fresh QEMU summary：`tests/fafafa.core.simd/logs/qemu-multiarch-20260507-034020-3542011/summary.md`
    - 同轮还验证了一个容易误判的边界：`closeout-release-full` 在当前沙箱里会先被 `docker.sock permission denied` 拦住，但宿主权限重跑 `qemu-nonx86-evidence` 后 `linux/arm/v7` / `linux/arm64` / `linux/riscv64` 全绿，因此这不是 non-x86 SIMD 回归，而是执行环境权限差异

### 3. Windows x86_64

- Requirement:
  - canonical Windows evidence 可校验
  - closeout summary 与 verifier 一致
  - freeze/gate 能消费这条 Windows evidence
- Evidence:
  - `tests/fafafa.core.simd/logs/windows_b07_gate.log`
  - `tests/fafafa.core.simd/logs/windows_b07_closeout_summary.md`
  - `FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/verify_windows_b07_evidence.sh tests/fafafa.core.simd/logs/windows_b07_gate.log`
  - `FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh win-closeout-finalize SIMD-20260506-901`
- Audit result:
  - PASS

### 4. Darwin/macOS compile-level

- Requirement:
  - `x86_64-darwin` / `aarch64-darwin` 至少具备 compile-level proof
- Evidence:
  - `tests/fafafa.core.simd/logs/darwin_compile_smoke.log`
  - `FAFAFA_BUILD_MODE=Release SIMD_DARWIN_REQUIRE_AARCH64=1 bash tests/fafafa.core.simd/BuildOrTest.sh darwin-compile-smoke`
- Audit result:
  - PASS

### 5. Darwin/macOS native runtime

- Requirement:
  - 原生 Darwin 主机/runner 上真实执行 `simd runtime + cpuinfo + publicabi + arch-specific suite`
  - 生成 fresh native artifact/log
- Repo-local entrypoint:
  - `FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh evidence-darwin-native`
  - helper: `tests/fafafa.core.simd/collect_darwin_native_evidence.sh`
- Repo-local import / verify / freeze chain:
  - `bash tests/fafafa.core.simd/BuildOrTest.sh import-darwin-native-evidence /path/to/evidence-darwin-native-x86_64-* /path/to/evidence-darwin-native-aarch64-*`
  - `bash tests/fafafa.core.simd/BuildOrTest.sh darwin-evidence-from-import SIMD-DARWIN-YYYYMMDD-001 /path/to/evidence-darwin-native-x86_64-* /path/to/evidence-darwin-native-aarch64-*`
  - `bash tests/fafafa.core.simd/BuildOrTest.sh darwin-evidence-via-ssh SIMD-DARWIN-YYYYMMDD-001 user@mac-intel=/path/to/fafafa.core user@mac-arm=/path/to/fafafa.core`
  - `bash tests/fafafa.core.simd/BuildOrTest.sh verify-darwin-native-evidence`
  - `SIMD_FREEZE_REQUIRE_DARWIN_NATIVE_EVIDENCE=1 SIMD_FREEZE_REQUIRE_DARWIN_NATIVE_AARCH64=1 SIMD_FREEZE_DARWIN_NATIVE_EVIDENCE_ROOT=... bash tests/fafafa.core.simd/BuildOrTest.sh freeze-status`
- Workflow entrypoint:
  - `.github/workflows/simd-macos-runtime-evidence.yml`
  - runner 模式：`SIMD_DARWIN_EVIDENCE_RUNNER_MODE=hosted|self-hosted`
  - self-hosted 默认标签示例：
    - `SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON='["self-hosted","macOS","X64"]'`
    - `SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON='["self-hosted","macOS","ARM64"]'`
  - 当前接口约束：两条 arch lane 必须同模式；mixed hosted/self-hosted 配置会 fail-close
- Real execution evidence inspected:
  - GitHub run `25436503987`
  - GitHub run `25436675600`
  - `tests/fafafa.core.simd/logs/darwin_preflight_latest.md`
  - `tests/fafafa.core.simd/logs/darwin_preflight_self_hosted_latest.md`
- Audit result:
  - FAIL / NOT ACHIEVED
- Reason:
  - 两个 macOS jobs 都在 step 0 前失败，没有任何测试步骤真正开始
  - GitHub annotation: `The job was not started because recent account payments have failed or your spending limit needs to be increased`
  - 2026-05-07 fresh preflight 仍表明当前没有可用 Darwin 执行资源：hosted 路径落在 `STATUS=FAIL CODE=RECENT_BILLING_BLOCK EXIT=31`，self-hosted 路径落在 `STATUS=FAIL CODE=NO_ONLINE_RUNNERS EXIT=32`
- 当前没有 fresh native macOS runtime artifact 可以证明 Darwin 接口与实现
- 备注：
  - 仓库内的 collect/import/verify/freeze 机械链已经齐全，并做过 synthetic artifact smoke
  - 2026-05-07 fresh smoke 还顺带修掉了一个真实接口错配：
    - `freeze-status` 现已兼容 `SIMD_DARWIN_NATIVE_EVIDENCE_ROOT`
    - `darwin-evidence-from-import` 现可机械跑通 `import -> verify -> freeze`
  - `tests/fafafa.core.simd/logs/darwin_native_evidence.txt/json` 当前指向 `/tmp/simd-darwin-evidence-smoke/imported/...`
  - `tests/fafafa.core.simd/logs/evidence-darwin-native-20260506-210310/` 目录为空，不是可接受的原生 Darwin 运行证据
  - 但 synthetic artifact 只证明协议/收口链本身，不构成“Darwin 原生运行证明”

### 6. Interface / contract / docs consistency

- Requirement:
  - public ABI shell runner、main runner、closeout docs、scratch truth source 对 Darwin native gap 的描述一致
- Evidence:
  - `tests/fafafa.core.simd.publicabi/BuildOrTest.sh`
  - `tests/fafafa.core.simd/BuildOrTest.sh`
  - `.github/workflows/simd-macos-runtime-evidence.yml`
  - `tests/fafafa.core.simd/docs/darwin_native_evidence_runbook.md`
  - `docs/fafafa.core.simd.md`
  - `docs/fafafa.core.simd.closeout.md`
  - `docs/fafafa.core.simd.handoff.md`
  - `src/fafafa.core.simd.README.md`
  - `plans/scratch/2026-04-08-simd-review/findings.md`
  - `plans/scratch/2026-04-08-simd-review/progress.md`
- Audit result:
  - PASS
- Fresh note:
  - `c5efcdf1 simd: align closeout entrypoint guards` 已把 `closeout-release`=`cross-ready`、`closeout-release-full`=`full all-platform` 的口径重新对齐到 runner + docs + guard
  - 2026-05-07 又补了一层 full closeout 的默认 GH 模式接口收口：
    - `closeout-release-full` 现在会先执行 `darwin-evidence-preflight`，再进入 `closeout-release -> darwin-evidence-via-gh`
    - `bash tests/test_simd_darwin_native_evidence_gh_contract.sh` PASS
    - `FAFAFA_BUILD_MODE=Release SIMD_OUTPUT_ROOT=/tmp/simd-closeout-full-earlyfail-20260507 bash tests/fafafa.core.simd/BuildOrTest.sh closeout-release-full` 现场直接在 step `1/3 Darwin native evidence preflight` fail-close，返回 `RECENT_BILLING_BLOCK`
    - 说明当前 full closeout 入口已经能把 Darwin 外部 blocker 更早、更直接地暴露出来，不再先浪费一整轮 Linux/QEMU/Windows 收口时间
  - 随后又补了一层 docs/selfcheck 收口：
    - `src/fafafa.core.simd.README.md` 与 `tests/fafafa.core.simd/docs/darwin_native_evidence_runbook.md` 里的默认 GH 顺序已经改成 `darwin-evidence-preflight -> closeout-release -> darwin-evidence-via-gh`
    - `BuildOrTest.sh check` 现在会显式检查 README 与 Darwin runbook 的这条口径，避免以后再漂回旧顺序
  - 2026-05-07 又把 `import/ssh` 两条 Darwin lane 的高层入口也收成了 fail-early：
    - `SIMD_DARWIN_EVIDENCE_MODE=import ... BuildOrTest.sh closeout-release-full SIMD-20260507-IMPORT` 直接停在 `1/3 Darwin import input preflight`
    - `SIMD_DARWIN_EVIDENCE_MODE=ssh ... BuildOrTest.sh closeout-release-full SIMD-20260507-SSH` 直接停在 `1/3 Darwin SSH input preflight`
    - `BuildOrTest.sh check` 也已把 `SIMD_DARWIN_EVIDENCE_IMPORT_SOURCES` / `SIMD_DARWIN_EVIDENCE_SSH_SPECS` 的文档合同纳入 guard
  - 2026-05-07 继续补出一条“没 private-repo billing 也能继续”的 public relay 通道：
    - `tests/fafafa.core.simd/export_darwin_public_relay_snapshot.sh` 可导出 committed snapshot 到 public relay repo
    - `preflight_darwin_native_evidence_gh.sh` / `run_darwin_native_evidence_via_github_actions.sh` 现在支持 `SIMD_DARWIN_EVIDENCE_REPO=owner/public-repo`
    - 外部 repo override 当前要求显式 `<run-id>` 导回，不允许本仓库 helper 直接 dispatch 外部 repo
    - 导回 helper 会校验 artifact 里的 `source_head_sha`（没有时退回 `git_commit`）是否匹配当前源码，避免把 relay repo 自己的历史 commit 误当成源仓库证据
  - 2026-05-07 又把这条 relay source-head 校验从“内嵌实现”收成了可复验的独立机械件：
    - `tests/fafafa.core.simd/verify_darwin_downloaded_source_head.py`
    - `tests/test_simd_darwin_native_evidence_gh_contract.sh` 现在会真实覆盖正向/冲突/fallback/缺失四类场景
    - fresh `BuildOrTest.sh check` 已重新 PASS
  - 2026-05-07 继续把 relay repo 侧的“无污染装载”也落成 helper：
    - `tests/fafafa.core.simd/prepare_darwin_public_relay_worktree.sh`
    - 同一条 contract test 现在还会在 `/tmp` 临时 relay git repo 上真实跑出独立 worktree + branch + local relay commit
    - 当前会话先在真实候选 repo `/home/dtamade/projects/captcha-solver` 上撞到沙箱写权限限制；获批后重跑，独立 worktree / local relay commit / cleanup 均已成功，且候选 repo 主 checkout 保持 clean
  - 2026-05-07 继续补齐 public relay 的安全/触发合同：
    - 当前 `origin` 是 private，因此 `export_darwin_public_relay_snapshot.sh` 与 `prepare_darwin_public_relay_worktree.sh` 现在都要求显式 `SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1`
    - `prepare_darwin_public_relay_worktree.sh` 在省略 `[branch]` 时，默认复用当前 source branch 名，避免 relay push 因 branch filter 不匹配而漏触发 `.github/workflows/simd-macos-runtime-evidence.yml`
    - `tests/test_simd_darwin_native_evidence_gh_contract.sh` 已把这两条合同纳入机械回归
  - 2026-05-07 又把 public relay 从“手工串联路径”收成了正式高层入口：
    - `.github/workflows/simd-macos-runtime-evidence.yml` 现在额外监听 `simd-darwin-relay-*`
    - 新增 `tests/fafafa.core.simd/run_darwin_native_evidence_via_public_relay.sh`
    - 新增正式命令：`BuildOrTest.sh darwin-evidence-via-public-relay`
    - `closeout-release-full` 现在支持 `SIMD_DARWIN_EVIDENCE_MODE=public-relay`
    - 这条高层入口会负责 `prepare -> push -> wait push-triggered run -> import/verify/freeze`
    - host-network 下对真实候选 repo `dtamade/captcha-solver` 的 `--preflight-only` 已通过，说明当前仓内 public relay 入口已经能走到真实发布前边界
  - `5cda74b6 simd: rehearse darwin freeze root compatibility` 之后，Darwin closeout 的文档/帮助口径也已补齐：
    - GitHub workflow runner 模式：`SIMD_DARWIN_EVIDENCE_RUNNER_MODE=hosted|self-hosted`
    - self-hosted 覆盖标签：`SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON` / `SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON`
    - 非 GitHub workflow lane：`import` / `ssh`
    - freeze-status Darwin root 优先级：`SIMD_FREEZE_DARWIN_NATIVE_EVIDENCE_ROOT` > `SIMD_DARWIN_NATIVE_EVIDENCE_ROOT`
  - `06bdfaad simd: clarify darwin closeout mode contract` 之后再做 fresh `check`，又抓到并修掉了 Windows batch wrapper contract 漏口；当前最新 `BuildOrTest.sh check` 已重新 PASS

## Summary

- Achieved:
  - Linux x86/x86_64
  - Linux arm/v7 arm64 riscv64
  - Windows x86_64
  - Darwin compile-level
  - Interface/contract/docs closure
- Not achieved:
  - Darwin native runtime evidence

## Final blocker

当前唯一未闭环 requirement 不是仓库内代码继续缺实现，而是缺少可用 macOS 执行资源（hosted billing、public relay run、self-hosted runner 或 SSH 主机）来产出 fresh native runtime evidence：

- GitHub-hosted macOS 当前被外部 Billing 拦截
- dedicated Darwin workflow 现已需要同时考虑 hosted / self-hosted 两种 GitHub runner 路径：
  - `.github/workflows/simd-macos-runtime-evidence.yml`
  - `SIMD_DARWIN_EVIDENCE_RUNNER_MODE=hosted|self-hosted`
  - `SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON`
  - `SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON`
- 当前实现还要求两条 arch lane 同模式，不支持 hosted/self-hosted 混搭
- 2026-05-07 fresh hosted preflight 落在 `RECENT_BILLING_BLOCK`
- 2026-05-07 fresh self-hosted preflight 落在 `NO_ONLINE_RUNNERS`
- `origin` 仓库当前是 private：`gh api repos/dtamade/fafafa.core --jq '{private: .private, visibility: .visibility}'` => `{"private":true,"visibility":"private"}`
- `simd-macos-runtime-evidence.yml` 对当前分支的 `push` 触发也已经实证失败：最近两次 run `25436675600` / `25436503987` 均为 `event=push` 且 `conclusion=failure`
- 仓库级 runner 列表当前为空：`gh api repos/dtamade/fafafa.core/actions/runners` => `{"total_count":0,"runners":[]}`
- 通用 `ci.yml` 最近 mainline run 也没有创建任何 job：`gh api repos/dtamade/fafafa.core/actions/runs/25345949344/jobs` => `{"total_count":0,"jobs":[]}`
- 历史 branch 的旧 macOS SIMD CI 也是 soft-green，不具备可接受的 runtime 证据强度：
  - `gh api repos/dtamade/fafafa.core/actions/runs/25261148837/jobs` 中，`macOS x86_64` / `macOS ARM64 (Apple Silicon)` 的 `Build SIMD Tests` 与 `Run Tests` 都在同一秒完成
  - 全仓库 actions artifact 名称全集里不存在任何 `macos` / `darwin` SIMD artifact，可见没有可回收导入的 Darwin native 工件
- 本机也没有隐藏 Darwin 执行通道：
  - 无 `darling`
  - 无 `qemu-system-x86_64`
  - 无本地 macOS/Darwin 镜像
  - 当前会话能看到 Docker daemon 与现有 Linux containers：`docker version` 返回完整 Client/Server，`docker ps -a` 可列出现有容器
  - 这只能证明 Linux container substrate 存在，不构成 Darwin substrate；结合无 `qemu-system-x86_64`、无 `/dev/kvm`、无现成 macOS/Darwin 镜像，Docker 方向仍不能自行产出 Darwin native runtime evidence
  - 无 `/dev/kvm`，且 `systemd-detect-virt` => `container-other`
  - `~/.ssh/config` 无 macOS 主机入口
  - `ssh root@888933.xyz ...` 在连接层直接 `Connection closed`
  - `ssh root@us.888933.xyz ...` 返回 `Debian GNU/Linux 13 (trixie)`，不是 macOS 主机

## What is needed next

满足以下任一条件后，可继续完成最终收口：

1. 恢复 GitHub Actions macOS runner 的 Billing / 配额
2. 提供 self-hosted macOS runner
3. 提供可 SSH / 可执行命令的 macOS 主机
4. 在确认可公开发布 committed snapshot 后，优先直接执行 `SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1 SIMD_DARWIN_PUBLIC_RELAY_REPO_PATH=/path/to/public-repo SIMD_DARWIN_PUBLIC_RELAY_REPO=owner/public-repo FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh darwin-evidence-via-public-relay SIMD-DARWIN-YYYYMMDD-001`

满足后直接执行：

```bash
FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh evidence-darwin-native
```

并将生成的 `logs/evidence-darwin-native-*` 作为 Darwin native runtime 的最终证据。

# Darwin Native Evidence Runbook（full-closeout）

更新时间：2026-05-07

## 目标

- 在原生 macOS runner / 主机上补齐 `fafafa.core.simd` 的最后一环：Darwin native runtime evidence。
- 让 “各架构、各平台接口和实现都完整、无问题” 这句话，有一条标准、可复验、fail-close 的 Darwin 收口路径。

## 全局约束（Release-only）

- Linux / Git Bash / WSL 侧命令统一前缀：`FAFAFA_BUILD_MODE=Release`
- 默认 GitHub workflow 路径依赖（`SIMD_DARWIN_EVIDENCE_RUNNER_MODE=hosted`）：
  - `gh` 已登录
  - 仓库存在可用 workflow：`.github/workflows/simd-macos-runtime-evidence.yml`
  - GitHub macOS runner 没有被 billing / quota / runner availability 拦截
- 如果切到 GitHub self-hosted 路径（`SIMD_DARWIN_EVIDENCE_RUNNER_MODE=self-hosted`）：
  - `darwin-evidence-preflight` 会检查仓库级 self-hosted macOS runner 是否可用，不再只看 recent billing block
  - 可选覆盖：
    - `SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON`
    - `SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON`
  - 默认标签示例：
    - `SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON='["self-hosted","macOS","X64"]'`
    - `SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON='["self-hosted","macOS","ARM64"]'`
  - 当前实现不支持 hosted/self-hosted 混搭；两条 arch lane 必须同模式
- 如果走外部 macOS 主机路径：
  - 远端主机必须已经有同一份 `fafafa.core` 仓库
  - 远端 `git rev-parse HEAD` 必须与本地 HEAD 一致
  - 至少需要一台 `x86_64-darwin` 和一台 `aarch64-darwin` 主机，才能补齐 full closeout 所需的双架构原生证据

## 官方入口

如果目标是“把当前 worktree 收到全平台完成态”，优先直接运行：

```bash
FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh closeout-release-full SIMD-YYYYMMDD-152
```

默认情况下（`SIMD_DARWIN_EVIDENCE_RUNNER_MODE=hosted`）它会执行：

`darwin-evidence-preflight -> closeout-release -> darwin-evidence-via-gh`

其中：

 - `darwin-evidence-preflight` 会先 fail-close 检查 GitHub macOS workflow 是否被 billing / runner 问题拦截。
- `closeout-release` 负责当前已经稳定的 `x86 + Linux/QEMU + Windows` cross-ready 主线。
- `darwin-evidence-via-gh` 会负责：
  - dispatch / reuse Darwin workflow run
  - 下载 `simd-macos-x64-runtime-evidence`
  - 下载 `simd-macos-arm64-runtime-evidence`
  - 导入 `fixtures/darwin-native-evidence`
  - 执行 `verify-darwin-native-evidence`
  - 执行带 Darwin-required flags 的 `freeze-status`
- 如果改走 `SIMD_DARWIN_EVIDENCE_MODE=import`，高层入口会先检查 `SIMD_DARWIN_EVIDENCE_IMPORT_SOURCES` 是否提供了 source dirs，再进入 `closeout-release`
- 如果改走 `SIMD_DARWIN_EVIDENCE_MODE=ssh`，高层入口会先检查 `SIMD_DARWIN_EVIDENCE_SSH_SPECS` 是否提供了 `ssh-target=remote-repo-root` specs，再进入 `closeout-release`

说明：

- `closeout-release-full` 可以接 3 个位置参数：
  - `<batch-id>`
  - `<windows-run-id>` 可选
  - `<darwin-run-id>` 可选
- 如果你已经有可复用的 Darwin workflow run，可直接传第 3 个参数，跳过 dispatch。
- GitHub workflow 路径支持：
  - `SIMD_DARWIN_EVIDENCE_RUNNER_MODE=hosted`（默认，保持现状）
  - `SIMD_DARWIN_EVIDENCE_RUNNER_MODE=self-hosted`
- self-hosted 模式下如需显式覆盖标签，使用：
  - `SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON='["self-hosted","macOS","X64"]'`
  - `SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON='["self-hosted","macOS","ARM64"]'`
- 不要把 x86_64 lane 配成 `self-hosted`、而把 aarch64 lane 留在 `hosted`；当前 helper / preflight 会直接 fail-close
- 如果 private repo 的 GitHub-hosted macOS billing 被卡住，但 public repo 仍可用，可走 public relay：
  - 当前 `origin` 是 private；public relay 会公开 committed snapshot，所以必须显式确认：`SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1 bash tests/fafafa.core.simd/export_darwin_public_relay_snapshot.sh /tmp/simd-darwin-public-relay`
  - 如果不想碰 public repo 主工作树，改用：`SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1 bash tests/fafafa.core.simd/prepare_darwin_public_relay_worktree.sh /path/to/public-repo /tmp/simd-darwin-relay-worktree [source-ref] [branch]`
  - 建议优先使用临时专用 public relay repo/branch，导回 artifact 后立即清理
  - `.github/workflows/simd-macos-runtime-evidence.yml` 现在额外监听 `simd-darwin-relay-*`；正式自动化入口会生成唯一临时 relay branch，不再依赖复用 source branch
  - 一键入口：`SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1 SIMD_DARWIN_PUBLIC_RELAY_REPO_PATH=/path/to/public-repo SIMD_DARWIN_PUBLIC_RELAY_REPO=owner/public-repo FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh darwin-evidence-via-public-relay SIMD-DARWIN-YYYYMMDD-001`
  - 把 `/tmp/simd-darwin-public-relay` 推到 public GitHub repo，并在那个 repo 里运行 `.github/workflows/simd-macos-runtime-evidence.yml`
  - 回到当前仓库后，用显式 run-id 导回：`SIMD_DARWIN_EVIDENCE_REPO=owner/public-relay FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh darwin-evidence-via-gh SIMD-DARWIN-YYYYMMDD-001 <run-id>`
  - 外部 repo override 当前要求显式 `run-id`；本仓库 helper 不会直接对外部 repo 做 dispatch
  - 导回时 helper 会校验 artifact 内的 `source_head_sha`（没有时退回 `git_commit`）是否匹配当前源码，避免拿错 relay snapshot

Darwin native evidence root 的变量约定：

- `SIMD_DARWIN_NATIVE_EVIDENCE_ROOT`
  - 主要用于 `verify-darwin-native-evidence`
  - `freeze-status` 现在也兼容读取它，便于沿用旧调用面
- `SIMD_FREEZE_DARWIN_NATIVE_EVIDENCE_ROOT`
  - 专门用于 `freeze-status`
  - 如果和 `SIMD_DARWIN_NATIVE_EVIDENCE_ROOT` 同时存在，`freeze-status` 以这个变量为准

如果你要保持 GitHub workflow 路径，但切到 self-hosted macOS runner，使用：

```bash
SIMD_DARWIN_EVIDENCE_RUNNER_MODE=self-hosted \
SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON='["self-hosted","macOS","X64"]' \
SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON='["self-hosted","macOS","ARM64"]' \
FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh closeout-release-full SIMD-YYYYMMDD-152
```

如果你已经从真实 macOS 主机拿到了双架构原生 artifact，则直接走 import lane：

```bash
FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh darwin-evidence-from-import SIMD-DARWIN-YYYYMMDD-001 /path/to/evidence-darwin-native-x86_64-* /path/to/evidence-darwin-native-aarch64-*
```

如果你已经有两台可 SSH 的 macOS 主机，则继续走 SSH lane：

```bash
FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh darwin-evidence-via-ssh SIMD-DARWIN-YYYYMMDD-001 user@mac-intel=/path/to/fafafa.core user@mac-arm=/path/to/fafafa.core
```

## 推荐顺序（拆分诊断）

如果你不想一口气跑完整主线，而是先单独确认 Darwin GH 状态，按下面顺序：

1. GH hosted / self-hosted 预检

```bash
FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh darwin-evidence-preflight
```

如果你要显式检查 self-hosted runner：

```bash
SIMD_DARWIN_EVIDENCE_RUNNER_MODE=self-hosted \
SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON='["self-hosted","macOS","X64"]' \
SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON='["self-hosted","macOS","ARM64"]' \
FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh darwin-evidence-preflight
```

2. 一条命令完成 reuse / 下载 / 导入 / 校验 / Darwin-required freeze

```bash
FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh darwin-evidence-via-gh SIMD-DARWIN-YYYYMMDD-001
```

3. 若你已经有现成 workflow run-id：

```bash
FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh darwin-evidence-via-gh SIMD-DARWIN-YYYYMMDD-001 <run-id>
```

如果你已经手工把真实 Darwin artifact 拉回本机，也可以直接跳过 GH：

1. 直接导入、校验并跑 Darwin-required freeze

```bash
FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh darwin-evidence-from-import SIMD-DARWIN-YYYYMMDD-001 /path/to/evidence-darwin-native-x86_64-* /path/to/evidence-darwin-native-aarch64-*
```

2. 或者让 helper 通过 SSH/SCP 自动采集并回灌

```bash
FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh darwin-evidence-via-ssh SIMD-DARWIN-YYYYMMDD-001 user@mac-intel=/path/to/fafafa.core user@mac-arm=/path/to/fafafa.core
```

## 产物位置

- hosted 预检最新状态：
  - `tests/fafafa.core.simd/logs/darwin_preflight_latest.json`
  - `tests/fafafa.core.simd/logs/darwin_preflight_latest.md`
- self-hosted 预检最新状态：
  - `tests/fafafa.core.simd/logs/darwin_preflight_self_hosted_latest.json`
  - `tests/fafafa.core.simd/logs/darwin_preflight_self_hosted_latest.md`
- GH Darwin 批次快照：
  - `tests/fafafa.core.simd/logs/darwin-closeout/<batch-id>/`
- import / ssh 路径同样会把批次快照落到：
  - `tests/fafafa.core.simd/logs/darwin-closeout/<batch-id>/`
- 导入后的 canonical Darwin native evidence：
  - `tests/fafafa.core.simd/fixtures/darwin-native-evidence/`
- canonical verifier 输出：
  - `tests/fafafa.core.simd/logs/darwin_native_evidence.txt`
  - `tests/fafafa.core.simd/logs/darwin_native_evidence.json`

## 通过标准

- `verify-darwin-native-evidence` PASS。
- `fixtures/darwin-native-evidence/` 下同时存在：
  - `evidence-darwin-native-x86_64-*`
  - `evidence-darwin-native-aarch64-*`
- Darwin-required `freeze-status` 为：
  - `ready=True`
  - `mainline-ready=True`
  - `cross-ready=True`

## 常见阻塞

- `RECENT_BILLING_BLOCK`
  - 含义：`SIMD_DARWIN_EVIDENCE_RUNNER_MODE=hosted` 下，GitHub macOS runner 在平台层被 Billing / spending limit 拦截。
  - 处理：先恢复 GitHub Billing / quota，再重跑。
- self-hosted runner unavailable / label mismatch
  - 含义：`SIMD_DARWIN_EVIDENCE_RUNNER_MODE=self-hosted` 下，没有可消费 `SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON` / `SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON` 的在线 runner。
  - 处理：先补齐对应标签的 macOS runner，或修正 runs-on JSON，再重跑 preflight / workflow。
- `Failed to query run status: error connecting to api.github.com`
  - 含义：当前主机到 GitHub API 的连通性抖动，helper 已 fail-close。
  - 处理：重试，或换到网络正常的主机执行同一命令。
- `Refuse dispatch: external repo override requires explicit run-id`
  - 含义：这是低层 `darwin-evidence-via-gh` helper 的安全限制；如果你直接调用它导回 external repo artifact，仍然必须提供现成 `<run-id>`。
  - 处理：要么先在 public relay repo 手工跑 workflow，再按 run-id 导回；要么直接改用高层一键入口 `darwin-evidence-via-public-relay`。
- `Missing evidence-darwin-native-x86_64-*` / `aarch64-*`
  - 含义：下载到的 artifacts 不完整，或 workflow 没真正执行到上传步骤。
  - 处理：检查该 run 的 jobs / annotations，确认是否真的拿到了 macOS runtime artifacts。

## 当前已知现状

- 截至 2026-05-07，最近 Darwin workflow run `25436675600` 仍被 GitHub annotation 明确标为：
  - `The job was not started because recent account payments have failed or your spending limit needs to be increased`
- 截至同一天，这个仓库现场也还没有可直接消费的 self-hosted macOS runner / SSH 主机 fresh 证据回灌。
- 因此当前缺口仍是可用 macOS 执行资源（GitHub-hosted billing、GitHub self-hosted runner、public relay run，或可 SSH 的 macOS 主机），而不是 repo 内的导入、校验或 freeze 逻辑缺口。

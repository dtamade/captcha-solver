# fafafa.core.simd 最终交接总结

这份文档给下一位维护者一个简短但完整的现状说明：现在这个模块已经整理到什么程度、哪些边界比较稳、接下来最值得做什么。

如果你只想看“现在该做什么”，再看 `docs/fafafa.core.simd.checklist.md`。

## 当前状态

`fafafa.core.simd` 已经完成一轮较大规模的“低风险结构收口”。

重点不是改变语义，而是把原来集中在少数超大 Pascal 单元里的内容，按现有注释边界拆成主单元 + include 片段的结构，降低 review 成本和定位成本。

当前已经完成的方向包括：

- 主入口层收口：`simd.pas` 的类型与框架包装已拆到 include。
- 派发层收口：`dispatch` 的 hook 管理、`cpuinfo` 的 backend 选择已拆出。
- 后端注册区收口：主要 backend 的 register / initialization 区块已拆出。
- 后端辅助区收口：`AVX2`、`AVX-512`、`NEON` 的 facade / fallback / family 已经拆到较细粒度。
- 测试文件保持稳定：测试文件拆分尝试已回滚，不再继续沿那条路推进。
- 稳定边界已收紧：公开 façade 是稳定入口，`TSimdDispatchTable` 只按 in-repo dispatch contract 理解，不再误读成 public binary ABI。
- backend 状态语义已拉直：现在明确区分 `supported_on_cpu / registered / dispatchable / active` 四层视图。
- 性能收口已完成主判断：`VecI16x32Add`、`VecU8x64Max` 保留复用；`VecU32x16Mul` 仅观察；`VecU64x8Add`、`VecF32x4Add` 降级观察。
- dispatch contract 已补 machine-readable signature guard：`gate` 默认会校验 `TSimdBackendInfo` / `TSimdDispatchTable` 的声明签名没有漂移。

## 现在哪些地方比较稳

如果只是继续维护，不想冒险，这些区域可以认为已经进入“相对稳态”：

- `src/fafafa.core.simd.pas`
- `src/fafafa.core.simd.dispatch.pas`
- `src/fafafa.core.simd.cpuinfo.pas`
- `src/fafafa.core.simd.avx2.pas`
- `src/fafafa.core.simd.avx512.pas`
- `src/fafafa.core.simd.neon.pas`
- 对应的 `*.register.inc` / `*.facade.inc` / `*.family.inc`

这些文件不是不能继续改，而是已经完成了最有价值的结构性整理。继续改动时，更多应该是“按需修正”而不是“继续为拆分而拆分”。

## 哪些地方暂时不要再硬拆

### `src/fafafa.core.simd.sse2.pas`

这是当前最明确的稳定边界。

原因不是它不能维护，而是继续做细颗粒物理拆分时，风险已经明显高于收益：

- 它同时承担 128-bit 基线实现与大量 256/512 仿真路径。
- 它里面混合了 fallback、宽向量仿真、mask/select、舍入、数学函数等多个主题。
- Pascal 对声明区 / 实现区 / include 插入位置比较敏感，继续切细容易触发编译器级问题。

结论很简单：

- 可以继续读、继续修、继续补文档。
- 但不建议再做高频物理拆分，除非先单独做一版 `SSE2` 重构设计。

## 验证基线

结构性改动之后，最值得优先跑的是这三条：

```bash
bash tests/fafafa.core.simd/BuildOrTest.sh test --suite=TTestCase_DispatchAPI
bash tests/fafafa.core.simd/BuildOrTest.sh test --suite=TTestCase_DirectDispatch
bash tests/fafafa.core.simd/BuildOrTest.sh gate
```

它们分别覆盖：

- dispatch table 映射是否仍完整
- direct dispatch 是否仍跟随主 dispatch
- gate / completeness / adapter / wiring / coverage 是否还稳定

如果是 release / closeout 收口，再补这两条：

```bash
bash tests/fafafa.core.simd/BuildOrTest.sh gate-strict
bash tests/fafafa.core.simd/BuildOrTest.sh freeze-status
```

`closeout-release` 已经是当前推荐的 cross-ready release/closeout 入口。

```bash
FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh closeout-release SIMD-YYYYMMDD-152
```

它固定把 `impl-smoke-x86 -> closeout-host-local -> win-evidence-preflight -> win-evidence-via-gh -> freeze-status` 串成一条 canonical 主线；只有在你明确要拆分诊断 Windows 手工路径或单独复验某一步时，才再退回下面这些低层 helper。

如果目标是把 Darwin native runtime 也收进最终完成态，则当前完整入口是：

```bash
FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh closeout-release-full SIMD-YYYYMMDD-152
```

默认 GH 路径（`SIMD_DARWIN_EVIDENCE_RUNNER_MODE=hosted`）下，它会先执行 `darwin-evidence-preflight`，再进入 `closeout-release -> darwin-evidence-via-gh`。
这样如果 hosted billing 或 self-hosted runner 可用性已经明确阻塞，full closeout 会更早 fail-close，而不是先跑完整条 Linux/QEMU/Windows 重链路。

GitHub workflow 路径现在通过 `SIMD_DARWIN_EVIDENCE_RUNNER_MODE=hosted|self-hosted` 选择 runner 类型；默认仍是 `hosted`。如果切到 `self-hosted`，默认标签示例为：

- `SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON='["self-hosted","macOS","X64"]'`
- `SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON='["self-hosted","macOS","ARM64"]'`

当前 helper / preflight 还要求两条 arch lane 同模式，不支持 `x86_64=self-hosted`、`aarch64=hosted` 这类混搭。

如果不走 GitHub workflow，而是已经有真实 Darwin artifacts 或可 SSH 的 macOS 主机，则继续用 `darwin-evidence-from-import` / `darwin-evidence-via-ssh` 这两条 lane 补齐 Darwin native evidence。`darwin-evidence-preflight` 在 self-hosted 模式下会检查 runner 可用性，不再只看 recent billing block。
如果仍想保持高层入口 `closeout-release-full`：
- `SIMD_DARWIN_EVIDENCE_MODE=import` 时，用 `SIMD_DARWIN_EVIDENCE_IMPORT_SOURCES` 提供空白分隔的 source dirs
- `SIMD_DARWIN_EVIDENCE_MODE=ssh` 时，用 `SIMD_DARWIN_EVIDENCE_SSH_SPECS` 提供空白分隔的 `ssh-target=remote-repo-root` specs
- import/ssh 模式现在也会先做输入预检，再进入 `closeout-release`
- 如果 private repo 的 GitHub-hosted macOS billing 被卡住，但还能使用 public repo，可先执行 `tests/fafafa.core.simd/export_darwin_public_relay_snapshot.sh` 导出 committed snapshot，到 public relay repo 跑同一份 `simd-macos-runtime-evidence.yml`，再在本仓库用 `SIMD_DARWIN_EVIDENCE_REPO=owner/public-relay ... BuildOrTest.sh darwin-evidence-via-gh <batch> <run-id>` 导回证据。
- 当前 `origin` 是 private；public relay 会公开 committed snapshot，所以 `export_darwin_public_relay_snapshot.sh` 与 `prepare_darwin_public_relay_worktree.sh` 现在都要求显式 `SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1`。
- 如果不想改动 public repo 主工作树，再套一层：`SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1 bash tests/fafafa.core.simd/prepare_darwin_public_relay_worktree.sh /path/to/public-repo /tmp/simd-darwin-relay-worktree`。这条 helper 会在独立 worktree + 分支里装载 snapshot，并默认生成本地 relay commit，但不会自动 push。
- workflow 现在额外监听 `simd-darwin-relay-*`，因此正式自动化入口可以使用唯一临时 relay branch，避免复用 source branch。
- 正式一键入口：`SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1 SIMD_DARWIN_PUBLIC_RELAY_REPO_PATH=/path/to/public-repo SIMD_DARWIN_PUBLIC_RELAY_REPO=owner/public-repo FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh darwin-evidence-via-public-relay SIMD-DARWIN-YYYYMMDD-001`
- 这条 relay 路径不会盲收外部 artifact：helper 会校验下载产物中的 `source_head_sha`（没有时退回 `git_commit`）是否匹配当前源码。

Darwin native evidence root 的接口约定也已经固定：

- `SIMD_DARWIN_NATIVE_EVIDENCE_ROOT`：主要给 verifier 使用，freeze-status 也兼容读取
- `SIMD_FREEZE_DARWIN_NATIVE_EVIDENCE_ROOT`：专门给 freeze-status 使用；若和前者并存，则 freeze-status 以它为准

如果需要 Windows 证据闭环，优先主入口：

```bash
FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh win-evidence-via-gh SIMD-YYYYMMDD-152
FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh freeze-status
```

如果走手工 Windows 实机路径，则顺序应为：`evidence-win-verify -> SIMD_GATE_REQUIRE_WINDOWS_EVIDENCE=1 + SIMD_GATE_QEMU_CPUINFO_NONX86_EVIDENCE=1 gate -> win-closeout-finalize -> freeze-status`。

## 常见假失败

有些失败看起来像回归，其实只是运行方式问题。

### `Text file busy`

这通常是并发构建 / 运行同一个测试二进制导致的，不一定是代码问题。

处理方式：

- 顺序重跑同一命令
- 以顺序重跑结果为准

### `Function nesting > 31`

这通常表示 Pascal 文件的声明区 / 实现区 / include 边界被切坏了。

处理方式：

- 不要继续在坏状态上叠加拆分
- 先恢复到最近的稳定结构
- 再决定是否真的值得继续拆

## 后续最值得做的 3 件事

### 1. 保持文档同步

现在最有价值的工作，不是继续硬拆代码，而是让结构说明一直跟上代码现状。

优先维护：

- `docs/fafafa.core.simd.md`
- `src/fafafa.core.simd.README.md`
- `docs/fafafa.core.simd.maintenance.md`
- `docs/fafafa.core.simd.map.md`

### 2. 只做高 ROI 改动

如果未来要加功能或修 bug，建议只改真正需要动的层，且优先级按下面排：

- 第一优先级：稳定边界、evidence contract、runbook/真相源文档一致性
- 第二优先级：继续复用已证实 ROI 的 fast-path 模式（`VecI16x32Add`、`VecU8x64Max`）
- 第三优先级：`VecU32x16Mul` 仅低成本观察
- 降级观察：`VecU64x8Add`、`VecF32x4Add`

落到代码层时，仍然建议：

- 先看 `dispatch` / `cpuinfo`
- 再看对应 backend 的 `register.inc`
- 最后看对应 family / facade include

不要一上来就大范围横跨多个 backend 重排。

### 3. 如需继续重构，先写设计

尤其是 `SSE2` 这种已经接近边界的文件。

如果真的还想继续做结构性重构，最好先写一页短设计，说明：

- 为什么还要拆
- 想拆哪一层
- 预计回报是什么
- 风险怎么控

没有这个前置设计时，继续硬拆通常得不偿失。

## 一句话交接

当前 `SIMD` 子系统已经完成了大部分高价值、低风险的结构收口；继续维护时，优先做 stable boundary / evidence / 文档真相源同步，以及少量高 ROI 改动，不建议再对 `SSE2` 做激进物理拆分，也不建议把低 ROI benchmark 项重新拉回主线。

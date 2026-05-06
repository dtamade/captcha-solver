# Task Plan: SIMD 实现质量审查与收口（本轮）

## Goal
在不重开接口设计争论的前提下，收口 `fafafa.core.simd` 当前实现质量问题，并把“离完整完成还差什么证据”说清楚。

## Current Batch
- 目标问题：当前 repo-local closeout 已经 green，但 Darwin 仍只有 compile-level proof，缺 native macOS runtime smoke；而 native workflow 现已被外部 GitHub Billing 阻塞
- 目标收口：
  - 补齐 `tests/fafafa.core.simd.publicabi/BuildOrTest.sh` 的 Darwin runner 兼容性
  - 新增 dedicated fail-close GitHub Actions workflow，分别在 `macos-15-intel` / `macos-14` 跑 native runtime 证据
  - 用真实 workflow run 证明 Darwin native runtime 是否通过，而不是继续拿 compile smoke 代替
  - 如果 workflow 被外部环境阻塞，明确把 blocker 收敛到 runner/billing 层，而不是继续误判为 SIMD 代码未完成

## Next Batch
- 目标问题：当前需要拿到一个可执行的 macOS runner 环境，否则 Darwin native runtime 无法继续收口
- 目标收口：
  - 若 GitHub-hosted macOS runner 恢复可用，则重跑 dedicated workflow 并检查原始日志与 artifacts
  - 若有 self-hosted macOS runner，则把 workflow/job 或命令迁移过去
  - 只有拿到原生 runtime 结果后，才回写 closeout/docs 真相源

## Steps
- [x] 确认 `FillScalarOps` 的 mapped slots 都可从 `FillBaseDispatchTable` 派生
- [x] 将 `FillScalarOps` 改为从 dispatch baseline 派生
- [x] 增加 scalar roundtrip regression test
- [x] 跑 `git diff --check`、`adapter-sync`、`TTestCase_DispatchAllSlots`
- [x] 将 scalar truth-source uniqueness 并入 `adapter-sync`
- [x] 修正接口文档真相源，明确 interface direct evidence
- [x] 修复 `FillScalarOps` 的 managed local 显式初始化缺口
- [x] 恢复普通 `gate` 为 PASS
- [x] fresh `closeout-host-local` 复跑到 QEMU 阶段，确认其余实现链路均为绿色
- [x] 以当前源码重新拿到 fresh QEMU non-x86 evidence
- [x] 以当前源码重新拿到 fresh QEMU cpuinfo non-x86 evidence（arm/v7 arm64 riscv64）
- [x] 以当前源码重新拿到 fresh QEMU experimental compiler-ready evidence
- [x] 以当前源码重新拿到 valid Windows evidence
- [x] 基于 fresh evidence 重新确认 `freeze-status`
- [x] 识别 Darwin 剩余缺口真实是 native runtime smoke，而不是 repo-local compile/gate 仍红
- [x] 补齐 `tests/fafafa.core.simd.publicabi/BuildOrTest.sh` 的 Darwin runner 兼容点（`.dylib` / `nm -gU` / 无 `-ldl`）
- [x] 新增 dedicated macOS runtime evidence workflow 草案
- [x] 触发 native macOS runtime evidence workflow
- [x] 将 native macOS runtime 证据链收成 repo-local entrypoint（`evidence-darwin-native`）
- [ ] 获得可执行的 macOS runner 环境（当前 GitHub-hosted macOS 被 Billing 拦截）
- [ ] 验证 native macOS runtime evidence workflow 真实执行结果
- [ ] 将 macOS native runtime 结果回写到 closeout 真相源

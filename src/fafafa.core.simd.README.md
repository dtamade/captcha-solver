# fafafa.core.simd - 现代 SIMD 框架

高性能、跨平台的 SIMD (单指令多数据) 向量运算框架，为 FreePascal 提供类似 Rust portable-simd 的 API。

## 先看什么

如果你是第一次进入这个模块，建议按下面顺序读：

- **想直接使用公开 API**：先看 `docs/fafafa.core.simd.api.md`，再看 `examples/simd_ops_demo.lpr`（当前示例按真实分层显式导入 `fafafa.core.simd` + `fafafa.core.simd.api`）
- **想先把接口边界看清楚**：看 `docs/fafafa.core.simd.interface.md`
- **想切 runtime backend / 看 control-plane**：默认可直接用 `fafafa.core.simd` 里的 `GetCPUInfo` / `GetCurrentRuntimeSnapshot` / `TrySetCurrentBackend` / `SetCurrentBackend` / `ResetCurrentBackendSelection`；如果想按层导入，再看 `src/fafafa.core.simd.runtime.pas`
- **想看 external/public ABI wrapper**：看 `docs/fafafa.core.simd.publicabi.md`
  - Linux smoke：`bash tests/fafafa.core.simd.publicabi/BuildOrTest.sh test`
  - Windows smoke：`tests\fafafa.core.simd.publicabi\BuildOrTest.bat test`
  - 稳定承诺：`docs/fafafa.core.simd.publicabi.stability.md`
- **想理解模块全貌**：看 `docs/fafafa.core.simd.md`
- **想维护或修改实现**：看 `docs/fafafa.core.simd.map.md`、`docs/fafafa.core.simd.maintenance.md`、`docs/fafafa.core.simd.checklist.md`
- **想做完整 release closeout**：直接运行 `FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh closeout-release SIMD-YYYYMMDD-152`
  - 固定顺序：`impl-smoke-x86 -> closeout-host-local -> win-evidence-preflight -> win-evidence-via-gh -> freeze-status`
- **想做全平台 full closeout**：直接运行 `FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh closeout-release-full SIMD-YYYYMMDD-152`
  - 默认 GH runner 模式（`SIMD_DARWIN_EVIDENCE_RUNNER_MODE=hosted`）：`darwin-evidence-preflight -> closeout-release -> darwin-evidence-via-gh`
  - 这样如果 Darwin runner / billing 已明确不可用，会更早 fail-close，不再先跑完整条 Linux/QEMU/Windows 重链路
  - 也可切到 `SIMD_DARWIN_EVIDENCE_RUNNER_MODE=self-hosted`
  - self-hosted 默认标签示例：`SIMD_DARWIN_EVIDENCE_X64_RUNS_ON_JSON='["self-hosted","macOS","X64"]'`、`SIMD_DARWIN_EVIDENCE_AARCH64_RUNS_ON_JSON='["self-hosted","macOS","ARM64"]'`
  - 两条 Darwin arch lane 必须同模式；当前不支持 hosted/self-hosted 混搭
  - 如果改走 `SIMD_DARWIN_EVIDENCE_MODE=import`，先通过 `SIMD_DARWIN_EVIDENCE_IMPORT_SOURCES` 提供空白分隔的 source dirs，再执行同一个 `closeout-release-full`
  - 如果改走 `SIMD_DARWIN_EVIDENCE_MODE=ssh`，先通过 `SIMD_DARWIN_EVIDENCE_SSH_SPECS` 提供空白分隔的 `ssh-target=remote-repo-root` specs，再执行同一个 `closeout-release-full`
  - import/ssh 两条模式现在也会先做输入预检，再进入 `closeout-release`
  - 如果私有仓库 GH billing 被卡住，但还能使用公开仓库，可以先用 `SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1 bash tests/fafafa.core.simd/export_darwin_public_relay_snapshot.sh /tmp/simd-darwin-public-relay` 导出 committed snapshot 到 public relay repo，再在本仓库用 `SIMD_DARWIN_EVIDENCE_REPO=owner/public-relay ... BuildOrTest.sh darwin-evidence-via-gh <batch> <run-id>` 导回证据
  - 当前 `origin` 是 private；public relay 会公开 committed snapshot，建议使用临时专用 public relay repo/branch，并在导回 artifact 后清理
  - 如果不想碰 public repo 主工作树，先用 `SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1 bash tests/fafafa.core.simd/prepare_darwin_public_relay_worktree.sh /path/to/public-repo /tmp/simd-darwin-relay-worktree [source-ref] [branch]` 准备独立 relay worktree；它会在单独分支里装载 snapshot 并生成本地提交，但不会自动 push
  - `.github/workflows/simd-macos-runtime-evidence.yml` 现在也监听 `simd-darwin-relay-*`，正式自动化入口会用唯一临时 relay branch，避免复用 source branch
  - 一键入口：`SIMD_DARWIN_PUBLIC_RELAY_ALLOW_PUBLISH=1 SIMD_DARWIN_PUBLIC_RELAY_REPO_PATH=/path/to/public-repo SIMD_DARWIN_PUBLIC_RELAY_REPO=owner/public-repo FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh darwin-evidence-via-public-relay SIMD-DARWIN-YYYYMMDD-001`
  - Darwin native root 约定：`SIMD_DARWIN_NATIVE_EVIDENCE_ROOT` 主要给 verifier，用 `SIMD_FREEZE_DARWIN_NATIVE_EVIDENCE_ROOT` 可单独覆盖 freeze-status，且 freeze 优先读后者
- **想知道当前稳定边界**：看 `docs/fafafa.core.simd.handoff.md` 与 `src/fafafa.core.simd.STABLE`
  - machine-readable guard：`FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh interface-completeness`
  - 接口批次直接证据：`RuntimeAPI + PublicAbi + cpuinfo global alias`
    - `FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh test --suite=TTestCase_RuntimeAPI`
    - `FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd/BuildOrTest.sh test --suite=TTestCase_PublicAbi,TTestCase_PublicAbiTextProbe`
    - `FAFAFA_BUILD_MODE=Release bash tests/fafafa.core.simd.cpuinfo/BuildOrTest.sh test --suite=TTestCase_Global`
- **想快速看这轮收尾结果和回归矩阵**：看 `docs/fafafa.core.simd.closeout.md`

有两个文件需要特别区分：

- `src/fafafa.core.simd.architecture.md`：当前实现导向的架构说明，适合维护者阅读
- `src/fafafa.core.simd.next-steps.md`：历史草案，保留是为了追溯背景，不应再作为当前 API / 架构真相源

## 示例入口

- `examples/simd_ops_demo.lpr`：当前 canonical 分层示例，展示 `fafafa.core.simd` + `fafafa.core.simd.api` 的真实公开 API 用法
- `examples/example_simd_dispatch.pas`：概念演示（conceptual demo），用来解释“按 CPU 特性挑选实现”的思路，不代表真实后端注册或派发接线方式

## Stable / Experimental 边界

先看结论：`fafafa.core.simd` 的**公开 façade** 可以按稳定入口来理解，`TSimdDispatchTable` 当前只应视为**仓库内稳定 dispatch contract**，不是 public binary ABI；后端成熟度也并不完全相同。

- **稳定面**：`fafafa.core.simd` / `fafafa.core.simd.api` / `fafafa.core.simd.runtime` 对外暴露的公开 façade，以及 `TSimdDispatchTable` 这类已明确写入稳定约束的 in-repo dispatch contract
- **后端成熟度有差异**：`Scalar`、`SSE2`、`AVX2`、`NEON`、`sbRISCVV` 都属于当前默认维护主线；`AVX-512` 受构建配置和验证范围影响，而 RVV inline-asm lane 仍需要单独看 compiler/opcode gate
- **`sbRISCVV` 默认进入 native umbrella**：在 RISC-V 构建上，`fafafa.core.simd` 会默认接线 `fafafa.core.simd.riscvv`；不再要求额外的 experimental opt-in define
- **experimental intrinsics 默认隔离**：实验性 intrinsics 已有默认入口隔离检查，不属于默认 stable surface；默认入口链路不会把这些实验单元直接暴露成常规公开入口

这意味着：**可以把公开 API 当成稳定入口使用，但不要把当前 `TSimdDispatchTable` 误读成 public binary ABI，也不要把每个 backend 都默认理解成同等成熟、同等验证深度。**

## 特性

- **多后端支持**: Scalar / SSE2 / SSE3 / SSSE3 / SSE4.1 / SSE4.2 / AVX2 / AVX-512 / ARM NEON
- **自动派发**: 运行时检测 CPU 特性，自动选择最优后端
- **零开销抽象**: 内联函数 + 函数指针表，无额外运行时开销
- **类型安全**: 强类型向量，编译期防止类型混用
- **Rust 风格别名**: `f32x4`, `i32x8` 等便捷类型别名

## 快速开始

```pascal
uses fafafa.core.simd;

var
  a, b, c: TVecF32x4;  // 或使用 f32x4 别名
begin
  // 创建向量
  a := VecF32x4Splat(1.5);     // [1.5, 1.5, 1.5, 1.5]
  b := VecF32x4Splat(2.0);     // [2.0, 2.0, 2.0, 2.0]

  // 算术运算
  c := VecF32x4Add(a, b);      // [3.5, 3.5, 3.5, 3.5]
  c := VecF32x4Mul(a, b);      // [3.0, 3.0, 3.0, 3.0]

  // 聚合运算
  WriteLn(VecF32x4ReduceAdd(c));  // 输出: 12.0
end;
```

## 向量类型

### 128-bit 向量
| 类型 | 别名 | 元素类型 | 元素数 |
|------|------|----------|--------|
| TVecF32x4 | f32x4 | Single | 4 |
| TVecF64x2 | f64x2 | Double | 2 |
| TVecI32x4 | i32x4 | Int32 | 4 |
| TVecI64x2 | i64x2 | Int64 | 2 |
| TVecI16x8 | i16x8 | Int16 | 8 |
| TVecI8x16 | i8x16 | Int8 | 16 |

### 256-bit 向量 (AVX)
| 类型 | 别名 | 元素类型 | 元素数 |
|------|------|----------|--------|
| TVecF32x8 | f32x8 | Single | 8 |
| TVecF64x4 | f64x4 | Double | 4 |
| TVecI32x8 | i32x8 | Int32 | 8 |

### 512-bit 向量 (AVX-512)
| 类型 | 别名 | 元素类型 | 元素数 |
|------|------|----------|--------|
| TVecF32x16 | f32x16 | Single | 16 |
| TVecF64x8 | f64x8 | Double | 8 |
| TVecI32x16 | i32x16 | Int32 | 16 |

## API 概览

### 算术运算
```pascal
VecF32x4Add(a, b)    // 加法
VecF32x4Sub(a, b)    // 减法
VecF32x4Mul(a, b)    // 乘法
VecF32x4Div(a, b)    // 除法
VecF32x4Fma(a, b, c) // 融合乘加: a*b + c
```

### 比较运算
```pascal
VecF32x4CmpEq(a, b)  // 相等，返回 TMask4
VecF32x4CmpLt(a, b)  // 小于
VecF32x4CmpLe(a, b)  // 小于等于
VecF32x4CmpGt(a, b)  // 大于
VecF32x4CmpGe(a, b)  // 大于等于
VecF32x4CmpNe(a, b)  // 不等
```

### 数学函数
```pascal
VecF32x4Abs(a)           // 绝对值
VecF32x4Sqrt(a)          // 平方根
VecF32x4Min(a, b)        // 逐元素最小值
VecF32x4Max(a, b)        // 逐元素最大值
VecF32x4Clamp(a, lo, hi) // 钳位
VecF32x4Floor(a)         // 向下取整
VecF32x4Ceil(a)          // 向上取整
VecF32x4Round(a)         // 四舍五入
```

### 聚合/归约
```pascal
VecF32x4ReduceAdd(a)  // 水平求和
VecF32x4ReduceMin(a)  // 水平最小值
VecF32x4ReduceMax(a)  // 水平最大值
VecF32x4ReduceMul(a)  // 水平求积
```

### 向量数学 (3D/4D)
```pascal
VecF32x4Dot(a, b)       // 4元素点积
VecF32x3Dot(a, b)       // 3元素点积 (忽略 w)
VecF32x3Cross(a, b)     // 叉积
VecF32x4Length(a)       // 向量长度
VecF32x4Normalize(a)    // 归一化
```

### 饱和算术
```pascal
VecI8x16SatAdd(a, b)  // 有符号 8-bit 饱和加法
VecI8x16SatSub(a, b)  // 有符号 8-bit 饱和减法
VecU8x16SatAdd(a, b)  // 无符号 8-bit 饱和加法
VecU8x16SatSub(a, b)  // 无符号 8-bit 饱和减法
VecI16x8SatAdd(a, b)  // 有符号 16-bit 饱和加法
VecI16x8SatSub(a, b)  // 有符号 16-bit 饱和减法
```

### 内存操作
```pascal
VecF32x4Load(p)             // 加载 (非对齐)
VecF32x4LoadAligned(p)      // 加载 (16字节对齐)
VecF32x4Store(p, v)         // 存储 (非对齐)
VecF32x4StoreAligned(p, v)  // 存储 (16字节对齐)
```

### Mask 操作
```pascal
Mask4All(mask)      // 所有位都为 true?
Mask4Any(mask)      // 任意位为 true?
Mask4None(mask)     // 所有位都为 false?
Mask4PopCount(mask) // 为 true 的位数
Mask4FirstSet(mask) // 第一个为 true 的索引
```

## 后端管理

```pascal
uses
  fafafa.core.simd.base,
  fafafa.core.simd.runtime;

// 获取当前后端
backend := GetCurrentBackend;  // 返回 TSimdBackend 枚举

// 强制使用特定后端
SetCurrentBackend(sbAVX2);

// 四层状态语义：
// supported_on_cpu  -> GetSupportedBackendList / GetBestSupportedBackend (cpuinfo 推荐名)
// registered        -> GetRegisteredBackendList / IsBackendRegisteredInBinary
// dispatchable      -> GetDispatchableBackendList
// active            -> GetCurrentRuntimeSnapshot.CurrentBackend / GetCurrentBackend

// 查询当前二进制里已经注册的后端（不等同于 CPU 一定支持）
backends := GetRegisteredBackendList;
ok := IsBackendRegisteredInBinary(sbAVX2);

// 查询当前二进制里真正可派发的后端（CPU 支持 + 已注册 + 标记可用）
backends := GetDispatchableBackendList;

// 恢复 automatic selection
ResetCurrentBackendSelection;

// 查询 CPU/OS 支持的后端（不保证当前二进制一定会选中它）
backends := GetSupportedBackendList;
best := GetBestSupportedBackend;

// 获取当前 active backend 的元数据
info := GetCurrentBackendInfo;
WriteLn(info.Name);          // 例如 'AVX2' / 'SSE2' / 'Scalar'
WriteLn(info.Description);   // 当前 active backend 的描述
```

模块族内的兼容入口 `GetCPUInformation`、`GetAvailableBackendList`、`GetAvailableBackends`、`GetBestBackendOnCPU`、`TryForceBackend`、`ForceBackend`、`ResetBackendSelection` 仍然可用，但新代码更推荐使用上面的 canonical 名称。
其中 `GetAvailableBackends` / `GetBestBackendOnCPU` 继续归 `fafafa.core.simd.cpuinfo` 所有；顶层 `fafafa.core.simd` 故意只重导出 `GetSupportedBackendList` / `GetBestSupportedBackend` 这组更清晰的 CPU capability 入口。
更底层的 `IsBackendAvailableOnCPU` / `GetActiveBackend` / `SetActiveBackend` / `ResetToAutomaticBackend` 继续存在于 `fafafa.core.simd.dispatch`，主要面向维护和测试，不再作为默认 control-plane 入口推荐。

## 对齐内存分配

```pascal
var
  p: PSingle;
begin
  // 分配 16 字节对齐内存
  p := AlignedAlloc(SizeOf(Single) * 4, 16);
  try
    VecF32x4StoreAligned(p, v);
  finally
    AlignedFree(p);
  end;
end;
```

## 高级：门面函数

SIMD 加速的内存/字符串操作：

```pascal
// 内存操作
MemEqual(a, b, len)        // 快速内存比较
MemFindByte(p, len, val)   // 查找字节
MemCopy(src, dst, len)     // 内存复制
MemSet(dst, len, val)      // 内存填充

// 字符串操作
Utf8Validate(p, len)       // UTF-8 验证
ToLowerAscii(p, len)       // ASCII 转小写
ToUpperAscii(p, len)       // ASCII 转大写
AsciiIEqual(a, b, len)     // ASCII 忽略大小写比较

// 统计操作
SumBytes(p, len)           // 字节求和
CountByte(p, len, val)     // 计数特定字节
BitsetPopCount(p, len)     // 位集合 popcount
```

## 性能提示

1. **使用对齐内存**: 16/32/64 字节对齐可提高 10-20% 性能
2. **避免频繁后端切换**: 后端切换有少量开销
3. **批量操作**: SIMD 在批量数据上效果最佳
4. **注意数据依赖**: 避免连续操作间的数据依赖

## 架构

```
┌─────────────────────────────────────────┐
│     高级 API (fafafa.core.simd.pas)     │  ← 用户接口
├─────────────────────────────────────────┤
│   派发层 (fafafa.core.simd.dispatch)    │  ← 运行时后端选择
├─────────────────────────────────────────┤
│  后端实现层 (scalar/sse2/avx2/neon...)  │  ← 硬件特定优化
├─────────────────────────────────────────┤
│   基础设施层 (base/cpuinfo/memutils)    │  ← 类型定义、工具
└─────────────────────────────────────────┘
```

详细架构设计参见 `src/fafafa.core.simd.architecture.md`。

## 代码组织

当前代码组织采用“主单元 + include 片段”的方式收口大文件：

- `fafafa.core.simd.pas` 已拆出 `types` / `framework` 相关 include，保持对外 API 不变。
- `fafafa.core.simd.dispatch.pas` 已拆出 hook 管理；`fafafa.core.simd.cpuinfo.pas` 已拆出 backend 选择逻辑。
- `AVX2`、`AVX-512`、`NEON` 的 register / facade / family / fallback 区块已经按注释边界拆出。
- `SSE2` 仍然保留更多主体实现；这是有意为之，因为它已经接近“继续物理拆分风险大于收益”的边界。

如果你要理解当前实现，建议先从 `fafafa.core.simd.pas`、`fafafa.core.simd.dispatch.pas`、`fafafa.core.simd.cpuinfo.pas` 读起，再看各 backend 的注册入口与 `*.facade.inc`。其中多数 backend 的注册入口在 `*.register.inc`，但 `SSE2` 当前直接保留在 `fafafa.core.simd.sse2.pas`。

更偏维护视角的说明，见 `docs/fafafa.core.simd.maintenance.md`；更短的阅读地图见 `docs/fafafa.core.simd.map.md`。



## 许可证

与 fafafa.core 主项目相同。

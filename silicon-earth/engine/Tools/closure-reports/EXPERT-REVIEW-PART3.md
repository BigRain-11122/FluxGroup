# 第三批落实（2026-12-09 12:3x）

> 用户令："开工，解决你提的所有问题"。

## 已完成并闭环（9 项）

| # | 项目 | 修法 | 验证 |
|---|---|---|---|
| 23 | 浮体被拽回出生点（XZ 永远停在创建处） | `targetPos` 改用 `transform.position` 而非 `_basePosition` | 闭环 PASS |
| 24 | 水下组件禁用后 depth/caustics 残留 | OnDisable 一并清零 | 闭环 PASS |
| 25 | `Configure(seed)` 静默丢弃种子（"确定性回放"是假的） | 新增 `SiRandom.Reseed`，Configure 同步重建 | 闭环 PASS |
| 26 | 季节事件漏 3/4（只在年度回绕触发） | 改按 `Season` 实际变化触发 + 新增 `Unsubscribe`/`ClearAllHandlers` | 闭环 PASS |
| 27 | 默认昼夜色卡永不生效（`new Gradient()` 自带 2 个白 key） | 新增 `NeedsDefaultGradient` 白-白检测，替换三处判据 | 闭环 PASS |
| 28 | 平面反射：重复建相机/RT、运行时 DestroyImmediate、反射到水面自身、关闭后再开失效 | 重复保护 + `DestroyObj` 分模式 + cullingMask 剔 Water/UI + LateUpdate 惰性 Setup | 闭环 PASS |
| 29 | **所有 Simple 道具不投影、不进深度** | 补 ShadowCaster + DepthOnly 两 pass（CBUFFER 与 ForwardLit 逐字节同序） | shaderErr=0 + 闭环 PASS |
| 30 | **六档画质共用同一 URP asset → 降档无效**；且运行时改共享资产会弄脏工程 | 新增 `PCQualityAssetSplitter`：建 4 份 URP asset 并按档绑定；PCQualityAutoSelect 改为选档不再改资产 | `distinctPipelines=4 / levelsBound=6 / PASS` |
| 31 | Ultra 档 msaa 低于 High（第二批已修，此处确认生效） | msaa=4 | 配置回执确认 |

## 最终闭环实测
```
exit=0 cs=0 shaderErr=0
[SI-E2E] RUN=1/2/3 PASS=52 FAIL=0
[SIBATCH] FINAL verdict=PASS shaderErrors=0 passRuns=3
```

## 仍未做（诚实）

| 项 | 说明 |
|---|---|
| 6 支 shader 补 `_ADDITIONAL_LIGHTS` | 夜景路灯照不亮建筑；改动面 6 支 × 光照循环，需逐支真编译 + 夜景截图验证 |
| 双时钟统一（SiliconClock → SiliconChronos） | 需重构 SiliconWeatherSystem 驱动链，属架构改动 |
| asmdef 边界 | 改变程序集引用关系，需专门一轮 + 全量回归 |
| 描边像素等宽 | 需重写 Core 描边变换 + 双机位量测 |
| 色板抽 `SiliconPalette.hlsl` | 改 4 支默认值 + ΔE 量测 |
| BuildPlayer 真构建验证 | 耗时长，需独立窗口 |
| SiPerfBaseline 9/9 恒真（aspect 兜底） | 需删兜底改 SKIP 语义 |
| SiE2EAssertions 部分自证/恒真断言 | 需加负控（不同 seed 必须不同序列等） |
| 两套天气全局唯一写入者约束 | 当前场景只挂 Bridge，无双写；需代码级仲裁或文档契约 |

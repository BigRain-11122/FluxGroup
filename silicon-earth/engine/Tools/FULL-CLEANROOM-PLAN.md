# 硅基世界 · 全量自研化/版权化改造总计划（2026-12-08）

> 用户令：全部重写自研化版权化，学习并超过他们，列好计划，并行科学推进，自动化推进，拉起所有专家。
> 方法：clean-room——读商业资产的**功能契约与观感目标**，用我方自研命名、字段、算法、结构重写；不复制任何源码、变量名、常量、GUID、文件结构。
> 目标：硅基世界拥有完整自研技术底层（时间/天气/水体/卡通/测试），商业资产只作对照或可选视觉层，最终可完全脱离。

## 0. 红线（违反即返工）

1. 不复制 SW2 / COZY / MK Toon 的代码文本、Shader 源码、变量名、常量、GUID、Profile。
2. 可用：公开数学公式（Gerstner、菲涅尔、色阶量化、状态机原理）、功能需求（波浪/浮力/天气权重）、观感目标。
3. 每批落地必须过：`check_ip_originality.py` PASS + batchmode `-executeMethod SiliconBatchTest.Run` 3/3 PASS。
4. 不回退用户/其他会话改动（MV/social/evidence 等非本线文件）。
5. 商业资产版权声明保留在 `THIRD-PARTY-NOTICES.md`，自研文件头写明 clean-room 声明。

## 1. 模块与并行分工

| 模块 | 商业参照 | 自研目标 | 专家席 |
|---|---|---|---|
| 24h 时钟 | COZY 时间模块 | `SiliconChronos`：真实/虚拟时钟、太阳高度方位、黄金时刻、季节推进 | 时间/天文席 |
| 天气状态机 | COZY 天气档案 | `SiliconAtmosphere`：晴/云/雨/雪/雾/暴风权重、平滑过渡、随机调度 | 天气席 |
| 云雨雪雾视觉 | COZY 粒子/云 | `SiliconSkyLayers`：程序云、降水粒子、雾契约（吃 `_SW_Fog`） | 视觉席 |
| 水体渲染 | SW2 shader | `SiliconWaterSurface`：波浪/深浅/泡沫/菲涅尔/高光/涟漪；已有 `SiliconWaveState` 为状态层 | 水体席 |
| 卡通渲染 | MK Toon | `SiliconToon` 深化：统一色板、环境不双计、屏幕等宽描边、Sky 吃雾、四时段 Volume | 美术席位 |
| 版权合规 | EULA/AI 披露 | EULA 全文、购买凭证、AI 披露实填、POLYGON/MK Toon 构建闸 | 合规席 |
| 测试闭环 | — | EditMode 单测 + E2E 用例扩展（四季/天气/四时刻/性能） | QA 席 |

## 2. 阶段（每阶段闭环 3 次才进下一阶段）

### Phase C1 · 时间内核（我方自研）
- 交付：`SiliconChronos.cs`（时:分、太阳方向、昼夜权重、黄金时刻、季节索引）+ `SiliconChronosTests.cs`。
- 判据：0/6/12/18 四时刻数值断言；无商业类型引用；版权闸 PASS；batchmode 3/3。

### Phase C2 · 天气内核（我方自研）
- 交付：`SiliconAtmosphere.cs`（权重结构、转移、调度、季节概率）+ `SiliconAtmosphereTests.cs`。
- 判据：晴→雨→雪→雾各权重断言；过渡单调；版权闸 PASS；batchmode 3/3。

### Phase C3 · 水体渲染（我方自研）
- 交付：`SiliconWaterSurface.shader` + `SiliconWaterSurfaceCore.hlsl`（复用 `SiliconWaveState` 全局）。
- 判据：深浅色阶、泡沫、菲涅尔、雨涟漪在四时刻可读；ShaderUtil 0 error；版权闸 PASS；batchmode 3/3。

### Phase C4 · 天空/降水/雾（我方自研）
- 交付：`SiliconSkyLayers.cs`（程序云 + 雨雪粒子 + 雾）或 shader 层，吃 `_SW_*`。
- 判据：Rain/Snow/Fog 权重 → 粒子 emission/云覆盖/雾色断言；版权闸 PASS；batchmode 3/3。

### Phase C5 · 卡通深化 + 合规收口
- 交付：统一色板、环境不双计、屏幕等宽描边、Sky 吃雾、四时段 Volume；EULA/披露/构建闸。
- 判据：四时段截图无死黑/过曝；合规件齐；版权闸 PASS；batchmode 3/3。

### Phase C6 · 完全脱离
- 交付：商业资产可临时从构建排除，工程仍可运行（自研底层完整）。
- 判据：排除 SW2/COZY 后 batchmode 3/3 PASS；版权闸 PASS。

## 3. 并行方式

- 专家席只读研究商业资产功能契约，输出设计报告（不写代码，避免冲突）。
- 主会话按阶段亲自落地代码并跑闭环。
- 夜间 schedule 每晚 22:00 按本计划选 1 阶段继续。

## 4. 当前状态

- 已完成：水体状态层 clean-room（`SiliconWaveState/Field/Sample`）、版权闸 PASS、batchmode 3/3。
- 进行中：专家席并行研究（时间/天气/水体/卡通/合规/QA）。
- 未开始：C1–C6 全部。

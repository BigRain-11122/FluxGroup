# 超越指标真机检审计（2026-12-09 11:4x）

> 用户令："自研的任何东西都要学习已有的然后超越并更加优化和完善"。
> 本轮不写对标文档，直接核实 BEAT-THE-BENCHMARK 里"超越指标"是否真机检达标。

## 结论（先给）

- C1/C2 超越点：代码在 + E2E 单测在（前几轮已闭环），本轮未重审。
- **C3-3 是假指标**：写成"CPU/GPU 单一波场真值 误差≤0.05m"，但 GPU `SiliconGerstnerWaves`(HLSL)
  与 CPU `SiliconWaveState.SampleHeight`(C#) **公式不同源**——q 陡峭度/xz 位移/波长衰减
  （0.6^i vs 0.62^i）/法线算法（切线叉乘 vs (-dx,1,-dz)）全不一样。从没做过逐点比对，
  "≤0.05m" 是凭空写的数字。
- 本轮真补：`SiWaveCoherenceProbe.cs`——**CPU 解析法线 vs 自身高度场数值梯度**真机检，
  接进 `SiliconE2EProbe`，batchmode 跑 3 轮全绿。

## 真实验收（batchmode 2026-12-09）

- `WAVE_NORMAL_COHERENT`：289 采样点，max 解析 vs 数值梯度角差 **0.00°**（≤2° 阈值）→ PASS。
- `WAVE_RIVER_NORMAL_COHERENT`：河流模式 max **0.00°** → PASS。
- E2E 52/52 PASS ×3 轮；`SIBATCH FINAL verdict=PASS shaderErrors=0 passRuns=3`。
- CS0234 首轮（新增 .cs 未导入假红）第二次即 0——符合已知判例。

## 诚实标注（不冒充）

- 这次 PASS 证明的是 **CPU 侧自洽**，**不是** C3-3 宣称的 GPU↔CPU 一致性。
- `BEAT-THE-BENCHMARK.md` C3-3 已改为"声称未验证 + 下一步 GPU 读回比对"，不冒充达标。
- C3-1（色阶 ΔE 数值）、C5（描边像素宽差/雾断带）等其它"超越指标"同样多为声称未量测，
  本轮未逐一补，需在"优化完善"后续轮次继续。

## 下一步优化项（按价值排序）

1. **GPU→CPU 真比对**：写 RenderTexture 输出 GPU 波高/法线，逐点比 `SampleHeight`，
   要么证明 ≤0.05m、要么把 CPU/GPU 公式统一到单一真值后重测。
2. C3-1 色阶 ΔE：同机位截水面+地表，算 ΔE 落盘。
3. C5 描边像素宽差：正交/透视各一张，量描边宽度。
4. C2 forecast 回放：同 seed 两实例序列逐位一致断言（代码在，确认 E2E 有断言）。

## 复用原则（本轮沉淀）

"超越"不是写进表格就算——每条超越指标必须回答"用什么真机检证明"，
静态/回执/声称都不算；发现指标与实现不符，宁可改指标标"未验证"也不冒充达标。

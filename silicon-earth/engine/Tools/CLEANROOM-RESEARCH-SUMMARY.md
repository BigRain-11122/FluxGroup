# 全量 clean-room 研究汇总（2026-12-09，六席到齐）

> 用户令：全部重写自研化版权化，学习并超过他们；版权意识、自研意识、不碰 Steam 规则、安全稳定创新前沿。
> 本件汇总六席**只读研究**结论，按 C1–C6 落地顺序编排；不把研究当验证。

## 1. 时间内核（时间席）
- COZY 强绑系统时钟，无纬度/赤纬、无注入时钟与重放；四季仅年相位无语义。
- 超过标准（硬指标，缺一不算）：①可注入时钟+重放；②纬度/季节真实昼长；③显式黄金时刻阈值+迟滞事件。
- 已落地 C1 `SiliconChronos.cs`：ISiSystemClock 注入、Snapshot Save/Restore、赤纬/纬度太阳高度、`DayLengthHours()`、GoldenWeight 阈值、迟滞事件槽、SiMath 自研相位环绕。
- 验收基线：赤道 / 纬度31.2 / 极圈三组昼长；同输入逐位一致。

## 2. 天气内核（天气席）
- COZY：profile 可插拔、加权 chance、后继约束、forecast 队列、过渡协程、云/雾分层、温湿度/积雪/wetness 动力学、事件。
- 我方缺：枚举写死、无 chance/forecast、无动力学、无事件。
- 超过标准：①确定性 xorshift 种子+可回放 forecast；②通道级独立过渡+优先级仲裁；③biome/分区驱动+只读快照事件。
- 设计 `SiliconAtmosphere`：AtmosphereProfile(SO) + WeightedChance + ForecastNext + 独立通道 easing + snow/wetness 动力学 + Raise 事件。

## 3. 水体渲染（水体席）
- SW2 能力：深浅/双向深度、Intersection+Surface 双层泡沫、焦散/折射/水下、反射探针+平面反射、多波、动态涟漪。
- 我方已有 `SiliconWaveState/Field/Sample`（8 个 `_SiWave*` 全局 + CPU Gerstner + CanReach），缺 surface shader。
- C3 `SiliconWaterSurface.shader` + `SiliconWaterSurfaceCore.hlsl`：全 `_SiSurf*` 字段、Forward+Depth 共用同一波位移、色阶深浅/泡沫/菲涅尔/高光、吃 `_SW_*` 天气；折射/焦散/反射/涟漪全 `shader_feature_local` 默认关。
- 数值判据：GPU 波高 vs CPU `SampleHeight` 误差≤0.05m、法线夹角≤10°。
- 超过 SW2：①与 SiliconToon 同色阶语言；②原生吃 `_SW_*`；③CPU/GPU 单一波场真值。

## 4. 卡通深化（卡通席）
- MK Toon：Cel/Banded/Ramp 三模式、各向异性高光、独立 Outline pass 屏幕等宽、材质分件、Rim/Iridescence。
- 我方四缺：色板三套默认值无权威、环境双计（Core + 各 shader SampleSH）、描边 Building/Character 自算不统一、Sky 不吃雾天地断带。
- C5 四件套：统一色板宏、删 SampleSH 双计、描边统一 helper（clip.w/正交补偿）、Sky 加 fog；四时段 Volume 修空 Profile。
- 硬判据：同机位色差≤2/255、描边像素宽差≤1px、雾 0→1 无断带。

## 5. 合规收口（合规席）
- EULA 全文 + 购买凭证归档；POLYGON/MK Toon 构建闸；AI 披露实填；删“完全属于我的”商业资产口径；水体叙事统一为“未复制 SW2 任何代码/GUID”。
- 硬法：《AIGC标识办法》(2025-09-01) 显式标识不可被内部令豁免。

## 6. QA 闭环（QA 席上一轮）
- 静态不算闭环；batchmode 3/3 + 版权闸；失败归零；每轮独立回执。

## 7. 执行纪律（本轮用户令）
1. 版权与自研：clean-room，只读功能契约，不复制表达；每个自研文件头写声明。
2. Steam 安全：不盗用 IP、AI 披露如实、所有权口径准确、POLYGON 不进包。
3. 安全稳定：每批 batchmode 3/3 + 版权闸；数值有限、权重∈[0,1]、单调收敛、种子可复现。
4. 创新前沿：确定性回放、通道级过渡、气候因果链、统一视觉语言、可观测。

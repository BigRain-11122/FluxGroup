# 自研系统"做了但看不到"故障分类学 + 假绿七形态（2026-12-09 · 跨项目复用）

> 背景：硅基世界五席专家群审（shader / C# 运行时 / 对标差距 / 假绿QA / 百万在线架构）
> 后确认：**大量自研功能"存在但游戏里看不到"，根因不是审美，而是装配与契约断裂。**
> 本件把根因抽象成可复用分类，供任何 Unity/游戏项目排查同类问题。

## 一、五类"自研了但看不到"的故障形态（按出现频率）

### 1. 组件未接入场景（死代码级）
症状：代码写得好、单测绿、编辑器工具能出图，但运行时完全无效果。
判据：`rg "组件名"` 只命中自身文件 + 测试/Editor 脚本。
本轮实锚：SiVolumeDriver（四时段后处理）、SiPlanarReflection（反射）、SiFoliageInteractor（踩踏）、
SiliconWaveField/SiliconWaterSample（浮力）、SiliconWeatherDirector（自动天气）、SiliconAtmosphere（气候）——
**七个组件全都没进主场景**。
正法：任何"新系统"完成的定义必须包含"在场景构建器/预制体里挂上 + 运行时日志证明它在跑"。

### 2. 全局变量名分裂（写 A 读 B）
症状：shader 静态检查通过、全局值有限，但画面无变化。
判据：把 C# 里所有 `Shader.SetGlobal*(名字)` 与所有 shader 里实际声明/读取的名字做集合比对。
本轮实锚：shader 读 `_SW_SnowCover/_SW_Wetness2`，两个生产写入方写 `_SW_Snow/_SW_Wetness`；
唯一写对名字的桥全工程零引用 → 雪/湿永不生效，但 E2E 断言（只测"有限"）全绿。
正法：**建一个"全局名契约闸"**——解析 shader 抽出所有全局名，与 C# 写入名、测试读取名三方比对，不一致即红。

### 3. 材质 Properties 遮蔽 SetGlobal
症状：代码明明 SetGlobal，运行时值却不变。
根因：Unity 规则是**材质属性优先于全局**。变量一旦写进 shader 的 Properties 块，
就该由材质驱动；此时 SetGlobal 对它无效。
本轮实锚：Sky shader 把 9 个天空色/太阳方向写进 Properties → 24h 昼夜天空色永远停在材质默认值。
正法：\"天气/时段驱动的变量\" 一律**只做全局**（Properties 留空 + 注释禁止加回）。
注意与 CBUFFER 坑区分：CBUFFER 内声明会让 SetGlobal 失效（同源问题），两者都要防。

### 4. 纯 C# 类没有 MonoBehaviour 宿主
症状：内核类写好了、单测过了，运行时没人 new 它、没人 Step 它。
本轮实锚：`SiliconAtmosphere` 是纯 C# 类，Inspector 无法引用，无人持有 → 气候因果链从未运行。
正法：给纯内核配一个薄宿主组件（持实例 + 每帧驱动 + 注入给消费者 + 暴露 Request API）。
本轮落地：`SiliconAtmosphereHost`。

### 5. 打包时被剥离（编辑器正常、出包异常）
症状：编辑器里一切正常，打包后紫红/丢材质/丢 shader。
判据：`m_AlwaysIncludedShaders` 是否含自研 shader；工程里是否有任何 .mat 引用它。
本轮实锚：9 支自研 shader 在 2589 个材质里 **0 引用**，且不在 AlwaysIncludedShaders → 构建必剥离。
正法：`SiShaderShipGate` 工具（进包 + 建材质 + 读回验证 missing=0），并纳入 CI。

## 二、假绿七形态（本轮全部实证）

| # | 形态 | 实锚 |
|---|---|---|
| 1 | **门禁不查退出码** | queued-closure 只特判锁冲突码，编译失败（exit 1）被记 PASS，实证 3 次 |
| 2 | **同进程跑 N 轮冒充 N 次验证** | 三轮 E2E 在同一进程/同一场景/同一对象上调用，第 2、3 轮读的是第 1 轮写的值 |
| 3 | **只判文件存在不判内容差异** | 视觉脚本 verdict = `written == N`（WriteAllBytes 后 File.Exists，除磁盘满不可能失败）；脚本侧零 MD5 |
| 4 | **自证断言** | `Snap(rain)` 直接写 rain=1，随后断言 rain>0.99——测的是自己刚写的值；过渡状态机一行未测 |
| 5 | **恒真断言** | `Shader.GetGlobalVector` 对未设置的名字返回 (0,0,0,0)，"有限性"检查恒真；分辨率断言后半段 `Screen.width>0` 恒真 |
| 6 | **测试路径绕开生产链** | 截图脚本自己 SetGlobal，绕过生产桥 → 图有雪、游戏没雪 |
| 7 | **工具算法错产出假数据** | 变体预算把 `multi_compile A B C` 算成 2^3 而非 3，报出"Ground 10 亿变体" |

正法（可复用）：
- 回执要带 **ExitCode + mtime > runStart**（拒绝陈旧与失败）；
- N 轮验证必须**跨进程**；
- 视觉验收必须 **MD5 唯一性 + 白名单允许重复**；
- 每条正向断言配一条**负控**（写错名字必须红、不写必须读到默认值）；
- 断言要有**独立期望值**，不能从被测常量反推；
- 工具的算法先自测（用已知答案的样例反向验证）再上产线。

## 三、本轮修掉的关键项（可作 checklist）

1. Ground 三 pass 的 `UnityPerMaterial` CBUFFER 必须逐字节同序（否则 SRP Batcher 整 shader 失效）。
2. `normalize(全局向量)` 必须有零向量保护——HLSL `lerp(x, NaN, 0)` 仍是 NaN，会黑屏。
3. 构建期变体剔除器（`IPreprocessShaders`）只作用于自研 shader，剔除未用软阴影档/顶点附加光/屏幕阴影。
4. 测试探针 `RuntimeInitializeOnLoadMethod` 必须包 `#if UNITY_EDITOR || DEVELOPMENT_BUILD`。
5. 常驻 UI 的 Bootstrap 必须带单例守卫（`FindObjectOfType` 检查）。
6. 性能采样器必须拒绝 headless（`isBatchMode || NullDevice`），否则伪造 GUI 回执。
7. 纯 C# 内核实测：`Configure(seed)` 要真正 Reseed，否则"确定性可回放"是假的。

## 三之二、第六/第七类根因（2026-12-09 第五批专项新增）

### 6. 自研实现被商业资产顶替（最隐蔽）
症状：自研 shader/系统写得很完整、单测全绿，但**主场景绑定的是商业资产材质**。
实锚：SceneBuilder 的 WaterMatPath 指向 SW2 的 StylizedWater2_Toon.mat，自研 SiliconWaterSurface
只出现在出片脚本里 → 主场景水体全部是商业实现，自研水体全白做。
判据：查**主场景构建器 / 预制体**里的材质与组件引用，不是查代码是否存在。

### 7. 全局变量有写入但无视觉出口（三种子形态）
- **无 shader 读取**：_SW_Season 被宿主写入，但 9 支 shader 无人读 → 四季零视觉。
- **有 shader 读但无渲染器采样**：雾只写 _SW_FogDensity 全局，没写 RenderSettings.fog → 雾天不起雾。
- **有数据源但无人驱动**：SiliconAtmosphere / SiliconChronos 存在，但没有组件在 Update 里 Tick 它们。
判据：对每个"天气/时段/季节"状态，必须能回答三问——**谁写？谁读？运行时谁在推进？**

## 三之三、四大系统专项检查清单（水体 / 天气 / 24h / 四季）

| 系统 | 必须核对的 5 件事 |
|---|---|
| 水体 | ①主场景用的是自研 shader 吗 ②深浅/泡沫/菲涅尔/高光都在吗 ③平面反射接了吗 ④CPU/GPU 波场同源吗 ⑤吃不吃附加光 |
| 天气 | ①内核通道齐吗 ②粒子挂进场景了吗 ③雾是 RenderSettings 还是只写全局 ④雪/湿有 shader 消费吗 ⑤有雷电/音效吗 |
| 24h | ①Chronos 有运行时 Tick 吗 ②阳光方向/颜色谁写 ③天空色是 SetGlobal 还是被 Properties 遮蔽 ④四时段 Volume 挂了吗 ⑤有第二个时钟抢写吗 |
| 四季 | ①Season 计算对吗 ②有 shader 消费吗 ③积雪链路通吗 ④季节事件触发对吗 ⑤水体/建筑有变化吗 |

## 三之四、本轮修掉的具体空转（可作 checklist）

1. 主场景水面换自研 `SiliconToon/WaterSurface`（SW2 仅 fallback）。
2. Core 新增 `_SW_Season` + `SiliconSeasonTint()`（春鲜/夏翠/秋琥珀/冬冷白），Ground/Foliage 调用。
3. Foliage 改 `SiliconSeasonTint(_BaseColor) * ramp * mainL.color`（修夜间草偏亮）。
4. `SiliconAtmosphereHost` 内置 `SiliconChronos`（180s/天、28 天/年），每帧 Tick 并写 `_SW_Season`。
5. 宿主按天气权重驱动 `RenderSettings.fog/fogDensity`（真雾）。
6. `SiliconWeatherParticles` 双数据源（新内核优先、旧系统 fallback）+ Start 二次查找 + 挂进场景。
7. 宿主新增 `driveSunlight`：无 COZY 时由 Chronos 写太阳方向/颜色/环境光；有 COZY 时自动让位避免双写。

## 四、架构标准（用户令，已固化）

百万同时在线（MMO 级）六维度：①渲染变体/SRP Batcher/Instancing/描边成本 ②Addressables 分包+流送+内存预算
③服务端权威+AOI+快照 diff ④热更（HybridCLR）⑤可观测（埋点/Crash/APM）⑥CI（IL2CPP+产物归档+回归）。
现状定性：**单机视觉原型 + 离线 Python 模拟器**，网络/热更/流送/可观测均为 0；已留 `ISiNetTransport`/
`ISiAssetProvider`/`ISiTelemetry` 三个接口骨架，后续只依赖接口不绑第三方。

## 五、证据锚点
- 台账：`Tools/closure-reports/EXPERT-REVIEW-20261209.md`（五席全结论 + 行号）
- 第二批：`Tools/closure-reports/EXPERT-REVIEW-PART2.md`（22 项已修 + 未做 + 扩散）
- 回执：`shader-ship-gate.json`（进包 missing=0）、`shader-variant-budget.json`（变体预算）
- 最终闭环：`exit=0 / cs=0 / shaderErr=0 / E2E 3×52 PASS`

# 硅基世界 · 专家群审与落实台账（2026-12-09）

> 用户令：调集所有专家全面检查自研部分、对标参考工程与资产、给优化建议和修改意见、组织落实到位。
> 并追加架构标准："务必按照大型 unity URP 管线项目能承载百万人同时在线的项目去打造"。
> 审查方式：4 个并行只读专家审查（shader / 对标差距 / 假绿QA / 百万在线架构）+ 主代理实测复核。
> 纪律：每条结论带文件行号；已修必跑 batchmode 闭环；未修的如实标注不冒充。

## 一、已修复并闭环（本轮真实落地）

| # | 问题 | 修法 | 闭环结果 |
|---|---|---|---|
| 1 | Ground shader 三 pass 的 UnityPerMaterial 布局不一致 → **SRP Batcher 整 shader 失效**（drawcall 降不下来） | 统一 Forward/ShadowCaster/DepthOnly 为同一顺序 | batchmode PASS shaderErrors=0 |
| 2 | `SiliconWaveState.ApplyToGlobal()` 每帧 `Shader.PropertyToID("...")` 两次 → 真 GC 分配 | 改为 static readonly 缓存 | 语法 0 错 + 闭环 PASS |
| 3 | `SiliconToonCore.hlsl` 两处 `normalize(_SW_SunDir.xyz)`，无天气宿主时全局为 (0,0,0) → NaN，HLSL `lerp(x,NaN,0)` 仍是 NaN → **整个表面黑块/花屏** | 长度保护 + 退化时回落中性太阳方向 | shaderErr=0 + 闭环 PASS |
| 4 | Sky shader 把 9 个天空色/方向写成 Properties → **材质值遮蔽 SetGlobal**，24h 昼夜天空色永远停在默认值 | Properties 清空（保留注释禁止再加回） | shaderErr=0 + 闭环 PASS |
| 5 | Ultra 档 `msaa=1` 低于 High 的 2 → 画质档非单调（Ultra 反而更差） | Ultra msaa=4 | 编译通过 + 闭环 PASS |
| 6 | 变体预算工具自身算法错（按 2^N 计）→ 报出"Ground 10 亿变体"假数据 | 改为线性计（每 option 一个变体） | 修正后真实数据见下 |

### 变体预算真实数据（`subsidiaries/cph4/tools/closure-reports/shader-variant-budget.json`）
Ground 23,048（WARN）/ Character 5,784 / Building 1,928 / Simple 482 / Water 48 / WaterSurface 32 / Particle 16 / Foliage 4 / Sky 1 → 总判定 PASS（无 FAIL）。

## 二、P0 待修（按危害排序，均为审查实证）

| # | 问题 | 证据 | 修法 |
|---|---|---|---|
| 1 | **9 支自研 shader 在工程内 0 个材质引用**（2589 个 .mat 按 GUID 扫描 0 命中）；`m_AlwaysIncludedShaders` 只有内置、无 .shadervariants → **打包后 shader 被剥离，运行紫红** | 百万在线审查 §2.1 | shader 加入 AlwaysIncludedShaders 或建 ShaderVariantCollection + 提交真实 .mat |
| 2 | **雪/湿气候运行时永不生效**：shader 读 `_SW_SnowCover/_SW_Wetness2`，生产写入方（CozySiliconBridge/SiliconWeatherSystem）写的是 `_SW_Snow/_SW_Wetness`；唯一写对名字的 `SiClimateVisualBridge` 全工程零引用 | shader 审查 #2 + 假绿 #1/#4 | 统一变量名（改 C# 写入方）+ 实例化 SiClimateVisualBridge；截图脚本禁止自行 SetGlobal 冒充生产链 |
| 3 | **描边 RenderObjects LayerMask = ~0**：全场景不透明物二次提交做 inverted-hull → drawcall 永久 ×2 | 百万在线审查 §2.1、`SiToonOutlineFeatureSetup.cs:97` | 改只对 SiToonOutline 专用层生效 |
| 4 | `SiPerfSampler` 无 `Application.isBatchMode` 守卫、`mode` 硬编码 "gui-play" → 可伪造 GUI 帧率回执 | 假绿 #13 | 加守卫；出货构建关闭 autoStart |
| 5 | `queued-closure.ps1` 从不检查 ExitCode≠0，也不比对回执 mtime → **3 次编译失败被记 PASS**（实证 Logs/queued-20261209-004057 等） | 假绿 #2 | 跑前删 receipt；要求 ExitCode==0 且 receipt.mtime > runStart |
| 6 | 3 轮 E2E 是同进程同内存同一对象 → passRuns=3 是三份拷贝，不是 3 次独立验证 | 假绿 #3 | 每轮独立进程；或 receipt 记 runStart/runEnd 严格递增 |
| 7 | 六档画质共用同一 URP asset → 降档不换管线，MSAA/阴影距离档位形同虚设 | 假绿 #10 | 至少 Low/High 各建一份 URP asset 按档绑定 |
| 8 | `SiWaveCoherenceProbe` 的 `analytic > 10f` 不是有限性判据（NaN 比较恒 false → NaN 漏网） | 假绿 #20（本代理自写缺陷） | 改 `float.IsNaN/IsInfinity` |
| 9 | Building shader 缺 `_SiSpecBands` 属性（CBUFFER 有、Properties 无）→ 建筑高光全丢 + SRP Batcher 不兼容 | shader 审查 #4 | Properties 补该属性 |
| 10 | Simple shader 无 ShadowCaster/DepthOnly pass → 所有道具不投影；且 `SiliconToonLighting` 丢 shadowAtten | shader 审查 #5/#6 | 补两个 pass + 传阴影衰减 |
| 11 | 6 支 shader（Building/Character/Simple/Foliage/Water/WaterSurface）无 `_ADDITIONAL_LIGHTS` → 夜景路灯/霓虹照不亮建筑 | shader 审查 #8 | 补 pragma + 光照循环（成本敏感者走 VERTEX 档） |
| 12 | 描边宽度非屏幕等宽（正交 vs 透视差约 4 倍，换分辨率再变） | shader 审查 #11 | 用 _ScreenParams + 投影矩阵推导像素等宽 |
| 13 | 四支 toon 默认色板值各写一遍且有差异（"统一色板"只在注释里） | shader 审查 #13 | 抽 SiliconPalette.hlsl 常量 + 全局覆盖 |
| 14 | `SiVolumeDriver.SetPhase` 无任何调用 → 四时段后处理永不切换 | 百万在线审查 §2.6 | 由 Chronos 事件驱动接线 |
| 15 | 3-4 个各自为政的时钟（SiliconClock / SiVolumeDriver 内建 Chronos / CozySiliconBridge 系统时钟）→ 每个玩家昼夜不同 | 百万在线审查 §3 | 统一到可注入 SiliconChronos + 服务端下发 Snapshot |

## 三、P1 待推进（规模化必需，非阻塞当前开发）

1. **程序集边界**：`SiliconToon.Runtime` 与 `Assets/Scripts` 无 asmdef（全进 Assembly-CSharp）→ HybridCLR 热更与增量编译无从下手。
2. **Addressables/流送**：0 配置；`streamingMipmapsActive` 六档全 0；MemorySettings 全 -1。
3. **网络层 = 0**：无任何传输/序列化；Python 模拟器只在构建期出快照。需服务端权威 + AOI 分片 + 快照 diff。
4. **热更 = 0**；**可观测 = 0**（无埋点/崩溃上报/APM）；**CI = 本机 PS 脚本**（无 IL2CPP/产物归档/图形回归）。
5. **数据驱动**：画质表/GPU 表/天气 profile 硬编码 C#，迁 SO/JSON。
6. **性能常开项**：`m_RequireDepthTexture/OpaqueTexture` 每帧全屏 copy；`multi_compile_instancing` 在 SRP Batcher 下无用却 ×2 变体。

## 四、对标建议（4 席共识，按投入产出）

**最值得抄（clean-room 重写）**
1. 平面反射质量档（层剔除/半分辨率/斜切近平面）— 小工作量，现实现会把水面自身渲进反射。
2. 溶解转场（建造/拆除核心手感）— 0.5~1 天，风险在四 pass 同步裁剪。
3. 阵风包络 + 风向（植被与水面共用）— 1~2 天，难点是 CPU 波向与 shader 共用全局。

**看着好但不值得做**：彩虹/极光/银河星座穹（俯视角天空只占一条）、各向异性高光+视差高度图（色阶化后不可见）、Gooch/素描/排线（变体爆炸且与统一色板冲突）。

**工程侧两条结论**
- 两套水面并存（SiliconToon_Water 材质驱动 vs SiliconWaterSurface 全局驱动），且 CPU/GPU 波场不同步（GPU 每波速 ×(1+i·0.08) + 天气 boost，CPU 固定速度忽略水平位移）→ 风大时漂浮物与水面对不上。应先定唯一基线。
- SiliconAtmosphere 只产数据不写视觉，视觉写入靠旧 SiliconWeatherSystem 或 COZY 桥 → 需补自有 visual writer。

## 五、架构现状定性（百万在线标尺）

**这是单机视觉原型 + 离线 Python 模拟器，不是可承载百万在线的架构。**
- 网络/AOI/热更/Addressables/可观测全部为 0；运行时世界加载器不存在。
- Build 产物：level0 仅 2.8KB，resources.resS 150MB（2,408 材质 + 29,025 prefab 引用，26,144 在 _Reference）。
- 不阻碍扩张、不要重写的资产：9 支 shader 结构、SiliconChronos（快照可作服务端下行载荷）、SiRandom（确定性可回放）、UGC 引用计数去重与准入契约、TopDownCameraRig/UIScaleAdapter、E2E 与 EditMode 测试骨架。

## 六、诚实标注

- 本轮修复全部经 batchmode 真编译验证（cs=0 / shaderErr=0 / PASS）。
- 假绿审查指出：此前 OVERNIGHT 报告的"连续 4 次全绿"与 queued-closure.log 不符（有 3 次编译失败被记 PASS）——该结论已在本台账更正，不再作为证据。
- 视觉/帧率仍需 GUI Play 人工眼判，不由本台账冒充。

## 七、第五席（C# 运行时）核心发现——"做了但游戏里看不到"的根因

审查 26 个自研 C# 后定性：**运行时装配层是最大风险，大量自研组件根本没接入主场景。**

### 7.1 未接入主场景的自研组件（死代码级）
| 组件 | 状态 |
|---|---|
| `SiVolumeDriver.cs` | 全工程无引用 → 四时段后处理永不切换 |
| `SiPlanarReflection.cs` | 全工程无引用 → `_SiReflectionTex` 恒为默认黑 |
| `SiFoliageInteractor.cs` | 全工程无引用 → 植被踩踏扰动永不生效 |
| `SiliconWaveField.cs` + `SiliconWaterSample.cs` | 仅互相引用；主场景水体是 SW2 材质 → 浮力链空转 |
| `SiliconWeatherDirector.cs` | 仅 Editor 文件清单引用 → 自动天气循环从不运行 |
| `SiliconAtmosphere.cs` + `SiClimateVisualBridge.cs` | 仅测试/截图脚本使用 → 气候因果链从未进入运行时 |
| `SiliconChronos.cs`（运行时） | 唯一使用者是死代码 SiVolumeDriver → 主时间轴仍是 `SiliconClock`（双时钟） |

### 7.2 本轮已修的发布阻断项（第五席）
| # | 问题 | 修法 | 验证 |
|---|---|---|---|
| 7 | `SiliconE2EProbe` 无条件随发行包启动（写 PlayerPrefs/写磁盘/全场景扫描） | 加 `#if UNITY_EDITOR \|\| DEVELOPMENT_BUILD` 守卫 | 编辑器闭环仍 52 PASS |
| 8 | `DisplaySettings` 每场景加载 new 一套常驻 UI（N 场景 = N 个面板/EventSystem） | Bootstrap 加单例守卫 | 语法 0 错 + 闭环 |
| 9 | F10 只能关面板、永远打不开（标题却写"F10/Esc"） | 改真 toggle（F10 切换，Esc 只关） | 语法 0 错 + 闭环 |
| 10 | `SiDefaultSystemClock.NowLocal/NowUtc` 未赋值 → 永远返回 0001-01-01 | 改 `=> DateTime.Now / UtcNow` | 语法 0 错 + 闭环 |

### 7.3 第五席标出的其余高危（待修）
- `SiPlanarReflection`：RT/镜像相机重复创建泄漏、运行时 DestroyImmediate、`cullingMask=~0` 无斜裁剪、`CopyFrom` 后跑完整后处理（双份 bloom/tonemap）。
- `SiliconWaterSample`：XZ 永远被拽回出生点（只改 Y）。
- `SiliconAtmosphere.Configure(seed)`：seed 被静默丢弃（`SiRandom` 只构造时建）；过渡中再 Request 会跳回起点。
- `new Gradient()` 自带 2 个白色 key → "默认色卡"判据恒 false，未手工配置时天空/太阳全白。
- `SiliconChronos` 事件不可退订；`SiPhaseEvent.NewSeason` 每 7 天才触发但只在年度回绕 Raise（漏 3/4）。
- 两套天气全局（CozySiliconBridge vs SiliconWeatherSystem）写同一组 ~19 个全局 → 后写者覆盖、昼夜抖动。
- `SiUnderwater` 禁用时只清 active，depth/caustics 残留。
- `PCQualityAutoSelect` 运行时改共享 URP Asset（编辑器 Play 会把工程资产改脏）。

### 7.4 结论
"自研了很多、但游戏里看不到"不是审美问题，是**装配问题**：组件存在但没进场景、数据层与视觉层未接线、全局变量名两套并存。这也解释了为什么截图脚本能出效果而实际运行没有——截图脚本自己 SetGlobal，绕过了生产链。


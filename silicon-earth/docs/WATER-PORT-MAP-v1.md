# 水体移植对照表 v1（步骤①：研究透）

> 依据：CEO 2026-12-10 令「研究透对标 → 先抄 → 再改 → 最后提升」。
> 本表只写**读源码/读参数得到的事实**；没读的标「待读」，不许猜。

## 一、对标参数实读（StylizedWater2_Desktop.mat）

| 参数 | SW2 值 | 含义 |
|---|---|---|
| \`_BaseColor\` | (0, 0.165, 0.34) | 深水基色（比我方 0.10/0.32/0.52 更暗更饱和） |
| \`_ShallowColor\` | (0, 1, 0.98) a=0.376 | 浅水青绿，alpha 参与深度混合 |
| \`_HorizonColor\` | (0.68, 1, 0.99) a=0.15 | 地平线色带（近白青），远离相机时抬亮 |
| \`_HorizonDistance\` | 8 (m) | 地平线色生效距离 |
| \`_DepthVertical\` / \`_DepthHorizontal\` | 8 / 1，启 \`_DEPTHEXP_ON\` | 垂直/水平深度衰减尺度 |
| \`_ReflectionStrength\` | 1 | 反射总强度（满值） |
| \`_ReflectionFresnel\` | 6 | 反射菲涅尔指数 |
| \`_ReflectionDistortion\` | 0.146 | 按法线扰动反射 UV 的量 |
| \`_WaveHeight\` | **0.1** | 位移极小 |
| \`_WaveSteepness\` | **0** | **完全不启 Gerstner 陡度** |
| \`_WaveCount\` | 2 | 只用 2 段波 |
| \`_WaveDistance\` | 0.775；fade 26.7→143.3 | 远近波频与衰减区间 |
| \`_FoamTiling\` / \`_FoamSpeed\` / \`_FoamBaseAmount\` | 0.1 / 0.06 / 0.297 | 泡沫贴图平铺、流速、基础覆盖 |
| \`_RefractionStrength\` | 0.105 | 折射很克制 |
| \`_SunReflectionStrength\` | 10 | 太阳镜面反射很重（≈10 倍） |
| \`_TranslucencyStrength\` | 1 | 透光/次表面满值 |

**最关键的一条**：对标示例的水面**几乎没有几何位移**（height 0.1、steepness 0）。它的"水面感"来自
①法线贴图 ②环境反射 + 高光 ③地平线色带 ④泡沫贴图。我方此前把 Gerstner 波做到 0.3m/陡度 0.5，
方向就错了——**这是在用位移假装细节**。

## 二、结构对照（能力 → 源文件 → 我方落点）

| 能力 | 对标源 | 我方实现 | 状态 |
|---|---|---|---|
| 环境反射 | \`Libraries/Reflections.hlsl\` \`SampleReflectionProbes→GlossyEnvironmentReflection\` | 本轮刚加 \`reflect+GlossyEnvironmentReflection\` | 已抄主体，权重待按 fresnel 6 对齐 |
| 平面反射 | 同上 \`SampleReflections\`：屏幕 UV 采样 + **alpha 遮罩** | \`SiPlanarReflection.cs\` VP 重投影，无 alpha | **未抄，形态不同** |
| 反射扰动 | \`_ReflectionDistortion\` 0.146 | 我方 \`normalWS.xz*0.02\` 写死 | 未抄 |
| 地平线色带 | \`_HorizonColor\` + \`_HorizonDistance\` | 无此概念（有 \`_SiSurfHorizon\` 但按 fres 混合） | 未抄 |
| 波 | \`Waves.hlsl\`：5 段打包 + fade + \`_WaveNormalStr\` | 4 段标量 + 本轮 fade | 部分 |
| 泡沫 | \`Foam.hlsl\`：贴图双 UV + 斜坡拉伸 | 程序化噪声 | 未抄 |
| 折射 | \`ForwardPass.hlsl:396\` \`RefractionOffset\` + 色散 | 法线偏移 + 软拒绝 | 部分（无色散） |
| 深度 | \`Common.hlsl SurfaceDepth\`（正交分支 \`LinearDepthToEyeDepth\`） | 视图 z + LinearEyeDepth 混用 | 未统一 |
| 透光 | \`_TranslucencyStrength/Exp/CurvatureMask\` | 自研 SSS 近似 | 部分 |
| 太阳反射 | \`_SunReflectionStrength 10\` + \`_SunReflectionSize/Distortion\` | Blinn 高光 + 冠泡遮罩 | 参数未对齐 |
| 泡沫斜坡 | \`_SlopeStretching/_SlopeFoam\` | 无 | 未抄 |
| 相交泡沫 | \`_Intersection*\`（物体与水交线） | 无 | 未抄 |
| 焦散 | \`Libraries/Caustics.hlsl\` | 无（只有全局 \`_SiUnderwater*\` 写） | 未抄 |
| 细分 | \`Tesselation.hlsl\` | 无 | 待读 |
| 网格 | \`WaterMesh.cs / WaterGrid.cs\` | 自建 plane | 待读 |

## 三、步骤②「先抄」的最小可判定集（下一步就做这几条）

1. **参数先抄**：\`_SiWaveHeight=0.1\`、\`steep=0\`、波数按 2 段、\`_SiSurfDepthDeep≈8\`（垂直 8/水平 1）、
   \`_SiRefractionStrength≈0.105\`、太阳高光强度按 10 倍量级、反射强度 1 + 菲涅尔指数 6。
2. **加地平线色带**：距离 > \`_HorizonDistance\` 后向 \`_HorizonColor\` 过渡（这是"远处发白"的正解，不是把 fres 拉满）。
3. **反射扰动写死值替换为参数**，与 0.146 对齐。
4. 跑对拍，确认"像"；像了之后才允许进入步骤③（按我方风格改）。

## 四、待读（不许猜，下一轮补）

- \`Libraries/ForwardPass.hlsl\` 剩余合成顺序（水体 albedo→反射→折射→泡沫→雾的叠加次序）
- \`Libraries/Features.hlsl\`（关键字与开关映射）
- \`Libraries/Tesselation.hlsl\`、\`Vertex.hlsl\`（位移与法线在顶点侧的分工）
- \`Runtime/WaterMesh.cs\`（水网格的密度与跟随策略）

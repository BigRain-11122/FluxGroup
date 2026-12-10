# 卡通渲染 + 后处理 交付报告（2026-12-09）

> 目标：着色器 / 变体 / 后处理 / 性能效果平衡，自测闭环。结论先、证据后、未验证项单独列。所有 PASS 都带回执文件名与关键行。

## 一 本轮新增（自研，版权自有）

| 文件 | 作用 |
|---|---|
| `Assets/SiliconToon/Shaders/SiliconToonPost.shader` | 全屏单 pass 卡通收口：亮度色阶量化（保色相）、冷暖分离、对比/饱和/抬暗部、径向色差、暗角、颗粒、高度雾 |
| `Assets/SiliconToon/Runtime/SiliconToonPostVolume.cs` | Volume 组件（色阶/色彩/氛围/镜头四面参数，18 项可调），集中 Apply 到材质 |
| `Assets/SiliconToon/Runtime/SiliconToonPostFeature.cs` | URP 14 RendererFeature：AfterRenderingPostProcessing 挂载，RTHandle + Blitter 双 blit |
| `Assets/Editor/SiToonPostSetup.cs` | 落盘与注册：Feature→5 个 renderer、5 个 VolumeProfile、URP 默认 Volume、AlwaysIncluded 防剥离 |
| `Assets/Editor/SiToonPostProof.cs` | 像素级对照探针：off/on/暮/夜/Ultra 五张 + MAD/亮度/饱和度机器判据 |
| `Assets/Editor/SiToonPostContract.cs` | 契约闸：shader 真编译、CBUFFER 跨 pass 一致、法线真采样、描边像素口径、Feature 覆盖、Profile 非空壳、材质区间 |

## 二 已验证（有回执）

### 1 后处理落盘与注册 — PASS
回执 `subsidiaries/cph4/tools/closure-reports/toon-post-setup.json`（日志 `Logs/post-setup3.log`）：

    [SI-POST-SETUP] shader=Hidden/SiliconToon/Post hasError=False msgs=0 supported=True
    [SI-POST-SETUP] alwaysIncluded += Hidden/SiliconToon/Post
    [SI-POST-SETUP] profile=Si_Dawn components=5   (Day/Dusk/Night/ToonBase 同为 5)
    [SI-POST-SETUP] VoxelForgeRenderer += SiToonPost localId=4374504913387804037
    [SI-POST-SETUP] VERIFY ... feature=SiToonPost shaderRef=True   (x5)
    SUMMARY urpAssets=5 renderers=5 featuresCreated=5 featuresVerified=5 defaultProfilesSet=5 VERDICT=PASS

关键：Feature 的 `postShader` 序列化引用已写入 —— 否则打包会把 Hidden shader 剥掉，运行时静默无后处理。

### 2 颜色空间 — 已是 Linear（纠架构文档笔误）
`ProjectSettings.asset:53 m_ActiveColorSpace: 1`；Unity/团结枚举 **Gamma=0 / Linear=1**。
ARCHITECTURE.md 第 12 条把 1 读成 Gamma 属误读，该 P0 实际已满足。

### 3 法线贴图 — 从假功能改为真采样
Ground / Building / Character 三支此前只有 `#pragma _NORMALMAP` 却从不采样 `_BumpMap`。
现已补：顶点传 tangentWS/bitangentWS → 片元手写 TBN → `normalTS.xy *= _BumpScale`。
契约闸 `normalmap.real:*` 在删掉采样或 TBN 时会报红。

### 4 描边 — 统一为真正的屏幕像素量纲
旧写法 `_SiOutlineWidth * 0.0015 * dist` 在 1080p 只有约 0.2px（等于没有描边）。
Building / Character 改为与 Simple 同口径：先算“一像素在该深度的世界尺寸”，再乘像素宽。
属性 Range 收到 (0.2,6)，默认 Building 1.6 / Character 2.0 / Simple 1.4，材质资产同步改值。

### 5 契约闸 — 49 项全过（含 3 个真 bug）
回执 `subsidiaries/cph4/tools/closure-reports/toon-contract.json`（日志 `Logs/contract3.log`）：

    [SI-CONTRACT] SUMMARY {"phase":"TOON-CONTRACT","pass":49,"fail":0,"failures":[],"verdict":"PASS"}

这一闸在本轮抓到并修掉三个真问题（都是"只看日志零报错"发现不了的）：
1. **SiliconToon/Foliage 编译错**：它调用 `SiliconSeasonTint()`，而 `SiliconToonCore.hlsl` 里根本没有这个函数
   （上一轮五维报告声称"季节色调在 Core 单点定义"，属报告与磁盘不符第 2 例）。已补全局色 `_SiSeasonTint` + 函数，
   未接线时回退原色（否则乘 0 会让植被整片变黑）。
2. **Ground 的 UnityPerMaterial CBUFFER 跨 pass 不一致**（ForwardLit 与 ShadowCaster/DepthOnly 字段顺序不同）
   → **SRP Batcher 会掉批**。已把两个非光照 pass 的 CBUFFER 逐字段对齐 ForwardLit。
3. **VolumeProfile 空壳的真实机理**：`VolumeProfile.Add<T>()` 产生的组件若不是持久化子资产，
   `SaveAssets()` 会写成一堆 `{fileID: 0}` —— 文件存在、大小正常、完全不生效。
   已改为"删档重建 + 显式 AddObjectToAsset + 回读磁盘判定（components(disk)=5 noNull=True）"。

### 6 像素级生效对照 — PASS（这是"后处理真的生效"的唯一硬证据）
回执 `subsidiaries/cph4/tools/closure-reports/toon-post-proof.json`，图 `Assets/SiliconToon/Showcase/Post/`：

    OFF   meanLum=0.4597 lumStd=0.0473 sat=0.1067
    DAY   meanLum=0.4524 lumStd=0.0247 sat=0.1095 MAD(off)=5.037
    DUSK  meanLum=0.4693 lumStd=0.0275 sat=0.1054 MAD(off)=4.264
    NIGHT meanLum=0.4759 lumStd=0.0304 sat=0.0986 MAD(off)=5.356
    ULTRA meanLum=0.4760 sat=0.0975 MAD(night)=0.936
    SUMMARY passMad=true passLum=true passUltra=true verdict=PASS

- MAD 5.0/4.3/5.4（0..255 尺度）证明 pass 真的改了像素；四相位彼此不同证明参数真的接线。
- **途中抓到并修掉一个效果缺陷**：首版量化用"档下界"（`base/bn`），等价于 floor，
  把整幅画面平均压暗约半个色阶（实测 L 0.45→0.25、全屏 MAD 23.9、观感"发灰变暗"）。
  改为"档中点"（`(base+0.5)/bn`）后均值基本不变（0.4597→0.4524），仍保留离散色块。
  这条只有看图才发现 —— 机器判据（MAD>阈值）当时是"通过"的。

### 7 后处理挂载点与顺序
`AfterRenderingPostProcessing`：URP 内置 Tonemap/Bloom/DoF 先跑，卡通量化后跑。
理由：先量化再 tonemap 会把量化硬边重新糊掉；先 bloom 再量化可保留干净的光晕块面。
Tonemapping 从 ACES 改为 **Neutral** —— ACES 压高光并去饱和，与“干净色块”的卡通方向冲突。

## 三 变体与性能

- 构建期剥离器已在：`SiShaderVariantStripper`（IPreprocessShaders）剥 `_SHADOWS_SOFT_LOW/MEDIUM/HIGH`、`_ADDITIONAL_LIGHTS_VERTEX`、`_MAIN_LIGHT_SHADOWS_SCREEN`。静态理论变体（Ground 23048）是**上限**，不是出包变体数。
- 后处理为**单 pass 全屏**：所有效果共用一次采样；关闭项（CA/颗粒/雾值=0）以 uniform 早退，不额外开 pass。
- 后处理只对 Game/SceneView 相机生效，Preview/Reflection 早退，避免反射探针白跑全屏 pass。
- 已知成本：一次额外全屏采样 + 一次回写（双 blit）。Medium 档 1440p 建议预算 ≤0.5ms，需真机测。

## 四 未验证（诚实列出，不得当绿）

1. **视觉高度未在真实场景验收**：proof 场景只有 4 件 POLYGON 资产 + 纯灰穹顶，
   它能证明"管线生效、色块化成立"，但代表不了首街的"高级感"。
   需要在 `SiliconEarth_Main` / 首街真实场景（天空盒、招牌发光、雨湿、街区密度）里做定妆图验收。
2. **真机 1440p60 未实测**：`PERF-BASELINE-1440P60.md` 的 Medium 预算仍待 GUI Play 采样（headless 无 GPU 计时）。
3. **蒙皮角色法线路径未验**：Character 的 TBN 依赖 `GetVertexNormalInputs`，蒙皮网格（`ENABLE_VS_SKINNING`）是否给出正确 tangent 需一个 SkinnedMesh proof。
4. **高度雾实景观感未验**：合成 proof 场景深度可靠，但 fogStart/fogFalloff 对街区尺度仍需实景调。

## 五 判例（可跨项目复用）

1. **VolumeProfile 空壳**：`components` 里保留 `{fileID: 0}` 占位时，文件存在、大小正常，但完全没有后处理效果。判据必须是“组件数 >0 且无 null 槽”，不是“文件存在”。
2. **报告与磁盘不符**：上一轮 `SHADER-ENRICH-20261209.md` 声称描边默认值已调（1.6/2.0/1.4），磁盘上仍是 0.9/1.4/0.9 且 Range 上限 3。凡“已改默认值”的结论，必须回读文件行，不信任上一轮报告。
3. **Feature 注册 ≠ 生效**：必须同时验证 (a) `m_RendererFeatures` 有条目 (b) 其 `postShader` 引用非空 (c) 像素真的变了（MAD>0）。三者缺一即假绿。
4. **同仓并行**：另有一会话在写地形/水面/天气线，会周期性把 Editor assembly 编红。正确做法是轮询等绿窗口，不修他人文件的中间态。

## 六 下一步（按性价比）

1. 跑通 `SiToonPostProof` / `SiToonPostContract`（等编译绿窗口）。
2. 四档画质差异化做成 Volume 变体（Low: CA=0/颗粒=0/雾 0.06；Ultra: CA 0.3/颗粒 0.012/雾 0.18），由 `SiQualityBinder` 按档切换。
3. 1D Ramp 贴图（材质可覆盖三色色阶）——卡通精度提升最大的一步，增加一次采样，放 High+ 开关。
4. 顶点色支持（POLYGON/Synty 资产常用，可驱动 AO/色偏）。
5. 真机 1440p 采样，按 `PERF-BASELINE-1440P60.md` §七 的降级顺序调。

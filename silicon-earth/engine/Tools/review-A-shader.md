# SiliconToon 自研 Shader 全链路审查（只读 · 2026-12-08）
范围：`Assets/SiliconToon/Shaders/` 7 支 shader + `Includes/` 3 库 + `ARCHITECTURE.md`。引擎 团结 2022.3.62t19 / URP 14.2.0-t1。方法：逐行读源码 + 交叉核对 URP 官方库（`Shadows.hlsl:332-341`、`SurfaceInput.hlsl:12-18`、`CommonMaterial.hlsl:373`）+ 全目录 grep 调用台账；未运行引擎、未改任何文件。
速览：语法/包含链无硬错（与 `hasError=False` 一致），但 **三处体系级缺陷**——核心量化函数数学错误、Ground CBUFFER 跨 pass 漂移、水体深浅 ramp 恒不生效——会让「统一视觉语言」整体失真；`ARCHITECTURE.md §3` 的「单一来源 / 单一 CBUFFER」目前是名义而非事实。

## P0 必修（4）
**P0-1 `SiliconToonStep()` 输出非单调：全体系绝大多数像素塌成 shadowTint，亮面反而取暗块**
- 证据：`SiliconToonCore.hlsl:34` 用 `floor(saturate(n)*bands)/max(1,bands-1)`，`:36` 又拿这个 stepped 当 smoothstep 阈值——阈值斜率 bands/(bands-1)>1，所以每个色带内输出随输入**下降**。数值演算（bands=4、softness 0.08、fwidth≈0.01）：lit=0.10→1.00、0.25→0.004、0.35→0.64、0.50→0、0.60→0.05、0.75/0.90/1.00→0。命中点：`Core.hlsl:152`（漫反射）、`:162`（高光，specRaw 饱和到 1 后必取 0）、`SiliconWaterCore.hlsl:75/87/96/109`（深浅/泡沫/菲涅尔/高光）。
- 修法：分母改 `max(1.0h, bands)` 并把 smoothstep 阈值换成输入侧的 `i/bands`，或直接改用已写好的 `SiliconToonStepAA`（`Core.hlsl:43`，当前零调用）。
- 验收：NdotL 渐变球上 4 档色块可数、沿光照单调递增、最亮档能取到 `_SiLightTint`；`SiToonPolygonProof` 四图无「一条亮环 + 整体压暗」。
**P0-2 Ground 三个 pass 的 UnityPerMaterial 字段顺序不一致 → SRP Batcher 不成立**
- 证据：`SiliconToon_Ground.shader:90-114`（ForwardLit：…_EmissionColor → _Surface/_Cull 段 → _ReceiveShadows → _SiBands… → _Metallic/_Smoothness/_SiSpecTint）对比 `:237-250` 与 `:307-320`（_Metallic 段被提前到 _EmissionColor 之前）。同 shader 内 CBUFFER 布局须逐字一致。
- 修法：把 `SiliconToonInput.hlsl:14-28` 的 `SILICON_TOON_BASE_PROPERTIES` 真正 include 进三 pass（现零 include），或人工对齐三处顺序。
- 验收：Frame Debugger 中 Ground 显示 SRP Batcher compatible、批次不断裂；`ARCHITECTURE.md §6` 的「SRP Batcher 命中」有截图证据。
**P0-3 水体深浅 ramp 恒不生效：深水色永远取不到**
- 证据：`SiliconToon_Water.shader:176` 用 `saturate(sceneLinear - surfaceLinear)` 把深度差截到 1m，`:179` 再除以 `max(0.5h, 6.0h)` → depth01 ≤ 0.167，永远小于 `_DepthBands`(4) 的第一道门 0.25，只可能是 `_ShallowColor`；`max(0.5h,6.0h)` 的 0.5 分支是死守卫。
- 修法：`depthDiff = max(0, sceneLinear - surfaceLinear)` 去掉 saturate；深度范围提为属性 `_SiDepthRange`（默认 6m），浅水判定用未截断值。
- 验收：1m/3m/6m 三个采样点取到三档不同颜色，截图上能看到由浅绿到深蓝的连续带。
**P0-4 `_AlphaClip` 既不在 CBUFFER 也无驱动方：AlphaClip 全链死 + SRP Batcher 兼容风险**
- 证据：属性声明 `Ground:22`、`Building:21`、`Character:19`、`Simple:15`，但四份 CBUFFER（`Ground:90-114` / `Building:88-101` / `Character:87-101` / `Simple:74-84`）均无该字段；`Assets/SiliconToon` 下 grep `ShaderGUI|MaterialEditor` 0 命中，`_ALPHATEST_ON` 无任何设置来源 → `clip()` 分支永不编入。Unity 要求 Properties 中每个材质属性都落在 UnityPerMaterial 内。
- 修法：`_AlphaClip` 入 CBUFFER；补一个共用 CustomEditor（`_AlphaClip>0` 时 `EnableKeyword("_ALPHATEST_ON")` 并切 RenderType 队列）。
- 验收：勾选后变体列表中 `_ALPHATEST_ON` 被选中且边缘裁切生效；Frame Debugger 复检 compatible。

## P1 应修（9）
**P1-1 三色调色板默认值不统一（自称「全体系同一默认值」）**
- 证据：`Ground:35-37`=(0.42,0.48,0.55)/(0.80,0.84,0.88)/(1.0,0.96,0.88)，`Simple:26-28` 与之一致；`Building:34-36`=(0.40,0.46,0.54)/(0.82,0.85,0.89)/(1.0,0.95,0.86)；`Character:31-33`=(0.44,0.50,0.58)/(0.82,0.86,0.90)/(1.0,0.96,0.90)；`_SiBandSoftness` 分别为 0.08/0.05/0.10。
- 修法：以 Ground 那组为唯一基准，四支抄同一组；差异化只留 `_SiBands`（Character=3 可接受，但须在文档写明「角色少一档」的理由，且 Range 由 (2,6) 统一成 (2,8)）。
- 验收：四材质并排同机位只改 albedo 时，暗部/中间调/亮部同像素色差 ≤2/255。
**P1-2 描边宽度三套公式，Core 单点被绕开**
- 证据：`Simple:179` 走 `SiliconToonOutlineExpand`（`Core.hlsl:56-60`：透视 `depth*0.0012` + 正交分支）；`Building:225-226` 与 `Character:224-225` 自算 `_SiOutlineWidth*0.0015*max(1,dist)`（欧氏距离、无正交分支）→ 同参数下 Building/Character 粗约 25%，且正交相机下描边宽度随物体离相机距离变化（正交投影本不随距离缩放）。
- 修法：三支统一调 `SiliconToonOutlineExpand()`，常量收进 Core，`_SiOutlineWidth` 语义（像素→世界）写进文档与 `_SiOutlineWidth` Range 对齐。
- 验收：同机位 `_SiOutlineWidth=0.9` 时三个物件描边屏幕像素宽差 ≤1px；正交/透视各一张对照。
**P1-3 核心 helper 三个零调用 + Input 库零 include，架构 §3.1/§3.2 名存实亡**
- 证据：`SiliconToonTriplanarUV`(`Core.hlsl:90`)、`SiliconToonStepAA`(`:43`)、`SiliconToonEdge`(`:78`) 全仓仅定义无调用；`SiliconToonInput.hlsl` 无任何 shader include（grep 仅 `ARCHITECTURE.md:32/39` 提及），CBUFFER 仍手抄 15 份（P0-2 已因此漂移）。
- 修法：要么接线（Ground 世界 UV 改调 Triplanar、`SiliconToonEdge` 接到建筑描边替代 inverted hull），要么删函数并同步改文档；Input 宏必须真被 include，否则删除以免误以为已统一。
- 验收：`Shaders/` 下 `SiliconToonTriplanarUV|StepAA|Edge|SILICON_TOON_CBUFFER` 每项 ≥1 调用点（或全部不存在），ARCHITECTURE 描述与代码一致。
**P1-4 环境光叠两遍，暗部被二次抬亮**
- 证据：Core 的 PBR 已在 `SiliconToonCore.hlsl:166` 输出 `kd*lerp(shadowTint,1,ambientMin)`，各 shader 又各叠一次 `SampleSH(n)*albedo*_SiAmbientMin`：`Ground:207-208`、`Building:165`、`Character:172`。
- 修法：删 shader 侧叠加，或把 SH 也并进 Core（`ambient += SampleSH(n)*ambientMin`），保持「一处出光」。
- 验收：背光面亮度只由 `_SiAmbientMin` 一个旋钮控制；删掉 shader 侧后暗部亮度变化符合 lerp 预期、不跳亮。
**P1-5 Building 夜窗与 Character rim 私算，且 shader 直读 `_SW_*`（违反 §3.5）**
- 证据：`Building:170-173` `nightWeight = saturate((_SW_AmbientMin-0.06)/0.16)`，0.06/0.16 是天气两端的硬编码魔数；`Character:166-170` rim 自算且乘 `_SiAmbientMin` → 白天 0.06×0.35≈0.02（几乎不可见）、夜晚 0.22×0.35≈0.077（3.7×）。
- 修法：Core 增 `SiliconToonNightWeight()` 与 `SiliconToonRim()`，shader 只传参数；rim 用独立 `_SiRimIntensity`，不再借 `_SiAmbientMin`。
- 验收：`rg "_SW_" Shaders/*.shader` 只剩注释；改 `SiliconWeatherSystem.cs:143-166` 的常量后夜窗/rim 行为同步变化（无魔数残留）。
**P1-6 法线贴图全链断：迁移来的 2021 个 URP/Lit 材质法线静默丢失，还白占变体**
- 证据：`_BumpMap`/`_BumpScale` 属性 + `#pragma shader_feature_local _NORMALMAP` 齐备（`Ground:11-12,68`、`Building:12-13,71`、`Character:11-12,69`），但 7 支无一调用 `SampleNormal`，Varyings 里也没有 `tangentWS`（`Ground:130-141`）；grep `_BumpMap` 7 处全是属性/注释。
- 修法：Varyings 补 `half3 tangentWS`（`GetVertexNormalInputs` 已算出），Frag 里 `#ifdef _NORMALMAP` 用 `SampleNormal` + `TransformTangentToWorld`；不做就删属性与关键字。
- 验收：贴法线图后球面高光位置随法线偏移（切线空间正确）；变体表中不再有「声明了却无实现」的 `_NORMALMAP`。
**P1-7 Simple 既不投影也不吃阴影，却编译了 4 档阴影变体**
- 证据：`Simple:47-189` 只有 ForwardLit+Outline，无 ShadowCaster/DepthOnly（对比 `Ground:217-341`）；`SiliconToonLighting` 签名 `Core.hlsl:174-176` 根本不接受 `shadowAtten`，`Simple:127-132` 只传光色。
- 修法：`SiliconToonLighting` 增 `shadowAtten`（与 PBR 同款并入色阶），并补 ShadowCaster/DepthOnly（可照抄 Ground，无额外依赖）；若刻意不投影则删 `_MAIN_LIGHT_SHADOWS*` 三条 multi_compile。
- 验收：小箱体位于建筑阴影内明显变暗、在地面投出影子；Simple 变体数减半。
**P1-8 屏幕空间阴影坐标在顶点插值（`_MAIN_LIGHT_SHADOWS_SCREEN` 走错）**
- 证据：四支都在 Vert 里 `o.shadowCoord = GetShadowCoord(p)`（`Ground:156`、`Building:138`、`Character:138`、`Simple:114`），同时声明 `_MAIN_LIGHT_SHADOWS_SCREEN`（`Ground:73` 等）。URP 的 SCREEN 分支返回 NDC（`Shadows.hlsl:332-341`），NDC 不能线性插值——12m 地砖这类大三角会阴影拉丝/错位。
- 修法：Frag 内 `float4 sc = TransformWorldToShadowCoord(i.positionWS);`（仅 SCREEN 分支逐像素算），其余保留顶点插值以省 ALU。
- 验收：Renderer 开启 Screen Space Shadows 后，地面长阴影边缘与大三角内部接缝一致（无偏移、无拉丝）。
**P1-9 水体三连：片元重算整波、顶点切线丢弃、无 depth 时无降级**
- 证据：`Water:125-131` 顶点算出的 tangent/binormal 没写入 Varyings；`:159-167` 片元对**已位移**坐标再跑 4 波 Gerstner（相位与顶点不一致）求法线，4×(sin,cos)+normalize 全压在像素级；`:171-176` 无 `_CameraDepthTexture` 时 `SampleSceneDepth` 返回远平面 → depthDiff 饱和 1 → 全深水、泡沫消失，且无 fallback 分支。
- 修法：切线/副切线插值进 Varyings，片元只做 `cross+normalize`；加无深度降级（用 `1-dot(N,V)` 近似浅水或固定浅水色），并在 `SiToonWaterProof` 里打开 Depth Texture。
- 验收：波峰高光不再抖；关掉 URP Depth Texture 后不洋红不发黑、退化为均匀浅水；GPU 时间下降（波函数移出片元）。

## P2 优化（6）
**P2-1 keyword 堆叠，变体上限远超自定验收线（应做木桶分档）**
- 证据：`Ground:68-78` 组合上限 = 4(主光阴影)×3(附加光)×2(附加光阴影)×5(软阴影含空档)×2(雾)×2(instancing)=480，再乘 local `_NORMALMAP`×2、`_ALPHATEST_ON`×2、`_EMISSION`×2、`_RECEIVE_SHADOWS_OFF`×2 → **7680**；Character 含 `ENABLE_VS_SKINNING` 上限 2560；Building 1280；Simple 320。`ARCHITECTURE.md §6` 自定「每 shader variant <300」。
- 修法：删 `_MAIN_LIGHT_SHADOWS_SCREEN`（本项目未用屏幕空间阴影）、`_SHADOWS_SOFT_*` 三档收一档、删 `_ADDITIONAL_LIGHTS_VERTEX`、法线未实现前删 `_NORMALMAP`；Sky/Particle 保持最低桶。
- 验收：Build 后 `ShaderUtil.GetVariantCount`（或 build 报告）每支 <300，编译时间与 Shader 库体积同步下降。
**P2-2 重复 include 与 include 纪律漂移（两个方向都偏）**
- 证据：`CommonMaterial.hlsl` 连写两行——`Ground:81/84`、`Building:82-83`、`Character:81-82`；反方向 `Simple:68-71`、`Particle:66-72`、`Sky:43` 完全没 include，违背自定硬规则 `ARCHITECTURE.md §4b`（「每个 pass 都须显式 include」）。
- 修法：删重复行；三支补 `CommonMaterial.hlsl`（`LerpWhiteTo` 在 `CommonMaterial.hlsl:373`，换 URP 版本/开 `_ALPHATEST_ON` 变体会踩）。
- 验收：`rg -c "CommonMaterial.hlsl"` 每 shader 每 pass 恰 1 次；升级 URP 小版本重编 0 error。
**P2-3 水波参数耦合与自交裕度为 0**
- 证据：`Water:111` 振幅 `height*saturate(v.w/3.2)` 硬绑 WaveA 波长 3.2（改 `_WaveA.w` 会整体改振幅）；`SiliconWaterCore.hlsl:43` `q = steep/max(1,k·a·4)` 使单波自交量上限 0.25·steep，4 波同时 steep=1 时 Σ(Q·k·A)=1.0 正好压在自交临界 → 尖峰可能打结翻面。
- 修法：振幅改独立参数或显式 per-wave 表；循环后钳制 `if (sumQkA > 0.85) q *= 0.85/sumQkA`。
- 验收：`_WaveHeight` 拉到 3×、4 波 steep 全 1 时波形不翻折、法线不翻面（俯视截图无黑刺）。
**P2-4 Particle 声明与实现不符 + 混合模式错配**
- 证据：`Particle:3/29-33` 宣称软粒子，`_SiSoftFadeNear/Far` 是死参数、`DeclareDepthTexture`(`:67`) 零采样，只做了相机淡出（`:138-143`）；`_SrcBlend=1/_DstBlend=10`(`:17`) 是预乘 alpha 混合，却输出直通色（`:150`）→ 灰边/过亮；`half frame`(`:126`) 长时间运行丢帧。
- 修法：真做软粒子（采样 `_CameraDepthTexture` 与片元深度比较）或删参数与 include；混合改 `SrcAlpha OneMinusSrcAlpha`，或输出前 `rgb *= a`；`frame` 用 float。
- 验收：雨/雪贴脸不被硬切；多层叠加不出现灰边；连续运行 1h flipbook 不跳帧。
**P2-5 Sky 参数双重身份：生产材质会静默覆盖天气（测试环境免疫）**
- 证据：`Sky:9-16` 把昼夜色声明为 Properties，`:48-55` 又声明为 CBUFFER 外 loose uniform 靠 `Shader.SetGlobal*` 驱动（`SiliconWeatherSystem.cs:156-166`）。任何美术保存过的 .mat 会把 `_SiSkyTop` 等序列化进 m_SavedProperties 并压过全局；当前 `Assets/SiliconToon` 无 .mat，故 proof 通过——典型「探针通过、生产必踩」。
- 修法：昼夜项从 Properties 移除（只留 `_SiExposure` 等美术可调项），或改名 `_SW_Sky*` 并只作全局声明。
- 验收：新建材质后在 Inspector 看不到这些项、24h 循环改色仍生效；把 prove 场景的 sky 材质存盘后重测仍随昼夜变化。
**P2-6 其它小额清单**
- 证据：`_SiUseOutline` 死参数（`Simple:33/83/167` 从不读，Feature 照画）；Ground 世界 UV 绕开 `_BaseMap_ST` 且只取 XZ（`Ground:167-168`）；四支不透明 shader 均无 DepthNormals pass（SSAO 的 Depth Normals 模式不可用）；Character 发射分支二次采样 `_BaseMap` 当 emission（`Character:174-176`，无 `_EmissionMap`/强度）；`Core.hlsl:14-15` 注释与宿主相反（`_SW_SunDir.w` 是旗标、`_SW_LightColor.a` 恒 1，见 `SiliconWeatherSystem.cs:143-144`）。
- 修法：死参数删除或接线；世界 UV 接 `SiliconToonTriplanarUV` 并乘 `_BaseMap_ST.xy`；补 DepthNormals 或用 SSAO 的 Depth 模式；Character 复用 `albedo.rgb`；修注释为契约真值。
- 验收：Inspector 无无效旋钮；SSAO 双模式均出效果；grep 无未引用属性。

编译/版权小结：include 链与 pragma 无缺（`_BumpMap` 复用 `SurfaceInput.hlsl:12-18` 声明正确，无 redefinition；DepthOnly/ShadowCaster 均已显式 include `CommonMaterial.hlsl`）；10 个自研文件全部带「硅基世界原创」声明头（`Ground:1`、`Building:1`、`Character:1`、`Simple:1`、`Sky:1`、`Particle:1`、`Water:1`、`Core:1`、`WaterCore:1`、`Input:1`）→ 版权项 PASS。
总裁决：有 P0

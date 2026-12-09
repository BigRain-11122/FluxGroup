# 色彩 / 光照 / 后处理 / 天气 / 水体 链路审查（B 席）

只读审查，未改文件、未运行引擎。口径：本目录实测；未实测的推论标"待验证"。Unity/团结 `ColorSpace` 枚举 **Gamma=0 / Linear=1**。

## 0. 色彩空间判定

`ProjectSettings.asset:53` = `m_ActiveColorSpace: 0` → **当前是 Gamma**。实测材质基数：`Assets` 下 2260 个 `.mat`，1811 个用 `Universal Render Pipeline/Lit`（80.1%），**0 个**用任何 `SiliconToon/*`。（"924 / 2021" 与本轮实测 2260/1811 口径不符，待验证来源。）

### P0-1 色彩空间仍是 Gamma，而仓库里有一把无校验强切 Linear 的刀
- 问题：`SiToonLinearize.cs:31-39` 只要不等 Linear 就无条件写 `PlayerSettings.colorSpace = ColorSpace.Linear` + `SaveAssets`；通过判据只有"枚举是 Linear 且 shader 零 error"（`:69`），**完全不看画面**。
- 证据：`ProjectSettings.asset:53`；`SiToonLinearize.cs:31-39`；`SiToonLinearize.cs:53-58` 只 print `volumeComponents` 不 assert。
- 会不会整体变暗/偏色：**不会单向变暗，而是两股相反力叠加**。(1) 贴图侧 `sRGBTexture=1` 的 Albedo 被解码 sRGB→线性，采样值变小 → 中间调**变暗**；(2) 常量侧 `_BaseColor`、`_SiShadowTint/Mid/LightTint`（`SiliconToon_Ground.shader:36-38`）与 `SiliconWeatherSystem.cs:100-130` 的 Gradient 字面量未经 `Color.linear`，在 Linear 下被当线性值 → 等于**提亮**、暗部发灰；(3) 净效应=对比度压缩+暗部发灰，方向取决于内容占比 → **必须 A/B 定论，禁止口算**。
- 修法：现在不切。先补三层护栏：(a) `SiToonLinearize` 加 `-dryrun` 与切换前基线截图；(b) 所有运行时字面量颜色走统一 `ToActiveSpace()`（Linear 时 `.linear`）；(c) 切空间与材质迁移**分两次提交**。
- 判据（切换前后验收对照）：见下表，任一红线即回滚。

| 对照项 | Gamma 基线 | 切 Linear 后期望 | 红线 |
|---|---|---|---|
| 主场景同机位截图 | 晨/午/昏/夜 4 张 | 同机位 4 张 | 逐张 ΔE00 中位数 < 3，且无单向整体平移 |
| albedo 采样 | 抽 20 个 URP/Lit 材质取中心 1px | 同 20 个 | 单点 RGB 差 < 8/255，不整类偏色 |
| 贴图 sRGB flag | `sRGBTexture=1` 计数 | 数量不变 | 数量变化=有 flag 被自动改写，阻断 |
| 阴影/暗部亮度 | 阴影区均值 | 同区域 | 提亮 ≤ 15%（超=常量侧在发灰） |
| Shader error | 7 个 SiliconToon 全 0 | 全 0 | 任一 error 即 FAIL |

## P0 级

### P0-2 后处理整条链是关的：Profile 为空 + 场景无 Volume + 主场景相机无后处理开关
- 问题：Profile 的 `components:` 是 5 条 `{fileID: 0}`，**一个 VolumeComponent 都没有**（无 ColorAdjustments/WhiteBalance/Tonemapping/Bloom）；主场景相机连 `UniversalAdditionalCameraData` 都没有。这是"高级感"最大且唯一的缺口，优先级高于任何 shader 调优。
- 证据：`ShowcaseVolumeProfile.asset:15-20`；`VoxelForgeURP.asset:137` `m_DefaultVolumeProfile: {fileID: 0}`；`FirstStreet.unity` 中 `m_RenderPostProcessing`/`UniversalAdditionalCameraData` 命中 **0**；全工程 `.unity/.prefab` 中 `m_Profile` 命中 **0**（对比 `StylizedTerrainShowcase.unity:3714` 是开的，但也没挂 Profile）。
- 修法：**别从零调**。仓库已有 5 个填满的档位 `Assets/VoxelForge/Art/{DawnCool,NeonNight,CathedralWarm,DesktopTheme,Sample0_NeonStation}.asset`，均含 Tonemapping(mode=2)+ColorAdjustments+WhiteBalance+Bloom+Vignette，直接复制成四时段基座挂进 Profile；FirstStreet 相机补 CameraData 并开 `m_RenderPostProcessing=1`。
- 判据：四时段各一张截图，Tonemapping/Bloom/ColorAdjustments 在 Frame Debugger 的 PostProcess pass 中可见且非恒等；Volume 权重 0 与 1 两版截图 ΔE00 中位数 > 3。

### P0-3 天气宿主从未进入任何场景 → `_SW_*` 全局在运行时从未被写过
- 问题：`SiliconWeatherSystem` 的序列化字段在全工程 29126 个 `.unity/.prefab` 中命中 **0**（`cycleSeconds`/`weatherTransitionSeconds`/`targetSunLight` 全 NONE）。叠加"0 个材质用 SiliconToon"，结论：昼夜链路对当前画面**完全零作用**，只在 EditMode 探针里跑过。
- 证据：`SiliconWeatherSystem.cs:76-81`（每帧 ApplyAll）、`:143-166`（15 条 SetGlobal）、`:173`（`targetSunLight` 可空且无默认）；scene/prefab 字段名命中 0；材质实测 0/2260。
- 修法：FirstStreet 加宿主对象，`targetSunLight` **必须**指向主光——否则 1811 个 URP/Lit 材质只认 Light 组件、不认 `_SW_LightColor`，昼夜对它无效。先只做这一步并出四时段图，再谈换 shader。
- 判据：运行时 `Shader.GetGlobalVector("_SW_SunDir").w == 1`；`startHour` 取 0/6/12/18，主光 rotation 与 intensity 必须随之变化；关掉宿主后 4 张截图与基线**完全一致**（反证链路已接通）。

### P0-4 FirstStreet 里根本没有主方向光
- 问题：主场景只有 4 个对象（`Region View`/`Street Tile 1`/`Street Tile 2`/`Street Camera`），全文 `m_Intensity` 命中 0、Directional Light 命中 0，环境光走天空盒（`m_AmbientMode: 0`）。没有主光 → URP/Lit 只剩 ambient → 画面必然平、灰、无方向性。这是"不像有钱做的"第一因，比色彩空间更靠前。
- 证据：`FirstStreet.unity` 对象名清单（实测 4 项）；`:19-31` `m_Fog: 0`、`m_AmbientMode: 0`、默认天空盒；无 Light 组件。
- 修法：加一盏 Directional Light（Rotation 交给 `ApplyMainLight` 接管）+ 开 fog + 挂 P0-2 的 Volume，三件一起做才有成品感。
- 判据：场景存在 1 盏 directional light 且被 `targetSunLight` 引用；关灯前后截图有明确方向性阴影差。

## P1 级

### P1-1 `_SW_SunDir.w` 语义在写入端/消费端/注释端三处不一致（地雷）
- 问题：写入端恒写 1（旗标）；消费端 `step(0.5h,w)` 当旗标用；core 库头注释却写 `w=太阳高度权重`。任何人照注释把太阳高度写进 w，中午后 `w<0.5` → 整条天气链瞬间判为"未接管"，光色弹回材质本地值。
- 证据：`SiliconWeatherSystem.cs:143` `new Vector4(sun.x,sun.y,sun.z,1f)` + `:130` 注释"w 分量=1 告知 shader 天气系统已接管"；`SiliconToonCore.hlsl:24` `step(0.5h,_SW_SunDir.w)`；但 `SiliconToonCore.hlsl:14` 注释 `w=太阳高度权重 [0,1]`；`SiliconWaterCore.hlsl:113` 又正确写明"恒 1，不是太阳高度"。
- 修法：`SiliconToonCore.hlsl:14` 注释改为 `w = 启用旗标（恒 1）`；太阳高度另开 `_SW_SunHeight` 单标量；加 EditMode 断言 w 恒 1。
- 判据：`grep "w=太阳高度"` 归零；断言在 0/6/12/18 四档均通过。

### P1-2 `_SW_FogDensity` / `_SW_FogColor` 是死变量，雾完全不生效
- 问题：天气状态机算的雾权重每帧写进全局，但**没有 shader 读它**，也没有任何运行时代码写 `RenderSettings.fog/fogDensity/fogColor`。雨/雪/暴风权重对画面零贡献，"天气"目前只是数值。
- 证据：`SiliconToonCore.hlsl:17-18` 仅声明；全 `Shaders` 目录对 `_SW_Fog` 的引用只有这 2 行；`SiliconWeatherSystem.cs:152-153` 写入；`FirstStreet.unity:19` `m_Fog: 0`；运行时无 `RenderSettings` 写入（只有 proof 工具把它关掉）。
- 修法：二选一——(a) core 库加 `SiliconApplyFog()` 由各 toon pass 末尾调用；(b) 宿主写 `RenderSettings.fog+fogDensity+fogColor`，URP `MixFog` 自动接管（水已在用，见 `SiliconToon_Water.shader:200`）。
- 判据：同机位 fog 权重 0→1，中心 100×100 区域平均色与远景对比度必须有可测变化。

### P1-3 水体的深度依赖没有任何降级路径
- 问题：泡沫与深浅三色 ramp 全靠 `SampleSceneDepth`，但无 keyword 分支、无可用性判断。主相机因 `m_RequireDepthTexture: 1` 尚可，Overlay/UI 相机与渲染到 RT 的探针相机不保证有深度。
- 证据：`SiliconToon_Water.shader:172` `SampleSceneDepth(uv)`；`:174-176` `LinearEyeDepth` 直连；全文无 `#if`/keyword 保护；`VoxelForgeURP.asset:22` `m_RequireDepthTexture: 1`；`VoxelForgeRenderer.asset:123` `m_CopyDepthMode: 1`（AfterOpaques，主链是通的）。
- 降级后果（数学推导，待实机验证）：深度未绑 → `sceneDepthRaw=0` → `LinearEyeDepth(0)`=远平面 → `depthDiff` 饱和为 1 → `depth01=1` 全水面变 `_DeepColor`、`foam=0`。不是黑屏，而是**岸边泡沫的"高档感"静默消失且无告警**，最难查。
- 修法：引入 `_SCENE_DEPTH_AVAILABLE` keyword，不可用时 `depthDiff=0.5` 中性档 + `_FoamWidth=0`；`SiToonWaterProof` 加"无深度相机"用例。判据：无深度相机下水面仍出 3 段深浅色阶且无假泡沫；有深度时泡沫宽度随 `_FoamWidth` 线性变化。
### P1-4 单 host 每帧无条件刷全局 → 双区异天气同屏必互抢（MMO 硬阻塞）
- 问题：一个 MonoBehaviour、一个 `_states`、一个 `targetSunLight`，每帧无条件覆盖 15 个进程级全局变量。两区不同天气同屏时最后 Update 的赢，整屏忽明忽暗；`SetGlobal*` 是进程级的，按对象隔离不成立。且 `m_SupportsLightLayers: 0`，引擎侧的分区光照隔离也没开。
- 证据：`SiliconWeatherSystem.cs:76-81` 每帧 `ApplyAll()`；`:143-166` 无 zone/优先级/权重；`:173` 单 `targetSunLight`；`VoxelForgeURP.asset:111` `m_SupportsLightLayers: 0`。
- 修法（按成本从低到高）：(1) **分区注册表**：新增 `WeatherZone`(Bounds+权重)，宿主"多区求值→按相机位置归一化权重→加权混合→**仍只单点写全局**"，保住每帧单点这个好设计；(2) **同屏双区**（视距内真出现两套天气）：全局方案物理上不可能，必须下沉到 per-object——`UnityPerMaterial` 加 `_SiZoneIndex` + StructuredBuffer 存各区 `_SW_*`，shader 按 index 取；(3) **光照侧**：打开 `m_SupportsLightLayers: 1`，每区一盏 directional light + 独立 LightLayer，相机按区切 layer mask；(4) **优先级**：`剧情/事件 > 玩家所在区 > 相邻区 > 全局默认`，并暴露当前生效 zone id。
- 判据：构造两个重叠 zone（一暴雨一晴），相机在交界来回移动：参数必须**连续插值**、无跳变、无闪帧；同帧不允许出现第二个 host 写入（`ApplyAll` 入口加"本帧已写"断言）。

## P2 级

### P2-1 阴影距离 120m，对俯视大世界偏短
- 证据：`VoxelForgeURP.asset:91-95`：`m_ShadowDistance: 120`、4 级联、`m_Cascade4Split {0.067, 0.2, 0.467}` → 近似分界 8/24/56/120m。修法：按最高工作机位高度反推，先做 200~300 的 AB，别一次拉满。判据：最高机位下阴影硬截断边界不得出现在画面内；120→250 的 AB 无可察跳变即说明 120 够用。
### P2-2 软阴影高档 + 4096/2048 双 shadowmap，移动/WebGL 未验证
- 证据：`VoxelForgeURP.asset:100/103` `m_SoftShadowsSupported:1` `m_SoftShadowQuality:2`；`:48` 4096；`:52` 2048；`:50` 每物体 8 盏额外光。本轮未跑 profiling，**不填 fps 数字**。判据：目标机 shadow pass GPU 时间 ≤ 帧预算 25%；不达标先降 `m_ShadowDistance`，再降级联数，最后才降分辨率。
### P2-3 天空的 2.2× HDR 太阳在无 Bloom/Tonemap 下被硬裁剪
- 证据：`SiliconToon_Sky.shader:100-101` `col += _SiSunColor.rgb * smoothstep(...) * (disc + halo) * 2.2h`；`:104` `col *= _SiExposure`；而 P0-2 决定当前无 Bloom/Tonemapping 承接 → 太阳是死白圆盘，halo 那圈 0.35 暖色被一起裁掉。修法：P0-2 落地后再验，量级参考仓库既有档位 `DawnCool` threshold 0.9 / intensity 0.55、`NeonNight` 0.75 / 1.1。判据：圆盘外围 2~4 倍半径有可见暖色溢出且圆心不整片裁到 255。
### P2-4 正午太阳到天顶 → 阴影消失、正午最平
- 证据：`SiliconClock.cs:96-99` `elev = SunElevation * Deg2Rad * 90`，12 点 `SunElevation=1` → `elev=90°`，`r=Cos(90°)=0` → 方向 `(0,1,0)` 正上方。修法：elevation 映射到带纬度倾角的区间（如 [−15°,75°]），方位角不动。判据：12:00 主光与竖直方向夹角 ≥ 15°，建筑侧立面仍有色阶差。
### P2-5 迁移器"换 shader 零改值"在 metallic/smoothness 贴图上会静默丢数据
- 证据：`SiToonMaterialMigrator.cs:88-95` 只 `mat.shader = target`；`SiliconToon_Ground.shader:9-34` 属性名与 URP/Lit 同名（`_BaseMap/_BaseColor/_BumpMap/_BumpScale/_OcclusionMap/_Metallic/_Smoothness/_EmissionMap/_Cutoff`），"零映射"对**标量**成立；但 Ground 属性块无 `_MetallicGlossMap`/`_SpecGlossMap`。待验证：`_MetallicGlossMap` 实际使用率本轮未统计。判据：DRY-RUN 单列"`_MetallicGlossMap != null` 的材质数"；迁移前后像素差应集中在高光区，不得整体明度平移。
## 总裁决

**不通过（BLOCK）。** 阻塞点不在 shader 质量，而在三件"线没接上"的事，且都不需要新写渲染代码。
1. **P0-3/P0-4 同一根因**：主场景既无主光、宿主也没进场景；0/2260 材质用 SiliconToon，所以哪怕现在挂宿主，1811 个 URP/Lit 材质也只认 `targetSunLight`。**先接光 → 再接宿主 → 再谈换 shader**，顺序不能反。
2. **P0-2 才是"高级感"的钱**：Volume 全空 + 相机后处理没开 + 无 Tonemap，画面必然平灰廉，与色彩空间无关。仓库里躺着 5 个填满的档位，这步是复制粘贴级成本，却是观感跳跃最大的一步。
3. **P0-1 结论**：工程当前是 **Gamma（`m_ActiveColorSpace: 0`）**。不要现在切 Linear，更不要用 `SiToonLinearize`——它切完就报 PASS，画面变灰也报 PASS。先补基线截图+ΔE 对照+常量统一转换入口。
4. **P1-1 是定时炸弹**：修一行注释的成本，不修会在某次"优化太阳高度"时打断整条昼夜链（`SiliconWaterCore.hlsl:113` 已写对，把 `SiliconToonCore.hlsl:14` 对齐即可）。
5. **P1-4 现在不动不影响单区**，但双区同屏即硬阻塞：先用"多区加权→单点写全局"留缝，per-object zone index 留后续；`m_SupportsLightLayers: 0` 建议提前打开，否则分区光照将来返工。
6. 一句话：**配方齐全、灶没点火**——shader 有 7 个、天气有、时钟有、Volume 档位也有，但主场景没光、没后处理、没宿主、没材质迁移。按 **P0-4 → P0-3 → P0-2 → 再评估 P0-1** 推进，每步都有可见画面收益。

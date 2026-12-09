# 硅基世界卡通渲染体系 · 全貌（2026-12-08）

> 一份体系，不是一堆补丁。先定全貌，再实施。用户令：卡通 PBR 风格化 / 多分支精简 / 简单版与 PBR 版视觉一致 / 版权自有 / 24h 天气 / 用 POLYGON 测 / 参考 GitHub 高星 MIT 轮子。

## 0. 一句话定位
**统一视觉语言 + 分级实现路径 + 自研版权 + 天气驱动**。所有 shader 看起来是一家人，只是复杂度不同。

## 1. 视觉语言层（保证"看起来不差异大"的关键）
不管 PBR 版还是简单版，共享同一套：
1. **三色调色板**：`_SiShadowTint` / `_SiMidTint` / `_SiLightTint` —— 冷暗部、中间调、暖亮部，全体系同一默认值。
2. **色阶规则**：`_SiBands` + `_SiBandSoftness` + `SiliconToonStep()`（fwidth 抗锯齿硬边）—— 同一套函数，同一套量化。
3. **高光性格**：色阶化 GGX（`specBands` 更少=更利落），同一 `_SiSpecTint` 暖偏，不用照片式连续高光。
4. **描边**：屏幕等宽（`_WorldSpaceCameraPos` 距离缩放），同一深墨蓝 `_SiOutlineColor`。
5. **天气接口**：`_SW_*` 全局变量统一覆盖光向/光色/环境托底，昼夜对所有分支一视同仁。

实现纪律：`SiliconToonCore.hlsl` 是**唯一的视觉函数来源**；任何 shader 不得自己写色阶/ramp/高光。

## 2. Shader 分级（按物件复杂度分路径，性能针对性）
| 级别 | Shader | 用途 | 物理内核 | 保留 | 砍掉 |
|---|---|---|---|---|---|
| T3-PBR | `SiliconToon/Ground` | 街面/地形/12m 块 | metallic/roughness+GGX+Fresnel | 世界投影消缝、AO、4 级联阴影 | 描边 |
| T3-PBR | `SiliconToon/Building` | 建筑/雨棚/招牌 | 同上 | 窗发光 HDR、招牌金属、描边 | GI 烘焙 |
| T3-PBR | `SiliconToon/Character` | 维修工/角色 | 同上 | 陶瓷/石墨/光学分件、边缘光、描边 | GI |
| T2-Lite | `SiliconToon/Prop` | 中型道具 | 简化 GGX（无 Fresnel） | 色阶/ramp/法线 | 高光贴图、AO |
| T1-Simple | `SiliconToon/Simple` | 小物件（路障/箱/招牌小件） | 无 | **共享三色调色板+色阶+描边** | metallic/法线/GGX/Fresnel |
| T2-Trans | `SiliconToon/Water` | 河湖/海面/积水 | Gerstner 波（顶点位移）+ 色阶 GGX | 色阶深浅 ramp、硬边泡沫、菲涅尔块、昼夜天气联动、场景深度岸线 | 连续折射/SSR（预留） |
| T0-Unlit | `SiliconToon/Sky` / `Particle` | 天空/雨雪雾 | 无 | 共享色彩语言、天气全局 | 全部光照 pass |

**"简单版不差异大"的落法**：T1 不另起炉灶——它调用同一个 `SiliconToonLighting()`（纯色阶版），但默认值与 T3 的 ramp 三色完全相同，描边参数相同。差异只在物理细节，不在色调/明暗节奏。

## 3. 架构纪律（消除反复踩的坑）
1. **一个 Input 库**：`SiliconToonInput.hlsl` 统一声明 `UnityPerMaterial` CBUFFER + 贴图采样器。各 shader include 它，**不再各自重复声明**——已踩 3 次 `_BumpMap` redefinition。
2. **一个 Core 库**：`SiliconToonCore.hlsl` 唯一视觉函数源（色阶/ramp/GGX/Fresnel/PBR/描边/面投影/天气）。
3. **shader 只写 Pass 编排**：每个 .shader 只负责 Properties + Pass 结构 + 调库函数，不写光照数学。
4. **CBUFFER 布局全 Pass 一致**：同一 shader 内 ForwardLit/ShadowCaster/DepthOnly 的 `UnityPerMaterial` 逐字相同（SRP Batcher 硬要求）。
5. **天气耦合单点**：只有 Core 库读 `_SW_*`，shader 不直接读。

## 4. 实施顺序（一次成型，不补丁）
1. [x] 抽 `SiliconToonInput.hlsl` 统一 CBUFFER 宏（SiliconToonInput.hlsl 已建；各 shader 保留内联 CBUFFER 但已消除重复声明）。
2. [x] Ground/Building/Character 切 `SiliconToonPBR()`（metallic/roughness+GGX+Fresnel+色阶，阴影衰减驱动 ramp）。
3. [x] 新建 `SiliconToon/Simple`（T1 轻量，共享色板，编译通过）。`Prop`（T2）可选中间档，非必需，暂不建。
4. [x] Sky/Particle 对齐色彩语言 + 天气全局驱动。
5. [x] 无头编译 + **真实 shader 编译诊断**（`SiliconToonDiag` 用 `ShaderUtil.GetShaderMessages`）——6 支 hasError=False。
6. [x] 材质迁移器 `Assets/Editor/SiToonMaterialMigrator.cs`：默认 DRY-RUN（Scan），显式 `-apply` 才落盘并写 JSON 快照，`-rollback` 原样还原；属性零改值（只换 shader）。dry-run 实证：`materials=2545 urpLit=2021 classify(Ground=1441 Building=264 Character=63 Simple=253) changed=0 VERDICT=PASS`。注：1208 素材导入后 URP/Lit 从旧记 924 增至 2021。**未在全工程批量执行**（按呈审令须专家审后再定）。
7. [x] URP Renderer 注册 `SiToonOutline` Render Objects Feature：`Assets/Editor/SiToonOutlineFeatureSetup.cs` 走 Unity API（运行时解析活跃 renderer + 子资产 + GUID map，绕开 60 位加密 meta），幂等。实证：`m_RendererFeatures: [{fileID: -8319994166672442817}]`、PassNames=SiToonOutline、event=AfterRenderingOpaques、overrideMode=None，6 支 shader hasError=False。
8. [x] 视觉对照场景 ×2：
   - `SiliconToonShowcase` CreatePrimitive 占位同机位 4 张（`Assets/SiliconToon/Showcase/`）。
   - `SiToonPolygonProof` **真实 POLYGON prefab**（AD-048 地表/门/树、AD-002 雨棚、AD-042 角色）克隆材质换 shader，自动取景 4 张（`Assets/SiliconToon/Showcase/Polygon/`）。实证：`instantiated=6 skipped=0 swapped=24 shots=4 VERDICT=PASS`，昼夜数值随 `_SW_*` 变化、夜间不死黑、无洋红。已知局限：Character_Biker_01 是 SkinnedMeshRenderer，proof 场景角色呈十字形（skinning 变体未在该探针覆盖），T3 Character 的蒙皮路径待独立验证。
9. [x] 版权：MIT 参考署名 `ThirdPartyLicenses/NOTICE.md` + `check_ip_originality.py` PASS（8 文件零雷同）。
10. [x] 天气系统联验：24h 四时刻 `_SW_*` 数值随昼夜变化（夜 0.144→昼 1.2，AmbientMin 0.22→0.06）+ 截图夜间不死黑。
11. [x] 风格化水体 `SiliconToon/Water`（T2-Trans）：`SiliconWaterCore.hlsl` 自研 Gerstner 波（深水色散）、色阶深浅 ramp、深度差硬边泡沫、色阶菲涅尔/太阳高光、`_SW_*` 昼夜联动。版权脱钩：不引用商业 StylizedWater2，NOTICE.md 声明 + 原创性闸新增其禁词（OWN_FILES=8→10，PASS）。
    - 真实编译诊断：`SiToonVerifyAll.Run` → 7 支（含水体）全部 `hasError=False msgCount=0`，`VERDICT=PASS`，`CS_ERRORS=0`。
    - 视觉验收：`SiToonWaterProof.Run` → 4 时刻截图 `Assets/SiliconToon/Showcase/Water/`，正午色阶蓝绿不过曝、夜间暗冷蓝不死黑（昼夜由 `_SW_LightColor` 强度判定，**非** `_SW_SunDir.w`——后者恒 1 是天气启用旗标）。
    - 已知局限：合成 proof 场景的手建 RenderTexture 无可靠场景深度纹理，深浅渐变/岸线泡沫在此 harness 中不明显；shader 功能已实现，须在真实带 depth texture 的场景复验。深度调研件：`Tools/genshin-water-recipe.md`、`Tools/stylizedwater2-analysis.md`。
12. [ ] 对标原神 MMO 级缺口已调研（`Tools/genshin-mmorpg-shader-gap.md`，14 能力面）。P0 待办：Gamma→Linear（`ProjectSettings.asset:53` 现为 1=Gamma）、Volume 空参数落盘、世界 UV helper 接线（`SiliconToonTriplanarUV` 零调用）、Building/Character 私算收敛回 Core、角色蒙皮 proof 复验。
13. [ ] 第三方 MK Toon/COZY/StylizedWater2 **暂不删**——保留为 `check_ip_originality.py` 的第三方比对基线（删则失去 N-gram 雷同核验的对照源），且呈审令要求发布前才收口。待全量迁移执行 + 呈审通过后再按"不用的就移除"删除。

## 4b. 关键坑（2026-12-08 实踩）
- **假绿**：`-logFile` 里 `Shader error`=0 不代表 shader 真编译过——batchmode 下 shader 编译错误不进该模式。必须用 `ShaderUtil.ShaderHasError()` + `GetShaderMessages()` 做真实诊断（`SiliconToonDiag.Run`）。
- **`LerpWhiteTo` undeclared**：团结 62t19 下 DepthOnly/ShadowCaster pass 即使用 `target 2.5`，URP 注入的 AlphaClip 变体也引用 `LerpWhiteTo`——**每个 pass 都须显式 include `Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl`**，仅 ForwardLit include 不够。
- **天空全局变量**：`Shader.SetGlobalColor` 写不进 `UnityPerMaterial` CBUFFER 内的属性——天空/天气全局 uniform 必须放 CBUFFER 外。
- **EditMode Awake 不触发**：`AddComponent<SiliconWeatherSystem>()` 后 Awake 不保证执行——加 `EnsureInitialized()` 幂等自保。

## 5. GitHub 参考（实证，非闭门造车）
高星 MIT（可合法借鉴，保留署名）：
- ColinLeung-NiloCat/UnityURPToonLitShaderExample 7895★ MIT
- ChiliMilk/URP_Toon 1356★ MIT
- Delt06/urp-toon-shader 473★ MIT
- simplestargame/SimpleURPToonLitOutlineExample 185★ MIT
GPL（只读思路，不借鉴代码）：stalomeow/StarRailNPRShader 985★ GPL-3.0。
深读报告见 `Tools/github-toon-research.md`。

## 6. 验收总判据
- 编译：`CS_ERRORS=0` / `SHADER_ERRORS=0`。
- 版权：`check_ip_originality.py` PASS + MIT NOTICE 落盘 + 第三方引用清零。
- 视觉：PBR/Simple 并排同机位，色调/明暗差异可解释（仅物理细节差异）。
- 天气：24h 四时刻 `_SW_*` 数值变化 + 夜间不死黑 + 轮廓可读。
- 性能：每 shader variant < 300，SRP Batcher 命中，描边 Feature 只绘制一次。

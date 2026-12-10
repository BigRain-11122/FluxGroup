# 硅基世界风格化 · 缺口盘点（2026-12-08）

> 范围：`D:\FluxGroup\silicon-earth\engine`（团结 2022.3.62t19 / 团结 1.11.2 / URP 14.2.0-t1）。
> 方法：只读盘点 Assets 目录、场景 YAML、URP/Renderer 资产、Volume Profile、天气代码、材质迁移记录。
> 本件是盘点，不是修复单；优先级见 §6。

## 0. 结论先行

风格化的**骨架已经有了**（6 支自研 shader + 天气时钟 + 六态状态机），但**肉还没长上**：
材质没迁移、后处理是空的、没有真正的 3D 城市场景、水体与天气都只有"方案/变量"没有"可见表现"，四季不存在。

## 1. 已经有的

1. `Assets/SiliconToon/Shaders/`：Ground / Building / Character / Simple / Sky / Particle 共 6 支，统一 `SiliconToonCore.hlsl` 视觉函数源。
2. `Assets/SiliconWeather/Runtime/`：SiliconClock（24h）+ SiliconWeatherStateMachine（Clear/Cloudy/Rain/Snow/Fog/Storm 六态权重）+ 写 `_SW_*` 全局。
3. `Assets/Settings/VoxelForgeRenderer.asset`：已注册 `SiToonOutline` Render Objects Feature（唯一一个 feature）。
4. `Assets/Settings/VoxelForgeURP.asset`：HDR=on、MSAA=4x、RenderScale=1、Additional Lights=8/物件、ShadowDistance=50m。
5. `Assets/_External/Vendor/ThirdParty/`：POLYGON 48 套、MK Toon、COZY Weather 3、Layer Lab GUI 6 套。
6. `Assets/SiliconToon/Showcase/`：四时段对照截图（silicontoon_* / polygon_*）。
7. 材质迁移器 `Assets/Editor/SiToonMaterialMigrator.cs`：DRY-RUN 实测 materials=2545 / urpLit=2021 / changed=0。

## 2. "有水体和天气四季"的实际状态（校准）

| 说法 | 工程内实际 | 证据 |
|---|---|---|
| 水体 | 只有 POLYGON 静态水材质 + `07_cyan_water` PBR 贴图；**无波浪/泡沫/折射/岸线/涟漪/浮力**；Tidework 未导入 | `glob **/*Tidework*` 零文件；`Assets/_External/Vendor/ThirdParty/POLYGON/**/Water*.mat` |
| 天气 | SiliconWeather 只写 `_SW_*` 全局变量，**不产生任何可见天气**；场景里零 COZY 引用 | `SiliconWeatherSystem.cs`；`search Cozy in Assets/Scenes` 零命中 |
| 四季 | **不存在**：天气代码零 season/spring/autumn 关键词；COZY 的 Snow and Seasons 只是 demo | `search season in Assets/SiliconWeather` 零命中 |

## 3. P0 · 不补就不算"风格化世界"

1. **材质没迁移**：2545 个材质里 2021 个仍是 URP/Lit，迁移只做过 dry-run（changed=0）。风格化只活在 6 支 shader 里，没落到资产上。
2. **后处理是空的**：`ShowcaseVolumeProfile.asset` 的 components 全是 `{fileID: 0}`，没有 Bloom / ToneMapping / Color Grading / Vignette / DoF。这是"廉价引擎截图感"的第一来源。
3. **没有真正的 3D 城市场景**：`Assets/Scenes` 只有 `FirstStreet.unity`（2 个 SpriteRenderer 的 2D 拼贴）和 `StylizedTerrainShowcase.unity`（24 块地表样本）。城市装配不在此工程。
4. **水体未实现**：无风格化水体系统、无自研 Water shader。
5. **天气不可见**：无雨/雪粒子、无云、无体积雾、无闪电、无湿地面。
6. **四季未实现**：无季节状态、无植被换色、无落叶/积雪覆盖。

## 4. P1 · 决定"活"和"高级"

7. **天空只有渐变+星星**：无云层、无大气透视/高度雾、无日月细节；COZY 有云但未接。
8. **植被无风动**：Synty 树/草静态；无顶点风/草摆动 shader。
9. **夜景无布光**：Building 有窗发光 HDR，但无路灯池、无霓虹分级、无车灯流。
10. **无环境 VFX**：雨雪、落叶、尘土、鸟群、蒸汽、车尾灯拖尾都没有。
11. **无贴花/湿地面**：Renderer 只有 SiToonOutline 一个 feature，URP Decal 未启用；积水/油渍/井盖/磨损都没有。
12. **无反射**：水面与湿地面无 SSR/平面反射，夜景会"干"。
13. **角色蒙皮未验证**：Character shader 的 SkinnedMeshRenderer 在 proof 里呈十字形；无动画/人群/载具。
14. **UI 未选型**：Layer Lab 6 套只是 demo，没有硅基世界自己的 UI 语言（图标/字体/九宫格/动效）。
15. **无音频层**：无 AudioMixer（除 COZY 自带）、无城市底噪/天气音/交互音。
16. **无 SSAO/接触阴影**：物件会"浮"。

## 5. P2 · 工程化与打磨

17. **性能预算未定**：WebGL/移动端目标，但无 LOD/合批/变体预算/帧率基线；当前 MSAA 4x + 8 灯/物件 + 50m 阴影是 PC 档。
18. **无色彩脚本/LUT**：四时段没有各自的调色。
19. **测试为空**：`Assets/SiliconToon/Tests` 只有 meta，无 shader 契约/视觉回归。
20. **美术基准仍是 2D 时代**：`ART-DIRECTION.md` 写"默认验证路线固定正交俯视和 2D Tile"，与 3D URP 切换不一致，会误导后续资产生产。

## 6. 建议顺序（先做这三件）

1. **后处理 + 四时段调色**（成本最低、画面提升最大）：建一个 Volume Profile（Bloom / ToneMapping / Color Adjustments / Vignette / DoF），白天/黄昏/夜/雨天各一套参数。
2. **材质迁移小步跑**：先 Showcase 24 块 + 一条街，别全量；跑完留四时段截图。
3. **水/天气二选一做"可见"**：水体买 Tidework 或先做一版自研平面水；天气先接雨/雪粒子 + 湿地面，再谈四季。

## 7. 证据指针

- 场景：`Assets/Scenes/FirstStreet.unity`、`Assets/Scenes/StylizedTerrainShowcase.unity`
- 自研体系：`Assets/SiliconToon/ARCHITECTURE.md`、`Assets/SiliconToon/README.md`
- 天气：`Assets/SiliconWeather/Runtime/SiliconWeatherSystem.cs`
- 材质盘点：`subsidiaries/cph4/tools/silicon-toon-scene-audit.md`
- 美术基准：`ART-DIRECTION.md`
- URP/Renderer：`Assets/Settings/VoxelForgeURP.asset`、`Assets/Settings/VoxelForgeRenderer.asset`
- 后处理：`Assets/Art/StylizedTerrain/ShowcaseVolumeProfile.asset`


## 8. 平台约束变更（2026-12-08：PC Steam 首发）

- 首发平台：PC Steam（Windows x64），不再是 WebGL/移动端优先；性能与效果档位按 PC 重定。
- 性能基线：1080p/60fps（GTX 1060 / RX 580 级为中低配下限）；Steam Deck 30-40fps 列为验证项（待定）。
- 可上调的效果：阴影 100-150m、后处理全栈、URP Decal、SSAO、平面反射、体积雾、GPU 粒子；Tidework 用高画质档而不是移动端档。
- 必须改的工程设置：
  1. `m_ActiveColorSpace: 0`（Gamma）→ **Linear**。PBR/卡通色阶/后处理都依赖线性空间，Gamma 下成片会灰、Bloom 会脏。
  2. `companyName: DefaultCompany` / `productName: project-t19` → 正式产品名；构建目标 Windows x64。
- 新增 Steam 发行面：
  1. Steamworks 初始化（Steamworks.NET 或 Facepunch.Steamworks）+ App ID。
  2. 成就、云存档、Steam Input（手柄）、Rich Presence。
  3. SteamPipe / depot 配置 / 分支（default、beta）。
  4. 商店页素材：胶囊图、截图、预告片、描述、标签。
  5. Demo / Playtest、AI 内容披露、隐私政策、EULA、年龄分级。
  6. Steam Deck（Proton）验证、崩溃报告（可选 Sentry/Backtrace）。
- 重排后的顺序：Linear + 正式产品名 → 后处理 + 四时段调色 → 材质迁移小步 → 水/天气可见 → Steamworks 框架 → 构建管线 → 商店素材。

# 自研卡通 shader 接入影响评估（场景资产只读盘点）

- 日期：2026-12-08；范围：`Assets/Scenes/FirstStreet.unity`、`Assets/Scenes/StylizedTerrainShowcase.unity`。
- 方法：直接解析 Unity/Tuanjie YAML 文本（按 `--- !u!class &id` 分块），未打开引擎、未改动任何资产。行号均为对应文件 1-based 行号。
- 结论先行：两个场景**没有** SkinnedMeshRenderer；FirstStreet **没有** MeshRenderer；真正需要评估的只有 Showcase 场景 24 个内嵌 URP/Lit 材质（全部不透明地表样本）。

## 0. 关键结论

1. FirstStreet 是 2D 拼贴场景：2 个 SpriteRenderer + 内置 Sprite 默认材质，**不在卡通 shader 首批范围**。
2. StylizedTerrainShowcase 的 24 个 MeshRenderer 一一对应 24 个**场景内嵌 Material**，100% 使用 URP/Lit（shader GUID `933532a4fcc9baf4fa0491de14d08ed7`，见 `StylizedTerrainShowcase.unity:135`；生成脚本 `Shader.Find("Universal Render Pipeline/Lit")` 见 `Assets/Editor/StylizedTerrainShowcase.cs:164-165`）。
3. 24 个材质全部 Opaque、双面、写深度，无透明/裁剪；贴图组合高度统一：BaseMap + BumpMap + OcclusionMap（+ `_MainTex` 重复 BaseMap），无 MetallicGlossMap。
4. 风险点：场景内嵌材质与磁盘 `Assets/Art/StylizedTerrain/Materials/*.mat` **不是同一份**（磁盘版是 URP/Unlit GUID `650dd9526735d5b46b79224bc6e94025`，见 `AssetBulkImporter.cs:52` 与该 `.mat:11`）；只改磁盘 `.mat` 不会改变场景，且重建脚本会把场景改回 URP/Lit。
5. 建议先用 POLYGON 现成 prefab 搭一次性测试场景验证属性映射，再在 Showcase 场景按低→高 smoothness 分批替换；FirstStreet 不参与。

## 1. ① 场景渲染器与材质清单

### 1.1 FirstStreet（503 行）

| 对象 | 渲染器 | 材质 | 证据 |
|---|---|---|---|
| Street Tile 1 | SpriteRenderer (class 212) | 内置默认 Sprite 材质 `fileID:10754, guid:0000000000000000f000000000000000` | `FirstStreet.unity:247,270-271` |
| Street Tile 2 | SpriteRenderer (class 212) | 同上（共享内置材质，无工程 `.mat`） | `FirstStreet.unity:337,360-361` |

- 两张 Sprite 均指向同一 sprite `guid:3a8f9b9582354824996bab3eacf04e7d`（`:293,383`），构建脚本指向 `Assets/Art/Tiles/tile-12m-001.png`（`Assets/Editor/FirstStreetBuild.cs:12`）。
- MeshRenderer / SkinnedMeshRenderer：**0 / 0**（全文件仅 18 个 YAML 对象：4 GameObject、4 Transform、2 SpriteRenderer、1 Camera `:427`、1 PrefabInstance `:127` 等）。
- 环境：`m_SkyboxMaterial` 为内置 skybox（`:31`）；`Global Volume (High Quality)` 是 prefab 实例（`:127`），不是材质替换对象。

### 1.2 StylizedTerrainShowcase（6301 行）

24 MeshRenderer（class 23）+ 24 MeshFilter + 24 MeshCollider + 24 内嵌 Material（class 21）+ 29 GameObject + 3 Light（`:3481,6070,6190`）+ 1 Camera（`:3743`）。SkinnedMeshRenderer：**0**。每个 MeshRenderer 均 `m_CastShadows:1 / m_ReceiveShadows:1`，单一材质槽；所有材质的 shader 均为 URP/Lit。下表按样本编号列出「渲染器行 / 内嵌材质行 / smoothness」：

| 材质（=同名 GameObject） | R行 | M行 | Smooth | 材质（=同名 GameObject） | R行 | M行 | Smooth |
|---|---:|---:|---:|---|---:|---:|---:|
| 01_grass_flower | 3974 | 2373 | 0.28 | 13_mossy_beige_sandstone | 523 | 4157 | 0.12 |
| 02_sand_desert | 750 | 5788 | 0.12 | 14_green_grid | 4899 | 3319 | 0.28 |
| 03_cracked_earth | 1441 | 360 | 0.12 | 15_brown_hex_cobble | 5718 | 4510 | 0.28 |
| 04_cobblestone | 2889 | 1511 | 0.28 | 16_dense_green_grass | 1794 | 3811 | 0.28 |
| 05_moss_rock | 1328 | 2606 | 0.12 | 17_green_blue_flower | 4673 | 932 | 0.28 |
| 06_red_cracked_earth | 862 | 3199 | 0.12 | 18_warm_orange_gravel | 267 | 127 | 0.12 |
| 07_cyan_water | 5605 | 2726 | 0.72 | 19_red_root_moss | 1907 | 4277 | 0.12 |
| 08_cobalt_ice | 4440 | 4969 | 0.72 | 20_blue_white_camo_ice | 3602 | 2959 | 0.72 |
| 09_teal_tile | 2253 | 1631 | 0.45 | 21_white_hex_stone | 2020 | 5908 | 0.546 |
| 10_mossy_sandstone | 636 | 1165 | 0.12 | 22_red_white_camo | 2536 | 5442 | 0.28 |
| 11_cream_pebble | 5372 | 3079 | 0.28 | 23_red_orange_leaf_litter | 4087 | 2090 | 0.28 |
| 12_beige_sandstone | 291 | 5209 | 0.12 | 24_snow_green_moss | 4786 | 5089 | 0.35 |

- 材质名与 GO 名一致；例：`18_warm_orange_gravel` 材质块 `:127-245`、GO `:247-265`、渲染器 `:267`、材质槽引用 `:291`。
- 环境：无 skybox（`:31`），`m_Fog:0`（`:19`），`m_AmbientMode:3`（`:29`）；光照候选：3 盏 Light，主光参数需以实际渲染为准。

## 2. ② 数量、贴图与透明度分布

| 维度 | 统计 | 证据 |
|---|---|---|
| 材质总数 | Showcase 24 个场景内嵌 + FirstStreet 2 个内置 Sprite 默认材质引用（共享 1 个） | `:127,360,5209…` / `FirstStreet.unity:271,361` |
| Shader | 24/24 URP/Lit（同一 GUID）；0 个卡通/自定义 shader | `:135,368,940…` |
| `_BaseMap` | 24/24 已赋值，24 个唯一贴图 | `:153-156` |
| `_BumpMap` | 24/24 已赋值，24 个唯一贴图；keywords `_NORMALMAP` 24/24 | `:137,157-160` |
| `_OcclusionMap` | 24/24 已赋值，24 个唯一贴图；keywords `_OCCLUSIONMAP` 24/24 | `:138,185-188` |
| `_MainTex` | 24/24 已赋值，GUID 与 `_BaseMap` 相同（别名，不是额外贴图） | `:177-180` |
| `_MetallicGlossMap` / `_EmissionMap` / `_Detail*` / `_ParallaxMap` / `_SpecGlossMap` | 24/24 均为 `{fileID:0}` | `:161-193` |
| 透明度/裁剪 | 24/24 Opaque：`RenderType: Opaque`、`_Surface:0`、`_AlphaClip:0`、`_Blend:0`、`_ZWrite:1`、`_Cutoff:0.5`（未启用）、`_Cull:0`（双面）、`m_CustomRenderQueue:-1` | `:144-146,211-240` |
| 其他标量 | `_Metallic:0`、`_ReceiveShadows:1` 全 24；smoothness 分布 0.12×9、0.28×9、0.35/0.45/0.546×各1、0.72×3；21_white_hex_stone 的 `_BaseColor` 为 0.645 灰，其余白色 | `:228,232-238,242` |

- 贴图实际路径按命名规则落在 `Assets/Art/StylizedTerrain/PBR/<样本名>/<样本名>_{BaseColor,Normal,AO}.png`（导入日志 `Logs/bulk-clean-refresh.log:23010-23018` 对 18_warm_orange_gravel 的 `_BaseMap/_BumpMap/_OcclusionMap` GUID 逐条对应）。
- 磁盘 `.mat` 与场景内嵌材质**同名不同 shader**：`Assets/Art/StylizedTerrain/Materials/18_warm_orange_gravel.mat:11` 是 URP/Unlit，且 `_NORMALMAP/_OCCLUSIONMAP` 在 `m_InvalidKeywords`（`:14-18`）；场景版是 URP/Lit 且关键字有效。替换时须明确唯一真源。

## 3. ③ 适合与不适合的材质

- **适合（第一批）**：Showcase 的 24 个地表样本都是不透明静态网格，具备清晰的 BaseColor/Normal/AO 三贴图，且都是低金属度（`_Metallic:0`）——建筑/地砖/砂岩/草石类（02、03、05、06、10、12、13、18、19、04、11、14、15、16、22、23）最安全。
- **适合但需单独调参**：01/17 花草、09 瓷砖、21 白石（0.45~0.546）、24 雪苔（0.35）；07 水、08 钴冰、20 冰迷彩（smoothness 0.72）依赖高光表现，直接套同一套色阶会「塑料化」。
- **不适合**：FirstStreet 的 2 个 SpriteRenderer（2D 内置 Sprite 材质、无 3D 法线/光照语义，`:271,361`）；内置 skybox（`:31`）；`Global Volume` 后处理 prefab（`:127`）。这两个场景当前**没有**粒子/UI 网格，故无需处理；未来若引入，Particle/Unlit/UI 材质应排除。
- **场景内无角色**：角色卡通验证应改用 POLYGON 的 character prefab（见 §6），不要拿 Sprite 当角色样本。

## 4. ④ 替换影响（属性映射、贴图保留、视觉风险）

| 现属性 | 卡通 shader 处理建议 | 风险 |
|---|---|---|
| `_BaseMap`（+`_MainTex` 别名） | 映射到卡通 Base/Color 贴图；`_MainTex` 保留或同步 | 只换其一会出现双份底色引用 |
| `_BumpMap` + `_NORMALMAP` | 卡通 shader 若不支持法线，需明确降级为纯色阶 | 砂岩/鹅卵石细节丢失；双面 `_Cull:0` 时背面法线需翻转 |
| `_OcclusionMap` + `_OCCLUSIONMAP` | 映射到 AO / 阴影色阶输入，注意通道（URP AO 用 G 通道习惯） | 通道误用会让整片地表变暗或失效 |
| `_Smoothness`（0.12~0.72）、`_Metallic:0` | 转为色阶分界/高光强度参数；高 smoothness 三组单独预设 | 冰/水高光消失、明暗分界突变 |
| `_Surface:0`、`_AlphaClip:0`、`_Blend:0`、`_ZWrite:1`、queue -1 | 保持 Opaque/ZWrite，避免引入透明排序 | 一旦误开透明，24 块地表交叠排序会错 |
| `_EmissionColor:0`、`_ReceiveShadows:1`、cast=1 | 保留阴影接收/投射； cartoon ramp 需响应 3 盏 Light | 阶梯阴影断裂、与主光方向不一致 |
| 场景内嵌 vs `.mat` 磁盘 | 选定唯一真源；改生成脚本 `StylizedTerrainShowcase.cs:164-165` 才能「重建后不回退」 | 只改场景会被编辑器重建覆盖；只改 `.mat` 对场景无效 |

## 5. ⑤ 推荐接入顺序（小步验证）

1. **不碰 FirstStreet**：它是 2D 拼贴 + 内置 Sprite 材质，收益为零、风险为破 2D 表现。
2. **搭临时测试场景**：按 §6 从 POLYGON 取「建筑/地表/道具/角色」各 1 个 prefab，复制材质实例，只替换其中一个材质的 shader，A/B 同机位截图 + 灯光一致。
3. **Showcase 第 1 批**：选 `12_beige_sandstone`（M `:5209`, smooth 0.12）与 `18_warm_orange_gravel`（M `:127`, smooth 0.12）两块，验证 BaseMap/BumpMap/OcclusionMap 三槽与双面/阴影。
4. **第 2 批**：0.28 组（草/卵石/叶堆等 9 块），再 0.35/0.45/0.546 三组；每批只改 2~3 个材质并留采样截图。
5. **第 3 批**：0.72 冰/水 3 块，单独 ramp + 高光参数，最后做整体一致性审查。
6. **收口**：确认视觉后再改生成脚本的 `Shader.Find` 与材质落盘策略（内嵌 vs `.mat`），并跑一次重建验证不回退。

## 6. ⑥ POLYGON 测试素材建议（用户指定 2026-12-08 新增）

`Assets/_External/Vendor/ThirdParty/POLYGON` 共 48 套（AD-001~AD-048），可直接作为卡通 shader 的 3D 测试素材。下表「材质数」=该 prefab 直接引用的唯一材质数；多数 prefab 为 1 renderer / 1 material，适合做最小 A/B。

| 类别 | Prefab 路径（相对 `engine/`） | Renderer | 材质数（材质文件） |
|---|---|---:|---|
| 建筑 | `Assets/_External/Vendor/ThirdParty/POLYGON/AD-048/PolygonStarter/Prefabs/SM_Bld_Door_01.prefab` | 1 | 1 `PolygonStarter_Mat_01.mat` |
| 建筑 | `Assets/_External/Vendor/ThirdParty/POLYGON/AD-022/PolygonCity/Prefabs/Buildings/SM_Bld_Apartment_01.prefab` | 1 | 1 `PolygonCity_Mat_01_A.mat` |
| 建筑 | `Assets/_External/Vendor/ThirdParty/POLYGON/AD-023/PolygonFarm/Prefabs/Buildings/SM_Bld_Barn_01.prefab` | 7 | 1 `PolygonFarm_01_A.mat` |
| 建筑 | `Assets/_External/Vendor/ThirdParty/POLYGON/AD-021/PolygonTown/Prefabs/Buildings/SM_Bld_Church_01.prefab` | 4 | 2：`PolygonTown_01_A.mat` + `Materials/Misc/Window_Glass.mat`（名为玻璃但当前也是 Opaque） |
| 地表 | `Assets/_External/Vendor/ThirdParty/POLYGON/AD-048/PolygonStarter/Prefabs/SM_Generic_Ground_01.prefab` | 1 | 1 `PolygonStarter_Mat_01.mat` |
| 地表 | `Assets/_External/Vendor/ThirdParty/POLYGON/AD-048/PolygonStarter/Prefabs/SM_Generic_Ground_Flat_01.prefab` | 1 | 1 `PolygonStarter_Mat_01.mat` |
| 道具 | `Assets/_External/Vendor/ThirdParty/POLYGON/AD-048/PolygonStarter/Prefabs/SM_Generic_Tree_01.prefab` | 1 | 1 `PolygonStarter_Mat_01.mat` |
| 道具 | `Assets/_External/Vendor/ThirdParty/POLYGON/AD-025/PolygonPrototype/Prefabs/Buildings/Polygon/SM_Buildings_Block_1x1_01P.prefab` | 1 | 1 `PolygonPrototype_Global_Grid_01.mat`（shader GUID `d6f2a6aa53be2674580ae1599bb9a33e`，非 URP/Lit，适合测自定义/网格材质兼容） |
| 道具 | `Assets/_External/Vendor/ThirdParty/POLYGON/AD-002/PolygonShops/Prefabs/Buildings/SM_Bld_Awning_01.prefab` | 1 | 1 `PolygonShops_Mat_01_A.mat` |
| 角色 | `Assets/_External/Vendor/ThirdParty/POLYGON/AD-042/POLYGONCityCharacters/Prefabs/Character_Biker_01.prefab` | 19 | 1 `Polygon_City_Characters_Mat_01_A.mat`（测多子网格共享材质的色阶一致性） |

- 包级规模参考：AD-048（11 `.mat`）、AD-022（25）、AD-021（25）、AD-023（29）、AD-025（37）、AD-042（12）；绝大多数 POLYGON 材质已是 URP/Lit（同一 GUID `933532a4…`），与 Showcase 场景材质同构，因此测试结论可迁移。
- 排除项：粒子/FX 类 prefab（如 AD-022 `PolygonCity/FX/FX_Rain.prefab`、AD-003 粒子包）、天空/云/雾类 shader、UI 图标（AD-039 PolygonIcons）不参与首批卡通化验证。

## 7. 方法局限

- 本报告为静态 YAML 文本盘点，未验证运行时 shader 变体、后处理体积与光照实际画面；`_Cull:0` 与双面法线行为需实机截图确认。
- 场景内嵌 Material 与磁盘 `.mat` 的 GUID 体系在 Tuanjie 中不完全一致（贴图 GUID 见于导入日志而非 `.meta` 的 `guid:` 字段），贴图路径按日志与生成器命名规则推定，逐张文件存在性未逐一核对。

# 垂直切片资产清单（SiToonPlaySlices）

> ## ✅ 2026-12-09 取景已修复（三切片有实内容）
> 相机改为**透视**（CAMERA-DECISION-v2：orthographic=false, FOV34°, pitch56°）。取景修复三步：
> 1. 排除尺寸离群件（POLYGON 巨型地面/特效单件可达 240+ 单位，会把包围盒拉飞、相机退到 500+）；
> 2. 实例化后按包围盒把预置体底面压回地面、footprint 对齐安放点（部分预置体网格轴心离原点极远，如 GarageDoor 子件在 y=241）；
> 3. 取景距离按盒的横/深/高分别对水平/垂直 FOV 求最大（不再用球半径塞最小角）。
> 实测（2026-12-09，2022.3.62t19，-batchmode -force-d3d11，无 -nographics）：A nonbg 6.8%/bbox宽0.91、B 16.9%/0.59、C 11.7%/0.87；颜色数 686/1305/251；三张均看清建筑/棚屋实体。
> 仍为 [PROTO]：POLYGON 仅原型参照、L1 红线；观感（构图/配色/皮克斯读法）待 CEO 人工眼判；不据此上传、不进提审包。
> 历史（已解决，留档）：-nographics 全灰、SkyDome 包相机、陈旧 UnityLockfile 崩溃、球半径取景过保守导致缩点。

> 2026-12-08。对应 `Assets/Editor/SiToonPlaySlices.cs`。
> 设计源：`SiliconEarth/DESIGN/POLYGON-FACTIONS-PLAY-v1.md` §四；分级源：`Assets/SiliconToon/ARCHITECTURE.md` §2。
> 所有 prefab 路径已在 `Assets/_External/Reference/_Reference/POLYGON/` 下用 glob + Test-Path 逐一核实存在。

## 运行方式（单次 batchmode 出三张）

```
Tuanjie.exe -batchmode -quit -projectPath D:\FluxGroup\silicon-earth\engine \
  -executeMethod SiToonPlaySlices.Run -logFile <log>
```

输出：`Assets/SiliconToon/Showcase/Slices/slice_A.png`、`slice_B.png`、`slice_C.png`（各 960×540）。
脚本只克隆材质到内存并换 shader，**不写任何 .mat**，跑完 `DestroyImmediate` 清理；
prefab 缺失只 `LogWarning` 并 `skipped++`，不中断；末尾 `EditorApplication.Exit(0/1)`（batchmode 下）。
菜单入口：`subsidiaries/cph4/tools/SiliconToon/Render Play Slices`。

## 共用渲染装置

- 机位：一台 56° 正交俯视相机（`orthographic=true`，按当前切片 Renderer 包围盒自动取景），与 `SiToonPolygonProof` 同构。
- 昼夜：一个 `SiliconWeatherSystem`（`autoAdvance=false`）＋ 一盏方向光 `targetSunLight`；`SetHour()` 驱动 `_SW_*` 全局，三切片只切时刻。
- 天空：反面球 + `SiliconToon/Sky`（T0-Unlit），每次渲染平移到当前切片包围盒中心。
- 三切片共原点，靠 root `SetActive` 互斥显隐，避免取景跨越百米。

## 切片 A · 首街维修店（产能方，正午 12:00）

设计定位：产能方三件套（AD-027 施工 / AD-022 城市 / AD-021 城镇）＋ AD-042 居民，落「帮着修断供零件」循环。

| 类别 | prefab 路径（Assets/ 下） | shader 档 | 为什么代表这个势力 |
|---|---|---|---|
| 地表 | `_Reference/POLYGON/AD-027/PolygonConstruction/Prefabs/Generic/SM_Generic_Ground_01.prefab` | T3-PBR `SiliconToon/Ground` | 施工裸地，产能方「世界工厂」的未完成感；世界投影消缝适合街面 |
| 地表 | `_Reference/POLYGON/AD-022/PolygonCity/Prefabs/Environments/SM_Env_Sidewalk_Straight_02.prefab` | `Ground` | 城市人行道，把施工带接进既有街区 |
| 地表 | `_Reference/POLYGON/AD-021/PolygonTown/Prefabs/Generic/SM_Generic_Ground_01.prefab` | `Ground` | 城镇底材，三件套全套落地而非只取两包 |
| 建筑 | `_Reference/POLYGON/AD-027/PolygonConstruction/Prefabs/Buildings/SM_Bld_House_Wall_Door_01.prefab` | T3-PBR `SiliconToon/Building` | 带门施工屋＝维修店的物理门面，窗/招牌 HDR 通道夜间可读 |
| 建筑 | `_Reference/POLYGON/AD-022/PolygonCity/Prefabs/Buildings/SM_Bld_Shop_05.prefab` | `Building` | 街角店铺，承接「进店」第一步；资本方模板被产能方占用的日常感 |
| 建筑 | `_Reference/POLYGON/AD-021/PolygonTown/Prefabs/Buildings/SM_Bld_House_ExteriorWall_GarageDoor_01.prefab` | `Building` | 车库卷帘门＝断供零件进出的作业口，修完挂作品上墙 |
| 道具 | `_Reference/POLYGON/AD-027/PolygonConstruction/Prefabs/Props/SM_Prop_Trestle_Table_01.prefab` | T1-Simple `SiliconToon/Simple` | 维修工作台，动作发生点；小件共享色板不抢主体 |
| 道具 | `_Reference/POLYGON/AD-027/PolygonConstruction/Prefabs/Props/SM_Prop_Crate_01.prefab` | `Simple` | 零件箱＝断供订单的库存语义 |
| 道具 | `_Reference/POLYGON/AD-027/PolygonConstruction/Prefabs/Props/SM_Prop_Roadblock_01.prefab` | `Simple` | 路障＝作业区围挡，产能方对街道的临时征用 |
| 道具 | `_Reference/POLYGON/AD-022/PolygonCity/Prefabs/Props/SM_Prop_Cone_01.prefab` | `Simple` | 城市交通锥，街面秩序的最小单位 |
| 角色 | `_Reference/POLYGON/AD-027/PolygonConstruction/Prefabs/Characters/SM_Chr_Builder_Singlet_01.prefab` | T3-PBR `SiliconToon/Character` | 施工者＝维修工本人，边缘光把角色从街景里分离 |
| 角色 | `_Reference/POLYGON/AD-042/POLYGONCityCharacters/Prefabs/Character_Roadworker_01.prefab` | `Character` | 设计指定的 AD-042 居民池；路工形象对应「来单发愁的居民」 |

## 切片 B · 能量方断供日（黄昏 18:00，blackout 起点）

设计定位：AD-001 旧电站＋AD-019 管线＋AD-047 极地站，验「大世界三判据」；不打仗也成立。

| 类别 | prefab 路径（Assets/ 下） | shader 档 | 为什么代表这个势力 |
|---|---|---|---|
| 地表 | `_Reference/POLYGON/AD-001/PolygonApocalypse/Prefabs/Generic/SM_Generic_Ground_01.prefab` | `Ground` | 废土地表＝最小核心却卡脖子的能量方的物理 decays |
| 地表 | `_Reference/POLYGON/AD-019/PolygonWarMap/Prefabs/Environment/SM_Env_Trench_Deep_Straight_01.prefab` | `Ground` | AD-019 无字面「管线」件，用战壕作管线廊道的空间替身；运筹/管线的军事语法 |
| 建筑 | `_Reference/POLYGON/AD-001/PolygonApocalypse/Prefabs/Buildings/SM_Bld_WaterTank_01.prefab` | `Building` | 储罐＝储量牌的实体化，配额的物理源头 |
| 建筑 | `_Reference/POLYGON/AD-001/PolygonApocalypse/Prefabs/Buildings/SM_Bld_AutoRepair_01.prefab` | `Building` | 旧电站检修厂房，承接「检修日帮着调配」 |
| 道具 | `_Reference/POLYGON/AD-001/PolygonApocalypse/Prefabs/Props/SM_Prop_Generator_01.prefab` | `Simple` | 发电机＝算力配额的直接出处 |
| 道具 | `_Reference/POLYGON/AD-001/PolygonApocalypse/Prefabs/Props/SM_Prop_Transformer_01.prefab` | `Simple` | 变压器＝断供簇的开关节点 |
| 道具 | `_Reference/POLYGON/AD-001/PolygonApocalypse/Prefabs/Props/SM_Prop_Powerpole_Broken_01.prefab` | `Simple` | 断杆＝blackout 已发生的可读证据 |
| 道具 | `_Reference/POLYGON/AD-001/PolygonApocalypse/Prefabs/Environment/SM_Env_StormCanal_Pipe_01.prefab` | `Simple` |  StormCanal 管段＝管线件本身，补战壕替身的具体管体 |
| 道具 | `_Reference/POLYGON/AD-047/PolygonSnow/Prefabs/Props/SM_Prop_SnowMaker_01.prefab` | `Simple` | 极地站设备，AD-047 落位；雪/能源管控的远端节点 |
| 角色 | `_Reference/POLYGON/AD-001/PolygonApocalypse/Prefabs/Characters/SM_Chr_Hazmat_Male_01.prefab` | `Character` | 防化服检修员＝电站里唯一能调配配额的人 |
| 角色 | `_Reference/POLYGON/AD-047/PolygonSnow/Prefabs/Characters/Character_Snowboarder_01.prefab` | `Character` | 极地管线站值守，让 AD-047 不只是道具 |
| 水体 | `_Reference/POLYGON/AD-019/PolygonWarMap/Prefabs/Environment/SM_Env_Crater_Water_01.prefab` | T2-Trans `SiliconToon/Water` | 弹坑积水＝崩溃带水体的军事来源；Gerstner 波＋色阶泡沫，水体档实测落点 |

## 切片 C · 边境记忆黑市（午夜 00:00，霓虹暗巷）

设计定位：AD-029 帮派＋AD-038 浪人＋AD-036 奇幻角色，验「最锋利的一笔」——找回认不出的人。

| 类别 | prefab 路径（Assets/ 下） | shader 档 | 为什么代表这个势力 |
|---|---|---|---|
| 地表 | `_Reference/POLYGON/AD-029/PolygonGangWarfare/Prefabs/Generic/SM_Generic_Ground_01.prefab` | `Ground` | 帮派地盘硬地＝灰带无主空间，不是市政街面 |
| 建筑 | `_Reference/POLYGON/AD-029/PolygonGangWarfare/Prefabs/Buildings/SM_Bld_Exterior_Shade_01.prefab` | `Building` | 外挑雨棚＝黑市棚屋的招牌语法，暗巷的第一层遮蔽 |
| 建筑 | `_Reference/POLYGON/AD-038/PolygonSamurai/Prefabs/Buildings/SM_Bld_House_Base_01.prefab` | `Building` | 浪人木屋＝「管记忆的」人住处，和帮派集装箱形成混搭 |
| 建筑 | `_Reference/POLYGON/AD-029/PolygonGangWarfare/Prefabs/Buildings/SM_Bld_Fence_01.prefab` | `Building` | 围栏＝边界感，人格交易必须「不能被长臂看见」 |
| 道具 | `_Reference/POLYGON/AD-029/PolygonGangWarfare/Prefabs/Props/SM_Prop_Container_01.prefab` | `Simple` | 集装箱摊位＝可移动的非法交易单元 |
| 道具 | `_Reference/POLYGON/AD-029/PolygonGangWarfare/Prefabs/Props/SM_Prop_Table_Metal_Preset_01.prefab` | `Simple` | 金属桌＝人格交易摊的操作台 |
| 道具 | `_Reference/POLYGON/AD-029/PolygonGangWarfare/Prefabs/Props/SM_Prop_Billboard_Sign_01.prefab` | `Simple` | 霓虹广告牌＝灰带唯一的光源语言，午夜靠它读路 |
| 道具 | `_Reference/POLYGON/AD-029/PolygonGangWarfare/Prefabs/Props/SM_Prop_Light_Wall_01.prefab` | `Simple` | 壁灯＝暗巷局部光池，和 Building 窗发光错开 |
| 道具 | `_Reference/POLYGON/AD-038/PolygonSamurai/Prefabs/Props/SM_Prop_Bell_01.prefab` | `Simple` | 铃＝浪人信物，交易完成的听觉锚点 |
| 角色 | `_Reference/POLYGON/AD-038/PolygonSamurai/Prefabs/Characters/Character_Ninja_Black.prefab` | `Character` | 忍者＝「管记忆的」中间人，黑咨询的氛围可读 |
| 角色 | `_Reference/POLYGON/AD-036/PolygonFantasyCharacters/Prefabs/Character_Female_Gypsy_01.prefab` | `Character` | 设计指定的 AD-036 池；流浪者＝人格交易摊主/被改写者 |

## shader 档位与换档说明

| 档 | shader | 接收物件 | 换档依据 |
|---|---|---|---|
| T3-PBR | `SiliconToon/Ground` | 地表、街面、战壕 | 世界投影消缝 + AO + 4 级联阴影，俯视大面积不缝 |
| T3-PBR | `SiliconToon/Building` | 建筑、棚屋、雨棚、围栏 | 窗/招牌 HDR 发光通道，夜间提亮不吞轮廓 |
| T3-PBR | `SiliconToon/Character` | 全角色 | 边缘光把角色从街景分离；`ENABLE_VS_SKINNING` 显式开 |
| T1-Simple | `SiliconToon/Simple` | 道具、小件、霓虹、箱体 | 共享三色调板＋色阶＋描边，砍 metallic/法线/GGX |
| T2-Trans | `SiliconToon/Water` | 弹坑积水（仅切片 B） | Gerstner 波＋色阶泡沫＋菲涅尔块，昼夜联动 |
| T0-Unlit | `SiliconToon/Sky` | 共享天空穹顶 | 天气全局驱动，不参与光照 |

换档机制：`new Material(src)` → `clone.shader = target`。URP/Lit 与 SiliconToon 的
`_BaseMap/_BaseColor/_Cutoff/_EmissionColor/_Metallic/_Smoothness/...` 属性名一致，贴图与数值自动保留；
Water 档属性名不同（无 `_BaseMap`），只取 `_BaseColor` 系，切片 B 的弹坑水靠 shader 默认色阶。

## 已知局限（不阻塞出片）

- 角色 prefab 多为 `SkinnedMeshRenderer`（AD-042/AD-036/AD-038/AD-001/AD-027/AD-047 全系）。
  脚本对克隆材质显式 `EnableKeyword("ENABLE_VS_SKINNING")` 以承接 T3 蒙皮变体；
  若仍出现绑姿十字形，属 `ARCHITECTURE.md` §4 已记的「T3 Character 蒙皮路径待独立验证」，非本脚本故障。
- 手建 RenderTexture 无可靠场景深度纹理，`SiliconToon/Water` 的深浅渐变/岸线泡沫在该 harness 中可能不明显，
  功能需带 depth texture 的真实场景复验。
- 昼夜判定用 `_SW_LightColor` 强度，不看 `_SW_SunDir.w`（后者恒 1 是天气启用旗标）。

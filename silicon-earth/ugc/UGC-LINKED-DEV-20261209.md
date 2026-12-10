# UGC 工具 · GitHub 调研与本轮联动开发（2026-12-09）

> 本轮把 UGC 工具从「硬编码两排摆放」升级为「目录 → 街墙布局 → 地块校验 → 安装器」一条链。
> 所有资产来自 POLYGON（_Reference/POLYGON），不引入第三方包依赖。

## 一、GitHub 调研（star/许可/维护三查）

| 轮子 | 用途 | 结论 |
|---|---|---|
| **Syomus/ProceduralToolkit**（MIT, 约 2.7k★） | 程序化建筑：HorizontalLayout 沿街累加 + Facade/Roof Planner-Constructor 分层 | **抄结构**：本轮街墙布局器照它的「沿街累加 + 规划/构建分离」写法 |
| **needle-mirror/com.unity.progrids**（Unity 官方 UPM 镜像） | 网格/角度吸附 | **不引入**：Unity 2022 SceneView 已内置 Grid Snap，装包会动 manifest 且工程有多会话并行 |
| **ahmetkoglu/UnityCityGenerator** | 网格城市生成 + Strategy 模式 | 仅作架构参考，未落地（仓库较新、星数少） |
| **LogicalError/realtime-CSG-for-unity** | 实时 CSG 关卡编辑 | 本轮不用（破坏/布尔是后续「可破坏」批次） |

> 说明：GitHub 搜索 API 在本机触发 403 限流；改用 `git clone --depth 1` 直接拉源码到 `D:\FluxGroup-store\refs\`（仓库外，不入 git）读代码确认，MIT 许可证已核对。

## 二、本轮落地（代码）

| 文件 | 作用 |
|---|---|
| `Assets/UGC/UgcStreetLayout.cs` | **新增**：街墙布局器（纯算法，无 Editor 依赖）。沿街累加宽度、贴同一街墙线、输出 UgcPlot；安全带（高度/尺寸/零件词表）可调 |
| `Assets/UGC/UgcPlotInstaller.cs` | **新增**：把 UgcPlot 还原成场景物体；几何来源用 PrefabResolver 回调注入（Editor 传 AssetDatabase，运行时可换 AssetBundle） |
| `Assets/UGC/Editor/UgcStreetProof.cs` | **改**：目录 → 布局 → 校验 → 安装 → 地面/光/相机 → 出图；材质守卫（非 URP 材质内存替换）+ 街墙填充率回执 |
| `Assets/UGC/Editor/UgcPlotRoundTrip.cs` | **新增**：地块闭环（场景↔JSON↔场景），18/18 两次一致 |

## 三、迭代记录（B2 街景，逐版打分）

| 版本 | 结果 | 问题 |
|---|---|---|
| v1 | 10 栋 + 10 件，无洋红 | 构图散、地面过曝白、1 块洋红 |
| v2 | 6 栋稀疏 | 地面仍白 |
| v3 | 12 栋 | 地面白、楼间距大 |
| v4/v5 | 地面/道路固色成功 | 取景偏紧 |
| v6 | 12 栋 + 12 件，街墙成形 | 楼全是单层 |
| v9 | **left=6(fill=0.99) right=6(fill=0.99), issues=0** | 单层 3m 单元像「平房」 |
| v11 | 8 栋多层，fill=0.95 | 25m 高塔玻璃顶面抢镜 |
| v12（待跑） | 限高 4.5–14m、扩到 9 个城市包 | 工程被并行会话 SiNoise.cs 编红，未出图 |

## 四、关键判据（本轮修正）

- **街墙连续性用填充率衡量，不用栋数**：楼宽不同，5 栋也能填满 60m；栋数多寡不代表街墙连不连续。
- 判据：`leftFill >= 0.85 && rightFill >= 0.85 && placed >= 8 && issues == 0`。
- 材质：POLYGON 2,046 个材质中 1,771 是 URP Lit、38 是 URP Unlit，不会整片洋红；个别 prefab 用内存材质守卫兜底。

## 五、下一班

1. 工程干净后跑 v12（`SiliconEarth.Ugc.Editor.UgcStreetProof.RunBatch`）。
2. 让街墙有「底商 + 上层」层次：3m 单层 shop 叠在 9m stack 下面（POLYGON 本来就是乐高模块，这是正确用法）。
3. 把 `UgcStreetLayout` 加 EditMode 单测（固定 seed → 固定布局，金样本）。

## 六、v13–v18 迭代（关键判据：正交相机是色带的根因）

| 版本 | 改动 | 结果 |
|---|---|---|
| v13 | 楼宽收窄到 11m、orthoSize 36 | 12 栋入画，但像「竖直色带」 |
| v14 | 排除 station/tower 等圆顶 | 池子被过度排除，楼变小 |
| v15 | 加 baseY 层高，单层 3m 单元叠 3 层（POLYGON 正确用法） | 50 个实例、fill=1.00、issues=0，但仍是色带 |
| v16 | 修 bug：StreetPacks 只参与排序、没做筛选（混包是色带的一部分） | 单包生效 |
| v17/v18 | 相机 60°→30° | 地面出现透视，楼仍叠成条带 |
| v19 | **相机正交 → 透视（FOV 42），站到街口往里看** | 代码已改，等工程干净窗口出图 |

**关键判据（花了好几版才想通）**：
- **正交相机没有近大远小**，沿街排列的楼在画面上会等高等宽地叠成一条条色带——这不是素材问题，是投影方式问题。
- 街景必须用**透视相机**从街道一端往里看；正交只适合俯视规划图/平面校验。
- 60° 俯角是旧 2D 贴片资产的口径；3D 街景用 30° 左右才有立面与纵深。
- 混包（AD-021 美式郊区 + AD-022 城市）会出现棕/绿/米色带；单包才统一。

## 七、当前状态（截至本文件写入）

- 目录：4,157 模块 / 3.8MB（12 城市包，48 包全量 26,074 已记录）
- 地块闭环：18/18 两次一致（diff 空）
- 街墙：两侧 fill=0.93–1.00、issues=0、无洋红
- 视觉：**仍在打磨**。透视相机改动已入码，因同仓并行会话频繁把工程编红（SiNoise / SiliconToonPostVolume / SiAtmosphereVolumeDriver），最终出图待干净窗口。
- 未提交 git（并行会话在写同仓）。

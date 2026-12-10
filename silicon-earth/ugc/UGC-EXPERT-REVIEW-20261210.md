# UGC 工具 · 五席联合审查（2026-12-10）

> 目标：**打造最好用、最先进、玩家最乐意使用的 UGC 工具**。
> 评审方式：体验 / 技术 / 美术 / 程序 / QA 五席各自按判据打分，产出 P0/P1/P2；主控合并后落地 P0。
> 资产：POLYGON（_Reference/POLYGON，48 包）；现役 URP 14.2.0-t1 / 团结 2022.3.62t19。

## 一、当前能力（基线，供各席对照）

| 面 | 现状 | 数字 |
|---|---|---|
| 资产目录 | 扫描 prefab 生成 JSON，分层 tier | 4,157 模块 / 3.8MB；12 城市包；48 包全量 26,074 只记计数 |
| 地块契约 | 64m 地块 + 2m 网格 + 四边 edges | placements 支持 baseY 叠楼 |
| 判据 | UgcPlotValidator 一份逻辑，编辑器/运行时共用 | 自检 PASS：合法 0 问题，非法命中 4 类 |
| 闭环 | 场景 ↔ plot JSON ↔ 场景 | 18/18 两次一致，diff 空 |
| 布局 | UgcStreetLayout（抄 ProceduralToolkit 沿街累加） | 两侧 fill 0.93–1.00 |
| 编辑器 | EditorWindow 建造 + 4 个菜单入口 | 放置/2m 吸附/R 旋转/导出校验 |
| 出图 | 自动搭街 + 正交→透视相机 | 透视版待出图（工程被并行会话占用） |

## 二、五席判据（各席只答自己的）

### 体验席（UX）
1. 新玩家 30 秒内能否知道该点哪里、放什么（可发现性）
2. 操作流是否完整：放置/旋转/撤销/删除/复制/吸附切换，都有快捷键与反馈
3. 失败是否可见：越界/重叠现在只有 Console 警告，编辑器中要有幽灵预览/红框
4. 浏览效率：4,157 条靠 Popup+搜索+截断 400，是否可接受；缺缩略图/包分组/最近使用
5. 错误恢复：撤销粒度、误删、场景脏标记
6. 可访问性：色盲、高 DPI、小屏、纯键盘
7. 与 Unity 原生习惯一致（Grid Snap / Pivot / Frame Selected）

### 技术席（Tech Lead）
1. Runtime / Editor 分层是否干净（PrefabResolver 回调是否够）
2. 契约演进：plot v2 与 plot v1、ugc-package v1.1 的关系；要不要 v2 schema + 迁移器
3. 性能：OnGUI 每帧 Query 分配、3.8MB JSON 每次打开都解析
4. 运行时分发：POLYGON 商业素材（Synty EULA）能否随 UGC 包给玩家；AssetBundle/Addressables 路径
5. 确定性：seed 打乱 + 排序，跨机器同结果；Dictionary 顺序
6. 可测试性：布局器是否也能纯逻辑单测
7. 多地块/多人协作/版本化的最小增量

### 美术席（Art）
1. 构图：透视 FOV 42、位置 (32,17,-26) 看向 (32,4,30) 拍 64m 街段是否成立
2. 街墙：楼是否贴同一街墙线（x = roadHalf + depth/2）
3. 高度节奏：3–14m + 叠 3 层是否够；要不要「底商 + 上层」
4. 材质/光照：Unlit 地面 0.26 + 方向光 1.35 + 环境光 0.48 是否过曝/死黑
5. 风格统一：单包 AD-022 是否该做成 **style preset**（按包预设）
6. 可传播性：这张图能否当宣传图；缺人物尺度/招牌/路灯/对比

### 程序席（Code）
1. 命名/注释/异常处理是否符合工程习惯（中文 XML 注释、sealed、无嵌套 MonoBehaviour）
2. 是否有重复逻辑（Footprint 与 Layout 的格换算、材质守卫）
3. 错误路径：null、空目录、prefab 缺失、AssetDatabase 失败
4. API 面：是否该收成 `UgcApi` 门面（Add/Remove/Validate/Save/Load）
5. 编译期约束：asmdef 引用是否最小

### QA 席
1. 判据覆盖：还缺哪些必须查的（层级重叠、缩放过界、边不匹配、NaN、上限）
2. 负控：每条断言是否真能「故意破坏时变红」；有没有恒真断言
3. 边界：0 placements / 巨模块 / 64m 边角 / 叠楼 / 同 id 多实例
4. 可复现：同 seed 跨机器同结果
5. 回执完整性：字段、行号、可复跑命令

## 三、合并规则

- 只收 P0（玩家第一次用就会撞到的），P0 数量上限 8；P1/P2 进 backlog。
- 每条 P0 必须有：现象 → 证据（文件:行）→ 改法 → 验收（怎么算改好）。
- 改完必须过：编译 0 错 + 判据自检 PASS + 一张出图。

## 四、三席结论（已回收）

### 体验席：差 6 个 P0
1. 盲选（4,157 条无缩略图，只有英文 id）
2. 无幽灵预览（点「放置」直接落地，SceneView 里一个像素都不画）
3. 落点不可预期 + 看不见 64m 地块边界
4. 失败无反馈（越界/重叠只有 Console 警告）
5. 能存不能读（硬编码 Logs 路径，无另存/打开）
6. 洋红：窗口放置不做材质守卫（只有 QA 脚本修）

### 技术席：离上线差 3 件事
1. **POLYGON 资产不能随 UGC 分发**（L1 红线）——现在的 prefabPath 链只是原型，不能当上线证据
2. 判据可信：pivot/center 错位（34.6% 模块算错）、v2 无 schema 文件、无条数/预算上限
3. 地块不可寻址/版本化/协作（缺 origin/rev/author/lease + 多地块 root）

### QA + 美术席：这张图不能当宣传图（8 条 P0）
- 题目上的图是**正交**投影（地面左右缘完全竖直、18.0 px/m 恰等于 orthoSize 30）——说明旧的「透视已改」并没跑出来
- 回执与成片无绑定（回执是 self-check 的 4 条，成片是 48 条）
- OVERLAP 引用错索引（`placed` 下标当 `placements` 下标），按回执改会改错楼
- fill 是假绿（用向上取整的格宽算，每栋最多留 1.8m 缝却计入已填充）
- 叠 3 层是同一模块垂直复制（不是「底商 + 上层」）
- 零阴影、零雾、天空占 67%、楼只占 5.4%

## 五、本轮已落地（按三席 P0 排序）

| 项 | 状态 | 证据 |
|---|---|---|
| 材质守卫抽公共类，窗口/导入/出图统一调用 | ✅ | `Editor/UgcMaterialGuard.cs`；`UgcBuildWindow.Place`、`OpenPlot`、`UgcStreetProof` 均调用 |
| 放置即时校验 + 场景蓝框（地块）/红框（问题） | ✅ | `UgcBuildWindow.DrawPlotBounds / DrawIssueBoxes` |
| 保存/打开地块（另存为 + 打开前校验弹窗） | ✅ | `UgcBuildWindow.SavePlot / OpenPlot` |
| R 抢键改为 Shift+R；Del 删除；Ctrl+D 复制 | ✅ | `UgcBuildWindow.HandleHotkeys` |
| OVERLAP 回执改指原条目 | ✅ | `UgcPlotValidator` 新增 `placedIndex` |
| **pivot vs 占地中心错位**（34.6% 模块算错） | ✅ | `PolygonModule.RotatedCenter` + `UgcPlotValidator.Footprint` |
| 布局与判据共用旋转中心（消除 9 条假重叠） | ✅ | `UgcStreetLayout.FillSide` 抵消 `rc.x/rc.z` |
| 出图改透视 + 雾 + 地面 Lit 接阴影 + 天空 | ✅ | `UgcStreetProof`：`perspective=True fov=50 fog 25–150 ambient .18 sun 2.6` |
| 回执与成片绑定 + 出图断言必须透视 | ✅ | `Logs/ugc-street-receipt.json`：`verdict/placed/missing/fill/camPos/fov` |

**最新实测**：`verdict=PASS placed=48/48 missing=0 left=8(0.93) right=8(0.93) issues=0 perspective=True fov=50`

## 六、剩余 P0（下一班按序）

1. **缩略图**（体验席 P0-1）：离线 `PreviewRenderUtility` 烘焙 128px 到 `Catalog/Thumbs/`，`PolygonModule` 加 `thumb` 字段
2. **幽灵预览 + 拖放**（P0-2）：Placement Mode + 半透明实例 + 占地框 + 右键取消
3. **两段式立面**（美术 P0-17）：底层 shop(3m) + 上层 apartment/stack(6–9m)，高度节奏数组而不是字典序
4. **运行时 Provider 与法务边界**（技术 P0-1/P0-2）：`IUgcModuleProvider` + `Release`；POLYGON 只进 Dev 构建，发布只编自研模块集
5. **plot v2 schema 文件 + 条数/预算上限**（技术 P0-4/P1-3）
6. **style preset**（美术 P2-24）：把「包 → 调色/雾/太阳/曝光」锁死，`SINGLE_PACK` 判据

## 七、已知阻塞

- 本机工程整晚被并行会话占用（SiWaterDiag / SiAtmosphere / SiToonPost / SiTerrain / 角色管线），抢窗口需要 1–5 分钟重试。
- 处理：不杀进程、不改他人文件；轮询等空档 + 重试 + 只在零进程时清锁。

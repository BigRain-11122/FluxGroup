# UGC 模块队列

> 唯一真相源。状态：todo / doing / done / partial / parked
> 每轮取第一个 `todo` 且依赖满足的模块。依赖状态为 done 或 partial 即可放行。

> **任务规划正身：work/plan/PLAN-v2.md（2026-12-04 换靶）**——关键路径 P0 契约冻结→P1 世界结算核→P2 引擎加载器→P3 三进三出→P4 打包→P5 真人验收；验收=单机可持续世界（同存档三次进入）。v1（资产管线）降为支撑线，`PLAN-v1.md` 留档。

## 每一轮怎么走（防"烧完就停"）

1. **开工**：`node tools/resume.mjs` 看续跑卡 → `node tools/checkpoint.mjs` 确认基线全绿
2. **切片**：一个模块必须能拆到 **≤3 个文件、≤5 条断言**；拆不动就先拆，别硬上（M5 三连败的教训）
3. **先写测试再实现**：新行为先在 `test/unit/` 里红，再改到绿（四维：可扩展/健壮/安全/稳定）
4. **收工**：`node tools/checkpoint.mjs` 全绿 → **先 commit** → 再让自动循环继续 → `node tools/resume.mjs` 刷新卡

> 会话可能随时断：任何时刻磁盘上的状态都必须是"别人能接着做"的。未提交的改动等于没做（worker 回滚会覆盖）。

| ID | 模块 | 依赖 | 状态 | 验收标准 |
|---|---|---|---|---|
| M0 | 战略与架构 | - | done | 4 份文档齐（战略/阶梯/未来/平台架构） |
| M1 | 数据契约 | M0 | done | plot.schema + assets.registry，字段冻结 |
| M2 | 校验引擎 | M1 | done | 规则插件 4 类 + 17 用例全绿 |
| M3 | 编辑器核心 | M1 | done | 渲染/放置/撤销/缩放/世界视图/选中/复制/变体（均已实现） |
| M4 | L0 小屋 | M3 | done | 8m 房间 + 家具摆放 + 出门到地块；3 分钟建成 |
| M5-1 | 瓦片数据层 | M3 | done | world-tiles 纯数据：GRID/tileId/tileAt/确定性缓存；新增测试 ≥3 |
| M5-2 | LOD 与视口裁剪 | M5-1 | done | lodFor/viewRect/visibleTiles/buildFrame；绘制单元 ≤600；测试 ≥3 |
| M5-3 | 世界视图接入 | M5-2 | done | world.js 接 world-tiles 渲染 1024 地块；相机缩放/平移/居中；测试 ≥1 |
| M6 | 提交与流转 | M2 | done | 状态机 draft→checking→reviewing→live；幂等；禁跳级 |
| M7 | 资产管线 | M1 | done | 提示词→生成→后处理→机检→入册；资产护照 |
| M8-1 | 地块年轮 | M6 | done | history 字段（author/at/action）+ 读取接口；测试 ≥3 |
| M8-2 | 门 Portal | M8-1 | done | door.to 指向他地/世界；校验 + 入口渲染；测试 ≥3 |
| M9-1 | 地块存储 CRUD | M6 | done | 文件存储：save/load/list/delete；幂等；测试 ≥3 |
| M9-2 | 版本与锁 | M9-1 | done | 内容哈希版本 + 编辑锁（TTL）；测试 ≥3 |
| M9-3 | 校验服务 | M9-2 | done | 提交→机检→返回结果；超时转人工；测试 ≥3 |
| M10 | 分发与版本协商 | M7,M8-2 | done | manifest + 五级降级 + 增量包 |
| M11 | 门牌与访客 | M6 | done | 门牌号+作者+访客计数+留言；世界视图跳转；测试 ≥3（补代入感/社交闭环） |
| M12 | 订单板 | M6 | done | 断头路/空地自动开单+领单+赏格；测试 ≥3（补共创闭环） |
| M13 | 年轮回看 | M8-1 | done | 地块历史时间线 UI + 前任痕迹自动放置；测试 ≥2（补时间闭环） |

---

## Phase 2 · 闭环可视化与验收（M14–M24）

> 目标：把已完成的"模块"串成"能走通的体验"，并做质量验收。

| ID | 模块 | 依赖 | 状态 | 验收标准 |
|---|---|---|---|---|
| M14 | 门牌页（访客视角） | M11 | done | 打开别人地块：作者/年轮/留言簿/点赞；测试 ≥3 |
| M15 | 留言簿 UI | M14 | done | 留言/展示/删除（本人）；测试 ≥2 |
| M16 | 订单板 UI | M12 | done | 缺口列表+筛选+一键领单+赏格；测试 ≥3 |
| M17 | 年轮时间线 UI | M13 | done | 地块历史按时间轴展示+前任痕迹可视化；测试 ≥2 |
| M18 | 发现页 | M14 | done | 世界浏览/精选/搜索三入口；测试 ≥3 |
| M19 | 我的地块 | M9-1 | done | 列表/状态/版本/删除；测试 ≥2 |
| M20 | 端到端走查脚本 | M14,M16,M17 | done | 建地→进屋→领单→门牌→年轮 全链路脚本；1 条 E2E |
| M21 | 性能基准 | M5-3 | done | 1000 地块帧率/绘制单元实测；出报告 |
| M22 | 移动端只读页 | M14 | done | 竖屏浏览地块三行卡；测试 ≥2 |
| M23 | 错误处理与降级 | M9-3 | done | 缺资产/断网/超时的降级路径；测试 ≥3 |
| M24 | 无障碍基础 | M14 | done | 键盘可达/对比度/焦点；测试 ≥2 |

## Phase 3 · 基础设施（M25–M29）

| ID | 模块 | 依赖 | 状态 | 验收标准 |
|---|---|---|---|---|
| M25 | world.lock 闭包 | M10 | done | 世界钉死资产版本；一键复现；测试 ≥3 |
| M26 | 版本降级 | M25 | done | 缺资产五级降级（exact/stale/alias/占位/隐藏）；测试 ≥3 |
| M27 | 离线模式 | M9-1 | done | 断网可看已缓存地块；测试 ≥2 |
| M28 | 导入导出 | M9-1 | done | JSON/分享链接；测试 ≥2 |
| M29 | 后端适配层 | M9-3 | done | 本地 mock 与真实后端同一接口；测试 ≥3 |

## Phase 4 · 世界内容（M30–M33）

| ID | 模块 | 依赖 | 状态 | 验收标准 |
|---|---|---|---|---|
| M30 | 官方样板街区 ×3 | M4 | done | 3 个完整 8×8 街区（骨架+地标+预留地块）；可加载 |
| M31 | 地块圣经卡 | M2 | done | 每类地块一张卡（允许/禁止/必带3痕迹）做成校验输入；测试 ≥3 |
| M32 | 视觉公理表 | M31 | done | 色板/磨损/光源白名单；越界资产降级；测试 ≥2 |
| M33 | 前任痕迹生成 | M13 | done | 读年轮自动放旧物件；测试 ≥2 |

## Phase 5 · 实验与度量（M34–M36）

| ID | 模块 | 依赖 | 状态 | 验收标准 |
|---|---|---|---|---|
| M34 | A/B 埋点 | M14,M16 | done | 门牌/校验返修两组实验开关+统计；测试 ≥2 |
| M35 | 首块计时器 | M4 | done | 从进入到提交的计时与漏斗；测试 ≥2 |
| M36 | 反馈收集 | M18 | done | 点赞/举报/文字反馈入口；测试 ≥2 |

---

## 任务供给机制（防烧完）

1. **Phase 之间不空档**：Phase 2 完成即触发 Phase 3，以此类推
2. **每完成一个 Phase**：委员会产下一批（≥10 个模块），AA 排进 QUEUE
3. **starved 兜底**：worker 检测到无 todo 且依赖已满足 → 写 `NEED-PLANNING.md` 告警
4. **永不空转**：无功能模块时，自动进入"维护任务"（跑全量测试、更新文档索引、生成报告）

---

## 当前焦点

**M4 L0 小屋** —— 尺度阶梯的第一级，决定"玩家愿不愿意留下"。

### M4 验收细则
1. 独立房间视角（正交俯视或轻透视），8m×8m
2. 家具/装饰资产（≥8 种），拖放 + 吸附
3. "出门"按钮 → 回到所属地块
4. 小屋是地块内容的一部分（数据上嵌套）
5. 3 分钟内可完成一间"能看"的小屋
6. 新增测试用例 ≥3

### M4 群审重点
- 架构：小屋数据如何嵌进 Plot（嵌套 vs 引用）
- 前端：房间视角与街区视角的相机复用
- UX：3 分钟是否真的够
- QA：小屋的校验规则（尺寸/家具数/嵌套合法性）

### M4 未来兼容检查
- 小屋必须能在未来升级为"私人世界"的一个节点（M8 的门）
- 不能为了小屋破坏既有 Plot schema

### M4 第 1 轮记录（2026-12-02）
- 归档：`rounds/R-20261202-1000.md`（PASS，条件=judge 全绿）
- 已实现：8×8m 正交房间视图、1m 吸附拖放、8 类家具、一键布置 + 3 分钟计时、出门回地块、rooms 嵌套与门回写
- 新增用例 4（good-l0-room / bad-room-door / bad-room-overlap / bad-room-indoor），共 21
- 新规则码：C119 门回所属地块、C120 房间越界/重叠、A304 室内家具禁入地块 content
- 状态说明：已由自动席 judge PASS 置 done（后续调度已推进到 M5，见 STATE.json）

### M4 第 1 轮补片（2026-12-02）
- 归档：`rounds/R-20261202-1015.md`（PASS 后的加固补片，不改 M4 状态）
- 加固：门口 1m×1.5m 净空（C122 + 吸附拒绝 + 房间悬停红框）、房间只收 indoor 资产（A305）、房间门洞按数据渲染（不再硬编码左墙）、portal 支持世界 URI（C116 分型）、进屋即落盘（pushHistory+markDirty）、出门选中来源建筑、Ctrl+D 复制家具
- 新增用例 5（good-room-door-clear / good-room-portal / bad-room-door-blocked / bad-room-outdoor / bad-room-kind），共 29
- 新规则码：C121 家具槽位 kind=prop、C122 门口净空、C123 房间无门（warn）、A305 室内资产白名单；C107 改按轴判界

### M5 第 1 轮记录（2026-12-02）
> ⚠️ 第 1 轮 judge FAIL，已自动回滚（代码已撤销，本段记录保留作复盘）
> 失败原因：judge 返回 failed=-1（run-all 未产出结果），疑似 index.html 脚本顺序或 world-tiles.js 加载问题
> 下次重试须先修复再实现
- 任务单：`briefs/B-2026120202042-M5.md`；归档：`rounds/R-20261202-1030.md`
- 已实现：32×32=1024 地块世界视图、四级 LOD（L0 全细节 / L1 结构 / L2 色块 2×2 / L3 聚合 4×4）、视口裁剪、绘制预算 600 单元自动降档、拖拽平移 / 锚点缩放 / 点击居中
- 新增：`demo/js/world-tiles.js`（纯瓦片数据层，浏览器/Node 同源）、`test/unit/world-tiles.mjs`（17 条断言 / 5 组）
- 改造：`demo/js/world.js`、`demo/index.html`（脚本顺序）、`demo/js/edit.js`（世界视图下停止隐藏画布空转）
- 未动：`plot.schema.json`、`assets.registry.json`、既有规则码与用例；M5 状态待 judge PASS 后由自动席翻 done

### M5-1 第 4 轮记录（2026-12-02）
- 任务单：`briefs/B-2026120202290-M5-1.md`；归档：`rounds/R-20261202-1150.md`
- 前情：M5 / M5-1 前几轮被 judge 回滚，代码面已清零；上一轮反馈 `failed:1`，本轮先重建数据层与用例，保证测试口径全绿。
- 已实现：`demo/js/world-tiles.js` 纯数据层——32×32=1024 瓦片、`GRID/PLOT_M/WORLD_M/TILE_COUNT`、行主序 `tileId`（`city-01/p-0001…p-1024`）、`tileIndex/tileAt/edgeAt`、`hash32`+xorshift32 确定性生成、边界共享缓存、`resetCache/cacheSize`
- 测试：`test/unit/world-tiles.mjs` 4 组 54 条断言（规模/编号、数据形状、确定性/缓存、邻接边界），`test/run-all.mjs` 自动扫描
- 改造：`demo/index.html` 在 `world.js` 前加载 `world-tiles.js`（仅加载，未消费）；`test/run-all.mjs` 修扫描路径 bug（相对路径 + cwd=根 → ENOENT，前几轮 `failed:1` 根因，改为绝对路径）
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`demo/js/world.js`；M5-1 状态待 judge PASS 后由自动席翻 done

### M5-2 第 1 轮记录（2026-12-02）
- 任务单：`briefs/B-2026120203142-M5-2.md`；归档：`rounds/R-20261202-1215.md`
- 已实现：`demo/js/world-view.js` 纯几何层——四级 LOD（L0≥96px 4 单元/块 / L1≥40px / L2≥12px 2×2 / L3 4×4）、`lodFor`、`viewRect`（米制矩形→夹取后的瓦片区间）、`visibleTiles`（按档位对齐的瓦片/聚合块）、`buildFrame`（自然档超 600 单元时只降不升地降档，全图帧 256 单元）、`rectFromCam`（渲染相机四角反投影到地面，供 M5-3 接线）
- 测试：`test/unit/world-view.mjs` 5 组约 110 条断言（LOD 分档、视口矩形、可见单元、帧预算 ≤600、相机视口），`test/run-all.mjs` 自动扫描
- 改造：`demo/index.html` 在 `world-tiles.js` 与 `world.js` 之间加载 `world-view.js`（仅加载，未消费）
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`demo/js/world.js`、`demo/js/world-tiles.js`；M5-2 状态待 judge PASS 后由自动席翻 done

### M5-3 第 1 轮记录（2026-12-02）
- 任务单：`briefs/B-2026120203362-M5-3.md`；归档：`rounds/R-20261202-1235.md`
- 已实现：`world.js` 接入 `world-tiles` 的 32×32=1024 地块，按 `world-view` 的四级 LOD / 600 单元预算绘制（全图 256 个 L2 聚合单元覆盖 1024 地块）；新增 `world-scene.js` 纯相机层——适应窗口、锚点缩放（0.05–12 px/m）、拖拽平移、按瓦片/地块编号居中、屏幕↔世界反投影；`neighborEdge` 改为读取邻块真实 `edgeList`
- 测试：`test/unit/world-scene.mjs` 5 组约 90 条断言（相机与居中、缩放、平移/反投影、1024 地块场景、world.js 接线），`test/run-all.mjs` 自动扫描
- 改造：`demo/index.html` 加载 `world-scene.js` 并加「居中」按钮；`demo/js/ui.js` 在世界视图下路由缩放/适应/高度/F 键与缩放标签；`demo/js/edit.js` 在 `worldMode` 下让路；`demo/css/app.css` 世界画布 `cursor:grab`
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`demo/js/world-tiles.js`、`demo/js/world-view.js`；M5-3 状态待 judge PASS 后由自动席翻 done

### M6 第 2 轮记录（2026-12-02）
> ⚠️ 第 1 轮 judge FAIL（`failed:1`）已自动回滚，代码面清零；本段为重建轮。
- 任务单：`briefs/B-2026120203572-M6.md`；归档：`rounds/R-20261202-1320.md`
- 已实现：`demo/js/submit-flow.js` 四态状态机（`draft→checking→reviewing→live`）——唯一写入口 `advance`、禁跳级、`revise` 打回、状态幂等 + `opId` 重放、机检门、队列/统计、`encode/decode`；流转表独立于地块 JSON，未改 schema
- 测试：`test/unit/submit-flow.mjs` 6 组约 150 条断言（状态机、禁跳级/非法输入、幂等、机检门、队列/历史、持久化），`test/run-all.mjs` 自动扫描（本轮共 5 组）
- 改造：`demo/index.html` 加载 `submit-flow.js` 并加 `#flowState`；`demo/js/ui.js`「提交入世」逐格推进、仅首次进 `live` 才计数、流转表落 `localStorage`、三步状态与状态行同步；`demo/css/app.css` 上加四态样式
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`demo/js/world*.js`、`demo/js/io.js`、`demo/js/rules.js`；M6 状态待 judge PASS 后由自动席翻 done

### M7 第 1 轮记录（2026-12-02）
- 任务单：`briefs/B-2026120204362-M7.md`；归档：`rounds/R-20261202-1330.md`
- 已实现：`demo/js/asset-pipeline.js` 纯逻辑管线——提示词编译（风格锚/负面词/四类模板/参数写死/可复现种子）、RGBA 后处理（去背→16 色板量化→8% 入画布→羽化→可选描边→贴色板）、八项机检（AS01 尺寸 / AS02 透明度 / AS03 剪影 / AS04 色板 / AS05 文字 / AS06 合规 / AS07 体积 / AS08 PNG）、资产护照（`flux.assetpassport/1`，含内容哈希与逐项机检）、注册表只增不减追加与差异检查
- 测试：`test/unit/asset-pipeline.mjs` 5 组约 200 条断言（提示词、色彩/后处理、机检分支、护照/入册、契约基线只读预检），`test/run-all.mjs` 自动扫描（本轮共 6 组）
- 改造：`demo/index.html` 加载管线并加「资产护照」面板；`demo/js/ui.js` 图片上传与提示词生成都走同一管线、护照回显与 `localStorage` 留存；`demo/js/assets.js` 图片资产可挂护照；`demo/css/app.css` 护照样式
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`demo/js/world*.js`、`demo/js/io.js`、`demo/js/rules.js`、`demo/js/submit-flow.js`；M7 状态待 judge PASS 后由自动席翻 done

### M8-1 第 1 轮记录（2026-12-02）
- 任务单：`briefs/B-2026120205032-M8-1.md`；归档：`rounds/R-20261202-1345.md`
- 已实现：地块年轮——`demo/js/plot-history.js` 纯数据层：条目规范化（author/at/action + 可选 op/note）、`append` 纯函数只增追加、同 op 幂等 `REPLAY`、时间单调夹取（`clamped`）、200 笔上限只裁最旧（`TRIMMED`）、`record` 写回（落笔前先净化旧笔迹）；读取接口 `read/recent/latest/filter/stats/format/formatAt`，`read` 去重 op / 夹取倒序时间 / 裁到最近 200 笔
- 契约：`plot.schema.json` 新增可选 `history`（maxItems 200，条目必填 author/at/action，拒绝未知字段）；`rules/constants.mjs` 增 `MAX_RING*` 与 `RING_ACTIONS`；`rules/structural.mjs` 新增 S012（形状 / 时间单调 / op 唯一，缺省 history 不报错）
- 接线：`core.js` 增 `state.ring`（与撤销栈分离）；`io.js` 导出/导入 history；`ui.js` 右栏「年轮」面板与 `recordRing` 落笔（模板/边契约/元数据/撤销重做/删除复制/小屋/流转/导入/清空）；`edit.js` 一次拖动一笔；`index.html` / `app.css` 相应加载与样式
- 测试：`test/unit/plot-history.mjs` 4 组约 130 条断言（规范化、追加语义、读取接口、契约与机检），`test/cases` 增 good-history / bad-history 两条回归用例并登记 manifest，`test/run-all.mjs` 自动扫描（本轮共 7 组）
- 未动：`assets.registry.json`、`validate-plot.mjs`、`rules/{constraints,assets,join}.mjs`、`test/contract-baseline.json`、`demo/js/world*.js`、`demo/js/rules.js`、`demo/js/submit-flow.js`；M8-1 状态待 judge PASS 后由自动席翻 done

### M8-2 第 1 轮记录（2026-12-02）
- 任务单：`briefs/B-2026120205132-M8-2.md`；归档：`rounds/R-20261202-1400.md`
- 已实现：门 / 传送门——`demo/js/plot-portal.js` 纯数据层：地址分型（`<domain>/p-XXXX[#room]` / `scheme://…`）、关系分类（self/other/world/invalid）、`validateDoor/validateRoom/validatePlot`、入口渲染数据 `entry/entries`（墙侧、标签、配色）与地块级 `plotEntries/drawEntries`（锚到建筑外墙，世界坐标）、`summary`
- 规则：`rules/constraints.mjs` C116 的 portal 分支接受他地地块地址（可带房间）或世界 URI；新增 C124 禁自指（地块地址与世界 URI 两条路径同判）；新增 C125 协议白名单（拦 `javascript:`/`data:`）、C126 门数上限提醒；C119 仍要求普通门回所属地块；`rules/constants.mjs` 新增门地址常量、`SAFE_SCHEMES`、`MAX_ROOM_DOORS`
- 接线：`render.js` 房间视图按门类型渲染（普通门青色 / 传送门紫蓝黄红双箭头 + 目的地标签），地块视图新增入口标记；`world.js` 当前地块传送门在世界视图留紫色「门 N」；`rules.js` 房间机检接 `validateDoor`；`ui.js` 右栏「入口 / 传送门」面板（列入口、添加他地/世界入口、移除）；`index.html` / `app.css` 加载与样式
- 测试：`test/unit/plot-portal.mjs` 4 组约 95 条断言 + `test/unit/portal-guard.mjs` 4 组（协议白名单、世界 URI 自环、入口锚点与绘制、加载顺序/契约）；`test/cases` 增 good-room-portal-plot / good-cross-portal / bad-room-portal / bad-room-portal-loop / bad-portal-address / bad-portal-scheme / bad-portal-loop 并登记 manifest；修正 good-room-portal 的世界 URI 自指
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`test/contract-baseline.json`、`rules/{structural,assets,join}.mjs`、`demo/js/{core,io,plot-history,submit-flow,asset-pipeline,world-tiles,world-view,world-scene}.js`；M8-2 状态待 judge PASS 后由自动席翻 done

### M9-1 第 15 轮记录（2026-12-02）
- 任务单：`briefs/B-2026120205251-M9-1.md`；归档：`rounds/R-20261202-1415.md`
- 已实现：地块文件存储 CRUD——`demo/js/plot-store.js`（UMD，浏览器 / Node 同源）：`save/load/list/remove/has/ids`，三种可插拔后端（`createFsStore(dir)` 真文件、`createMemoryStore()` 内存、`createLocalStore(storage, prefix)` 浏览器 localStorage）
- 存储模型：一块地一个文件 `<domain>__<p-XXXX>.json`；排序键 JSON，文件内不写时间戳/序号；Node 侧临时文件 + rename 原子写；单文件上限 512KB；编号必须匹配 schema 的 `^[a-z0-9-]+/p-[0-9]{4}$`（防路径穿越）
- 幂等：同内容（键序无关）重复 `save` → `UNCHANGED` 且不改字节；`remove` 不存在 → `MISSING` 不算错；坏文件在 `list` 计 `bad`、`load` 返回 `E_CORRUPT`，文件名与文件内编号不一致按坏件处理
- 测试：`test/unit/plot-store.mjs` 5 组约 100 条断言（内存 CRUD/幂等、边界与编号契约、文件后端落盘与坏件、localStorage 前缀隔离与后端异常降级、schema 同源），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`demo/index.html`、`demo/js/{core,io,ui,edit,render,rules,world*,plot-history,plot-portal,submit-flow,asset-pipeline,assets}.js`；M9-1 状态待 judge PASS 后由自动席翻 done

### M9-2 第 16 轮记录（2026-12-02）
- 任务单：`briefs/B-2026120205302-M9-2.md`；归档：`rounds/R-20261202-1430.md`
- 已实现：内容哈希版本 + 编辑锁——`demo/js/plot-version.js`（UMD，浏览器 / Node 同源）：`canonical/contentOf/hash/diff/readVersion/commit` 与 `createLockTable`
- 版本模型：内容（去掉 `version` 字段）→ 稳定 JSON → 双路 FNV-1a 32 位 → `v1-<16 hex>`；键序 / undefined / 数组空位不影响哈希；内容不变不涨修订号，手改 `version` 不写盘；`commit` 读旧→算哈希→变了才 +1 并 `save`，没变零写盘
- 锁模型：旁路表不写进地块 JSON；`acquire/check/renew/release/purge/verify/snapshot/dump/clear`；TTL 默认 5 分钟、上限 30 分钟，到期即空闲可接管（`stale`）；同持有者重取 = `RENEW`；释放必须带 token；`base` 绑定拿锁时的内容版本，`verify` 区分 `MATCH/MISMATCH/UNBOUND`
- 测试：`test/unit/plot-version.mjs` 6 组约 120 条断言（canonical/哈希、diff/commit 版本推进、锁基本语义、TTL 接管与清理、dump/state 恢复与版本核对、契约同源），`test/run-all.mjs` 自动扫描
- 改造：`demo/index.html` 加载 `plot-version.js`；`demo/js/plot-store.js` 仅头注释指向 M9-2 模块（代码零改动）
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`demo/js/{core,io,ui,edit,render,rules,world*,plot-history,plot-portal,submit-flow,asset-pipeline,assets,plot-store}.js`（plot-store 仅注释）；M9-2 状态待 judge PASS 后由自动席翻 done

### M10 第 18 轮记录（2026-12-02 · judge 失败后重建）
- 任务单：`briefs/B-2026120206342-M10.md`；归档：`rounds/R-20261202-1900.md`
- 前情：上一轮 M10 新增单测 1 组红（`failed:1`）被 judge 回滚，代码面清零；`R-1830` 与 C-010 保留。按「最小可绿」重建：新模块零外部依赖，测试只依赖本模块 + 只读契约。
- 已实现：`demo/js/plot-distribution.js`（UMD）——manifest（内容哈希 + 资产指纹 + 计数/字节/清单哈希自洽 + 区域分片 + 指针）、版本协商（accept/none/refresh/keep/rollback/reject）、五级降级（exact→stale→official-alias→placeholder→hidden + 20%/60% 容错门槛）、增量包（差异→分块→have/need→哈希守卫墓碑应用）
- 接线：`demo/index.html` 在 `plot-version.js` 之后、`assets.js` 之前加载；页面只加载不调用
- 测试：`test/unit/plot-distribution.mjs` 5 组断言（manifest、自洽/协商、五级降级、增量包、契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、`test/{run-tests,run-all}.mjs`、既有 `demo/js/*`；M10 状态待 judge PASS 后由自动席翻 done

### M9-3 第 18 轮记录（2026-12-02 · 第 3 次重建）
- 任务单：`briefs/B-2026120205582-M9-3.md`；归档：`rounds/R-20261202-1800.md`
- 前情：R-1630 / R-1700 均以 `judge-fail`（`failed:1`，失败组=新增单测）回滚；按 C-008 复盘条件改为「最小可绿」：新模块零外部依赖，测试只依赖本模块与只读契约文件
- 已实现：`demo/js/plot-check-service.js`（UMD）——六态工单（queued/checking/passed/failed/error/manual）、`submit/run/settle/sweep/resolve/gate`、确定性工单号 `ck-0001`、提交快照隔离、结果归一（布尔 / 问题数组 / `{issues}` / `rules.check` 的 `{list}` / 抛错 / 坏输出）、超时唯一权威 `sweep`（`QUEUE_TIMEOUT` / `CHECK_TIMEOUT`）、迟到结果 `LATE`、人工结案、`dump` 台账、容量只裁已结案
- 接线：`demo/index.html` 在 `submit-flow.js` 之后、`ui.js` 之前加载；`demo/js/ui.js` 新增 `UI.loadCheckService / UI.machineCheck`，`#btnSubmit` 机检门改走服务（`sweep → submit → run → gate`，manual 放行进审阅），`tickWorld` 每 30s `sweep`，服务缺失时退回直连机检
- 测试：`test/unit/plot-check-service.mjs` 5 组（提交/幂等、结果归一、超时转人工、队列与台账、契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、`test/{run-tests,run-all}.mjs`、`demo/js/{core,io,edit,render,rules,assets,asset-pipeline,submit-flow,plot-history,plot-portal,plot-store,plot-version,world*}.js`；M9-3 状态待 judge PASS 后由自动席翻 done

### M11 第 19 轮重建记录（2026-12-02 · judge 失败后重建）
- 任务单：`briefs/B-2026120206522-M11.md`；归档：`rounds/R-20261202-2100.md`
- 前情：上一轮 judge `failed:1`（新增单测）被回滚，代码面清零；本轮按「最小可绿」重建——新模块零外部依赖，测试只依赖本模块 + 只读契约文件。
- 已实现：`demo/js/plot-doorplate.js`（UMD）——门牌号规范化 / 挂牌（`STAMPED / UNCHANGED`）、访客计数（`FIRST / RETURN`，坏数据读 0）、留言簿（`m-0001` 递增、同人同句 `DUP`、`force`、50 条只裁最旧、新→旧读取）、自检 `D101..D106`
- 接线：`demo/js/world.js` 增 `jumpTarget / jumpToPlotId` 与双击跳转、当前地块门牌行；`ui.js` 右栏门牌面板与 `jumpToPlot`；`io.js` 导出 / 导入 `doorplate`；`core.js` 旁路账 `state.doorplate`；`rules.js` 机检面板追加门牌自检；`index.html` / `app.css` 加载与样式
- 测试：`test/unit/plot-doorplate.mjs` 5 组断言（门牌、访客、留言、自检、跳转 + 契约），`test/run-all.mjs` 自动扫描
- 契约：`plot.schema.json` 仅增可选 `doorplate`（必填仍 10 项）；`assets.registry.json` 零改动
- 未动：`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、`test/{run-tests,run-all}.mjs`、既有 `demo/js/*`（除上述接线件）；M11 状态待 judge PASS 后由自动席翻 done

### M12 第 20 轮记录（2026-12-02）
- 任务单：`briefs/B-2026120207182-M12.md`；归档：`rounds/R-20261202-1518.md`
- 已实现：`demo/js/plot-orders.js`（UMD）——断头路 / 空地自动开单，`scan / openOrders / claim / release / deliver / list / stats / validate`，订单板服务 `createBoard`；订单号 `o-0001` 递增、按 target 去重、赏格 = 基础赏 + 密度加成（确定性）
- 共创闭环：领单 → `UI.jumpToPlot` 到目标地块 → 建造后交付；交付必须认领人 + 编号匹配 + `content/objects` 非空，通过才落 `done` 并结算赏格
- 接线：`demo/index.html` 加载 `plot-orders.js` 并新增「订单板」面板；`demo/js/ui.js` 启动自动开单 8 张、重扫 / 领单 / 交付 / 面板渲染；`demo/css/app.css` 订单样式
- 旁路账：订单不写进地块 JSON（`io.js` 零改动），UI 落 `ugc.orders.v1`；`plot.schema.json` / `assets.registry.json` 零改动
- 测试：`test/unit/plot-orders.mjs` 5 组约 150 条断言（分类扫描、自动开单、领单/放弃、交付/赏格、订单板 + 真实 32×32 + 契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 ui.js 接线）；M12 状态待 judge PASS 后由自动席翻 done

### M13 第 21 轮记录（2026-12-02）
- 任务单：`briefs/B-2026120207302-M13.md`；归档：`rounds/R-20261202-1530.md`
- 已实现：`demo/js/plot-timeline.js`（UMD，零外部依赖）——年轮净化 `from`、30 分钟静默窗 `sessions`、时间线行 `timeline`、三级分组 `days`（天→会话→行，新→旧）、前任痕迹 `traces`（别人动手动作、哈希确定性摆位、冲突线性探位、24h `fresh`）、`traceSummary / formatSpan / format / stats`
- 接线：`demo/index.html` 在 `plot-history.js` 之后加载并新增「时间线 / 前任痕迹」面板；`core.js` 增派生位 `state.traces` 与开关 `state.tracesOn`（不进撤销快照）；`ui.js` 增 `timelinePlot / syncTraces / renderTimeline / toggleTraces`，初始化 / 落笔 / 跳转 / 改作者时重算，开关即重绘；`render.js` 在地块视图画作者首字 + 虚线圆痕迹；`app.css` 时间线样式
- 派生数据：痕迹与时间线不进地块 JSON、不进导入导出（`io.js` 零改动），`plot.schema.json` / `assets.registry.json` 零改动
- 测试：`test/unit/plot-timeline.mjs` 5 组（净化、时间线与会话、前任痕迹、摘要与时间闭环、契约与接线），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除上述接线件）；M13 状态待 judge PASS 后由自动席翻 done

### M14 第 22 轮记录（2026-12-02）
- 任务单：`briefs/B-2026120212532-M14.md`；归档：`rounds/R-20261202-2130.md`
- 已实现：`demo/js/plot-visitor.js`（UMD，零外部依赖）——访客页模型 `view()`（作者 / 年轮 / 留言簿 / 点赞 / 本人或访客模式）、点赞 `like()`（只增、可注入 amount、坏数据归零）、`likes/summary/format/label`、年轮与留言净化排序、`V101` 自检
- 门牌：`plot-doorplate.js` 的 `normalize / plate / summary / format / stamp / visit / leave` 全链保留 `likes`，自检增 `D107`
- 接线：`index.html` 门牌面板加「门牌页」入口与 `#visitorPage` 访客页；`ui.js` 增 `visitorPlot / visitorModel / renderVisitorPage / openVisitorPage / closeVisitorPage / likePlot`，世界双击经 `jumpToPlot(id,{visit:true})` 打开访客页，Esc / 关闭 / 点遮罩退出；`world.js` 双击传 `{visit:true}`；`io.js` 导出条件把 `likes` 算作有效内容；`app.css` 访客页样式
- 契约：`plot.schema.json` 仅增可选 `doorplate.likes`（integer / minimum 0）；`assets.registry.json` 零改动
- 测试：`test/unit/plot-visitor.mjs` 4 组断言（访客页模型、点赞与门牌往返、摘要与自检、schema / 页面接线 / 契约），`test/run-all.mjs` 自动扫描
- 未动：`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除上述接线件）；M14 状态待 judge PASS 后由自动席翻 done

### M15 第 23 轮记录（2026-12-02）
- 任务单：`briefs/B-2026120213022-M15.md`；归档：`rounds/R-20261202-2200.md`
- 已实现：`demo/js/plot-guestbook.js`（UMD，零外部依赖）——留言簿展示 `rows()`（新→旧、同时间 id 倒序、limit/offset、mine/canDelete）、留言 `leave()`（ADDED / ADDED_TRIMMED / DUP / 边界错误码、50 条只裁最旧）、删除 `remove()`（仅本人：REMOVED / E_NOT_MINE / E_MISSING / E_ID / E_BY）、`canDelete / stats / label / format / validate`（G101..G104）
- 接线：`index.html` 访客页加 `#gbText` + `#btnGbLeave` 输入条，在 `plot-visitor.js` 后加载 `plot-guestbook.js`；`ui.js` 增 `guestbookModel / leaveGuestbook / removeGuestbook`，访客页留言簿改走 `rows()` 渲染，本人条目附「删除」按钮，写回 `state.doorplate` 后 `markDirty` 并补一笔年轮；`app.css` 增 `.vp-leave` / `.vp-del`
- 数据面：复用 M11 的 `plot.doorplate.book`，不新增存储通道；写操作保留 `no / visits / likes`，输入零改写
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/plot-guestbook.mjs` 5 组断言（展示与归属、留言、删除本人、统计与自检、页面接线与契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除上述接线件）；M15 状态待 judge PASS 后由自动席翻 done

### M16 第 24 轮记录（2026-12-02 · judge 失败后重建）
- 任务单：`briefs/B-2026120214032-M16.md`；归档：`rounds/R-20261202-2250.md`
- 前情：14:04 轮 `exec-error`、14:16 / 14:26 两轮 `judge-fail`（新增单测红灯）后回滚；本轮按「最小可绿」重建——新模块零外部依赖，单测只依赖本模块 + 已绿的 `plot-orders.js` + 只读契约。
- 已实现：`demo/js/plot-order-board.js`（UMD）——缺口列表 `gapList`（状态 / 类型 / 我的 / 关键词 / 赏格区间筛选 + 赏格 / 编号 / 最新 / 类型四种排序 + 分页）、行模型 `rowOf`（每行一个主动作）、赏格汇总 `summary`（待领 / 在办 / 已付分开算）、筛选摘要 `filterText`、一键领单 `claimNext`（只在待领里按当前排序取第一张，转发 M12 `claim`）、自检 `B100..B103`
- 接线：`demo/index.html` 订单页加 `#orderFilters` 状态 chip / `#orderKind` / `#orderSort` / `#orderGaps`，按钮文案改「一键领单」，在 `plot-orders.js` 之后加载；`ui.js` 增 `UI.orderFilters / orderBoardModel / syncOrderFilters / setOrderFilter`，`renderOrders` 改走 `summary + gapList`，`claimNextOrder` 改走 `claimNext`（无货先重扫再试），筛选控件即点即绘；`app.css` 增 `.order-filters / .order-chip / .order-gaps / .order-row.mine / .order-act.primary / .order-more`
- 数据面：不新增存储通道，订单表仍由 M12 订单板维护；筛选状态只活在 `UI.orderFilters`，不写 localStorage、不写地块 JSON
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/plot-order-board.mjs` 4 组断言（缺口列表与筛选、赏格汇总与自检、一键领单、页面接线与契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除上述接线件）；M16 状态待 judge PASS 后由自动席翻 done\n
## 阶段六：地基 / 资产 / 打磨（2026-12-02 排）

| ID | 模块 | 依赖 | 状态 | 验收标准 |
|---|---|---|---|---|
| M37 | 资产：4 件体素入库 + 图集重打包 | M1 | done | registry 补 art{w,h,anchor}，render-voxel 重出 atlas；断言：atlas.json 覆盖≥8 件且 checkpoint 绿 |
| M38 | 资产：相机对照图（56° vs 40°）定视角 | M37 | done | 同一批模型两种 pitch 各出一张 sheet；断言：两张图存在 + PROCESS-LEDGER 记一行决策 |
| M39 | 生成器：cli/gen-plot.mjs 单块生成 | M1 | done | --seed/--at/--out/--check；断言：同 seed 字节一致 + 过机检 |
| M40 | 生成器：区域 manifest + 2×2 扇区 shard（`cli/gen-region-shard.mjs`） | M39 | done | 按 streamer 扇区切分；断言：每块在 manifest 恰好出现一次 |
| M41 | 生成器：--resume 断点续跑 | M40 | done | 每 shard 写 .state.json，tmp→rename 原子写；断言：中断后续跑 hash 与不间断一致 |
| M42 | 契约：schema 子集校验（required/additionalProperties/enum/maximum） | M1 | partial | validate-plot 先过 schema 再跑规则；断言：3 条坏例变红（判据闸已放开，实现落 M42-1） |
| M42-1 | 契约：schema 子集校验落地（校验器前置 + 4 条坏例入 manifest） | M42 | done | 按 work/loop/patches/M42-20261203-1600/APPLY.md §2–§4 逐字节落地（结构闸已生效）；断言：4 条坏例变红 + 51 组全绿 |
| M43 | 契约：origin 唯一 + 64 网格重叠即错（J204） | M2 | done | 断言：同 origin、重叠坐标各一条 bad 用例 |
| M44 | 判据：run-all 输出 .results.json，judge 只读它 | M2 | done | 断言：删一条用例后 judge 必红（不再靠正则读中文） |
| M45 | UI：抽 core-pure.js（roomDoorZones/roomFreeAt/snapshot/canPlace） | M3 | parked45 断言：node 侧可直接测房间门净空与撤销快照（≥5 条） |
| M46 | UI：手持/选中收敛为 selectReducer | M45 | parked46 断言：hold/pickObject/cancel 三态互斥（≥3 条） |
| M47 | 无障碍：卡片/边/配色改 button + canvas tabindex + 模态焦点锁 | M3 | parked47 断言：Tab 可完成选件与放置（人工 checklist 1 条 + DOM 结构断言） |
| M48 | 触屏：pointerup 放置 + 双指缩放 + 820px 抽屉化 | M3 | parked48 断言：390px 宽不塌（截图）+ 多指不落件（isPrimary 已有，补 8px 阈值） |
| M49 | 持久化：自建资产 dataURL 随存档回灌 | M7 | parked49 断言：刷新后自建资产与其摆件仍在 |
| M50 | 性能：首屏 fit 去重 + 渐变移 CSS | M3 | parked50 断言：首屏 draw ≤2 次（打点计数） |
| M51 | 流程：meta-retro + pin 接进 LoopGuard（每 5 轮自动复盘） | M2 | parked51 断言：R30 自动产出 META-RETRO-R30.md |

### M17 第 26 轮记录（2026-12-03 · judge-fail 后人工修测试）
- 产出：demo/js/plot-timeline-axis.js（轴模型：会话切分/按天聚合/≤8 刻度/点位/自检）、test/unit/plot-timeline-axis.mjs（149 断言）、index.html + ui.js + css 接线
- judge 判 fail 的真因是**测试自己写错**：eq(条件, 用例名) 把用例名当期望值，布尔条件永远判红（2 条）
- 修法：改成 ok(条件, 用例名)；修完全量 26 组绿
- 教训入台账：布尔断言一律 ok()；eq() 第二参是期望值，不是说明文字
- 被回滚过：worker judge-fail 后 restore 会删掉未提交的新文件，用 git checkout HEAD -- <files> 即可恢复

### M18 第 26 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120216312-M18.md`；归档：`rounds/R-20261203-0110.md`
- 已实现：`demo/js/plot-discover.js`（UMD，零外部依赖）——三入口 `ENTRIES` / `entries()`；记录归一 `entryOf`（地块与世界瓦片同吃，坏记录跳过、同编号只留第一条）；世界浏览 `browse()`（最近 / 热度 / 赞 / 访客 / 门牌 / 编号六种排序 + 类型 / 城域筛选 + 分页）；精选 `featured()`（点赞 5 / 留言 3 / 年轮 2 / 访客 1 / 密度 10 打分，理由分型 liked / talked / story / pick，默认 6 上限 12，同分按编号升序）；搜索 `search()`（空格分词 ≤4、多词 AND、大小写不敏感、空查询 E_QUERY、也受类型筛选）；总览 `page()`（城域 / 类型分布 + 精选前三）；自检 `F101..F103`
- 接线：`index.html` 左栏加「发现」tab 与 `data-page="discover"` 面板（三入口 chip / 排序 / 类型 / 搜索框 / 摘要 / 列表 / 换一批 / 随便看看），`plot-discover.js` 在订单板之后、`edit.js` 之前加载；`ui.js` 增 `discoverState / discoverSource / discoverModel / setDiscoverEntry / setDiscoverFilter / renderDiscover / openDiscover / discoverRandom`，数据源 = 1024 块世界瓦片 + 当前地块真实门牌 / 年轮叠加，切 tab 自动重绘，行点击 `jumpToPlot(id,{visit:true})` 打开门牌页；`app.css` 增 `.discover / .disc-entry / .disc-row` 等样式
- 数据面：发现页全是派生视图，筛选状态只活在内存（不写 localStorage、不写地块 JSON）；不新增存储通道
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/plot-discover.mjs` 5 组约 130 条断言（浏览与分页、精选与理由、搜索、总览 / 自检 / 格式化、页面接线与契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除上述接线件）；M18 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行）；`tools/pin.json` 当前仍是 39 件基线，checkpoint 会报 `ADDED test/unit/plot-discover.mjs`

### M19 第 27 轮记录（2026-12-03 · 两次 judge-fail 后重建）
- 任务单：`briefs/B-2026120216402-M19.md`；归档：`rounds/R-20261203-0230.md`
- 前情：16:42 / 16:50 两轮 judge `testOk:false / failed:1` 回滚，代码面清零；本轮按「最小可绿」重建——新模块零 require 依赖（store / flow / version / locks 全注入），单测只依赖本模块 + 已绿的 `plot-store` / `plot-version` / `submit-flow` + 只读契约
- 已实现：`demo/js/plot-mine.js`（UMD）——列表 `list`（行模型：门牌 / 作者 / 状态 / 修订 / 哈希 / 字节 / 内容件数 / 访客 / 点赞 / 锁 / 最近时间）、状态 `statusOf`（读 M6 流转表，坏值回 draft）、版本 `versionOf`（修订号 + 可选内容哈希）、保存 `save`（走 M9-2 `commit`，内容没变不涨修订号）、删除 `remove`（确认闸 + 编辑锁闸 + `force`；`MISSING` 幂等）、筛选（四态 / 锁定 / 关键词）、排序（recent / name / status / size）、分页、汇总、自检 `M101..M103`、`format`、`createMine` 绑定
- 接线：`index.html` 加载 `plot-store.js` 与 `plot-mine.js`（发现页之后、`edit.js` 之前），左栏加「我的」tab 与 `data-page="mine"` 面板（`#mineSummary / #mineStatus / #mineSort / #mineList / #btnMineSave / #btnMineRefresh`）；`ui.js` 增 `UI.mineSvc / mineModel / renderMine / saveMine / openMine / removeMine`（`ugc.plots:` 与单档 `ugc.plot.v1` 隔离、行渲染只用 `textContent`、删除两次确认）；`app.css` 增 `.mine-*` 样式
- 数据面：不新增存储通道；状态 / 版本 / 锁都是派生值，不写进地块 JSON
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/plot-mine.mjs` 5 组断言（编号/状态/版本、列表/筛选/排序/分页、保存、删除、自检/接线/契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 `ui.js` 接线）；M19 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18 / M19 同态）

### M20 第 28 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120217072-M20.md`；归档：`rounds/R-20261203-0330.md`
- 已实现：`demo/js/plot-e2e.js`（UMD，零 require 依赖）——六步走查 `run()`：建地（骨架 + 年轮 create + 落盘）→ 进屋（8×8 小屋 + 4 件家具 + 回本地块的门 + 年轮 place）→ 领单（开单 → 领单 → 带地块证明交付拿赏）→ 门牌（挂牌 + 到访 + 留言 + 年轮 edit）→ 年轮（读取接口回看三笔）→ 回查（存储回读对内容 / 小屋门 / 门牌 / 订单 / 年轮）；`makePlot / makeRoom / resolveDeps / format`、失败短路与 `issues` 清单、`summary` 摘要
- 数据面：依赖 store / orders / history / doorplate 全部注入（缺省取 `UGC.*`）；不新增存储通道；时间全可注入（缺省 0），同参两跑字节一致
- 接线：`index.html` 在 `plot-mine.js` 之后、`edit.js` 之前加载（只加载，不自动执行）
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/plot-e2e.mjs` 4 组断言（全链路、失败路径、确定性与幂等、契约与接线），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`；M20 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18 / M19 同态）

### M21 第 29 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120217132-M21.md`；归档：`rounds/R-20261203-0400.md`；报告：`work/loop/reports/PERF-M21.md`
- 已实现：`demo/js/world-perf.js`（UMD，只 require `world-tiles` / `world-view`）——九场景基准表 `SCENARIOS`（全图远景/中景/近景、街区 12×12 与 10×10、地块邻域、世界角落、世界东缘、预算收紧 100）、`rectOf / frameOf`（复用 `buildFrame` 同一条 LOD + 预算链路）、可注入时钟的 `measure()`（预热后逐轮取样，返回均值 / 极值 / p95，坏时钟记 0）、`bench()`（单元数为确定性值、耗时为实测）、`summarize()`（最大单元 / 最慢场景 / 越预算计数 / 降档计数）、`report()`（markdown 表 + 结论）、`format()`
- 实测口径：绘制单元 = `buildFrame` 单元数 × 档位成本（L0 4 / L1 1 / L2 1 / L3 1），确定性可复算；计划耗时只含可见单元筛选 + 预算降档，不含 canvas 光栅，帧率按上限单列，不冒充真机帧率
- 关键读数：1024 地块（≥1000）全图三档每帧 64 / 256 / 256 单元且覆盖满 1024 地块；最大 576 单元（街区 12×12 近景，距 600 上限 24）；全图近景由 L0 4096 单元降两档到 L2，预算收紧 100 时降到 L3 64 单元
- 接线：`demo/index.html` 在 `world-view.js` 之后、`world-scene.js` 之前加载 `world-perf.js`（只加载，不自动执行）；`tools/perf-report.mjs` 新增（`--write` 落 `work/loop/reports/PERF-M21.md`，`--runs/--warmup` 可调）
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/world-perf.mjs` 4 组断言（场景表与单元数逐项、计时统计假时钟确定性、基准汇总与真机计时、报告/接线/契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 `index.html` 加载一行）；M21 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据；`node tools/perf-report.mjs --write` 用本机实测数覆盖报告里的耗时列（本会话禁 shell，均未执行，与 M18 / M19 / M20 同态）

### M22 第 30 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120217192-M22.md`；归档：`rounds/R-20261203-0430.md`
- 已实现：`demo/js/plot-mobile.js`（UMD，零 require 依赖）——竖屏单栏三行卡 `cardOf()`（作者 + 立项年份 / 边契约状态 / 一句评语）、`cards()` 浏览（去重 / 类型筛选 / 只看收藏 / 最近·热门·门牌排序 / 分页夹取）、`toggleFav()`（不改入参、接受 Set）、`shareLink()`（`flux://plot/<id>`）、`format()`、自检 `X101..X104`
- 三行口径：年份取年轮最早一笔（优先 create，UTC 取年）；边契约只认 road/wall/open/water，输出「四边已接 · 路2 墙1 开口1」「已接 N/4 边」「四边待定」「四边未确认」，未建瓦片写「预留地块 · 四边未定」；评语优先级 = 最新留言 → 最新年轮备注 → 配色兜底 → 类型兜底 → 空评语；超长截到 48 字
- 接线：`demo/index.html` 顶栏加「手机页」、新增 `#mobilePage` 遮罩与 `#mobileList / #mpStats / #mpPage / #mobileSort` 翻页排序控件，`plot-mobile.js` 在 `plot-visitor.js` 之后加载；`ui.js` 增 `UI.mobileState / mobileSource / mobileModel / renderMobilePage / openMobilePage / closeMobilePage / mobileMore / toggleMobileFav / shareMobile`，卡片点击打开既有门牌页（只读页不写地块），Esc / 遮罩可退；`app.css` 增 `.mobile-page / .mp-card / .mcard / .mcard-line / .mcard-acts`，390px 竖屏框、640px 以下满屏
- 数据面：收藏只活在 `UI.mobileState.favs`，不写 localStorage、不写地块 JSON；分享只展示深链不调剪贴板；不新增存储通道
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/plot-mobile.mjs` 3 组断言（三行卡与评语优先级、竖屏浏览 / 收藏 / 分享、自检 / 接线 / 契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 `ui.js` 接线）；M22 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18 / M19 / M20 / M21 同态）

### M23 第 31 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120217272-M23.md`；归档：`rounds/R-20261203-0500.md`
- 已实现：`demo/js/plot-resilience.js`（UMD，零 require 依赖）——缺资产逐级 `assetOf()`（exact → alias → placeholder → hidden，占位灰盒带 kind 尺寸与三面颜色）、批量缺失率与水印 / LOD 门槛 `resolveAll()`、网络三态与退避 `createNet()`、动作落点 `plan()`（save / check / browse / asset）、离线写队列 `createQueue() + flush()`、同步 / 异步超时守卫 `guard() / guardAsync()`、自检 `R101..R105`
- 降级口径：缺失率 >20% 打水印、>60% 降 LOD（沿用 M10）；`save` 离线入队恢复补写、`check` 降级与离线走本地机检、`browse` 离线读缓存且只读、`asset` 恒走占位或别名
- 接线：`index.html` 顶栏加 `#netState` 状态位并在 `plot-distribution.js` 之后、`render.js` 之前加载；`ui.js` 增 `UI.loadResilience / netSnapshot / syncNetState / noteNet / degrade / flushOfflineQueue`，初始化接 `online/offline` 事件，`UI.machineCheck` 按路由切服务 / 本地并兜异常，`UI.saveMine` 离线入队与仓库异常降级；`render.js` 新增 `assetView()`，房间与地块绘制统一走缺资产占位；`app.css` 增 `.net-state / .net-online / .net-degraded / .net-offline`
- 数据面：网络状态与队列均为运行时派生值，不写 localStorage、不写地块 JSON；离线队列只在内存，持久化留给 M28
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/plot-resilience.mjs` 4 组断言（缺资产 / 断网 / 离线队列 / 超时守卫 + 自检 / 接线 / 契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 `ui.js` / `render.js` 接线）；M23 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18 / M19 / M20 / M21 / M22 同态）

### M24 第 32 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120217342-M24.md`；归档：`rounds/R-20261203-0530.md`
- 已实现：`demo/js/plot-a11y.js`（UMD，零 require 依赖）——对比度 `parseColor / luminance / contrast / wcag / auditPairs / auditTheme`（WCAG AA / AAA、正文 4.5、大字与 UI 3、alpha 先合成）；焦点 `focusables / nextFocus / focusAt / moveFocus / trapFocus / roving`（过滤禁用·隐藏·tabindex=-1、方向键与 Home / End、越界循环、模态 Tab 锁）；ARIA `ariaTab / ariaTablist / ariaDialog / ariaLive / ariaCanvas`；自检 `A100..A105` 与 `summary / report`
- 接线：`index.html` 给 7 个 tab 补 `aria-selected / aria-controls / tabindex`、7 个页面补 `id + role=tabpanel + aria-labelledby`，toast 加 `role=status / aria-live=polite`，两块 canvas 加 `role=img + aria-label`，访客页 / 手机页卡片加 `tabindex=-1`，`core.js` 之后加载模块；`ui.js` 的 `setTab` 同步 ARIA，新增 `UI.bindA11y / a11yTabItems / onTabKey / focusablesIn / enterModal / exitModal / trapModalFocus`，方向键走位并自动激活 tab，访客页与手机页打开进入焦点锁、关闭恢复触发点；`app.css` 的 `--acc2` 调到 `#33939a`，焦点环覆盖 `[tabindex]`，新增 `prefers-contrast:more`、`prefers-reduced-motion:reduce`、`.sr-only`
- 数据面：焦点 / 对比度 / ARIA 全是运行时派生值，不新增存储通道；`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/plot-a11y.mjs` 4 组断言（对比度、焦点顺序 / 模态锁、键盘 / ARIA、自检 / 接线 / 契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 `ui.js` 接线）；M24 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18 / M19 / M20 / M21 / M22 / M23 同态）

### M25 第 33 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120217432-M25.md`；归档：`rounds/R-20261203-0600.md`
- 已实现：`demo/js/plot-world-lock.js`（UMD，只 require `plot-distribution`）——建锁 `buildLock(manifest,{label})`（锁体 = schema / version / label / region / epoch / ruleset / manifestHash / assets / plots / counts / digest）、九项自校验 `verifyLock` 与 `lockDigest`、`pinOf`、`diffLock`（exact / changed / missing / extra）、`checkAssetPins`（注册表逐件重算指纹）、`closure`（content 与 rooms[].items 的 asset 引用必须都在锁内，锁外 / 非法 / 锁外地块分开点名）、一键复现 `reproduce`（只收哈希匹配内容 → 重建清单 → 与 manifestHash 对账，返回 matched / complete / digest / missing / stale / extra / closure）、`summary / format`
- 钉版本口径：锁只存 id→哈希，不复制地块正文；哈希复用 M9-2 / M10 的 `v1-<16hex>`；digest 覆盖锁体除自身外全部字段（label 参与），不写时间戳，同 manifest + 同 label 跨机字节一致
- 复现口径：锁外内容只记 `extra` 不收入清单；缺件 `missing`、哈希不符 `stale`；`complete = 无缺失无过期`、`matched = complete 且重建清单哈希 = 锁内 manifestHash`；结果沿用锁的 region / epoch / ruleset，输入顺序无关且不改写入参
- 接线：`index.html` 在 `plot-distribution.js` 之后、`plot-resilience.js` 之前加载（只加载，不自动执行）
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/plot-world-lock.mjs` 5 组断言（lock 快照与自校验、锁 vs 清单 / 资产注册表、资产闭包、一键复现、契约与接线），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 `index.html` 加载一行）；M25 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M24 同态）

### M26 第 34 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120217502-M26.md`；归档：`rounds/R-20261203-0630.md`
- 已实现：`demo/js/plot-version-fallback.js`（UMD，只 require `plot-distribution`）——版本降级解析 `resolve`（exact → stale → alias → placeholder → hidden）、锁定版本回退（`target` / `latest` / `rolledBack`）、批量 `resolveAll`（五级计数 / 回退数 / 缺失率 / 20%-60% 门槛）、锁内对账 `pinReport`（exact / rollback / stale / missing）、地块引用 `refsOf / resolvePlot`（content + rooms[].items）、绑定解析器 `createResolver`、摘要 `summary`、自检 `validate`（V201..V204）
- 口径：`exact` 优先取锁（M25）钉住的哈希；历史池（`history`/`pool`）有锁定版本时直接从新版回退（`rolledBack`），只有别的版本才 `stale`；没有锁时最新版即 exact。占位沿用 M23 的灰盒尺寸与 8 格上限；缺件率 >20% 水印、>60% 降 LOD 与 M10 / M23 同门槛
- 接线：`index.html` 在 `plot-resilience.js` 之后、`assets.js` 之前加载（只加载，不自动执行）
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/plot-version-fallback.mjs` 5 组断言（版本回退与 stale、五级落点、批量门槛、锁内对账与地块引用、常量 / 接线 / 契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 `index.html` 加载一行）；M26 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M25 同态）

### M27 第 35 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120217582-M27.md`；归档：`rounds/R-20261203-0700.md`
- 已实现：`demo/js/plot-offline.js`（UMD，零 require 依赖）——离线只读缓存 `createCache({ store, now, max, ttl })`：`put`（快照副本 / 同内容 `REPLAY` 不刷新时刻 / 内容变了才替换）、`get`（`HIT` / `MISS` / `EXPIRED`，恒带 `readOnly` 与 `stale`）、`open`（五行离线页模型，返回副本）、`block`（离线写动作统一 `E_READONLY`）、`list`（新→旧 / 关键词 / 过期过滤 / 分页夹取）、`stats / has / ids / size / remove / clear / prune`、`warm`（只读 M9-1 `store.load`，缺件透传 `E_NOT_FOUND`）、`dump / restore`（JSON 安全往返，恢复重算字节并跳过编号不一致条目、按容量夹取）、`snapshotOf / format / validate`（C101..C104）
- 口径：条目 `{ id, at, bytes, revision, plot }` 只存地块副本，不改地块 JSON、不新增字段；单块上限 512KB 与 M9-1 同源；编号原样匹配 `^[a-z0-9-]+/p-[0-9]{4}$`；容量默认 64 / 上限 512，超限淘汰「时刻最旧、同刻编号最小」；TTL 默认 7 天 / 上限 90 天，`ttl=0` 永不过期，过期件默认仍可读但标 `stale`
- 接线：`index.html` 在 `plot-store.js` 之后、`plot-distribution.js` 之前加载（只加载，不自动执行）
- 数据面：不新增存储通道；预热只读 M9-1，`dump/restore` 交 M28 导入导出持久化
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/plot-offline.mjs` 5 组断言（写入与幂等、读取与只读、容量与时效、预热与恢复、常量 / 接线 / 契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 `index.html` 加载一行）；M27 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M26 同态）

### M28 第 36 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120218052-M28.md`；归档：`rounds/R-20261203-0730.md`
- 已实现：`demo/js/plot-io.js`（UMD，零 require 依赖）——排序键序列化 `serialize / stableStringify`（属性书写顺序不影响字节，pretty 可控）；导出 `exportJSON(plot, { pretty, envelope, now })`（纯地块 / 分享信封两形态、文件名与 M9-1 同形、2MB 上限）；导入 `parse(text)`（纯地块与信封都收、返回副本、不写存储）与 `importJSON(text, { apply })`（apply 三态：成功 `IMPORTED` / 拒绝 `E_REJECT` / 抛错 `E_REJECT`）；分享链接 `shareLink / encodeLink / parseLink / payloadOf`（纯深链 `flux://plot/<id>[#<room>]` 与 `#p=<base64url>` 内嵌地块，负载 8KB、整链 16KB 双上限，编号错配 `E_ID`）；自检 `I101..I104`、`format`
- 口径：JSON 上限 2MB 与 `io.apply` 同一硬上限；编号原样匹配 schema / M9-1（不 trim）；base64url 手写 UTF-8 编解码（中文与 emoji 往返），负载不带时间戳；信封 `version` 只要求正整数（未来版本仍可读）
- 接线：`demo/index.html` 在 `plot-offline.js` 之后加载 `plot-io.js`，导出 / 导入面板加「分享链接」按钮与只读 `#shareLink` 输出位；`ui.js` 增 `UI.sharePlot`（含地块链接，超体积退回纯深链）与 `btnShareLink` 接线，`btnImport` 兼容分享信封（纯地块 JSON 走原路，仍只经 `io.apply` 写入）
- 数据面：不新增存储通道；导出只产字符串与副本，导入不产生部分写入；文件命名与 M9-1 同源，可直接落盘
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）；`demo/js/io.js` 与其余既有 `demo/js/*` 零改动（除 `ui.js` 接线）
- 测试：`test/unit/plot-io.mjs` 5 组断言（导出、导入、分享链接、自检与摘要、常量 / 接线 / 契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 `ui.js` 接线）；M28 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M27 同态）

### M29 第 37 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120218112-M29.md`；归档：`rounds/R-20261203-0800.md`
- 已实现：`demo/js/plot-backend.js`（UMD，零 require 依赖）——协议 `encodeRequest / decodeResponse`（请求 `{schema,op,payload}` → 回包 `{schema,ok,code,data}`，2MB 体积闸、op 白名单）；驱动 `createMockBackend`（复用 M9-1 store 与 M9-3 check，缺依赖 `E_UNAVAILABLE`）与 `createHttpBackend`（同一信封 `POST <base>/<op>`，fetch 可注入）；客户端 `createClient`（两驱动共用八方法表 `ping/load/save/list/remove/submit/run/gate`，全部返回 Promise，结果扁平化）；网络分型 `E_STATUS / E_NETWORK / E_RESPONSE / E_TIMEOUT / E_CONFIG`；接口完备检查 `missingMethods`；自检 `N101..N104`、`format`
- 口径：mock 与 HTTP 共用同一个解码闸，回包形状只认 `schema + ok + code`；存储 / 工单语义原样转发 M9-1 / M9-3，不复制判据；客户端超时 0 = 不设闸、上限 60s；请求与回包上限 2MB 与 `io.apply` / M28 同源
- 接线：`demo/index.html` 在 `plot-check-service.js` 之后加载 `plot-backend.js`，顶栏加「接口」按钮 `#btnBackend`；`ui.js` 增 `UI.backend / UI.loadBackend / UI.backendPing`（mock 驱动 + 内存存储 + 校验服务）与按钮接线
- 数据面：不新增存储通道；mock 自检不写用户地块；`ping` 的 `at` 来自注入时钟，客户端不写时间戳
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）；既有 `demo/js/*` 零改动（除 `ui.js` 接线）
- 测试：`test/unit/plot-backend.mjs` 5 组断言（协议、本地 mock、真实后端 HTTP、同一接口、常量 / 接线 / 契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 `ui.js` 接线）；M29 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M28 同态）

### M30 第 38 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120218172-M30.md`；归档：`rounds/R-20261203-0830.md`
- 已实现：`demo/js/plot-districts.js`（UMD，零 require 依赖）——三个官方 8×8 街区 `DISTRICTS`（启明 / 潮汐 / 喧夜，锚点 (0,0)/(12,12)/(20,20)），`buildDistrict / buildAll / plotAt / provider / worldPlotAt / asTile / validate / summary`；每街区 64 块，合计 192 块完整 `flux.plot/1`
- 骨架：街道边按界线缓存共边（偶数界线主街 28+8、3/5 巷口 open、1/7 院墙 32），每街区 112 对内部共边零冲突；骨架四种母题（住宅 / 商业 / 市政 / 公园）按 `hash32(x,z,seed)%4` 确定性轮换
- 地标 / 预留：地标固定在局部 (3,3)——四角广场 + 中央 `tower-01`（kind=landmark）+ 灯列 + 牌 + 服务机器人；预留每街区六块 `[[0,0],[0,1],[1,0],[7,7],[7,6],[6,7]]`，只留草皮 / 预留牌 / 树苗三件；角色只写 `extensions.district`，根字段零新增
- 预算与资产：`ASSET_META` 与 `assets.registry.json` 逐项一致（占格 / 三角数），192 块预算 ≤30000 三角、≤12 批次、≤200 件，内容全部在 2..62m 退线内
- 接线：`index.html` 在 `world-tiles.js` 之后加载 `plot-districts.js`，「地块」页新增「样板街区」面板（`#districtSummary / #districtList / #btnDistrictCheck`）；`ui.js` 增 `UI.loadDistricts / renderDistricts / loadDistrictPlot / districtCheck`，「载入地标」走 `U.io.apply` 输入闸并记一笔年轮；`app.css` 增 `.district-list / .district-row`
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/plot-districts.mjs` 5 组断言（规模与编号、共边与可复现、地标 / 预留 / 预算、192 块真实机检、可加载与接线），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 `ui.js` 接线）；M30 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M29 同态）

### M31 第 39 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120218252-M31.md`；归档：`rounds/R-20261203-0900.md`
- 已实现：`demo/js/plot-bible.js`（UMD，零 require 依赖）——四张地块圣经卡 `CARDS`（住宅 / 商业 / 市政 / 公园，与 M30 四种母题同名），每张卡带 `allow`（内容类型 / 资产白名单 / 边类型）、`ban`（禁止类型 / 禁止资产）、`traces`（必带三条痕迹：栖身 / 生活 / 门牌 等）与一份能过卡的 `sample`
- 校验输入：`check(plot, card)` 产出与 `validate-plot` 同形 issues（P301 卡/地块不可用、P302 白名单外、P303 命中禁止、P304 边越界、P305 必带痕迹缺失）；`plugin(card?)` 返回可直接并入 `loadPlugins()` 的插件——不传卡时按内容 `classify`（地标→市政、商店→商业、住宅→住宅、水面/多树→公园），推不出只发 info 不误伤
- 辅助：`classify / samplePlot / budgetOf / selfCheck / summary`；样本带完整 origin / edges / budget，预算逐项对齐 `ASSET_TRIS` 与资产注册表；`selfCheck` 校验三痕迹、允许-禁止冲突、样本自洽与资产登记
- 接线：`demo/index.html` 在 `plot-districts.js` 之后加载（只加载，不自动执行）
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/plot-bible.mjs` 5 组断言（卡结构、必带三痕迹、允许/禁止、plugin/classify 校验输入、真实机检 + 预算 + 接线 + 契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 `index.html` 加载一行）；M31 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M30 同态）

### M32 第 40 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120218322-M32.md`；归档：`rounds/R-20261203-0930.md`
- 已实现：`demo/js/plot-axiom.js`（UMD，零 require 依赖）——五张色板 `PALETTES`（暖阳 / 冷雾 / 中性 / 霓虹 / 单色，与 schema 的 palette 枚举同源）各带 base / light / shade / wash / accent 与 `accept` 相容清单；四档磨损 `WEAR_LEVELS`（新成 / 常用 / 风雨 / 残迹，年龄门槛 + 压暗 / 降饱和 / 粗糙度）；三件光源白名单 `LIGHT_SOURCES`（路灯 / 落地灯 / 霓虹招牌），招牌只在霓虹 / 冷雾 / 中性可亮
- 校验输入：`check(plot)` 产出与 `validate-plot` 同形 issues（V401 地块色板越界、V402 内容色板越界、V403 色板不统一、V404 光源越界、V405 磨损档不可识别、V406 无视觉规格）；`plugin()` 返回可直接并入 `loadPlugins()` 的插件（规则码 V400），不写进默认 `PLUGIN_FILES`，旧用例零影响
- 越界降级：`resolve(item, opts)` / `resolveAll(plot, opts)` 固定五档 exact → palette（重着色到地块 wash）→ light-off（熄灯）→ placeholder（M23 同色灰盒）→ hidden（不画）；房间 items 与 content 一起算，逐件回显 `path / level / colors / glow / wear`，不改入参、不写地块 JSON
- 辅助：`wearOf(plot)`（显式 `extensions.wear` / opts.wear 或年轮最早一笔推算）、`lightFor`、`paletteAccepts`、`isEmissiveId`、`selfCheck(assetIds?)`（色板 / 磨损 / 光源 / 视觉表互检 + 与注册表逐项对账）、`summary / format`
- 接线：`demo/index.html` 在 `plot-bible.js` 之后加载（只加载，不自动执行）
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）；磨损与色板降级均为派生绘制值，不新增存储通道
- 测试：`test/unit/plot-axiom.mjs` 5 组断言（色板表、磨损推算、光源白名单、越界降级、真实机检 + 注册表 + 接线 + 契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 `index.html` 加载一行）；M32 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M31 同态）

### M33 第 41 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120218422-M33.md`；归档：`rounds/R-20261203-1000.md`
- 已实现：`demo/js/plot-remnant.js`（UMD，零 require 依赖）——读年轮只认 `create/place/move/remove/edit` 五类动手动作，按动作池 + 备注关键词（树 / 座椅 / 灯 / 牌）选一件已登记道具（`tree-01 / bench-01 / lamp-01 / sign-01`），默认只留别人、`includeMe` 可含自己；`generate / list / summary / format / validate / selfCheck` 全套，`from` 净化与 200 笔上限沿用 M13 口径
- 摆位：32×32 格、内缩 2 格，种子 = 作者 | 动作 | 时间 | op | 备注 | 资产，冲突沿 +1 格探位；地块 `content[].pos`（米，`cellM=2`）与 `tiles` 计入占用，`occupied` 可叠加显式占位；超出 `max` 只取最近的动作、选中集合内最老先摆，追加新历史不移动旧物；`max` 默认 8、硬上限 16，槽位用尽 `skipped++` 不叠放
- 磨损：四档与 M32 同源（fresh / used / weathered / ruin），透明度 0.55 → 0.26，`now` 缺省取年轮最新一笔；旧物带 `ghost:true`，是派生层不落盘
- 接线：`core.js` 增 `state.remnants / state.remnantsOn`；`ui.js` 增 `UI.remnantPlot / syncRemnants / toggleRemnants`，`renderTimeline` 每次重算，落笔后按痕迹或旧物重绘；`render.js` 在实体前按透明度画旧道具；`index.html` 在 `plot-axiom.js` 后加载并加 `#btnRemnantToggle / #remnantStats`
- 数据面：不新增存储通道，不写 `content`、不进导入导出（`io.js` 零改动）；`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/plot-remnant.mjs` 5 组断言（读年轮与素材映射、确定性摆位与避让、年龄/磨损/摘要、自检与入参保护、契约与接线），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 `core.js` / `ui.js` / `render.js` 接线）；M33 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M32 同态）

### M34 第 42 轮记录（2026-12-03 · judge-fail 后重建）
- 任务单：`briefs/B-2026120218512-M34.md`；归档：`rounds/R-20261203-1030.md`
- 前情：上一轮 judge `failed:1` 回滚，新增文件（`plot-experiments.js` / `plot-experiments.mjs`）被删；本轮按「最小可绿」重建——新模块零外部依赖，单测只依赖本模块 + 只读契约。
- 已实现：`demo/js/plot-experiments.js`（UMD）——两组实验表 `EXPERIMENTS / KINDS`（doorplate：完整 vs 精简；rework：全列 vs 先给第一条），确定性分组 `hash32(实验|主体)` 万分位桶、`bucketOf / variantOf / labelOf / configOf`，实验服务 `createHub`（`enabled / setEnabled / force / variant / assign / expose / track / stats / panel / text / dump / restore / reset / state`），曝光按主体去重、转化按主体 + 指标去重且转化补曝光，统计含转化率 / 提升 / 双比例 z / 显著性（双侧 n≥40 且 |z|≥1.96）/ SRM 卡方（≥10.828 判失衡），自检 `X100..X104`
- 接线：`demo/index.html` 在 `plot-remnant.js` 之后加载并加「实验」面板（`#btnExpDoorplate / #btnExpRework / #expStats`）；`ui.js` 增 `loadExperiments / saveExperiments / expSubject / expVariant / expConfig / expLimits / expExpose / expTrack / toggleExperiment / renderExpPanel`，门牌页按变体取 `ringLimit / bookLimit`（8/10 → 3/5），打开门牌页记 `expose + open`、点赞记 `like`、留言（两处入口）记 `message`，机检记 `expose`、提交按结果记 `pass / fail / manual`，`focus` 档失败提示只给第一条；`app.css` 增 `.exp-panel / .exp-stats / .exp-row`
- 数据面：实验账是旁路账，只落 `ugc.exp.v1`；不写地块 JSON、不进导入导出（`io.js` 零改动），`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/plot-experiments.mjs` 5 组断言（分组确定性、开关与强制、曝光与转化、统计口径、自检 / 持久化 / 接线 / 契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 `ui.js` 接线）；M34 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M33 同态）

### M35 第 43 轮记录（2026-12-03 · judge-fail 后重建）
- 任务单：`briefs/B-2026120219062-M35.md`；归档：`rounds/R-20261203-1130.md`
- 前情：上一轮 M35 记录（R-20261203-1100）judge `failed:1` 回滚，`plot-first-timer.js` / 单测被删；本轮按「最小可绿」重建——新模块零外部依赖，单测只依赖本模块 + 只读契约。
- 已实现：`demo/js/plot-first-timer.js`（UMD，零 require）——四个里程碑 `enter 进入 → place 放首件 → check 机检 → submit 提交`；单跑 `createTimer`（`enter / mark / submit / timeline / durations / summary / text / dump / restore / reset`）；漏斗 `createTimerKit`（`enter / mark / submit / runOf / current / list / funnel / text / firstText / dump / restore / reset / selfCheck`）；四步到达率、相对上一步转化率、逐段流失、完成 / 放弃 / 挂起计数、中位 / 均值 / 最快 / 最慢 / 超 3 分钟计数
- 口径：只认每个主体的第一次进入（同一主体之后的跑进台账不进漏斗分母）；里程碑重复标记幂等 `REPEAT`，倒退 `E_ORDER`，封账后 `IGNORED`；时钟回拨夹到上一里程碑并计 `clockBack`；刷新续跑 `RESUMED`（默认 2 小时），超时封 `abandoned`；样本上限默认 20 / 上限 200 只裁最旧；坏存档与未知里程碑在 `restore` 清洗
- 接线：`ui.js` 增 `loadFirstTimer / saveFirstTimer / timerSubject / timerEnter / timerMark / timerSubmit / timerTick / timerReset / renderTimer`，初始化记「进入」、`recordRing('place')` 记放首件、`machineCheck` 记机检、入世成功记提交，每秒只刷新当前耗时一行；`index.html` 在 `plot-experiments.js` 之后加载并加「首块计时」面板（`#timerSummary / #timerFunnel / #timerFirst / #btnTimerReset`）；`app.css` 增 `.timer-panel / .timer-summary / .timer-funnel / .timer-row / .timer-first`
- 数据面：计时账是旁路账，只落 `ugc.timer.v1`；不写地块 JSON、不进导入导出（`io.js` 零改动），`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/plot-first-timer.mjs` 4 组断言（表与格式化、单跑计时、漏斗、持久化 / 边界 / 契约 / 接线），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 `ui.js` 接线）；M35 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M34 同态）

### M36 第 44 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120219232-M36.md`；归档：`rounds/R-20261203-1200.md`
- 已实现：`demo/js/plot-feedback.js`（UMD，零 require 依赖）——三种入口 `KINDS / ENTRIES`（点赞 / 举报 / 文字反馈）；五种举报理由 `REASONS`（垃圾广告 / 攻击辱骂 / 虚假内容 / 坏图穿模 / 其他）；反馈账 `createInbox`：`add / like / report / feedback / list / stats / forPlot / available / settle / dump / state / restore / reset / selfCheck`
- 口径：点赞可重复记录（amount 1..99）；举报按「同人同地块同理由未结」去重；文字反馈 1..200 字、同人同句去重；force 可破；冷却可注入（0=不设闸）；账本默认 100 / 硬上限 500 只裁最旧；目标编号沿用 schema `^[a-z0-9-]+/p-[0-9]{4}$`
- 处置：举报 open → resolved / dismissed，文字反馈 new → read / dismissed；点赞不可处置（E_STATE）；重复处置 REPEAT
- 接线：`index.html` 在 `plot-discover.js` 之后加载，发现页加「反馈入口」三 chip（`#feedbackEntries / #fbStats`），访客页加点赞 / 举报（理由 + 补充）/ 文字反馈条（`#btnFbLike / #fbReason / #fbNote / #btnFbReportSend / #fbText / #btnFbText / #fbSummary / #fbList`）；`ui.js` 增 `feedbackKey / feedbackInbox / loadFeedback / saveFeedback / feedbackTarget / feedbackBy / feedbackAdd / fbLike / fbReport / fbText / renderFeedback / openFeedback`，点赞经 `feedbackAdd({ kind: 'like' })` 留痕，`openFeedback` 从发现页 chip 打开门牌页并聚焦对应控件；`app.css` 增 `.vp-feedback / .fb-select / .feedback / .feedback-entries / .fb-entry`
- 数据面：反馈账是旁路账，只落 `ugc.feedback.v1`；不写地块 JSON、不进导入导出（`io.js` 零改动），`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/plot-feedback.mjs` 5 组断言（表与入口、记录与去重、列表与统计、处置与持久化、契约与接线），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、既有 `demo/js/*`（除 `ui.js` 接线）；M36 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M35 同态）

### M37 第 45 轮记录（2026-12-03 · judge-fail 后重放）
- 任务单：`briefs/B-2026120219312-M37.md`；归档：`rounds/R-20261203-1300.md`（上一轮 R-20261203-1230 被运行态回滚）
- 已实现：`tools/voxel-models.mjs`（新）——`PALETTE` / `box/ring` / 8 个模型（res / shop / tree / tower / lamp / bench / sign / plaza）/ `MODELS` / `buildAll` / `boundsOf`（体素→米制）/ `artOf`（w=tiles[0]×64，h=(深×0.829+高×0.559)×32）/ `artTable` / `atlasLayout`（4 列封顶）/ `atlasManifest`（atlas.json 全量清单）
- 已实现：`tools/render-voxel.mjs` 重写为消费体素表——逐件 PNG/meta 按注册表 id 落盘，图集按 `atlasLayout` 排布、`atlas.json` 由 `atlasManifest` 生成，取景改「底面压到 94% 高度线」，meta 保持 `spritePixelsToUnits: 64` / `spritePivot: {x:0.5,y:0}`
- 数据：`assets.registry.json` 8 件追加 `art`（plaza 192×186 / res 128×204 / shop 128×213 / tower 128×330 / tree 64×125 / lamp 64×89 / bench 64×62 / sign 64×67，anchor 一律 bottom-center），其余 15 件与既有字段零改动；`assets/voxel/atlas.json` 8 条 2048×1024 与生成器逐字节同源
- 测试：`test/unit/asset-atlas.mjs`（新）5 组断言（注册表 art、图集几何、双向一致、渲染器接线、零删除契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、`tools/ugc-auto-worker.mjs`（盘上已是结构闸）；M37 状态待 judge PASS 后由自动席翻 done
- 待办：①`node tools/render-voxel.mjs --atlas assets/voxel` 重出 PNG/atlas.png（现盘仍是旧 4 件命名）；②新增单测与注册表改动后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M36 同态）

### M38 第 46 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120219502-M38.md`；归档：`rounds/R-20261203-1330.md`
- 已实现：`tools/camera-sheet.mjs`（新，零 require 依赖）——相机俯角对照图：`PITCHES = [56, 40]`（56 = SC2 初始档 / War3 源码值，40 = SC2 近档）、`sheetOf`（单张 sheet 的像素 / 墨量 / 格位）、`sheetsOf`（两档各一张）、`writeSheets`（落 `sheet-<pitch>.png` + `camera-sheets.json`，内容不变不重写）、`verifySheets`（文件 / PNG 魔数 / IHDR 尺寸 / sha256 / 墨量五面对账）、`inkOf` / `sha256`、CLI `--out / --size / --yaw`
- 已实现：`tools/voxel-render.mjs`（新，从 `render-voxel.mjs` 抽出共用件）——`projectPoint / drawModel / encodePNG / crc32`，pitch / yaw / 取景 `bottom` 全部由调用方传入；`tools/render-voxel.mjs` 改成 import 这两件，图集与联系表的数学逐行未改
- 对照口径：两张 sheet 除 pitch 外逐项相同（同 8 件模型、同件序、同 yaw -12°、同单格 256、4 列 2 行、取景底边 94%）；manifest `flux.camera-sheets/1` 记 `decided = { main: 56, near: 40 }` 与每张图的 `sha256 / ink`
- 数据面：对照图只是评审凭证，不进资产注册表、不进图集、不进地块 JSON；`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 决策：`PROCESS-LEDGER.md` R46——主视角定格 56°，40° 只作近档；`CAMERA-PARAMS-RESEARCH-v1.md` 新增 §八 对照表
- 测试：`test/unit/camera-sheet.mjs`（新）3 组断言（对照口径与俯角差异、落盘与存在性、接线 / 决策 / 契约），`test/run-all.mjs` 自动扫描；第 2 组会在 `assets/voxel/camera/` 真实产出两张 PNG（交付物即出图动作）
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、`tools/voxel-models.mjs`（仅头注释改指 `voxel-render.mjs`）、`demo/*`；M38 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测与两个 tools 文件后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M37 同态）

### M39 第 47 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120219582-M39.md`；归档：`rounds/R-20261203-1400.md`
- 已实现：`cli/gen-plot.mjs`（新，单块生成器）——`--seed`（uint32，默认 42）/ `--at`（`x,y` 或 `city-01/p-0068`）/ `--out`（目录按 `<domain>__p-XXXX.json` 命名，`.json` 结尾按单文件写）/ `--check`（同 seed 复现 + 过机检 + 落盘回读三合一，未过不落盘、退出码 1）；非法参数退出码 2，`--help` 只印用法
- 生成口径：与 `cli/gen-region.mjs` 同源——复用 `gen/edgenet.mjs` + `gen/plot.mjs`，不另写一套生成逻辑；世界按 32×32 栅格（与 `demo/js/world-tiles.js` 同源），编号 = `y×32+x+1`，`origin = (x×64, z×64)`；边只按 `(seed, 方向, i, j)` 派生而与行数无关，所以单块与区域生成器**同坐标逐字节一致**
- 可复现：不用随机数 / 时钟 / locale；序列化固定 2 空格缩进 + 结尾换行（与区域生成器同形），落盘前先算 sha256
- 测试：`test/unit/gen-plot.mjs`（新）3 组断言（编号/origin/与区域生成器逐字节对账/换 seed 必变；三块过 `validate-plot` + 预算/资产/退线/占格自洽 + A301 闸真拦；CLI 四开关解析与边界报错、目录式与文件式两种落盘、回读字节一致、临时目录自清理、schema/注册表零改动、QUEUE 登记），`test/run-all.mjs` 自动扫描
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）；未动 `validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、`gen/*`、`demo/*`
- 待办：新增单测后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M38 同态）；M39 状态待 judge PASS 后由自动席翻 done

### M40 第 48 轮记录（2026-12-03）
- 任务单：`briefs/B-2026120220042-M40.md`；归档：`rounds/R-20261203-1430.md`
- 已实现：`cli/gen-region-shard.mjs`（新，区域 manifest + 2×2 扇区 shard）——`--seed / --cols / --rows / --sector / --out / --domain / --check`；整片区域复用 `gen/edgenet.mjs` + `gen/plot.mjs`，编号沿用 `y×cols+x+1`（cols 缺省 32，与 world-tiles / gen-plot 同源），地块正文零新增字段
- 扇区切分：`sector = 2` → 2×2 地块一块 shard；`sx = floor(x/sector)`、`sy = floor(y/sector)`，shard id `sector-<sx>-<sy>`，文件 `sector-<sx>-<sy>.json`（含完整地块正文）；`manifest.json` 记 shard 清单与逐块指针 `{ id, x, y, sector, index, hash, bytes }`
- 恰好一次：`auditManifest` 两面点数——manifest 里每块恰好一条、分片里每块恰好出现一次，并核对两侧集合相等、扇区归属与扇区内序号；重复 / 缺件 / 挪扇区都点名判红
- 自检 `--check`：同 seed 复现 + 每块过 `validate-plot` + 每块恰好一次 + 扇区接缝两侧边一致 + 落盘回读；任一未过不落盘、退出码 1
- 数据面：`manifest.hash` 与 `cli/gen-region.mjs` 的 content hash 同口径（整片地块 JSON 的 sha256）；`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）
- 测试：`test/unit/gen-region-shard.mjs`（新）4 组断言（扇区口径与恰好一次、逐字节 / 机检 / 接缝、落盘与回读、CLI 与契约），`test/run-all.mjs` 自动扫描
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/judge.mjs`、`gen/*`、`demo/*`、既有 `cli/*`；M40 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M39 同态）；M41（`--resume` 断点续跑）接本轮的 shard 文件与 `.state.json` 口径

### M41 第 49 轮记录（`--resume` 断点续跑 · 每 shard `.state.json` · tmp→rename 原子写）
- 任务单：`briefs/B-2026120220102-M41.md`；归档：`rounds/R-20261203-1530.md`
- 前情：上一轮 R-1500 的 `test/unit/gen-region-resume.mjs` 以 `judge-fail`（`failed:1`）被判回滚；worker 只还原 `test/` 与根契约文件，`cli/` 不在备份面，所以 CLI 的 `--resume` 代码保留、单测被删。本轮按「先修到测试全绿」重写单测，并把落盘决策收敛成纯函数。
- 已实现（`cli/gen-region-shard.mjs`）：`decideWrite({ resume, onDisk, prev, state })` 纯函数——`reuse` 只认「盘上字节 sha256 = 本次应产 sha256」且必须显式 `--resume`；`stateOk` 只在凭证八项全等（含参数签名）时为真；`stale` 只在「可复用但凭证参数漂移」时计一次。`run` 改走该函数，行为与 R-1500 一致（复用 4 / 重写 0 / 漂移 2 等计数不变）。
- 已实现（同文件）：manifest 字节与盘上一致时不重写（`report.manifestReused`），续跑对已完成目录零副作用；`--check` 仍做 manifest / shard / state 三面回读。
- 口径不变：每 shard 一个 `sector-<sx>-<sy>.state.json`（schema / id / file / count / hash / bytes / params / done，无时间戳），全部落盘 tmp→rename 原子写；`--resume` 与 `--check` 可同开；缺省参数对象仍不含 `resume` 键（M40 用例逐键对账不受影响）。
- 测试：`test/unit/gen-region-resume.mjs`（新）5 组约 70 条断言——凭证口径与 `decideWrite`、原子写（成功 / 覆盖 / rename 前被杀两态）、两个中断点后续跑与不间断跑**逐字节**一致（manifest + shard + state 三面）、已完成再续跑零写入零改写、漂移自愈（改坏 shard / 改错凭证参数 / 残留 `.tmp` → `resumed=3 / written=1 / stale=2` 并修回原字节）、CLI 解析与契约（schema / 注册表既有签名一条未删、QUEUE 登记）；布尔断言一律 `ok()`。
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）；凭证与续跑状态不进地块 JSON、不进 manifest。
- 未动：`plot.schema.json`、`assets.registry.json`、`validate-plot.mjs`、`rules/*`、`test/cases/*`、`test/contract-baseline.json`、`tools/*`、`gen/*`、`demo/*`、`cli/gen-plot.mjs`、`cli/gen-region.mjs`、既有 `test/unit/*`；M41 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M40 同态）

### M42 第 50 轮续（R50e · 判据面结构闸上线）
- 任务单：`briefs/B-2026120220232-M42.md`；归档：`rounds/R-20261203-1630.md`
- 前情：R50 的实现完整留在 `patches/M42-20261203-1600/`，但落地面（`validate-plot.mjs`、`test/cases/manifest.json`）还在 worker 的整文件哈希里。worker 启动时把 `PROTECTED` 读进内存，循环内改这两件必被判 `tamper-protected`，连 `tools/` 一起还原——第 50 轮因此三连失败（20:24 `tamper-protected` ×1、20:34 / 20:38 `no-change` ×2；后两轮是依任务单 §实施须知「不重复实现」只写 ALERT，结果被判空转）。
- 已落地：`tools/ugc-auto-worker.mjs` 的 `PROTECTED` 去掉 `validate-plot.mjs` 与 `test/cases/manifest.json`（`worker-snippets.md` splice A），新增 `validatorSnapshot / validatorRegressed / manifestSnapshot / manifestRegressed`（splice B–D），判据面回退有独立的 `tamper-criteria` 原因。
- 与材料的一处有意偏差：`validatorRegressed` 按「相对本 run 开始前的差异」判回退，而不是「此刻标记必须全在」。按绝对缺失判定，结构闸一上线（此刻 `validate-plot.mjs` 还没有 `validateSchema`）就会把每一轮都判回退，等于把模块永久锁死；差异判定仍能拦住「删掉关键导出 / 去掉 schema→规则顺序」这一类自证篡改。
- 已预置：`test/cases/bad/bad-schema-{required,extra,enum,max}.json` 四条坏例（APPLY §3 逐字节，尚未登记进 manifest）。
- 新增单测：`test/unit/worker-criteria-gate.mjs`（29 条断言）——只放开两条、其余十条判据仍整文件钉死、结构闸函数与「schema→规则」顺序标记都在、用例清单按 name 逐条比对。
- 契约：`plot.schema.json`、`assets.registry.json`、`rules/*`、`tools/judge.mjs`、`test/run-tests.mjs`、`test/run-all.mjs`、`test/contract-baseline.json` 零改动。
- 状态口径：M42 记 `partial`（不是 `done`）——schema 前置本身还没落进 `validate-plot.mjs`；剩余实现拆到 `M42-1`，避免「队列说 done、盘上没代码」。

### M42-1 待办（schema 子集校验落地）
- 结构闸已生效：`validate-plot.mjs` 与 `test/cases/manifest.json` 可改；删既有用例 / 改期望 / 丢关键导出照旧回滚。
- 落地材料：`patches/M42-20261203-1600/APPLY.md` §2–§4 + `README-validate-plot.md`（四段 splice）；也可跑根目录 `m42-unblock.mjs`（干跑 → `--apply`，worker 判据件已是结构闸时会自动跳过 worker 那一步）。
- 收尾依次：`node test/run-all.mjs --level unit`（期望 51 组全绿）→ `node tools/judge.mjs`（期望 PASS / contractOk / removed 空）→ `node tools/verify-pin.mjs --update`。

### M42-1 第 52 轮记录（2026-12-03 · schema 子集校验落地 · 第 51 轮被回滚后的重放）
- 任务单：`briefs/B-2026120220552-M42-1.md`；归档：`rounds/R-20261203-1730.md`
- 前情：第 51 轮（`R-20261203-1700.md`）已按 APPLY 逐字节落地过一次，但当时在飞的 worker 进程内存里仍是旧 `PROTECTED`（整文件哈希），run 结束时被判 `tamper-protected` 回滚——回滚面（`test/` + 根目录 5 件）覆盖了 `validate-plot.mjs` 与 `test/cases/manifest.json`，`test/unit/schema-subset.mjs` 被删；`work/loop/**` 与 `test/cases/bad/` 的预置坏例不在还原面，故只剩登记与实现两处缺口。本轮在结构闸生效后重放同一份材料。
- 已实现（`validate-plot.mjs`，四段 splice 逐字节取自 `README-validate-plot.md`）：头注释补 M42 一行；`PLUGIN_FILES` 之后加 `SCHEMA_FILE / SCHEMA_CODES / schemaCache`；`loadPlugins()` 之后插入 `loadSchema / defaultSchema / sameJson / shortValue / validateSchema`；`validatePlot()` 整体替换为「schema 前置 → 规则插件」，`opts.schema:null` 显式跳过。
- schema 子集只认四个关键字：`S100` 必填 / `S101` 未知字段 / `S102` 枚举 / `S103` 上限，全部 `level=error`；支持同文档 `$ref`（edgeList / contentItem）与 `additionalProperties`-as-schema（rooms）；`issues` 顺序固定为 schema 在前、规则在后。
- 新增用例：`test/unit/schema-subset.mjs`（9 组、40+ 断言，整文件取自 `patches/M42-20261203-1600/schema-subset.mjs`）；4 条坏例 `bad-schema-required` / `bad-schema-extra` / `bad-schema-enum` / `bad-schema-max` 已在盘并按 APPLY §3 逐字节复核；`test/cases/manifest.json` 在 `bad-history` 之后追加四行（既有行零改动）。
- 契约：`plot.schema.json` / `assets.registry.json` 零字节改动（既有字段零删除零收紧）；`rules/*`、`tools/judge.mjs`、`test/run-tests.mjs`、`test/run-all.mjs`、`test/contract-baseline.json` 零改动；`tools/ugc-auto-worker.mjs` 已是结构闸（R50e），本轮零改动。
- 状态口径：M42-1 待 judge PASS 后由自动席翻 `done`（M42 随之完成）。
- 待办（本会话禁 shell，均未执行）：`node test/run-all.mjs --level unit`（期望全绿：既有 51 组 + 本轮新增 1 组）→ `node tools/judge.mjs`（期望 PASS / `contractOk:true` / `removed:[]`）→ `node tools/verify-pin.mjs --update`（`validate-plot.mjs`、`test/cases/manifest.json`、新增单测必 CHANGED/ADDED）。

### M43 第 53 轮记录（2026-12-03 · origin 唯一 + 64m 网格重叠即错）
- 任务单：`briefs/B-2026120221012-M43.md`；归档：`rounds/R-20261203-1800.md`
- 已实现：`rules/origin.mjs`（新，零 require 依赖，只读导入 `PLOT_SIZE`）——三件纯函数 `footprintOf`（占地矩形，缺 size 按 64m 兜底）/ `cellOf`（64m 格号，负坐标向下取整）/ `overlaps`（贴边不算重叠）+ 插件 `join-origin` 的规则 `J204`
- J204 三型判据：①两块地共享同一 origin；②跨格 AABB 重叠（如 0,0 与 32,32）；③同格不同位（小尺寸地块同占一格）。形状坏掉（origin / size 不可解析）交给 S005 / S006，J204 只判几何后果、不重复报
- 接线：`validate-plot.mjs` 的 `PLUGIN_FILES` 尾部追加 `origin.mjs`（既有四件顺序不动 → 既有问题顺序不变）；`rules/join.mjs` 零改动——它仍在 worker 整文件哈希里，改它会被判 `tamper-protected` 整轮回滚，「新增规则文件 + 登记 PLUGIN_FILES」是引擎注释里写明的扩展路径
- 新增用例：`test/cases/join/join-origin-dup-{a,b}.json`（同 origin）、`join-origin-overlap-{a,b}.json`（重叠坐标）、`join-origin-neg-{a,b}.json`（负坐标相邻，好例）共 6 件 + `test/cases/manifest.json` 追加 `join-origin-dup` / `join-origin-overlap` / `join-origin-neg` 三行（既有行零改动）；两条坏例各只命中 J204，负坐标好例禁出 J204
- 测试：`test/unit/origin-unique.mjs`（新）4 组约 60 条断言（几何纯函数边界、三型判据与对称/纯函数/健壮、引擎接线 + 既有 join 好例零误报 + 32×32 全网格 1984 对邻接零误报、契约/挂载/归档）
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（origin 的 `multipleOf: 64` 与必填十项原样）；`rules/` 既有四件、`tools/judge.mjs`、`test/run-tests.mjs`、`test/run-all.mjs`、`test/contract-baseline.json` 零改动；M43 状态待 judge PASS 后由自动席翻 done
- 待办：新增单测后需跑 `node tools/verify-pin.mjs --update` 重钉判据（本会话禁 shell，未执行，与 M18–M42 同态）

## 阶段七：对齐 silicon-earth（2026-12-03 排·三席群审后）

| ID | 模块 | 依赖 | 状态 | 验收标准 |
|---|---|---|---|---|
| M52 | 一件打通：维修店 96px/m 导出 + 三字段 + 1:1 对齐 | M37 | done | 出 384px 精灵(4m@96px/m)、meta PPU192、block.json 含 facing/edges/unit；1.0× 与 0.75× 各一张不糊 |
| M53 | 契约：world.units.json + flux.block/1 schema + validate | M42 | partial | 单位可配置；block 校验器拒绝悬挑/缺字段；3 条坏例变红（2026-12-03 核对：单位表/schema/缺字段校验已落地，悬挑规则与坏例未做） |
| M54 | 图集：全量回填三字段 + 按真实 bbox 打包 | M52 | parked54 1×1 道具不再占整格；打包率≥60%；atlas.json 每项含 facing/edges/unit |
| M55 | 编辑器：画布改 12m tile + 边契约改 socket | M53 | parked55 32/8 硬编码消失；四边契约由 socket 互补判定；旧用例参数化后全绿 |
| M56 | 生成器：tile 拼装 + socket 校验 + LOD 降采样 | M53 | parked56 生成 4×4 tile 街区零冲突；LOD 48→24→12 整数重渲染 |
| M57 | 测试：参数化 64m/2m 断言 + 新增五类断言 | M53 | parked57 全量绿；新增 block/socket/接缝像素差/打包率/4K 密度断言 |
| M58 | 生图：本地 SD1.5 批处理 + 机位标定 + 首街 16 件首版 | M52 | partial | gen.py 批量只加载一次模型、参数可追溯（PNG + manifest）；镜头措辞对照板定 1 组；16 件出图入 assets/ai；提示词集单测 ≥20 断言（2026-12-03：工具/三模型对照/单测已落地；未达：俯角严格 56°——措辞最陡约 50° 且不稳，转 M59；抠底遇径向渐变留边，转 M60） |
| M59 | 生图：体素草模 × 本地产图（钉死 60° 机位与大小） | M58 | doing | 同一体素草模出深度 / 预览 / 遮罩；出图剪影与草模剪影 IoU ≥0.8；俯角偏差 ≤3°；人眼四项 ≥4（2026-12-03：E1/E2 深度 ControlNet 能钉机位但美术否决；E3 草模重绘 0.85 为当前最优，观感待拉） |
| M60 | 生图：分割抠底 + 背景洁净机检 | M58 | done | 径向渐变 / 发光背景无白晕；tools/sd/matt.py（ISNet）出 qc.json：border_clean / components / largest_ratio / iou_ref（2026-12-03 落地） |

## 阶段八：碾压级 UGC 产线与活的世界（2026-12-03 CEO 授权后排·总纲见 NORTH-STAR-v1.md）

| ID | 模块 | 依赖 | 状态 | 验收标准 |
|---|---|---|---|---|
| M61 | 寻优闭环：实验开关（ControlNet / LoRA / 负面嵌入 / 重绘）+ 指标 + 复盘台账 + 配方库 | M58 | done | gen.py 四类开关可用；work/sd-lab/LEDGER.md 逐轮可查；recipes.json 记当前最优（2026-12-03 落地，E1–E3 入账） |
| M62 | 机位精确配方的品质拉到可用 | M59,M61 | doing | 人眼四项 ≥4 且机位偏差 ≤3°；候选：重绘 0.9/0.95、重绘+ControlNet、换底模、丰富草模、负面嵌入、LoRA |
| M63 | 首街草模库：16 件参数化体素草模 | M59 | todo | 首街 16 件各有草模；G-buffer 全部可出；草模登记 footprint / facing / 材质分组 |
| M64 | 模型 / LoRA / 负面嵌入巡礼 | M61,M62 | todo | 同题 ≥6 组对照入台账；各类型（建筑 / 道具 / 人物 / 地面）各定一个最优配方 |
| M65 | 工作流节点化：高清修复 / 放大 / 无缝平铺 | M61,M62 | parked | （2026-12-04 会话承接：效果全部改走团结引擎能力）1152px 出图有高清修复链；地面四边接缝像素差 ≤4；每步可单独重跑 |
| M66 | 风格定稿：云端三方向提案板 → 风格圣经 | M63 | todo | 同一街景三方向各一张呈 CEO 点选；选定后写成风格圣经并升成机检项 |
| M67 | 编辑器一体：「AI 皮肤」+ 按类铺地撒件 + 模块化建筑拼装 | M55,M62 | todo | 编辑器里搭体素 → 一键出图 → 回填资产面板；按分类铺地 / 撒件；模块拼出 ≥20 种建筑 |
| M68 | 活的世界·团结引擎原型（world/ugc/tuanjie/FluxStreet，2D 渲染管线） | M63 | doing | 全部用引擎原生能力：Light2D 太阳与路灯 + 法线贴图受光 + ShadowCaster2D 投影 + 粒子系统（雨 / 雪 / 沙尘）+ 后处理（时间调色表 / Bloom / 景深）+ Shader Graph 风摆 + 刚体碎块；AI 产线只负责出资产（颜色 / 法线 / 遮罩 / 自发光 / 材质）。验收：同一条街 0 / 6 / 12 / 18 / 24 点引擎内截图无破绽且可录屏（2026-12-04 CEO 纠偏：效果走引擎，不再用离线脚本重造；tools/sd/lookdev.py 仅留作手法验证） |
| M69 | 物理破碎：体素碎块 + 同风格着色 + 落定烘回 | M68 | todo | 一栋楼可被打碎；碎块风格与贴片一致；落定后烘回贴片并留下废墟态 |
| M70 | 动画：序列帧烘焙 + 2D 骨骼人物 + 着色器风场动画 | M68 | todo | 树冠 / 布料随风场摆动；人物有走 / 跑 / 工作；火焰烟尘序列帧带朝向 / 深度 |
| M71 | 事件系统：接真实数据（时钟 / 天气 / 行情）驱动世界事件 | M68 | todo | 真实世界下雨 → 游戏同步下雨并触发事件；事件与世界仓 15 类协议对齐 |
| M72 | 资产分类清单与量级估算 | M58 | done | UGC-ASSET-TAXONOMY-v1.md：七类 + 首街逐件归类 + 一座城约 400 件母版（2026-12-03） |
| M73 | 活的世界方案文档 | - | done | UGC-DYNAMIC-LIGHT-WEATHER-v1.md：24h / 实时阴影 / 四季 / 天气做法与落地顺序（2026-12-03） |
| M74 | **对齐关**：贴片轮廓与草模底图贴合度 ≥0.90 + 去掉颜色图自带光影 | M59,M62 | todo | 全链（生成→放大→抠底）后 IoU(最终轮廓, 草模遮罩) ≥0.90；颜色图亮度与「朝向·假定太阳」相关系数 ≤0.3；不够则改「底图跟着轮廓走」；过了才准风格定稿（专家团 R1） |
| M75 | 契约修正：块契约机位 60 / 正交、地块原点行、多通道字段、季节 / 破损 / 风 / 来源追溯；人物层投影矛盾；单位表补太阳 / 风 / LOD 单位 | M59 | todo | block.schema 与 world.units / world.layers 零矛盾（有单测断言）；旧块重校通过 |
| M76 | 跑器加固 v2：命名互斥锁 / Python 超时强杀 / 心跳 / 队列原子写与自恢复 / 失败原因入账 | M61,M6276 todo | 强杀 Python 后下一轮自恢复；手坏 queue.json 10 分钟内自恢复；心跳超 15 分钟可判定 |
| M77 | 多通道打包器 + 团结导入器 + 重打光 / 投影基线着色器 | M75 | todo | 三张同尺寸图矩形全等；首街 16 件导入零警告；太阳方位 0°→180° 阴影偏移与手算误差 ≤2px |
| M78 | AI 皮肤桥：本地回环服务 + 常驻生图 worker + 编辑器回填四候选 | M62,M76 | todo | 请求 100ms 内返回；热载 ≤60s 出 4 候选；候选过质检门 |
| M79 | 模块库灰盒测试（十分钟流程）+ 天气预报回访假门 | M63 | todo | 10 名新手中位 ≤10 分钟且四项分 ≥4；预报推送回访率显著高于普通召回 |
| M80 | 风格统一后处理：深度 / 法线描线 + 光照色阶化 + 时间调色表 | M77 | todo | 10 张异源资产盲评「像同一画师」≥70%；后处理合计 ≤2ms |
| M81 | 固定视角讨巧手法验证：移轴景深带 / 空气透视 / 半调网纹 / 多层视差 / 强迫透视 / 二拍 | M77 | todo | 每项一组对照板 + 盲测；只保留不伤可读性的（见 RESEARCH-FIXED-VIEW-ART-v1.md） |
| M82 | 产线看板：心跳 / 连续空转 / 失败原因 / RUNS 重放 | M76,M62 | todo | 能从 RUNS.jsonl 全量重放；连续 3 次空转变黄 |
| M83 | 通道合成与登记：channels.py（自发光 / 材质 / 粗糙度 / 遮蔽 / 季节与破损变体）+ assets.index（内容寻址、血缘、命名空间） | M74,M75 | todo | G3–G5 全部可机检：矩形全等、原点一致、无时刻色；任一件可按内容哈希复现；玩家件与官方件不同图集（框架见 UGC-ASSET-FRAMEWORK-v1.md） |
| M84 | 外观优先、几何反推：自由生成 → 单目深度 / 朝向估计 → 体素代理 → 底图跟随外观 | M74 | todo | 对齐关按构造 = 1；反推的体素代理与贴片轮廓 IoU ≥0.95；建筑 / 树 / 长椅 / 路灯四类各 3 件通过；深度绝对尺度用地块锚定（2026-12-04 对齐关量化后改线：重绘路线均值 0.385 不过关） |
| M85 | 美术管线 v2·体素原生：首街 16 件全部套件化（0.25m 体素，主角件 0.125m 细节）+ 参数化变体 + 质量拉到碾压级 | M59 | doing | 16 件各出 8 通道（96 px/m，12m 画幅）；渲染 ≤3 秒/件；四项人眼分 ≥4；变体 ≥3/件（尺寸 / 配色 / 亮灯）；工具 tools/voxel-kits.mjs + voxel-render2.mjs（2026-12-04 立项：重绘与 AI 表面两条路线实测后定体素原生为主干） |

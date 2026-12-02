# UGC 模块队列

> 唯一真相源。状态：todo / doing / done / partial / parked
> 每轮取第一个 `todo` 且依赖满足的模块。依赖状态为 done 或 partial 即可放行。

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
| M18 | 发现页 | M14 | todo | 世界浏览/精选/搜索三入口；测试 ≥3 |
| M19 | 我的地块 | M9-1 | todo | 列表/状态/版本/删除；测试 ≥2 |
| M20 | 端到端走查脚本 | M14,M16,M17 | todo | 建地→进屋→领单→门牌→年轮 全链路脚本；1 条 E2E |
| M21 | 性能基准 | M5-3 | todo | 1000 地块帧率/绘制单元实测；出报告 |
| M22 | 移动端只读页 | M14 | todo | 竖屏浏览地块三行卡；测试 ≥2 |
| M23 | 错误处理与降级 | M9-3 | todo | 缺资产/断网/超时的降级路径；测试 ≥3 |
| M24 | 无障碍基础 | M14 | todo | 键盘可达/对比度/焦点；测试 ≥2 |

## Phase 3 · 基础设施（M25–M29）

| ID | 模块 | 依赖 | 状态 | 验收标准 |
|---|---|---|---|---|
| M25 | world.lock 闭包 | M10 | todo | 世界钉死资产版本；一键复现；测试 ≥3 |
| M26 | 版本降级 | M25 | todo | 缺资产五级降级（exact/stale/alias/占位/隐藏）；测试 ≥3 |
| M27 | 离线模式 | M9-1 | todo | 断网可看已缓存地块；测试 ≥2 |
| M28 | 导入导出 | M9-1 | todo | JSON/分享链接；测试 ≥2 |
| M29 | 后端适配层 | M9-3 | todo | 本地 mock 与真实后端同一接口；测试 ≥3 |

## Phase 4 · 世界内容（M30–M33）

| ID | 模块 | 依赖 | 状态 | 验收标准 |
|---|---|---|---|---|
| M30 | 官方样板街区 ×3 | M4 | todo | 3 个完整 8×8 街区（骨架+地标+预留地块）；可加载 |
| M31 | 地块圣经卡 | M2 | todo | 每类地块一张卡（允许/禁止/必带3痕迹）做成校验输入；测试 ≥3 |
| M32 | 视觉公理表 | M31 | todo | 色板/磨损/光源白名单；越界资产降级；测试 ≥2 |
| M33 | 前任痕迹生成 | M13 | todo | 读年轮自动放旧物件；测试 ≥2 |

## Phase 5 · 实验与度量（M34–M36）

| ID | 模块 | 依赖 | 状态 | 验收标准 |
|---|---|---|---|---|
| M34 | A/B 埋点 | M14,M16 | todo | 门牌/校验返修两组实验开关+统计；测试 ≥2 |
| M35 | 首块计时器 | M4 | todo | 从进入到提交的计时与漏斗；测试 ≥2 |
| M36 | 反馈收集 | M18 | todo | 点赞/举报/文字反馈入口；测试 ≥2 |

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
| M37 | 资产：4 件体素入库 + 图集重打包 | M1 | todo | registry 补 art{w,h,anchor}，render-voxel 重出 atlas；断言：atlas.json 覆盖≥8 件且 checkpoint 绿 |
| M38 | 资产：相机对照图（56° vs 40°）定视角 | M37 | todo | 同一批模型两种 pitch 各出一张 sheet；断言：两张图存在 + PROCESS-LEDGER 记一行决策 |
| M39 | 生成器：cli/gen-plot.mjs 单块生成 | M1 | todo | --seed/--at/--out/--check；断言：同 seed 字节一致 + 过机检 |
| M40 | 生成器：区域 manifest + 2×2 扇区 shard | M39 | todo | 按 streamer 扇区切分；断言：每块在 manifest 恰好出现一次 |
| M41 | 生成器：--resume 断点续跑 | M40 | todo | 每 shard 写 .state.json，tmp→rename 原子写；断言：中断后续跑 hash 与不间断一致 |
| M42 | 契约：schema 子集校验（required/additionalProperties/enum/maximum） | M1 | todo | validate-plot 先过 schema 再跑规则；断言：3 条坏例变红 |
| M43 | 契约：origin 唯一 + 64 网格重叠即错（J204） | M2 | todo | 断言：同 origin、重叠坐标各一条 bad 用例 |
| M44 | 判据：run-all 输出 .results.json，judge 只读它 | M2 | todo | 断言：删一条用例后 judge 必红（不再靠正则读中文） |
| M45 | UI：抽 core-pure.js（roomDoorZones/roomFreeAt/snapshot/canPlace） | M3 | todo | 断言：node 侧可直接测房间门净空与撤销快照（≥5 条） |
| M46 | UI：手持/选中收敛为 selectReducer | M45 | todo | 断言：hold/pickObject/cancel 三态互斥（≥3 条） |
| M47 | 无障碍：卡片/边/配色改 button + canvas tabindex + 模态焦点锁 | M3 | todo | 断言：Tab 可完成选件与放置（人工 checklist 1 条 + DOM 结构断言） |
| M48 | 触屏：pointerup 放置 + 双指缩放 + 820px 抽屉化 | M3 | todo | 断言：390px 宽不塌（截图）+ 多指不落件（isPrimary 已有，补 8px 阈值） |
| M49 | 持久化：自建资产 dataURL 随存档回灌 | M7 | todo | 断言：刷新后自建资产与其摆件仍在 |
| M50 | 性能：首屏 fit 去重 + 渐变移 CSS | M3 | todo | 断言：首屏 draw ≤2 次（打点计数） |
| M51 | 流程：meta-retro + pin 接进 LoopGuard（每 5 轮自动复盘） | M2 | todo | 断言：R30 自动产出 META-RETRO-R30.md |

### M17 第 26 轮记录（2026-12-03 · judge-fail 后人工修测试）
- 产出：demo/js/plot-timeline-axis.js（轴模型：会话切分/按天聚合/≤8 刻度/点位/自检）、test/unit/plot-timeline-axis.mjs（149 断言）、index.html + ui.js + css 接线
- judge 判 fail 的真因是**测试自己写错**：eq(条件, 用例名) 把用例名当期望值，布尔条件永远判红（2 条）
- 修法：改成 ok(条件, 用例名)；修完全量 26 组绿
- 教训入台账：布尔断言一律 ok()；eq() 第二参是期望值，不是说明文字
- 被回滚过：worker judge-fail 后 restore 会删掉未提交的新文件，用 git checkout HEAD -- <files> 即可恢复


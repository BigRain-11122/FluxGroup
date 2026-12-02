# UGC 模块队列

> 唯一真相源。状态：todo / doing / done / partial / parked
> 每轮取第一个 `todo` 且依赖满足的模块。依赖状态为 done 或 partial 即可放行。

| ID | 模块 | 依赖 | 状态 | 验收标准 |
|---|---|---|---|---|
| M0 | 战略与架构 | - | done | 4 份文档齐（战略/阶梯/未来/平台架构） |
| M1 | 数据契约 | M0 | done | plot.schema + assets.registry，字段冻结 |
| M2 | 校验引擎 | M1 | done | 规则插件 4 类 + 17 用例全绿 |
| M3 | 编辑器核心 | M1 | partial | 渲染/放置/撤销/缩放/世界视图；待补：选中、复制、变体 |
| M4 | L0 小屋 | M3 | done | 8m 房间 + 家具摆放 + 出门到地块；3 分钟建成 |
| M5 | 世界视图瓦片化 | M3 | todo | 1000 地块流畅；LOD 四级；视口裁剪 |
| M6 | 提交与流转 | M2 | todo | 状态机 draft→checking→reviewing→live；幂等；禁跳级 |
| M7 | 资产管线 | M1 | todo | 提示词→生成→后处理→机检→入册；资产护照 |
| M8 | 年轮与门 | M6 | todo | 地块时间线；Portal 契约（为世界网络预留） |
| M9 | 后端 API | M6 | todo | CRUD + 版本 + 锁 + 校验服务；单机可跑 |
| M10 | 分发与版本协商 | M7,M8 | todo | manifest + 五级降级 + 增量包 |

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


# 硅基世界（FluxVerse）ctx：仓库理解 v1

> 2026-12-03 · 读自 `BigRain-11122/FluxVerse` main@`5550037`（1413 文件 / 191.8MB）
> **读了什么**：README、DESIGN.md 全文、CityWeb/README.md、subsidiaries/cph4/docs/design/fluxverse-protocol-draft.md、
> schema/events-registry.json（结构），以及整棵目录树。
> **没读什么**：`TECH.md`（2.3MB，日志型白皮书，需分段精读）、`subsidiaries/cph4/docs/` 545 个文件（64MB）、
> `archive/`（44MB 封存件）。上述未读部分不含"UGC 接缝"的新事实，但 TECH §九 backlog 是
> 任务唯一权威——要排产时必须精读。
> 网络说明：git 协议与 codeload 直连都会挂（5 分钟无输出），改用 GitHub contents/trees API 取件。

---

## 一、这个仓是什么（一句话）

**FluxVerse = 对标现实世界的赛博未来城**：一具「活的超体」——
脑塔（集团/CEO 中枢）在正中心，三条神经主干道辐射 GAME/QUANT/MEDIA 三城，
街道机器人=机队 AI，git commit=信使回塔，**每一个城市表现必须对应一次真实 AI 行为（禁装饰性动画）**。

三层构成：**骨架**（真实上海地理：白玉兰=脑塔、陆家嘴=子公司集群、黄浦江=三流数据道）+
**血肉**（真实实况：昼夜/天气/行情/AI 行为/令牌）+ **皮相**（视觉风格）。

## 二、现役技术面（这是最容易踩错的地方）

| 项 | 现状（main） |
|---|---|
| 渲染 | **three.js**，工程 `CityWeb/`（2026-11-26 CEO 令切换；旧 Unity `City3D/` 与 2D `City/` 已删除，git 可考古） |
| 交付 | `CityWeb/dist/index.html` **双击即开、零服务器**；每 10 分钟整页重载 |
| 数据 | `world/world-state.json` + `world-public/city-snapshot.json` → `tools/export-city-data.ps1` 白名单投影 → `dist/city-data.js`（file:// 友好） |
| 几何 | **全程序化几何 + InstancedMesh + 共享材质**；路线定谳「轻量化=正身」 |
| 资产 | **禁接外部模型资产**（Synty / GLB / 云端生成一律不入）；旧模型库封存于 `archive/City3D-staging/`（SEAL.md 封存单） |
| 诚实 | 无 `city-data.js` 时降级演示数据并打 **DEMO 徽**——假数据永不冒充实况 |

## 三、数据协议 v0.1（UGC 要接的就是它）

- `world-state.json`：protocol / ts_utc / zones[]（gaming·quant·media，含 activity）/
  fleet[]（机器/id/cores/online/current_task）/ tasks[] / flows[] / products[] /
  governance（CEO 待办、进化轮）/ history（commits_total…）
- `world-events.jsonl`：一行一事件 `{ts_utc,type,actor,repo,zone,summary,data?}`，
  15 类：COMMIT / PUSH·PULL / TASK_CLAIM·DONE / HEARTBEAT / OS_TICK_* / GATE_PASS·BLOCK /
  EVOLUTION_PROPOSE·LAW / CEO_ORDER / DEPLOY / CONTENT_PUBLISH / MACHINE_JOIN·RETIRE /
  LINE_OPEN·CLOSE / TRANSFER
- 实时性：本机秒级（file watch），异机 10min（git 轮询）
- 脱敏：L1 只含 id/状态/摘要；L2 行为总线禁 prompt/文件内容/密钥；公开面再滤仓位/财务/机队代号

## 四、UGC 与它的三个接缝（这是我这轮真正要产出的判断）

1. **空间接缝**：城市是「一核一环三城一网」，UGC 是「64m 地块网格拼装」。
   两者可以叠：**地块 = 街区级单元**，挂到 `zones[]` 下面；`origin{x,z}` 直接对位城市平面坐标。
   需要补的只有一条：地块 id 要能反查到 zone（`city-01` → `gaming` 之类），协议里加一个可选字段即可。
2. **事件接缝**：我们的「提交 → 机检 → 上线」天然对应 `GATE_PASS/GATE_BLOCK` 与 `DEPLOY/LINE_*`；
   「年轮」对应 `COMMIT`；「订单板派单/领单」对应 `TASK_CLAIM/TASK_DONE`。
   **不需要新事件族**，只要把我们的状态机映射到已有 15 类上（这是零改动接入）。
3. **分发接缝**：`world-public/city-snapshot.json` 是「参观面晋升门」。UGC 上线件要出现在城里，
   就必须经过 `export-city-data.ps1` 的白名单投影——这就是我们要对齐的出口，而不是自己另开一条。

## 五、四个硬冲突（**不自作主张，报给你拍板**）

| # | 冲突 | 两边原话/事实 | 影响 |
|---|---|---|---|
| 1 | **资产形态** | CityWeb：「轻量化=正身，**禁接外部模型资产**（Synty/GLB/云端生成一律不入）」；我们昨天出了体素图集 PNG + `.meta` | 我们的资产包**现在进不了城**。要么 UGC 改为「程序化几何+参数化」（不出贴图，只出参数），要么 CEO 解禁外部资产 |
| 2 | **视觉风格** | DESIGN §九：**1 号「高清赛博像素」定案**（CEO 2026-09-23 三裁决）；你昨天对我说：**不要像素风，做高清风格化 2D 体素** | 城市皮相与 UGC 资产皮相可能不一致；也可能你要的是「城=像素底图，UGC 道具=体素」，需一句话确认 |
| 3 | **技术底盘** | main：**three.js**（2026-11-26 令，Unity 已删）；你昨天：**基于团结引擎的技术底座** | 若 UGC 走团结，则它与城市本体（three.js）是两套运行时；若统一到团结，则 CityWeb 需回迁（与 11-26 令冲突） |
| 4 | **世界形态** | 城=真实地理镜像（白玉兰/陆家嘴）；UGC=64m 网格拼装世界 | 需要定「地块网格是城市底图的一层，还是独立于城市的另一个世界」 |

## 六、我的建议（不改城市本体，先做适配层）

1. **先做「零冲突接入」的三件事**（都不碰 CityWeb）：
   - 地块 → zone 的映射字段（`plot.zone` 可选，缺省不校验，符合"契约只增不减"）；
   - 状态机 → 15 类事件的映射表（纯文档+一个 `tools/emit-world-events.mjs` 生成器）；
   - 上线件导出对齐 `world-public/city-snapshot.json` 的形状（而不是自造 manifest）。
2. **资产形态等冲突 1 拍板再动**：如果坚持"禁外部资产"，我们的体素包就转为
   「几何参数生成器」（体素模型 → 参数 → CityWeb 侧 InstancedMesh 复现），图集只做编辑器预览用。
3. **冲突 2/3 需要你一句话**，因为是方向级：我列了选项但没替你选。

## 七、这条理解对现有 UGC 工作的影响

- 我们做的「地块网格 + 边契约 + 机检 + 流转」在城市体系里是**街区级内容层**，位置是对的；
- 我们的 `world-events.jsonl` 式思路与它同源（都是 append-only 事件流），接得上；
- 但**资产的落点必须重定**——现在这套 atlas/meta 是按团结导入做的，若 CityWeb 路线不变，
  它只能当"编辑器预览资产"，不能进城市。

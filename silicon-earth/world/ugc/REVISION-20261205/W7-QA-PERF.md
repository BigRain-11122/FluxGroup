# W7 QA / 性能席报告（2026-12-06）

> 授权：job 19。写集仅 `silicon-earth/world/ugc/test/integration/**` 与本报告。未改 `tools/verify-pin.mjs`、`tools/judge.mjs`、`silicon-earth/docs/DECISIONS.md`、`m-a4-engine`。
> 证据原则：机器输出优先；`NOT ASSESSED`/`MISSING` 不算通过；不用功能数量汇报进度；性能不编数字。

## 一、落地的 integration 入口（8 个，均已实跑）

入口位于 `silicon-earth/world/ugc/test/integration/`，共享零依赖 harness `lib/harness.mjs`（四态 PASS / FAIL / NOT_ASSESSED / MISSING，逐条写入 `test/integration/results/<name>.json`）。

| 文件 | 覆盖 |
|---|---|
| `d20-cross-block.mjs` | D20 ①跨块高程/路沿 ②跨块单实例 ⑤换件结构不变 |
| `d20-walk-loadorder.mjs` | D20 ③通行（0.5m 格 BFS）④加载顺序/重开存档/整笔撤销重做 |
| `d21-asset-intake.mjs` | D21 ①资产入库（复用 asset-check 33 项 + 目录/修订/能力交叉） |
| `d21-edit-transaction.mjs` | D21 ②编辑事务（补丁、连续铺路、逐笔哈希、锁版契约） |
| `d21-preview-walk.mjs` | D21 ③数据层试走、锚点对齐、净空冲突定位 |
| `d21-catalog-publish.mjs` | D21 ④目录与旧修订 |
| `d21-scale.mjs` | D21 ⑤规模（32 块网格、摘要复算、重建范围） |
| `a1-a10-evidence.mjs` | D16 A1–A10 证据探针 |

### 实跑结果（2026-12-06，Node v24.21.0，逐文件 `node test/integration/<name>.mjs`）

| 入口 | PASS | FAIL | NOT ASSESSED | MISSING | 退出码 |
|---|---:|---:|---:|---:|---:|
| a1-a10-evidence | 0 | 0 | 3 | 7 | 0 |
| d20-cross-block | 6 | **1** | 1 | 0 | 1 |
| d20-walk-loadorder | 6 | 0 | 1 | 0 | 0 |
| d21-asset-intake | 4 | 0 | 1 | 0 | 0 |
| d21-catalog-publish | 2 | 0 | 1 | 1 | 0 |
| d21-edit-transaction | 4 | 0 | 2 | 0 | 0 |
| d21-preview-walk | 4 | 0 | 1 | 0 | 0 |
| d21-scale | 3 | 0 | 2 | 0 | 0 |
| **合计** | **29** | **1** | **12** | **8** | 1 组红 |

机器回执：`test/integration/results/*.json`（schema `ugc.integration/1`）。

## 二、D20 五项判定

| 项 | 结论 | 证据 |
|---|---|---|
| ①相邻块高程与路沿对上 | **PASS（数据层）** | 1300 个共享边界顶点逐位相等、失配 0；路沿 150mm = `fixtures.curbHeightM`；asphalt/curb-stone 实际落块 |
| ②跨块建筑单实例 | **PASS（数据层）** | `bld-01` 仅 1 个实例，`b3_0`/`b4_0` 各引用一次；足迹 x=42–60m 跨 48m 地块边界 |
| ③居民沿路到门口并穿雨棚 | **PASS（数据层）** / 引擎 NOT ASSESSED | BFS 起点→门 60 格、门→雨棚下方 3 格；建筑内不可走格 >0、门洞可走 |
| ④换加载顺序/重开存档 | **PASS（数据层）** / 引擎 NOT ASSESSED | 三种读盘顺序 + JSON 往返，规范坐标序摘要恒为 `969fb7fc…`；4 笔撤销/重做逐笔对齐 `history.states[0..4]` |
| ⑤换雨棚后结构不变 | **结构 PASS / 材质落块 FAIL / 引擎 NOT ASSESSED** | 重算摘要 = `swap.before` = `swap.after` = `finalHash`；但 `swap.materials` 声明 `sidewalk-basalt`，落块 surfaces 中只出现 `sidewalk-slate` → `D20-5b` FAIL。该样板的换件只声明、未落地，不能算换件验完 |

## 三、D21 五步判定

| 步 | 结论 | 证据 |
|---|---|---|
| ①资产入库 | **PASS（Node 侧）** / 团结可加载 NOT ASSESSED | asset-check 33/33、rc=0；五类几何字段齐全；ID 唯一、目录覆盖、wall-facade v1 可解析；`service.repair` 能力与 service 锚点齐全 |
| ②编辑事务 | **PASS（数据层）** / 越权回滚 NOT ASSESSED | 4 笔补丁 from/to 与 blockCount 自洽；路线 0→96m 跨地块两侧均有 asphalt；逐笔 undo/redo 哈希对齐；placement schema 具 locked/work.digest/owner/state |
| ③预览试走 | **PASS（数据层）** / 实机 NOT ASSESSED | 门/雨棚锚点同 x/z 且雨棚高于门洞；walkable 上沿 2.6m ≥ 门高 2.2m，solid/install 在其上；测试货架与 bench clearance 相交可定位 |
| ④目录与发布 | **目录 PASS / 发布 NOT ASSESSED / 两布局缺** | 目录覆盖 5 资产；实例锁 v1 而目录最新 v2 且 v1 在册；`samples/repair-shop/layouts`、`examples/pkg` 不存在 → `D21-4c` MISSING |
| ⑤规模验证 | **数据 PASS / 性能 NOT ASSESSED** | 32 块，heights 625/块、walkable/surfaces 576/块；摘要复算一致；四笔重建块数可枚举；多地块压力延至 M2 |

## 四、A1–A10 证据表（缺的标缺）

| 项 | 状态 | 证据 / 缺失 |
|---|---|---|
| A1 包自检 rc=0 | **缺** | `build/win64/FluxStreet.exe` 不存在 |
| A2 只有一份真人存档 | **缺** | 包与存档清单不存在；module data day-573 不是真人存档 |
| A3 外部工坊入口关闭 | **缺** | 无 build 配置/meta.json.saveCount，仅文档口径 |
| A4 随包内容 ≥2 件 | **缺** | `examples/pkg` 不存在；现有两份是 art-sample，非 `flux.ugc-package/1` |
| A5 三进三出 | **缺** | 无 `tools/session.mjs`、脚本输入与回执 |
| A6 live/operate/create | **缺** | 无会话回执；events.jsonl 无模式字段 |
| A7 离线 tick 与墙钟 | **NOT ASSESSED（缺回执）** | `silicon-earth/modules/m-w2-clock/data/events.jsonl` 573 行/末日 day=573，offline 标记 0 条；无墙钟对照 |
| A8 自主处置 + reason.chain | **NOT ASSESSED（缺三处留痕）** | people.json/memory.json 在盘，reason.chain 命中 0；无同一动作跨系统对照 |
| A9 需求→试用→回馈 + 拒绝样本 | **缺** | 无 works.json、adoption 回执、refused 样本 |
| A10 plan.json 派生 | **NOT ASSESSED（缺派生证据）** | 仅找到 `silicon-earth/PLAN.json` 同名文件，无第三次进入时派生日志 |

探针组退出码 0 只表示探针跑完；0 项 PASS，不得读作 A1–A10 通过。

## 五、性能：NOT ASSESSED + 捕获计划（不编数字）

**结论：NOT ASSESSED。** 本机无 Unity/团结 Profiler 采样、无 `subsidiaries/cph4/docs/engine-reference/unity/VERSION.md`、无 build、无实机会话。测试运行耗时不是帧时间/显存，禁止换算或充当性能结论。

捕获计划（需主代理/引擎席执行，本席不代跑）：
1. 先补 `VERSION.md` 与版本钉证据，确定 t17 要求 / t15 实装差异；否则任何采样不可比。
2. 在团结工程打开同一 96×48 样板，Profiler 开 `Deep Profile` 关闭、启 CPU/GPU/Memory/Renderer 模块；预热 60s 后连续采集 300s，导出 `.data`。
3. 记录指标（只记录实测值，不预填）：平均/P95/P99 帧时间、GPU 时间、draw calls、setpass、三角面、纹理/网格内存、GC 分配峰值；场景为 32 块全载与按 12m 块卸载重载两种。
4. 记录重建范围：每笔编辑受影响块数（现已有 `stages[].blockCount`）与引擎侧实测重建耗时，二者分开陈列。
5. 三次重复取中位数；同一构建、同一分辨率 16:9、定版机位 ortho13/55°/25°、PPU96；任何机位变更先重算 `cameraDigest`。
6. 证据物：`.data` 原文件、截图、构建 SHA、命令与 rc、采样时间窗；缺任一则不进判定。

## 六、覆盖不变与接线说明

- 实跑 `node tools/judge.mjs --json --level unit`：`total=63`、`unitGroups=63`、`cases=45`、`unitFiles=62`。新增 integration 未改 unit 组数、未改 `suite-baseline.json`、未改规则用例数 → **63 组覆盖未降低**。
- 前置状态为既有失败，非本次新增造成：`node tools/verify-pin.mjs` rc=1（`CHANGED tools/silicon_channels.py`，pin.json 记 `ef3c…`、本盘 `06e3…`）；`pin-coverage.mjs` FAIL；judge verdict=FAIL / pinOk=false / testOk=false；契约 `added` 7 条（plot.schema.json doorplate.likes / zone）。本席按权限未修 pin、未 `--update`，也未写 PROCESS-LEDGER。
- **接线**：`test/run-all.mjs` 已按 `block|milestone` 自动扫描 `test/integration/*.mjs`，本次 8 入口无需改 runner 即可被 judge 收集；`unit` 层不含它们，符合分层设计。`lib/` 与 `results/` 子目录不会被扫描。
- **需主代理决定**：是否把 `--level block` 纳入常规门禁/CI；是否把 `test/integration/lib/harness.mjs` 纳入 `verify-pin` 的 STATIC 列表（纳入后必须走 checkpoint + `--update` + PROCESS-LEDGER 流程，本席未动）；是否把 `D20-5b` 的材质缺口派单给资产席补 `sidewalk-basalt` 落块；以及是否修复既有 pin 漂移。
- 运行 `judge` 会由 runner 重写生成物 `test/.results.json`（既有文件），未改任何被禁止的判据源码。

## 七、边界

未做引擎编译、实机试走、Profiler 采样、发布与真人验收；未改 DECISIONS / judge / verify-pin / m-a4-engine / 契约 / 基线。所有引擎相关项保持 NOT ASSESSED，所有缺件项标缺。

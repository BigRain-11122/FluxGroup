# L7 范围与节奏 · 7×24 上线路线报告（2026-12-05）

> 席位：L7 范围与估时席（scope-check + estimate）。**只研究与写报告，不改代码、不改契约、不改裁决**。
> 口径：D13 / D16 / D22 / D23 + GOVERNANCE-7X24-v1 §〇 六条上线判据；M1 验收主体 = PLAN-v2 P0–P5 + D16 A1–A10（D22 裁决 C）。
> 证据原则：**agent 报告不算证据；未提交不算做过；NOT ASSESSED 不算通过；禁止用功能数量汇报进度**。本报告只报机器命令输出、文件回执、digest、commit 与停线标志。
> 来源：`silicon-earth/{DECISIONS.md D13/D22/D23, ROADMAP.md, GOVERNANCE-7X24-v1.md, STATUS.md}`、`silicon-earth/world/ugc/work/plan/PLAN-v2.md`、`silicon-earth/world/ugc/work/loop/QUEUE.md`、`REVISION-20261205/{PANEL-VERDICT.md, ART-OPT-REPAIR-SHOP-20261205.md}`、`silicon-earth/world/ugc/ART-PIPELINE-v1.md`。

---

## 一、可比分母下的 bloat 量化

### 1.1 分母判定（先判可比，再算数）

| 候选分母 | 基线能否枚举 | 当前态能否读出 | 是否可比 | 处置 |
|---|---|---|---|---|
| **PLAN-v2 P0–P5（D22 指定的 M1 主体）** | 能：6 个里程碑，P0–P4 计划 0.5/1/1.5/1/1 天，P5 为真人 30 分钟 | **不能**。三份 UGC 契约 schema 在盘，但 `pkg-check.mjs`、`test/unit/pkg-contract.mjs`、`examples/pkg/`、`tools/session.mjs`、`receipts/accept-first-street.json`、`build/win64/` 均不存在；PLAN-v2 §7 进度板仍为 P0「进行中 / 证据—」；PANEL-VERDICT 记「P0–P5 零验收回执」 | **否** | **NOT ASSESSED** |
| **QUEUE.md M0–M85（参考清单）** | 能枚举行数，但 D17 明示该表「降为参考清单，不再是排产依据」，D22 进一步 parked M61–M85 | 盘面 92 行：55 done、21 `parked（D22）`、1 `parked`、11 行状态列粘连（M45–M57、M54 等）、3 partial、1 doing | **否**：编辑期模块 taxonomy ≠ M1 验收 taxonomy | 只作**范围清单**陈列，**不计入 bloat 分数** |

**Scope Verdict: NOT ASSESSED**
Net change: **NOT ASSESSED** — 基线 P0–P5 可读，但同一分母下的当前实现态不可从已提交证据读出；QUEUE 分母与 M1 不同 taxonomy（D17 起仅为参考），用它算出的任何百分比都是假百分比。

> 明确禁止的读法：不写「原 6 项 / 当前 0 项 / 0% / −100%」。零回执证明的是**没有可验据**，不是「范围没变」也不是「范围清零」。
> 使其可评估的条件：P0–P5 每一步都产出「commit + 命令 + 退出码 + 输出回执」后，对同一 P0–P5 分母重跑；或对 D18–D21 单独立一份基线清单再单独量化。对现有输入重跑只会重复同一个不可评估结论。

### 1.2 范围清单（陈列，不作为进度）

**QUEUE 现状（描述性计数，非进度、非 bloat 分数）**

- `M61–M85` 共 25 行：**21 行 `parked（D22）`**（M62/63/64/66/67/68/69/70/71/74/75/76/77/78/79/80/81/82/83/84/85），1 行 `parked` 未带 D22 标记（M65），3 行 `done`（M61/M72/M73，按 D17 仅为参考，不得充当 M1 证据）。
- `M45–M57` 区间 11 行状态列与验收列粘连（如 `parked45 断言…`），机读状态不可靠；**不据此类行计算比例**，需人工归位后才可机检。
- 其余为旧编辑期模块。**按 D17/D22，以上全部不进入 M1 排产分母。**

**相对 PLAN-v2 的增项（须被承认与记账）**

| 增项 | 来源 | 时间 | 是否必要 | 量级 | 判据 |
|---|---|---|---|---|---|
| D18–D21 参数源 / 单位表 / 两份样板 / `art_world_check.py` / `asset-check` 33 项 | D18–D21，D22 降级为「可验件底座」 | 2026-12-04 | 是（P2 落位前置） | subsidiaries/cph4/tools/asset_index.py | 16/16 PASS、33/33 PASS、digest `db601ffa…` 已记录 |
| R0 判据可信 + R1–R4 机位/默认值/基线修复 | PANEL-VERDICT §六 | 2026-12-05 | 是（零假绿前置） | subsidiaries/cph4/tools/asset_index.py | `verify-pin` rc=0、`judge unit` PASS/pinOk=true/62 组、变异判据被 BLOCK |
| L4 `UgcPackageLoader.cs` / `PlacementComposer.cs` / `SiliconCameraRig.cs` 接口骨架 | 当前工作树 | 2026-12-05 23:55 起 | 是（T 门必需） | subsidiaries/cph4/tools/asset_index.py | **未提交**；文件头自述「interfaces only, NOT compiled/verified」；C# 版本 API NOT ASSESSED |
| 三条美术管线试验（HY3D 报价 / Blender PBR / ComfyUI 通道链） | STATUS §三条美术管线实测 | 2026-12-05 | 否（候选，不是 M1） | S–M | 均未过 G3/G4；HY3D >500 积分闸未确认 |
| `GOVERNANCE-7X24-v1.md` 常设制度 | CEO 授权 | 2026-12-05 | 是（流程，不是产品范围） | S | 心跳/同步/日审/周省/停线已落文 |

**从 M1 候选池移除（不是从 PLAN-v2 基线删除）**

| 移除项 | 依据 | 影响 |
|---|---|---|
| M61–M85 中 21 项 `parked（D22）` | D22 §3 | 四工具编辑器、破碎/动画/AI 皮肤桥、多地块压力测试等不得进 M1 关键路径 |
| 16 套件全量重烘 | D22 §4⑤ | R5 只重烘 P2 实际要加载的资产；当前证据需求为 P0 两件样例包 |
| D20 四工具编辑器 / 96×48 双地块连续建造样板 | D22 §3 延后至 M2 有止损数据后 | M1 只保留 art-world-v1 可验件底座，不新建编辑器功能 |

### 1.3 风险读数（非进度）

- **Schedule Risk: High** — 硬阻断 L2 权威运行时数据本机零备份（D2 不进 git）；引擎版本钉 t17 与实装 t15 不符、VERSION.md 缺失。
- **Quality Risk: High** — pin 前置刚修复；判据曾可被改绿；C# 解析器/版本 API 未定；资产证据存在口径冲突（见 §2.5）。
- **Integration Risk: High** — 「屏幕世界 = 权威世界」尚未有任一工程内证据；A4/FS 相机均不在 D18 基线；加载器骨架未编译。

---

## 二、三档估时

### 2.1 假设与边界

1. **D0 = L2 权威运行时数据从他机/备份恢复并验证的当日**。在此之前 R5 保持 BLOCK；**数据永久不可恢复时整体无有效估时（NOT ASSESSED）**，任何天数都不成立。
2. 禁止以 `world_ops.py scaffold + engine.py 1` 造 day-1 世界充数（D22 前置事实）。
3. 1 天 = 一个可执行工作日；**最小格 0.5 天**，小时级精度视为伪精度。
4. 不含真金等待：HY3D ~1200 积分 >500 闸，未获 CEO 明确确认，不进任何档位。
5. 无 sprint velocity 历史可校准；PANEL-VERDICT 的 7/11/18 天是**同一上下文的先前估值**，本报告复现其量级但**不是独立标定**。

### 2.2 分解（半天粒度）

| # | 步骤 | 乐观 | 预期 | 悲观 | 关键假设 |
|---|---|---:|---:|---:|---|
| 1 | G0 判据可信回归（pin 归一化 + 变异测试） | 0.5 | 0.5 | 1.0 | 已有 R0 结果可直接复跑并提交 |
| 2 | L2 权威运行时数据恢复 + 原序重建（无手搓） | 0.5 | 1.5 | 3.0 | 备份可读；需 `cli.py merge → engine.py → settle.py → region_view.py` |
| 3 | P0 契约冻结 + `pkg-check.mjs` + 两件样例包 + ≥40 断言 | 1.0 | 1.5 | 2.0 | 三份 schema 已在盘；缺校验器与样例包 |
| 4 | P1 确定性世界核 + 离线 tick + `reason.chain` | 1.0 | 1.5 | 3.0 | Node 最小核可按 PLAN-v2 落地 |
| 5 | P2 引擎基线 + Loader/Composer 编译 + T 门 | 1.5 | 2.5 | 4.0 | 版本钉/解析器确定；否则整档上移 |
| 6 | P3 三进三出 + `plan.json` 派生 + A5/A6/A7/A10 | 1.0 | 1.5 | 2.0 | 三脚本可回放 |
| 7 | P4 Win64 构建 + selftest + 无外部端点 | 0.5 | 1.0 | 1.5 | batchmode 可跑 |
| 8 | P5 真人 30 分钟验收 | 0.5 | 0.5 | 0.5 | 存档/事件回执齐备 |
| 9 | 性能实测 + 证据分级 + 群审落板 | 0.5 | 0.5 | 1.0 | 帧时间/显存为实测而非估算 |
| | **合计** | **7.0 天** | **11.0 天** | **18.0 天** | |

**推荐预算：11.0 天（D0 起算，且 L2 恢复成功）**
**置信度：Low** — ①核心依赖 L2 不受本席控制；②引擎版本 API 全部 NOT ASSESSED，P2 骨架未编译；③无历史速度可校准；④资产证据口径互相矛盾（§2.5）。区间两端差异大，按 skill 规则先做 **0.5 天限时 spike**：L2 恢复可行性 + 引擎版本 pin/解析器选型，再是否承诺 11 天。

### 2.3 情景说明

| 档 | 成立条件 |
|---|---|
| 乐观 7.0 | 备份当天恢复；A4/FS 相机按 D18 一次改对；加载器骨架直接编译通过；无需重烘 |
| 预期 11.0 | 备份 1–2 天内找到；P2 经历一轮解析/导入返工；A1–A10 一轮复核通过 |
| 悲观 18.0 | 备份跨机协调 3 天；版本钉与 API 需重建；P1/P2 各一轮重做；性能/显存触发分档压缩 |

### 2.4 风险与依赖

| 风险 / 依赖 | 可能性 | 影响 | 缓解 |
|---|---|---|---|
| L2 权威数据不可恢复 | 中 | **整体不可估**，M1 无历史厚度 | 跨机/备份搜索；禁止造 day1 |
| 引擎版本未钉（t17 要求 / t15 实装 / VERSION.md 缺失） | 高 | P2 及性能判据 NOT ASSESSED | 先补版本证据再编译 |
| 判据假绿复发 | 中 | 所有绿灯失效 | G0 前置 + 变异判据常驻 |
| 资产证据口径冲突 | 高 | G3/G4 无法定论 | 复算并统一到单一参数源 |
| 未提交产物被当成进度 | 高 | 看板假绿 | commit_sha 字段强制 |

### 2.5 三条美术管线实测（作为范围证据，不作为完成度）

| 路线 | 实测记录 | 对 M1 的含义 |
|---|---|---|
| ① HY 3D（参考图→标准视角→AI 3D/PBR） | 工具报价 ~1200 积分，超 500 闸，任务未创建 | **停**：未获 CEO 确认不得调用；不进估时 |
| ② Blender 5.1 + PBR（SP 未安装） | 无头实跑 GLB 13,884 B + albedo/normal/roughness/AO 四张烘焙图 | 本地 PBR 可行，但未过 G3/G4，不是 Work；仅候选工艺 |
| ③ 本地 ComfyUI → 通道图 | 生图 30.2 s/1152²；RMBG 18.5 s；STATUS 记 190 色 RGBA；depth/normal 预处理器作业挂住未出图 | 候选可产，通道链未通，不能进 G3/G4 |

- 口径冲突须记：`ART-PIPELINE-v1` 记后处理「量化 55 色、候选闸 PASS」，`STATUS.md` 记「190 色 RGBA」；两者未在报告中桥接为同一资产，故 G3/G4 均判 **NOT ASSESSED**，不得取任一色数作通过结论。
- 云端二版概念图（`repair-shop-optimized-seedream`）：服务实际路由 `doubao-seedream-5-5-261028`（非建议的 Sunburst）；仍有 ~24,858 色、喷笔渐变/烘焙光、夹爪空载、1536² 非 1152²；裁定为**第二版概念图，不是 albedo/交付件**。
- 事实基准：体素原生按构造 IoU=1（`art_world_check` 16/16、digest `db601ffa…`、`asset-check` 33/33）；AI 草模重绘 G3 IoU 0/15（均值 0.385）。**A 轨是唯一能进正式链的主产线**，B/C 仅候选。

---

## 三、到「能上线」的里程碑链（每步证据物）

> 顺序即依赖；前一步证据物未落盘，后一步不得开。所有路径为**应产出**的证据物，标注「已在盘」者除外。

| 步 | 关卡 | 必须产出 / 命令 | 证据物（可复算） | 当前状态 |
|---|---|---|---|---|
| 1 | **G0 判据可信** | `node tools/verify-pin.mjs` rc=0；`node tools/judge.mjs --json --level unit` pinOk=true；变异判据必须 BLOCK | `test/.results.json`、`pin.json`、变异测试输出日志 + commit | R0 已记录；工作树中 72 项改动**未提交**，不计入完成 |
| 2 | **L2 权威世界恢复** | 跨机/备份恢复证明；`cli.py merge → engine.py → settle.py → region_view.py` 原序重建；`world_ops.py validate` rc=0 | 备份来源/时间/hash 记录、`events.jsonl` 天数连续性（历史约 day 685）、校验输出 | **BLOCK**：本机零备份；禁止造 day1 |
| 3 | **P0 契约冻结** | `node tools/pkg-check.mjs examples/pkg/* --json` → 2/2 pass；`node test/run-all.mjs` 全绿；≥40 断言 | 三份 schema（已在盘）、`pkg-check.mjs`、`examples/pkg/memorial-ornament@1.0.0`、`low-power-tool@1.0.0`、digest 清单 | 校验器/样例/单测缺失 |
| 4 | **P1 世界最小核** | `node tools/world-run.mjs --days 30 --seed 7` 两次逐字节相同；`grep -c offline events.jsonl ≥1` | 两次输出 sha256 相等记录、`events.jsonl`、`residents.json`、`works.json`、`reason.chain` 引用真实 worldId/需求 id | 未实现 |
| 5 | **P2 引擎装载（T 门）** | 相机 55/25/ortho13/dist44/PPU96；`UgcPackageLoader`/`PlacementComposer` 编译；`loaded=2, fallback=0` | `subsidiaries/cph4/docs/engine-reference/unity/VERSION.md`、版本钉证明、batchmode 编译日志、`LOADED-packages.png` 实机截图 | 仅**未提交接口骨架**，自述未编译；A4 ortho8/PPU32、FS 60°/PPU192 |
| 6 | **P3 三进三出** | `node tools/session.mjs --script scripts/three-visits.json`；A5/A6/A7/A10 全绿 | `receipts/accept-first-street.json`、`events.jsonl` 摘录、`plan.json{who,next,why}` 派生证据（非手填） | 缺 `session.mjs` 与回执目录 |
| 7 | **P4 Windows 包** | `build/win64/FluxStreet.exe --selftest` rc=0；`workshop.enabled=false`；`strings` 网络端点 0 命中 | exe、`meta.json.saveCount=1`、包内 `packages/` ≥2 件、构建日志 | `build/win64/` 不存在 |
| 8 | **A1–A10 全链验收** | 一个动作三处留痕（事件流 / 某人记忆 / 区域数值）；居民自主处置 + `reason.chain`；`work.demanded→trialed→feedback` + 带 reason 的 `work.refused`；采用锁版 + 证据 digest | 完整回执 JSON + 事件摘录 + 三处留痕对照表 + 拒绝样本 + `adoption` 锁版记录 | 零回执 |
| 9 | **性能与判据收口** | 团结实机帧时间/显存实测（非估算）；G0 复跑；变异测试复跑 | `perf-report` 实测输出、截图、复跑命令；`REVIEW-<date>.md` 六条上线判据逐条过/改/停 | 性能 NOT ASSESSED |
| 10 | **上线判定** | GOVERNANCE §〇 六条判据缺一不可；每条带命令与输出；提交/落盘完成 | 群审落板记录 + commit sha + 六条证据索引 | 未达 |

**贯穿约束**：D23 双定版不改（ortho13 / 48 m 域）；`cameraDigest=sha256:db601ffa…` 若变则两份样板与资产全部失效需重算；交付预览必须回定版机位，pan 承担裁切，不引入默认缩放档。

---

## 四、明确砍单 / 延后清单

### 4.1 立即砍出 M1 关键路径（不再投工）

| 项 | 依据 | 处置 |
|---|---|---|
| M61–M85 中 21 项 `parked（D22）` | D22 §3 | 不得作为排产依据；恢复需 CEO 按翻案条件签字 |
| 四工具编辑器（地形/道路/结构/道具，三层吸附与整笔撤销） | D20 + D22 §3 | 延至 M2 且需止损数据 |
| 96×48 双地块连续建造样板 | D20 + D22 | 同上 |
| 多地块压力测试 / 破碎 / 动画 / AI 皮肤桥 / 产线看板 M82 | D22 §3 | 延至 M2 |
| 16 套件全量重烘 | D22 §4⑤ | 只重烘 P2 实际要加载的资产 |
| B 轨自由 txt2img 作为资产来源 | Reject Checklist FAIL；G3 IoU 0/15 | 只留候选/皮肤参考；不得登记 Work、不得作 A1–A10 证据 |
| HY 3D ~1200 积分任务 | >500 闸未确认 | 停，等 CEO 明确确认 |
| 云端二版概念图转正 | 24,858 色 / 非 1152² / 无 cameraDigest | 仅作概念参考留档，不进资产链 |

### 4.2 延后（M2 有止损数据后再立项）

- 多人共管、云端工坊、经济计费、季节/天气全量、跨域（荒野/室内）——PLAN-v2 §1「不做」。
- D21 五步中的目录与发布、规模验证（步骤④⑤）；D20 集成测试。
- 共享场所 → 本地章程（P6）；两地协作、Steam 首发验证、文明扩展、多平台长期运营（ROADMAP 阶段表）。
- 亚马逊式功能扩张：任何不能回答「是否加强硅基世界/可生长/可参与/映射现实而高于现实」四件套的改动，一律不进本轮。

### 4.3 保留（必要且已有证据）

- `art-world-v1.json` 单一参数源、单位表、`block.schema.json`、`art_world_check.py` 16/16、两份样板、`asset-check` 33/33。
- R0–R4 判据/机位/默认值/基线修复（须提交后才计入完成）。
- PLAN-v2 P0–P5 + D16 A1–A10 = M1 唯一验收主体（D22）。

### 4.4 需 CEO 表态（本席不代决）

1. L2 备份若不可恢复：是否接受「无历史厚度的重造世界」——**接受则等于放弃 D13 宏大目标，需明示翻案**。
2. HY3D 1200 积分（>500 闸）。
3. D23 翻案：是否要求一屏看全 48 m 并承担重算 `cameraDigest` + 重烘代价。

---

## 五、7×24 轮次看板字段与停线条件

### 5.1 看板字段（写入 `silicon-earth/docs/STATUS.md`，一页覆盖写回，不追加散乱日志）

| 字段 | 取值 / 格式 | 校验方式 | 写入者 |
|---|---|---|---|
| `lane_id` | L1–L7 | 与 GOVERNANCE §四车道表一致 | 调度席 |
| `job_id` / `task_id` | 调度系统 id | 可查状态 | 调度席 |
| `owner_seat` / `write_set` | 席位名 + 路径清单 | 一路径一写者、一模块一 owner（D11） | 调度席 |
| `state` | `todo` / `doing` / `blocked` / `evidence-needed` / `done` | 只有 `done` 允许进入下步 | 各车道 |
| `gate_result` | `PASS` / `FAIL` / `NOT ASSESSED` | 对应 G0–G5 / W / A / T 门 | QA 席 |
| `command_and_rc` | 完整命令 + 退出码 + 输出摘要 | 无命令不得写 PASS | 各车道 |
| `evidence_path` | 可复算文件路径（回执/截图/日志） | 路径存在且可复核 | 各车道 |
| `artifact_digest` | `sha256:…` | 与内容/包 digest 一致 | 各车道 |
| `commit_sha` | 已提交 SHA | **空值 = 不算完成**（未提交=没做） | 调度席 |
| `evidence_grade` | A=机器输出+已提交；B=截图+命令；C=人口述（不算证据） | C 级不得推进 | QA 席 |
| `blocked_by` | Dxx / lane id / 外部依赖 | 阻塞须指名 | 各车道 |
| `stop_flag` / `stop_reason` | 0/1 + 原因 | 1 即本轮停并上报 | 任一席 |
| `next_action` | 单条可执行动作 | 不得写「继续推进」 | 各车道 |
| `heartbeat_at` / `last_update_at` | ISO 时间（Asia/Shanghai） | 心跳 ≤15 min；同步 ≤2 h | 调度席 |

### 5.2 每轮强制动作

1. 心跳（15 min）：扫队列/看板/进程/超时，只写状态，不改产物。
2. 同步（2 h）：各车道报「完成/在飞/阻塞/证据路径」，合并回 `STATUS.md`。
3. 日审：输出 `REVIEW-<date>.md`——过/改/停 + 次日派单；周省：翻案与假绿复盘。
4. 每轮先核对门禁快照 → 再更新看板 → **只推进有证据的车道** → 停线条件触发即上报。

### 5.3 停线条件（触发任一，相关车道立即停，不带病运行）

| # | 条件 | 动作 |
|---|---|---|
| S1 | `judge pinOk=false` 或变异判据仍 PASS | 全线停，先修 G0 |
| S2 | 出现 day-1 世界被冒充权威 / 派生文件手写 | L2 与 P1 停，上报 CEO |
| S3 | 真金任务未确认（>500 积分，含 HY3D 1200） | 相关车道停 |
| S4 | 多 runner 对同一镜/同一资产提交 | 相关资产车道停，去重后恢复 |
| S5 | 显存/内存低于闸值 | 生成车道停，转本地零额度批产 |
| S6 | 产物无可复算证据路径（无命令/无输出/无 digest/无 commit） | 该产物不计完成，车道停 |
| S7 | 擅改 ortho13 / 48 m 域 / 引入默认缩放档（D23） | 机位与资产车道停，重算 digest |
| S8 | B 轨/C 轨候选被登记为 Work 或充当 A1–A10 证据 | QA 停线，撤销登记 |
| S9 | 用功能数量（如 done 模块数）汇报进度 | 看板作废，按证据物重写 |
| S10 | L2 仍 BLOCK 却启动 P1/P2/P3 的"先跑起来" | 相关车道停；R5 维持 BLOCK |

---

## 六、边界声明

- 本报告**未复跑**任何门禁命令；引用的 PASS/FAIL 均为文档记录的「最后一次实测」，需在下一轮由 QA 席复跑并带 commit 才算证据。
- 本报告**未修改**任何代码、契约、裁决或 `STATUS.md`；只新增此报告文件。
- 当前工作树在 `silicon-earth` 与 `silicon-earth/world/ugc` 范围有 72 项改动，其中 L4 三个 `.cs` 为未跟踪骨架；按「未提交=没做」，其存在不改变任何关卡状态。
- 任何「M1 已完成」「范围没变」「进度 X%」的说法，在本报告的分母与证据规则下均不成立。

# 计划 v2 —— 首街验收：单机可持续世界

> 立：2026-12-04（bm-b / 车道 codex/ugc-import）
> 取代：`PLAN-v1.md`（其"资产管线 → 引擎美化"骨架继续有效，但**关键路径换靶**）
> 依据：CEO 2026-12-04 指令（UGC 让玩家参与决定硅基社会怎么活；版本/落位/采用三分；评审≠采用；作者提参数、世界算结果；首街验收=单机可持续世界）
> 上位：`silicon-earth/docs/CHARTER.md` v2.0、`DECISIONS.md` D1–D14（**D15–D19 尚未入仓，本文件是把 CEO 口头令落成可执行验收的第一份载体**）

---

## 0. 现实校正（先纠错，再计划）

| 我此前的认知 | 盘上实况（2026-12-04 12:4x 核） | 处置 |
|---|---|---|
| canon 在 `D:\FluxGroup\silicon-earth` | 本机无 D:\FluxGroup；canon 在 **`E:\Flux` 仓库的 `silicon-earth/` 子树**（稀疏未检出，从 `origin/silicon-earth` 读） | 一律 `git show origin/silicon-earth:<path>` 读，不猜路径 |
| DECISIONS 有 D19 | `origin/silicon-earth:silicon-earth/docs/DECISIONS.md` 只到 **D14**（89 行） | D15+ 由总控落；本计划以 CEO 原话为准，不假装已有裁决 |
| 引擎工程 = `silicon-earth/engine` | 实为 **`silicon-earth/modules/m-a4-engine/project`**（团结工程，含 FirstStreet.unity / FirstStreetBuild.cs / RegionView.cs） | 引擎侧一律对准该工程 |
| 已有 `UgcPackageLoader.cs`、`adoption.schema.json`、`ugc-package.schema.json`、`tools/adoption_check.py` | **全部不存在**（四个分支全查过） | 属本计划 P0 新建，不引用不存在的件 |

**结论**：dirty-start 只有一处——工作区有 `silicon-earth/world/ugc/work/sd-lab/queue.json`（runner 在写）与未跟踪 `world/SECOND-LIFE-ARCHITECTURE-v1.md`（他人产物，不碰）。

---

## 1. 验收定义（唯一靶心，逐条机检）

CEO 原话拆成 A1–A9，任何一条不绿即整体不通过：

| # | 验收项 | 机检口径 |
|---|---|---|
| A1 | Windows 可运行包 | `build/win64/FluxStreet.exe` 存在，`--selftest` 退出码 0 |
| A2 | 只开一个真人存档 | 存档目录只有一份 `save/`，`meta.json.saveCount=1` |
| A3 | 外部工坊入口关闭 | 配置 `workshop.enabled=false`，包内无外部下载/上传端点 |
| A4 | 随包内容可用 | 包内 `packages/` 至少 2 件（纪念摆件、低功耗工具），digest 与清单一致 |
| A5 | 三次进入 + 三次回访，同一存档 | `events.jsonl` 中 `player.enter`×3、`player.leave`×3，`saveId` 恒等 |
| A6 | 三次分别体验 安稳生活 / 经营 / 创作 | 三次会话各有一条 `session.intent` 记录（live/operate/create），且触发对应事件 |
| A7 | 离线世界推进 | 相邻两次进入之间 `world.tick` ≥1 批，`tick.source=offline`，且时长与墙钟差一致（±10%）|
| A8 | 居民自主处置 ×1（可追溯） | 事件对：`resident.decide{actor=resident, by=world}` + `effect.applied`，`reason.chain` 非空且每一步引用真实 worldId/需求 id |
| A9 | 作品被需要→试用→回馈 ×1；拒绝样本 ×1 | `work.demanded` → `work.trialed` → `work.feedback` 三事件以同一 `workId` 串联；另有 `work.refused` 带 `reason` |
| A10 | 第三次进入玩家能说"先找谁/接下来做什么/为什么" | 存档内 `plan.json{who,next,why}` 由世界状态派生（非手填），第三次进入时生成 |

**交付物**：可运行包 + 同一存档 + 关键事件回执（`events.jsonl` 摘录 + `receipts/accept-first-street.json`）。

**不做**：多人共管、云端工坊、经济计费、季节/天气全量、跨域（荒野/室内）——全部延后，不占关键路径。

---

## 2. 三分模型（本计划的骨架）

```
作品版本 Work（不可变，内容寻址）
  workId + version + digest + params{声明式参数} + assets{8 通道}
        │
        │  adopt(world)  ← 世界用自己的规则算结果，作者不自报 effects
        ▼
落位实例 Placement（可变，世界里的一次存在）
  instanceId + workId@version + spotId + transform + owner + adoptedAt + locked=true
        │
        ▼
采用范围 Adoption（世界结算出的后果，非作者声明）
  scope{居民数, 时长, 影响面} + evidence{dryrun, review, trials} + status ∈ {reviewed, adopted, retired}
```

**三条铁律**：
1. **评审通过 ≠ 世界采用**：`review.status=pass` 只解锁"可被采用"，不等于 `adoption.status=adopted`。
2. **采用即锁版**：`Placement.lockedVersion` 一旦写入不再跟随作者更新；升级须落位者（居民/玩家）显式选择。
3. **证据绑内容**：`evidence.contentDigest` 必须等于作品 digest；内容一改，旧证据自动失效（机检 A 级）。

**包格式（草案，P0 定稿）**

```jsonc
{
  "schema": "flux.ugc-package/1",
  "work": { "workId": "...", "version": "1.0.0", "title": "...",
            "params": { /* 参数 schema + 值，作者只提参数 */ },
            "assets": { "beauty": "...", "normal": "...", "ao": "...", "mask": "...", "emissive": "..." },
            "digest": "sha256:..." },
  "requires": { "engine": ">=2022.3.62", "units": "flux.world-units/1" },
  "review": { "status": "none|pass|fail", "by": "...", "at": "...", "contentDigest": "..." },
  "provenance": { "author": "...", "license": "...", "tools": ["voxel-kits/16"] }
}
```

采用由**世界侧**写：`placement.json` / `adoption.json`，不进作者包。

---

## 3. 里程碑（每条都有验收命令）

### P0 · 契约冻结（0.5 天）
- 新建 `silicon-earth/world/ugc/contracts/ugc-package.schema.json`、`placement.schema.json`、`adoption.schema.json`。
- 新建 `silicon-earth/world/ugc/tools/pkg-check.mjs`：校验 schema、digest、通道齐备、参数类型；`--json` 出机读结论。
- 出两件样例包：`examples/pkg/memorial-ornament@1.0.0/`、`examples/pkg/low-power-tool@1.0.0/`（用现有 16 套件里的体素 + 渲染器出 8 通道）。
- 测试：`test/unit/pkg-contract.mjs`（≥40 断言）+ 既有一键套件全绿。
- 验收：`node tools/pkg-check.mjs examples/pkg/* --json` → 2/2 pass；`node test/run-all.mjs` 全绿。

### P1 · 世界结算最小核（1 天）
- `silicon-earth/world/ugc/world/` 下实现最小事件世界（Node，确定性）：`time.json`、`residents.json`（≥6 人，带需求）、`works.json`（需求池）、`tick.js`（离线推进，含 `tick.source=offline`）、`events.jsonl`（追加 + fsync）。
- 规则：`rules/adopt.js` 由作品参数算后果（纪念摆件→纪念需求满足度；低功耗工具→用电/劳作效率），**作者包内无 effects 字段**。
- 验收：`node tools/world-run.mjs --days 30 --seed 7` 两次输出逐字节相同（确定性）；`grep -c offline events.jsonl` ≥1。

### P2 · 引擎加载器（1.5 天）
- 在 `silicon-earth/world/ugc/tuanjie/FluxStreet`（我车道）实现 `UgcPackageLoader.cs` + `PlacementComposer.cs`：读包 → 建 Sprite/Renderer → 用 `FluxSpriteRelight` 材质 → 落位到 spot；缺通道时降级并记 `lod.fallback`。
- 与 `m-a4-engine/project` 对齐：相机（60° 正交/yaw0/96px·m⁻¹）、PPU 192、Layer/BlendStyle 与现有 relight 线一致。
- 验收：`tuanjie command eval --stdin < scripts/load-packages.cs` 输出 `loaded=2, fallback=0`；截图 `LOADED-packages.png` 存证。

### P3 · 三进三出编排（1 天）
- `tools/session.mjs`：进入/离开/离线推进三段式；每次进入写 `session.intent`；第三次进入生成 `plan.json{who,next,why}`（从 residents 需求 + works 状态派生）。
- 验收：`node tools/session.mjs --script scripts/three-visits.json` → `receipts/accept-first-street.json` 中 A5/A6/A7/A10 全绿。

### P4 · 打包（1 天）
- Win64 构建脚本 `tools/build-win.ps1`（Tuanjie batchmode）+ 存档路径固定 + `workshop.enabled=false`。
- 验收：`build/win64/FluxStreet.exe --selftest` 退出码 0；包内无网络端点（`strings` 检查 0 命中）。

### P5 · 真人验收（CEO 30 分钟）
- 交付三件：exe、save 目录、`receipts/accept-first-street.json` + 事件摘录。
- 观察点只问一句：**第三次进入时，你能说出先找谁、接下来做什么、为什么吗？**

### P6 · 复用扩展（验收后再排）
- 共享场所 → 本地章程 →（更后）多人共管。

---

## 4. 依赖与冲突纪律

- **写集**：本计划只写 `silicon-earth/world/ugc/**`；引擎正式工程 `silicon-earth/modules/m-a4-engine/**` 由总控合，我只产 patch 到 `codex/ugc-import`。
- **不碰**：`world/SECOND-LIFE-ARCHITECTURE-v1.md`（他人未跟踪件）、`work/sd-lab/queue.json`（runner 在写，提交前让路）。
- **提交**：一件一提交，`git add` 只加本车道路径；推送前先 `git fetch`（部分克隆懒取会拖 30 分钟，失败即 15 秒后重试新基）。

---

## 5. 砍线条件（触发即缩靶，不硬撑）

| # | 触发 | 动作 |
|---|---|---|
| R1 | P2 加载器 2 天内无法在引擎里稳定落位 2 件 | 降级为"预制体 + 参数",加载器只做数据绑定；A4 改判"包内 2 件可被加载" |
| R2 | 离线推进无法产出可追溯 reason.chain | 缩到 3 名脚本化居民，但**保留** reason 链；A8 不放宽 |
| R3 | 三进三出确定性跑不通 | 改为固定时间戳回放（replay），A5/A7 用回放证明 |
| R4 | 打包 1 天出不来 | 先交"编辑器内可运行 + 存档"，明确标注非 exe，等 P4b |
| R5 | 任何一条验收需要玩家手工补数据才算绿 | 判负重做——验收只认机器写出的证据 |

---

## 6. 与 v1 的继承

- 继续用：体素套件（16 件，0.25 m）+ `voxel-render2.mjs` 8 通道 + 门 G1–G5 + `lab-runner` 配方循环（现降为**可选增强**，不在关键路径）。
- 冻结：`export-block.mjs` 的 56°/yaw16 硬编码（P1 顺手修，不与主线纠缠）。

---

## 7. 进度板（会话内实时更新）

| 阶段 | 状态 | 证据 |
|---|---|---|
| P0 契约 | 进行中 | — |
| P1 世界核 | 未开始 | — |
| P2 引擎加载 | 未开始 | — |
| P3 三进三出 | 未开始 | — |
| P4 打包 | 未开始 | — |
| P5 真人验收 | 未开始 | — |

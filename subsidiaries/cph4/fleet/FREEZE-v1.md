# 定版决议 v1（2026-12-09）

> 结论：**CONDITIONAL PASS（条件定版）** —— P0 清零、六闸全绿；P1 带 owner 与截止日。
> 未经六闸全绿的架构改动，一律不得合入。

---

## 一、定版对象

| 件 | 路径 | 版本 |
|---|---|---|
| 全集团分层单一真源 | `subsidiaries/cph4/fleet/ARCHITECTURE-v1.json` | v1.0（2026-12-09） |
| 人读正典 | `subsidiaries/cph4/fleet/ARCHITECTURE-v1.md` | 由 JSON 渲染，禁手改 |
| 线 A 七层细则 | `silicon-earth/docs/ARCHITECTURE-MODULES-v1.md` | v1 |
| 模块契约 | `silicon-earth/CONTRACTS/module.schema.json` | **v1.1** |
| 19 个模块 | `silicon-earth/modules/*/module.json` | 含 layer / writes / slices |
| 命名法 | `subsidiaries/cph4/fleet/NAMING-v1.md` | v1 |
| 文档总表 | `subsidiaries/cph4/fleet/DOC-MAP-v1.json`（35 条 / 6 类） | v1 |
| 机器分工 | `subsidiaries/cph4/fleet/MACHINES-v1.json`（5 台） | v1 |

**规模**：线 A 7 层 19 模块；线 B 四子公司 5–7 层共 28 单元；**合计 47 个可并行单元**。

---

## 二、六道闸回执（2026-12-09 实跑）

| 闸 | 判据 | 结果 |
|---|---|---|
| `silicon-earth/tools/module_map.py --check` | 模块必须有 layer；id 必须等于目录名 | 0 错 0 警 |
| `silicon-earth/tools/slices.py --check` | 片间不重叠 / 不越界 / 不漏覆盖 | 0 错 0 警 |
| `silicon-earth/tools/plan_check.py --check` | 写集互斥 / 在飞 ≤4 / 同机单飞 / 依赖无环 | 通过（19 模块 · 在飞 1/4 · 5 机器） |
| `silicon-earth/tools/world_health.py --check` | people>0 且 events=0 必红；关系缺失/流断裂告警 | 通过（人 13977 · 事件 958） |
| `subsidiaries/cph4/tools/fleet/arch_check.py --check` | 层数≥3 / 写集非空 / 路径实存（默认记警，`--strict-paths` 判错）/ 同跨子公司不重叠 / 线 A 模块数与磁盘一致 | 本地 0 错 0 警；干净快照 0 错 18 警（子仓未克隆） |
| `subsidiaries/cph4/tools/fleet/doc_map.py --check` | 文档路径实存 / 类别合法 / 每模块唯一归属机器 | 0 错 0 警 |

**接电**：以上六道 + 命名闸 + 体积闸 + 冲突闸 + 路径闸 + 顶层闸，全部由 `subsidiaries/cph4/tools/hooks/pre-commit` 执行；python 缺失时**显式 SKIP 并告警**（不静默放行）。

---

## 三、P0 清零记录（三席审查 → 修复）

| # | P0 | 处置 | 复验 |
|---|---|---|---|
| 1 | engine/SiliconEarth 影子树（404 跟踪文件、36 文件分叉、两份 schema） | 45 个镜像独有文档迁入 → 删 404 件 → 残留移 `_attic` | 该路径跟踪数 = 0 |
| 2 | 世界事件流缺失 | 回灌 8 个 data 文件 | 事件 958 / 记忆 722 / 关系 387 |
| 3 | L0 契约层零写者 | m-f1 写集 + `CONTRACTS/` | 写集 2 条 |
| 4 | 写集漏报 | 18 模块补 `modules/<id>/` | slices 0/0 |
| 5 | 四道闸从未接电 | pre-commit 接六道 + fail-closed | hook rc=0 |
| 6 | OWNERS 第三份真源 | 由 module.json 重生 | 19 条一致 |

---

## 四、带债清单（P1，定版后第一批）

| # | 欠账 | Owner | 判据 |
|---|---|---|---|
| A | 自媒体/游戏写集语义仍偏硬凑（如 L4 音频=登录图） | 各线 owner | 按工艺重切后 arch_check 仍绿 |
| B | 三子公司尚未下沉 `modules/*/module.json` | 各线 owner | 切片租约能覆盖线 B |
| C | 并发写者未冻结（工作区仍有他会话改动） | 总控 | `git status` 清零或登记例外 |
| D | slices/arch_check 负控覆盖不足 | 总控 | 每条判据一负例 |

---

## 五、定版规则（生效）

1. 改架构只改 `ARCHITECTURE-v1.json`，再跑 `arch_doc.py` 重渲染（md 禁手改）。
2. 改模块先改 `module.schema.json`，再改 `module.json`。
3. 新增模块必须回答五问（哪层 / 写集是否相交 / 依赖谁 / 与谁并行 / 第一件可验收产物）。
4. 六闸任一不绿 → 不许提交；绕过须 `--no-verify` + 令注一行。

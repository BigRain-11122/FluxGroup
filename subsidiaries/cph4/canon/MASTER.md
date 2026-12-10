# 总正典（MASTER CANON）· 2026-12-02 立 · 2026-12-03 修订（CEO 令：总控=CEO，无总控电脑）

> 本件是**正典体系的总入口**：定义什么叫正典、索引每一条线的分正典、规定怎么持续更新。
> 读法：先读本页 2 分钟 → 按线跳到 `分正典` → 细节去 `RULES.md` 与各正身件。

---

## 一、什么是正典（和普通文档的区别）

| | 正典 | 普通文档 |
|---|---|---|
| 谁写 | 该线 owner | 任何人 |
| 内容 | **结论 + 指针**，能被复算 | 过程、讨论、一次性记录 |
| 变更 | 必须记一行在 `LESSONS.jsonl` 或 `subsidiaries/cph4/docs/decisions.md` | 随手改 |
| 过期 | 有 `下次复核` 日期，到期必须复核 | 不管 |
| 数量 | **一条线一份，全集团 11 份 + 本总件** | 不限 |

**一句话：正典是"这条线现在是什么样、为什么这样、下一步干什么"，不是资料堆。**

---

## 二、三层结构

```
subsidiaries/cph4/canon/MASTER.md          ← 总正典（本页）：纪律 + 索引
subsidiaries/cph4/canon/L1..L11-*.md       ← 分正典（每线一份，owner 维护）
subsidiaries/cph4/canon/LESSONS.jsonl      ← 教训台账（只增不改，一行一条）
```

机读索引：`subsidiaries/cph4/canon/INDEX.json`（线 → 文件 → owner → 复核日期）

---

## 三、十一条线的正典

| 线 | 名称 | owner | 分正典 |
|---|---|---|---|
| L1 | 硅基未来世界（主营） | 表现席/世界席/人席 | `L1-silicon-world.md` |
| L2 | 居民域 | 人席 | `L2-resident.md` |
| L3 | 商业化域 | 生意席 | `L3-commerce.md` |
| L4 | BigStream 内容 | 内容席 | `L4-content.md` |
| L5 | BigMoney 量化 | 量化席 | `L5-quant.md` |
| L6 | BigGame 游戏（GimmeAll） | 游戏席 | `L6-game.md` |
| L7 | 算力与本地模型 | 算力席 | `L7-compute.md` |
| L8 | 中枢（含机队） | 机队当班者（职责） | `L8-hub.md` |
| L9 | 工具 | 机队当班者（职责） | `L9-tools.md` |
| L10 | 仓内本地存储 | 机队当班者（职责） | `L10-local.md` |
| L11 | 集团根与仓规则 | 机队当班者（职责） | `L11-root.md` |

> 2026-12-03 CEO 令：**「总控」= CEO 本人**，没有总控电脑；上表原写「总控」的 owner 一律改为职责（谁按计划领到这件活谁承担）。正身 `subsidiaries/cph4/fleet/RULES.md` §〇。

---

## 四、更新纪律（这是本体系能活着的原因）

### 4.1 三个触发条件，任一即复核该线

1. **决策改变**：引擎/美术/组织/定价等方向一变
2. **出事故**：任何一次返工、丢失、误删、线上问题
3. **季度到期**：`下次复核` 日期到了

### 4.2 每次复核必须做的三件事

```bash
# 1 改分正典的「现状」与「待决」
# 2 教训写一行进台账（不许只写在聊天里）
python - <<'PY'
import json,io,time
rec={"t":time.strftime("%Y-%m-%d"),"line":"L1","symptom":"一句话现象","root":"根因","landed":"落成了什么机器约束"}
io.open(r'D:\FluxGroup\subsidiaries\cph4\canon\LESSONS.jsonl','a',encoding='utf-8').write(json.dumps(rec,ensure_ascii=False)+'\n')
PY
# 3 跑机检
python subsidiaries/cph4/tools/fleet/canon_check.py
```

### 4.3 教训的写法（一行一条，四条必填）

| 字段 | 写什么 | 反例 |
|---|---|---|
| `symptom` | 现象，带数字 | "出了问题" |
| `root` | 根因，一条 | "各种原因" |
| `landed` | **落成了什么机器约束**（脚本/门禁/字段），没有就写 `待落点` | "以后注意" |

**没有 `landed` 的教训等于没学到**——`canon_check` 会把"待落点"逐条列出来。

---

## 五、反模式（出现即停）

1. **写第二份真理**：同一个结论写在两份文件里，改一份忘另一份。
2. **正典写成资料堆**：把过程、聊天记录、一次性回执塞进正典。
3. **教训只写在汇报里**：不进台账，下个会话必然重犯。
4. **建线不建正典**：新开一条线却没分正典 = 这条线没有主人。
5. **入口陈旧**：`AI.md`/`REPO-MAP.md` 与实况不符（2026-12-02 已犯过一次）。
6. **设总控电脑**：把「总控 / 主控」绑到某台机器（2026-12-03 已犯：`silicon-earth/PLAN.json` 把 owner「总控」绑到 MacBook；CEO 令废除，总控=CEO 本人，文档里的总控一律是职责）。

---

## 六、机检（`subsidiaries/cph4/tools/fleet/canon_check.py`）

| 检查 | 判据 |
|---|---|
| 覆盖 | `LINES-v1.json` 每条线都有分正典 |
| 结构 | 分正典含六节（定位/现状/规则指针/教训/待决/复核） |
| 时效 | 未过 `下次复核` 日期；过期即报 |
| 教训 | `LESSONS.jsonl` 每条都有 `landed`；`待落点` 逐条列出 |
| 索引 | `INDEX.json` 与实际文件一致 |

退出码：0 全绿 / 1 有告警（过期或待落点）/ 2 有错误（缺文件/缺节）。

---

## 七、它怎么活下去

- 每日 09:17 的 `FluxGroup-StructureCheck` 会跑 `canon_check`，过期与待落点每天都会出现在一屏报告里。
- 每条线 owner 换人或线被砍，先改 `INDEX.json` 与 `LINES-v1.json`，再谈别的。
- 总正典本身只在**纪律变化**时改，改一次在 `subsidiaries/cph4/docs/orders.md` 记一行。

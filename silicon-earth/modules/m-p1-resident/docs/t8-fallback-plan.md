# T8 方案 · 让 `unfinished` 兜底真的可达（**只出方案，未执行**）

> 状态：**待人工批准**。本文件不改动任何数据，`data/regions/*.json` 一个字节都没动。
> 批准前请勿运行下面的迁移脚本。

## 一 问题

规则表第 7 条 `unfinished`（回到街区，把那件未了的事往前推一步）是**永恒兜底**，
但今天全世界 **0 人**命中它——一万两千六百人没有一个人"闲下来去做那件未了的事"。

根因查清了，不是 bug，是数据太整齐：分区户籍里 **12,661 人全部恰好有 2 项 `needs`**，
而 `needs` 非空的人一定会被第 5/6 条（陪伴 / 算力·温度·带宽）截走，永远轮不到兜底。
（分布实测：`needs` 数量分布 = `{2: 12661}`，无一例外。）

这违反设计白皮书 §9.3 第 5 条：「兜底必须存在，任何新规则不得让它不可达」。
现在规则**结构上**可达，**数据上**不可达——写着一扇门，门后被砌了墙。

## 二 实测：清空多少 needs，兜底就来多少人

只读模拟（固定种子 20261202，按 id 升序确定性抽样，内存里算，不碰磁盘）：

| 清空比例 | 抽样人数 | 落到 unfinished | 占全人口 |
|---|---|---|---|
| 0%（现状） | 0 | **0** | **0.00%** |
| 10% | 1,266 | 1,144 | 9.04% |
| 20% | 2,532 | 2,261 | 17.86% |
| **30%（本案）** | **3,798** | **3,406** | **26.90%** |
| 40% | 5,064 | 4,541 | 35.87% |
| 50% | 6,330 | 5,691 | 44.95% |

**答案：清空 30% 居民的 needs，`unfinished` 兜底从 0.00% 变成 26.90%（3,406 人）。**

为什么 3,798 人抽样只有 3,406 人落到兜底（差 392）：被抽中的人里，有一部分本来就被
更高优先级的规则截走——`write_down`（记不住）1,190 人、`find_unrecognized`/`vague_loss`
共 15 人、`repay`（近 30 天欠人情）14 人。这 392 人清空 needs 后仍按原优先级走，
**说明清空 needs 不会破坏记忆与债务优先，这是设计正确的信号，不是副作用**。

其余分布同步收缩（不是消失）：`seek_company` 5,752→4,034、`recharge` 5,690→4,002，
`find_unrecognized`/`vague_loss`/`repay`/`write_down` 四项**一个人数没变**。

## 三 改哪个源文件

只改**分区户籍源文件**（进 git 的户籍真身）：

```
modules/m-p1-resident/data/regions/R01.json .. R09.json   ← 改这里（9 个文件，各 ~1.4k 人）
```

派生文件**不手改**，改完源文件重跑即可重建：

```
data/people.json     ← cli.py merge 重建
data/memory.json     ← 不受影响（needs 不参与记忆派生）
data/bonds.json      ← 不受影响
```

## 四 迁移脚本（**已落成代码，默认不写盘**）

已实现：`src/migrate_needs.py`，入口 `cli.py migrate-needs`。安全设计全部落地：

```bash
# 预演（默认，一个字节不写）：看抽样名单 + 兜底命中预估
python modules/m-p1-resident/cli.py migrate-needs --ratio 0.10 --plan-out <清单.jsonl>

# 写盘必须双开关，少一个都拒绝（实测缺 --yes 返回 2、不碰文件）：
python modules/m-p1-resident/cli.py migrate-needs --ratio 0.10 --apply --yes
```

已核实的性质（`tests/test_cli.py` 6 项冒烟盯守）：
- 默认 dry-run，输出明说「预演模式 · 未写任何文件」；
- `--apply` 缺 `--yes` → rc=2 拒绝写盘；`--ratio` 非法或为 0 → rc=2；
- 抽样确定性：种子 20261202 + id 升序，任何人重跑同一批人；
- **创始 27 人默认排除**（`--include-seed27` 才纳入）；10% 预估：兜底 1,147 人（9.06%），
  与 §二的 9.04% 差 3 人，差异来自排除创始 27 人，属预期；
- 只改 `needs` 一个字段，同人写 `needs_orig` 留就地回滚退路；
- 写盘走 `store.dump_json` 原子写（mkstemp + os.replace 重试）。

**契约前置已完成**：`needs_orig` 已作为 person 的可选字段进入
`CONTRACTS/world.schema.json`（v1.5，不进 required），validate 实测绿，
`--apply` 时不会再被「多出字段」拦下。

**批准前请勿运行 `--apply --yes`。**

## 五 回滚办法（三层，从易到难）

1. **git 回滚**（最简单）：源文件进 git，`git checkout -- modules/m-p1-resident/data/regions/`
   后 `cli.py merge` 一次，全世界回到今天。前提：迁移前工作树干净。
2. **就地回滚**：迁移时被清空的人身上留着 `needs_orig`，写个反向脚本把它填回 `needs`
   再清空 `needs_orig`，不依赖 git 历史。
3. **归档对照**：迁移清单 `_needs_migration.jsonl` 记录每个被改的人的原值，
   即使前两层都失效也能逐人还原。

## 六 对 12,661 人的影响

| 项 | 影响 |
|---|---|
| 被改动的人 | 3,798 人（30%）的 `needs` 被清空，**只动 needs 一个字段** |
| 行为变化 | 3,406 人（26.90%）当日 intent 从 `seek_company`/`recharge` 变为 `unfinished` |
| 不受影响 | 8,863 人行为完全不变；记忆 524 条、关系 305 对、事件 686 条零改动 |
| 身份字段 | id / called / region / role / unfinished / 记忆跨度 / 势力 全部不动 |
| 创始 27 人 | 建议**显式排除**在抽样之外（他们是事件与记忆锚点，行为突变最扎眼） |
| 世界叙事 | 三分之一的人不再有迫切的生理/社交需求，而是回到"那件未了的事"——更安静、更内向 |
| 玩家可见面 | `m-v3-interact` 人物页的"今天最该做"会变；intent 消费方 `m-w2-clock` 的抽样分布随之改变 |

## 七 落地顺序与当前进度

1. ✅ 契约已加 `needs_orig` 可选字段（world.schema.json v1.5，person 的 properties 新增、
   不进 required，validate 实测绿）；spec.entity.fields 同步；
2. ✅ 迁移脚本已落成：`src/migrate_needs.py` + `cli.py migrate-needs`，预演清单用 `--plan-out` 出；
3. ⬜ 人工批准后：`--apply --yes` + `merge` + `selftest` + `run_all --quick` 全绿后单独一次提交；
4. ⬜ 同步 `README.md` 第二节数字与 `AGENT-DESIGN.md` §9.3 的兜底可达说明；
5. ⬜ 迁移前后各出一份 `behavior_snapshot`，diff 必须只有
   `seek_company/recharge → unfinished` 这一类变化，出现任何其他变化即回滚。

**现在就绪的部分**：脚本、清单、安全闸门、冒烟测试全部就位并通过验证；
批准时只差第 1、3、4、5 步，预计十分钟内可走完。

## 八 未做与待决（需人拍板）

- **30% 这个数谁定的**：交接给的假设值。10% 就够让兜底"可达且可见"（9%），
  50% 会让世界失去驱动力。建议先 10% 试一轮，别一步到 30%。
- **清空 vs 降配**：也可只删掉每人 1 项 needs（保留 1 项），
  兜底覆盖率落在中间且人物设定不被掏空——比清空更温和，建议优先评估。
- **是否需要 `needs_orig` 字段**：若确定走 git 回滚，可不加字段、不动契约，改动面更小。

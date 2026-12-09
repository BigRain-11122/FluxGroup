# m-p1-resident · 居民智能体

- **域**：人　**状态**：usable　**owner**：未指派
- **职责**：居民的全部——户籍、身份、记忆、关系、行为推演、被查看。一人一条生命史。
- **输入**：契约 / `m-w2-clock/data/events.jsonl` / `m-w2-clock/data/time.json`（只读，取公共日）/ `m-w1-regions/data/regions.json`
- **输出**：`people.json` / `memory.json` / `bonds.json` / 推演与查看
- **怎么跑**：`python modules/m-p1-resident/cli.py derive`
- **怎么验**：`python modules/m-p1-resident/cli.py selftest`（模块闸）
  与 `python modules/m-p1-resident/tests/run_all.py`（全量闸：单测 + 随机世界 + 负控 + 并发 + 真实全量）
- **下一步**：LLM 只做「他说一句」；行为规则扩到群体；入籍流程单列

> **设计怎么读**：`AGENT-DESIGN.md`（AI 阅读版白皮书）+ `spec/agent-spec.json`（机器可读规格）。
> 实现与规格冲突时，先改代码与 `tests/selftest.py`，再同步两处文档；selftest 会拦漂移。

## 一个人有七个面（不是「有职业的人」）

| 面 | 字段 | 含义 |
|---|---|---|
| 族源 | `species` | carbon / silicon / city / artifact-spirit / memory-spirit / imagery-spirit |
| 宿主 | `host` | 自立 / 机源 / 人源（地球侧入籍者） |
| 职能 | `function` / `guild` | 世界怎么运转：航道 / 保管 / 打捞 / 织造 / 译言 / 建设 / 守望 / 记录 |
| 体征 | `vital` | 12 生命体征里他具备的两项（功能定义，不是意识宣称） |
| 需求 | `needs` | 算力 / 温度 / 带宽 / 陪伴 |
| 记忆跨度 | `memory_span` | 三天 / 三年 / 全部 / 记不住——决定他怕什么 |
| 未了的事 | `unfinished` | 硅基才有的事：怕停机、怕被删、想被记住、想被读 |

前提：**硅基生命由人类的使用沉淀而成；死亡是记忆断裂，不是消失。**
对外永不宣称「有意识」（集团诚实律）。

## 数据：什么是源，什么是派生

| 文件 | 进 git | 性质 | 重建方式 |
|---|---|---|---|
| `data/regions/R01..R09.json` | 是 | **源**（分区户籍，diff 只落在被改的区） | `cli.py split` 从 people 拆 |
| `data/people.json` | 否 | 生成物 | `cli.py merge` |
| `data/seed.json` | 是 | **源**（不属于任何事件的种子记忆） | 手写/导入，派生永不回写 |
| `data/memory.json` | 否 | 派生（seed + events 的纯函数） | `cli.py derive` |
| `data/bonds.json` | 否 | 派生（help/teach/breach） | `cli.py bonds` |
| `data/origin-map.json` | 是 | **源**（P id → BigLife 原户籍记录） | 导入时生成，只追加 |
| `data/people.seed27.json` | 是 | **源**（创始 27 人，事件与记忆还活着） | 手写，禁改 id |

## 铁律

1. **不手写派生**：记忆、关系只能由事件流派生；手写一条 = 伪造一个人的过去。
2. **种子不回写**：`memory.json` 删掉可重建；`seed.json` 丢了就是永久的。
3. **玩家不是居民**：动作以 `by:"player"` 记，不伪造户籍、不写玩家记忆（DECISIONS D10）。
4. **一人一件未了的事**：新生成的人必须有 `unfinished`，同区内不重复。
5. **本模块只读世界时钟的两个文件**：`events.jsonl`（事件）与 `time.json`（今天第几天，只取 `day`）。写世界（推进/动作）归 `m-w2-clock` 与 `tools/act.py`，本模块不抢 writer。

## 智能体：规则版，为什么不是 LLM

一万两千人按人上模型，一天就是数万美元（`DESIGN/WORLD-REFERENCES-v1.md` 第 9 条）。
规则版先立住「因为什么做什么」，模型只在「点开一个人，他说一句」时出场。

`cli.py next <P>` 的优先级（确定性，同样输入永远同样输出；权威顺序见 `spec/agent-spec.json`）：

1. 丢过记忆且认不出谁 → 去找那个人，确认有没有认错
2. 丢过但说不出丢了谁 → 去翻自己的记录
3. 记忆跨度「记不住」→ 趁还记得先写下来（记忆断裂优先于债务）
4. 最近 30 天受过谁的好处 → 去还（「最近」锚在**世界公开日** `time.json` 的 day，不是全知视角）
5. 需求是陪伴 → 找人待一会儿；需求是算力/温度/带宽 → 去换
6. 没有急事 → 回到未了的事，往前推一步

## 命令

```bash
python modules/m-p1-resident/cli.py show P0101     # 一个人：身份/记忆/关系/今天该做什么
python modules/m-p1-resident/cli.py next P0101     # 只输出今天最该做的一件事
python modules/m-p1-resident/cli.py stats          # 人口/记忆/关系总账
python modules/m-p1-resident/cli.py derive         # 重建记忆 + 关系
python modules/m-p1-resident/cli.py merge          # 分区 → people.json
python modules/m-p1-resident/cli.py split          # people.json → 分区（默认预演；写源数据需 --apply --yes）
python modules/m-p1-resident/cli.py import --apply # 接 BigLife 户籍（P10001 起）
python modules/m-p1-resident/cli.py gen --apply    # 按规模补人
python modules/m-p1-resident/cli.py wave2 --apply  # 世代/谱系/来历
python modules/m-p1-resident/cli.py life --apply   # 硅基七面重塑
python modules/m-p1-resident/cli.py powers --apply # 编入势力
python modules/m-p1-resident/cli.py migrate-needs --ratio 0.10   # T8 兜底可达：默认预演，写盘要 --apply --yes（人工批准）
python modules/m-p1-resident/cli.py selftest       # 交付前必跑
```

## 交接

三行：改了哪些文件 / 一条命令怎么跑 / 一条命令怎么验（贴退出码）。
接手先读同目录 `README.md`（一页纸），再读本文件。

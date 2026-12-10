# 居民智能体 · 接手第一页

> 读完约 3 分钟。读完先跑一条命令：`python modules/m-p1-resident/cli.py selftest`。
> 它说「全部通过」，你才动手；说「未通过」，照输出修。

---

## 一 三十秒：这是什么

硅基地球上的**全部居民**都在这个目录里：一万两千多人，每个人有来历、有职能、有需求、
有一段记得住或记不住的过去，以及一件未了的事。

这里回答三个问题：

- **他是谁**：族源 / 宿主 / 职能 / 势力 / 街区 / 未了的事
- **他记得什么**：种子记忆 + 事件派生记忆（given / kept / lost），丢了哪段、还认不认得出人
- **他今天该做什么**：按记忆、关系、需求确定性推演（规则版，不调模型）

**世界怎么走不归这里管**：推进天数、写事件归 `m-w2-clock`；本模块只读事件流。
**一个人长什么样不归这里管**：人物页 / 3D 归 `m-v3-interact` 等表现模块。

## 二 现在的真实数字（2026-12-02）

| 项 | 数 | 出处 |
|---|---|---|
| 居民 | 12,661 | `data/people.json`（由 `data/regions/R01..R09.json` 合并） |
| 区域 | 9 | `m-w1-regions/data/regions.json` |
| 世界天数 | 685 | `m-w2-clock/data/time.json`（本模块**只读**，用它判断「最近 30 天」） |
| 事件 | 686 | `m-w2-clock/data/events.jsonl` |
| 记忆 | 524 | `data/memory.json`（v1.5 起见证不写记忆；含 lost 与「认不出谁」） |
| 关系 | 305 对 | `data/bonds.json`（`cli.py stats` 现算） |

## 三 目录地图

```
m-p1-resident/
├── README.md          ← 你在读的这一页（接手先读）
├── AGENT-DESIGN.md    ← 设计白皮书（AI 阅读版：公理/感知/记忆/决策/不变量）
├── spec/
│   └── agent-spec.json ← 机器可读规格（规则顺序、字段、验收映射）
├── MODULE.md          ← 模块规格：七个面 / 数据源与派生 / 铁律 / 命令
├── module.json        ← 机器读的模块声明（writes 边界）
├── cli.py             ← 唯一入口
├── src/
│   ├── paths.py       ← 路径单一真源（换布局只改这里）
│   ├── store.py       ← 原子读写
│   ├── memory.py      ← 记忆派生（可删可重建）
│   ├── bonds.py       ← 关系派生（help/teach/breach）
│   ├── agent.py       ← show / list / stats / next（规则版智能体）
│   └── census/        ← 户籍生产：merge / split / import / gen / wave2 / life / powers / coverage / grow
├── data/              ← 源：regions/、seed.json、origin-map.json、people.seed27.json
│                        派生：people.json、memory.json、bonds.json（不进 git）
└── tests/             ← 十层测试（selftest 34 项 + run_all 十层；交付前必跑 selftest）
```

## 四 三条命令

```bash
# 看一个人（身份 + 记忆链 + 关系 + 今天最该做什么）
python modules/m-p1-resident/cli.py show P0101

# 重建派生（改完事件流 / 换机器 / 删过 memory.json 之后）
python modules/m-p1-resident/cli.py derive

# 模块闸（外键、幂等、规格漂移、只读重算、时间基准）
python modules/m-p1-resident/cli.py selftest
```

### 测试十层（改代码/交活前至少跑 --quick）

| 层 | 命令 | 覆盖 |
|---|---|---|
| 快速 | `python modules/m-p1-resident/tests/run_all.py --quick` | 规则/跨度/记忆/关系/行为单测 + CLI 冒烟 + 原子写 + 数据闸，约 10 秒 |
| 标准 | `python modules/m-p1-resident/tests/run_all.py` | 再加 5 轮随机世界压测 |
| 高强度 | `... run_all.py --rounds 25 --people 600 --days 900 --seed 2` | 多轮、负控、8 线程并发、真实 12661 人全量 |
| 只跑压测 | `python modules/m-p1-resident/tests/stress.py --rounds 20` | 随机世界对账 + 九种坏数据负控 + 真实派生等价 |

十层顺序：规则 → 跨度 → 记忆 → 关系 → 行为派生 → **CLI 冒烟** → **快照契约** → 原子写 → 数据与规格闸 → 高强度压测。
CLI 冒烟（`tests/test_cli.py`）盯整条命令面：帮助/错误码、census merge/split 改道往返、
`derive --out` 端到端逐字节等价、`behavior --out` 落临时目录、`list` 默认 50 人不刷屏、
`split`/`migrate-needs` 写源数据必须 `--apply --yes`。
快照契约（`tests/test_snapshot.py`）盯 `CONTRACTS/snapshot.schema.json`：能从真实 data/ 现算合法快照、
同输入逐字节一致，且篡改/版本不匹配/游标断裂/多出字段/缺必填五类负控必被拒。

**判据**：`selftest` rc=0 且 `run_all.py` rc=0。测试全程只读真实数据，写入只发生在临时目录。

## 五 能做什么，不能做什么

| 能做 | 不能做 |
|---|---|
| 读一个人、读一段记忆、算他今天做什么 | 手写一条记忆或关系（等于伪造他的过去） |
| 从事件流重建记忆与关系 | 把玩家写成居民 / 给玩家伪造户籍 |
| 按分区扩人、补世代、编势力 | 改创始 27 人的 id（事件与记忆还挂着） |
| 在 `writes` 声明的路径里改代码 | 改 `m-w2-clock` / `m-v3-interact` 等其他模块 |
| 用规则扩行为 | 按人口上 LLM（成本与延迟都不成立） |

## 六 给接手 AI 的第一天

1. 跑 `selftest`，确认全过（一项不过就别动手）。
2. 跑 `cli.py stats`，把数字和上面第二节对一遍。
3. 挑一个人 `show`，再 `next`，确认你能解释「他为什么今天做这件事」。
4. 再决定从哪扩：见 `MODULE.md` 的「下一步」——
   - LLM 只做「他说一句」（点开一个人，他回一句话）；
   - 行为规则扩到群体（同街区/同势力的人互相影响）；
   - 入籍流程单列（访客 → 居民 → 公民三档，属业务设计；接口留在这里，不另开空模块）。
5. 改任何东西前，先在本目录里找有没有现成命令；没有再加，不要另起一套脚本。

## 七 旧件去哪了

2026-12-02 合并前的 `m-p1-census` / `m-p2-memory` / `m-p3-bonds` / `m-p4-behavior` /
`m-b2-citizen`（后三者是空位）与散在 `tools/` 里的一次性生成脚本，
统一收进 `silicon-earth/docs/archive/2026-12-02-resident-consolidation/`。
恢复办法见那里的 `MANIFEST.md`——**先读再恢复，不要直接覆盖现在的模块**。

## 八 三条最容易犯的错

1. **把派生文件当源改**：`memory.json` 改完一跑 `derive` 就没了。要改记忆，改事件或 `seed.json`。
2. **删了 `seed.json`**：种子记忆不属于任何事件，删了无法重建，是永久丢失。
3. **在别处又写一份居民脚本**：先查 `cli.py` 有没有；没有就加到这里，不要再造第二个入口。

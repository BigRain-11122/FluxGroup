# m-p1-resident · 居民智能体

> 本文件由 `silicon-earth/tools/gen_module_canon.py` 从同目录 `module.json` 生成，**禁手改**。
> 改内容：先改 `module.json`，再跑 `python silicon-earth/tools/gen_module_canon.py`。

## 一、我是谁

居民的全部：户籍、身份、记忆、关系、行为推演、被查看；一人一条生命史

层 **L2 · 居民与交互**　域 人　状态 **usable**　owner **人席**

## 二、我能改哪些目录（写集，硬边界）

- `modules/m-p1-resident/data/people.json`
- `modules/m-p1-resident/data/regions/`
- `modules/m-p1-resident/data/seed.json`
- `modules/m-p1-resident/data/memory.json`
- `modules/m-p1-resident/data/bonds.json`
- `modules/m-p1-resident/data/behavior/`
- `modules/m-p1-resident/data/voices/`
- `modules/m-p1-resident/data/origin-map.json`
- `modules/m-p1-resident/data/people.seed27.json`
- `modules/m-p1-resident/cli.py`
- `modules/m-p1-resident/README.md`
- `modules/m-p1-resident/MODULE.md`
- `modules/m-p1-resident/AGENT-DESIGN.md`
- `modules/m-p1-resident/docs/`
- `modules/m-p1-resident/module.json`
- `modules/m-p1-resident/.gitignore`
- `modules/m-p1-resident/STATE-CARD.md`
- `modules/m-p1-resident/spec/`
- `modules/m-p1-resident/src/`
- `modules/m-p1-resident/tests/`
- `modules/m-p1-resident/data/census/`

未列出的目录一律不许改；要改先领租约，或开 worktree 后交集成席合。

## 三、我读谁的

- `modules/m-w2-clock/data/events.jsonl`
- `modules/m-w2-clock/data/time.json`
- `modules/m-w1-regions/data/regions.json`

## 四、产出与验收

- 产出：people.json / memory.json / bonds.json / 推演与查看
- 跑法：`python modules/m-p1-resident/cli.py derive ; python modules/m-p1-resident/src/delegate.py --player P0101 --shop S01 --day 5`
- 验收：`python modules/m-p1-resident/cli.py selftest ; python modules/m-v3-interact/tests/test_multi_player.py`

## 五、依赖的契约（改契约先改 L0）

- `CONTRACTS/world.schema.json`
- `CONTRACTS/module.schema.json`

## 六、禁做

不得修改其他模块目录；不得私改契约；不得手写记忆/关系/行为（只能从事件流派生）；代做不改户籍与关系

## 七、下一步

接 LLM 只做「他说一句」；行为规则扩到群体；入籍流程单列

## 八、提交规矩

1. 按路径提交：只 add 本模块 writes 里的路径；禁裸 git add -A。
2. 一分支一推送者；不同时开两个 engine 实例。
3. 推前跑闸：module_map / slices / plan_check / world_health / arch_check / doc_map / naming / canon_check。
4. 推后验 rev-list 左右计数必须 0 0。

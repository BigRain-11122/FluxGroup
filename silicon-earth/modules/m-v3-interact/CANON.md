# m-v3-interact · 交互与介入

> 本文件由 `silicon-earth/tools/gen_module_canon.py` 从同目录 `module.json` 生成，**禁手改**。
> 改内容：先改 `module.json`，再跑 `python silicon-earth/tools/gen_module_canon.py`。

## 一、我是谁

进入、点击一个人、做一件事、看后果；多真人的在场登记与回来对账

层 **L2 · 居民与交互**　域 表现　状态 **usable**　owner **表现席**

## 二、我能改哪些目录（写集，硬边界）

- `modules/m-v3-interact/`
- `modules/m-v3-interact/show.py`
- `modules/m-v3-interact/build_people.py`
- `modules/m-v3-interact/check.py`
- `modules/m-v3-interact/check_people.py`
- `modules/m-v3-interact/dist/`
- `modules/m-v3-interact/src/`
- `modules/m-v3-interact/data/`
- `modules/m-v3-interact/tests/`

未列出的目录一律不许改；要改先领租约，或开 worktree 后交集成席合。

## 三、我读谁的

- `modules/m-p1-resident/data/memory.json`
- `modules/m-p1-resident/data/people.json`
- `modules/m-p1-resident/data/bonds.json`
- `modules/m-p1-resident/spec/faction-profiles.json`
- `modules/m-w1-regions/data/regions.json`
- `modules/m-w2-clock/data/events.jsonl`
- `modules/m-w3-settle/data/state.json`
- `?modules/m-b4-billing/data/ledger-state.json`

## 四、产出与验收

- 产出：用户动作 / 人物页 / 在场登记 / 代做回执 / 对账单
- 跑法：`python modules/m-v3-interact/src/memory_chain.py --person P0101 ; python modules/m-v3-interact/src/director.py ; python modules/m-v3-interact/src/presence.py present --region R01 --day 5 ; python modules/m-v3-interact/src/receipt.py --player P0101 --from 5 --to 9`
- 验收：`python modules/m-v3-interact/tests/test_memory_chain.py ; python modules/m-v3-interact/tests/test_director.py ; python modules/m-v3-interact/tests/test_multi_player.py`

## 五、依赖的契约（改契约先改 L0）

- `CONTRACTS/world.schema.json`
- `CONTRACTS/module.schema.json`

## 六、禁做

不得修改其他模块目录；不得私改契约；不得在页面里伪造世界数据；订单不写 events.jsonl

## 七、下一步

把记忆链与对账单接进人物页（people.html）：点一个人直接看这条链，回来先看到「谁替你做了什么」

## 八、提交规矩

1. 按路径提交：只 add 本模块 writes 里的路径；禁裸 git add -A。
2. 一分支一推送者；不同时开两个 engine 实例。
3. 推前跑闸：module_map / slices / plan_check / world_health / arch_check / doc_map / naming / canon_check。
4. 推后验 rev-list 左右计数必须 0 0。

# m-e-economy · 经济系统

> 本文件由 `silicon-earth/tools/gen_module_canon.py` 从同目录 `module.json` 生成，**禁手改**。
> 改内容：先改 `module.json`，再跑 `python silicon-earth/tools/gen_module_canon.py`。

## 一、我是谁

用一本整数守恒账承接三经济（记忆/关系/算力），以 R04 物理配额为唯一发行上限，用一条稳定器保证百万人规模常年闭环

层 **L1 · 世界内核**　域 世界　状态 **building**　owner **经济席**

## 二、我能改哪些目录（写集，硬边界）

- `modules/m-e-economy/`
- `docs/ECONOMY-SYSTEM-TASKS.json`
- `docs/design/ECONOMY-SYSTEM-TOP-DESIGN-v1.md`
- `docs/reports/ECONOMY-AUTOLOG.md`

未列出的目录一律不许改；要改先领租约，或开 worktree 后交集成席合。

## 三、我读谁的

- `modules/m-w3-settle/supply.py`
- `modules/m-w3-settle/data/state.json`
- `modules/m-w2-clock/data/events.jsonl`
- `CONTRACTS/world.schema.json`
- `docs/design/WORLD-BIBLE-COMPUTE-ERA-v1.md`

## 四、产出与验收

- 产出：纯函数账本不变式回执、稳定器判定、百万聚合压测结果（不写世界 data/）
- 跑法：`python modules/m-e-economy/economy.py --self-test`
- 验收：`python modules/m-e-economy/economy.py --self-test && python modules/m-e-economy/economy.py --stress --residents 1000000`

## 五、依赖的契约（改契约先改 L0）

- `CONTRACTS/world.schema.json`
- `CONTRACTS/module.schema.json`

## 六、禁做

不改 CONTRACTS/、不写世界 data/、不碰 engine/ 与他人模块、不新增第四经济、不接真钱、不 push

## 七、下一步

契约裁决后接世界权威单写者链路；稳定器阈值由本地回放标定

## 八、提交规矩

1. 按路径提交：只 add 本模块 writes 里的路径；禁裸 git add -A。
2. 一分支一推送者；不同时开两个 engine 实例。
3. 推前跑闸：module_map / slices / plan_check / world_health / arch_check / doc_map / naming / canon_check。
4. 推后验 rev-list 左右计数必须 0 0。

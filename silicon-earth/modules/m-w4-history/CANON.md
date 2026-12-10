# m-w4-history · 历史与纪年

> 本文件由 `silicon-earth/tools/gen_module_canon.py` 从同目录 `module.json` 生成，**禁手改**。
> 改内容：先改 `module.json`，再跑 `python silicon-earth/tools/gen_module_canon.py`。

## 一、我是谁

把事件沉淀成历史：哪一天发生了什么，谁记得；用一件大事给年代命名

层 **L1 · 世界内核**　域 世界　状态 **usable**　owner **世界席**

## 二、我能改哪些目录（写集，硬边界）

- `modules/m-w4-history/`
- `modules/m-w4-history/data/history.json`

未列出的目录一律不许改；要改先领租约，或开 worktree 后交集成席合。

## 三、我读谁的

- `modules/m-w2-clock/data/events.jsonl`
- `modules/m-w1-regions/data/regions.json`

## 四、产出与验收

- 产出：history.json
- 跑法：`python modules/m-w4-history/cli.py eras`
- 验收：`python modules/m-w4-history/tests/test_history.py`

## 五、依赖的契约（改契约先改 L0）

- `CONTRACTS/world.schema.json`
- `CONTRACTS/module.schema.json`

## 六、禁做

不得修改其他模块目录；不得私改契约

## 七、下一步

在纪年之上做「谁记得」：按年代回放见证人与后果链

## 八、提交规矩

1. 按路径提交：只 add 本模块 writes 里的路径；禁裸 git add -A。
2. 一分支一推送者；不同时开两个 engine 实例。
3. 推前跑闸：module_map / slices / plan_check / world_health / arch_check / doc_map / naming / canon_check。
4. 推后验 rev-list 左右计数必须 0 0。

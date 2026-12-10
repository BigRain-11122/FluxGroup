# m-b1-output · 内容与分发

> 本文件由 `silicon-earth/tools/gen_module_canon.py` 从同目录 `module.json` 生成，**禁手改**。
> 改内容：先改 `module.json`，再跑 `python silicon-earth/tools/gen_module_canon.py`。

## 一、我是谁

每日一条《今天发生了什么》，交给 BigStream

层 **L6 · 商业**　域 生意　状态 **usable**　owner **生意席**

## 二、我能改哪些目录（写集，硬边界）

- `modules/m-b1-output/`
- `modules/m-b1-output/make.py`
- `modules/m-b1-output/check.py`
- `modules/m-b1-output/chronicle.py`
- `modules/m-b1-output/MODULE.md`
- `modules/m-b1-output/module.json`
- `modules/m-b1-output/tests/`
- `modules/m-b1-output/out/`

未列出的目录一律不许改；要改先领租约，或开 worktree 后交集成席合。

## 三、我读谁的

- `modules/m-w2-clock/data/events.jsonl`
- `modules/m-w1-regions/data/regions.json`
- `modules/m-w3-settle/data/state.json`
- `modules/m-p1-resident/data/people.json`

## 四、产出与验收

- 产出：成文日报 + 旧版一行 + 机读 JSON
- 跑法：`python modules/m-b1-output/make.py`
- 验收：`python modules/m-b1-output/check.py`

## 五、依赖的契约（改契约先改 L0）

- `CONTRACTS/world.schema.json`
- `CONTRACTS/module.schema.json`

## 六、禁做

不得修改其他模块目录；不得私改契约

## 七、下一步

把成文日报接进 BigStream 发布（配图）

## 八、提交规矩

1. 按路径提交：只 add 本模块 writes 里的路径；禁裸 git add -A。
2. 一分支一推送者；不同时开两个 engine 实例。
3. 推前跑闸：module_map / slices / plan_check / world_health / arch_check / doc_map / naming / canon_check。
4. 推后验 rev-list 左右计数必须 0 0。

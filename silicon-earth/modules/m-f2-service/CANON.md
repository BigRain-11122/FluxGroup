# m-f2-service · 服务与 API

> 本文件由 `silicon-earth/tools/gen_module_canon.py` 从同目录 `module.json` 生成，**禁手改**。
> 改内容：先改 `module.json`，再跑 `python silicon-earth/tools/gen_module_canon.py`。

## 一、我是谁

Export a read-only settled region view for client integration

层 **L5 · 服务与验收**　域 平台　状态 **building**　owner **平台席**

## 二、我能改哪些目录（写集，硬边界）

- `modules/m-f2-service/`
- `modules/m-f2-service/src/`
- `modules/m-f2-service/MODULE.md`

未列出的目录一律不许改；要改先领租约，或开 worktree 后交集成席合。

## 三、我读谁的

- `modules/m-w2-clock/data/events.jsonl`
- `modules/m-w3-settle/data/state.json`
- `modules/m-w2-clock/data/time.json`

## 四、产出与验收

- 产出：UTF-8 JSON on stdout
- 跑法：`python modules/m-f2-service/src/region_view.py`
- 验收：`Export exits 0 for settled inputs and rejects stale inputs`

## 五、依赖的契约（改契约先改 L0）

- `CONTRACTS/world.schema.json`
- `CONTRACTS/module.schema.json`

## 六、禁做

不得修改其他模块目录；不得私改契约

## 七、下一步

Integrate the region view into the Tuanjie client and verify version handling

## 八、提交规矩

1. 按路径提交：只 add 本模块 writes 里的路径；禁裸 git add -A。
2. 一分支一推送者；不同时开两个 engine 实例。
3. 推前跑闸：module_map / slices / plan_check / world_health / arch_check / doc_map / naming / canon_check。
4. 推后验 rev-list 左右计数必须 0 0。

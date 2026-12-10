# m-f1-contracts · 契约与数据

> 本文件由 `silicon-earth/tools/gen_module_canon.py` 从同目录 `module.json` 生成，**禁手改**。
> 改内容：先改 `module.json`，再跑 `python silicon-earth/tools/gen_module_canon.py`。

## 一、我是谁

维护 CONTRACTS/，定义区域/人/事件/模块的字段；所有人只读

层 **L0 · 契约层**　域 平台　状态 **usable**　owner **集成席**

## 二、我能改哪些目录（写集，硬边界）

- `modules/m-f1-contracts/`
- `silicon-earth/CONTRACTS/`

未列出的目录一律不许改；要改先领租约，或开 worktree 后交集成席合。

## 三、我读谁的

- `CONTRACTS/world.schema.json`
- `CONTRACTS/module.schema.json`

## 四、产出与验收

- 产出：world.schema.json / module.schema.json
- 跑法：`—`
- 验收：`python tools/world_ops.py validate`

## 五、依赖的契约（改契约先改 L0）

- `CONTRACTS/world.schema.json`
- `CONTRACTS/module.schema.json`

## 六、禁做

不得修改其他模块目录；不得私改契约

## 七、下一步

加事件与模块的校验规则

## 八、提交规矩

1. 按路径提交：只 add 本模块 writes 里的路径；禁裸 git add -A。
2. 一分支一推送者；不同时开两个 engine 实例。
3. 推前跑闸：module_map / slices / plan_check / world_health / arch_check / doc_map / naming / canon_check。
4. 推后验 rev-list 左右计数必须 0 0。

# m-a3-scene · 场景拼装器

> 本文件由 `silicon-earth/tools/gen_module_canon.py` 从同目录 `module.json` 生成，**禁手改**。
> 改内容：先改 `module.json`，再跑 `python silicon-earth/tools/gen_module_canon.py`。

## 一、我是谁

用团结 Tilemap 按区域数据拼出可运行地块

层 **L4 · 世界装配**　域 表现　状态 **empty**　owner **表现席**

## 二、我能改哪些目录（写集，硬边界）

- `modules/m-a3-scene/`
- `modules/m-a3-scene/src/`
- `modules/m-a3-scene/out/`

未列出的目录一律不许改；要改先领租约，或开 worktree 后交集成席合。

## 三、我读谁的

- `modules/m-a1-tile/data/`
- `modules/m-w1-regions/data/regions.json`
- `modules/m-w3-settle/data/state.json`

## 四、产出与验收

- 产出：可运行场景 + 拼装规则
- 跑法：（未声明）
- 验收：**未声明 —— 这是缺口，必须补**

## 五、依赖的契约（改契约先改 L0）

- `CONTRACTS/world.schema.json`
- `CONTRACTS/module.schema.json`

## 六、禁做

不得修改其他模块目录；不得私改契约；不得把世界状态写回 data/

## 七、下一步

先用 3 种 tile 拼出 4x4 地块

## 八、提交规矩

1. 按路径提交：只 add 本模块 writes 里的路径；禁裸 git add -A。
2. 一分支一推送者；不同时开两个 engine 实例。
3. 推前跑闸：module_map / slices / plan_check / world_health / arch_check / doc_map / naming / canon_check。
4. 推后验 rev-list 左右计数必须 0 0。

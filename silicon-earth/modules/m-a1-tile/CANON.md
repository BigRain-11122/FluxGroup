# m-a1-tile · 2D 体素块库

> 本文件由 `silicon-earth/tools/gen_module_canon.py` 从同目录 `module.json` 生成，**禁手改**。
> 改内容：先改 `module.json`，再跑 `python silicon-earth/tools/gen_module_canon.py`。

## 一、我是谁

定义并产出 12m 网格的 2D 体素块，并给出团结导入设置（PPU 32/Point/无压缩/Pivot 左下）

层 **L3 · 内容生产**　域 表现　状态 **building**　owner **表现席**

## 二、我能改哪些目录（写集，硬边界）

- `modules/m-a1-tile/`
- `modules/m-a1-tile/data/`
- `modules/m-a1-tile/src/`
- `engine/Assets/Art/`

未列出的目录一律不许改；要改先领租约，或开 worktree 后交集成席合。

## 三、我读谁的

- `modules/m-w1-regions/data/regions.json`

## 四、产出与验收

- 产出：精灵图集 + .meta 导入设置 + 规格说明（另含 4K 变体载荷 data/voxel/tile12m-hd/，非装配基线）
- 跑法：`python modules/m-a1-tile/src/make_tile.py`
- 验收：`python modules/m-a1-tile/verify.py`

## 五、依赖的契约（改契约先改 L0）

- `CONTRACTS/world.schema.json`
- `CONTRACTS/module.schema.json`

## 六、禁做

不得修改其他模块目录；不得私改契约；不得把 3D 资产直接塞进来冒充 2D 块

## 七、下一步

第二块：同一建筑换皮 + 街角变体，验证建模量=1块×N

## 八、提交规矩

1. 按路径提交：只 add 本模块 writes 里的路径；禁裸 git add -A。
2. 一分支一推送者；不同时开两个 engine 实例。
3. 推前跑闸：module_map / slices / plan_check / world_health / arch_check / doc_map / naming / canon_check。
4. 推后验 rev-list 左右计数必须 0 0。

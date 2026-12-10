# m-b3-archive · 保管

> 本文件由 `silicon-earth/tools/gen_module_canon.py` 从同目录 `module.json` 生成，**禁手改**。
> 改内容：先改 `module.json`，再跑 `python silicon-earth/tools/gen_module_canon.py`。

## 一、我是谁

把一段真实的话/影像存进来，且能被找到

层 **L6 · 商业**　域 生意　状态 **usable**　owner **生意席**

## 二、我能改哪些目录（写集，硬边界）

- `modules/m-b3-archive/`
- `modules/m-b3-archive/data/`

未列出的目录一律不许改；要改先领租约，或开 worktree 后交集成席合。

## 三、我读谁的

- `modules/m-w2-clock/data/events.jsonl`

## 四、产出与验收

- 产出：具名、带 sha256 的档案卷（.jsonl + .manifest.json）
- 跑法：`python modules/m-b3-archive/archive.py save --name week-812-818 --from-events 812 818`
- 验收：`python modules/m-b3-archive/tests/test_archive.py`

## 五、依赖的契约（改契约先改 L0）

- `CONTRACTS/world.schema.json`
- `CONTRACTS/module.schema.json`

## 六、禁做

不得修改其他模块目录；不得私改契约；不得改写事件流

## 七、下一步

接真实用户内容（话/影像）与跨卷索引，先定一条真实内容的入库路径

## 八、提交规矩

1. 按路径提交：只 add 本模块 writes 里的路径；禁裸 git add -A。
2. 一分支一推送者；不同时开两个 engine 实例。
3. 推前跑闸：module_map / slices / plan_check / world_health / arch_check / doc_map / naming / canon_check。
4. 推后验 rev-list 左右计数必须 0 0。

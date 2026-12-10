# 模块正典索引（19 个可并行单元）

> 由 `silicon-earth/tools/gen_module_canon.py` 生成，禁手改。
> AI 接手一个模块只读三样：本表一行 → `modules/<id>/CANON.md` → `modules/<id>/module.json`

| 层 | 模块 | 名称 | owner | 状态 | 写集 | 正典 |
|---|---|---|---|---|---|---|
| L0 | `m-f1-contracts` | 契约与数据 | 集成席 | usable | 2 | `modules/m-f1-contracts/CANON.md` |
| L1 | `m-e-economy` | 经济系统 | 经济席 | building | 4 | `modules/m-e-economy/CANON.md` |
| L1 | `m-w1-regions` | 地理与区域 | 世界席 | usable | 2 | `modules/m-w1-regions/CANON.md` |
| L1 | `m-w2-clock` | 时间与推进 | 世界席 | usable | 10 | `modules/m-w2-clock/CANON.md` |
| L1 | `m-w3-settle` | 状态结算 | 世界席 | usable | 6 | `modules/m-w3-settle/CANON.md` |
| L1 | `m-w4-history` | 历史与纪年 | 世界席 | usable | 2 | `modules/m-w4-history/CANON.md` |
| L2 | `m-p1-resident` | 居民智能体 | 人席 | usable | 21 | `modules/m-p1-resident/CANON.md` |
| L2 | `m-v3-interact` | 交互与介入 | 表现席 | usable | 9 | `modules/m-v3-interact/CANON.md` |
| L3 | `m-a1-tile` | 2D 体素块库 | 表现席 | building | 4 | `modules/m-a1-tile/CANON.md` |
| L3 | `m-a2-bake` | 3D→2D 烘焙管线 | 表现席 | empty | 3 | `modules/m-a2-bake/CANON.md` |
| L3 | `m-r1-intake` | 现实采集 | 长线席 | empty | 2 | `modules/m-r1-intake/CANON.md` |
| L3 | `m-r2-translate` | 翻译规则 | 长线席 | usable | 7 | `modules/m-r2-translate/CANON.md` |
| L4 | `m-a3-scene` | 场景拼装器 | 表现席 | empty | 3 | `modules/m-a3-scene/CANON.md` |
| L4 | `m-a4-engine` | 团结工程基座 | 引擎席（本机主责·D16/D17） | building | 19 | `modules/m-a4-engine/CANON.md` |
| L5 | `m-f2-service` | 服务与 API | 平台席 | building | 3 | `modules/m-f2-service/CANON.md` |
| L5 | `m-f4-qa` | 质量闸 | 平台席 | building | 2 | `modules/m-f4-qa/CANON.md` |
| L5 | `m-f5-onboard` | 协作与接入 | 平台席 | usable | 6 | `modules/m-f5-onboard/CANON.md` |
| L6 | `m-b1-output` | 内容与分发 | 生意席 | usable | 8 | `modules/m-b1-output/CANON.md` |
| L6 | `m-b3-archive` | 保管 | 生意席 | usable | 2 | `modules/m-b3-archive/CANON.md` |
| L6 | `m-b4-billing` | 结算与定价 | 生意席 | building | 2 | `modules/m-b4-billing/CANON.md` |

## 并行怎么用

1. 在飞 ≤4（`plan_check.py` 机检）；同机同时只做 1 个模块。
2. 写集互斥是硬约束：只动本模块 writes 里的路径。
3. 有切片的模块先看 `slices.py --check`（当前 m-p1-resident / m-w2-clock 有切片）。
4. 引擎单实例：只有持有 engine 的机器能开编辑器，其他机器改代码走 worktree。

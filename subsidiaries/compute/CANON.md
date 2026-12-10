# 算力（BigCompute） · 条线正典

> 本件是这条线的**唯一入口**：读完这一份就能开工，不必先读别的。
> 上游法条：`subsidiaries/cph4/fleet/RULES.md`（规则）· `GIT-GOVERNANCE-v1.md`（谁能推哪个仓）· `FILE-MANAGEMENT-v1.md`（东西放哪）。

## 一、这条线是干什么的

集团算力与本地模型：批处理、语料、模型侧支撑。不做业务逻辑，不写业务路径。

## 二、目录（这是我唯一的活动范围）

- `subsidiaries/compute/`

线外目录一律不动；跨线要东西走契约或交接单，不直接改。

## 三、正典入口（按这个顺序读）

1. `subsidiaries/compute/README.md`（待补）
2. `subsidiaries/compute/BigCompute/`（独立 git 仓）

## 四、谁写、谁推

算力大脑（bm-d）——但它当前 NOT-INSTALLED（未装机、未入网），因此该仓实际上无人推进。

## 五、交付判据（缺一条就不算完成）

- 模型/语料产物留本地，索引入库
- GPU 长批必须自愈循环 runner，禁裸 Start-Process

## 六、当前状态（截至 2026-12-09）

仓在 `subsidiaries/compute/BigCompute`，本地与远端 0/0；机器未装机 → 该线暂停。

## 七、禁做

- 写 git 业务路径（MACHINES 里有明确禁令）
- 长时间占 GPU 阻断其他线

## 八、下一步

1. 补 README 与算力线正典
2. CEO 决定是否装机；不装机就把该线标 archived

## 九、开工三步

1. 读本件 + 第三个「正典入口」；
2. 查机器可用性（`silicon-earth/PLAN.json` 的 machines）与在飞租约（`TASKS.json`），拿不到就开 worktree；
3. 只改本线目录 → 推前跑闸 → 推后验 `0 0`。

# 游戏（BigGame / FLUX Gaming） · 条线正典

> 本件是这条线的**唯一入口**：读完这一份就能开工，不必先读别的。
> 上游法条：`subsidiaries/cph4/fleet/RULES.md`（规则）· `GIT-GOVERNANCE-v1.md`（谁能推哪个仓）· `FILE-MANAGEMENT-v1.md`（东西放哪）。

## 一、这条线是干什么的

做可上车的游戏：吸嘟嘟（车机版）为主项目，像素堡垒（直播弹幕对战）为独立设计项目。判据是能构建、能装载、能实机截图。

## 二、目录（这是我唯一的活动范围）

- `subsidiaries/gaming/`

线外目录一律不动；跨线要东西走契约或交接单，不直接改。

## 三、正典入口（按这个顺序读）

1. `subsidiaries/gaming/README.md`
2. `subsidiaries/gaming/work/GimmeAll/`（Unity 工程，独立 git 仓，远端 BigGame）
3. `subsidiaries/gaming/pixel-bastion-live/`（设计文档）

## 四、谁写、谁推

游戏线本机；`work/` 整目录 gitignored，主仓只登记不跟踪内容。

## 五、交付判据（缺一条就不算完成）

- 构建产物（APK/Windows）落本地，回执入库
- 改动能被模块门禁覆盖（模块 asmdef + 切片测试）
- 车机适配按驾驶态限制验收

## 六、当前状态（截至 2026-12-09）

工程在 `subsidiaries/gaming/work/GimmeAll`（13.9 GB，远端 BigGame 已接上，0/0）；工作区有 248 件在飞开发件。

## 七、禁做

- 把 Library/Build/obj 入库
- 替别的线改内容
- 未实测就宣称"能上车"

## 八、下一步

1. 把在飞的 248 件按模块归口提交或回滚，让工作区回到零脏件
2. 补一份 `GimmeAll/docs/CANON.md`（工程内正典）

## 九、开工三步

1. 读本件 + 第三个「正典入口」；
2. 查机器可用性（`silicon-earth/PLAN.json` 的 machines）与在飞租约（`TASKS.json`），拿不到就开 worktree；
3. 只改本线目录 → 推前跑闸 → 推后验 `0 0`。

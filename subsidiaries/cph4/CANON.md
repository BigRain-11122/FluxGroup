# CPH4 实验室（子公司条线 / FLUX Labs） · 条线正典

> 本件是这条线的**唯一入口**：读完这一份就能开工，不必先读别的。
> 上游法条：`subsidiaries/cph4/fleet/RULES.md`（规则）· `GIT-GOVERNANCE-v1.md`（谁能推哪个仓）· `FILE-MANAGEMENT-v1.md`（东西放哪）。

## 一、这条线是干什么的

集团的中枢与实验室：出规则、出工具、出技能、出专家、出验收。六面=AI 引擎与本地模型 / 服务器端与城市运行 / 研究部门 / 生产管线与 SOP / 角色与动作自动化 / 程序化工具赋能。

## 二、目录（这是我唯一的活动范围）

- `subsidiaries/cph4/fleet/`
- `subsidiaries/cph4/docs/`
- `subsidiaries/cph4/tools/`
- `subsidiaries/cph4/skills/`
- `subsidiaries/cph4/agents/`
- `subsidiaries/cph4/research/`
- `subsidiaries/cph4/canon/`
- `subsidiaries/cph4/registry/`
- `subsidiaries/cph4/council/`

线外目录一律不动；跨线要东西走契约或交接单，不直接改。

## 三、正典入口（按这个顺序读）

1. `subsidiaries/cph4/LAB-CHARTER.md`（章程与六面）
2. `subsidiaries/cph4/fleet/RULES.md`（规则唯一入口）
3. `subsidiaries/cph4/fleet/GIT-GOVERNANCE-v1.md`（仓与推送）
4. `subsidiaries/cph4/fleet/DOC-MAP-v1.json`（文档总表：一个文档一个身份）

## 四、谁写、谁推

公司生产力机为唯一写者；MacBook 只写契约面（`silicon-earth/CONTRACTS/`）；其他机器只读。

## 五、交付判据（缺一条就不算完成）

- 法条改动必须带「判据 + 机检脚本 + 负控」三件
- 新工具必须带 `--selftest`
- 文档改动登记进 DOC-MAP

## 六、当前状态（截至 2026-12-09）

两线结构已定版（根下 silicon-earth + subsidiaries）；八道闸接在 pre-commit；已知缺口：`engine_guard` 未接电、writers 无机检、pre-commit 缺 Python 时 fail-open。

## 七、禁做

- 不新立法而改动既有法条口径（先查重）
- 把历史台账改写（orders / decisions / audits / evolution-ledger / research 一律只读）
- 用 --no-verify 除令注一行外

## 八、下一步

1. 把 canon_check 接进 pre-commit（已接电，2026-12-09）
2. 补 compute/domain 的登记与 README
3. 把 writers 做成机检（pre-push 校验推送者）

## 九、开工三步

1. 读本件 + 第三个「正典入口」；
2. 查机器可用性（`silicon-earth/PLAN.json` 的 machines）与在飞租约（`TASKS.json`），拿不到就开 worktree；
3. 只改本线目录 → 推前跑闸 → 推后验 `0 0`。

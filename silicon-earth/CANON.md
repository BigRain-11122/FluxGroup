# 硅基宇宙（线 A / Silicon Universe） · 条线正典

> 本件是这条线的**唯一入口**：读完这一份就能开工，不必先读别的。
> 上游法条：`subsidiaries/cph4/fleet/RULES.md`（规则）· `GIT-GOVERNANCE-v1.md`（谁能推哪个仓）· `FILE-MANAGEMENT-v1.md`（东西放哪）。

## 一、这条线是干什么的

做「可上线」的 3D 开放世界：团结引擎 URP 为底座，世界可生长、玩家可参与、映射现实而高于现实。一句话判据：玩家首街能做一次可观察的参与，且事件流 / 某人记忆 / 区域数值三处留痕。

## 二、目录（这是我唯一的活动范围）

- `silicon-earth/engine/`
- `silicon-earth/world/`
- `silicon-earth/life/`
- `silicon-earth/modules/`
- `silicon-earth/CONTRACTS/`
- `silicon-earth/tools/`
- `silicon-earth/docs/`

线外目录一律不动；跨线要东西走契约或交接单，不直接改。

## 三、正典入口（按这个顺序读）

1. `silicon-earth/README.md`（本线入口）
2. `silicon-earth/modules/README.md`（19 个模块索引，一个模块一本正典）
3. `silicon-earth/docs/ARCHITECTURE-MODULES-v1.md`（七层分层与并行规则）
4. `silicon-earth/CONTRACTS/`（世界/模块/UGC 三份契约）

## 四、谁写、谁推

模块 owner 见各 `modules/<id>/CANON.md`；engine 单实例（同一时间只有一台机器能开团结编辑器）；世界推进 `settle/derive` 单机串行；主仓 main 的推送者为公司生产力机与 MacBook（契约面）。

## 五、交付判据（缺一条就不算完成）

- 产物 + 回执（rc + 绝对路径）
- 九闸全绿（module_map / slices / plan_check / world_health / arch_check / doc_map / naming / canon_check / git_gov）
- 世界改动必须能被 `world_health.py` 复算

## 六、当前状态（截至 2026-12-09）

engine 1975 件由主仓跟踪（无独立 .git）；`Art/CharacterPipeline/Hero_Toon.prefab` 与 191 个材质引用了被 gitignore 的 POLYGON/Cozy 资产（新机 clone 会丢引用）；UGC 契约齐全但 `StreamingAssets` 零个包，`world/ugc` 1498 件素材到不了屏幕。详见 `subsidiaries/cph4/fleet/REVIEW-20261209-SILICON-EARTH.md`。

## 七、禁做

- 同时开两个 engine 实例
- 跨模块直接改别人 writes 里的目录
- 把第三方资产塞进生产目录（一律进 `engine/Assets/_External/` 并在 SOURCES.md 登记）
- 用估算代替实测写"已完成"

## 八、下一步

1. 焊死 UGC 产线：prefab 源 → AssetBundle → `StreamingAssets/ugc/<id>/<version>/` → 回执
2. 让新机 clone 能编译：把 Cozy Runtime 与 POLYGON 的"进构建子集"移出忽略区
3. 给 engine 定性：独立仓 or 主仓子目录，二选一写进正典

## 九、开工三步

1. 读本件 + 第三个「正典入口」；
2. 查机器可用性（`silicon-earth/PLAN.json` 的 machines）与在飞租约（`TASKS.json`），拿不到就开 worktree；
3. 只改本线目录 → 推前跑闸 → 推后验 `0 0`。

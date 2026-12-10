# SILICONVERSE · 多模块并行 & 多机协作 设计正典（2026-12-08）

> 上位：DIRECTORY-CANON-v1.md、OWNERS.json、ENGINE-BASE-v1.md。本页补充『双树结构 + 模块并行 + 多机协作』硬规范。

## 一 双树结构（一套工程，两棵树）
- **Unity 树** engine/Assets/ ：渲染与交互（C#/shader/场景）。
- **世界树** engine/SiliconEarth/ ：世界权威与业务（Python）。含 modules/(模拟+业务模块)、tools/、ugc/、CONTRACTS/、DESIGN/、subsidiaries/cph4/docs/ 及治理正典 md。
- 世界树是『事实源』：Simulation 由 Python 结算，Unity 只读快照呈现（ENGINE-BASE 已定）。

## 二 模块单元（并行最小粒度）
- Unity 模块 = Assets/<Feature>/ ，必须自带 <Feature>.Runtime.asmdef + Tests/。
- 世界模块 = SiliconEarth/modules/<m-xxx>/ ，自包含 src/ + data/ + tests/（如 m-p1-resident、m-b4-billing、m-w2-clock、m-f2-service…）。
- 每模块=一个独立编译域(asmdef)/独立数据域/独立测试，**改一个模块不触碰其它模块文件**。

## 三 唯一跨模块通道（禁耦合）
- Unity 侧：只走 _Core 的接口/事件总线/ScriptableObject；禁引用他模块内部类型；禁循环依赖。
- 世界侧：只走 CONTRACTS/ 里的契约(JSON schema) + 事件流；禁 import 他模块内部实现。

## 四 所有权（OWNERS.json 覆盖两树）
- 每个模块目录一个 owner=一台机器；**一台机器可有多个模块，但一个模块同一时刻只一个写入者**。
- 集成席(公司生产力机)独占 shared：Assets/_Core、Packages、ProjectSettings、CONTRACTS/、SiliconEarth/tools 及治理 md。
- 新模块准入：先在 OWNERS.json 登记 path/owner/module，再建骨架(asmdef|module dir)+Tests，才写代码。

## 五 多机并行工作流
- 基线分支 engine-baseline（干净引擎）；功能分支 feat/<module>；**不直接提交基线**。
- 每台机器一个 worktree（D:\FluxGroup-store\worktrees\...），只写自己 owner 的模块目录。
- 按模块 claim（机队模块锁）：同模块同刻单写者；跨模块天然并行、零冲突。
- 合并：Unity 场景/prefab 用团结 YAML 合并器(merge=union 兜底)；Python/数据按文件级冲突，解不了退回分支不污染基线。

## 六 隔离与红线
- 参考/商业资产（POLYGON/MK/SW2/COZY）不入干净 git：置 Assets/_External/Reference/_Reference、Assets/_Archive 并 .gitignore。
- 大文件：>20MB 单件不入库(管线产物+manifest)；>95MB 绝对禁入；LFS 需 CEO 批。
- 生成物不入库：Library/Temp/Logs/obj/Build/.codely-cli/__pycache__/*.pyc/*.log。
- 自研代码(Assets/SiliconToon、Assets/SiliconWeather、SiliconEarth/modules)必须入库保护。

## 七 并行车道矩阵（机器 × 模块，示例）
- 公司生产力机(集成席)：_Core / Packages / ProjectSettings / 合并发布。
- 传家宝：Assets/Art + Assets/WorldScene(城市装配) + SiliconEarth/modules/m-a*。
- 小钢炮：Assets/Characters + SiliconToon(渲染) + SiliconEarth/modules/m-p1-resident。
- 各机可在任意分配的 modules/m-* 上并行写；共享段只集成席改。

## 八 验收判据（并行不破）
- engine_guard 越界=0（改动只在 owner 模块目录内）。
- 无头编译 CS_ERRORS=0；EditMode/Py 测试 rc=0；无 Missing Script。
- 模块间无循环依赖（asmdef 依赖图单向；python 无 import 内环）。

## 九 现状落地
- 已：目录正典、OWNERS、SiliconToon/SiliconWeather 登记、参考资产 gitignore、SILICONVERSE 远程仓。
- 本次：silicon-earth 业务+模拟并入 engine/SiliconEarth/（模块原样保留，天然按 m-* 分模块并行）。
- 待办：给每个 siliconEarth 模块补 tests/ 钩子；把 OWNERS.json 扩到覆盖 SiliconEarth/modules/*；集成席统一维护 CONTRACTS。

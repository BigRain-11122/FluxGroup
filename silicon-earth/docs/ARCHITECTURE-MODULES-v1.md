# 硅基宇宙 · 模块化架构 v1（2026-12-09 重排）

> 问题：20 个模块只按「域」分（表现/平台/世界/生意/镜/人），**工艺不同、并行度不同、机器需求不同**的模块被塞进同一格。
> 本文件把"层"变成一等公民：`module.json` 的 `layer` 字段是唯一判据，本文件是它的说明与并行规则。
> 2026-12-09 补：目录归属（§七）、layer 与 lane 的分工（§八）、机器可用性口径（§九）、已知缺口（§十）。

---

## 一、七层（依赖只能向下，禁止跨层直写）

| 层 | 名称 | 职责 | 可并行单元 | 硬约束 |
|---|---|---|---|---|
| **L0** | 契约层 | schema / 版本 / 兼容承诺 | 1 | **串行**：只总控改，改则 version+1，冻结窗口 |
| **L1** | 世界内核 | 区域 / 时钟 / 结算 / 纪年 / 经济守恒账（纯逻辑、确定性） | 5 | 写集不相交可并行；**运行时推进串行**（同一天只能一个写者） |
| **L2** | 居民与交互 | 居民智能体 / 交互与介入 | 2（p1 可再切 3 片） | 派生数据禁止手写，只能从事件流派生 |
| **L3** | 内容生产 | 现实采集 / 翻译 / 贴图 / 烘焙 | 4 | GPU 重活排队，不并发抢显存 |
| **L4** | 世界装配 | 场景拼装 / 团结引擎工程 | 2 | **engine 单实例**：同一时刻只有一台机器能开 |
| **L5** | 服务与验收 | 服务 API / 质量闸 / 接入 | 3 | 门禁脚本必须能自检 |
| **L6** | 商业 | 内容分发 / 保管 / 结算定价 | 3 | 账本只追加，不改历史 |

**并行度账**：可并行单元合计 **20 个**（L1 5 + L2 2 + L3 4 + L4 2 + L5 3 + L6 3 + L0 1）。
机队 5 台机器，真正的瓶颈是 **L4 的 engine 锁（=1）** 与 **L1 的推进串行（=1）**，不是机器数。

---

## 二、20 模块矩阵（module.json 的 layer 字段为准）

| 层 | 模块 | 域 | 写集 | 状态 | 工艺 |
|---|---|---|---|---|---|
| L0 | `m-f1-contracts` | 平台 | 0（只读契约） | usable | 契约冻结 |
| L1 | `m-w1-regions` | 世界 | 1 | usable | 纯数据 |
| L1 | `m-w2-clock` | 世界 | 10（4 片） | usable | 确定性推进 |
| L1 | `m-w3-settle` | 世界 | 5 | usable | 结算 |
| L1 | `m-w4-history` | 世界 | 1 | usable | 编年史 |
| L1 | `m-e-economy` | 世界 | 4 | building | 守恒账 + 稳定器 |
| L2 | `m-p1-resident` | 人 | 21（3 片） | usable | 派生 + 推演 |
| L2 | `m-v3-interact` | 表现 | 8 | usable | 前端交互 |
| L3 | `m-r1-intake` | 镜 | 1 | empty | 采集 |
| L3 | `m-r2-translate` | 镜 | 6 | usable | 词表/规则 |
| L3 | `m-a1-tile` | 表现 | 3 | building | 贴图生产 |
| L3 | `m-a2-bake` | 表现 | 2 | empty | 3D→2D 烘焙（GPU） |
| L4 | `m-a3-scene` | 表现 | 2 | empty | 场景拼装 |
| L4 | `m-a4-engine` | 表现 | 19 | building | 团结工程（单实例） |
| L5 | `m-f2-service` | 平台 | 2 | building | 服务 API |
| L5 | `m-f4-qa` | 平台 | 1 | building | 质量闸 |
| L5 | `m-f5-onboard` | 平台 | 6 | usable | 接入/交付 |
| L6 | `m-b1-output` | 生意 | 7 | usable | 内容分发 |
| L6 | `m-b3-archive` | 生意 | 1 | usable | 保管 |
| L6 | `m-b4-billing` | 生意 | 1 | building | 定价结算 |

---

## 三、每层怎么并行（照做，不要自己发明）

1. **L0 契约**：任何时刻只有一个写者；改前发 `CONTRACT-CHANGE`，改后所有 L1+ 重跑 `ready.py`。
2. **L1 内核**：4 个模块可同时写（写集不相交）；但**推进世界**（`engine.py`/`settle.py`/`derive`）同一时刻只能一个进程。
3. **L2 居民**：`m-p1-resident` 已切 data/code/docs 三片，可与 `m-v3-interact` 并行；派生数据只能由事件流生成。
4. **L3 内容**：4 模块并行，但 GPU 任务排队（一张卡同一时刻一个烘焙）。
5. **L4 装配**：`m-a3-scene` 与 `m-a4-engine` 可并行；**engine 工程同一时刻只许一台机器打开**（撞锁即死）。
6. **L5 服务**：3 模块并行；门禁脚本改动必须带 `--selftest` 与负控。
7. **L6 商业**：3 模块并行；账本只追加，禁改历史行。

跨层要东西：**只能读上层产物 + 走 L0 契约**，不许 import 对方内部实现。

---

## 四、新增模块准入（五问，答不出不立项）

1. 属于哪一层？答不出层 = 没想清楚边界。
2. 写集是什么？能否用**路径前缀**表达，且不与现有 20 个模块相交？
3. 依赖谁？只能依赖 L0 契约与更下层产物。
4. 谁并行？它能和谁同时开工，冲突点在哪。
5. 第一件可验收产物是什么？（能跑/能看的件，不是文档）

---

## 五、仪器

```bash
python silicon-earth/tools/module_map.py             # 一屏：层 → 模块
python silicon-earth/tools/module_map.py --check     # 闸：分层 + owner 单一真源（rc 0 通过 / 2 有错）
python silicon-earth/tools/module_map.py --selftest  # 负控 11 项（缺 layer / 非法层 / 空写集 / owner 三判别对 / under 判别对）
python silicon-earth/tools/module_map.py --write     # 由 module.json 重新生成 OWNERS-world.json（派生件，禁手改）
python silicon-earth/tools/module_map.py --coverage  # 报告入库文件里没人认领的路径（只报告，不拦）
python silicon-earth/tools/plan_check.py             # 写集相交 / 在飞超限 / 在飞机器必须 available
python silicon-earth/tools/plan_check.py --selftest  # 负控 12 项（含 available 判别对）
python silicon-earth/tools/slices.py --check         # 片间重叠 / 越界 / 漏覆盖
python silicon-earth/tools/engine_guard.py --owners  # 引擎树声明与磁盘对账：幽灵路径 + 无主目录
python silicon-earth/tools/engine_guard.py --selftest # 负控 8 项（越界 / shared / frozen）
```

---

## 六、反模式

- 把"表现"当一层：贴图生产、烘焙、拼装、引擎工程是**四种工艺**，机器需求完全不同。
- 19 个写集全压一个模块（并行度=1）。
- 跨层直接改对方数据（应走契约）。
- 用"文档写了分层"当分层（必须是 `module.json` 的 `layer` 字段，可机检）。
- 同时开两个 engine 实例。
- 手改 `OWNERS-world.json`（它是 `--write` 的派生件）。
- 把「机器在线」当「机器能派卡」（见 §九）。

---

## 七、目录归属（2026-12-09 定版）

一个目录只有一个写者。两张表管两棵树：

| 树 | 表 | 段 | 谁写 |
|---|---|---|---|
| 世界树 `silicon-earth/` | `OWNERS-world.json`（`module_map.py --write` 派生，禁手改） | `features` | 各模块 owner（= `module.json` 的 `writes`） |
| 同上 | 同上 | `shared` | 只集成席：`CONTRACTS/`、`tools/`、`subsidiaries/cph4/docs/`、根级正典与 `.gitignore`/`.gitattributes` |
| 引擎树 `silicon-earth/engine/` | `engine/OWNERS.json` | `features` | 功能模块（RegionView / UGC / SiliconToon / SiliconWeather / Art / WorldScene / Interaction） |
| 同上 | 同上 | `shared` | 只集成席：`Assets/{Scripts,Scenes,Editor,Settings,StreamingAssets,_TerrainAutoUpgrade}`、`Packages/`、`ProjectSettings/`、`OWNERS.json`、`subsidiaries/cph4/tools/`、`subsidiaries/cph4/docs/`、根级正典与 `run_checks.ps1` |
| 同上 | 同上 | `frozen` | **谁都不许，含集成席**：`_Archive` / `_Reference` / `ThirdParty` / `Probe3D` |

模块 `writes` 优先于 `shared`（例：`tools/world_ops.py` 属 `m-f4-qa`、`tools/deliver.py` 属 `m-f5-onboard`）。`X.meta` 随 `X` 走。

机检判据：
- `python tools/engine_guard.py --owners` → 幽灵路径 0 · 无主目录 0
- `python tools/module_map.py --coverage` → 列出仍无主的入库路径（只报告，不拦）

---

## 八、layer 与 lane：两套分类，各管一件事

- `layer`（`module.json`）= **架构判据**：依赖只能向下、跨层只走 L0 契约。由 `module_map.py --check` 机检。
- `lane`（`PLAN.json`）= **派单车道**：A 世界构建 / B UGC / C 商业化 / D 表现引擎 / E 平台。词表唯一定义在 `tools/lanes.py` 的 `LANES`，由 `lanes.py` 机检（缺 lane 告警）。
- **lane 不可由 layer 推导**：实测 L3→B/D/A、L6→C/A。改层不改道、改道不改层，两边都不会互相报错——所以两处都必须显式写。
- `owner` 的真源是 `PLAN.json`；`module.json` 的 `owner` 必须与之一致，且模块必须在 `PLAN.json` 里（不在 = 无 lane/machine = 不可派单），由 `module_map.py --check` 交叉校验。

---

## 九、机器可用性：online ≠ available

- `online` = 网络在线（tailscale 可见）
- `available` = 今天能不能派卡（监听在不在、CEO 有没有停用）
- 在飞模块必须落在 `available=true` 的机器上；任何在役模块派给 `available=false` 的机器 → 告警（`plan_check.py`）。
- 2026-12-09 实测：只有**公司生产力机** `available=true`。小钢炮 CEO 停用（2026-11-14 令）、算力大脑未装机、传家宝 tailscale 在线但 FleetLink 无监听、MacBook 不写仓。

---

## 十、已知缺口（未修，不写成已修）

1. `engine/Assets/SiliconToon/` 有 8 个 Runtime `.cs`（水体/波浪/体积雾等）但**无 asmdef** → 落默认 Assembly-CSharp；`engine_module_health.py` 判硬缺口（rc=1）。补 asmdef 必须开引擎做「加 asmdef → 编译验证 → 红则修引用」闭环。
2. `world/ugc`（1460 件）+ `ugc/*`（约 933 件）无主，占无主入库文件约 81% → 待 CEO 拍板归属。
3. 相机两套 rig 实现并存：`Assets/Scripts/Camera/SiliconCameraRig.cs` 与 `Assets/Scripts/CameraRig/TopDownCameraRig.cs` → 待裁决废哪套。相机**参数**已由 `DESIGN/CAMERA-DECISION-v2.md` 定版（透视 56°/FOV 34°/建造正交），未决的只是两套实现的取舍。
4. `engine/Assets/_External/Probes/Probe3D/` 91 个 `.meta` 残骸已冻结，待裁决归档或清理。

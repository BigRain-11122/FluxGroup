# 硅基宇宙研发常设制度 v1（2026-12-05，CEO 全面授权）

> 目标：把硅基宇宙推进到"能上线"——以团结引擎为底座、可生长、可参与、映射现实且高于现实，美术碾压 Steam 2D / 三渲二。
> 本件是**工作制度正身**，不是装饰性口号；任何席位、任何自动化轮次都按本件运转。
> CEO 明确授权：**以前定的不对可以推翻**，但必须走本件的翻案程序，不许悄悄改。

## 〇 最高目标与不可被流程掩盖的判据

差异化四件套：**硅基宇宙 / 可生长 / 可参与 / 映射现实而高于现实**。任何功能、美术、工具改动都要回答：它是否加强这四点？

上线判据（缺一不可）：
1. 玩家能在首街完成一次可观察的参与，动作在**事件流 / 某人记忆 / 区域数值**三处留痕；
2. 玩家离开后世界自主推进，回访能看见后果且可追溯；
3. 玩家作品经世界结算后才产生后果（评审≠采用、采用即锁版、证据绑内容）；
4. 屏幕上的世界与世界权威是同一个世界（定版机位、PPU、坐标、cameraDigest）；
5. 团结工程能构建、能装载、能实机截图，性能有实测而非估算；
6. 判据可信（pin 前置 + 变异测试），无假绿。

## 一 席位与权责

| 席位 | 载体（skill/正典） | 只负责 | 无权 |
|---|---|---|---|
| 创意方向席 | CEO（最终）+ game-designer | 目标、风格、推翻裁决 | 不被流程架空；但不得绕过翻案程序 |
| 游戏设计席 | `game-designer` + `SILICON-WORLD-ENTRY/PLAY` | 核心循环、玩家体验、六入口 | 不改引擎、不改美术规格 |
| 系统与经济席 | `systems-designer` + `economy-designer` | 事件/记忆/结算公式、资源流 | 不写最终文案、不调美术 |
| 技术美术席 | `technical-artist` + `unity-shader-specialist` + 城市线灯光/装配 | 风格转参数、通道、图集、导入、shader | 不擅自定玩法 |
| 引擎席 | `unity-specialist` + `m-a4-engine` | 团结工程、相机、装载器、碰撞/导航 | 不改契约数值 |
| QA 与资产席 | `qa-lead` + `asset-audit` | 门禁、变异测试、证据分级、NOT ASSESSED | 不放行人肉判断 |
| 范围与估时席 | `scope-check` + `estimate` | 量化 bloat、估时、砍单建议 | 不决定创意方向 |
| 红队席 | 决策委员会功能席 | 攻击共识、找假绿、找根因 | 不单独推翻，只出攻击报告 |
| 生产调度席 | `agent-librarian` + job/task 工具 | 派单、并行度、回执、看板 | 不改产物内容 |

原则：**一路径一写者、一模块一 owner**（承 D11）；同时 ≤4 模块在飞；数据层永远单写者串行；发布串行。

## 二 决策程序（科学翻案）

任何 Dxx 裁决（包括 D18 机位、D22 M1 口径、D23 双定版）都可被推翻，但必须提交**翻案包**：

1. **证据**：至少两条独立证据（文件/实测/失败回执/用户新指令），禁止"我觉得"；
2. **选项**：2–4 个可选方案，每个写清代价与收益；
3. **标准与权重**：从最高目标四件套派生，权重在开审前固定，不许事后调；
4. **打分**：各席独立打分，红队必须攻击首选方案；
5. **裁决**：得分最高且红队攻击被回应者胜；涉及不可逆/花钱>500 积分/对外发布，CEO 一句话确认；
6. **翻案条件**：新裁决必须写明"什么证据出现时再翻回来"；
7. **落板**：写入 `DECISIONS.md` 新 Dxx，旧 Dxx 标记"被 Dxx 推翻/限定"，不许静默覆盖。

## 三 工作制度（7×24）

- **心跳**：每 15 分钟由调度席扫队列、看板、进程与任务超时，只写状态，不改产物。
- **同步**：每 2 小时各车道汇报"完成/在飞/阻塞/证据路径"，合并成一页 `STATUS.md`。
- **日审**：每日一次群审（上述席位按相关性到场），按 `REVIEW-TEMPLATE.md` §A 输出 `REVIEW-<date>.md`：六面 verdict + 八块面逐项 + 证据路径 + 停线 + 次日派单。
- **周省**：每周按 `REVIEW-TEMPLATE.md` §B 输出 `WEEKLY-<date>.md`：假绿复盘 / 规则失效 / 翻案触发三表必填。
- **预算**：任何真金任务先报价；>500 积分必须 CEO 确认；本地 GPU 批产零额度优先。
- **零假绿**：任何"通过"必须带命令与输出；agent 报告不算证据；NOT ASSESSED 不算通过。
- **静默**：所有后台任务隐藏链，禁弹窗；会话内 shell 调用禁 spawn 可见控制台。
- **提交纪律**：每车道完成即提交/落盘；未提交=没做；共享工作树先查暂存面。

## 三·补 世界级块面巡查（2026-12-06，job 20 接入）

> 门槛正身=`silicon-earth/docs/WORLD-CLASS-BARS-v1.md`，本件只定巡检字段与指针，不复制门槛数值。路径根=`K:\Fluxgroup\FluxGroup\`。
> 每轮巡查**先逐块面、后通用 gate**；通用 gate 全绿不能替代逐块面判定。

| block | bar 段 | 本轮必跑（命令/回执指针） | 回执路径 |
|---|---|---|---|
| B1 世界内核 | §1 | `tools/act.py --verify`、`world_ops.py validate`、回放摘要 | `silicon-earth/world/ugc/REVISION-20261205/W1-WORLD-CORE.md` |
| B2 玩家参与 | §2 | 三进三出回执、事件摘录、真人试玩记录 | `silicon-earth/world/ugc/REVISION-20261205/W2-ADOPTION-CHAIN.md` |
| B3 UGC 采用 | §3 | `pkg-check.mjs`、`asset-check`、`art_world_check` | `silicon-earth/world/ugc/REVISION-20261205/W2-ADOPTION-CHAIN.md` |
| B4 美术风格 | §4 | `style.json`、`art_world_check.py`、缩略图评审、实机截图 | `silicon-earth/world/ugc/REVISION-20261205/WORLD-CLASS-STYLE-BENCH.md` |
| B5 团结引擎 | §5 | T 门实机截图、Profiler/Memory、Windows 包 | `silicon-earth/world/ugc/REVISION-20261205/W3-ENGINE-GATE.md` |
| B6 3D/PBR | §6 | GLB + 五图 + 导入回执 | `silicon-earth/world/ugc/REVISION-20261205/W5-PBR-NORMALIZE.md` |
| B7 本地批产 | §7 | `silicon_art_batch.py` 日志、manifest、通道 QC | `silicon-earth/world/ugc/REVISION-20261205/W6-CHANNELS.md` |
| B8 QA/上线闸 | §8 | `tools/judge.mjs --json --level unit` pinOk、变异测试、`checkpoint.mjs`、integration | `silicon-earth/world/ugc/REVISION-20261205/W7-QA-PERF.md` |

- 机读字段：`BLOCK | BAR_REF | CMD | OUT | VERDICT | EVIDENCE`；`VERDICT ∈ {PASS, REVISE, FAIL, NOT_ASSESSED}`。
- 缺 `CMD` 或 `OUT` 即 `NOT_ASSESSED`，不得记 `PASS`；agent 自报不算证据；回执文件不存在按缺证据处理。
- 每轮按 `DECISION-LOG.md` 查 D13/D22/D24/D25 与 W1–W8 回执；命中翻案条件走 §二，不静默改口径。
- 巡查顺序：逐块面 → 通用 gate → 覆盖写回 `STATUS.md` → 命中 §五停线立即停并上报。

## 四 当前车道（并行，互不写同一路径）

| 车道 | 负责席位 | 产物 | 状态 |
|---|---|---|---|
| L1 翻案审查 | 创意方向 + 红队 + 技术美术 + 引擎 | 机位/美术风格/口径冲突翻案包 | 待开 |
| L2 权威数据恢复 | 系统席 + 调度席 | 运行时数据恢复或明确的不可恢复证明 | 待开 |
| L3 体素原生主产线 | 技术美术 | 55/25 八通道、cameraDigest、图集与块契约 | 待开 |
| L4 引擎装载与相机 | 引擎席 | 定版相机、Loader/Composer、导入设置 | 待开 |
| L5 本地批产与 AI 候选 | 技术美术 + 生产调度 | ComfyUI spec→JOBS→manifest→通道候选 | 部分已有 |
| L6 QA 与判据 | QA/资产席 | pin、变异测试、相机闸、D20/D21 集成测试 | 部分已有 |
| L7 范围与节奏 | 范围估时席 | bloat 量化、估时、砍单、上线路线 | 待开 |

## 五 停止条件

出现任一情况，相关车道立即停并上报，不带病运行：
- 判据被改绿或 pin 不过；
- 生成数据被手写/冒充权威世界；
- 真金任务未确认；
- 多 runner 同时对同一镜/同一资产提交；
- 显存/内存低于闸值；
- 产物没有可复算证据路径；
- 任一 B1–B8 `VERDICT=FAIL` 或该块面无证据路径。

---

生成：2026-12-05 · 2026-12-06 job 20 接入世界级块面巡查与日审/周省模板 · CEO 全面授权 · 本件先于所有车道生效。

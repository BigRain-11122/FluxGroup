# 决策日志索引（7×24 巡查用）

> 只存指针，不复制长文。裁决正身=`silicon-earth/docs/DECISIONS.md`（冲突以它为准）；门槛正身=`silicon-earth/docs/WORLD-CLASS-BARS-v1.md`；制度正身=`silicon-earth/docs/GOVERNANCE-7X24-v1.md`。
> 路径根=`K:\Fluxgroup\FluxGroup\`。回执路径不存在 = `NOT_ASSESSED`，不等于 `PASS`。本件只加行，不改 DECISIONS.md 正文。

## 1 裁决指针

| ID | 主题 | 正身 | 一句话 | 状态 |
|---|---|---|---|---|
| D13 | 产品方向/首个可玩 | `DECISIONS.md` §D13 | 首发=两名真人+居民共营一店，先验三处留痕/离线后果/作品采用 | 有效 |
| D22 | M1 口径 | `DECISIONS.md` §D22 | M1=P0–P5+A1–A10；D18–D21 降可验件底座；禁造 day1 | 有效（R5 部分解锁） |
| D23 | 双定版 | `DECISIONS.md` §D23 | ortho13 与 48m 域都不改，裁切由 pan 承担 | 有效 |
| D24 | 机位/风格翻案 | `DECISIONS.md` §D24 | 错的是参考图；D18/D23 不翻；旧平色口径废，`style.json` 新正典 | 有效 |
| D25 | 运行时数据恢复 | `DECISIONS.md` §D25 | day573 真快照已恢复；day685/people/memory/bonds 仍缺 | 有效（限定 D22 事实） |

## 2 翻案条件指针（缩写，不展开）

| ID | 触发 token | 正身位置 |
|---|---|---|
| D13 | 阶段假设被 D22 条件①④命中 | `DECISIONS.md` §D22 末段 |
| D22 | P2 加载器证伪 / A1–A10 需 D20 四工具 / ortho 按 D23 改 / day685 与 D13 冲突 | `DECISIONS.md` §D22 末段 |
| D23 | CEO 要求一屏看全 48m 且接受重算 digest 与重烘 | `DECISIONS.md` §D23 末段 |
| D24 | CEO 改口 / 机位闸两次失败 / 判据被改绿 / 缩略图不可读 / 成本越闸 / 证据冲突坐实 | `world/ugc/REVISION-20261205/REVERSAL-D24-CAMERA-STYLE.md` §八 |
| D25 | day685 或 people/memory/bonds 出现真原始字节 | `DECISIONS.md` §D25 §4–5 |

> 翻案按 `GOVERNANCE-7X24-v1.md` §二七步；>500 积分 / 不可逆 / 对外发布需 CEO 一句话。新裁决落 `DECISIONS.md` 新 Dxx，本表只补一行。

## 3 L1–L7 回执指针

| 车道 | job | 块面 | 回执/证据路径 | 状态源 |
|---|---|---|---|---|
| L1 翻案审查 | 7 | 机位/风格 | `world/ugc/REVISION-20261205/REVERSAL-D24-CAMERA-STYLE.md` | `silicon-earth/docs/STATUS.md` |
| L2 权威数据 | 8 | day573 | `world/ugc/REVISION-20261205/RUNTIME-DATA-RECOVERY.md` | `silicon-earth/docs/STATUS.md` |
| L3 体素主产线 | 9 | B4 通道 | `world/ugc/tools/palette.mjs`；`voxel-render2.mjs`；`tools/sd/align.py` | `silicon-earth/docs/STATUS.md` §门禁快照 |
| L4 引擎接口 | 10 | B5 | `world/ugc/REVISION-20261205/ENGINE-INTERFACE.md` | `silicon-earth/docs/STATUS.md` |
| L5 本地批产 | — | B7 | `world/ugc/tools/silicon_art_batch.py`；`silicon_art_post.py` | `silicon-earth/docs/STATUS.md` §三条美术管线实测 |
| L6 QA 判据 | 11 | B8 | `world/ugc/tools/verify-pin.mjs`；`mutation-test.mjs`；`judge.mjs`；`checkpoint.mjs` | `silicon-earth/docs/STATUS.md` §门禁快照 |
| L7 上线节奏 | 12 | 路线 | `world/ugc/REVISION-20261205/ROADMAP-7X24.md` | `silicon-earth/docs/STATUS.md` |

## 4 W1–W8 回执指针

| 车道 | job | bar 块 | 约定回执路径 | 状态 |
|---|---|---|---|---|
| W1 世界内核 | 13 | B1 | `world/ugc/REVISION-20261205/W1-WORLD-CORE.md` | 未落盘=`NOT_ASSESSED` |
| W2 UGC 采用链 | 14 | B2/B3 | `world/ugc/REVISION-20261205/W2-ADOPTION-CHAIN.md` | 未落盘=`NOT_ASSESSED` |
| W3 引擎定版/T 门 | 15 | B5 | `world/ugc/REVISION-20261205/W3-ENGINE-GATE.md` | 未落盘=`NOT_ASSESSED` |
| W4 美术风格锚 | 16 | B4 | `world/ugc/REVISION-20261205/WORLD-CLASS-STYLE-BENCH.md` | 未落盘=`NOT_ASSESSED` |
| W5 PBR 归一 | 17 | B6 | `world/ugc/REVISION-20261205/W5-PBR-NORMALIZE.md` | 以文件实测为准 |
| W6 通道链 | 18 | B7 | `world/ugc/REVISION-20261205/W6-CHANNELS.md` | 未落盘=`NOT_ASSESSED` |
| W7 QA/性能 | 19 | B8 | `world/ugc/REVISION-20261205/W7-QA-PERF.md` | 未落盘=`NOT_ASSESSED` |
| W8 治理 | 20 | 制度 | `silicon-earth/docs/GOVERNANCE-7X24-v1.md`；`DECISION-LOG.md`；`REVIEW-TEMPLATE.md` | 本件=W8 回执 |

> 巡查先查文件存在与命令输出，再改状态列；只写指针，不在本件展开报告正文。

## 5 维护

- 新裁决/回执：只补一行；日期与 job 号写在行内，不改历史行。
- 旧 Dxx 被推翻：在正身标"被 Dxx 推翻/限定"，本表状态列同步，不删历史行。
- 缺证据、路径失效、口径冲突：记入 `REVIEW-<date>.md` §A3 或 `WEEKLY-<date>.md` §B2，不在本件判定。

## 6 巡查回执（2026-12-06 01:55）

| 轮次 | 回执 | 逐块面判定 | 停线 |
|---|---|---|---|
| 2026-12-06 01:55 | `silicon-earth/REVIEW-20261206-0155.md` | B1 PASS；B2/B3/B4/B6/B7/B8 CONCERNS；B5 BLOCK | 无 |
| 2026-12-06 03:53 | `silicon-earth/REVIEW-20261206-0353.md` | 同上；本轮补 B4 缩略评审板，正式 verdict 仍 NOT_ASSESSED | 无 |
| 2026-12-06 05:53 | `silicon-earth/REVIEW-20261206-0553.md` | 同上；B4 正式六面 verdict=按指令改（构图3/光3/色3/材质2/表演1/叙事2） | 无 |
| 2026-12-06 07:53 | `silicon-earth/REVIEW-20261206-0753.md` | 同上；B6 从归一模型本体烘焙 normal/AO，roughness/metallic 仍占位 | 无 |
| 2026-12-06 09:55 | `silicon-earth/REVIEW-20261206-0955.md` | 同上；B4 按指令重出候选 FAIL（颜色闸与视觉闸均不过），候选作废 | 无 |
| 2026-12-06 13:54 | `silicon-earth/REVIEW-20261206-1354.md` | B1 从 PASS 降为 CONCERNS（权威 day573 无 `by=player` 事件）；B2/B3/B4/B6/B7/B8 CONCERNS；B5 BLOCK | 无 |
| 2026-12-06 15:54 | `silicon-earth/REVIEW-20261206-1554.md` | B1 仍 CONCERNS（证据缺口未消）；B2/B3/B4/B6/B7/B8 CONCERNS；B5 BLOCK | 无 |
| 2026-12-06 17:53 | `silicon-earth/REVIEW-20261206-1753.md` | B1 仍 CONCERNS；B4/B7 新增 G-DESIGN 笔触与风格矩阵候选；B5 BLOCK | 无 |
| 2026-12-06 19:53 | `silicon-earth/REVIEW-20261206-1953.md` | B1 仍 CONCERNS；B7 本地质量 v2 相对短名单但严格门槛未全过；B5 BLOCK | 无 |
| 2026-12-07 01:30 | `silicon-earth/REVIEW-20261207-0130.md` | 门禁全绿；两处巡查误用更正（相机用 beauty、pkg 用正例包）；B1 CONCERNS；B5 BLOCK；在飞工具/G-DESIGN 不冒充资产 | 无 |
| 2026-12-07 03:53 | `silicon-earth/REVIEW-20261207-0353.md` | 门禁全绿；B7 美术产线4图过机械质量门+看门狗自愈实证（仍G-DESIGN）；B1 CONCERNS；B5 BLOCK；停线未触发 | 无 |
| 2026-12-07 05:53 | `silicon-earth/REVIEW-20261207-0553.md` | 门禁全绿；B7 产线进程活但队列 idle-empty 空转2h需生产席补活；B1 CONCERNS；B5 BLOCK；停线未触发 | 无 |
| 2026-12-07 07:54 | `silicon-earth/REVIEW-20261207-0754.md` | 门禁全绿；B7 产线 idle-empty 空转连续两轮未消（看门狗07:42自愈但无活）；B1 CONCERNS；B5 BLOCK；停线未触发 | 无 |
| 2026-12-07 09:53 | `silicon-earth/REVIEW-20261207-0953.md` | 门禁全绿；B7 产线 idle-empty 空转连续三轮未消（manifest停4张，建议决策轮升格）；B1 CONCERNS；B5 BLOCK；停线未触发 | 无 |
| 2026-12-07 11:54 | `silicon-earth/REVIEW-20261207-1154.md` | 门禁全绿；B7 产线 idle-empty 空转连续四轮未消（11:30日志仍IDLE，需补活/升格）；B1 CONCERNS；B5 BLOCK；停线未触发 | 无 |
| 2026-12-07 13:52 | `silicon-earth/REVIEW-20261207-1352.md` | 门禁全绿；B7 产线 idle-empty 空转连续五轮未消（manifest停4张，需补活/升格）；B1 CONCERNS；B5 BLOCK；停线未触发 | 无 |
| 2026-12-07 15:52 | `silicon-earth/REVIEW-20261207-1552.md` | 门禁全绿；B5 部分推进（编译+真 3D 截图+64 帧矩阵）但 G-E0 未判定/G-E1–G-E5 未跑，仍 BLOCK；B7 idle-empty 连续六轮；B1 CONCERNS；停线未触发 | 无 |
| 2026-12-07 17:53 | `silicon-earth/REVIEW-20261207-1753.md` | 门禁全绿；B5 仍 BLOCK（G-E0 未判定/G-E1–G-E5 未跑）；B7 idle-empty 连续七轮（PID 18844 在跑但无活）；B1 CONCERNS；停线未触发 | 无 |
| 2026-12-07 19:52 | `silicon-earth/REVIEW-20261207-1952.md` | 门禁全绿；B5 仍 BLOCK（G-E0 未判定/G-E1–G-E5 未跑）；B7 idle-empty 连续八轮；B1 CONCERNS；停线未触发 | 无 |
| 2026-12-07 21:52 | `silicon-earth/REVIEW-20261207-2152.md` | 门禁全绿；B5 仍 BLOCK；B7 idle-empty 连续九轮；B1 CONCERNS；统计命令笔误当场修正；停线未触发 | 无 |
| 2026-12-07 23:52 | `silicon-earth/REVIEW-20261207-2352.md` | 门禁全绿；B5 仍 BLOCK；B7 idle-empty 连续十轮；B1 CONCERNS；远端 5 个 subsidiaries/cph4/skills/agents 提交已快进对齐、不碰硅基世界；停线未触发 | 无 |
| 2026-12-08 01:53 | `silicon-earth/REVIEW-20261208-0153.md` | 门禁全绿；B5 仍 BLOCK；B7 idle-empty 连续十一轮；B1 CONCERNS；远端 1 个 skills 提交已快进对齐；停线未触发 | 无 |
| 2026-12-08 03:52 | `silicon-earth/REVIEW-20261208-0352.md` | 门禁全绿；B5 仍 BLOCK；B7 idle-empty 连续十二轮；B1 CONCERNS；远端与本地一致；停线未触发 | 无 |
| 2026-12-08 05:52 | `silicon-earth/REVIEW-20261208-0552.md` | 门禁全绿；B5 仍 BLOCK；B7 idle-empty 连续十三轮；B1 CONCERNS；远端与本地一致；停线未触发 | 无 |
| 2026-12-08 07:53 | `silicon-earth/REVIEW-20261208-0753.md` | 门禁全绿；B5 仍 BLOCK；B7 idle-empty 连续十四轮（PID 36424 在跑但无活）；B1 CONCERNS；停线未触发 | 无 |
| 2026-12-08 09:53 | `silicon-earth/REVIEW-20261208-0953.md` | 门禁全绿；B5 仍 BLOCK；B7 idle-empty 连续十五轮（PID 36928 在跑但无活）；B1 CONCERNS；停线未触发 | 无 |
| 2026-12-08 11:52 | `silicon-earth/REVIEW-20261208-1152.md` | 门禁全绿；B5 仍 BLOCK；B7 idle-empty 连续十六轮；B1 CONCERNS；远端与本地一致；停线未触发 | 无 |
| 2026-12-08 13:53 | `silicon-earth/REVIEW-20261208-1353.md` | 门禁全绿；B5 仍 BLOCK；B7 idle-empty 连续十七轮（PID 35240 在跑但无活）；B1 CONCERNS；停线未触发 | 无 |
| 2026-12-08 15:52 | `silicon-earth/REVIEW-20261208-1552.md` | 门禁全绿；全面去版权化文本/路径层完成并推送，L3 画面待复核；B5 仍 BLOCK；B7 idle-empty 连续十八轮；B1 CONCERNS；停线未触发 | 无 |
| 2026-12-08 17:53 | `silicon-earth/REVIEW-20261208-1753.md` | 门禁全绿；B5 仍 BLOCK；B7 idle-empty 连续十九轮（PID 35240 在跑但无活）；B1 CONCERNS；停线未触发 | 无 |

> W1–W8 与 S1–S5 回执文件本轮已逐条核验存在（前表 §4 的 `NOT_ASSESSED` 为建表时状态，保留历史行）；真实状态以上表与 `STATUS.md` 为准。

## 7 设计先行与管线锁定（2026-12-06 11:00）

| 类别 | 回执 | 状态 |
|---|---|---|
| 美学定义 | `world/ugc/DESIGN/AESTHETIC-DEFINITION-v1.md` | 文档完成；五类参考（废土二次元/未来科学/赛博机体/美式三维动画工作室/欧美 3A 工作室）与反例边界在 §12–§13 |
| 四栋单体 | `world/ugc/DESIGN/BUILDINGS/{REPAIR-SHOP,CORNER-SHOP,POWER-STATION,GABLE-HOUSE}-CONCEPT-v1.md` | 文档完成；落地 NOT_ASSESSED |
| 动态环境表现门 | `REVISION-20261205/SCALE/P2-DYNAMIC-ENV-SPEC.md` | 结构 FAIL：shadow projector 写死 cos60°；G-E0–G-E5 NOT_RUN |
| 材质区域重绘 | `REVISION-20261205/SCALE/P3-MATERIAL-REGION-REDRAW.md` | 配方完成；A/B 参数未测，首次 canny 作业失败 |
| 管线锁定 | `world/ugc/DESIGN/PIPELINE-LOCK-v1.md` | G-DESIGN 文档过；G-TECH NOT_RUN/STRUCTURAL_FAIL；G-ART/G-PROD/G-SCALE 未过 |

> CEO 硬令：美术管线未锁、技术流程未定、表现未过之前，不准扩量、不准上线、不准用愿景跳门。

## 8 G-TECH 代码级修复（2026-12-06 11:12，job 34）

| 项 | 路径 | 状态 |
|---|---|---|
| 投影器相机常数 | `world/ugc/tuanjie/FluxStreet/Assets/Flux/Shaders/FluxShadowProjector.shader` | 旧 `cos60°/0.866` 已移除；改为世界 XZ 剪切 + `TransformWorldToObjectDir(..., false)`；静态扫描零命中 |
| 框架文档机位 | `world/ugc/UGC-ASSET-FRAMEWORK-v1.md` | D24 勘误为 55°/偏转25°/ortho13，绑定 `cameraDigest sha256:db601ffa…` |
| 动态环境规格 | `REVISION-20261205/SCALE/P2-DYNAMIC-ENV-SPEC.md` | §0.1 记录代码修复；G-E1 仍 NOT_RUN，待截图矩阵与角度标定 |

> 本轮只清掉 E3 投影器相机常数一项；T 门、定版场景、24h/天气/四季、深度遮挡、Profiler 仍缺，G-TECH 未 PASS，G-ART/G-PROD/G-SCALE 继续冻结。

## 9 用户定谳的视觉方向（2026-12-06 13:54）

| 类别 | 回执 | 状态 |
|---|---|---|
| 明亮正向科技美式三维动画工作室风 | `world/ugc/CONCEPT/COLOR-DIRECTION-v4-SUNNY-WESTERN-3D-STUDIO.md` | 取代 v2/v3 灰暗低饱和口径；机位 digest 不变 |
| 基于现实高于现实 / 全年龄 / Steam 差异 | `world/ugc/CONCEPT/REALITY-ABOVE-REALITY-v1.md` | 冲突靠职能/站队/色位/空缺表达，不靠阴暗 |
| 动物都市研究与改造 | `world/ugc/CONCEPT/INDEX.md` §3b–3d | 6 份研究 + 3 份势力文化 kit + 亮版概念图；概念候选非资产 |
| 笔触回归 | `world/ugc/CONCEPT/BRUSHWORK-REFERENCE-v1.md` | 用户建议采纳；v4 亮版之上加厚笔触与硬边材质区；非 D24 翻案 |
| 风格矩阵 | `world/ugc/CONCEPT/STYLE-MATRIX-v1.md` + `STYLE-MATRIX-MANIFEST.json` | 8 风格候选；E/G/H 强候选，A/C 暗调反证，D 判负；非资产 |

> 本条不是 D24 翻案：55/25/ortho13 与 cameraDigest 不变，只改色彩情绪方向与呈图判据。旧灰暗图不得作为新出图基准。

## 10 本地绘图品质攻坚·根因定谳（2026-12-06 20:5x）

| 项 | 结论 | 证据/正身 |
|---|---|---|
| 旧判负根因 | SDXL 全链（Depth/Canny/img2img/DetailDaemon）v1–v3 判负的真因是**链路选型错**，不是提示词或节点 | `world/ugc/CONCEPT/LOCAL-QUALITY/EVALUATION-v1.json`、`EVALUATION-v2.json` |
| 正路 | Qwen-Image-2512 + Turbo LoRA（2steps）+ AuraFlow shift=3 + cfg=1，出图质感远超本地 SDXL | `subsidiaries/cph4/fleet/mv-album-001-original/kf-workflows/wf_qwen_image_2512_2steps.json`；`smoke_qwen2512_2steps_00001_.png`（01:21 落盘实证） |
| 本轮产物 | v7 欧美 3A 工作室厚笔触+日式手绘动画导演配色 三单体（REPAIR/KIOSK/ENERGY），1024²，队列空后自动连烧 | `.codely-cli/tmp/qwen_v7_watchdog.py`；`world/ugc/subsidiaries/media/silicon-art/local-quality-test/v4-qwen-turbo/manifest.json` |
| 门禁纪律 | 图未出、未经 v7 六面 rubric 盲评前，标记 G-DESIGN 概念候选，不冒充 G-ART / 资产 | `world/ugc/CONCEPT/LOCAL-QUALITY/EVALUATION-Rubric-v1.md` |

> 本条不翻 D24：机位 digest 不变。待三图落盘后另起 EVALUATION-v3 与 contact sheet 供 CEO 拍板；此前一律 NOT_ASSESSED。

## 11 ComfyUI 单卡仲裁总控 + 多方面提升纲领（2026-12-06 21:5x）

| 项 | 结论 | 证据/正身 |
|---|---|---|
| 算力根因 | 单卡 8188 被多产线直接 `/prompt`，无统一排队；实测 H3 批完空转 28 分钟、硅基美术 Qwen 被挤到队尾 | `subsidiaries/cph4/fleet/COMFY-ARBITER-v1.md` §一 |
| 总控 | 统一 backlog + 优先级 + 空闲补下一个 + 产物回收 + 让路合规；不新造 GPU 锁，复用 comfy_guard 让路旗标 | `subsidiaries/cph4/tools/fleet/comfy_arbiter.py`（自检 PASS）；`COMFY-ARBITER-v1.md` |
| 落地 | 隐藏任务 `FluxGroup-ComfyArbiter` 每分钟一跳；v7 impasto 测试 2 seed 已入队 priority 95 | `subsidiaries/cph4/fleet/state/comfy-arbiter.json`；`comfy-arbiter-events.jsonl` |
| 多方面提升 | CEO 裁决「不仅模型」；七维按 ROI 排序，模型 DONE，提示词/控制信号 P0，风格 LoRA P1，后处理实测杠杆低 | `world/ugc/CONCEPT/LOCAL-QUALITY/MULTI-LEVER-PLAN-v1.md` |
| 提示词 P0 | Qwen v7 六段式词表（厚涂 impasto/Japanese Hand-drawn Animation Studio 配色/材质分区/质感强化），2 seed 待验证假设 | `world/ugc/CONCEPT/LOCAL-QUALITY/QWEN-V7-PROMPT-SPEC-v1.md` |
| 后处理诚实结论 | A/B/C 三档实测：A≈原图、B/C 分色放大原图高光至过曝；后处理救不了生成阶段工艺差距，默认 A 档 | `world/ugc/tools/v7_postprocess.py`；`post/V4Q-REPAIR-PP-*.png` |

> 本条不翻 D24：机位 digest 不变。所有出图=G-DESIGN 概念候选，未经 rubric 六面盲评不冒充 G-ART/资产。

## 12 动态环境实现回执（2026-12-07 15:39，job 59）

| 项 | 回执 | 状态 |
|---|---|---|
| 24h/四季/天气实现 | `silicon-earth/docs/ENVIRONMENT-IMPLEMENTATION-20261207.md` | Built-in RP 方案落地；新增 `SiliconEnvironmentController.cs`、`SiliconEnvironmentBuild.cs`、`EnvironmentShowcase.unity` |
| 引擎编译与实机截图 | 同上 §3.1–3.2 | Tuanjie 2022.3.62t15 编译通过；1920×1080 D3D 主图 314871B，真 3D 块体+实时阴影 |
| 64 帧矩阵 | `silicon-earth/modules/m-a4-engine/project/Build/EnvironmentMatrix/matrix-sidecar.json`（本地 gitignored） | 4 时刻 × 4 天气 × 4 季节捕获完成；`gate=G-E0-capture-not-verdict`，cameraDigest 未漂移 |
| 门判定 | 同上 §4 | G-E1–G-E5 仍未跑/NOT_ASSESSED；B5 仍 BLOCK，不冒充 PASS |
| 提交 | `5823b0ce1` | `feat(silicon-earth): implement 24h weather seasons in Tuanjie and upload latest`，已推 `origin/main` |

> 本条不翻 D24/D25：只动渲染层，不写世界时间/天气事件；相机常量与 `cameraDigest` 不变。

生成：2026-12-07 · W8/job 20/59 · 指针索引，正文见正身。

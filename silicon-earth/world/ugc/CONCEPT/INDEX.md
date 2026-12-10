# 硅基世界全案概念设定索引 v1（2026-12-06）

> 用户令：拉齐 2D 美术、世界观、策划、系统等专家，基于正典做完整前期概念设定，使用 seedream_pro 生成关键图，**不无中生有**。
> 本页只做索引与边界声明；正典冲突以 `silicon-earth/docs/CHARTER.md`、`DECISIONS.md`、`SILICON-WORLD-PLAY-v0.2.md`、`modules/m-w1-regions/data/regions.json`、`modules/m-p1-resident/src/census/assign_powers.py`、`silicon-earth/world/ugc/style.json` 为准。
> 本轮所有产物是**前期概念设定与候选图**，不是已验收资产、不是 Work 包、不是热更素材；CF/I 判定见各文档标签。

## 1. 设定文档

| 文档 | 席位 | 作用 |
|---|---|---|
| `WORLD-ART-BIBLE-v1.md` | 美术总监 | AAA 级 2D/2.5D 视觉总纲：形体、价值、色彩、材质、光、细节、缩略、反油腻反漂移、呈图验收 |
| `FACTION-VISUAL-SYSTEM-v1.md` | 世界观/势力 | 9 势力 / 4 阵营视觉识别、目标资源冲突反推、建筑语言、玩家接口、九系统映射 |
| `REGION-KEY-ART-v1.md` | 环境概念 | R01–R09 关键场景规格与 Seedream Pro prompt，82 处 [INFERRED]、36 处 [NEEDS CEO] |
| `RESIDENT-VISUAL-SYSTEM-v1.md` | 角色设计 | 七面/五公理→形体、八职能剪影、记忆跨度载体、三原型、一致性锁、Sheet 规格 |
| `PROP-ARCH-KIT-v1.md` | 道具/模块建筑 | 16 件 KITS、五几何四占位、材质分区、磨损、挂点/净空/事件接口、Reject Checklist |
| `COLOR-LIGHT-SCRIPT-v1.md` | 色彩/灯光 | 70/20/10 色脚本、九区/四阵营变体、24h/天气/四季、albedo 不带光、三类审计 |
| `UI-VISUAL-SYSTEM-v1.md` | UI/UX | 非读心式 HUD、状态三件套、关系/账/名声/传闻/纪年可视化、图标十族、WCAG 对比 |
| `GAMEPLAY-SYSTEM-CONCEPT-v1.md` | 策划/系统 | 六入口→九系统矩阵、三处留痕、首街三进三出、回访三结局、A1–A10 映射 |
| `CANON-AUDIT-v1.md` | 红队/审计 | 24 条正典硬约束、9 个无中生有陷阱、七份文档检查表、gate-rigor 六问 |

## 2. 上游正典/约束（本轮不重写）

- `silicon-earth/docs/design/WORLD-UNDERSTANDING-v1.md`：世界观/势力/九系统理解件，明确正典、反推、待裁决。
- `silicon-earth/docs/design/AESTHETIC-DEFINITION-v1.md` 与 `silicon-earth/world/ugc/DESIGN/AESTHETIC-DEFINITION-v1.md`：美学定义及反例边界。
- `silicon-earth/world/ugc/DESIGN/PROFESSIONAL-ART-STUDY-v1.md`：Steam/ArtStation/GDC/80.lv 专业学习结论。
- `silicon-earth/world/ugc/DESIGN/COLOR-DIRECTION-v2.md`：低饱和 70/20/10 色脚本与六面批判。
- `silicon-earth/world/ugc/DESIGN/PIPELINE-LOCK-v1.md`：G-DESIGN→G-TECH→G-ART 管线锁。
- `silicon-earth/world/ugc/DESIGN/BUILDINGS/*-CONCEPT-v1.md`：四栋单体概念（维修铺、街角商店、能源站、坡顶住宅）。

## 3. Seedream Pro 关键图

| 图 | 任务 ID | 路径 |
|---|---|---|
| 世界总览 | `6b14ddff65d951128a67a096` | `images/WORLD-OVERVIEW-seedpro.jpg` |
| R01 协议洲 | `6b14df5365d951128a6b21d3` | `images/R01-PROTOCOL.png` |
| R02 产能洲 | `6b14df69ce3dfcf98efe182b` | `images/R02-PRODUCTION.png` |
| R03 法规洲 | `6b14df75326dd6eaec61df09` | `images/R03-LAW.png` |
| R04 能量洲 | `6b14df84c7c4b1fa88dfcf5c` | `images/R04-ENERGY.png` |
| R05 资本洲 | `6b14df99ce3dfcf98efe200f` | `images/R05-CAPITAL.png` |
| R06 新洲 | `6b14dfaa326dd6eaec61e93c` | `images/R06-NEWCITY.png` |
| R07 裂谷 | `6b14dfb7326dd6eaec61eba1` | `images/R07-RIFT.png` |
| R08 封锁区 | `6b14dfcece3dfcf98efe2593` | `images/R08-LOCKDOWN.png` |
| R09 边境 | `6b14dfdfce3dfcf98efe26fb` | `images/R09-BORDER.png` |
| 九区接触表 | — | `images/NINE-REGIONS-CONTACT-SHEET.jpg` |

生成参数：`doubao-seedream-5-0-pro-260628`，九区图 1152×1152 / transparent alpha / isSegmentation=true；世界总览 1536×864。模型与任务 ID 以 `MANIFEST.json` 为准。

## 3b. 《动物都市动画》研究与改造件（2026-12-06 追加）

| 类型 | 路径 |
|---|---|
| 世界观/城市研究 | `RESEARCH-ANIMAL-CITY-ANIMATION-WORLD-v1.md`（22 条 R1–R22、8 条 DO NOT COPY） |
| 叙事/主题研究 | `RESEARCH-ANIMAL-CITY-ANIMATION-NARRATIVE-v1.md` |
| 角色/表演研究 | `RESEARCH-ANIMAL-CITY-ANIMATION-CHARACTER-v1.md` |
| 视觉/色彩研究 | `RESEARCH-ANIMAL-CITY-ANIMATION-VISUAL-v1.md`（V1–V29 + 硅基迁移节） |
| 受众/商业研究 | `RESEARCH-ANIMAL-CITY-ANIMATION-AUDIENCE-v1.md` |
| 制作技术研究 | `RESEARCH-ANIMAL-CITY-ANIMATION-TECH-v1.md`（待回） |
| 改造总规格 | `ANIMAL-CITY-ANIMATION-TRANSFORM-v1.md` |
| 配色/场景/道具/灯光全表 | `ANIMAL-CITY-ANIMATION-TRANSFORM-COLOR-SCENE-PROP-LIGHT-v1.md` |
| 服化道/设计感 | `ANIMAL-CITY-ANIMATION-TRANSFORM-COSTUME-MAKEUP-PROPS-DESIGN-v1.md` |

改造样图（Seedream Pro）：`images/ANIMAL-CITY-ANIMATION-TRANSFORM-COLOR-SCRIPT.jpg`、`images/ANIMAL-CITY-ANIMATION-TRANSFORM-PROP-SHEET.jpg`、`images/ANIMAL-CITY-ANIMATION-TRANSFORM-LIGHTING.jpg`、`images/ANIMAL-CITY-ANIMATION-TRANSFORM-R03-HERO.png`、`images/ANIMAL-CITY-ANIMATION-TRANSFORM-COSTUME-PROPS-v2.jpg`。`ANIMAL-CITY-ANIMATION-TRANSFORM-COSTUME-PROPS.jpg` v1 因出现动物耳判负，不采用。

## 3c. 明亮正向与全球化审美修正（2026-12-06 用户定谳）

| 类型 | 路径 |
|---|---|
| 明亮阳光科技美式三维动画工作室方向 | `COLOR-DIRECTION-v4-SUNNY-PIXAR.md` |
| 基于现实高于现实 / 全年龄 / Steam 差异化 | `REALITY-ABOVE-REALITY-v1.md` |
| 动物都市技术研究 | `RESEARCH-ANIMAL-CITY-ANIMATION-TECH-v1.md` |

亮版样图：`images/SUNNY-WORLD-OVERVIEW-v4.jpg`、`images/SUNNY-R06-MARKET-v4.png`、`images/SUNNY-COSTUME-PROPS-v4.jpg`。v2/v3 的灰暗低饱和口径作废；`ANIMAL-CITY-ANIMATION-TRANSFORM-COSTUME-PROPS-v2.jpg` 仅作较早职能化参考，视觉气质以 v4 亮版为准。

## 3d. 九势力文化/服化道/场景/道具（2026-12-06 job 40）

| 类型 | 路径 |
|---|---|
| 核心势力文化 | `FACTION-CORE-CULTURE-KIT-v1.md` |
| 依附/底层势力文化 | `FACTION-DEPENDENT-BOTTOM-CULTURE-KIT-v1.md` |
| 烂地势力文化 | `FACTION-BADLAND-CULTURE-KIT-v1.md` |
| 九势力接触表 | `images/FACTION-NINE-CONTACT-SHEET.jpg` |

九势力图：`images/FACTION-CORE-PROTOCOL.jpg`、`FACTION-CORE-PRODUCTION.jpg`、`FACTION-CORE-ENERGY.jpg`、`FACTION-DEPENDENT-LAW.jpg`、`FACTION-DEPENDENT-CAPITAL.jpg`、`FACTION-BOTTOM-UNOWNED.jpg`、`FACTION-BADLAND-RIFT.jpg`、`FACTION-BADLAND-LOCKDOWN.jpg`、`FACTION-BADLAND-BORDER.jpg`。法规方首版因内容安全审核失败，已改为“公共档案服务”表达并重出成功；九图均为 v4 明亮正向概念候选，不是资产。

## 3e. 风格矩阵 / 模型版本（2026-12-06 job 43）

| 类型 | 路径 |
|---|---|
| 风格矩阵规格 | `STYLE-MATRIX-v1.md` |
| 风格矩阵清单 | `STYLE-MATRIX-MANIFEST.json` |
| 风格矩阵接触表 | `images/STYLE-MATRIX-CONTACT-SHEET.jpg` |

八张变体：`STYLE-A-PAINTERLY.png`、`STYLE-B-ANIME.png`、`STYLE-C-PBR.png`、`STYLE-D-PIXAR-PRO.png`、`STYLE-E-WATERCOLOR.png`、`STYLE-F-HD2D.png`、`STYLE-G-CLAY.png`、`STYLE-H-BLUEPRINT.png`。本地无适合建筑/场景的风格 LoRA；本轮用 3 个 checkpoint + 采样器/提示词、云端 Seedream Pro/5.5 做差异。E/G/H 为强候选，A/C 是旧暗调反证，D 因主体漂移判负。

## 3f. 笔触参考回归（用户建议采纳）

| 类型 | 路径 |
|---|---|
| 笔触硬规则 | `BRUSHWORK-REFERENCE-v1.md` |
| 笔触版维修铺 | `images/BRUSHWORK-REPAIR-PRO.png` |
| 笔触版 R06 市场 | `images/BRUSHWORK-R06-MARKET-PRO.png` |

用户明确喜欢最初参考图的厚笔触、可见刷痕与手绘材质感；该偏好已升级为 v4 亮版之上的风格加法：8–24 px 主笔触、3–8 px 次笔触、硬边材质区、3–5 档明度、50% 缩略仍读得出笔触方向。两张新图为概念候选，不是资产。

## 3g. 干净未来科技废土方向（2026-12-06 job 45）

| 类型 | 路径 |
|---|---|
| 设计方向 v5 | `DESIGN-DIRECTION-v5-CLEAN-FUTURE-WASTELAND.md` |
| 维修铺 | `images/CLEANFUTURE-REPAIR.png` |
| R06 市场 | `images/CLEANFUTURE-R06-MARKET.png` |
| 协议洲校准庭 | `images/CLEANFUTURE-PROTOCOL.png` |

用户判负 v4 后段仍偏旧集市/重锈，v5 定义为：高 key 阳光 + 干净工程表面 + 轻量磨损 + 集成科技 + 少量暖旧色；删木质摊车、陶罐、面包、重锈、旧罩棚；保留 8–16 px 受控刷痕。三张为 G-DESIGN 概念候选，非资产。

## 3h. 单体建筑多模型变体矩阵（2026-12-06 job 46）

| 类型 | 路径 |
|---|---|
| 12 建筑 prompt 卡 | `SINGLE-BUILDING-VARIANTS-v1.md` |
| 15 候选清单 | `SINGLE-BUILDING-VARIANTS-MANIFEST.json` |
| 接触表 | `images/BUILDING-VARIANTS-CONTACT-SHEET.jpg` |

15 张候选：本地 3 checkpoint × 3 建筑（repair/kiosk/energy）+ 云端 6 provider（seedream_pro/seedream/frontier_sunburst/frontier_flare/hy_image_v35/qwen_image）。本地 A（DreamShaper）最适合单体外景；本地 B（animagine）大量漂移成道具表，判负；本地 C 多为室内或概念表。云端 Kiosk/Resident 为强候选，Repair/Protocol/Border/Energy 为候选。全部供用户判断，不是资产。

## 3i. 本地生图质量攻坚（2026-12-06 job 47）

| 类型 | 路径 |
|---|---|
| 自评门槛 | `LOCAL-QUALITY/EVALUATION-RUBRIC-v1.md` |
| 本地能力审计 | `LOCAL-QUALITY/LOCAL-CAPABILITY-AUDIT-v1.md` |
| GitHub 开源流程调研 | `LOCAL-QUALITY/OPEN-SOURCE-WORKFLOW-RESEARCH-v1.md` |
| 模型/LoRA 调研 | `LOCAL-QUALITY/MODEL-LORA-RESEARCH-v1.md` |
| v1 全判负记录 | `LOCAL-QUALITY/EVALUATION-v1.json` |
| v2 相对短名单 | `LOCAL-QUALITY/EVALUATION-v2.json` + `LOCAL-QUALITY/SHORTLIST-CONTACT-v2.jpg` |

v1（DepthAnythingV2 + union + hires）全判负：草模深度被读成平面立面/道具。v2（Canny + img2img 低重绘 + hires + tiled VAE）明显改善，短名单 3 张：`shortlist/LQ2-DS-REPAIR.png`、`LQ2-DS-KIOSK.png`、`LQ2-SDXL-ENERGY.png`。严格门槛仍未全过（笔触偏弱、背景非干净 alpha），只供用户拍板，不冒充资产。

## 3j. 美术总监重置 v6/v7（2026-12-06 job 49）

| 类型 | 路径 |
|---|---|
| v6 赛博未来废土总纲 | `ART-DIRECTOR-RESET/ART-DIRECTION-v6-CYBER-FUTURE-WASTELAND.md` |
| 参考图重读 | `ART-DIRECTOR-RESET/REFERENCE-REREAD-v1.md` |
| 12 建筑 prompt 卡 | `ART-DIRECTOR-RESET/BUILDING-PROMPTS-v6-v1.md` |
| 主提示词系统 | `ART-DIRECTOR-RESET/MASTER-PROMPTS-v6.md` |
| 本地技术配方 | `ART-DIRECTOR-RESET/LOCAL-TECH-RECIPE-v4.md` |
| v7 欧美 3A 工作室笔触+日式手绘动画导演配色 | `ART-DIRECTOR-RESET/ART-DIRECTION-v7-BLIZZARD-GHIBLI.md` |
| v7 接触表 | `ART-DIRECTOR-RESET/images/V7-CONTACT-SHEET.jpg` |

v7 图像：`images/V7-REPAIR.png`、`V7-KIOSK.png`、`V7-ENERGY.png`。用户指定先锁定欧美 3A 工作室厚笔触与日式手绘动画导演式柔和二次元配色；三张为概念候选，逼迫方向从“干净白盒设备”转为“厚涂、冷暖分层、生活细节、技术外露”。仍是 G-DESIGN，不是资产。

## 4. 重要边界

- 世界人口只取 `regions.json` 合计 **12661**；禁止 27 / 12361 混入概念口径。
- day573 是已恢复真快照；day685 的 events/people/memory/bonds 仍缺，任何图与文案不得暗示 day685 权威数据存在。
- 势力目标与冲突目前是【INFERRED】，不是明文正典；39 vs 34/39 组织口径待裁决；317 无实体定义。
- 机位固定 55/25/ortho13，PPU96，cameraDigest `sha256:db601ffa…`；60°/yaw0 旧口径禁止回流。
- 色脚本以 v4 亮版为准：明亮正向、cream/light concrete 主导，20% 结构色，≤10% 点缀；禁阴暗近黑、霓虹、伪文字、可读文字、平色回流；冲突靠功能/站队/色位表达，不靠黑暗。
- 这些 Seedream Pro 图是概念候选；未过 G-DESIGN/G-TECH/G-ART、未过 asset-check/IoU/色数/引擎导入，不得当资产采用。

生成：2026-12-06 · job 37 · 美术总监 + 9 专家席并行。

# 硅基世界 · 美术与技术管线锁定 v1（2026-12-06）

> CEO 硬令：**先把美术管线打磨好、技术流程确定、美术表现通过，才准下一步**。实时阴影、24 小时、天气、四季不是"下一阶段装饰"，而是本管线必须通过的表现门。
> 本件只定义门槛与依赖，不复制各行正文；冲突时按权威链裁决。

## 0 权威链

`art-world-v1.json` > `style.json` > `DECISIONS.md` D24/D26/D27 > `WORLD-CLASS-BARS-v1.md` > `DESIGN/AESTHETIC-DEFINITION-v1.md` > 各建筑概念文档 > 工具默认/临时 spec。

五类参考只取设计语言、不照搬 IP：废土二次元 / 未来科学 / 赛博机体 / 美式三维动画工作室 / 欧美 3A 工作室；具体来源与反例见 `AESTHETIC-DEFINITION-v1.md` §12–§13。

## 1 五道阶段闸

| 闸 | 含义 | 必交证据 | 当前状态 |
|---|---|---|---|
| **G-DESIGN 设计闸** | 美学定义 + 四栋单体概念完整、可计算、无已判负元素 | `AESTHETIC-DEFINITION-v1.md`；`BUILDINGS/{REPAIR-SHOP,CORNER-SHOP,POWER-STATION,GABLE-HOUSE}-CONCEPT-v1.md` | **文档完成，落地 NOT_ASSESSED**（只是概念，未生成资产） |
| **G-TECH 技术闸** | 体素几何/8 通道/材质区域遮罩/AI 重绘条件/动态环境数据模型/团结渲染全部接口确定 | `voxel-render2` 55/25/96/digest；`P3-MATERIAL-REGION-REDRAW.md`；`P2-DYNAMIC-ENV-SPEC.md`；T 门可编译与实机截图 | **NOT_RUN / STRUCTURAL_FAIL**：T 门 BLOCK；`FluxShadowProjector.shader` 仍写 `cos60°`；ControlNet 首次作业被 interrupted |
| **G-ART 表现闸** | 一栋 Hero 建筑走完概念→体素→材质区域→AI 只出 albedo→通道回写→团结实时阴影/24h/天气/四季，六面盲评与缩略可读通过 | 单一 Hero 样件全套证据 + 0/6/12/18h × 晴雨雾雪 × 四季截图矩阵 + 六面 verdict | **NOT_ASSESSED**：B4 候选两次失败，动态环境门全 NOT_RUN |
| **G-PROD 产能闸** | 技术闸与表现闸过后方可谈产能 | 100 件/夜候选压测、30–50 件/周正式资产、Hero 1–3 件/周的稳定节奏 | **NOT_ASSESSED**，禁止先扩量 |
| **G-SCALE 规模闸** | D26 的 S0–S5 CCU 阶梯 | 各自 p95/吞吐/成本/可用性证据 | **S0 BLOCK**，S1–S5 NOT ASSESSED |

## 2 已锁的技术路径

1. **几何/通道由体素程序化锁定**：55/25/ortho13、PPU96、1152²、cameraDigest、8 通道矩形同源；albedo 不带烘焙光，beauty 只做预览。
2. **AI 只交 albedo**：材质 ID 灰图保持不动，另做 12 族大色距伪彩语义图 + 逐族区域遮罩（内缩 2px 安全内区）；AI 在材质区内绘笔触、磨损、微装饰和一个记忆钩；其余 7 通道程序化回写或重算，从根上杜绝几何漂移。
3. **重绘模型先 A/B 再定**：SDXL canny/union 与 Qwen-Image-Edit 2511 两套节点图、参数矩阵在 `P3-MATERIAL-REGION-REDRAW.md`；首次 SDXL+canny 作业失败，不算通过；下一步先跑 union segment 1 件×2 种子并留 history receipt。
4. **动态环境走通道与引擎，不走 albedo**：实时阴影用 `Flux/ShadowProjector`（Global Light2D 无 Shadows 属性），ShadowCaster2D 只用于局部灯；禁全场景烘 GI；albedo 恒定，昼夜/天气/四季只改 shader/材质/emissive/光雾。
5. **三入口共用一套资产/世界/装配器**：Work 不可变、Placement 采用即锁版、Adoption 由世界结算；净空被占禁用能力并给原因；跨块单实例。

## 3 G-ART 必做的一件 Hero 样件

选 **维修铺**（叙事锚最明确）。串行流程，任何一步 FAIL 立即停：

1. 按 `REPAIR-SHOP-CONCEPT-v1.md` 重做体块与材质分区；保留"待修轮毂 + 三空挂槽"记忆钩。
2. 出 8 通道 + material ID + 12 族伪彩语义图 + 区域遮罩；机器闸：G3 IoU≥0.90（候选）、材质一致率≥0.95（候选）、自带光影 p95≤0.30（候选）、cameraDigest 一致。
3. 跑材质区域受约束重绘，只取 albedo；AI 候选先过 Reject Checklist（零文字、无四层楼/三雨棚/空载机械臂）。
4. 程序化回写其余 7 通道，重跑 art_world_check 16/16 + asset-check 33/33。
5. 团结导入：定版相机、PPU96、实时阴影、零导入警告；`loaded=2/fallback=0` 目标。
6. 截图矩阵：0/6/12/18h × 晴/雨/雾/雪 × 四季；验阴影方向一致、无双阴影、色板稳定。
7. 六面盲评（构图/光/色/材质/表演/叙事）+ 100%/50%/256px 缩略板；verdict=通过才准进 G-PROD。

## 4 未决冲突（实现席必须 reconcile，不许静默）

- `ugc-package.schema.json` 仍写 pitch60/yaw0，与 D24 的 55/25 冲突；包 schema 缺 cameraDigest；事件 ID `E%04d` 多片必撞。
- `samples/repair-shop` 的 `aperture=2.6m` 与契约 `doorHeightM=2.2m` 冲突。
- `house-gable` 草模前门 1.0×2.0m、上层净空 2.0m、门槛 250mm，低于契约目标；无 `glassLit` 键。
- `FluxShadowProjector.shader` 绑定旧 60°/yaw0 的 `cos60°=0.866`，与 D18/D24 冲突。
- 16 套件 gb.json 仍 60/0、cameraDigest 0/16；旧 64m/2m 工具口径仍在。
- 所有 `[建议初值]` 未经 gate-rigor 标定，不得直接写进契约或门禁。

## 5 停线条件

判据假绿；伪造权威世界数据；>500 积分未确认；多 runner 冲突；显存低于闸值；产物无可复算证据路径；G-TECH/G-ART 任一 FAIL；动态环境门 STRUCTURAL_FAIL 未修。

## 6 结论

**设计已完成，技术未锁，表现未过，产能与规模未开。** 下一步只准做 G-TECH 修复与单件 Hero 样件，不准扩量、不准上线、不准用"愿景很大"跳门。

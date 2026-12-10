# OH-20261208-cph4 技能库扩容调研（CEO 令「去 GitHub 找相关技能和专家智能体，建立最强大最全面的库」）

> 窗：2026-12-08 11:3x–11:5x（北京时间）｜实搜面：GitHub Search API（search/repositories·sort=stars）+ raw.githubusercontent README/LICENSE 原文（core 端点限流 403，改 search + raw 交叉核对）｜四组并行 explore 代理｜全程只读，未采未装。
> 判据：`subsidiaries/cph4/fleet/oss-harvest.md` §四 五门（契合/反重复/许可/健康/成本安全）＋ `subsidiaries/cph4/agents/GOVERNANCE.md`。stars/license 为 API/源页原值，**导入件许可须逐件复核**（导入件保留原许可，整仓许可≠每件许可）。

## 结论应用表（先读这张）

| 结论 | 用在哪 | 验收判据 |
|---|---|---|
| 四道评审闸（code-review/design-review/verification-before-completion/gate-check）GitHub 有现成母本，可摘文本自建 | 补本机技能缺口 | 只取 3–4 份 SKILL.md 文本，不整仓安装；过 gate-rigor 六问 |
| 五个业务缺口（game-greenlight/market-sizing/monetization/analytics/car-hmi）**全网无高星现成资产，必须自建** | 游戏立项/商业化/数据/车机线 | 全站搜索实证：game+pricing+monetization+skill=0 结果、game+market+sizing=0 结果、car-hmi agent 仅 0★ |
| 字幕/配音/剪辑执行层是纯增量（本机只有方法论无执行器） | FFmpeg/VideoLingo/FunClip 落地 | PoC 跑通「切片+烧字幕」与「60s 中英字幕链」 |
| 聚合库按「检索目录 + 逐件验许可」用，禁全量装载 | 扩库货源 | catalog 先检索；3.3k 全塞上下文=成本门 FAIL |
| AGPL/GPL/无许可/死项目一票否决 | 许可门 | 见下「否决清单」 |

## 一、强烈建议采纳（过五门·分三档）

### A 档 · 补四道闸文本（最高优先）
| 项目 | URL | stars | 最近提交 | License | 补什么 | 五门 |
|---|---|---|---|---|---|---|
| obra/superpowers | https://github.com/obra/superpowers | 334,533 | 2026-12-08 | MIT（README 实读） | README 实证齐备 verification-before-completion / requesting+receiving-code-review / brainstorming / 两段评审（spec compliance→code quality）→四闸全覆盖 | 契合PASS/反重复存疑/许可PASS/健康PASS/成本存疑（遥测须 SUPERPOWERS_DISABLE_TELEMETRY） |
| tractorjuice/arc-kit | https://github.com/tractorjuice/arc-kit | 2,295 | 2026-12-07 | NOASSERTION（核心 MIT+专有 overlay·未验原文） | HLD/DLD design-review + onFailure:block/file-protection/secret-file-scanner 三闸 + 文档ID/版本/owner 物证链→design-review/gate-check | 契合PASS/反重复PASS/许可存疑/健康PASS/成本PASS（纯 Markdown） |
| dagoSte/squadra | https://github.com/dagoSte/squadra | 1,269 | 2026-11-29 | MIT | prechecks + 并行测试 + source-bound proofs + 独立 review→把 verification 变成可执行命令 | 契合PASS/反重复存疑/许可PASS/健康PASS/成本存疑（编排层弃用） |

**用法**：只摘 SKILL.md 文本落 `subsidiaries/cph4/skills/{code-review,design-review,verification-before-completion}/`，gate-check 仍由 gate-rigor 裁决；不整仓安装（方法论与 fleet-ops/estimate 重叠、自动触发会冲闸序）。

### B 档 · 补内容产线执行层（纯增量·反重复全 PASS）
| 项目 | URL | stars | 最近提交 | License | 补什么 | 五门 |
|---|---|---|---|---|---|---|
| kajisho5/ffmpeg-skill | https://github.com/kajisho5/ffmpeg-skill | 15,032 | 2026-12-07 | MIT（原文实读） | 41 个 FFmpeg 工具 + 机器可读 schema→补「剪辑执行器」（mv-edit-rhythm 只有节奏方法论无执行器） | 全 PASS（纯本地 CPU·零 API） |
| heygen-com/hyperframes | https://github.com/heygen-com/hyperframes | 97,177 | 2026-12-08 | Apache-2.0 | HTML→MP4 代码即时间线，字幕卡/片头/动效模板 | 契合PASS/反重复PASS/许可PASS/健康PASS/成本存疑（渲染资源·挂 cost-ledger） |
| Huanshere/VideoLingo | https://github.com/Huanshere/VideoLingo | 19,507 | 2026-11-13 | Apache-2.0 | Netflix 级字幕切分/翻译/对齐/配音整链→短剧出海刚需 | 契合PASS/反重复PASS/许可PASS/健康PASS/成本存疑（LLM+ASR API） |
| modelscope/FunClip | https://github.com/modelscope/FunClip | 6,681 | 2026-12-07 | MIT | FunASR 转写+字幕+按台词精确切片（更轻的备选） | 契合PASS/反重复PASS/许可PASS/健康PASS/成本存疑（本地/GPU 二选一） |

### C 档 · 扩库货源（聚合库·catalog 检索式）
| 项目 | URL | stars | 最近提交 | License | 规模/覆盖 | 五门 |
|---|---|---|---|---|---|---|
| alirezarezvani/claude-skills | https://github.com/alirezarezvani/claude-skills | 31,035 | 2026-12-05 | MIT | 410+ subsidiaries/cph4/skills/120+ agents：产品/合规/C-level/财务/商业/研究＝本机治理层空白 | 全 PASS（本库正典已点名·勘误见 §四） |
| sickn33/agentic-awesome-skills | https://github.com/sickn33/agentic-awesome-skills | 51,038 | 2026-12-07 | 代码MIT+文案CC BY 4.0（导入件保留原许可） | 3,355 个原生 SKILL.md + AAS Core 本地 catalog 检索 CLI/MCP | 契合PASS/反重复存疑/许可存疑（逐件验）/健康PASS/成本存疑（禁全量装载） |
| VoltAgent/awesome-agent-skills | https://github.com/VoltAgent/awesome-agent-skills | 37,897 | 2026-12-07 | MIT（清单混第三方·逐件验） | 1,497+ 官方团队为主的精选目录 | 契合PASS/反重复存疑/许可存疑/健康PASS/成本PASS |
| phuryn/pm-skills | https://github.com/phuryn/pm-skills | 28,606 | 2026-11-08 | MIT | 100+ PM skills（发现→策略→执行→上市→增长）＝产品域空白 | 全 PASS |
| K-Dense-AI/scientific-agent-skills | https://github.com/K-Dense-AI/scientific-agent-skills | 59,890 | 2026-12-07 | MIT | 177 skills + 100+ 科学数据库＝科研域全空白 | 契合PASS/反重复PASS/许可PASS/健康PASS/成本存疑（外部DB/密钥） |
| gamedev-subsidiaries/cph4/skills/awesome-gamedev-agent-skills | https://github.com/gamedev-subsidiaries/cph4/skills/awesome-gamedev-agent-skills | 13,842 | 2026-12-07 | Apache-2.0 | 79 skills 多引擎+router 架构；**只取 Godot/Unreal 两段**（Unity 段与 ccgs 11 件重叠） | 契合PASS/反重复存疑/许可PASS/健康PASS/成本PASS |

## 二、否决清单（一票否决·勿采）

| 项目 | stars | 否决理由 |
|---|---|---|
| OpenMontageInc/OpenMontage | 86,217 | **AGPL-3.0**（GPL 族禁入产品交付链）→只看思路不取文件 |
| WEIFENG2333/VideoCaptioner | 16,728 | GPL-3.0 传染→只允许外部 CLI 调用，禁 vendor 进仓；且近 3 月无推送 |
| ComposioHQ/awesome-claude-skills | 81,212 | 无许可 + 81 天无提交（死面） |
| travisvn/awesome-claude-skills | 16,034 | 无许可 + 7 个月停更 |
| brockmartin/roblox-game-skill | 574 | 无 license 文件 + 契合 FAIL（非 Unity 主线） |
| hzoo/awesome-gametalks | 1,192 | 约 19 个月无提交（实质死项目） |
| wonderunit/storyboarder | 3,984 | 2 年 9 个月无维护 |

## 三、反重复清单（本机已有·采了白干）

- **anthropics/skills**：本机 docx/pdf/pptx/xlsx、mcp-builder、canvas-design、theme-factory、doc-coauthoring、internal-comms、webapp-testing、web-artifacts-builder 全是其派生件→直接跳过（仅作格式/许可基准校准件）。
- **UI/UX/设计域整段**：nextlevelbuilder/ui-ux-pro-max-skill(160,667★)、plugin87/ux-ui-agent-skills、Nutlope/hallmark 与 frontend-design/ux-design/ux-review/design-system/canvas-design/art-bible 正面撞车。
- **短剧三件套**：HBAI-Ltd/Toonflow-app(23,917★)、Forget-C/Jellyfish(7,595★)、eternityspring/shuohao-skills(7,560★)、zenstory-ai/drama-skills(5,497★)、chatfire-AI/huobao-drama(18,281★) 与 drama-director+content-recon+mv-* 八席高度同构→只取「分镜表字段/资产命名/提示词模板」，整包引入会双写；且 Toonflow/huobao 许可 NOASSERTION 须二次核验。
- **写作域**：blader/humanizer 与 avoid-ai-writing/ai-writing-detector/voice-preserving-rewriter 重复。
- **增长/市场**：coreyhaines31/marketingskills、zubair-trabzada/ai-marketing-claude 与 growth-ops 部分重叠→只补 SEO/投放归因。
- **工程基线**：wshobson/agents、addyosmani/agent-skills 中 TDD/调试/审查与 test-driven-development/systematic-debugging/verification-before-completion 重复。
- **游戏域**：gamedev-skills 的 Unity/three.js/Phaser 段与 ccgs 11 件重复。

## 四、正典勘误

`subsidiaries/cph4/agents/AGENT-LIBRARY.md` §三 写「alirezarezvani/claude-skills（380·MIT）」——实抓 **31,035★·MIT·2026-12-05 提交·410+ skills**。「380」应为早期 skill 计数非 stars。建议改注为「410+ skills·MIT·31k★」。（本次只读未改，待 CEO 裁决后连同采纳一起改。）

## 五、负面证据（缺口确需自建·非调研疏漏）

- game+pricing+monetization+skill 搜索=**0 结果**；game+market+sizing+tam+sam+om=**0 结果**；automotive+hmi+agent 仅 1 个 0★；game+analytics+unity+retention 仅 2 个 0★。
- game+analytics+sdk 最高仅 tx7do/go-wind-uba 54★（Go 行为分析）；ByteBrew Unity SDK 34★——把埋点/留存做成 agent skill 的项目不存在。
- 图像审美评测：GitHub 无 star≥500 且活跃的现成工程（学术仓普遍 <400★ 停更）→自建打分层（复用 art-critique 维度）。

## 六、下窗指针

1. 待 CEO 裁决 A/B/C 档采纳范围 → 建卡登记 AGENT-LIBRARY.md §六 + canon 落 subsidiaries/cph4/skills/ + agent-library-sync.ps1 装机（次会话生效）。
2. Top PoC（30 分钟）：ffmpeg-skill 跑「切片+烧字幕」、hyperframes 跑 HTML 模板渲 MP4、VideoLingo 跑 60s 中英字幕链。
3. 二次核验 NOASSERTION/空许可：huobao-drama / herk-edit-kit / liangdabiao/Seedance2-Storyboard-Generator 的 LICENSE 原文。
4. 五业务缺口自建立项（game-greenlight/market-sizing/monetization/analytics/car-hmi）——建议走 skill-creator，范式参考 Donchitos/Claude-Code-Game-Studios(42,504★·MIT·49 subsidiaries/cph4/agents/75 skills·仅读分工不克隆)。

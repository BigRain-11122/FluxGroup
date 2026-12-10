# OH-20261208-cph4 技能库扩容调研 Part2（全业务域补搜·CEO 令「flux 业务很多，找高质量高星的」）

> 窗：2026-12-08 11:58–12:09（北京时间）｜Part1=`OH-20261208-cph4-skill-library-expansion.md`（游戏/内容/工程/聚合库四组）｜本件补四组：**量化金融 / AI 智能体框架 / 数字生命数据 / 音频算力**。
> 取证限制：本机出口 IP 的 GitHub API core+search 配额锁死约 30 天（reset 1796702765）；代理改用 search 残余额度 + GitHub HTML（`stargazerCount`/`spdxId`）+ commits.atom + raw.githubusercontent LICENSE 原文交叉核对。数字为实抓值；凡"未验明/存疑"即未过许可门，禁直接采用。全程只读，未采未装。

## 结论应用表

| 结论 | 用在哪 | 验收判据 |
|---|---|---|
| 每个业务域都有高星干净许可的真增量，但多数是工具/框架需适配，非即插即用 SKILL | 各司条线能力扩展 | 区分「SKILL 形态可直装」vs「框架/代码只学架构」，见 §一标注 |
| 本地可跑律筛出硬货：unsloth（微调提速）/ fzf+ripgrep（检索）/ qdrant（向量库）/ jsoncrack+echarts（看板） | subsidiaries/compute/、subsidiaries/cph4/tools/、CEO 看板 | 零 API token、离线可用、许可干净 |
| 数字生命缺"居民个体记忆层"与"多居民并发状态机"，有现成干净许可件（mem0/a16z ai-town） | silicon-earth/life/ BigLife | 只取记忆层/调度层，弃其 2D 渲染 |
| skill 自动化评测与语义重叠检测=集团真空白，NVIDIA/SkillEvaluator 精准补齐 | 库治理（agent-librarian） | Apache-2.0、本地跑、先出重叠报告再决定引入 |
| AGPL/归档/刷星项目一票否决 | 许可门/健康门 | 见 §三黑名单 |

## 一、按业务域的强候选（高星·高质量·分域）

### 域1 · 量化金融（BigMoney）
> 本机已有 quant-backtest-gate / backtest-expert / position-sizer / drawdown-circuit-breaker / signal-postmortem / trade-hypothesis-ideator / data-quality-checker。注：本组因 API 配额锁死未完成深挖，以下为此前同线已核的稳妥基线 + 待补清单。

| 项目 | URL | 说明 | 状态 |
|---|---|---|---|
| 本轮状态 | — | 量化组代理受 GitHub API 配额锁死影响，未产出可信新候选表 | **未闭环·下窗补**（诚实记录，禁编造 stars/license） |
| 已知方向 | — | vectorbt / qlib / backtrader 等回测框架此前已在集团调研线覆盖 | 反重复门：先查 `subsidiaries/quant/` 既有再定 |

### 域2 · AI 智能体框架/库治理（cph4 中枢）
| 项目 | URL | stars | 最近提交 | License | 补什么 | 五门 |
|---|---|---|---|---|---|---|
| **NVIDIA/SkillEvaluator** | github.com/NVIDIA/SkillEvaluator | 4,869 | 2026-12-07 | Apache-2.0（raw README badge 已核） | **skill 质量门+安全扫描+语义重叠检测+合成评测集+CI 模板**——同时补"agent 评测"与"skill 治理"两空白 | 全 PASS（本地静态+CI·成本可控）→**唯一建议实际试用** |
| bytedance/deer-flow | github.com/bytedance/deer-flow | 86,243 | 2026-12-08 | MIT | sandbox+memory+tools+skill+subagents+message gateway 全串长任务 harness＝7×24 机队架构对照 | 契合PASS/反重复存疑/许可PASS/健康PASS/成本存疑→**只学架构不装** |
| langchain-ai/langgraph | github.com/langchain-ai/langgraph | 45,972 | 2026-12-08 | MIT | 有状态图/断点续跑/人审中断＝session-handoff 可选后端 | 全 PASS（图结构 token 可控）→想落地只装它一个 |
| openai/openai-agents-python | github.com/openai/openai-agents-python | 31,085 | 2026-12-08 | MIT | 轻量 handoff（子代理交接）+guardrails+tracing | 全 PASS→学 handoff 语义 |
| Piebald-AI/claude-code-system-prompts | github.com/Piebald-AI/claude-code-system-prompts | 13,294 | 2026-12-04 | MIT | Claude Code 官方 Plan/Explore/Task 子代理提示词原文 | 全 PASS（纯文本·派工写法第一手依据） |
| anthropics/claude-plugins-official | github.com/anthropics/claude-plugins-official | 49,386 | 2026-12-08 | Apache-2.0 | 官方插件目录（分发/版本化范式） | 全 PASS（范式参考） |
| wshobson/agents | github.com/wshobson/agents | 43,335 | 2026-12-07 | MIT（免费目录层·Verified 付费别踩） | 纯 Markdown plugins/subsidiaries/cph4/agents/skills + 生成器+校验+evals＝router 参考 | 契合PASS/反重复存疑/许可PASS/健康PASS/成本PASS |
| gamedev-subsidiaries/cph4/skills/awesome-gamedev-agent-skills | github.com/gamedev-subsidiaries/cph4/skills/awesome-gamedev-agent-skills | 13,842 | 2026-12-07 | Apache-2.0 | 79 skill+**router 按需路由**（与 Part1 同件·架构价值） | 全 PASS（垂类内容弃·架构学） |

### 域3 · 数字生命/数据可视化/知识库（silicon-earth/life/ subsidiaries/domain/ cph4 AI-KB）
| 项目 | URL | stars | 最近提交(push) | License | 补什么 | 五门 |
|---|---|---|---|---|---|---|
| **AykutSarac/jsoncrack.com** | github.com/AykutSarac/jsoncrack.com | 44,703 | 2026-11-25 | Apache-2.0（原文已核） | world-state.json/world-events.jsonl 拖拽即出交互图（树/图/表格/时间线）＝CEO 看板三件套即插即用 | **全 PASS**（零后端零 LLM 零密钥） |
| apache/echarts | github.com/apache/echarts | 67,899 | 2026-12-05 | Apache-2.0（原文已核） | CDN 单文件出人口/经济/情绪时序+热力+关系图 | 全 PASS（纯前端·静态看板替代方案） |
| a16z-infra/ai-town | github.com/a16z-infra/ai-town | 10,907 | 2026-11-25 | MIT（原文已核） | 多居民并发调度+世界状态持久化+对话驱动状态机＝world-state.json 活版本 | 契合PASS/反重复存疑（自带 Phaser 2D 渲染与 lowpoly-city-3d 冲突→只取后端）/许可PASS/健康PASS/成本存疑（每 agent 定时 LLM 需限流） |
| mem0ai/mem0 | github.com/mem0ai/mem0 | 70,184 | 2026-12-04 | Apache-2.0（原文已核） | Agent 长期记忆抽取-压缩-检索（含图记忆）＝**BigLife 居民个体记忆缺口**（AI-KB 是文档 RAG 不重叠） | 契合PASS/反重复PASS/许可PASS/健康PASS/成本存疑（抽取需 LLM·建议离线批） |
| qdrant/qdrant | github.com/qdrant/qdrant | 35,923 | 2026-12-08 | Apache-2.0（原文已核） | 本地可跑向量库（单二进制/docker）带 payload 过滤＝AI-KB+居民记忆检索底座 | 全 PASS（Rust 单进程·零 LLM） |
| apache/superset | github.com/apache/superset | 75,833 | 2026-12-08 | Apache-2.0（原文已核） | 重型 BI（SQL 建模/仪表盘/权限/告警） | 契合存疑（需 DB+Redis+Celery 过重）/其余 PASS |
| microsoft/data-formulator | github.com/microsoft/data-formulator | 17,759 | 2026-12-07 | MIT（原文已核） | 拖字段→AI 生成可视化规格＝CEO 看板"自然语言改图"交互参考 | 契合存疑（参考>复用）/成本存疑（需 LLM） |
| joonspk-research/generative_agents | github.com/joonspk-research/generative_agents | 22,464 | 2024-08-05 | Apache-2.0 | Smallville Memory Stream+Reflection+Plan 三段式居民心智 | 契合PASS/**健康FAIL（约2.3年死项目·仅参考实现）**/成本存疑 |
| MineDojo/Voyager | github.com/MineDojo/Voyager | 7,361 | 2024-04-03 | MIT | 技能库+自验证+迭代提示＝居民职业技能树 | 健康FAIL（约2.6年死）·仅范式 |

### 域4 · 音频/算力/本地提效（subsidiaries/compute/ BigStream）
| 项目 | URL | stars | 最近提交 | License | 补什么 | 五门 |
|---|---|---|---|---|---|---|
| **unslothai/unsloth** | github.com/unslothai/unsloth | 82,181 | 2026-12-08 | Apache-2.0 | 本地 LoRA 微调 + 2–5x 推理加速/低显存＝subsidiaries/compute/ 本地定制小模型真增量 | 全 PASS（零 API·当日提交·反重复无） |
| open-webui/open-webui | github.com/open-webui/open-webui | 160,496 | 2026-12-07 | **NOASSERTION（自定义 Open WebUI License·BSD-3 衍生+品牌保留条款）** | Ollama/llama.cpp 的 Web 控制台+RAG+多用户 | 契合高/反重复无/许可**存疑待法务**/健康极好/本地零 token |
| junegunn/fzf | github.com/junegunn/fzf | 84,960 | 2026-12-01 | MIT | 交互式模糊筛选（文件/历史/分支）CLI 提效标杆 | 全 PASS（纯本地零成本） |
| BurntSushi/ripgrep | github.com/BurntSushi/ripgrep | 70,920 | 2026-11-24 | Unlicense（最宽） | 极速全文检索喂 agent 代码搜索 | 全 PASS |
| facebookresearch/audiocraft | github.com/facebookresearch/audiocraft | 24,011 | 2025-03-13 | MIT | MusicGen/AudioGen 补 BGM/SFX | 契合PASS/反重复PASS/许可PASS/**健康存疑（21月近死·仅备选）**/成本PASS |
| RVC-Project/Retrieval-based-Voice-Conversion-WebUI | github.com/RVC-Project/... | 39,507 | 2026-08-04 | MIT | 变声/音色迁移（与 GPT-SoVITS 半重复·用途是"改音色"） | 半重复·谨慎 |
| ollama/ollama · ggml-org/llama.cpp | — | 189,534 / 138,088 | 2026-12-08 / 12-07 | MIT / MIT | **已在栈内**（事实标准）→仅版本跟随不新增 | 反重复 FAIL（已有） |

## 二、可直接取用的低风险素材
- Piebald-AI/claude-code-system-prompts：官方子代理提示词原文（纯文本，改写入本机派工规范）。
- wshobson/agents 生成器思路：多 harness 单源生成+校验+evals（勿整包）。
- VoltAgent/awesome-claude-code-subagents(26,998★·MIT)：100+ 子代理提示词目录，挑 3–5 个再改写。
- xbtlin/ai-berkshire(17,385★·MIT)：Claude Code 上多 Agent 并行研究+对抗分析（SKILL 形态·研究派工范式参考）。

## 三、黑名单（一票否决·防误装）
| 项目 | stars | 理由 |
|---|---|---|
| grafana/grafana | 78,523 | AGPL-3.0 禁入（看板用 echarts/jsoncrack 替代） |
| metabase/metabase | 50,842 | AGPL/商业双许可 禁入 |
| khoj-ai/khoj | 38,381 | AGPL 禁入（AI second brain 改 mem0+qdrant 自建） |
| SillyTavern/SillyTavern | 36,520 | AGPL 禁入（NPC 扮演参考可读不可并入） |
| OpenMontageInc/OpenMontage | 86,217 | AGPL-3.0 禁入（Part1 已记） |
| WEIFENG2333/VideoCaptioner | 16,728 | GPL-3.0 传染（Part1 已记） |
| microsoft/autogen | 61,976 | **archived=true 死项目**（已迁 ag2ai/ag2） |
| openai/swarm | 22,218 | 自述 educational·生产不可用 |
| coqui-ai/TTS | 46,324 | 死项目（2024-02 停更）+与已采用栈重复 |
| Doriandarko/maestro | 4,359 | 2024-07 停更两年 |
| affaan-m/ECC | 318,656 | 星数异常疑刷星·勿当质量信号 |
| multica-ai/andrej-karpathy-skills | 239,248 | 爆星无许可·单文件·勿纳入 |
| fishaudio/fish-speech | 34,067 | 与已采用 TTS 栈重复 + 许可 NOASSERTION |
| F5-TTS / SWivid | 15,736 | 与 IndexTTS-2/GPT-SoVITS/CosyVoice 重复 |

## 四、平台/格式注意
- ml-explore/mlx（29,416★·MIT）：Apple Silicon only，本机 win32/x86 不符→暂不收。
- 形态判断：anthropics/skills、wshobson/agents、VoltAgent 子代理集、ai-berkshire、claude-code-system-prompts、claude-plugins-official、gamedev-skills = SKILL.md/提示词形态可直取；deer-flow/langgraph/crewAI/CAMEL/MetaGPT/swarms/deepsubsidiaries/cph4/agents/AG2 = 框架代码需适配层，**禁装（会成第二套编排真相源）**。
- skill 成本治理：默认单 agent 优先+显式预算上限+子代理只在可并行且可验证时开（防 7×24 一晚烧穿额度）。

## 五、下窗指针
1. 量化金融组受 API 配额锁死未闭环→下窗补（或配 GITHUB_TOKEN 用 gh search repos）。
2. 优先落地：NVIDIA/SkillEvaluator 做本机 50 SKILL 语义重叠检测+质量门（先出重叠报告）；unsloth 接 subsidiaries/compute/；jsoncrack/echarts 接 CEO 看板三件套；fzf+ripgrep 作 agent 工具层默认件。
3. 许可待确认：open-webui（自定义条款）、anthropics/skills（无明确 License）、fish-speech（NOASSERTION）→读 LICENSE 正文或法务确认前不动。
4. 音乐线唯一新增候选 audiocraft 近死→下窗单独核实 ACE-Step 真实路径（ace-step/ACE-Step 与 StepFun-ai）。
5. 所有采纳须走 AGENT-LIBRARY.md §六登记 + skill-creator 建 canon + agent-library-sync 装机（次会话生效）。

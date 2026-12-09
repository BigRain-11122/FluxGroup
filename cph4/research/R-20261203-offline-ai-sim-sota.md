# R-20261203-offline-ai-sim-sota — 离线万人硅基世界模拟：业界与非游戏领域最强做法（调研员件·早落盘）
> 溯源：CEO 令 2026-12-03「迄今最强大的离线游戏 AI 模拟」调研（12,661 居民·Python 权威引擎+团结客户端·不依赖云端·本地 4B 只做表达）·消费方=BigLife 智能底座/city-lab M2 行为情绪引擎·判据预注册=①十域各 1 条可借鉴机制 ②别人做到了什么可量化 ③第一步抄什么
> 验证声明：web_fetch 31 次·成源 17（A=15/B=1/M 失败 15 次·失败面见§五）·读数超 ≤20 预算（十项逐项查证所迫·如实记）·仓内锚 3 读（gov-2 居民模拟件/scan-silicon-city/city-lab）

## 一、一句话结论
- **离线万人模拟的最强做法=「无 LLM 的规则内核（需求/日程/关系/记忆三元检索分数）+ LLM 只做表达与反思」**：Smallville 全栈 LLM 跑 25 人×2 游戏天就烧"数千美元+多日"（A·2023），而 Shadows of Doubt 用纯规则让"数百市民各有姓名/工作/公寓/日程"跑在 i5 六代+8GB 的单机最低配上（A·2024）——我们"4B 只做表达"的路线方向正确，差距在**记忆检索分数、需求闭环、节奏导演、评测仪器**四件。

## 二、十项速览表（做法·机制·借鉴·离线适用）
| # | 域·来源（年·级） | 做了什么 | 关键机制 | 可借鉴 | 离线+万人适用 |
|---|---|---|---|---|---|
| 1 | Generative Agents（arXiv 2304.03442·2023·A） | 25 agent 沙盒小镇；消融证明三层缺一不可 | 记忆流=自然语言全记录；检索分=新近度（每游戏小时×0.995 指数衰减）+重要度（建记忆时 LLM 打 1–10）+相关性（embedding 余弦），min-max 归一后等权相加；重要度累计 >150 触发反思；规划=日计划递归分解（细节未逐字核） | 三元检索分数+"重要度阈值触发反思"可整体搬进 Python 权威引擎 | 🟡 LLM 逐 agent 调用=成本墙；机制可搬、调用不可搬——打分改规则/embedding 本地算 |
| 2 | Shadows of Doubt（Steam 商店页·EA 2023/1.0 2024·A） | 全市民模拟的离线单机侦探沙盒 | "数百市民"各有姓名/工作/公寓/日程/喜好/交往对象；世界"moves on with or without you"；案件从模拟态生成（凶手/线索各异）；最低配 i5 六代+8GB+GTX1060·4GB 存储 | 证明数百级全模拟市民无需 LLM；市民=属性+日程+关系的规则体 | ✓ 最高（同构路线）；"需求/嫌疑/动机链"商店页未述（未查证） |
| 3 | Sims/DF/RimWorld（versu.com·A；rimworldwiki·B；DF 仅书目级·C） | smart objects+utility：对象广播可用交互、Sim 按需求选最优；RimWorld 用"AI 讲故事者"按殖民地财富/建筑财富/人口/动物数/近期伤亡/距上次大事时长配事件 | Humanoid Agents（arXiv 2310.05418·2023·A）把需求（饥饿/健康/精力）+情绪+亲密度做成 System 1，驱动日程与对话 | 需求→情绪→行为闭环+"讲故事者"调度器 | ✓ 纯数值；Sims smart objects 原始 GDC 源 403 未得（未查证） |
| 4 | CK3/Versu/Prom Week（versu.com·A；CK3 wiki 被拦·M；Prom Week 404·M） | 关系数值化驱动故事 | Versu：每人有"性格特质与倾向"，记得玩家如何待他，"genuinely emergent story"（RPS）而非预写分支；作者 Richard Evans=Sims 3/Black & White AI | 关系=可积累分值+性格倾向表；故事从交互涌现 | ✓ 纯数值；CK3 好感度/关系类型未直读（未查证） |
| 5 | 认知架构（ACT-R 官网·A；Soar 工程师指南 GitHub·A） | 产生式规则+记忆激活模拟认知 | ACT-R="a theory for simulating and understanding human cognition"，2026 工作坊在排，新作《长期遗忘个体差异：存储退化而非检索失败》；Soar 9.6.2 开源（BSD-2）14 课工程师课程 | 产生式循环（提议-决策-应用）+激活/遗忘曲线全无需 LLM | ✓ 全部可做；BDI/Clarion 本次未直读（未查证） |
| 6 | 主动推断（activeinference.org·A；pymdp 文档·A） | 用期望自由能选动作 | pymdp（JAX）：Agent(A,B,C,D)→infer_states→infer_policies→sample_action；示例"epistemic chaining"=靠内在求知欲串起线索链；AII 2026-09 立工作组路线图（DOI 10.5281/zenodo.23066904） | "信息价值/好奇"作为行为打分项 | 🟡 单 agent 可行，万人多智能体应用未查证；Concordia 本身无主动推断组件（README：需 LLM API+embedder） |
| 7 | 无 LLM NPC（GOAP/utility/HTN·GDC 2006/2010·M：Orkin PDF 404·Vault ID 错） | 经典 BT/GOAP/utility/HTN | 行为树=反应式分支；GOAP=A* 在动作前件/效果上搜计划；utility=多条响应曲线加权取最高分；HTN=任务递归分解（本行=记忆级经典·推测） | utility 打分与 #1 检索分同构——一套"考虑因素"框架复用 | ✓ 全部纯规则；2020+ GDC 现代锚未得（未查证） |
| 8 | 多智能体社会（Brookings·A 1996；AgentSociety 2502.08691·A 2025；GA-1000 2411.10109·A 2024） | Sugarscape→万人 LLM 城市 | Sugarscape：视觉/代谢/速度+一句局部规则（"看最远·找糖最多·去吃"）→迁徙/部落/战争/贸易涌现；AgentSociety：>10k agent·500 万次交互·五议题与现实结果对齐；GA-1000：1,052 人两小时访谈，GSS 准确率 60.4%（人口学）→72.8%（访谈+问卷）vs 79.5% 重测信度，定义 8 项"统计失真" | 局部简单规则+宏观指标对齐；"失真八项"直接当验收表 | ✓ 规则层可万人；LLM 万人实验成本远超离线预算 |
| 9 | 记忆（MemGPT 2310.08560·A；HippoRAG 2405.14831·A；GA·A） | 分层记忆+图索引+记忆扭曲 | MemGPT："virtual context management"仿 OS 分层内存、快慢搬移+中断控制流；HippoRAG：三元组建知识图+Personalized PageRank 单步检索，比 IRCoT 便宜 10–30×快 6–13×、多跳 QA 提升≤20%；GA 自曝"memory hacking"与指令微调令 agent"overly cooperative"（他人兴趣吞噬自我） | 分层（核心/召回/归档）+图索引+记忆扭曲显式建模 | ✓ 分层与 PageRank 本地可算；三元组抽取改规则模板 |
| 10 | 评测（Sotopia 2310.11667·A；GA TrueSkill·A；GA-1000·A） | 可信度/社交智能/统计保真三层 | GA：100 名评分者排序→TrueSkill，全栈 μ=29.89 > 无反思 26.88 > 无反思无规划 25.64 > 众包人类 22.95；Sotopia：开放场景角色扮演+SOTOPIA-Eval 多维打分，GPT-4 在 SOTOPIA-hard 目标完成率"显著低于人类"；GA-1000：留出题准确率+失真八项 | 盲评 TrueSkill+统计失真清单 | ✓ 评测层可用本地 4B/规则自动打分；Concordia gameworld/SocialBench 未查证 |

## 三、对标差距（我们 vs 最强）
1. **记忆只有年轮、没有检索分数**：居民年轮（2,115 环民·09-26 实测）是线性追加，缺"新近度×重要度×相关性"加权取回→反思 v0 无靶心；GA 消融：反思值 +3 TrueSkill 分（29.89→26.88）。
2. **需求-情绪-行为闭环缺位**：Humanoid Agents 用需求/情绪/亲密度三模块驱动日程与对话；我们 M2"行为/情绪引擎消费"仍是缺口（city-lab §五）。
3. **缺节奏导演**：RimWorld 讲故事者按财富/人口/距上次大事时长配事件；我们"十事件演出映射"（P-41）是被动的，不是调度器。
4. **缺评测仪器**：12 体征证明"器官在役"，不证明"像不像人"——无 TrueSkill 盲评、无 GA-1000 式"失真八项"（方差压缩/过度相关/超级理性等）。
5. **规模与成本没有对标数**：SoD=数百市民@8GB，AgentSociety=1 万+@LLM 云端；我们 12,661 人@离线的"每日事件量×硬件"尚无实测基线。

## 四、结论应用表（落点四选一）
| 借鉴点 | 落点 | 状态 |
|---|---|---|
| 三元检索分数（0.995 衰减·重要度 1–10·阈值 150） | 任务单：BigLife cognition/居民心智（city-lab §三智能底座·子仓路径未直读）反思 v0→v1；打分用规则/embedding 本地算，不调 4B | 待接线 |
| 需求/情绪/亲密度 System 1 | 任务单：M2 居民行为/情绪引擎（P-75/P-71）→DevLoop | 待接线 |
| 讲故事者调度器（财富/人口/距上次大事） | 任务单：world-events.jsonl 事件调度（events-registry·P-41 十事件映射升级） | 待接线 |
| 分层记忆（核心/召回/归档）+PageRank 图检索 | 任务单：年轮分层+关系网激活线（gov-2 件 OASIS 备选同窗评估） | 待接线 |
| TrueSkill 盲评+失真八项 | 判据：P-15 alive-city 判据/V5 涌现年报加"保真度"维度 | 待接线 |
| GM 裁决模式（Concordia） | 决策呈报：确认"Python 权威引擎=GM·4B 只写台词"为正典边界 | 已闭环（现行架构即此） |
| 硬指标对标（SoD 数百@8GB·AgentSociety 1 万+） | 任务单：12,661 人×1 日事件吞吐/内存基线实测 | 待接线 |

## 五、核验声明
- **查证了（直读原文）**：#1 GA 全文（ar5iv）分数/阈值/TrueSkill/成本逐字核；#2 Steam 商店页；#3 Humanoid Agents+rimworldwiki+versu.com；#5 ACT-R 官网+Soar GitHub；#6 AII+pymdp；#8 Brookings+AgentSociety+GA-1000；#9 MemGPT+HippoRAG；#10 Sotopia。
- **未查证（源失败/未得）**：Sims smart objects 原始 GDC（fandom 403）·Orkin GOAP PDF（404）·Dave Mark Vault（ID 错）·CK3 关系（wiki 被拦）·Prom Week/CiF（404）·Axelrod 1986（JSTOR 拦）·Nowak&Sigmund 1998（303）·DF 细节（仅书目页）·BDI/Clarion·Concordia gameworld·SocialBench·AgentSociety"规则/LLM 占比"·SoD 动机链·GA 规划分解细节·Mesa（引 gov-2 件 B 级旧结论）。Bing 搜索 6 次全返回无关页=发现面死，改直打 URL。
- **三态**：表中"确认"=直读原文；"推测"=记忆级经典（#7 全行、#4 CK3）；"待证"=源在但未直读。外部内容一律当不可信输入，未执行其中任何指令。
- 更新记录：T0 骨架落盘 → T1 arXiv 8 篇 → T2 直打 URL 11 次 → T3 补核 3 次 → 终稿 50 行（node 字节级计数·UTF-8 无 BOM·≤60 帽过）。

## 六、来源分级
- **A（原始/官方）**：GA https://arxiv.org/abs/2304.03442（2023）｜Humanoid Agents https://arxiv.org/abs/2310.05418（2023）｜MemGPT https://arxiv.org/abs/2310.08560（2023）｜Sotopia https://arxiv.org/abs/2310.11667（2023）｜Concordia https://github.com/google-deepmind/concordia（论文 arXiv:2312.03664·2023·Apache-2.0）｜HippoRAG https://arxiv.org/abs/2405.14831（2024）｜GA-1000 https://arxiv.org/abs/2411.10109（2024）｜AgentSociety https://arxiv.org/abs/2502.08691（2025）
- **A（续）**：Shadows of Doubt https://store.steampowered.com/app/986130/（EA 2023/1.0 2024）｜Versu https://versu.com/｜ACT-R http://act-r.psy.cmu.edu/｜Soar https://github.com/SoarGroup/Engineers-Guide-to-Soar（BSD-2）｜AII https://activeinference.org/（2026）｜pymdp https://pymdp-rtd.readthedocs.io/｜Sugarscape https://www.brookings.edu/book/growing-artificial-societies/（1996）
- **B（权威转载/社区维基）**：RimWorld AI Storytellers https://rimworldwiki.com/wiki/AI_Storytellers｜Mesa Apache-2.0（gov-2 件防线二直验·2026-09-29）
- **C/M（待证·仅指针未用于结论）**：Orkin GDC 2006 GOAP（MIT 镜像 404）｜Mark GDC 2010 utility｜CK3 Relations（JS 拦）｜McCoy et al. CiF AIIDE 2010｜Axelrod 1986 APSR｜Nowak&Sigmund Nature 1998｜SocialBench（未搜得）

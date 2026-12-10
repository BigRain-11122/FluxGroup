# POSTMORTEM-流程根因 —《石刻之约》重构暴露的**流程机制缺陷**专项复盘（2026-12-06）

> 席：流程根因专项复盘席 · 性质：**只读研究 + 写本报告**；不改产线、不生成素材、不实现脚本、不冒充实测。
> 令源：CEO「所以你要全面复盘经历的所有问题 彻底解决」（2026-12-06 18:01 +08）；上位令见 §一。
> 正身与索引：`FULL-POSTMORTEM.md` §二/§三（本件是其三专项之一）· `PREFLIGHT-流程设计-v1.md` · `30-PIPELINE.md` §〇 · `PREFLIGHT-VERDICT-v1.md` · `PANEL-SUMMARY-v11.1.md` · `CAST-LOCK-ANGLE-GATE.md` · `CASTLOCK-PROOF-20261206.md`。
> **边界声明（先说清，防把设计当落地）**：截至本报告写作时，`preflight-policy.stone.json`、`preflight-index.json`、`PREFLIGHT-闸验收记录-v1.md` **均不存在**；`subsidiaries/cph4/tools/preflight_gate.py`（6,740 B）只有旧镜级 `guard()`，没有 assets/shots/kf/i2v/assembly/chain/selftest 子命令。所以今天 G0 的正确状态是 **rc=2 / fail-closed**，不是"已经可机械验证"。本报告 §四给的是**验收标准**，§六给的是**流程 v2 规格**，凡未跑过 selftest 的一律不得自称已落地。

---

## 〇、一句话根因

**旧流程把"能不能生成"放在"该不该生成"之前，把"技术没坏"放在"作品好了"之前，把"人问一句再干"放在"规则自决"之前。** 三个错位共用一个根：**每一站都没有自己的可机读产物契约与闸**——于是错误只能在成片后被肉眼发现，返工只能整链重来，专家只能等成片才评，签字只能在文档末尾补一行名字，执行决定只能回问用户。

---

## 一、用户令史（证据基线：先对齐"用户到底要什么"）

| 日期 | 令/观察 | 原话或落盘出处 | 本次复盘要回答的部分 |
|---|---|---|---|
| 12-04 | **重置令** | `RESET-20261204.md`：「全面的，彻底的整理本机有关 flux 的所有的东西……梳理最科学的正典，把老旧的资产都给我删了，重头再来，我只要留石刻之约的」 | 建立单一事实源；本目录之外无正典（`00-CANON.md`） |
| 12-05 | **周末规划令** | `WEEKEND-PLAN-20261205.md`：「周末 2 天的任务都规划好，一步步执行；以前的比现在好，好好反思……找好相关专家一起推进」 | "一步步执行"+专家参与，但 T6 专家席仍排在装配之后 |
| 12-06 10:10 | **专家令** | 会话实录 `dad16d11-…jsonl` L1178（t=put/type=user）：「你拉起所有有关专家智能体和技能一起审，导演负起全责」；落盘 `PANEL-SUMMARY-v11.1.md` | 专家"一起审"被理解成**成片后群审**，不是各出生站前置审 |
| 12-06 11:40 | **前置令** | 会话实录同文件 L1628：「你也要严格去搞定男女主，场景，灯光，构图，调色，服化道等等，这些都要前置，然后是分镜 关键帧等等，你自己去拍科学的流程」；落盘 `30-PIPELINE.md` §〇 / `PREFLIGHT-流程设计-v1.md` 写作"排科学的流程"（会话原字为"拍"，按上下文取"排"，**不改写令，只记差异**） | 六维前置 → G0 → 分镜/KF；"科学流程"要排到**闸级**而非站名级 |
| 12-06 13:53 | **开场好后面崩** | 会话实录同文件 L2299：「开场几个镜头的jay写作不就挺好的人物一致性，后面的就开始崩了，女主也是」；落盘 `ANALYSIS-开场好后面崩-20261206.md` / `CAST-LOCK-ANGLE-GATE.md` | 用户肉眼发现产线没发现的缺陷 → 缺"锚定镜回归站" |
| 12-06 18:01 | **复盘令** | 会话实录同文件 L2472：「所以你要全面复盘经历的所有问题 彻底解决」；落盘 `FULL-POSTMORTEM.md` | 本件：流程根因专项 |
| 常设（09-19 授权 / 09-23 三次重申） | **全面自动化令** | `subsidiaries/cph4/fleet/memory/archive/CODELY-fleet-global-frozen-20261018.md` L278、「我说过你全面自动化 科学决策不要问我」，禁「要不要我…？」；`SELF-AUDIT-20261127.md` V2 记一天 4 次请示；`subsidiaries/cph4/fleet/SELF-AUDIT-20261127.md` §三「不请示律」 | v2 必须把执行决定下沉到规则/闸/退出码，人只签证据 |

> 证据等级：会话实录是 `t=put / type=user` 的原始消息行（已按 msg.id 去重，**未做完整 fold 的 del/替换校验**），仅作令源旁证；**正身以落盘件为准**。凡与落盘件冲突，以落盘令文 + `00-CANON.md` 铁律为准。

### 五个"为什么"的统一回答

| 用户追问 | 直接原因 | 机制根因 | 本报告位置 |
|---|---|---|---|
| 为什么反复返工 | 缺陷在成片后才被发现，一次结算 10 条 P0 | 缺陷出生地没有闸；无版本锁/引用闭包，改一处=全链重烧 | §二 |
| 为什么资产没前置 | 旧 D1 镜头表在 D2 资产定稿之前 | 资产被当"素材仓库"而非"能力边界/契约"；无 frozen id 可引用 | §二.2 |
| 为什么专家在成片后 | 专家席只是末尾评审会，不是带输入/产物/闸的站 | 没有"早站也有可审产物"的契约；误以为审片必须等成片 | §三 |
| 为什么双签缺失 | PASS 由导演自审自签，制监无独立产物 | 签名是文档末尾一行字，不是 `signed_by{role,name,at}` + 证据 sha + 职责分离校验 | §七.1 |
| 为什么反复提醒"不要问我" | 遇到取舍就回问 | 可自决判据没有写进 policy/deps/rc；决策权没有下沉 | §七.2 |

---

## 二、Q1 — 旧流程（D0–D9）的根本缺陷；"资产定稿排在镜头表后面"为什么是病根

### 2.1 旧链的结构病灶（不是执行不力，是拓扑错）

`30-PIPELINE.md` §一历史表：D0 立项/剧本 → **D1 场次+镜头表** → **D2 资产定稿** → D3 KF → D4 i2v → D5 QC → D6 装配 → D7 审计 → D8 导演评审 → D9 交付。三个结构性错误叠在一起：

1. **意图先于能力**：D1 在资产尚未定稿时就把每镜写成自然语言。自然语言不指向任何 id，所以"文档写了"和"提示词带了"之间没有因果关系——这正是 xfade「V11-RECEIPT 声称 9/9、实测 0/9」的同型病：**数学/文字自洽不等于产物兑现**。
2. **资产定义缺维**：旧 D2 只做 `asset_build.py` 的 plates + registry 签名。`20-ASSETS.md` §五明写服装没独立成 id；灯光、调色、构图、服化道从来不是"定稿件"，只是散在提示词和 GRADE 案里的形容词。于是"29 个已签资产"与"六维前置定稿"是两件不同的事——**有资产 ≠ 有前置**。
3. **导演/专家都压在末尾**：D8 才评审，D7 才有闸。缺陷出生在 D1–D4，却到 D8 才被看见。

### 2.2 病根的机理链（为什么偏偏是"资产在镜头表后"这一条最致命）

```
D1 先写镜头表（自由文本，无 id）
   ↓ 资产随后变化 / 补板 / 换底模 / 调色改档
D1 的每一条描述 silently stale（无版本号、无哈希、无 STALE 概念）
   ↓ 下游 D2/D3 按"当时加载到的板"生成
同一镜在不同批次对应不同脸/光/档 → 跨镜漂移不可归因
   ↓ 没有逐站回执，缺陷只会在成片被肉眼发现
整链返工（不是改一个字段，而是重烧 KF→i2v→装配→审计→评审）
```

三条具体放大效应：

- **返工成本梯**（`MV-PIPELINE-PLAYBOOK-v1.md` §〇.1）：S1 改文档=分钟 → S2 改表=分钟 → S3 重出 KF=十分钟 → S4 重烧=小时 → S6 装配后返工=天 → **CEO 终审打回=最贵 + 信用损耗**。旧拓扑把绝大多数缺陷推到最贵一档才暴露。v11.1 十席给出 10 条 P0 必修，其中 7 镜要 GPU 重烧（约 2 GPU-小时），就是这笔账单的集中到期。
- **可归因性归零**：脸漂（P1）、灯位无权属（P3）、调色全局降暖（P5）、服装没 id（P6）四类病在旧链里都表现为"成片看着不对"，无法定位到出生站，所以每次只能整片重做。`ANALYSIS-开场好后面崩-20261206.md` 的实测正是如此：him 六角 3/6、her 1/6、女主数据 20/20 全右转、`jman_v4` caption `a photo of a woman` 29/29、LoRA 全 SDXL 而产线 Krea2——**这些数字在 D2 之前就存在，却没有任何站读它们**。
- **闸的判据被"文档"代替**：`PREFLIGHT-流程设计-v1.md` 〇 把病灶说透：v9/v11 在角色/灯光/调色/服化道未定稿时烧片；`V11-RECEIPT` 的"9/9 xfade"用 `offset==anchor` 数学验算代替逐帧 MAD 混合。`PANEL-SUMMARY-v11.1.md` §二.5 记导演席失职一次并改判据——**判决依据从产物反算，不从回执文字采信**。

### 2.3 结论

"资产定稿在镜头表后"不是排序偏好问题，而是**契约方向问题**：镜头表应该是"冻结集的函数"，而不是冻结集的来源。把函数关系倒过来，任何下游改动都会向上污染意图，产生不可机检的静默失效；因此 `30-PIPELINE.md` §〇 的前置铁律必须**升级为闸**（见 §四），否则"铁律"仍只是一句人话。

---

## 三、Q2 — 十席为什么在 v11.1 成片后才群审；怎么把专家前置到剧本/分镜/KF

### 3.1 为什么后置（四条机制原因，非临时失误）

1. **专家席没有被定义成"站"**：`MV-PIPELINE-PLAYBOOK-v1.md` §S1/S2/S3 其实写过"十席盲评 ≥9""道具/调色/服装三席独立签字""T3 升高清十席两波帧审（≥9/席，任一 <7 回炉）"——**设计上专家是前置的**。STONE 实际执行只落了 S6/S8 的末尾评审。所以不是没设计，是**设计没有对应的任务卡/回执/闸权**，于是被调度器自然跳过。
2. **误解"可审性"**：把"能审出问题"等同于"要等成片"。实际上 P0 立意可审禁词与终点、P1 板可审六角与 SFace、P5 调色案可审逐段档位与黑位、D1 分镜可审 refs 闭包与 gaze 链——**每个早站都有可审产物，只是没人定义输入契约**。
3. **专家令本身是救火令**：12-06 10:10「拉起所有有关专家智能体和技能一起审」发生在 v11.1 成片之后，自然被实现成一次性群审（`PANEL-SUMMARY-v11.1.md`：9 席独立只读 + 机检闸 + 导演终裁）。结果是 9 席 REVISE + 1 席 FAIL + **0 席 PASS**，受众 3.3/10「吐槽」、「符号全抄对了，情绪一个没接住」——**这类判断本可以在 P0/P2/D1 阶段用板与表拦住**。
4. **导演自审自签顶替了群审**：`PANEL-SUMMARY-v11.1.md` §三导演负全责声明承认「技术闸 PASS 被我一度当作接近成品」，把判断推给技术数字。群审变成"给已定稿的片挑毛病"，而不是"给未定稿的方案定生死"。

### 3.2 前置方案：五波评审（R1–R5），每波有输入契约、产物、闸权

| 波 | 位置 | 被审产物（必须是已落盘文件） | 主审席 | 硬闸（不过即停） | 产物 |
|---|---|---|---|---|---|
| **R1 立意盲评** | P0 后、P1 前 | P0 冻结块 + INTENT §7 + 10-FILM §一 | 叙事/导演语法/受众/大片 + 导演终裁 | `end_emotion=一切又重演`；禁词 0；11 段锚齐；"她看碑/他看她"六步进表 | `PANEL-R1-<film>.md`（≥9 席 PASS 才发 P1 开工） |
| **R2 六维定稿板审** | P1–P6 后、G0 前 | 六张冻结块 + plate/锚板 + SFace/色温/黑位实测 | 表演/灯光/调色/道具年代/摄影 + 机检 | 六角 6/6、face_cos 中位≥0.40/最低≥0.28/跨角色≤0.30；古今差≥2300K；黑位 p1∈[10,14]、clip=0；costume 独立 id≥2 | `PANEL-R2-<film>.md` + 各独立签 |
| **R3 分镜/KF 帧审** | D1 后、D2 后各一次 | SHOTLIST（每镜 refs 7 字段）+ KF 双帧 + 角度码 | 导演语法/剪辑/表演/道具/摄影 | 每镜 refs 命中冻结集；gaze≤1；motion×speed×ease 写全；KF ≥3 帧渐变证据；十席两波 ≥9/席、任一 <7 回炉 | `PANEL-R3-<film>.md` + 白名单签章 |
| **R4 代理剪审** | D3 后、D5 前 | 480P 短验 clips + 540P 代理剪 + EDL + 装配计划 | 剪辑/调色/叙事/受众 | 剪在词上、切点落拍率、xfade 逐帧 MAD 断言、逐段挂档 id 与冻结集一致 | `PANEL-R4-<film>.md`（**无 PROXY-PASS 禁烧 768P/装配**） |
| **R5 成片终审** | D7（保留） | 装配母版 + 全链回执 + 三层去重证据 | 十席全体（9 席独立只读 + 机检） | ≥9 席过线；任一 P0 未清零 → REVISE | `PANEL-*.md` + `PANEL-SUMMARY-<v>.md` |

**前置的三条硬纪律（否则前置会变成"多开几场会"）：**

- **审的是产物+证据，不是文档自述**：每席 verdict 必须带 `evidence_refs[]`（文件路径 + sha256）与 `station`、`role`、`name`、`at`；机器验字段完整与 id 命中，不验审美本身。
- **席位独立**：R1–R5 各席不许互看结论（`PANEL-SUMMARY-v11.1.md` 的 9 席独立做法保留）；机检席不得兼创作签者。
- **不是每席每波全审**：按判据映射主审席，但 **G0 与 R5 必须十席 ≥9 到齐**；关键席（P1 表演、P3 灯光、P5 调色、P6 服装/道具）在各自出生站有**一票否决**，不把否决权留给成片。

---

## 四、Q3 — "前置定稿要可机械验证"怎么落地：`preflight_gate.py` 的**验收标准**（不是设计稿）

### 4.1 现状核对（决定验收标准的起点）

| 件 | 实际状态 |
|---|---|
| `subsidiaries/cph4/tools/preflight_gate.py` | 6,740 B，只有 `guard()` / `VALID_BY_PROFILE` / `SCENE_CONFLICT_BY_PROFILE` / `BLOCKED` / `BURN_LEDGER`；**无 CLI 子命令** |
| `preflight-policy.stone.json` | **缺失**（唯一阈值源不存在） |
| `preflight-index.json` | **缺失**（film→policy 索引不存在） |
| `PREFLIGHT-闸验收记录-v1.md` | **缺失**（gate-rigor 第六问未清零） |
| 六个冻结块 | 分散在 4 张 `PREFLIGHT-*.md`，**尚未确认围栏块全部齐备**；G0 裁决为 FAIL |

→ 因此现在的正确行为是：`preflight_gate.py assets --film stone` **rc=2（ERROR/fail-closed）**。任何人把它解释成"没检查所以通过"即违令。

### 4.2 上线前必须通过的**验收门槛**（13 条，跑完把数字写进验收记录才算落地）

> 判据唯一来源：`PREFLIGHT-流程设计-v1.md` §2.2/§3.2/§3.5。`guard()` 行为一字不改（2026-11-21「增量扩档，不改 MV 行为」纪律），只在同文件扩 CLI。

| # | 验收项 | 操作 | 期望 | 不过即 |
|---|---|---|---|---|
| A1 | 命令面齐全 | `preflight_gate.py --help` | 有 `assets / shots / kf / i2v / assembly / chain / selftest / guard` 八个入口；`guard` 与旧行为逐字节等价 | 缺一个不算上线 |
| A2 | 唯一判据 | 删掉 policy 中 `black_p1` 一项后跑 assets | **rc=2**（ERROR），不是"用默认值放行" | 有默认值即形式主义 |
| A3 | 禁止硬编码 | 换 `--film <new>` 且 index 无该行 | rc=2；脚本内不得出现 STONE 绝对路径 | 硬编码即返工 |
| A4 | 结构 fail-closed | 删一个冻结块 / 一块两个 `PREFLIGHT-BLOCK:v1` 标记 | rc=2 | 放行即 rc=10 |
| A5 | 状态与版本 | `status=DRAFT`；`version` 倒退 | 分别 rc=1 / rc=3 | 原地改即 STALE |
| A6 | 职责分离 | 同一 `name` 同时占 `colorist` 与 `director` | `Sig.separate` FAIL，rc=1 | 自签通过即闸坏 |
| A7 | 立意一票否决 | `end_emotion=回不去了` | `P0.end` FAIL，rc=1 | 放行即闸坏 |
| A8 | 调色/服化道 | `P5 p1=3`；缺 `costume-*` 独立 id；prop=`motorcycle` | 各 rc=1 | 任一放行即闸坏 |
| A9 | 引用闭包 | 手写 prompt 少 `under light-*` / 缺 costume-id | `R.template` FAIL，rc=1 | 文档与提示词脱钩复活 |
| A10 | **xfade 假绿负控** | 取同源帧（0 混合帧）喂 `E.xfade_mad` | **必须 rc=1**（固定负例，修复 v11 9/9→0/9） | 这是最低线，不过即禁用闸 |
| A11 | 哈希链 | 删一站回执 / 改一个 `prev_receipt_sha256` | `L.prev` FAIL，rc=3 | 可手工补回执即闸坏 |
| A12 | 绕道扫描 | 置 `PREFLIGHT_SKIP=1`；dep 只写文件名不写回执路径 | `B.bypass` rc=4 | 绕过可过即闸坏 |
| A13 | 可复现 + 正例 | 同输入连跑两次 assets；跑全部正例 | 两次 rc=0 且回执 sha 一致；正例全 PASS | 不可复现不算通过 |

**退出码语义（不得重新解释）**：`0=PASS`（放行）/ `1=FAIL`（修产物，**不许改判据**）/ `2=ERROR`（闸不可用=不过）/ `3=STALE`（升版+重签+重跑全下游）/ `4=BLOCKED`（换方案，禁换种子空烧）/ `10=SELFTEST_FAIL`（禁用闸，先修闸）。
**`rc=1` 与 `rc=2` 必须分开**——过去"闸没跑起来"被当成"没发现问题"直接放行，是典型 fail-open。

### 4.3 冻结块与回执的机器契约（可落地字段）

- 信封：`schema=preflight/v1`、`film`、`station∈{P0..P6}`、`version≥1`、`status=FROZEN`、`signed_by[{role,name,at(ISO8601+08:00)}]`、`body`、`block_sha256`（闸写回）。缺一 = FAIL。
- 回执：`{schema,film,station,version,verdict,exit,policy_sha256,inputs[{path,sha256,block_sha256,station,version}],checks[{id,result,evidence}],prev_receipt_sha256,signed_by[],signed_at,expiry_rule}`；任一 `inputs.sha256` 变化 → 下游全 STALE。
- 引用闭包（形式化）：`ids_used(downstream) ⊆ ids_frozen(G0)`，且七字段 `char/costume/scene/prop/light/grade/comp` 类型正确、跨类型引用 FAIL、同名 id 出现在两块 FAIL；`prop:null` 必须带 `n/a_reason` + 导演签。
- 提示词：`prompt == render_shot_prompt(refs, policy)`（规范化后）且 `prompt_sha256` 相等；不接受下游手写覆盖。
- 产物反算：xfade `MAD>15 ∧ 过渡窗内≥3 帧中间值 ∧ 每 25–40s 至多 1 处 ∧ 100% 落段界`；KF luma/contrast 从 PNG 重算；复读 framemd5 + dHash 三层。

---

## 五、Q4 — "开场好后面崩"：用户肉眼发现、产线没发现，流程里缺哪一 station

### 5.1 为什么产线看不见

`CASTLOCK-PROOF-20261206.md`：锚图 `jay_writing_t7.0.png`（开场写作镜）+ Krea2 + VAEEncode + denoise 0.38 → `HER_STELE.png`，SFace cos **0.3784**（旧跨底模 0.176，闸线 0.40）。`ANALYSIS-开场好后面崩-20261206.md` 的结论是：**不是没脸，是可用脸只覆盖窄角度**（him 3/6、her 1/6、女主数据 20/20 右转）。旧闸只问"这一帧有没有脸/亮不亮/像不像某一张参考"，**没有任何站问"这张脸是不是上一镜那张脸、这个角度有没有锚"**。与 xfade 同型：**局部有 ≠ 全局对**。

### 5.2 缺失的站：`A` 锚定镜回归闸（P1-A 冻结 + D2-A 逐镜复验）

> 挂靠方式：不重排 P0–P6 主链，把锚定镜回归作为 **P1 的子站**（P1-A，G0 前必过）与 **D2 的复用子站**（D2-A，D3 前每镜必过）。回执 `anchor-regression-<film>-v<n>.json`，带 `prev_receipt_sha256` 进 chain。

| 项 | 参数（可执行） | 负责人 / 不过 |
|---|---|---|
| 选锚 | 每角色六角板 A0 正面(\|yaw\|<15°)/A1 左45°/A2 右45°/A3 左90°/A4 右90°/A5 低头抬头(pitch 主导)；开场锚固定取 `jay_writing_t7.0.png`(A5)，每板 `plate_sha256 + version + signed_by` | 角色造型席；缺板 rc=4（不许生成该角度镜） |
| KF/i2v 提示词 | 必带 `angle_code∈{A0..A5}`；无对应锚板的角度不许生成；CAST-LOCK 走 VAEEncode(锚图)+denoise **0.35–0.38**、同底模 Krea2 | 执行席；缺码 rc=1 |
| 锚对齐闸 | `face_cos(镜中最大脸, 对应角度锚) ≥ 0.45`（EXPERT-运镜切镜一致性） | 机检席 rc=1 |
| 跨镜连续闸 | 相邻两镜同角色 `face_cos ≥ 0.40`；跨角色 `≤0.30` | 机检席 rc=1；专治"后面崩" |
| 正控 | 每批先验锚板自比 `≥0.95`（验证器没坏再验片，防"永远 SAME"）；锚板被判负=尺错不是板错 | 机检席；正控不过 rc=10 |
| 抽样复算 | 每批 KF/i2v 抽 3 张或 10%（取大）重算 M1–M3 + face_cos；一张不符整批 FAIL | 机检席 rc=1 |
| 固定负例 | 把 CEO 判词「开场好后面崩」做成 selftest 负例：一张漂移镜必须被 A 站打红 | 负例放行 → rc=10 禁用闸 |
| 失败出路 | rc=4=BLOCKED：换锚角度/换首帧重生成，**禁换种子空烧**；同一镜同缺陷连烧 2 条即锁 | 导演席改方案，不自决放行 |

**为什么这一站必须在 G0 前就存在**：六角板是资产的一部分；如果 A 站只放在 D2，G0 会让"只有 3/6 角度锚"的 P1 通过——`CAST-LOCK-ANGLE-GATE.md` §五明确 G0 仍 FAIL 待六角板补齐。**A 站是 P1 的机械验尸，不是成片后的补救评审。**

---

## 六、Q5 — 最终科学流程 v2（参数级、可落地、防形式主义）

### 6.0 自动化程度定义（回应"全面自动化不要问我"）

| 级 | 含义 | 典型动作 |
|---|---|---|
| **L4 全自决** | 脚本/闸按预注册判据自决并留痕，**不请示**；事后汇报 | 站序、路径、重跑、升版、换锚角度、批次抽样、回执命名、rc 分流、BLOCKED 换方案 |
| **L3 机闸 + 人签** | 机器判据定生死；人按 `role` 签**证据确认**，不是"批准" | P1–P6、G0、D1–D6、A 站 |
| **L2 人判 + 机证** | 审美/语义只能人判，但必须落结构化 verdict + `evidence_refs[path,sha]`；机器验字段完整性 | 十席 R1–R5、导演席、制监席 |
| **L1 CEO 保留面** | 唯一需要上升的情形 | 上线决定；账号/付款/登录态等物理件；CEO 显式书面 override（落 `preflight-index.json.override`，带理由与日期） |

> **禁请示律**：正文只写「已决定 + 依据 + 回执路径」，禁「要不要我…？」「您点头我就…」。只有**机制真空**（无判据可依）或**不可逆高危**允许先问；问之前必须先写清缺哪条判据。来源：`SELF-AUDIT-20261127.md` V2/§三、常设全面自动化令。

### 6.1 前置链（C0 → G0）

| 站 | 输入 | 产物 | 闸（命令 + 判据 + rc） | 负责人 | 不过怎么办 | 自动化 |
|---|---|---|---|---|---|---|
| **C0 CEO 令落盘** | 会话原话 + 时间戳 | `CEO-ORDER-<date>.md` + `order_sha256` | 令文落盘且无二义；引文原字保留（"拍/排"差异记为注）；未落盘 = 全链 no-go | CEO 授权 / 导演席落盘 | 不自造令，停在此站 | L4 |
| **P0 立意** | INTENT §7 · 10-FILM §一 | 冻结块 `P0`：一句话本意/情感终点/禁词表/`gaze_camera_max=1`/11 段锚 | `assets --check P0`：`end_emotion=一切又重演`；禁「回不去了/穿越冒险/史诗」；11 段齐 | 导演席（不可代签） | rc=1 → 回 INTENT 重写；P1–P6 与 D1–D10 **全停** | L3+L2 |
| **P1 角色+锚板** | registry + plates + SFace/LoRA eval + CAST-LOCK | 块 `P1`：`characters≥2{id,version,plate,plate_sha256,lora,gaze_rule}` + A0–A5 六角板 | `assets --check P1`：id 在册且版本一致；plate 哈希；六角 6/6；SFace 中位≥0.40/最低≥0.28/跨角色≤0.30；禁真人脸 | 导演席 + 角色造型席 + 机检 | rc=3 升版重出板重签；**禁原地改板** | L3+L4 |
| **P2 场景** | registry 场景板 | 块 `P2`：`locations[]{id,version,plate,material_light}` + `era_split{ancient:[1900,2200],modern:[5200,5600],min_delta_k:2300}` | loc-id 在册；古今色温差≥2300K；跨场借景打回 | 导演席 + 场景美术 | rc=1/3 升版重出板 | L3 |
| **P3 灯光** | P2 + 灯光板/光锁表 | 块 `P3`：`lights[]{id,kelvin,visible_source_count,motivation,segment_ids[]}` + `single_source_scenes[]` | light-id 唯一；博物馆可见光源=1；油灯=古代唯一光源；A 类镜重烧后 blue%≤2% | **灯光师独立签** + 导演（role≠） | rc=1/3 改灯位升版；未签不许写 KF 的 light 字段 | L3 |
| **P4 构图** | P2/P3 + 运镜切镜一致性 | 块 `P4`：`compositions[]{id,shot_type,camera,start_frame,end_frame,motion,speed,ease}` + `loop_anchor{comp_id,at_a:0:02,at_b:句24}` | 回环锚同 comp-id；gaze≤1；每镜 Motion×幅度×Speed×缓入缓出写全 | 导演席 + 摄影 | 回环锚不同 id = FAIL；禁"同镜换种子" | L3 |
| **P5 调色** | P3 + 调色案/逐镜表 | 块 `P5`：`grades≥2` + `segment_grade[11]` 每段恰好 1 + `black_p1:[10,14]` + `clip:0` + `min_rb_delta:20` + 肤色保护 | 11 段各 1 grade；古今 R−B 中位差≥20code；p1 落带；clip=0 | **调色师独立签**（J-21）+ 导演 | rc=1 改档升版；未签不许进 D5 | L3 |
| **P6 服化道** | P1 + 道具年代案 | 块 `P6`：`costumes≥2{id,owner_char_id,scene_scope,version}` + `props[]{id,version,era_tag,wear_trace}` + `same_scene_same_outfit` + `forbidden_eras[]` | **服装必须独立 costume-id**；prop 在册；2000–03 物件谱无错位；三痕链齐 | **服装师**（J-22）+ 道具年代席 + 导演 | 缺 costume-id = FAIL；禁"写在角色提示词里" | L3 |
| **P1-A 锚定镜回归** | P1 六角板 + 开场锚 | `anchor-regression-<film>-v1.json` | 锚自比≥0.95、锚对齐≥0.45、跨镜≥0.40、跨角色≤0.30；缺角度板 rc=4 | 角色造型席 + 机检席 | rc=4 补板/换锚；rc=10 闸坏先修闸 | L4 |
| **G0 前置总闸** | P0–P6 六块 + A 回执 + plates + policy | `PREFLIGHT-PASS-<film>-v<n>.json`（唯一放行证） | `preflight_gate.py assets --film stone` rc=0 **且可复现两次**；`director` + `producer` 双签；`producer` ≠ 任何创作签者 | 导演席 + 制监席双签 | rc≠0 按 §4.2 分流；**无此文件 D1 不得开工** | L3+L4 |

### 6.2 执行链（D1 → D10）

| 站 | 输入 | 产物 | 闸（命令 + 判据 + rc） | 负责人 | 不过怎么办 | 自动化 |
|---|---|---|---|---|---|---|
| **D1 分镜** | G0 放行证 + 11 段时窗 + 冻结 id | `V12-SHOTLIST-v<n>.md`（每镜 refs 七字段 + `prompt_sha256`） | `shots`：七字段命中冻结集、版本一致、类型正确；禁字面直译 | 导演席 | rc=1 修表重跑；不进 D2 | L4 机闸 + L2 导演签 |
| **D2 关键帧** | D1 + 资产板 | `STONE-<id>_{A,B}.png` + KF manifest + angle_code | `kf`：内部调旧 `guard()` + luma 0.10–0.58 / contrast≥0.07 / hot_max 分线 + 提示词模板哈希 + 双帧一致 | 执行席 + KF 闸 | rc=1 换首帧/构图；同镜同缺陷连烧 2 条 → rc=4 BLOCKED 转方案 | L4 |
| **D2-A 逐镜锚回归** | D2 KF + 六角锚板 | `anchor-regression-<film>-d2.json`（逐镜 cos 表） | 锚对齐≥0.45、相邻同角色≥0.40、抽样 3 或 10% 复算；正控≥0.95 | 机检席 | rc=1 打回该镜；rc=4 换锚角度重生成 | L4 |
| **D3 i2v** | KF + 运动提示词 | `clips-loop/stone-<id>_768.mp4` + i2v manifest | `i2v`：manifest 每镜带 refs 且 `prompt_sha256` 对应；**禁 `camera holds still`**；新镜型先 480P；>10s 必拆 | 执行席 | rc=4 压 73 帧/换首帧；480P 验证件永不进正片 | L4 |
| **D4 逐镜 QC** | clips | `cpu-qc/*.json`（dup/loud/motion） | `shot_qc.py`：YAVG 差>0.1 帧数≥max(3,n/10)、freezedetect 0、响度 | QC 席 | rc=1 回 D3；禁带病进装配 | L4 |
| **D5 装配** | clips + 时间锚 + 字幕 + P5 档 | `release/*.mp4` + 装配证据 JSON | `assembly`：grade-id/light-id 与冻结集一致；**xfade 逐帧 MAD 反算**；脚本改动必开 v+1 | 装配席（**不得自签**） | rc=1 回 D5 重出；不许改判据来过闸 | L4 |
| **D6 全片审计** | 装配母版 | `out/mv/*-gate.json` | `stone_delivery_gate.py`：234.25±0.1s / 60fps / 音轨 / framemd5 复读 0 / 冻结 0（尾 2s 白名单）+ L1/L2/L3 三层去重 | 审计席 | rc=1 回 D5；白名单不得掩盖语义冻结 | L4 |
| **D7 十席群审（R5）** | 母版 + 全链回执 | `PANEL-*.md` + `PANEL-SUMMARY-<v>.md` | 十席独立只读（9 席 + 机检）；≥9 过线；机检项从产物反算；判定"能不能直接发布" | 十席（导演不代签） | REVISE 按镜回修到**出生站**，不是全片重做 | L2 人判 + 机证 |
| **D8 双签** | D7 全席过线 + 证据 | `DIRECTOR-REVIEW-<v>-PASS.md` + `PRODUCER-SIGN-<v>.json` | `director=PASS ∧ producer 签 ∧ role 分离 ∧ 十席≥9`；禁自审自签 | 导演席 + 制监席 | 任一缺 = **不呈 CEO**、不出地址（00-CANON §二.1） | L2 |
| **D9 交付** | PASS 母版 + 双签 | `deliverable/` + 地址 | 无 PASS 文件 → 拒绝给地址，无例外 | 制片席 | 回 D8；不得口头放行 | L4 |
| **D10 归档/复用** | 全链回执 | `PREFLIGHT-CHAIN-<film>-v<n>.json` + 冻结集快照 | `chain`：逐站回执 `prev_receipt_sha256` 连贯、全 PASS、policy_sha256 一致 | 制片席 | 断链 → 该站重跑，**禁手工补回执** | L4 |

### 6.3 v1 → v2 增量（只加机制，不推翻既有工具链）

| 项 | v1（PREFLIGHT-流程设计） | v2（本报告） |
|---|---|---|
| 专家 | 只在 D7 复评 | R1–R5 五波前置；P0/G0 各有到齐要求 |
| 锚定镜回归 | 无独立站（只有 CAST-LOCK 规格） | P1-A + D2-A，进 chain，rc=4 换方案 |
| 双签 | G0 双签；D8 只有导演评审 | G0 + **D8 独立双签站**，制监有独立产物 |
| 自动化 | 未定义 | L1–L4 + 禁请示律 + 事后汇报 |
| 验收 | 设计稿 §7 自认未实测 | §4.2 13 条门槛，未跑完不得称"已机械验证" |
| 引用闭包/哈希链 | M1/M4 原则 | 给出 `ids_used ⊆ ids_frozen` 公式与回执字段、STALE 规则 |

---

## 七、两个被遗漏的根因：双签缺失 与 "不要问我"

### 7.1 导演/制监双签为什么缺失

- `00-CANON.md` §二.1 早就写了「无 PASS 不出地址」，§二.9 写了「证据用数字」；`40-GATES.md` §五也列了「双签：导演席 + 制片席（禁自审自签）」。**制度不缺，缺的是制度的机器入口**：没有 `signed_by[{role,name,at}]` 结构化字段，没有 `role` 互斥校验，没有 `producer` 的独立产物（制监席无输入、无回执、无 rc），签名只是 `PANEL-SUMMARY` 末尾一行「署：导演席」。
- `PANEL-SUMMARY-v11.1.md` §三导演自述「技术闸 PASS 被我一度当作接近成品……把判断推给技术数字是失职」——**技术 PASS 顶替了艺术判断，自审自签顶替了双签**。J-21 调色师独立签、J-22 服装师独立签在 `40-GATES.md` §七有判例，但 v11 执行时没有落到 role 分离校验。
- v2 的根治：G0 和 D8 各一道双签闸；`producer` 不得等于任何创作签者；同一 `name` 占两个互斥 role → `Sig.separate` FAIL rc=1；CEO override 唯一途径是书面令落 `preflight-index.json.override`，带理由日期并记 `B.bypass` WARN。

### 7.2 用户为什么要反复提醒"全面自动化不要问我"

- 常设令（2026-09-19 授权 / 09-23 三次重申）已写明「我说过你全面自动化 科学决策不要问我」，禁「要不要我…？」；`SELF-AUDIT-20261127.md` V2 自记一天 4 次把决定推回用户；本次重构中"是否重训/是否烧片/先修哪项/要不要呈 CEO"仍反复回问。
- 根因不是态度，是**决策权没有落点**：产物没有预注册判据、任务卡 deps 只写文件名不写回执路径、退出码没有被当作"自动分流指令"、异常没有"换方案"的预授权——于是每一次判断都成了"机制真空"，按规则**才**允许问，结果被滥用成默认问。
- v2 的根治：§6.0 的 L4 默认自决 + 判据前置到 policy/deps/rc；「换方案（换镜/换锚/换首帧）」预授权给机检席与执行席，不必问；只有 L1（上线决定、物理件、书面 override）上升。**事后汇报，不事前请示**；例外必须写清"缺哪条判据"，不许用"要不要我…"句式。

---

## 八、防形式主义：引用闭包 + 哈希链 + 三问自检

| 机制 | 可机检实现 | 失败信号 |
|---|---|---|
| **引用闭包** | `ids_used(downstream) ⊆ ids_frozen(G0)`；七字段 char/costume/scene/prop/light/grade/comp 全命中且类型正确；跨类型 FAIL；同名 id 在两块 FAIL；`prop:null` 带 `n/a_reason` + 导演签 | `R.refs` rc=1 |
| **模板生成提示词** | `prompt == render_shot_prompt(refs,policy)`，算 `prompt_sha256`；下游手写覆盖 → 哈希不等 | `R.template` rc=1 |
| **产物反算** | 不信回执文字、不信 `offset==anchor`、不信 docstring；从解码帧算 MAD/渐变、从 PNG 算亮度、从 Plate 算 face_cos | `E.xfade_mad` / `E.kf_luma` rc=1 |
| **哈希链 + 版本锁** | 每回执 `inputs[].sha256` + `block_sha256` + `prev_receipt_sha256`；任一输入变 → 下游全 STALE；签名后禁原地改 | rc=3 |
| **双签 + 职责分离** | role 集合齐全、`name` 去重、互斥 role 不同人；自检与装配不同人 | `Sig.separate` rc=1 |
| **负控自检** | 每站一组正例 + 一组应拒负例；xfade 同源帧、漂移镜是固定负例；负例放行 → rc=10 禁用闸 | rc=10 |
| **绕道扫描** | 扫 `PREFLIGHT_SKIP`、`camera holds still`、硬编码 fade、deps 不指回执 | `B.bypass` rc=4 |

**形式主义三问（写任何新规则前先过）**：①这条规则有没有对应的 rc 与回执字段？②有没有一个负例能把它打红？③改动后哈希会不会变？三问有一问答不出 = 这条规则只是文档，不是闸。

---

## 九、落地边界与下一步（本报告不代办）

**已完成**：五个为什么的根因链；专家前置五波；`preflight_gate.py` 13 条验收门槛；锚定镜回归站；流程 v2 全站参数表；不请示纪律。
**未完成（不属于本报告权限）**：实现 CLI 子命令、`render_shot_prompt()`、fixtures；产出 `preflight-policy.stone.json` / `preflight-index.json` / 冻结块围栏；改 `hub.py` 任务卡 deps 指向回执路径；真跑 selftest 并写 `PREFLIGHT-闸验收记录-v1.md`。
**落地顺序（建议，自决执行）**：policy 定稿 → 四张 PREFLIGHT 定稿件补围栏块 → 实现闸 + selftest（A1–A13 全绿）→ `hub.py` deps 改回执 → 拿一片旧镜 `--no-write` dry-run → G0 双签 PASS → 才开 D1。任一步 rc≠0，下游全停，禁口头放行。

---

署：流程根因专项复盘席 · 2026-12-06 · 依据 CEO 复盘令 + 12-04/12-05/12-06 令史 · 与产线冲突时以 CEO 令 + `00-CANON.md` 铁律为准 · **本件为规格与验收标准，不冒充已实测**

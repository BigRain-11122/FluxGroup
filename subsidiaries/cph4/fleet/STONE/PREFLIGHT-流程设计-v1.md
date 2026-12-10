# PREFLIGHT-流程设计-v1 — 前置门控流程（资产定稿硬前置于分镜/KF）

> 立：2026-12-06 · 席：生产流程设计席 · 性质：**只读研究 + 流程设计**，本件不改产线、不生成任何素材、不实现脚本。
> 令源：CEO「男女主、场景、灯光、构图、调色、服化道等等，这些都要前置，然后是分镜、关键帧等等，你自己去排科学的流程。」
> 上位依据：`00-CANON.md` §二铁律 · `30-PIPELINE.md` §〇（已宣告但无闸） · `20-ASSETS.md` §三（四步生命周期） · `40-GATES.md` · `V12-DIRECTOR-CHECKLIST.md` · `INTENT-词曲本意-爱在西元前-20261206.md` §7（立意最高） · `PREFLIGHT-GATE-v1.md`（镜级闸，既有） · `gate-rigor` 六问。
> 历史病灶：v9/v11 在角色/灯光/调色/服化道未定稿时烧片 → 返工；`V11-RECEIPT` 声称「9/9 xfade」实际 `0/9` 可见叠化（数学对 ≠ 画面有）。**本设计的全部机制都针对这两类病。**

---

## 〇、一句话设计与三条不可退让的原则

**把"定稿"从一句人话变成一个文件锁：七维前置各有可机读的冻结块 + 独立签字 + 哈希，闸只认冻结块，分镜/KF/i2v/装配的每一条提示词都必须从这些冻结块的 id 生成；任何下游文件改动或引用缺失 → 非零退出 → 下游站不许开工。**

1. **fail-closed**：闸不可用、文件缺失、字段为空、签名不全、引用不在冻结集里 —— 一律按"不通过"处理。禁止把 ERROR 解释成 PASS，禁止"先烧一条看看"。
2. **判据唯一**：同一判据只在一处定义（`preflight-policy.<film>.json` + 一个函数）；主闸与自检共用函数。禁止主流程和 selftest 各写一份。
3. **证据反算**：闸不信脚本声明、不信回执文字，只从**冻结块、产物文件、解码后的帧**重算。xfade 病根就是"验算 offset==anchor 通过"代替了"逐帧 MAD 有混合"。

---

## 一、阶段重排：P0–P6 前置组 → G0 总闸 → D1–D9 执行组

### 1.1 与旧站的映射（不推翻既有工具链，只重排先后）

| 旧站 | 去向 | 说明 |
|---|---|---|
| 旧 D0 立项/剧本 | → **P0 立意** | INTENT 取代旧 MASTER 的最高地位 |
| 旧 D1 镜头表 | → **D1 分镜**（移到 G0 之后） | 旧 D1 在 D2 之前的顺序是病根，已废 |
| 旧 D2 资产定稿 | → **P1–P6 六维前置** | 拆成独立签字站，服装升为独立 id |
| 旧 D3–D9 | → **D2–D9**（名称顺延，工具不变） | 每站加冻结 id 引用断言 |

### 1.2 前置组（全部过闸才发放行证）

| 站 | 维度 | 输入 | 产物（放行证） | 闸 | 负责人 | 不过怎么办 |
|---|---|---|---|---|---|---|
| **P0** | 立意 | `INTENT-词曲本意-*.md` §7 · `10-FILM.md` §一 | 冻结块 `P0`（一句话本意/情感终点/gaze 上限/11 段锚） | 一票否决：禁「回不去了」等旧立意；终点必须「一切又重演」 | 导演席（立意最高，不可代签） | 回 INTENT 重写；**P1–P6 与 D1–D9 全停**，不许边改边烧 |
| **P1** | 男女主/角色定妆 | registry 角色板 + LoRA | `PREFLIGHT-角色定妆-v1.md` 冻结块 `P1`（char-id/版本/plate 哈希/gaze 规则/禁真人脸） | 双角色 ≥2；id 在 registry 且版本一致；plate 文件存在且哈希一致；签名齐全 | 导演席（角色 identity 负全责） | 重出板 → 升版 v+1 → 重签；**禁止原地改板** |
| **P2** | 场景 | registry 场景板 | `PREFLIGHT-场景服化道-v1.md` 冻结块 `P2`（loc-id/材质光位律/古今判别） | loc-id 全部在 registry；古今色温差 ≥2300K（10-FILM §二）；场景锚冲突词扫描 | 导演席 + 场景美术 | 升版重出板；跨场借景直接打回（20-ASSETS §四） |
| **P3** | 灯光 | P2 场景 + `PANEL-灯光-v11.1.md` | `PREFLIGHT-灯光构图-v1.md` 冻结块 `P3`（light-id/色温K/可见光源数/动机/逐段归属） | light-id 唯一；现代 5200–5600K、古代 1900–2200K；博物馆可见光源数=1；油灯=古代唯一光源 | 灯光师独立签（≠导演，防 J-24 吸引子） | 改灯位/色温 → 升版；**灯光未签不许写 KF 提示词的 light 字段** |
| **P4** | 构图 | P2/P3 + `EXPERT-运镜切镜一致性` | `PREFLIGHT-灯光构图-v1.md` 冻结块 `P4`（comp-id/景别/机位/起止构图/回环锚） | comp-id 唯一；回环锚 0:02 与句24 **同 comp-id**；gaze=camera ≤1；每镜 Motion×幅度×Speed×缓入缓出写全 | 导演席 + 摄影 | 回环锚不同 id = FAIL；改构图升版，禁"同镜换种子" |
| **P5** | 调色 | P3 灯光 + `PANEL-调色-v11.1.md` · `V11-GRADE` | `PREFLIGHT-调色-v1.md` 冻结块 `P5`（grade-id/逐段挂档/黑位 p1 10–14/clip=0/古今差≥20code/肤色保护） | 11 段每段恰好 1 个 grade-id；古今 R−B 中位差 ≥20；黑位 p1∈[10,14]、clip=0 | **调色师独立签**（J-21，签名角色不得=导演） | 调色案未签 → 不许进 D5 装配；改档升版 |
| **P6** | 服化道 | P1 角色 + `PANEL-道具年代-v11.1.md` · `40-GATES` §二 | `PREFLIGHT-场景服化道-v1.md` 冻结块 `P6`（costume-id/prop-id/三痕链/年代禁品/同场同套） | **服装必须独立 costume-id**（补 20-ASSETS §五缺口）；prop-id 在 registry；2000–2003 物件谱无错位；同场同套 | **服装师独立签**（J-22，≠导演）+ 道具年代席 | 缺 costume-id = FAIL（不许再用"写在角色提示词里"糊过去）；道具错位升版 |
| **G0** | **前置总闸** | P0–P6 六个冻结块 + 全部 plate + policy | `PREFLIGHT-PASS-<film>-v<n>.json`（唯一放行证，内含输入哈希清单） | `preflight_gate.py assets` rc=0 且 rc=0 可复现两次 | 导演席 + 制监席**双签** | rc≠0 按退出码处置（§3.4）；**无此文件 = D1 无法开工** |

> 文件与站不是一一对应：`PREFLIGHT-灯光构图-v1.md` 内含 P3、P4 两个冻结块；`PREFLIGHT-场景服化道-v1.md` 内含 P2、P6 两个冻结块。闸按块内 `station` 字段识别，不按文件名猜。这样既不打乱已在并行产出的定稿件，又把 CEO 列的每一维做成独立签字站。

### 1.3 执行组（G0 PASS 之后才解锁）

| 站 | 名称 | 输入 | 产物 | 闸 | 负责人 | 不过怎么办 |
|---|---|---|---|---|---|---|
| **D1** | 分镜 | G0 放行证 + P0 时间锚 + 全部冻结 id | `V12-SHOTLIST-v1.md`（每镜 `refs` 六字段） | `preflight_gate.py shots`：每镜引用 char/costume/scene/prop/light/grade/comp 的 id 必须命中冻结集且版本一致；禁字面直译 | 导演席 | 缺引用 = FAIL → 修 SHOTLIST 重跑；不进 D2 |
| **D2** | 关键帧 KF | D1 分镜 + 资产板 | `kf-loop/STONE-<id>_{A,B}.png` + KF manifest | `preflight_gate.py kf`：提示词 = 模板生成器输出（§3.2 M2）+ 既有 `guard()` + 40-GATES §三机械阈；A/B 双帧一致 | 执行席 + KF 闸 | 换首帧/换构图；同镜同缺陷连烧 2 条 → BLOCKED 转方案（禁换种子空烧） |
| **D3** | i2v | KF + 运动提示词 | `clips-loop/stone-<id>_768.mp4` + i2v manifest | `preflight_gate.py i2v`：manifest 每镜带 `refs` 且 `prompt_sha256` 对应；禁 `camera holds still`；480P 先验证 | 执行席 | 新镜型先 480P；构图保不住压到 73 帧；失败两次换首帧 |
| **D4** | 逐镜 QC | clips | `cpu-qc/*.json`（dup/loud/motion） | `shot_qc.py` 既有；运动量/冻结/响度 | QC 席 | 单镜 FAIL 回 D3，禁止带病进装配 |
| **D5** | 装配 | clips + 时间锚 + 字幕 + P5 调色档 | `release/*.mp4` + 装配证据 JSON | `preflight_gate.py assembly`：装配计划引用 grade-id/light-id 与冻结集一致；**xfade 逐帧 MAD 反算**；脚本升版 | 装配席（不得自签） | 脚本改动必须新开 v+1；MAD/混合帧断言不过 → 回 D5 重出，不许改判据 |
| **D6** | 全片审计 | 装配母版 | `out/mv/*-gate.json` | 既有 `stone_delivery_gate.py`（234.25±0.1 / 60fps / 音轨 / 复读0 / 冻结0）+ 三层去重 | 审计席 | FAIL 回 D5；尾巴冻结按白名单（≤2s） |
| **D7** | 十席复评 + 导演席终审 | 母版 + 证据 | `PANEL-*.md` + `DIRECTOR-REVIEW-*.md`（PASS/REVISE） | 十席 ≥9 + 导演双签（J-21/J-22 独立签在册） | 十席 + 导演席 | REVISE 按镜回修；**禁自审自签** |
| **D8** | 交付 | PASS 母版 | `deliverable/` + 地址 | 无 `DIRECTOR-REVIEW-*.md` 且 verdict=PASS → 拒绝给地址（00-CANON §二.1） | 制片席 | 无 PASS 文件 = 不交付，无例外 |
| **D9** | 归档/复用 | 全链回执 | `PREFLIGHT-CHAIN-<film>-v<n>.json` + 冻结集快照 | `preflight_gate.py chain`：逐站回执哈希链连贯且全 PASS | 制片席 | 断链 → 该站重跑，不许手工补回执 |

> D8/D9 沿用 `00-CANON.md` 的双签与「无 PASS 不出地址」铁律；本设计只加哈希链，不改其判据。

### 1.4 解锁规则（一句话可执行）

```
G0.rc==0 且 PREFLIGHT-PASS-*.json 存在且哈希链完整  → 才允许写 D1 SHOTLIST
D1.rc==0  → 才允许提交 D2 KF
D2.rc==0  → 才允许 D3 i2v
...后续同理，任一站 rc≠0，其下游全部 no-go
```
`hub.py` 的任务卡 `deps` 必须把上一站的回执路径写进去；**只写文件名不算依赖，写回执路径 + rc 校验才算**。

---

## 二、放行证与文件结构（可落地）

### 2.1 目录布局

```
subsidiaries/cph4/fleet/STONE/
├── PREFLIGHT-流程设计-v1.md              # 本件
├── INTENT-词曲本意-石刻之约-20261206.md  # P0 正文
├── 10-FILM.md                            # P0 时间锚
├── PREFLIGHT-角色定妆-v1.md               # 冻结块 P1
├── PREFLIGHT-场景服化道-v1.md             # 冻结块 P2 + P6
├── PREFLIGHT-灯光构图-v1.md               # 冻结块 P3 + P4
├── PREFLIGHT-调色-v1.md                   # 冻结块 P5
├── preflight-policy.stone.json             # ★唯一阈值/路径/id 正则源
├── V12-SHOTLIST-v1.md                     # D1（每镜 refs）
├── V12-DIRECTOR-CHECKLIST.md              # D7 验收
└── preflight-index.json                   # film → policy 路径索引（换歌只改这里）
subsidiaries/cph4/fleet/out/mv/
├── preflight-<film>-P0.json … preflight-<film>-P6.json   # 逐站回执
├── preflight-<film>-PASS-v<n>.json        # G0 放行证
├── preflight-<film>-shots.json / -kf.json / -i2v.json / -assembly.json / -chain.json
subsidiaries/cph4/tools/
├── preflight_gate.py                      # ★扩展既有文件（见 §3.1 命名冲突处置）
└── preflight_selftest_fixtures/           # 正反例（§3.5）
    ├── pos/  neg/  stale/  blocked/
```

### 2.2 冻结块（frozen block）格式——每张定稿件必须带

定稿件正文给人看，`preflight-json` 围栏块给机器看。**机器只读围栏块**；正文与围栏块冲突时以围栏块为准并把正文判为待修。

````markdown
<!-- PREFLIGHT-BLOCK:v1 -->
```preflight-json
{
  "schema": "preflight/v1",
  "film": "stone",
  "station": "P1",
  "version": 1,
  "status": "FROZEN",
  "signed_by": [
    {"role": "director", "name": "导演席", "at": "2026-12-06T11:20:00+08:00"}
  ],
  "body": { ... }
}
```
````

**围栏块信封字段（所有站通用，缺一 = FAIL）**

| 字段 | 类型 | 约束 |
|---|---|---|
| `schema` | str | 必须 `preflight/v1`；其他值 → rc=2（版本不符） |
| `film` | str | 小写短 id（本片 `stone`），与 policy 的 `film` 一致 |
| `station` | enum | `P0|P1|P2|P3|P4|P5|P6` |
| `version` | int ≥1 | 升版才允许改内容；降版 = FAIL |
| `status` | enum | 只有 `FROZEN` 可放行；`DRAFT` = FAIL |
| `signed_by` | array | 每项 `{role,name,at}`；角色必填且满足 §2.4 职责分离；`at` 为 ISO8601+08:00 |
| `body` | object | 各站专属，见下 |
| `block_sha256` | str（闸写回） | 围栏块规范化 JSON 的 sha256；回执记录，改动即 STALE |

**body 各站最小字段（参数级）**

| 站 | body 必填字段 | 示例值 |
|---|---|---|
| P0 | `one_line_intent`, `end_emotion`, `forbidden_intents[]`, `gaze_camera_max`, `segments[11]{id,start,end}` | `end_emotion="一切又重演"`；`forbidden_intents=["回不去了","穿越冒险","史诗"]`；`gaze_camera_max=1` |
| P1 | `characters[≥2]{id,version,plate,plate_sha256,lora,gaze_rule}`, `forbidden[]` | `char-him` v3 / `char-her` v3；`gaze_rule="no_camera_gaze"`；`forbidden=["real_celebrity_face"]` |
| P2 | `locations[≥1]{id,version,plate,material_light}`, `era_split{ancient_kelvin:[1900,2200],modern_kelvin:[5200,5600],min_delta_k:2300}` | `loc-museum-hall` v2 |
| P3 | `lights[≥1]{id,kelvin,visible_source_count,motivation,segment_ids[]}`, `single_source_scenes[]` | `light-case-cold` 5400K / `light-oil-lamp` 2000K；`single_source_scenes=["loc-museum-hall"]` |
| P4 | `compositions[≥1]{id,shot_type,camera,start_frame,end_frame,motion,speed,ease}`, `loop_anchor{comp_id,at_a,at_b}`, `gaze_camera_max` | `loop_anchor.comp_id="comp-loop-anchor"`，at_a=0:02，at_b=句24 |
| P5 | `grades[≥2]{id,era,black_p1:[10,14],clip:0,skin_protect:true}`, `segment_grade[11]{segment,grade_id}`, `min_rb_delta:20` | `grade-modern-5246`, `grade-ancient-5279` |
| P6 | `costumes[≥2]{id,owner_char_id,scene_scope,version}`, `props[]{id,version,era_tag,wear_trace}`, `same_scene_same_outfit:true`, `forbidden_eras[]` | `costume-her-museum-v1`；`prop-chisel` v4；`forbidden_eras=["motorcycle","electric_bike"]` |

**id 命名空间（policy 里正则唯一定义）**

```
char-*      → 必须在 ASSET-CANON/registry.json，type=character
loc-*       → 必须在 registry.json，type=location
prop-*      → 必须在 registry.json，type=prop
costume-*   → 必须在 P6 冻结块（本次补成正式资产 id）
light-*     → 必须在 P3 冻结块
comp-*      → 必须在 P4 冻结块
grade-*     → 必须在 P5 冻结块
sc##        → 场次，registry type=scene
```
> 跨类型引用（如 `grade_id` 写成 `light-*`）→ FAIL。同名 id 出现在两个冻结块 → FAIL（防止"两份定稿"）。

### 2.3 D1 分镜的 `refs` 契约（每镜必填）

```json
{
  "shot_id": "S014",
  "segment": "主歌1",
  "refs": {
    "char": "char-her", "costume": "costume-her-museum-v1",
    "scene": "loc-museum-hall", "prop": "prop-stele-black",
    "light": "light-case-cold", "grade": "grade-modern-5246",
    "comp": "comp-gaze-ots"
  },
  "prompt": "<由 render_shot_prompt(refs) 生成，不得手写覆盖>",
  "prompt_sha256": "…"
}
```
允许 `prop: null`（无道具镜），但必须在 `n/a_reason` 写明原因并由导演签；**其余六个字段一律不许空**。这正是 30-PIPELINE §〇 那句 `char-id wearing costume-id at scene-id with prop-id under light-id in grade` 的可执行化。

### 2.4 签名角色与职责分离

| 站 | 必须签名角色 | 分离约束 |
|---|---|---|
| P0 | `director` | 立意一票否决，不可代签 |
| P1/P2/P4 | `director` | identity/构图负全责 |
| P3 | `lighting` + `director` | `lighting.role != director.role` |
| P5 | `colorist` + `director` | J-21：调色师独立签字席，**不得与导演同一人** |
| P6 | `wardrobe` + `props_era` + `director` | J-22：服装师独立签字席 |
| G0 | `director` + `producer` | 双签；`producer` 不得=任何创作签者 |

闸验的是 `role` 集合与 `name` 去重，**不是人嘴说"我签了"**。同一 `name` 占两个互斥 role → FAIL。

### 2.5 放行证（G0 唯一凭证）

`PREFLIGHT-PASS-<film>-v<n>.json`：

```json
{
  "schema": "preflight-receipt/v1",
  "film": "stone", "stage": "PASS", "verdict": "PASS", "exit": 0,
  "policy_sha256": "…",
  "inputs": [{"path":"…/PREFLIGHT-角色定妆-v1.md","sha256":"…","block_sha256":"…","station":"P1","version":1}],
  "checks": [{"id":"P1.char.registry","result":"PASS","evidence":"char-him v3 registry.plate=plates/char-him-v3.jpg"}],
  "prev_receipt_sha256": null,
  "signed_by": ["director","producer"], "signed_at": "…",
  "expiry_rule": "任一 inputs.sha256 变化即作废 → 下游全部 STALE"
}
```
**下游每站回执都带 `prev_receipt_sha256`**，指向上一站回执文件的实际 sha256；`chain` 模式逐站复算，断链即 FAIL（防"回执造假/跳站"）。

---

## 三、门控机制：fail-closed 怎么落地

### 3.1 命名冲突处置（必须先说清）

`subsidiaries/cph4/tools/preflight_gate.py` **已存在**（6.7KB），是 40-GATES §一和 `PREFLIGHT-GATE-v1.md` 引用的**镜级提示词闸**，暴露 `guard(shot_id, prompt_text, tokens, kf_verified, …)`，被广泛调用。**不得覆盖、不得改其 `guard()` 行为**（既有 2026-11-21「增量扩档，不改 MV 行为」纪律）。

处置：**同一文件扩展 CLI 子命令，`guard()` 原样保留**：

```
preflight_gate.py assets     # G0 前置总闸（本设计新增）
preflight_gate.py shots      # D1
preflight_gate.py kf         # D2（内部调用 guard()）
preflight_gate.py i2v        # D3
preflight_gate.py assembly   # D5
preflight_gate.py chain      # D9 全链
preflight_gate.py selftest   # 正反双向自检（gate-rigor 硬要求）
preflight_gate.py guard      # 旧镜级闸的 CLI 包装（行为不变）
```
`guard()` 的 `VALID_BY_PROFILE` / `SCENE_CONFLICT_BY_PROFILE` 机制**原样复用**：新歌加 profile，不改 `mv` profile。这样只有一道闸、一处判据，符合 gate-rigor 第四问。

### 3.2 `preflight_gate.py` 功能规格

**输入（CLI）**

| 参数 | 含义 |
|---|---|
| `--film <id>` | 必填；从 `preflight-index.json` 解析 policy 路径。禁脚本内硬编码 STONE 路径 |
| `--stage <assets|shots|kf|i2v|assembly|chain>` | 必填（除 `selftest`/`guard`） |
| `--policy <path>` | 覆盖 policy（CI 用）；缺省走 index |
| `--manifest <path>` | 下游站清单（D1/D2/D3/D5） |
| `--receipt-dir <dir>` | 回执输出，默认 `subsidiaries/cph4/fleet/out/mv/` |
| `--json <path>` | 指定回执文件名（缺省按 stage 命名） |
| `--strict` | 把所有 WARN 升为 FAIL（默认 WARN 不进判决，见 §3.6 能力边界） |
| `--selftest` | 跑 fixtures 正反集；任一负例被放行 → rc=10 |
| `--no-write` | 只判不写回执（预检用；仍返回码） |

**读取清单（assets 模式）**

1. `preflight-index.json` → `preflight-policy.<film>.json`（唯一阈值源）。
2. `INTENT-*.md` / `10-FILM.md` §一 → 抽 P0 围栏块；若无围栏块则读 `preflight-policy` 里的 `intent_facts` 镜像（**只允许一处定义**：policy 为准，正文为证据）。
3. 三张 `PREFLIGHT-*.md` → 按 `station` 抽 6 个围栏块（每块恰好一个 `PREFLIGHT-BLOCK:v1` 标记；0 个或多个 → rc=2）。
4. `subsidiaries/cph4/fleet/mv-album-001-original/ASSET-CANON/registry.json` → 资产 id/版本/plate 真值。
5. `plates/<id>-v<n>.jpg` 实体文件 → 存在性 + sha256。
6. `subsidiaries/cph4/fleet/out/mv/preflight-<film>-PASS-*.json` → 已有放行证（版本不得倒退）。

**校验项（全部写成 `checks[].id`，回执可追溯）**

| 组 | check id | 断言 | 失败码 |
|---|---|---|---|
| 结构 | `S.schema` / `S.station` / `S.dup_id` | schema 版本、站枚举、id 全局唯一 | 2 / 1 / 1 |
| 完整 | `C.fields` / `C.tbd` / `C.frozen` | 必填字段非空；禁 `TBD|待定|待补|TODO|???`；status=FROZEN | 1 |
| 签名 | `Sig.role` / `Sig.separate` / `Sig.not_stale` | 角色集合齐全；互斥角色不同人；签名时间不早于内容 sha 首次写入 | 1 / 1 / 3 |
| 资产 | `A.registry` / `A.version` / `A.plate_hash` | id 在册；版本 ≥ registry；plate 文件与 `plate_sha256` 一致 | 1 / 3 / 3 |
| 立意 | `P0.intent` / `P0.end` / `P0.gaze` | 禁词不出现；`end_emotion=一切又重演`；gaze≤1 | 1 |
| 场景灯 | `P2.kelvin` / `P3.source` / `P3.loop` | 色温差 ≥2300K；指定场景可见光源=1；回环锚同 comp-id | 1 |
| 调色 | `P5.segments` / `P5.black` / `P5.delta` | 11 段各 1 grade；p1∈[10,14]、clip=0；R−B≥20 | 1 |
| 服化道 | `P6.costume_id` / `P6.era` / `P6.continuity` | 服装独立 id 且 ≥2；年代禁品词=0；同场同套标志真 | 1 |
| 引用闭包 | `R.refs` / `R.template` | 每镜 7 字段全部命中冻结集；`prompt == render_shot_prompt(refs)`（规范化后） | 1 |
| 证据反算 | `E.xfade_mad` / `E.kf_luma` / `E.dup` | 逐帧 MAD>15 且过渡内 ≥3 帧渐变；KF 机械阈复读；framemd5 复读=0 | 1 |
| 链 | `L.prev` / `L.all_pass` | 上游回执 sha 匹配；上游 verdict 全 PASS | 3 / 1 |
| 黑名单 | `B.blocked` / `B.bypass` | 命中 BLOCKED 表；检测到跳过闸的环境变量/脚本模式 | 4 |

**`render_shot_prompt(refs, policy)`**（M2 核心，唯一模板源）

```
"<char-id> wearing <costume-id> at <scene-id> with <prop-id|none> under <light-id>,
 in <grade-id>, <comp-id> framing, <motion>+<speed>+<ease>"
```
从冻结块取字面值拼接，**不接受下游手写 prompt 覆盖**。D2 提交前比较 `prompt_sha256`；不一致即 FAIL。这样"文档写了但提示词没带 id"在机制上不可能发生。

**退出码语义（hub 与人均按此解读，非零一律 no-go）**

| rc | 含义 | 处置 |
|---|---|---|
| 0 | PASS：全部断言过，回执已写 | 放行下一站 |
| 1 | FAIL：内容不过（字段/引用/断言红） | 修产物 → 重跑；**不许改判据来过闸** |
| 2 | ERROR：闸自身不可用（文件缺失/JSON 坏/schema 不符/依赖工具缺失） | 视为不过；修工具/补文件；禁止解释为"没检查所以通过" |
| 3 | STALE：签名过期 / 版本落后 / 哈希与放行证不符 | 升版 + 重签 + 重跑，禁止原地改 |
| 4 | BLOCKED：黑名单 / 绕过闸 / 连烧计数越限 | 只能换方案（换镜/换首帧），禁换种子空烧 |
| 10 | SELFTEST_FAIL：负例被放行或正例被拒 = 闸坏了 | 禁止一切放行，先修闸 |

> rc=1 与 rc=2 必须分开：过去"闸没跑起来"常被当成"没发现问题"直接放行，这是 fail-open，明令禁止。

### 3.3 谁有权放行

- **创作维（P0/P1/P2/P4）**：导演席一人签字即生效（立意最高）。
- **P3 灯光**：灯光师 + 导演双签。
- **P5 调色**：调色师独立签 + 导演（J-21）。
- **P6 服化道**：服装师 + 道具年代席 + 导演（J-22）。
- **G0 总放行**：导演席 + 制片席双签；**闸的 rc=0 是必要非充分条件**——没双签文件，即使 rc=0 也不发放行证。
- **唯一可推翻闸的人**：CEO（显式书面令，落到 `preflight-index.json` 的 `override` 字段，带理由与日期；脚本记录 `B.bypass` WARN 但不判 FAIL——这是闸明示的能力边界外的情形）。除此之外无人可口头放行。

### 3.4 不过的标准动作（按 rc 分流）

```
rc=1 → 修冻结块/分镜/提示词 → 升版 → 重跑本闸（不得跳站）
rc=2 → 补文件/修脚本/修 schema → 重跑；期间下游全停
rc=3 → 升版本 v+1 → 相关方重签 → 重跑（含所有下游）
rc=4 → 换方案（换镜/换构图/换首帧），禁在本 KF 上继续烧
rc=10→ 闸禁用；修复 selftest 后再谈放行
```

### 3.5 负控 / 自检（gate-rigor 第二问，必须真跑过）

`subsidiaries/cph4/tools/preflight_selftest_fixtures/` 每组至少一个：

| 组 | 正例（应 PASS） | 负例（应被拒，写明期望 rc） |
|---|---|---|
| P1 | `char-him` v3 + 匹配 plate 哈希 + 导演签 | 版本写成 v2（rc=3）、plate 哈希不符（rc=3）、缺 `char-her`（rc=1） |
| P0 | `end_emotion=一切又重演` | `end_emotion=回不去了`（rc=1） |
| P5 | 11 段各 1 grade、p1=12 | 某段缺 grade（rc=1）、p1=3（rc=1） |
| P6 | `costume-her-museum-v1` 在册 | 服装没独立 id（rc=1）、prop 写 `motorcycle`（rc=1） |
| R | 提示词由模板生成 | 手写 prompt 少 `under light-*`、缺 costume-id（rc=1） |
| E | xfade 过渡有 5 帧渐变 MAD | **同源取帧 0 混合帧 → 必须 rc=1**（xfade 假绿负控） |
| L | 回执链完整 | 删一站回执 / 改一个 sha → rc=3 |

复用既有 `subsidiaries/cph4/tools/gate_selftest.py` 的双向框架（正例过、负例拒），但把断言函数换成闸的同一份实现（第四问：判据唯一）。**验收记录要求**：新闸上线前必须把上表实跑一遍，把数字写进 `PREFLIGHT-闸验收记录-v1.md`（本件不代跑，见 §6）。

### 3.6 能力边界与失效条件（gate-rigor 第三、五问）

**这个闸判不了什么（明写，防被当万能闸）**

- 判不了"这张脸像不像角色"——只验 id/版本/plate 哈希/签名；face_cos 等交 `subsidiaries/cph4/tools/selfsubsidiaries/media/face_audit.py` 与人眼。
- 判不了盲听听审、调色审美是否"高级"——只验参数档位与结构完整；十席盲评归 D7。
- 判不了台词/歌词的诗意——只验禁词、字面直译标志、立意字段；本意归 INTENT + 导演席。
- 没有本机不可用的仪器（人脸嵌入、色彩科学测量仪）时，相关项**只报 WARN 不进判决**（强弱证据分离）。
- `--stage guard`（旧镜级闸）不验资产冻结块；调用方若只要镜级检查，须显式说明，不得宣称"已过前置总闸"。

**什么时候这条标准不算数（失效条件）**

- 无词段的意境空镜可 `prop: null`、`char: null`，但必须写 `n/a_reason` 并导演签；不许拿这条当万能豁免。
- 30s 钩子版/竖版不跑 D6 全片时长闸（用 `--expect 30`），但仍跑 G0 引用闭包。
- 新歌 profile 未建好前，禁止用 `mv` profile 硬套（历史上硬套导致好素材 10/10 判负、闸废）。
- P0 INTENT 换季/换歌 → 所有下游冻结块作废重签，不存在"沿用上支歌的定稿"。

---

## 四、避免形式主义：八条机制化对照

> 病史：文档与执行不一致（xfade 声称 9/9 实际 0/9；ASS MarginV90 在 docstring 里而不在代码里）。对策全部是"从产物反算"，不是"再加一份文档"。

| # | 机制 | 怎么阻断"写了没遵守" | 失败信号 |
|---|---|---|---|
| M1 | **引用闭包** | D1/D2/D3/D5 每条记录只准引用冻结集内 id；无白名单外的自由文本资产描述 | `R.refs` FAIL |
| M2 | **模板生成提示词** | `prompt` 由 `render_shot_prompt(refs)` 生成并算 `prompt_sha256`；下游手写覆盖 → 哈希不等 | `R.template` FAIL |
| M3 | **产物反算** | xfade 从**解码后的帧**算 MAD>15 且过渡内 ≥3 帧渐变；不信 `ΣD=7.00s`、不信 `offset==anchor` 数学验算；KF 亮度/对比从 PNG 重算 | `E.xfade_mad` FAIL |
| M4 | **哈希链 + 版本锁** | 冻结块 sha 写进放行证；任何改动 → STALE；签名后不可原地改（20-ASSETS 四步生命周期） | rc=3 |
| M5 | **双签 + 职责分离** | 调色师/服装师独立 role，与导演不同人；自检和装配不能同一人签 | `Sig.separate` FAIL |
| M6 | **负控自检** | 每站有"应被拒"样例；负例被放行 → rc=10 闸禁用。xfade 同源取帧是固定负例 | rc=10 |
| M7 | **批次抽样复算** | 每批 KF/i2v 抽 3 张或 10%（取大）重算 M1–M3；一张不符 → 整批 FAIL | `E.sample` FAIL |
| M8 | **绕道扫描** | 扫脚本中的 `block tail extension`、`camera holds still`、`PREFLIGHT_SKIP`、硬编码 `transition=fade` 却声称 hblur；扫 `hub.py` deps 是否指向真实回执 | `B.bypass` rc=4 |

**对 xfade 病的专用闭环（M3 参数）**：`每点 A 末帧与 B 首帧灰度 MAD > 15` ∧ `过渡窗口内 ≥3 帧的 MAD 呈中间值（非单帧尖峰）` ∧ `每 25–40s 至多 1 处` ∧ `100% 落段界`（参数来自 `PANEL-剪辑-v11.1.md` §三、`V12-ASSEMBLY-SPEC.md` §四、`EXPERT-运镜切镜一致性` §5.4）。宁可 5–6 点真叠化，不要 9 点空转。

---

## 五、可复用性：换歌只换什么、什么不动

### 5.1 不动（机制层，跨歌共享）

- P0→P6 → G0 → D1→D9 的站序与解锁规则（§1.4）。
- `preflight_gate.py` 的 CLI、退出码语义、回执 schema、哈希链、selftest 框架。
- 八条反形式主义机制（M1–M8）与 `render_shot_prompt` 的字段顺序。
- 双签/职责分离制度、fail-closed 语义、禁否定句与词边界匹配（既有 `guard()` 的 2026-11-21 修复）。
- `hub.py` tick 调度、GPU 单卡串行、装配脚本版本化（改必开 v+1）。
- 六问体检模板（§6）与验收记录格式。

### 5.2 换歌只换（内容层，每歌一份）

| 换什么 | 文件/字段 | 备注 |
|---|---|---|
| 立意 | `INTENT-<song>.md` + P0 冻结块 | 最高依据，一字不沿用 |
| 时间锚 | `10-FILM-<song>.md` 的 11 段时窗 + BPM 网格 | P0 冻结块 `segments` 同步 |
| 七维定稿 | 4 张 `PREFLIGHT-*.md` 的 6 个冻结块 | 新 id 命名空间不变 |
| 资产真值 | 新片自己的 `ASSET-CANON/registry.json` + plates | 旧歌资产不跨用 |
| 分镜 | `SHOTLIST-<song>.md`（每镜 refs） | 从冻结集生成 |
| 歌专属参数 | `preflight-policy.<song>.json` 的 `film`、`expect_duration`、`segments`、`bpm_grid`、`lexicon_profile`、`forbidden_intents`、`xfade_count`、`era_rules` | **只在这里改数字**，脚本不改 |
| 索引 | `preflight-index.json` 增一行 `song → policy path` | 唯一需要手工改的全局文件 |
| 词表 profile | `VALID_BY_PROFILE` / `SCENE_CONFLICT_BY_PROFILE` 加新 key | 增量扩档，禁改 `mv` |

### 5.3 新歌接入三步（可复制）

```powershell
# 1) 复制 policy 模板，只填歌专属字段
Copy-Item subsidiaries\cph4\fleet\STONE\preflight-policy.stone.json subsidiaries\cph4\fleet\<NEW>\preflight-policy.<new>.json
# 2) 在 preflight-index.json 增一行 film → policy 路径
# 3) 跑自检：负例必须全红，正例必须全过；红不全 = 闸失效
python subsidiaries\cph4\tools\preflight_gate.py selftest --film <new>
python subsidiaries\cph4\tools\preflight_gate.py assets  --film <new> --stage assets --no-write
# 4) 之后按 P0→P6 顺序写冻结块，G0 PASS 才开 D1
```

---

## 六、六问体检（gate-rigor，写闸前先过这一关）

| 问 | 本闸的回答（位置） |
|---|---|
| 1 标定依据 | 量化判据全部引自既有实测件，不在本件拍脑袋：`234.25±0.1s`（`stone_delivery_gate.py`）、`MAD>15` + `≥3 帧渐变`（`PANEL-剪辑-v11.1.md` §三 / `V12-ASSEMBLY-SPEC.md` §四）、`2300K` 色温差（`10-FILM.md` §二）、黑位 `p1 10–14`/`clip=0`/`R−B≥20`（`V12-ASSEMBLY-SPEC.md` §三.5 / `40-GATES.md` §三）、`gaze≤1`（`V12-DIRECTOR-CHECKLIST.md` §一）。结构性判据（必填字段、签名角色、id 唯一）不属数值阈值，无需分位标定。 |
| 2 负控/反例 | §3.5 七组正反例；固定负例含 xfade 同源取帧 0 混合帧——正是 v11 假绿那一条。上线前必须真跑并把数字写进验收记录。 |
| 3 能力边界 | §3.6 明列判不了的五类（脸相似度、盲听、诗意、无仪器项、旧镜级模式），弱证据只 WARN。 |
| 4 唯一判据 | 阈值只在 `preflight-policy.<film>.json`；id 正则、模板字段顺序、xfade 判据各一处；`guard()` 与 assets 模式共用同一 policy 加载函数；selftest 调同一断言函数。 |
| 5 失效条件 | §3.6 列四类（无词段空镜、30s 版、新 profile 未建、换歌）；P0 变更即全链作废。 |
| 6 验证记录 | 本件为**设计稿，不冒充已实测**。已有历史数字可引：29 个已签资产（`50-STATE.md` §二）、xfade 9/9 声称 vs 0/9 实测（`PANEL-剪辑-v11.1.md`）、gate-rigor 音色闸 10/10 判负反例。新闸的正反例实测数字须在 `PREFLIGHT-闸验收记录-v1.md` 补齐后才允许上线（见 §7 交付边界）。 |

**三条实现纪律（写脚本时照抄）**：测不准就不判（无仪器项降 WARN）；强弱证据分离；阈值只写一次。

---

## 七、本件交付边界与下一步（给执行席）

**本件已完成**：① 阶段重排 P0–P6 + G0 + D1–D9，每站输入/产物/闸/负责人/不过动作；② fail-closed 机制与 `preflight_gate.py` 参数级功能规格（读什么、验什么、rc 语义、回执 schema）；③ 八条反形式主义对照；④ 换歌复用边界。

**本件未做（按任务边界，不改产线、不生成）**：
1. 未修改 `30-PIPELINE.md` / `40-GATES.md` / `hub.py` 的任务卡 deps —— 落地时需把 §1.4 的回执路径写进 deps。
2. 未实现 `preflight_gate.py` 的新子命令、`render_shot_prompt()`、fixtures —— §3.2/§3.5 是规格，不是代码。
3. 未产出 `preflight-policy.stone.json` 与各冻结块 —— 由并行中的 PREFLIGHT 定稿件填；闸在文件到位前应保持 rc=2（fail-closed 的正确表现）。

**落地顺序建议**：`preflight-policy` 定稿 → 四张 PREFLIGHT 定稿件补围栏块 → 实现闸 + selftest（§6 第六问清零）→ `hub.py` deps 改回执 → 先拿一片旧镜做 dry-run（`--no-write`）→ 正式 G0 PASS 才开 D1。

---

署：生产流程设计席 · 2026-12-06 · 立意冲突以 `INTENT-词曲本意` 件为准 · 本件与产线冲突时，以 CEO 令 + 00-CANON 铁律为准

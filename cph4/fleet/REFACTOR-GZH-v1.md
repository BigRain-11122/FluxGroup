# 公众号线重构方案 v1（2026-11-29）

> 触发：CEO「我说的可能不科学，你替我想好，并重构」。
> 结论先行：不改内容判断，改**结构**——把四套驱动、两套群审、五道闸、三张排班表收成一个状态机。

## 一、现状诊断（问题不是功能少，是真相多）

| 症状 | 根因 |
|---|---|
| 判据认 `drafts/<日期>/draft.md`，产物落一题一目录，一天堆 27 篇仍判"没初稿" | 同一件事有多个路径约定 |
| 门禁结论只在 stdout，指标只能从日志猜，过闸率永远 0% | 结论没有落盘契约 |
| 四套驱动各有一套"该不该写"的判断（loop.decide / batch.pool / pipeline.run / queue_write.poll） | 决策逻辑重复，改一处漏三处 |
| 七席与五条门禁并行，同一条稿被两套口径判 | 闸入口不唯一 |
| 三张排班表（LOCAL-LANES.hours / PLAN-24H / FLEET-PLAN-24H） | 调度权分散 |
| 27 篇老稿混进过闸率，把 3% 当归因，据此压产量 | 指标口径没有 cohort 概念 |

## 二、目标结构（四件套）

```
Tools/fleet/gzh_core/
  state.py    状态机：每篇稿一个 state.json，阶段唯一
  gates.py    唯一闸入口：注册制检查 → gates.json（blockers 带 fix）
  metrics.py  唯一指标源：只读 state.json + gates.json
  runner.py   唯一调度：按 state × 排班 决定下一步，不做内容判断
Tools/fleet/gzh.py  唯一 CLI（status/step/gates/metrics）
```

### 状态机（每篇稿唯一真相）

| 阶段 | 进入条件 | 允许的下一步 |
|---|---|---|
| IDEA | 题目在库里、未写过 | 补论点卡 → THESIS |
| THESIS | THESIS.md 五段齐 | 出稿 → DRAFT |
| DRAFT | draft.md 存在且 ≥400 字 | 重排 → POLISH |
| POLISH | draft.display.md 存在 | 过闸 → GATED |
| GATED | gates.json verdict=PASS | 渲染/图位/发布包 → READY |
| READY | html+images+release 齐 | 人签 → SIGNED；人工发布 |
| SIGNED | SIGNOFF.md 存在 | 发布（人） |
| QUARANTINED | 人工或连续 3 次闸红 | 重写或删除 |

规则：**任何阶段不许跳级**；进入某阶段的产物缺失即判定回退一级，并把原因写进 state.json。

### 闸入口（一个函数，多个检查器）

```python
gates.run(d, preset="admission")  # admission=五条门禁+品牌；strict=再叠 20 席位与好看
→ {"verdict": "PASS|FAIL",
   "blockers": [{"seat": "...", "why": "...", "fix": "..."}],
   "advisories": [...]}
```
所有既有检查器（article_check/rigor/authority/fact/look/brand/panel_thesis）只作为**库**被调用，
不再各自有决策权；panel 与 panel2 退化为 `preset`。

### 调度（唯一）

`runner.next_action(state, hour)` 返回一个动作名（THESIS / WRITE / POLISH / GATED / READY / NONE），
由排班表回答"此刻能不能做重活"。判断逻辑只此一处；loop/batch/pipeline 退化为它的调用者或删除。

### 指标（唯一）

`metrics.summary()` 只读 state.json 与 gates.json：
- 阶段分布（每个阶段多少篇）
- 过闸率（**只算有论点卡的 cohort**，老稿单列 legacy）
- blocker 频次 top N（带 fix 文本，直接能派活）

## 三、迁移步骤（不搞大爆炸）

1. 新建 `gzh_core`，先只做 state/gates/metrics（只读也能跑）。
2. `gzh.py status` 与旧 `gzh_status.py` 对同一批稿输出对比，差异逐条解释（等价性检验）。
3. 用 `gzh_core.gates.run` 替换 pipeline 里的四次 subprocess 调用，输出必须与旧 panel 结论逐篇一致；
   不一致就以旧结论为准，改新代码。
4. `runner` 接管"下一步做什么"，旧 loop 的 decide 保留 7 天作为影子（只记录不执行），
   两者判断不一致就报警。
5. 等价性达标后：停用 `gzh_loop.py` 的决策段、`gzh_batch.py` 的选题段、`gzh_pipeline.py` 的流程段，
   只留薄封装；三张排班表合并为 `FLEET-PLAN-24H`（gzh 的 PLAN-24H 作为该表的一节）。
6. 清理：`gzh_panel.py` 与 `gzh_panel2.py` 合为 `gates.py` 的两个 preset；`gzh_queue_write.py` 删除
   （runner 自带排队）。

## 四、验收（重构是否成立）

- `gzh.py status` 与旧状态页对同一批稿**逐篇一致**（允许措辞差异，不允许结论差异）
- `gates.run(admission)` 与旧 `gzh_panel2` 结论在全部现存稿上一致率 100%
- 过闸率从"日志推断"变为"读产物"，并在 cohort 口径下可复算
- 任一阶段产物缺失时，state 自动回退并记录原因（负控：删掉 draft.display.md 必须回退）
- 单篇从 THESIS 到 READY 只需一条命令（`gzh.py step <slug>` 重复调用）

## 五、风险与边界

- 内容质量判断不变：闸只看形态/来源/主张齐不齐，好不好仍人判。
- 不做大爆炸：旧工具保留为薄封装，等价性不达标不回退。
- 写入纪律：所有状态改动只经 `state.save()`，禁止各工具直接改 manifest（过渡期允许读）。

## 六、验收实况（2026-11-29 23:30 实测，数字都是跑出来的）

**四件套已落地并挂进 `run_all_tests.py` L1**：`state.py`（8/8 自检）、`gates.py`（5/5，含正控）、
`metrics.py`（6/6）、`runner.py`（8/8）、`gzh.py` CLI（4/4）。全量 79/79 绿。

### 6.1 新旧闸逐篇对账（25 篇有 `gates.txt` 的）

- 一致 13 篇；
- **旧过新不过 11 篇**，红点全部是编造类硬伤，逐条核过不是误杀：
  编造履历「2019 年我在某项目中…」、模糊来源配精确数字「某品牌召回，单次索赔高达数亿元」、
  数字无来源（`100%`/`53%`/`76%` 句内无出处）。这 11 篇旧结构闸判 PASS，
  因为它只测形态、不问来源——这正是把 `gates.py` 收成唯一入口的理由。
- **旧不过新过 1 篇**（清漆）：`topic_match` 于 2026-11-29 加过第二判据
  （标题里的具体物在正文出现 ≥2 次即算同题），专修「把『底下两层』这种修辞当关键词」的误杀。
  旧 `gates.txt` 是补丁之前跑的，新 PASS 是修好的结果，不是漏判。

### 6.2 新旧状态页逐篇对账（27 篇）

27/27 同义映射，无结论差异：
`在写（未渲染）↔ DRAFT` 23 篇｜`待写（论点卡已备）↔ THESIS` 2 篇｜
`待修（缺发布包）↔ GATED` 1 篇｜`可发（差人签）↔ READY` 1 篇。

### 6.3 实施中发现并修掉的三个洞

1. **准入 ≠ 可发**：`can(READY)` 原先只认 `verdict=PASS`，不问 preset，
   只过 admission 的稿也会被判可发 → 改为发布必须 admission + strict 两档都过。
2. **GATED→READY→红→POLISH→GATED 震荡**：`gates.json` 只存最后一次结论，
   strict 的红被后跑的 admission 覆盖 → 改为两档并列存 `presets`，各读各的。
3. **派活派错工种**：编造（事实/权威）修不了排版，重排只是把编造排好看 →
   新增 `TRIAGE`（没验过先验一遍，别拿改写成本赌）、`FIX`（补来源/删编造）、
   `EDIT`（产物齐但 strict 红，要改句子）三个动作，全部由证据触发。

### 6.4 还没做（诚实清单）

- 旧四套驱动仍在跑，`runner` 尚未接管"下一步"（影子对比 7 天未开始）；
- 三张排班表未合并（`runner` 目前只读 `PLAN-24H-v1.json`）；
- 23 篇 legacy 稿只做了 `TRIAGE` 派单，没有逐篇回填 `gates.json`；
- 配图仍只有 prompt 与图位，零张实图；风格语料 37/50 卡在发现通道。


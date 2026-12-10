# ADR-0001 个人化记忆回访（T01）

> 状态：采纳为候选，仅待论证；未立项、未进 backlog、未开工。来源：COUNCIL-VERDICT-v1 §二 T01（五席全票咬合）。日期 2026-12-09。
> 口径：人数与天数一律从盘上真值文件查询（people.json / state.json），禁写死快照；本文出现的数值仅为写作时示例。

## 背景
ENTRY-v1 §十一已在原型实装「三天后回访」三结局：他还记得 / 他忘了 / 他记错了。
PLAY-v0.2 公理 5（记忆与名声）已定义 `kept → faded → unrecognized`，1190 个「记不住」者是天然特殊阶层。
委员会认定这是四份雷达里唯一全票咬合公理的主题，但「被帮者晋升首屏」需要机会排序契约，当前不存在。

## 决定
现役落点**只用「帮」**：一次 help 必须写出「事件流 + 被帮者记忆 + 区数值」三处留痕，回访时按此人记忆跨度给出三结局之一。
不新增事件型、不新增 LLM 调用、不接推荐/留存权重。
「问」「记」「被帮者晋升回访首位」一律标【契约后】，本 ADR 不把它们写成现状。

## 用到的状态变量与数据源
- `events.jsonl`（m-w2-clock/data）：`type=help`、`actors`、`causes`、`region_id`、`day`。示例 `E0001`(day1,R08,P0801/P0803)。
- `memory.json`（m-p1-resident/data）：`kind=kept`、`event_id`、`person_id`、`day`。示例 `M0028`(P0803,E0001,kept)。
- `people.json`：记忆跨度字段（三年/三天/全部/记不住）——决定三结局走哪一支。
- `state.json`（m-w3-settle/data）：`regions[].positivity/state/events`——区数值留痕位。
- 现役数据源四件全部存在；三处留痕由 subsidiaries/cph4/tools/trace_gate.py 机验（见 ADR 工具闸）。

## 契约增量（【契约后】）
- 【契约后】`return_visit` 首位排序契约：被帮者按 `by:player help` 的 causes 晋升，不接留存权重。
- 【契约后】册子写入契约（「记」写进玩家册子，不进事件流）。
- 【契约后】「问」拿某人版本的入口与其 given 记忆写法。
- 以上三项均无落盘契约，本 ADR 只登记缺口，不冒充已实现。

## 可验证判据
1. 任取一条 `type=help` 事件，其 `event_id` 至少命中一条 `person_id ∈ actors` 的 kept 记忆（可复算）。
2. 同一事件的 `region_id` 在 `state.json` 有对应区条目（数值存在）。
3. 三结局三选一按记忆跨度可达；记不住者同权可晋升（负控：不得因跨度短被排除）。
4. `subsidiaries/cph4/tools/trace_gate.py --self-test` PASS，且删任一处留痕判红。

## 风险与翻案条件
- 风险（红队总攻）：晋升接进推荐排序=系统替你挑牵挂；补红点/推送=回访打卡；1190 记不住者被隐性判「不值得帮」。
- 防：晋升只由 `by:player help` 的 causes 决定，记不住者同权，禁红点/推送。
- 翻案：出现「晋升由推荐/留存权重决定」或「红点/推送催回访」的实现证据，即改判否决。
- 不重复否决项：不引入逐人 LLM、 karma 数值道德、4X 胜负、全实体 tick。

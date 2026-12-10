# 夜间硬化报告 · 硅基世界文档与纯 Python 工具（2026-12-09 01:2x）

> 边界遵守：本轮**只做文档与纯 Python3 stdlib 工具**；未启动/触碰 Tuanjie 编辑器或 batchmode（夜间另有 batchmode 占用该工程），未争锁、未 Stop-Process 任何非本轮进程；未 git commit、未 push、未对外、未花钱。
> 诚实纪律：无实跑证据不写 PASS；卡住标 BLOCKED。所有 PASS 均附本轮实跑命令输出片段。

## 一 新建 / 改动文件清单（完整绝对路径）

新建 7 个：
1. D:\FluxGroup\silicon-earth\engine\SiliconEarth\DESIGN\adr\ADR-0001-personalized-memory-return.md（T01 个人化记忆回访）
2. D:\FluxGroup\silicon-earth\engine\SiliconEarth\DESIGN\adr\ADR-0002-rumor-three-versions.md（T02 传闻三版）
3. D:\FluxGroup\silicon-earth\engine\SiliconEarth\DESIGN\adr\ADR-0003-opportunity-single-entry.md（T03 机会唯一入口）
4. D:\FluxGroup\silicon-earth\engine\SiliconEarth\DESIGN\adr\ADR-0004-side-quest-as-story.md（T15 支线即故事）
5. D:\FluxGroup\silicon-earth\engine\SiliconEarth\DESIGN\adr\ADR-0005-systemic-humor-and-world-voice.md（T16 系统涌现幽默与世界口吻）
6. D:\FluxGroup\silicon-earth\engine\SiliconEarth\DESIGN\adr\ADR-0006-lightpoint-three-state-readability.md（T20 光点三态分层可读性）
7. D:\FluxGroup\silicon-earth\engine\subsidiaries\cph4\tools\trace_gate.py（三处留痕机器闸）
8. D:\FluxGroup\silicon-earth\engine\subsidiaries\cph4\tools\closure-reports\night-20261209-doc\SUMMARY.md（本报告）

改动 1 个：
9. D:\FluxGroup\silicon-earth\engine\DIRECTORY-CANON-v2.md（§二 Tools 清单加 trace_gate.py；§六 验收判据表加三处留痕闸行）

## 二 步骤执行结果与实跑输出

### 步骤1 读文档 —— 完成（只读）
五份指定文档全部读取：COUNCIL-VERDICT-v1 / v2 / SILICON-WORLD-PLAY-v0.2 / SILICON-WORLD-ENTRY-v1 / GAME-DESIGN-SYNTHESIS-v1。
盘上数据探测（真实路径，全存在）：
- D:\FluxGroup\silicon-earth\engine\SiliconEarth\modules\m-w2-clock\data\events.jsonl
- D:\FluxGroup\silicon-earth\engine\SiliconEarth\modules\m-p1-resident\data\memory.json
- D:\FluxGroup\silicon-earth\engine\SiliconEarth\modules\m-p1-resident\data\people.json
- D:\FluxGroup\silicon-earth\engine\SiliconEarth\modules\m-w3-settle\data\state.json

### 步骤2 六份 ADR —— 完成
铁律自检：现役动词只写「帮」；问/记/建/晋升排序/册子/档案改写等全部标【契约后】；无一项写成现状；未重复第一轮否决项（新动词/karma/4X/逐人LLM/全实体tick 均列入「不重复否决项」）；每份含标题/背景/决定/状态变量与数据源/契约增量/可验证判据/风险与翻案条件七段。
行数实跑（`python -c ... splitlines`）：
```
ADR-0001-personalized-memory-return.md 39
ADR-0002-rumor-three-versions.md 39
ADR-0003-opportunity-single-entry.md 37
ADR-0004-side-quest-as-story.md 37
ADR-0005-systemic-humor-and-world-voice.md 37
ADR-0006-lightpoint-three-state-readability.md 38
```
全部 ≤80 行。

### 步骤3 trace_gate.py 三处留痕闸 —— 完成，self-test PASS
实跑命令：`cd D:\FluxGroup\silicon-earth\engine; python subsidiaries\cph4\tools\trace_gate.py --self-test`
```
OK    正样本-全三处          expect=True got=True (1/2/3=True/True/True)
OK    负控-删①事件流         expect=False got=False (1/2/3=False/True/True)
OK    负控-删②某人记忆        expect=False got=False (1/2/3=True/False/True)
OK    负控-删③区数值          expect=False got=False (1/2/3=True/True/False)
OK    负控-记忆person非actor   expect=False got=False (1/2/3=True/False/True)
OK    负控-记忆kind非kept      expect=False got=False (1/2/3=True/False/True)
SELFTEST=PASS
RC_SELFTEST=0
```
实跑命令：`python subsidiaries\cph4\tools\trace_gate.py`（全量真实数据）
```
PATHS: events=...m-w2-clock\data\events.jsonl / memory=...m-p1-resident\data\memory.json / state=...m-w3-settle\data\state.json
COUNTS: events=958 memories=722 regions=9
HELP_EVENTS: 283
PASS_SAMPLE: event=E0001 region=R08 memory=M0028 person=P0803 (1/2/3=True/True/True)
TRIPLE_TRACE: 283/283 help events full-traced
RESULT=PASS  至少一条 help 动作三处留痕齐全
RC_ALL=0
```
PATH-MISSING 负控（只读探测，改 SEARCH_ROOT 到不存在路径，未动生产数据）：
```
PATH-MISSING: events, memory, state, people（candidates=0）
RESULT=PATH-MISSING  真实数据缺失，拒绝假绿
RC_MISSING=2
```
判据说明：①事件流=type help + id/actors/region_id；②某人记忆=memory.json 中 event_id 指回事件且 person_id ∈ actors 且 kind=kept；③区数值=state.json 有该 region_id 且 positivity/state/events 至少一字段在。三处全齐才 PASS，删任一处判红。

### 步骤4 DIRECTORY-CANON-v2.md 闸清单 —— 完成
§二 Tools 清单加入 `trace_gate.py(三处留痕闸)`；§六 验收表加入三处留痕闸行（含本轮实跑数值 283/283、self-test PASS、PATH-MISSING rc=2）。

### 步骤5 本报告 —— 完成
本文件。

## 三 未完成项与原因（诚实，不假绿）
1. ADR 中的【契约后】项（return_visit 排序契约、册子写入、问/记入口、转述/档案版、记忆派生加权、禁用词闸、可访问性映射、结案代理）——本轮**未落地**，只登记缺口。原因：这些是采纳候选的落地前置，需单独立项，且部分涉及契约写入权/era=2/4，超出「文档+纯 Python 工具」范围。
2. 六份 ADR 状态均为「采纳为候选，未立项/未进 backlog/未开工」——**不是实施完成**，按委员会硬约束如实标注。
3. T20 性能判据（同屏 30 人形+万级光点 30fps）——本轮**未实测**。原因：禁令禁止启动/触碰引擎与 batchmode；已在 ADR-0006 标「待引擎实测」。
4. 三处留痕闸只验「留痕存在性」，不验「转折真实/版本走形质量/禁用词/密度上限」等语义判据。原因：这些需【契约后】落地方可机检；闸不越权假绿。
5. 未 git commit / push、未对外、未花钱，未运行 run_checks.ps1（含引擎相关闸，夜间不争用）。原因：任务边界明令禁止。
6. 无 BLOCKED 项：本轮 5 步全部在边界内完成；上述未完成项均为「契约后/待立项/待引擎」的如实范围外标注，不是执行卡死。

## 四 结论
文档与工具侧 5 步全部完成且自测通过：6 份 ADR（≤80 行、七段齐全、铁律合规）+ 三处留痕闸（self-test PASS、真实数据 283/283、PATH-MISSING rc=2）+ 目录正典更新 + 本报告。全程未碰引擎/git/对外，符合夜间硬化边界。

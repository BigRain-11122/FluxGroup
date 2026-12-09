# m-w4-history · 历史与纪年

- **域**：世界
- **状态**：usable
- **owner**：世界席
- **职责**：把事件沉淀成历史：哪一天发生了什么，谁记得；用一件大事给年代命名
- **输入**：events.jsonl（`modules/m-w2-clock/data/events.jsonl`，缺失时退回模块内快照 `data/events.snapshot.jsonl`）
- **输出**：`{"eras": [...], "era_count", "event_count", "span"}`（`--out` 可写 `data/history.json`）
- **怎么跑**：
  - `python modules/m-w4-history/cli.py eras` — 人类可读
  - `python modules/m-w4-history/cli.py eras --json` — 规范化 JSON
  - `python modules/m-w4-history/cli.py eras --json --out modules/m-w4-history/data/history.json`
- **怎么验**：`python modules/m-w4-history/tests/test_history.py`（逐项 PASS/FAIL，rc 0/1）
- **下一步**：在纪年之上做「谁记得」：按年代回放见证人与后果链

## 纪年规则（B6，可复算、零模型）
- **冲击分**：`impact = positive*1000 + 后果链长*10 - (同区当日事件数-1)*5`
  - 候选只收 `weights.positive > 0` 的事件
  - 后果链长 = 该事件在 `causes` 图上直接/间接引出的下游事件数（BFS 去重，成环安全）
  - 同区当日事件越多，单件越不突出
  - 平手按 `(day, id)` 升序，唯一确定
- **切段**：把「有事件的天」按时间排好，等分成 `min(3, 天数)` 段，每段取冲击分最高的那件事作代表
- **年代**：段即区间，`止 = 下一段起 - 1`，末段止 = 世界末日，首段起 = 世界首日 → 首尾相接、不重叠、覆盖全部天数
- **命名**：由代表事件 `text` 提炼——去占位符、去九区地名（含「洲/区」异体）、去阿拉伯数字、取首个分句、只留汉字、≤10 字；提不出则退回类型短名
- **幂等**：同一份事件流，任何次数运行结果逐字节一致（无随机、无时钟、无模型）

## 不许做
- 不改其他模块目录
- 不私改 `CONTRACTS/`
- 不用假数据以外的外部依赖做原型

## 交接
`status` 已置 `usable`；`run` / `verify` 已填。改动仅限 `modules/m-w4-history/**`。

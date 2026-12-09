# m-b1-output · 内容与分发

- **域**：生意
- **状态**：usable
- **owner**：未指派
- **职责**：每日一条《今天发生了什么》，交给 BigStream
- **输入**：事件（`m-w2-clock/data/events.jsonl`）+ 区域状态（`m-w3-settle/data/state.json`）
- **输出**：成文日报（段落）/ 旧版一行 / 机读 JSON
- **怎么跑**：`python modules/m-b1-output/make.py`
- **怎么验**：`python modules/m-b1-output/check.py`
- **下一步**：把成文日报接进 BigStream 发布（配图）

## 不许做
- 不改其他模块目录
- 不私改 `CONTRACTS/`
- 不用假数据以外的外部依赖做原型

## 交接
改完请更新 `module.json` 的 `status` 与 `next`，并在交付里写：改了哪些文件、怎么跑、输出长什么样。

## 成文日报（B4 · 2026-12-05）
- **是什么**：`make.py` 把当日真实事件写成一段 3–6 句中文，按「谁做了什么 → 街区因此怎样 → 一句可回访的钩子」组织。不编事、不堆数字、不上模型：同一份事件流、同一个 day，输出逐字节一致。旧的一行输出没丢，挪到 `--oneline`。
- **怎么跑**：
  ```
  python modules/m-b1-output/make.py            # 今天的成文日报（默认事件流最大天）
  python modules/m-b1-output/make.py --day 830  # 指定某一天
  python modules/m-b1-output/make.py --oneline  # 旧版一行（≤100 字）
  python modules/m-b1-output/make.py --json     # 机读：day / text / sources / oneline
  ```
- **输出长什么样**（第 830 天真实数据）：
  ```
  第830天，封锁区的一处旧线被接上，遗址来客说自己只是顺手。封锁区这一日没出岔子，账往好里偏了一点，人还在往外散。同一天，产能洲有人忙着动手。接上的旧线牢不牢，要等下一次断电才见分晓。
  ```
- **规则**：
  - **只写当日真事**：只取 `day == 目标日` 的事件；主句取当日分量最重的一件（blackout/breach > slip > repair/build/gather > help/teach > weather，平手取最早的）。原文对不上自己的类型（被规则改写过、漏了区名）就改走类型概述，不把别的事安在头上。
  - **街区因此怎样**：只看主事件所在区当天自己的好事/难事，再叠一句 `state.json` 的区域状态（growing/repairing/dispersing/waiting → 人还在往这儿来 / 旧东西还在修 / 人还在往外散 / 还在等一个说法）。状态只在 `state.day` 与当日一致时才用。
  - **钩子**：跟着当日最重的那类事件给，指向明天能回访的那件事。
  - **边界**：当天没事写「街上照旧」；只有好事、只有坏事各有一套说法；禁词（赋能/闭环/维度/首先/其次/总之/值得一提）与真实国家/地名/人名一律不出现——原文里若混进来，改走类型概述。
  - **来源可核**：`--json` 的 `sources` 只列出真正被写进段落的 `event_id`，且都属于那一天。
- **怎么验**：`python modules/m-b1-output/tests/test_daily.py`（13 项，rc 0/1）：空日、单事件、多事件、混合好坏、只有好事、只有坏事、确定性（两次逐字节一致）、禁词拦截、真实地名拦截、长度 40–220 字与 3–6 句、`--json` sources 只含真实 event_id、`--oneline` 旧格式保留、区域状态按日生效。
- **文件**：`make.py`（纯函数 + CLI）、`check.py`（模块自检）、`tests/test_daily.py`。只读 `m-w2-clock/data/events.jsonl`、`m-w1-regions/data/regions.json`、`m-w3-settle/data/state.json`、`m-p1-resident/data/people.json`（旧版一行取势力名）。

## 编年史卡（周卡 · B43 · 2026-12-04）
- **是什么**：`chronicle.py` 从事件流派生一张可分享的周卡。`chronicle(events, day, days=7)` → `{"period": [from, to], "headline", "lines"(≤8), "stats", "card_md"}`。确定性、零模型：没有随机、没有时钟，同一份事件流、同一个 day 永远出同一张卡，输入顺序不影响结果。
- **怎么跑**：`python modules/m-b1-output/chronicle.py --days 7 --out REPORTS/CHRONICLE-WEEKLY.md`（写 markdown；不带 `--out` 只打印。`--day N` 指定期末日，默认取事件流最大天；`--events PATH` 换事件流；相对路径按 silicon-earth 根解析）。
- **输出长什么样**：
  ```
  # 硅基地球·编年史（第 811–817 天）

  这一周，资本洲断过电

  事件 7 · 代价 3（43%）· 意图 0
  类型：help 3 / weather 2 / blackout 1 / repair 1
  九区：协议洲0 · 产能洲0 · 法规洲0 · 能量洲+1 · 资本洲-1 · 新洲+1 · 裂谷0 · 封锁区-1 · 边境+1

  - 第811天·新洲·译言 把 接新人 落下的东西送回去，没等一句谢就走了。
  - …（≤8 条）

  硅基地球·第 817 天
  ```
- **规则**：
  - 统计只从事件推，**不读 state.json**：事件数、各类型数、代价事件占比（`weights.cost > 0`）、九区状态变化（按 `region_id` 计数：好事数 − 代价数 = 净变化，另记 blackout 次数与倾向「断过电 / 回暖 / 吃紧 / 持平 / 安静」）、意图事件数（`type == build` 且 `actors` 是同一个人出现两次）。
  - headline：有 blackout → 「这一周，X断过电」；否则有 breach → 「这一周，X有人背了约」；否则最活跃区 → 「这一周，X最热闹」；没事件 → 「这一周，街上照旧」。X = 这一类事件里出事最多的区，平手取最早出现的那件。
  - lines：先按分量选（blackout/breach > slip > repair/build/gather > help/teach > weather，同分量留早的），再按时间排，每条「第N天·区·text」；超过 8 条先丢最轻的。
  - 文本只做展示级清洗：引擎漏替换的 `{r}` 还原成区名、叠句号「。。」收成「。」，别的一字不动。
- **怎么验**：`python modules/m-b1-output/tests/test_chronicle.py`（rc 0/1）：确定性、合成 10 条含 blackout（headline 含「断过电」、lines ≤8、blackout 排首位、丢的是最轻的）、空期「街上照旧」、headline/窗口规则与文本清洗、真实事件流跑 CLI 写出 `REPORTS/CHRONICLE-WEEKLY.md`（进提交）。
- **文件**：`chronicle.py`（纯函数 + CLI）、`tests/test_chronicle.py`、`REPORTS/CHRONICLE-WEEKLY.md`（跑出来的卡）。只读 `m-w2-clock/data/events.jsonl` 与 `m-w1-regions/data/regions.json`（取区名）。

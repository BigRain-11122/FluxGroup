# m-w3-settle · 状态结算

- **域**：世界　**状态**：building　**owner**：未指派
- **职责**：从事件流回放，算出每块区域的 positivity 与状态；可随时重建
- **输入**：events.jsonl
- **输出**：state.json
- **独占写**：modules/m-w3-settle/data/state.json
- **怎么跑**：`python modules/m-w3-settle/settle.py`
- **怎么验**：`python tools/world_ops.py validate`
- **下一步**：把年龄/人口变化也纳入结算

## 不许做
- 不改其他模块目录（只写上面「独占写」里的路径）
- 不私改 `CONTRACTS/`
- 不用手写结果冒充跑出来的结果

## 交接
三行：改了哪些文件 / 一条命令怎么跑 / 一条命令怎么验（贴退出码）。

## 供给函数 supply（2026-12-04 · GEOPOLITICS 跃迁二「算力即石油」· S3 step 1）

- **是什么**：`supply(day, regions_state, events)` 纯函数——由能量洲（R04）的 positivity、各区自身状态、近 7 天断电，算出每区当天的算力配额（0.5–1.0）与价格（1.0–3.0）。不读盘、不随机、不改入参：同输入同输出。
- **为什么是"会丢"**：电站不行时先少给（配额↓），再变贵（价格↑）；价格 ≥ 2.0 打 `blackmarket` 信号。黑市不单独建模，从价格里自己长出来。
- **公式**（每区，顺序固定）：
  1. 基础 1.0；能量洲 positivity 每低于 70 一分扣 0.01（68→0.98）。电是大家的，所有区都吃这一刀。
  2. 本区状态再乘：repairing 0.95 / waiting 0.9 / dispersing 0.8 / stalled 0.7。
  3. 近 7 天（day−6 … day，含当天）能量洲有 blackout 的，每多一天再 ×0.93；本区有 blackout 的再 ×0.97。同一天多条只算一天；R04 自己断电两条都吃。
  4. 钳到 [0.5, 1.0] 保留 4 位；价格 = 1 + (1 − 配额) × 4，钳到 [1, 3]。
- **入参形状**：`regions_state` = state.json 整包（或其 `regions` 列表 / `{区id: {...}}`）；`events` = events.jsonl 的对象列表，只用 `day` / `region_id` / `type`。
- **why 码**：`energy_pos=67`（能量洲低于 70）· `state=repairing`（本区状态折扣）· `r04_blackout_days=2` · `local_blackout_days=1` · `blackmarket`（价格 ≥ 2.0）· `full`（没被打折）· `energy_unknown`（状态里没有 R04）。
- **文件**：`supply.py`（公式唯一实现）；写 `data/supply.json`（派生物，已 gitignore，删了重跑逐字节一致）；`module.json` 的 writes 还没登记这两条，待模块 owner 补。
- **怎么跑**：`python modules/m-w3-settle/supply.py`
- **怎么验**：`python modules/m-w3-settle/tests/test_supply.py`（rc 0/1）；`python tools/world_ops.py validate`（rc 0）
- **不做**：不写事件、不动 settle.py、不改契约；还没接进 m-w2-clock（引擎消费是下一步的提案）；没有需求侧和库存，价格只是配额的镜像，不是市场撮合价。

## 街区发展阶梯 ladder（2026-12-04 · B42 长青「玩家改变世界形态」· wave 3）

- **是什么**：`ladder(events, baseline, day)` 纯函数——把事件流从第一天逐日回放到今天，算出每区的**结构基线**新值与每一步迁移。settle（D15）只让 positivity 向基线回落，基线本身是势力格局给死的、跑多久都不动；阶梯补上另一半：一个区连续 90 天净贡献够高又没怎么出事，基线上移；连续够低、或出事够多，基线下移。移的是"回落的位置"，不是当天读数。不读盘、不随机、不改入参：同输入同输出。
- **规则**（每区；窗 = 最近 90 天 day−89 … day，含当天；窗内净贡献 = Σ(positive − cost)；坏事 = type 为 blackout / breach 的事件条数，按条不按天）：
  1. 净贡献 ≥ **+8**（`UP_NET`）且 坏事 ≤ **2**（`BAD_MAX_UP`）→ 基线 **+3**（封顶 95）
  2. 净贡献 ≤ **−6**（`DOWN_NET`）或 坏事 ≥ **5**（`BAD_MIN_DOWN`）→ 基线 **−3**（保底 20）
  3. 其余不动。每区每 30 天最多迁一次（防抖）；历史不满一窗（90 天）不评估；已在顶/底、数值不动的那次不算迁移，也不占防抖；起点被手调到界外的，只许往界内走。
- **密度标定裁决（集成席 2026-12-04，按事件密度缩放）**：
  - **原阈值**：净贡献 ≥ **+25** 且坏事 ≤ 2 上移；净贡献 ≤ **−20** 或坏事 ≥ **8** 下移（`UP_NET=25 / DOWN_NET=−20 / UP_BAD_MAX=2 / DOWN_BAD_MIN=8`）。**原因**：按合成事件流标定——测试里每区每天都有事件，90 天窗 ≈ 90 条、净贡献动辄 ±90，线就画在了 +25 / −20；没有对照真实事件密度。
  - **问题**：真实世界事件密度约 **1 条/天/世界**（第 818 天共 824 条、九区，每区 68–104 条），摊到每区每 90 天窗只有 ≈10 条，窗内净贡献只有个位数（第 818 天近 90 天实测 −2 … +10）。原阈值永远够不到，阶梯形同虚设（原阈值首跑 0 迁移）。
  - **裁决**：`UP_NET=+8`、`DOWN_NET=−6`、`BAD_MAX_UP=2`、`BAD_MIN_DOWN=5`——净贡献线约为初稿的 1/3（8/25、6/20），坏事下限 8 → 5；上移要窗口里几乎全是好事，下移只要净 −6 或 5 条断电/违约。**其余规则不变**：±3、钳 20–95、30 天防抖、历史不满一窗不评估、`_meta.seed` 幂等。
  - **复核条件**：这是按当前事件密度标定的，不是普适常数。**事件密度上升**（引擎产出/出事频率变化、事件按区变密）时必须复核这四个数，否则会退化成每 30 天迁一次。复核办法：`python modules/m-w3-settle/ladder.py --dry-run`，看"近 90 天"一列的量级与"迁移 N 次"。
  - **首跑实况**（第 818 天，按裁决阈值）：36 次迁移，34 升 / 2 降——R01 协议洲 73→79、R02 产能洲 68→80、R03 法规洲 62→77、R04 能量洲 56→83（9 次）、R05 资本洲 49→67、R06 新洲 74→95（到顶）、R07 裂谷 33→27、R09 边境 42→45、R08 封锁区不动。事件流本身净偏正（正值 +571 / 代价 −288），阶梯整体上漂；按新基线重跑 settle 后六区 growing、新洲 positivity=100，与 D15 要修的"六区全 growing"相撞——已如实报集成席，阈值是否再调由集成席定。
- **写回与幂等（`_meta.seed`）**：`baseline.json` 的 `baseline` 是"当前基线"（settle 读它），`_meta.seed` 是"回放起点"。首次运行（没有 `_meta`）以盘上 baseline 为起点；之后每次都从 `_meta.seed` 整段重放，所以写回之后再跑、跑一百次，baseline 与 trace 都逐字节相同——迁移只由事件流决定，不会因为"盘上已经加过一次"而再加一次。写回只动"阶梯管着的区"（回放里有迁移的区），别的区原样保留、seed 刷新成盘上现值。**手调基线**：没迁移过的区直接改 `baseline`；迁移过的区要改 `_meta.seed`（只改 `baseline` 会在下次运行时被算回去）。有 `_meta` 没有 `_meta.seed` 直接报错、拒绝重放。
- **文件**：`ladder.py`（规则唯一实现 + CLI）；写 `data/baseline.json`（改值 + `_meta`，进 git）与 `data/baseline-migration.jsonl`（trace，一行一条 `{region, from, to, day, why}`，已 gitignore）。`module.json` 的 writes 还没登记这三条，待集成席补。
- **T4 说明**：trace 与 baseline 里的迁移值都是派生物——只要事件流 + `_meta.seed` 不变，删掉重跑逐字节一致。`state.json` 的 T4 重建只依赖 `baseline.json`；阶梯**还没接进** `tools/advance.py` / `tools/setup.py`，所以 `tools/sim_test.py` 的 T4 目前不经过阶梯；接入后也必须保持"同输入同输出"，否则 T4 会红。
- **怎么跑**：`python modules/m-w3-settle/ladder.py [--dry-run]`
- **怎么验**：`python modules/m-w3-settle/tests/test_ladder.py`（rc 0/1；含"每天每区直接数一遍窗口"的随机对照、真实世界副本跑两遍逐字节一致 + validate）；`python tools/world_ops.py validate`（rc 0）
- **下一步**：接进 `tools/advance.py`，放在 `settle.py` 之前（阶梯先改基线，settle 再按新基线回落，supply 随后刷新）；`tools/setup.py` 的初始化同理。

## 阶梯零和化（2026-12-04 · B44 裁决 · wave 4）

- **为什么改**：v1.0 每区各自判定升降，而事件流本身净偏正（正值 +571 / 代价 −288），于是 36 次迁移全上漂、六区全 growing——D15 复发。**升迁不是白来的**：一个区变好，必须由另一个区变坏来付账。
- **零和规则**（阈值、±3、钳 20–95、30 天防抖、90 天窗、逐日回放定 day、`_meta.seed` 幂等，全部沿用；只加"付款区"）：
  1. **升迁**（窗内净贡献 ≥ **+8** 且 坏事 ≤ **2**）必须认领一个**付款区**：净贡献 ≤ **−6** 的区，按净贡献从低到高（最差优先）排队；升迁 **+3**、付款区 **−3**，成对记一条 trace `{day, up, down, up_net, down_net, why}`。
  2. **无合格付款区**（没有净贡献 ≤ −6 的区，或付款区都已在保底 20 上付不动）→ 该次升迁**推迟不迁**，记 `why="no_payer"`（同一次推迟只在"连续候选"的第一天记一行，不刷屏）。
  3. **纯降迁**（净贡献 ≤ −6 或 坏事 ≥ 5）仍允许单独降（`up=null` 的 trace 行）——结构位可以整体变差，但不能整体变好。
  4. **不重复付**：付款区这一笔 −3 同时兑现它自己的降迁，一次变动只算一次；每个升迁各要一个付款区，一个付款区只付一个升迁。
  5. **零和不变式**：成对迁移一升一降，基线总和**严格不变**；纯降迁让总和减少。**总和永远不会增加。**
- **真实回放（第 818 天，824 条事件）**：`迁移 10 次 = 成对 1 · 纯降 1 · 推迟 8`。唯一成对的是第 574 天 R06 新洲 74→77 由 R07 裂谷 33→30 付账；第 772 天 R07 净 −6 单独再降一笔到 27。**基线总和 495 → 492（−3）**——这 −3 是规则②允许的纯降，不是升迁透支；成对部分严格零和。九区最终基线：R01=73 R02=68 R03=62 R04=56 R05=49 **R06=77** R07=27 R08=38 R09=42。用 `settle.fold_state` 复算状态：**growing 4 区**（R01/R02/R03/R06），R07 落到 stalled——**没有再出现"六区以上 growing"**，D15 的形态问题被零和挡住了。
- **写回仍暂停**：本次**没有**改 `data/baseline.json`（测试里跑的是整树副本，正本一字节未动；`git status` 只有 `ladder.py` 与 `tests/test_ladder.py`）。启用条件（顺序不能换）：
  1. 先**零和规则合入**（本分支评审通过）；
  2. 再**人工批准写回**（`python modules/m-w3-settle/ladder.py` 正式跑，改 baseline + `_meta`）；
  3. 写回**前**复核状态分布：`python modules/m-w3-settle/ladder.py --dry-run` 看"成对 / 纯降 / 推迟"与九区最终基线，确认 growing < 6 再落盘；落盘后立刻重跑 `settle.py` 让 `state.json` 跟上。
- **怎么跑**：`python modules/m-w3-settle/ladder.py [--dry-run]`
- **怎么验**：`python modules/m-w3-settle/tests/test_ladder.py`（rc 0/1；含"全区好→零迁移（no_payer）""全区坏→只降不升""一好一坏→成对""付款区最差优先且只付一次""保底 20 顺位"、300 天随机对照逐步复核零和、真实世界副本跑两遍逐字节一致 + validate rc=0）；`python tools/sim_test.py`（10/10）；`python tools/world_ops.py validate`（rc 0）。

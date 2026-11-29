# 7×24 训练循环（2026-11-29T15:28:06）

> 调度：`com.fluxgroup.trainloop` 每 300s · 当前 未知

## 队列

| 段 | 可用行数 | 可训 | 判据 |
|---|---|---|---|
| memer | 5789 | 是 | 可训（5789 行） |
| shallow | 3220 | 是 | 可训（3220 行） |
| music_seeker | 1698 | 是 | 可训（1698 行） |
| craft_learner | 2596 | 否 | 已被否 18 次，语料 2596 未到 2.0 倍（3076），不再重复同一个失败 |
| feeler | 1107 | 否 | 已被否 16 次，语料 1107 未到 2.0 倍（1330），不再重复同一个失败 |
| tech_nerd | 778 | 否 | 已被否 10 次，语料 778 未到 2.0 倍（968），不再重复同一个失败 |
| peer_pro | 657 | 否 | 上次被否（631 行）且语料只到 657，未涨 15% |
| critic | 555 | 否 | 上次被否（629 行）且语料只到 555，未涨 15% |
| beginner | 193 | 否 | 语料 193 < 200 |
| student | 148 | 否 | 语料 148 < 200 |
| ai_creator | 105 | 否 | 语料 105 < 200 |
| requester | 68 | 否 | 语料 68 < 200 |
| family | 39 | 否 | 语料 39 < 200 |
| traditional | 4 | 否 | 语料 4 < 200 |

## 补料清单（训练线的真实瓶颈）

有 6 个段低于 200 行，合计还差 **643 行**才够开训：

| 段 | 现有 | 差 |
|---|---|---|
| beginner | 193 | 7 |
| student | 148 | 52 |
| ai_creator | 105 | 95 |
| requester | 68 | 132 |
| family | 39 | 161 |
| traditional | 4 | 196 |

## 最近 10 轮

| 时间 | 段 | n | 行数 | val 最低 | 步 | 基座 | 候选 | 人味Δ | 判词 |
|---|---|---|---|---|---|---|---|---|---|
| 11-29T06:18 | music_seeker | 0 | 377 | None | None | None | None | None | BLOCKED（样本不足） |
| 11-29T06:51 | music_seeker | 0 | 377 | None | None | None | None | None | BLOCKED（样本不足） |
| 11-29T07:22 | music_seeker | 0 | 377 | None | None | None | None | None | BLOCKED（样本不足） |
| 11-29T07:53 | music_seeker | 0 | 377 | None | None | None | None | None | BLOCKED（样本不足） |
| 11-29T08:25 | music_seeker | 0 | 377 | None | None | None | None | None | BLOCKED（样本不足） |
| 11-29T08:56 | music_seeker | 0 | 377 | None | None | None | None | None | BLOCKED（样本不足） |
| 11-29T09:28 | music_seeker | 0 | 377 | None | None | None | None | None | BLOCKED（样本不足） |
| 11-29T12:12 | music_seeker | 30 | 377 | 3.122 | 400 | 35.8 | 59.9 | 5.0 | KEEP |
| 11-29T13:51 | memer | 30 | 838 | 3.441 | 400 | 45.2 | 50.1 | 0.7 | REJECT |
| 11-29T15:28 | tech_nerd | 30 | 484 | 3.409 | 400 | 56.1 | 53.9 | -1.7 | REJECT |

> 判据：段内均分 ≥ 基座+5、PASS 不降、人味(human) 不降 2；同段冷却 6h；被否段语料需涨 15% 才重训。

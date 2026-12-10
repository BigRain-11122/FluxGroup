# cangku / RADAR.md — 自媒体域仓库雷达

> 承继：`FluxGroup/subsidiaries/cph4/fleet/github-radar.md`（集团正典，不重立）。本件只写自媒体域的**检索式、评分、落点**。
> 承载：`subsidiaries/cph4/tools/cangku_radar.py` + 计划任务 `Cangku-Radar-Daily`（每日 08:43）。

---

## 一、只扫自媒体域（七组检索式）

| # | 域 | 检索式（GitHub search） | 用途 |
|---|---|---|---|
| 1 | 视频生成 | `video generation stars:>800 pushed:>2026-11-01` | i2v / 新引擎 |
| 2 | ComfyUI 生态 | `comfyui stars:>200 pushed:>2026-11-15` | 节点 / 性能 |
| 3 | 人脸/口型 | `face swap OR lip sync OR talking head stars:>500 pushed:>2026-11-01` | 身份保持 |
| 4 | 超分/修复 | `upscale OR super resolution video stars:>300 pushed:>2026-11-01` | 4K 出片 |
| 5 | LoRA 训练 | `lora training stars:>300 pushed:>2026-11-01` | 角色一致性 |
| 6 | 字幕/语音 | `subtitle OR asr OR tts stars:>1000 pushed:>2026-11-15` | 字卡 / 音画 |
| 7 | 剪辑/装配 | `video editor OR ffmpeg pipeline stars:>500 pushed:>2026-11-01` | 装配链 |

**查询节流**：匿名 API 每分钟 10 次、每小时 60 次 → 一次扫描 7 组 = 7 次，一天一次足够；失败重试不超过 2 次。

## 二、评分（进候选池的门槛）

```
score = stars_norm + recency_bonus + license_bonus + fit_bonus
  stars_norm      = min(stars / 5000, 1.0) * 40
  recency_bonus   = 近 30 天有 push ? 20 : 近 90 天 ? 10 : 0
  license_bonus   = MIT/Apache/BSD ? 20 : 其他许可 5 : 无许可 0
  fit_bonus       = 命中自媒体关键词（mv/kf/i2v/lora/subtitle/upscale/comfy）? 20 : 0
```

- ≥70：入 `inbox` 的 `shortlist`（日报直接看）
- 50–69：入 `watch`（观察）
- <50：只留计数，不落详情

## 三、落点（评估后）

1. `shortlist` 件 → 人工/导演席 8 分钟内判一次：契合就 clone 到 `repos/<owner>__<name>`，登记 `INDEX.json`。
2. 装不上的写 `rejected` + 原因（环境/许可/效果），不许静默丢弃。
3. 与《石刻之约》直接相关的件（身份/一致性/超分/口型）优先。

## 四、产出格式

`subsidiaries/media/cangku/inbox/radar-YYYYMMDD.json`：

```json
{"scanned_at":"...","queries":[{"q":"...","hits":12}],
 "shortlist":[{"full_name":"owner/name","stars":1234,"license":"MIT","url":"...","score":82,"desc":"..."}],
 "watch":[...],"counts":{"total":140,"new":12,"dup":128}}
```

同时写 `subsidiaries/media/cangku/logs/radar-YYYYMMDD.log`（一行一组查询 + 结果数）。

## 五、纪律

- 只读 API，不写入 GitHub；不放 token（匿名即可）。
- 与集团雷达错峰：集团晨检班 08:43 双查，本雷达同日 08:43 深扫 7 组——若同日重复，以集团件为准，本件只补自媒体域缺口。
- 候选不等于采用；采用必须过 `README.md` 的入库四道门。

## 六、合规红线（命中即判负，不落 shortlist）

| 类 | 例子 | 处置 |
|---|---|---|
| NSFW / 无审查生成 | uncensored / nsfw / 绕过安全策略 | 判负留痕，不评估 |
| 去 AI 水印 / 绕 AIGC 标识 | remove-ai-watermarks / 去水印 | 判负（违反 AIGC 标识合规） |
| 盗版素材 / 破解 / 共享 key | 破解模型站 / 白嫖 API | 判负 |
| GPL/AGPL 进交付链 | — | 只作工具环境，交付链禁用 |

判负件照旧写进 `inbox` 的 `rejected` 字段（一句话原因），不许静默丢弃。

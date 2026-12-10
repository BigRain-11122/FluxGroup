# V10 回执 — 回 v1-master 骨架 + 港台工艺增量（2026-12-05）

> 令源：CEO「11 月认可过几次，越改越糟；把好的留下，错误的改好；不要俗，要 80/90 后喜欢的港台调性 MV 二创，基于原著高于原著，带港台 MV 导演/黄中平思路」。
> 反思正身：`REFLECTION-20261205.md` · 导演体系：`MV-DIRECTOR-SYSTEM-v1.md` · 三专家件 `EXPERT-*.md`。

## 一、v10 做了什么 / 没做什么

| | 内容 |
|---|---|
| **骨架（保留）** | 全盘沿用 11-25 `爱在西元前-全片-v1-master.mp4` 的镜头序列——实测有脸帧 **60.3%**、大脸 **54.7%**（v6/v9 只有 35.5%/27%），这是你认可期「每两句有一张脸」的版本 |
| **工艺（修好）** | ① 5279 夜档分档调色（黑位 lift、halation σ16、暗角 0.26）；② 片名/歌词改**繁体 + 描边**（繁体 Noto CJK + opencc s2t）；③ 原曲音轨 `0:a` 直接 copy |
| **没做（诚实）** | 未重排镜头结构、未加 9 点 xfade、未换人物脸（Krea2 LoRA 环境未装完）——这三项是 v10.1 的工作 |

## 二、产物

| 件 | 路径 |
|---|---|
| v10 预览 | `K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\v10\STONE-v10-preview-768p.mp4` |
| 繁体字卡 | `...\v10\stone-subs-v10.ass` |
| 前后对比板（上 v1 / 下 v10 同时间点 9 格） | `...\v10\V10-BEFORE-AFTER.png` |
| KF 人物镜盘点 | `...\v9\kf-face-inventory.txt`（95 张中 FACE 22 / SMALL 21 / OBJECT 52） |
| 终验闸 JSON | `subsidiaries\cph4\fleet\out\mv\stone-v10-gate.json` |

## 三、实测判据（终验 · 2026-12-06 已跑通）

终验脚本 `verify_v10.py`：framemd5 逐帧哈希 + freezedetect + signalstats，结果落 `subsidiaries/cph4/fleet/out/mv/stone-v10-gate.json`。

| 项 | v1-master（基线） | v10（预览） | 判读 |
|---|---|---|---|
| 分辨率 | 1344×768 | 1344×768 | 一致 |
| 时长 | 234.291667s | 234.291667s | 零漂移 |
| 帧数 | 5623 | 5623 | 零丢帧 |
| 重复帧 | 0 | 0 | 无像素复读 |
| 内部冻结 | 0 | 0 | 无中段卡带 |
| 尾冻结 | 233.33s→EOF（0.96s，继承） | 233.33s→EOF（0.96s，继承） | 白名单 `<2s`，非新增 |
| YAVG | 67.45 | 66.17 | 调色后略降 1.28，属工艺层 |
| 暗帧占比 | 2.24% | 2.28% | 基本不变 |
| 闸判定 | PASS | PASS | 技术闸过 |

> 早前 `frames=0` 是把 `framemd5` 误当滤镜用；已改为 `-f framemd5 -` 读 stdout，并给 freezedetect 解析了 `freeze_start/freeze_end` 时码，尾冻结 `<2s` 入白名单。两份文件同一段尾冻结=源自带，v10 未引入新问题。

## 四、仍欠（下一版 v10.1 才能呈 CEO）

1. **人物一致性**：22 张 KF 脸镜远不够支撑 60% 的时长，须用 Krea2 底模重训 jman/ljher（`ai-toolkit-venv` torch 未装，任务 stopped）。
2. **9 点 xfade 链**：`R-20261016-mv-edit-grammar-01.md` §二 的 fade 7 + hblur 2 共 7.00s 尚未落进 v10。
3. **8 个现代镜设计**：`EXPERT-短剧漫剧叙事语法.md` 给的现代镜（书房/照片/相遇）待资产签名后补烧。
4. **双签**：导演席 + 制监席未签，按 00-CANON 铁律**不呈 CEO**。

---

署：导演席（主会话）· 三席研究见 STONE/EXPERT-*.md

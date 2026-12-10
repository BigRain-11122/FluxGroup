# RADAR-LOG — 仓库雷达运行台账（人读摘要）

> 机读原始件在 `inbox/`（gitignored）。本文件只记**每轮摘要 + 判读结论**，随 git 分发。
> 口径：`RADAR.md`；正典：`FluxGroup/subsidiaries/cph4/fleet/github-radar.md`。

---

## 2026-12-05 首轮（radar-20261204-2358 / radar-20261205-0001）

**扫描**：7 组检索式（视频生成 / ComfyUI / 人脸口型 / 超分 / LoRA / 字幕语音 / 剪辑），94 条结果，89 新。
**结果**：shortlist 50 · watch 26 · rejected 5（NSFW/去水印等合规红线）。

### 已登记 INDEX（watch，待评估）

| 件 | ★ | 许可 | 用途 |
|---|---:|---|---|
| HBAI-Ltd/Toonflow-app | 23.7k | MIT | 剧本/分镜/角色一致性（模块可借鉴） |
| Forget-C/Jellyfish | 7.5k | Apache-2.0 | 角色一致性管理 + 分镜 + 视频生成 |
| modelscope/FunClip | 6.7k | MIT | 视频转写 + 字幕（歌词对齐/字卡） |
| YaoFANGUK/video-subtitle-remover | 14.0k | Apache-2.0 | 去硬字幕（素材清理） |
| hao-ai-lab/FastVideo | 4.9k | Apache-2.0 | 视频推理加速（i2v 候选） |

### 判负（合规红线）

- `Anil-matcha/Open-Generative-AI`（uncensored 生成）
- `Arekejoker/qwen21-nsfw-pose-skill`（NSFW）
- `wiltodelta/remove-ai-watermarks`（去 AI 水印，违反 AIGC 标识）
- 其余短剧/漫剧工作台：**业务线已退役，不进 shortlist 采用**，仅作 MV 模块参考。

### 下一步

- FunClip 优先试（字幕/歌词对齐是《石刻之约》字卡的直接需求）。
- 其余保持 watch，不占产能。

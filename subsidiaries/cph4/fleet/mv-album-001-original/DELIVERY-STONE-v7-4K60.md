# 交付回执 ·《石刻之约》v7 定版 · 4K60（2026-11-29）

> 主交付：`subsidiaries/media/mv-album-001-jay/release/AXYQ-FINAL-v7-2160p60.mp4`
> 规格：**3840×2160 · 60fps · 234.18s · 922MB · H.264 + AAC 256k**
> 源母版：`release/AXYQ-FINAL-v6-768p.mp4`（1344×768/24fps/234.25s/119MB）
> 定版锁：`subsidiaries/cph4/fleet/mv-album-001-original/FINAL-LOCK.json`（sha256 `7d35a1ca13e8…`）
> 群审：`subsidiaries/cph4/fleet/mv-album-001-original/PANEL-REVIEW-v7.md` → **VERDICT: PASS**（十席九硬门全过）

## 一、这一版改了什么（对应 CEO 每一条）

| CEO 要求 | 本版落点 |
|---|---|
| 不重复镜头 | 58 镜 / 58 段素材，1:1；逐帧 framemd5 复读 **0** |
| 叙事完整、衔接不莫名其妙 | 逐句语义映射（`make_plan_v6.py` 的 LINE_POOLS）+ 整拍吸附 83% |
| 黑玄武岩镜头烂 | 重烧 5 镜：第一凿（黑岩灰白新茬）/刻痕被光扫亮/石屑与手/火光扫整碑/暗场刻痕 |
| 博物馆相遇要唯美有表演 | 重烧 4 镜：她隔玻璃读碑 / 他抬眼 / **隔玻璃对视** / 她含笑回头（替换旧"呆回望"） |
| 片尾 | 玻璃柜空镜+人影倒影（第四面墙） |
| 男女主一致性（LoRA 崩） | 根因=训练器写死他机路径 + 数据集标注 `light beard`；已修并重训 **jman_v4 / ljher_v1**（800 步/rank32/27.6 epoch），相遇 4 镜用新 LoRA 出关键帧 |
| 字体不好看 | Noto Serif SC 片名（字距 26）/ Noto Sans SC 歌词（字距 1.6·软影无硬描边） |
| 暗水影 | 程序化焦散掩到暗部，screen 0.03（第一版 0.15 满屏花纹已废） |
| 多点光源刻意 | 高光压缩曲线（0.72→0.70 / 0.88→0.83 / 1→0.94）+ 轻泛光；多点光率 0/58 |
| 呆镜/冻帧 | 全镜强制最小位移（push≥10%）；呆镜 0/58、复读帧 0 |

## 二、4K / 60 的实话

| 项 | 实际做法 | 说明 |
|---|---|---|
| 4K | **ffmpeg lanczos + unsharp**（3840×2160） | 真超分（Real-ESRGAN）在本卡走 PyTorch **14 秒/帧 → 全片 22 小时**，不具可行性（ncnn-vulkan 版才会快）。已试 ComfyUI 单帧 API 路线亦为 10.5 秒/帧。**如实标注为高质量重采样，不冒充超分。** |
| 60fps | `minterpolate mi_mode=blend` | mci 运动补偿在 4K 下同样超时（采样实测超标），自动降级为 blend（无跳帧、轻微软化），模式记录在 `AXYQ-FINAL-v7-2160p60.mp4.mode` |

若需**真超分 4K**：可行路径是装 `realesrgan-ncnn-vulkan`（Vulkan 版），预估 0.3-0.5 秒/帧（30-45 分钟全片）；或等 bm-d（48G）入网跑 PyTorch 版。

## 三、夜间流水线修掉的四个真 bug（都已焊进闸）
1. `crop` 用 `zoompan` 的 `on` 变量 → 11 个横移镜空壳、画面"粘住"；改用 `n`；
2. `zoompan` 默认 25fps **吃掉 setpts** → 全片短 57 秒；改显式 `fps=24` 且 setpts 放运镜后；
3. 无限循环水纹 `-stream_loop -1` 让成片"续命"克隆末帧（904 帧）；blend 加 `shortest=1`；
4. 分段逐镜取整累积误差 ±0.42 秒；改**累计取整**（总和恒等于 5622 帧）+ 拼接长度断言。
5. 另：阶段失败仍打 OK（fail-open）→ 改 fail-loud + 产物核验（KF 数/burn 数），修 repair 路径。

## 四、验收数据（可复算）
- 素材唯一率 58/58；重复帧 0/5622；时长 234.25s（母版）/234.18s（4K60）；响度 -14.2 LUFS；
- 呆镜 0/58；多点光 0/58；拍点吸附 83%；最短镜 0 镜 <1.2s；
- 群审 `PANEL-REVIEW-v7.md`：9 个硬门全 PASS（对比度 0.128）。

---
署名：bm-c 传家宝 · 导演席 / 编剧席 / 摄影席 / 剪辑席 / 调色席 / 声音席 / 制片席 · 2026-11-29

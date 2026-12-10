# 任务板执行回执 · 2026-12-04（bm-c）

> 令源：CEO 2026-12-04「排满任务 一个个执行！要科学」「太慢…全力高强度高效率」
> 板：`subsidiaries/cph4/fleet/mv-album-001-jay/jd-nz-lane/TASKS.md`　驱动：`run_all.py`（幂等·单飞），日志 `run_all.log`

## 一、速度定谳（先解决慢）

| 事实 | 数字 |
|---|---|
| 慢的根因 | `qwen_image_2512` 在 8188（`--disable-smart-memory`）下**每张重载 12GB 模型 + 7B 文本编码器** |
| 换线 | 娘子线改 `DreamShaperXL 8 步`（模型驻留） |
| 出图速度 | **13.0 秒/张**（12 张 156 秒；3 张补拍 55 秒） |
| 动画线 | `animagine 20 步`：**19.5 秒/张**（30 张 585 秒） |
| 结构错的 | v1 流水站「每 10 分钟只推一站」→ 改 `--drain` 一次跑完 + 节拍 3 分钟 + 让路阈值 pending>3 |
| 另一个真坑 | 我重复起了 3 个同名脚本抢同一批出图 → 已杀，改为单飞锁 |

## 二、任务板状态

| # | 任务 | 结果 | 证据 |
|---|---|---|---|
| 1 | JD-REDESIGN4（朴素的爱 4 镜改物件/剪影语法） | **DONE** | `subsidiaries/media/.../jd-anime/kf30/T05b/T21b/T22b/T25b.png`（4 张，22 秒/张） |
| 2 | JD-B30（30 镜尾帧） | **DONE 30/30** | `subsidiaries/media/.../jd-anime/kf30b/T*_B.png`（585 秒，19.5 秒/张） |
| 3 | JD-ANIMATIC2（30 镜粗样） | **DONE** | `subsidiaries/media/.../jd-anime/animatic/JD-ANIMATIC-v2.mp4`（9.2MB，36 秒，无音轨） |
| 4 | JD-I2V-PROBE（动画风进 i2v） | **DONE** | `subsidiaries/media/.../jd-anime/i2v-probe/jd-T03-i2vprobe.mp4`（107 帧/480P/195 秒） |
| 5 | NZ-I2V-PROBE（写实国风进 i2v） | 见下 | `subsidiaries/media/.../niangzi/i2v-probe/` |
| 6 | JD-KF-GATE（动画线标定） | **完成但判 advisory** | `subsidiaries/cph4/fleet/mv-album-001-original/kf-gate-thresholds.jd.json` |
| 7 | NH-BRIGHT（黑色幽默提亮预览） | **DONE** | `subsidiaries/media/.../deliverable/黑色幽默-全片v1-BRIGHTEN-preview-20261204.mp4` |

## 三、两条硬结论（本轮的"科学"部分）

### 结论 1：动画风可以进 i2v，不会被照片化 ✅
抽 4 帧（0.2s/1.2s/2.4s/3.6s）判读：赛璐璐平涂、细墨线、平色块**全程保住**，H3 没有把它拉回写实。
**代价**：人脸在第 3 秒后开始崩（五官错位、手部消失）。→ 立律：动画线单镜 **≤3 秒**、避免正脸大特写、首尾帧都挂（fl2va）。

### 结论 2：KF 闸对动画线只能做 advisory，不能当闸
用 30 张正控标定后：**正控 22/34 通过、负控（16% 纯白过曝团）能拦住**。
挂的理由集中两项——`高光占比`（动画天空/窗格天然大片亮）与`亮点团`（碎高光多）。
**判定**：不为过闸去改画风（那会把动画改成暗调）；动画线的真闸 = `JD-ANIME-STYLE-v1.md` 的五项自检（风格/年代/人物/构图/干净）。

## 四、下一步（已排好，按序执行）

1. NZ-I2V 探针判读（写实线是否被沙尘糊）。
2. 动画线按「≤3 秒 + 避正脸」重排：把 30 镜切成 2-3 秒单元再逐条烧 480P。
3. 娘子 12 镜补 B 帧（同 `One beat later` 规则）→ 装配。
4. 黑色幽默提亮版交导演席看（不擅自替换交付件）。

署名：bm-c（传家宝席）· 2026-12-04

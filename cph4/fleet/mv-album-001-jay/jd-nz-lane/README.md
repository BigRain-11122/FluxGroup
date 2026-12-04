# JD-NZ-VISION-LANE — 简单爱（复古动画）× 娘子（国风写实）流水站

> 自决线（CEO 2026-12-03「你自己决策然后循环科学推进」）。本件是运行说明，不是新法。
> 位置：`cph4/fleet/mv-album-001-jay/jd-nz-lane/`

## 一、它是什么

一条**幂等、单飞、让路**的视觉流水站：每 10 分钟由一个 tick 推进一站，跑完一站才走下一站，
产物齐了自动 SKIP；显卡被别人占着就整轮让路（不抢卡）。

| 站 | 车道 | 干什么 | 产物 |
|---|---|---|---|
| JD-FIX6 | gpu | 简单爱 6 个塌镜按 v3 提示词重出 | `media/.../jd-anime/kf30/T*.png` |
| JD-REDESIGN4 | gpu | 4 个「模型画不了动作」的镜改物件/剪影语法 | 同上，`T05b/T21b/T22b/T25b.png` |
| NZ-FIX3 | gpu | 娘子 3 处硬伤修正（无手刀鞘／素土门／方孔铜钱） | `media/.../niangzi/styling/*-v2.png` |
| NZ-KF12 | gpu | 娘子五幕 12 张关键帧 | `media/.../niangzi/kf12/` |
| JD-B30 | gpu | 简单爱 30 镜尾帧（`One beat later: <终态>`） | `media/.../jd-anime/kf30b/` |
| CPU-ANIMATIC | cpu | 30 镜重编 animatic | `media/.../jd-anime/animatic/*-v2.mp4` |

## 二、怎么跑

```powershell
python cph4\fleet\mv-album-001-jay\jd-nz-lane\lane.py --status        # 看六站
python cph4\fleet\mv-album-001-jay\jd-nz-lane\lane.py --tick          # 推一站
python cph4\fleet\mv-album-001-jay\jd-nz-lane\lane.py --run NZ-KF12 --force
```
计划任务：`JD-NZ-Lane-Tick`（every:10m，隐藏链；S4U 因未提权降级为 Interactive，已入 task-s4u-backlog）。

## 三、设计上的三个判断（有据）

1. **不逼模型画它画不了的动作**：`animagine` 在「递手/撑伞/水洼/骑行」四类动作上连续两版失败（v2/v3 实锚），
   正解是改镜头设计——用**物件与剪影**承载（鞋与石阶＝扶起；栏杆水珠＝雨停；俯拍收伞＝关系残留；远景剪影＝远去）。
   这是 90 年代动画的常用语法，不是妥协。
2. **娘子=写实线**，用 `qwen_image_2512 + 2step LoRA`；三处硬伤已定稿（方孔铜钱／素土门／无手刀鞘）。
3. **让路优先**：tick 前查 8188 队列，非空直接返回（别的车道在烧就不抢）。

## 四、当前状态（2026-12-04 10:5x）

- JD-FIX6 **DONE** · NZ-FIX3 **DONE**
- 待跑：JD-REDESIGN4 → NZ-KF12 → JD-B30 → CPU-ANIMATIC
- 台账：`state.json`（每站 status/tries/last/ts）· 日志 `lane.log`

署名：bm-c（传家宝席）· 2026-12-04

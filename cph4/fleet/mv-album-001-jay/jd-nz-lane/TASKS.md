# 自媒体视觉 任务板（2026-12-04 bm-c 自决）

> 规则：一次只跑一件，跑完验收再下一件；每件都有机械可核验的判据；产物齐=SKIP。
> 驱动：`run_all.py`（幂等单飞）· 长批：`local-i2v/h3_i2v_album.py --manifest`（SKIP 断点续烧）

| # | 任务 | 道 | 状态 | 证据 |
|---|---|---|---|---|
| 1 | JD-REDESIGN4（4 镜改物件/剪影语法） | gpu | **DONE** | kf30/T05b/T21b/T22b/T25b.png（22s/张） |
| 2 | JD-B30（30 镜尾帧） | gpu | **DONE 30/30** | kf30b/*_B.png（585s·19.5s/张） |
| 2b | 4 张改设计镜的尾帧 | gpu | **DONE 4/4** | kf30b/T05b/T21b/T22b/T25b_B.png（280s） |
| 3 | JD-ANIMATIC2（30 镜静帧粗样） | cpu | **DONE** | animatic/JD-ANIMATIC-v2.mp4（36s·9.2MB） |
| 4 | JD-I2V-PROBE（单镜验风格） | gpu | **DONE** | i2v-probe/jd-T03-i2vprobe.mp4（107 帧）→ 结论：风格保住，脸 3s 后崩 |
| 5 | NZ-I2V-PROBE | gpu | **DONE** | niangzi/i2v-probe/nz-NZ21-i2vprobe.mp4 → 结论：稳定不糊，地形有漂移 |
| 6 | JD-KF-GATE 标定 | cpu | **DONE（判 advisory）** | kf-gate-thresholds.jd.json（正控 22/34·负控拦住） |
| 7 | NH-BRIGHT 提亮预览 | cpu | **DONE** | deliverable/黑色幽默-全片v1-BRIGHTEN-preview-20261204.mp4 |
| 8 | **JD 30 单元 i2v（3s/480P）** | gpu | **DONE 30/30** | i2v-30/*.mp4（34.3MB·4765s≈79min） |
| 9 | **JD 粗剪 v1** | cpu | **DONE** | i2v-30/JD-I2V30-CUT-v1.mp4（**91.25s**·2190 帧·0 复读·0 冻结） |
| 10 | NZ 12 单元 i2v（4s/480P） | gpu | **RUNNING** | niangzi/i2v-12/ |
| 11 | NZ 粗剪 | cpu | PENDING | 依赖 10 |
| 12 | 成片交付闸（响度/黑帧/冻结/规格） | cpu | PENDING | 依赖 9、11 |
| 13 | 声画合成（原曲到位后） | cpu | BLOCKED | 原曲不在本机 |

## 本轮新增规矩（有据）

1. **动画线单镜 ≤3 秒**（人脸第 3 秒开始崩→实测 4 帧判读）；避正脸大特写；首尾帧都挂（fl2va）。
2. **写实线单镜 ≤4 秒**（沙丘地形会漂移）；固定机位、少给地面大远景。
3. **物件特写别进 i2v**：T30 自行车特写在 i2v 里结构崩坏 → 物件镜用静帧＋剪辑处理，不烧运动。
4. **KF 闸对动画线只做 advisory**：正控 22/34、负控能拦；不为过闸改画风。

## 待办（按序）

- NZ 12 条出来后粗剪（≤48s）→ 交付闸 → 两份粗样一起呈。
- 简单爱 30 条已 91s，接下来要补到歌长（271s）：同场景二烧（换 seed/微变动作）+ 空镜补足 → 约 60 条。
- 凡 480P 粗样过眼后，再按需升 768P（同配方重烧）。

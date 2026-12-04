# 续跑卡（自动生成，勿手改）

> 生成时间：2026-12-04 02:45Z ｜ 由 `node tools/resume.mjs` 写入
> **新会话/新 worker 的第一件事：读这张卡，然后跑 §开工必跑。**

## 一句话状态

模块 **55/76 done** · 轮次 **57** · 当前 **M65**（生图：体素草模 × 本地产图（钉死 60° 机位与大小）） · 上次测试 通过

## ⚠ 有告警（work/loop/ALERT.md）

```
## 自动执行未通过 20261202015322
- 模块 M4
- 原因 no-change
- 已回滚

## 自动执行未通过 20261202020558
- 模块 M5
- 原因 judge-fail
```

## 下一步（按 QUEUE 顺序）

1. **M63 首街草模库：16 件参数化体素草模** ｜ 验收：首街 16 件各有草模；G-buffer 全部可出；草模登记 footprint / facing / 材质分组
2. **M64 模型 / LoRA / 负面嵌入巡礼** ｜ 验收：同题 ≥6 组对照入台账；各类型（建筑 / 道具 / 人物 / 地面）各定一个最优配方
3. **M66 风格定稿：云端三方向提案板 → 风格圣经** ｜ 验收：同一街景三方向各一张呈 CEO 点选；选定后写成风格圣经并升成机检项


## 开工必跑（顺序固定）

```bash
cd E:\Flux\world\ugc
node tools/resume.mjs          # 刷新本卡
node tools/checkpoint.mjs      # 语法 + DOM 对账 + 24 组测试（约 20 秒）
```

## 收工必做（这是"烧完就停"的根治）

1. `node tools/checkpoint.mjs` 全绿
2. `git add -A && git commit`（**先提交，再启用自动循环**，否则 worker 回滚会覆盖未提交改动）
3. `node tools/resume.mjs` 刷新本卡

## 最近提交

```
413484f6d feat(engine): Tuanjie FluxStreet first street - voxel-native assets in-engine with 2D lights + post (screenshot v3)
4246ddcfd plan(ugc): task plan v1 - critical path A1>A2>B1>B2>B5, four lanes, acceptance + kill criteria
d2b2215db feat(ugc): art pipeline v2 = voxel-native (kits + HQ voxel renderer, 8 channels) - adopted as backbone
31098f797 feat(sd): alignment gate measured (IoU mean 0.385, 0/15 pass) -> pivot to appearance-first geometry reconstruction; feed lab queue
b4e779f21 docs: register UGC asset framework in cross-machine index
```

## 已知坑（踩过的，别再踩）

- **自动循环会回滚未提交改动**：动 demo 前 disable 三个任务（Guard→Worker→DevLoop），改完 commit 后再 enable。
- **禁 PowerShell 相对路径 + 空值写文件**：`[IO.File]::WriteAllText` 配合 `ReadAllText` 抛错时会把文件写成 0 字节。
- **canvas 必须显式 `width/height:100%`**：否则 DPR≠1 时画面放大裁切、点击错位。
- **机检等级是 `err` 不是 `error`**：汇总统计要同时认两种。
- **注册表缺失 = 必须 fail-closed**：否则 A301/A302/A304/A305 全部静默跳过。
- 正典：`UGC-UI-CANON-v1.md`（界面）/ `UGC-THREAT-MODEL-v1.md`（安全与信任边界）/ `work/loop/QUEUE.md`（进度唯一真源）

# 续跑卡（自动生成，勿手改）

> 生成时间：2026-12-03 14:20Z ｜ 由 `node tools/resume.mjs` 写入
> **新会话/新 worker 的第一件事：读这张卡，然后跑 §开工必跑。**

## 一句话状态

模块 **51/64 done** · 轮次 **54** · 当前 **M44**（判据：run-all 输出 .results.json，judge 只读它） · 上次测试 通过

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

1. **M45 UI：抽 core-pure.js（roomDoorZones/roomFreeAt/snapshot/canPlace）** ｜ 验收：断言：node 侧可直接测房间门净空与撤销快照（≥5 条）
2. **M46 UI：手持/选中收敛为 selectReducer** ｜ 验收：断言：hold/pickObject/cancel 三态互斥（≥3 条）
3. **M47 无障碍：卡片/边/配色改 button + canvas tabindex + 模态焦点锁** ｜ 验收：断言：Tab 可完成选件与放置（人工 checklist 1 条 + DOM 结构断言）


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
7927c0b feat(sd): 本地生图批处理 + 三模型对照 + 提示词集锁机位
83e1891 feat(sd): 本地生图产线骨架（diffusers + 提示词集 + 生成脚本）
6c8aa42 feat(layers): 世界分层契约（13 层）+ 接入块校验 + 77 断言
4fa3507 feat(units): 把单位表接进工具（根因修复）+ 13 断言
b8641e9 feat(contract): M53 块契约 flux.block/1 + 校验器 + 11 断言
```

## 已知坑（踩过的，别再踩）

- **自动循环会回滚未提交改动**：动 demo 前 disable 三个任务（Guard→Worker→DevLoop），改完 commit 后再 enable。
- **禁 PowerShell 相对路径 + 空值写文件**：`[IO.File]::WriteAllText` 配合 `ReadAllText` 抛错时会把文件写成 0 字节。
- **canvas 必须显式 `width/height:100%`**：否则 DPR≠1 时画面放大裁切、点击错位。
- **机检等级是 `err` 不是 `error`**：汇总统计要同时认两种。
- **注册表缺失 = 必须 fail-closed**：否则 A301/A302/A304/A305 全部静默跳过。
- 正典：`UGC-UI-CANON-v1.md`（界面）/ `UGC-THREAT-MODEL-v1.md`（安全与信任边界）/ `work/loop/QUEUE.md`（进度唯一真源）

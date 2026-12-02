# 续跑卡（自动生成，勿手改）

> 生成时间：2026-12-02 15:52Z ｜ 由 `node tools/resume.mjs` 写入
> **新会话/新 worker 的第一件事：读这张卡，然后跑 §开工必跑。**

## 一句话状态

模块 **22/57 done** · 轮次 **25** · 当前 **M17**（年轮时间线 UI） · 上次测试 通过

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

1. **M17 年轮时间线 UI** ｜ 验收：地块历史按时间轴展示+前任痕迹可视化；测试 ≥2
2. **M18 发现页** ｜ 验收：世界浏览/精选/搜索三入口；测试 ≥3
3. **M19 我的地块** ｜ 验收：列表/状态/版本/删除；测试 ≥2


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
1655ddf feat(ugc): 世界生成地基 + 高清体素资产包（团结可导入）
898261a chore(ugc): 复盘要能改规则——meta-retro + 判据钉死 + 流程台账
43592b9 chore(ugc): 把"下一步/验证命令/已知坑"钉到磁盘——checkpoint + resume 两件工具
4c4ebb0 fix(ugc): 性能两件 + 落盘诚实化 + 触屏/模态细节（评审尾款）
b53cd87 test(ugc): 补四维测试（可扩展/健壮/安全/稳定）+ 三个真 bug
```

## 已知坑（踩过的，别再踩）

- **自动循环会回滚未提交改动**：动 demo 前 disable 三个任务（Guard→Worker→DevLoop），改完 commit 后再 enable。
- **禁 PowerShell 相对路径 + 空值写文件**：`[IO.File]::WriteAllText` 配合 `ReadAllText` 抛错时会把文件写成 0 字节。
- **canvas 必须显式 `width/height:100%`**：否则 DPR≠1 时画面放大裁切、点击错位。
- **机检等级是 `err` 不是 `error`**：汇总统计要同时认两种。
- **注册表缺失 = 必须 fail-closed**：否则 A301/A302/A304/A305 全部静默跳过。
- 正典：`UGC-UI-CANON-v1.md`（界面）/ `UGC-THREAT-MODEL-v1.md`（安全与信任边界）/ `work/loop/QUEUE.md`（进度唯一真源）

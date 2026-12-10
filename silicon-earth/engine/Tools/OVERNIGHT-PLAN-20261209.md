# 硅基世界 · 今晚自动化推进计划（2026-12-09 01:17 → 08:00 +08:00）

> 用户令："给我排好一晚上的工作，自己科学决策自动化推进"。
> 实测起始时间：`2026-12-09 01:16:14 +08:00`。距 08:00 约 6h43m。

## 0. 当前基线（开工前实证）

1. 开发项已全闭环：`subsidiaries/cph4/tools/closure-reports/batchmode-final.json` = `shaderErrors:0 / passRuns:3 / PASS`（01:13:14）。
2. C1/C2/C3/C5、B1–B7、C7–C10 全部 batchmode 3/3 + 版权闸 PASS。
3. 版权闸：`check_ip_originality.py` PASS（OWN 33 / THIRD 293 / 0 雷同 / 0 缺头）。
4. **唯一红灯**：发布闸 FAIL——`build_release_filter.py --release` 命中 3 个排除目录仍在 Assets：
   - `Assets/_External/Reference/_Reference/POLYGON`（137744 文件）
   - `Assets/_External/Vendor/ThirdParty/Shader/MISC-060`（403 文件）
   - `Assets/_External/Vendor/ThirdParty/GUI`（50911 文件）
5. 外部会话占用：Tuanjie.exe PID 6532 正在跑 `CharacterFinal.Run`（另一会话 UGC 批处理）。
   - 红线：不杀别人进程、不删他人 Temp/TuanjieLockfile，按外部阻塞记录、排队等锁。

## 1. 硬规则（全程不可破）

1. **闭环判据**：任一阶段必须 batchmode `SiliconBatchTest.Run` 3/3 PASS + 版权闸 PASS；静态/结构不算闭环。
2. **失败归零**：任一 FAIL 从头重跑 3 轮；真代码失败停下写原因交修复，不盲改。
3. **完成一个立刻开下一个**：不等待、不中途请示（CEO 最高规则）。
4. **排队不杀进程**：外部占用工程 → `queued-closure.ps1` 每 10s 查锁，释放后自动跑；不杀进程不删锁。
5. **不删用户资产**：发布排除=移动到 `D:\FluxGroup-store\reference-assets\silicon-earth\`，可恢复。
6. **版权红线**：商业资产 EULA 使用、不复制源码进自研库；POLYGON 不进交付链；AIGC 显式标识依法添加。

## 2. 时间块与任务判据

| 时段 | 任务 | 完成判据 |
|---|---|---|
| 01:17–01:30 | 写计划 + 建队列（本文件 + job 1–5） | 文件落盘、依赖建立 |
| 01:30–02:30 | J1 发布资产排除 | GUID 引用扫描零引用 → 移出 3 目录 → `build_release_filter.py --release` = PASS |
| 02:30–03:30 | J2 GUI Play 视觉截图探针 | `SiliconVisualCapture.cs` + 回执结构 + 至少 1 次真实截图（锁释放后） |
| 03:30–04:30 | J3 性能实测采样框架 | 采样脚本 + `STEAM-STORE-CONFIG.md` 实测表模板 + 回执结构 |
| 04:30–06:00 | J4 全链总闭环复验 | batchmode 3/3 + 版权闸 PASS + 发布闸 PASS 三绿 |
| 06:00–07:00 | 补漏/修复轮（按 J4 回执） | 所有 FAIL 归零重跑至 PASS |
| 07:00–08:00 | J5 汇总报告 + 白天眼判清单 | `OVERNIGHT-20261209-summary.md` 落盘 |

## 3. 依赖

- J4 阻塞于 J1/J2/J3（发布闸与截图/性能框架先就位）。
- J5 阻塞于 J4（总闭环结果出来才汇总）。
- J2/J3 的"真实截图/实测"步骤若工程锁未释放，先落框架，待 J4 排队窗口一并执行。

## 4. 边界

- 不修改非本线文件（MV/social/evidence/quant 等）。
- GUI Play 视觉与真 FPS/1% low 属"需人眼 + 运行场景"，机器只产出截图与采样数据，最终审美/帧率结论留 CEO 白天眼判，不冒充。
- 外部会话占用工程期间的 batchmode 失败一律记外部阻塞，不算代码 FAIL。

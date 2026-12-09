# 外部阻塞记录（2026-12-09）

## 现象
描边统一修复（Building/Character Outline pass 补 include SiliconToonCore.hlsl）后，batchmode 闭环连续 4 次失败，全部是：
`Fatal Error! It looks like another Tuanjie instance is running with this project open.`
退出码 1073741845。

## 实证根因（非代码问题）
另一个会话连续启动 UGC 批处理占用同一工程：
- PID 51504: `PolygonCatalogueBuilder.RunBatch` → ugc-catalog-build.log（已退出）
- PID 42856: `ugc-rebuild-compile3.log -quit`（已退出）
- PID 12228: `PolygonCatalogueBuilder.RunBatch` → ugc-catalog-build2.log（仍在运行，本记录时点）

锁文件 `Temp/TuanjieLockfile` mtime=2026-12-09 00:22:44，size=0。

## 纪律
1. 红线：不杀其他会话/用户的进程，不删他人锁文件。
2. 因此本轮 batchmode 闭环未能完成，不是代码 FAIL，是外部阻塞。
3. 代码已修（shader include 缺失是真 bug，被调用 helper 未定义），Roslyn/静态检查可过。
4. 待 UGC 批处理全部结束后重跑 `SiliconBatchTest.Run` 3 轮；若全绿才写 CLOSED 回执。

## 已完成的静态验证
- Building/Character Outline pass 补 `#include "Includes/SiliconToonCore.hlsl"`；此前 helper `SiliconToonOutlineExpand` 未定义导致 shaderErrors=2（真实 ShaderUtil 报错，已修）。
- 修复前一轮 shaderErrors=2 已实证；修复后因外部锁未能真验。

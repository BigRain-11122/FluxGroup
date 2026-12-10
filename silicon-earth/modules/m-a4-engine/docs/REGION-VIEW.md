# 首街 · 区域视图可见（v1）

> 交付项：ROADMAP 首街交接第 1 条「区域可见」。客户端只读世界，不写世界。
> 状态：包已构建并自检通过；**画面像素需人工双击确认**（见第五节）。

## 一 做了什么

1. 构建时调用 `m-f2-service` 的区域导出（`src/region_view.py`），拿到带一致性校验的 JSON。
2. 导出失败、schema 不符、地区数不是 9、日期非法 → **构建失败**，不产出半成品包。
3. 运行时读取 `<exe 目录>/region-view.json`，校验 `schema_version=1`、9 个区域、编号唯一、名称/状态非空、积极度 0–100。
4. 屏上显示：`第 N 天 · 序列 S · 9 块地` + 每区 `编号 名称 状态 积极度 事件数`。
5. 坏数据/版本不符：屏上红字提示，自检模式退出码 1。

## 二 文件

| 文件 | 作用 |
|---|---|
| `project/Assets/Scripts/RegionView.cs` | 运行时读取、校验、OnGUI 显示；`-selfcheck` 无头自检 |
| `project/Assets/Editor/FirstStreetBuild.cs` | 构建前导出并校验快照；场景加 Region View；构建后把快照放到 exe 同级 |
| `project/Assets/Scenes/FirstStreet.unity` | 由构建脚本重建（含 Region View 对象） |
| `subsidiaries/cph4/docs/verify_region_view.py` | 一条命令验收（含坏 schema 负控） |

## 三 复跑

```powershell
# 构建（团结 2022.3.62t17）
& "C:\Program Files\Tuanjie\Hub\Editor\2022.3.62t19\Editor\Tuanjie.exe" `
  -batchmode -nographics -quit `
  -projectPath "engine" `
  -buildTarget Win64 -executeMethod FirstStreetBuild.BuildWindows -logFile "$env:TEMP\se-build.log"
# （在 silicon-earth 目录下运行；工程自 D17 起独立为 engine/，路径相对，搬家不坏）

# 验收
python modules/m-a4-engine/subsidiaries/cph4/docs/verify_region_view.py
```

## 四 实测证据（2026-12-03 14:48–14:52）

| 项 | 结果 |
|---|---|
| 构建 | `rc=0`，`Build Finished, Result: Success`，`First Street Windows build` |
| 正控自检 | `rc=0`，`SELFCHECK OK schema=1 day=685 seq=686 regions=9 first=R01:growing` |
| 负控·版本不符 | `rc=1`，`快照版本不符：需要 1，实际 2（…region-view.json）` |
| 负控·坏 JSON | `rc=1`，`区域快照无法解析：JSON parse error: Invalid value.` |
| 验收命令 | `REGION-VIEW OK day=685 regions=9` |

## 五 没验证的（不许当已完成）

1. **实际像素**：自检证明数据被正确读取与校验，画面由 OnGUI 绘制；未自动开窗截图（静默纪律），需双击 `Build/Windows/SiliconEarth.exe` 人工确认。
2. 编辑器内 Play 模式未跑（只验了打包后的玩家）。
3. 任务板登记未做：本条属模块推进，按 START-HERE 首街集成应由总控登记任务与验收；验收命令已备好可直接挂。

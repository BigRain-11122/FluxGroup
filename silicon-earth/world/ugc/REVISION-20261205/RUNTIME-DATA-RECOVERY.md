# L2 权威世界运行时数据恢复报告（2026-12-06）

## 结论

**FOUND**：在 `K:\Fluxgroup\FluxGroup\.git` 的 unreachable git 对象中找到真实硅基世界运行时快照 **day 573**（不是文档所述的 day 685）。已按原始字节恢复到规范路径，并成功重建结算与区域视图。

**ABSENT**：day 685 的 `events.jsonl`、`state.json`、`people.json`、`memory.json`、`bonds.json` 均未找到；不得把 day573 冒充 day685。

## 证据

- Tree：`91e5bf2ee08d4e49c8ab2c83549852866a48ca4f`
- `time.json` → blob `f65edfcaf03a045c9b5b6a0ad478be1e252c3863`，46B，内容 `{"version":"1.0","day":573,"seq":573}`
- `events.jsonl` → blob `03a6e6a6b14b3a5b806a55a1d130181d93adbf3d`，204,557B，**573 行**，E0001–E0573，末行 day=573，R01–R09、P0801/P12325 等真实人物，help/teach/weather/repair 事件，带 witnesses/causes/weights。
- 读取：`git -C K:/Fluxgroup/FluxGroup cat-file blob <sha>`
- 全量扫描 106,168 个 tree：含 `time.json`+`events.jsonl` 的仅上述 1 个；另 203 个 `events.jsonl`+`state.json` 抽样证实是 subsidiaries/cph4/fleet/rt/control 调度日志，非世界数据；含 `people.json`+`memory.json`/`bonds.json` 的 tree = 0。
- Git 可达历史（`git log --all --full-history`）、stash、reflog、D:/E: 全盘精确文件名扫描均无目标文件；`subsidiaries/media/logs/converge-backup-*` 只含 cph4 fleet 文件。

## 已执行恢复（原始字节，不手写）

1. `mkdir silicon-earth/modules/m-w2-clock/data`
2. 从 blob 原字节写回 `time.json` / `events.jsonl`（第一次用 PowerShell 管道丢失换行，已用 Python 原始字节重写修正；最终 204,557B / 573 行）
3. `python modules/m-w3-settle/settle.py` → **rc=0**，`第 573 天 · 结算 9 块区域`，`state.json` 1,272B，day=573，9 区
4. `python modules/m-f2-service/src/region_view.py` → **rc=0**，输出 `{"schema_version":1,"day":573,"seq":573,"regions":[9 项]}`

结算读数（day573）：协议洲 94/growing、产能洲 97/growing、法规洲 89/growing、能量洲 91/growing、资本洲 77/growing、新洲 100/growing、裂谷 31/dispersing、封锁区 46/waiting、边境 60/repairing。

## 未完成 / 边界

- 未找到 day685 事件流；一次全 blob 扫描因 5 分钟无输出被工具取消（进程已退出，未污染仓库）。**"没找到"不等于"不存在"，但当前无证据可恢复 day685。**
- `people.json` / `memory.json` / `bonds.json` 仍缺；`m-p1-resident/cli.py merge` 未跑（其输入 `regions/R01..R09.json`、`people.seed27.json`、`seed.json`、`origin-map.json` 在位，但 D22 要求恢复后按原序重建，不应在无 day685 数据时推进到"当前世界"）。
- day573 是**真实历史快照**，可作为世界历史证据与重建起点，但不得对外宣称是第 685 天的权威世界。
- 下一步：定位该 blob 所属 commit/原路径（需 Python 遍历 commit→tree 映射，避免 `git log --find-object` 超时）；若确认是 silicon-earth 历史目录，则在 `DECISIONS.md` 落 D25 并在看板更新 R5 状态。

## 命令复算

```bash
git -C K:/Fluxgroup/FluxGroup cat-file blob f65edfcaf03a045c9b5b6a0ad478be1e252c3863
git -C K:/Fluxgroup/FluxGroup cat-file blob 03a6e6a6b14b3a5b806a55a1d130181d93adbf3d | Measure-Object -Line
cd K:/Fluxgroup/FluxGroup/silicon-earth
python modules/m-w3-settle/settle.py
python modules/m-f2-service/src/region_view.py
```

# 自媒体 / FLUX Media（media + cangku · BigStream）

> 架构：`subsidiaries/cph4/fleet/ARCHITECTURE-v1.json`（本子公司 L0~L6 层与写集；机检 `subsidiaries/cph4/tools/fleet/arch_check.py`；人读 `subsidiaries/cph4/fleet/ARCHITECTURE-v1.md`）

> 归属：LINES-v1 **L4-content**。**主体不进 git**（`.gitignore` 里有 `subsidiaries/media/`）：
> 交付件按 CEO 2026-10-08 裁决走**绝对路径交接**，仓库只跟踪少量清单/回执。

## 规则

1. 单件 >20MB 一律只留本机；GitHub 单文件上限 100MB，推了也会失败。
2. 交付给 CEO 时在正文给完整本地路径（可点击 `file:///` + 纯路径各一行）。
3. 媒体产物不是"没做完"的借口：仓库里没有 ≠ 没产出，产物看磁盘与回执。

## 主要子目录

| 目录 | 内容 |
|---|---|
| `mv-album-001-jay/` | 《石刻之约》MV 正典产物（KF/clips/release） |
| `mv0001-handover/` | MV 交付与交接件 |
| `StylizedTerrain/` | 卡通地表 PBR 资产（BaseColor/Normal/AO/Roughness + `_DELIVERY.md`） |
| `silicon-earth/` | 硅基世界本地渲染件 |
| `drama-*/` `drama-out/` | 短剧/漫剧过程件与成片（本地） |


## 槽位对照（SUBSIDIARY-DIRS-v1）

| 槽位 | 路径 |
|---|---|
| work | 各产线目录（mv-album-001-jay/、StylizedTerrain/、silicon-earth/ 等） |
| out | 本目录即 out：交付件本地留存，按绝对路径交接 |
| docs | releases/（清单）+ 本 README |

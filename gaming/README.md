# 游戏 / FLUX Gaming（gaming · BigGame）

> 架构：`cph4/fleet/ARCHITECTURE-v1.json`（本子公司 L0~L6 层与写集；机检 `Tools/fleet/arch_check.py`；人读 `cph4/fleet/ARCHITECTURE-v1.md`）

> 归属：LINES-v1 **L6-game**（子公司条线）。机检：`python Tools/fleet/subsidiary_dirs.py --check`

## 目录

| 路径 | 是什么 | git |
|---|---|---|
| `MiniGame/` | 主项目：吸嘟嘟车机（`09_吸嘟嘟_GimmeAll_CAR/GimmeAll`） | **独立仓**（MiniGame.git），主仓只登记 |
| `pixel-bastion-live/` | 独立设计项目（像素堡垒·直播弹幕对战），保留设计原样 | 主仓跟踪 5 份文档 |

## 规则

1. 本目录**不放构建产物**：`Build/`、`Library/`、`obj/` 一律本地（gitignored）。
2. `MiniGame` 里一分支一推送者；改动走它自己的仓流程，不在主仓代提交。
3. 设计文档合入 `pixel-bastion-live/` 或在 `MiniGame/docs/` 落，不要散在 `gaming/` 根。
4. 两侧共享的 2D 动作/特效管线走 CPH4 实验室的 SOP（`cph4/LAB-CHARTER.md` §一.4）。

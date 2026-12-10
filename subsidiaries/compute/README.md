# 算力（BigCompute）

本目录是集团「算力」条线的归口面。正典（一读就懂、可机器校验）在 [CANON.md](CANON.md)。

- 代码与数据在本目录下的独立仓 `BigCompute/`（远端 `BigRain-11122/BigCompute`，主仓只登记、不跟踪）。
- 本仓状态（2026-12-10）：云端最后推送 11-17，唯一写者 bm-d 未装机未入网 → 该线实质暂停，裁定 **NO-GO**。
- 恢复条件：bm-d 装机并登记进 `MACHINES-v1.json`（`available=true`），或改派写者。
- 闸：`subsidiaries/cph4/tools/fleet/git_gov_check.py --check` 会核它的 origin/分支/分叉。

> 不在此目录放模型权重与数据集（体积红线：>95MB 禁入 git；大件走本地 `D:\FluxGroup-store`）。

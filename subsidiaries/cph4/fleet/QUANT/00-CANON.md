# QUANT 正典 v1 — 金融线（BigMoney）本机接管

> 立：2026-12-04（CEO 令「金融公司的也给我接管，游戏公司相关的都删了」）
> 本文件是**本机视角**的金融线入口：讲清这台机器在金融线里做什么、正典在哪、怎么验。
> **不重复造正典**：BigMoney 自己的正典在 `subsidiaries/quant/bigmoney/`，本文件只做指针 + 本机职责。

---

## 一、本机在金融线的位置

| 项 | 值 |
|---|---|
| 公司 | BigMoney / FLUX 量化（金融线） |
| 本机 | 传家宝 / bm-c（执行节点，不是主控） |
| 仓库 | `K:\Fluxgroup\FluxGroup\subsidiaries\quant\bigmoney`（**独立 git 仓**，不是 FluxGroup 的子目录提交） |
| 数据 | `subsidiaries/quant/bigmoney/data`（5.3GB / 6 万文件）+ `K:\Fluxgroup\data\BigMoney-data`（bars 1.17GB） |
| 分工 | **GPU = 自媒体（MV）；CPU = 金融（回测/采集/发布）**，互不抢 |

## 二、两条线的边界（2026-12-04 定）

| 线 | 归属 | 本机资源 | 正典 |
|---|---|---|---|
| 自媒体 | 《石刻之约》 | GPU 16GB / ComfyUI 8188 | `subsidiaries/cph4/fleet/STONE/` |
| 金融 | BigMoney | CPU（6 进程预算）+ 夜间 | 本文件 + `subsidiaries/quant/bigmoney/` |

**已退役**：游戏线（2026-12-03 删 14.1GB 仓；2026-12-04 再清 69 项残留文档/资产库）。本机不再有游戏任务、游戏资产、游戏技能。

## 三、正典指针（读这些，不要读二手）

| 用途 | 正身 |
|---|---|
| 量化总记忆 / 判例 | `subsidiaries/quant/bigmoney/CODELY.md`（85 行，热层） |
| 作战计划 | `subsidiaries/quant/bigmoney/PLAN.md` |
| 机队治理（SLA/令牌/生命周期） | `subsidiaries/quant/bigmoney/fleet/FLEET-OPS.md` |
| 机队协议 | `subsidiaries/quant/bigmoney/fleet/README.md` |
| 方法论资产（E 卡） | `subsidiaries/quant/bigmoney/knowledge/METHODOLOGY_ASSETS.md` |
| 本机轮报告 | `subsidiaries/quant/bigmoney/fleet/round_reports-bm-c.md` |
| 本机心跳/状态 | `subsidiaries/quant/bigmoney/fleet/state-bm-c.json`、`fleet/machines/bm-c.json` |
| 结果面 | `subsidiaries/quant/bigmoney/results/*.json`（带 sha256 / cutoff） |

## 四、运行载体（本机任务，实测 2026-12-04 23:4x）

### 在岗（Ready / 自动触发）

| 任务 | 命令 | 作用 |
|---|---|---|
| `Bigmoney-IterationLoop` | InvisibleRunner → iteration_loop.ps1 | 轮循环 S0–S7（每 5 分钟节拍） |
| `Bigmoney-LoopWatchdog` | InvisibleRunner → 看门狗 | 槽死自愈 |
| `Bigmoney-CpuFill` | `cpu_fill_agent.py --budget 290 --procs 6` | CPU 填满（预算 290s / 6 进程） |
| `Bigmoney-LineArbiter` | `line_arbiter.py` | 线仲裁（谁在跑哪条线） |
| `Bigmoney-ArbiterAudit` | `line_arbiter.py --audit` | 每日审计 |
| `Bigmoney-IntradayMarks` | `update_intraday_marks.py` | 盘中标记（周触发） |
| `Bigmoney-StrategyBench` | `bench_hub.py --parallel 3` | 策略基准台 |
| `Bigmoney-BlockBoard` | `block_board.py --fix-safe` | 看板修复 |
| `Bigmoney-AHRefresh2` | 日触发 | A/H 数据刷新 |

### 停用（有历史原因，**不要随手恢复**）

| 任务 | 原因 |
|---|---|
| `Bigmoney-SaturationEngine` | PT1M 会双起引擎；引擎进程由 CpuFill/IdleGuard 兜底 |
| `Bigmoney-ResidentDispatcher` | 与单执行器纪律冲突（11-06 判例） |
| `Bigmoney-PoolWorker` / `Bigmoney-Autofill` | 池工作已由 CpuFill 覆盖 |
| `Bigmoney-MoneyflowPull` | 资金流采集暂停（数据面已够） |
| `Bigmoney-AtlasArmsReburn-bm-c` | 一次性重烧，已完 |

## 五、轮循环（S0–S7，来自 FLEET-OPS）

1. **S0**：`fleet/machine.json` 身份、孤儿面探针（`orphan_face_probe`）、仓写竞争检查。
2. **S0.5**：`orders_ack_scan`（用户令回执）、inbox 清理。
3. **S1–S5**：按 PLAN 的本轮任务（数据面/研究/回测/修复）。
4. **S6**：链上各腿（`subsidiaries/cph4/tools/s6_chain_bmc.py`，当前 43 腿；按批跑）。
5. **S7**：state `round_no` +1（字节补丁）、心跳 7 键、轮报告。
6. **收尾**：`git pull --rebase` → commit → push（撞拒重拉；禁 rebase 主仓共享树）。

## 六、交付与验收（金融线的硬闸）

| 闸 | 判据 |
|---|---|
| 结果面带出处 | 每个 `results/*.json` 带 `generated` / `cutoff` / 输入 sha256 |
| 新鲜度 | 面板 cutoff vs 采集器自报预期（STALE/MISSING/UNMEASURABLE 四态，禁"幂等即完成"） |
| 冒烟 | `smoke_test.py` 全绿；"面在动"记 UNVERIFIED 不记 FAIL |
| 轮报告 | 每轮 `round_reports-bm-c.md` 追加；CEO 三行（当前活/最近实物/下个里程碑） |
| 真金/实盘 | **CEO 物理件**，AI 不代下单、不代报备 |
| 禁止 | 装饰性产出；没数字的"完成"；用盘中打印冒充收盘 |

## 七、当前状态（2026-12-04 23:4x 实测）

| 项 | 值 |
|---|---|
| 最新提交 | `8ba81d1c32` round 2478 tail-2 |
| 最新产出 | `results/watermark_red.json` 23:42；`quant_block_board.json` 23:21 |
| 轮循环 | 在跑（IterationLoop 23:40 rc=0） |
| 数据面 | `data` 5.27GB / 60108 文件；`BigMoney-data/bars` 10444 文件 / 1.17GB |
| 研究/方法 | `research` 55.5MB、`docs` 25.2MB、`knowledge` 11 件 E 卡 |

## 八、接管后的第一件事（待办）

1. 读 `fleet/round_reports-bm-c.md` 尾部，接管上一轮未闭环项（当前记录：S6 链 10/43 腿、冒烟未全量、inputs_digest 同族未补）。
2. 核对 `fleet/state-bm-c.json` 的 `round_no` 与实际轮报告是否对齐。
3. 保持「GPU 让 MV、CPU 给金融」；两边任务同时跑时，量化预算 `--budget 290 --procs 6` 不抢 GPU。

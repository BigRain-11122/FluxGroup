# 本地美术产线章程 v1（AI 游戏工作室·美术工位）

> 2026-12-07 用户令「人工不干预的本地美术产线，24小时连续推进生产，AI游戏工作室搭建起来」。
> 本件=单机自治产线的正身。运行时 `subsidiaries/cph4/tools/fleet/art_line.py`，看门狗 `art_line_watchdog.py`。
> 设计原则：**质量门内建、不过门不入库、人工零干预**；不改主控共享 fleet 代码（station/lane 体系），单机自治。

## 一、为什么不接主控工位体系
调研（`subsidiaries/cph4/fleet/stations/` + `agent.py/lane_agent.py/fleet_lane.py`）确认主控工位是**跨机生态**：要 git pull origin/main、NATS 心跳、KV 回报、每机唯一 agent.py、改 STATION_IDS/LANES 共享代码。
用户要的是**本机 7×24 美术自转**，接主控会引入跨机依赖和共享代码改动风险。故采用单机自治（同 comfy_guard 范式），只复用：让路旗标、任务注册正门、隐藏链、显存闸、单实例锁语义。

## 二、闭环（每 30s 一跳）
1. **让路**：`machine-state.flag` 含 paused → STAND-DOWN 零动作（CEO 用机最高优先）。
2. **领活**：`art-line/queue.jsonl` 里 queued/retry 按 priority 取最高；队列空则 idle-empty。
3. **等卡空**：ComfyUI running+pending>0 则 COMFY-BUSY 不动（不抢卡，与 MV 产线共存）。
4. **出图**：CEIL2 配方（六专家 prompt + W1 两阶段 4步→4x-UltraSharp→12步精修，2048²），无 Clio（Clio Impasto 0.6 判负见 EVALUATION-QUAL-IMPASTO）。
5. **质量门**（正负控标定，见 art_line.py quality_check）：
   - 尺寸 2048² / dark_ratio<0.15 / mean_sat∈[12,42] / 抽样色数>8000 / 底部std<55(纯底) / 中心边缘密度>1.5
   - 标定：CEIL2 好图 PASS(sat33)、QUAL-IMPASTO 负例 FAIL(sat55) — `--self-test` PASS
6. **不过门**：换参数重试（variant 1=shift2.5, variant 2=DetailDaemon加强），最多3次，仍不过标 rejected。
7. **过门入库**：图 → `silicon-earth/world/ugc/subsidiaries/media/silicon-art/art-line-out/`，参数/评分/路径写 manifest.jsonl，事件写 events.jsonl。
8. **自动下一个**：回到 2，24 小时不停。

## 三、无人值守保障
- **常驻进程**：`pythonw art_line.py --loop`（隐藏、无控制台），PID 锁 `.codely-cli/tmp/art-line.lock` 防双实例。
- **看门狗**：计划任务 `FluxGroup-ArtLineWatchdog` every:5m，进程死了隐藏拉起，pause 时零动作。（S4U 因未提权降级 InteractiveToken，已记 task-s4u-backlog；隐藏链 wscript //B 保证零闪窗。）
- **让路**：产线和看门狗都读 machine-state.flag，paused 全停。
- **崩溃/重启**：计划任务 5 分钟内自愈；队列/状态在 jsonl 里持久化，不丢活。

## 四、产物口径
所有产物 = **G-DESIGN 概念候选**，不是 G-ART/资产。质量门是机械代理（不是真 VLM——本机三端点全不可达，Florence2 无权重），只保证不出现明显退化（近黑/过饱和/地面回归/空主体）。真正的"高级感"由已验证配方固化保证，不靠每次 AI 打分。

## 五、入活
```
python subsidiaries/cph4/tools/fleet/art_line.py --enqueue --kind repair|kiosk|energy|shelter --seed N --priority P
```
kind 池在 art_line.py KINDS，扩新单体加一行即可。

## 六、状态查询
```
python subsidiaries/cph4/tools/fleet/art_line.py --status        # 队列/状态
Get-Content subsidiaries/media/logs/art-line.log -Tail      # 运行日志
Get-Content subsidiaries/cph4/fleet/state/art-line/events.jsonl -Tail   # 事件流
```

## 七、验收
- `art_line.py --self-test` PASS（好图收、负例拒）
- 常驻进程存活 + 看门狗任务 Ready
- 队列按优先级自转、日志无ERR
- 过门图入 manifest 且质量门 verdict 全绿

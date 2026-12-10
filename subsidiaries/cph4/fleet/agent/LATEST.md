========================================================================
统筹智能体  2026-11-28T22:54:34   判定：OK
========================================================================

[1] 观察
  主线：ready rc=0 / 可领 4 ['T01', 'T02', 'T03', 'T11'] / 卡 ['T12']
  世界：第 685 天；原型线 在跑
  工作树：无人认领 0 / 15 分钟内被改 0
  产出超期：soft-copyright

[2] 判断
  [info ] 主线可领 4 件，下一件=T01
  [info ] 本克隆缺工位分片（queue-receipts/rt/out/lanes）→ 不是工位执行面，不代造卡

[3] 分发（下一步）
  1. 领 T01（P0）：坏数据负控 5 例全部拦住  （主线执行席）
     理由：可领且无未完成前置；按 D-20261128-01 串行顺序（T01→T02→T03→T11）
     命令：cd silicon-earth; python tools/world_ops.py claim T01 agent-<名字>
     验收：python tools/sim_test.py --only T3

[4] 送委员会
  无新增（已开件不重复；关闭后 7 天内不重开）
  队列文件：D:\FluxGroup\subsidiaries\cph4\council\QUEUE.jsonl

[5] 边界
  · 只读主线；不 claim、不 commit、不改 TASKS/modules
  · 委员会队列仅 OPEN；关闭需 --close

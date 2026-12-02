# 推进路线（自动循环读这张表）

> 每行是一个可自动执行的步骤：`run` 干活，`verify` 判成败。
> 谁说下一步做什么？这张表。`tools/autoloop.py` 从上往下取第一个 `todo`。
> 一次只做一件；verify 不过就停，标 blocked，不硬闯。

| id | 标题 | run | verify | status |
|---|---|---|---|---|
| S1 | 户籍按区拆分，大文件出仓 | `python modules/m-p1-resident/cli.py split` | `python tools/world_ops.py validate` | done |
| S2 | 世界推进一天并刷新派生与总览 | `python tools/advance.py 1` | `python tools/world_ops.py validate` | done |
| S3 | 推进 200 天，让更多居民进入历史 | `python tools/advance.py 200` | `python tools/world_ops.py validate` | done |
| S4 | 日报按势力叙事并落盘 | python tools/daily.py | python modules/m-b1-output/check.py | done |
| S5 | 覆盖率提升到30% | python modules/m-p1-resident/cli.py grow --target 30 | python modules/m-p1-resident/cli.py coverage --min 30 | done |

说明：
- S4 需要写代码，留给交互会话或授权代理，自动循环不擅自改逻辑。
- S5 的上游是 `modules/m-p1-resident/cli.py grow` 与 `coverage`；没有脚本就是 blocked，不是失败。
| S6 | 生成可搜索的人物页 | python modules/m-v3-interact/build_people.py | python modules/m-v3-interact/check_people.py | done |
| S7 | 每日一轮：推进+日报+人物页 | python tools/daily_cycle.py | python tools/world_ops.py validate | done |
| S112723270 | 推进 50 天并刷新派生 | `python tools/advance.py 10` | `python tools/world_ops.py validate` | done |
| S112723271 | 刷新人物页 | `python modules/m-v3-interact/build_people.py` | `python modules/m-v3-interact/check_people.py` | done |
| S112723272 | 刷新地球页 | `python modules/m-v1-globe/build.py` | `python modules/m-v1-globe/check.py` | todo |
| S112723290 | 推进 50 天并刷新派生 | `python tools/advance.py 10` | `python tools/world_ops.py validate` | todo |
| S112723291 | 刷新人物页 | `python modules/m-v3-interact/build_people.py` | `python modules/m-v3-interact/check_people.py` | todo |
| S112723292 | 刷新地球页 | `python modules/m-v1-globe/build.py` | `python modules/m-v1-globe/check.py` | todo |

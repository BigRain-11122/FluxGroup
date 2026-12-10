# 方案规格：MV 第7曲四闸复核并出母版

- 线：bigstream-mv｜类型：mv｜生成：2026-11-05T17:25:56
- 产出目录：`subsidiaries/cph4/fleet/conversions/20261105/MV-第7曲四闸复核并出母版`

## 一、目标（一句话，可判）
MV 第7曲四闸复核并出母版

## 二、验收判据（机器可判，不靠感觉）
1. 每一步都有交付物路径且在本仓内；
2. 每一步 ≤10 分钟（超了就再拆，不许出现"一周的卡"）；
3. 第一步产物在转化当分钟就存在且非空；
4. 卡序列全部进备队列，主控 45 秒内可接走。

## 三、步骤（颗粒度：每步一件可验物）
| # | 阶段 | 做什么 | 交付物 | 分钟 |
|---|---|---|---|---|
| 1 | 01-取证 | 确认输入在盘、算出基线（多少件、指纹、缺口） | `subsidiaries/cph4/fleet/conversions/20261105/MV-第7曲四闸复核并出母版/step1-取证.json` | 3 |
| 2 | 02-加工 | 对输入做本方案的核心加工（工具由 --tool 指定，没有就先落 0 号规格） | `subsidiaries/cph4/fleet/conversions/20261105/MV-第7曲四闸复核并出母版/step2-加工.json` | 8 |
| 3 | 03-验收 | 用机器可判的判据过一遍，产出 PASS/FAIL 清单 | `subsidiaries/cph4/fleet/conversions/20261105/MV-第7曲四闸复核并出母版/step3-验收.json` | 4 |
| 4 | 04-交付 | 把可交付件落到对外路径，写回执 | `subsidiaries/cph4/fleet/conversions/20261105/MV-第7曲四闸复核并出母版/step4-交付.json` | 4 |

## 四、命令
1. **01-取证**（≤3 分钟）
   ```
   python3 subsidiaries/cph4/tools/fleet/plan_convert.py --probe subsidiaries/cph4/fleet/conversions/20261105/MV-第7曲四闸复核并出母版 media
   ```
2. **02-加工**（≤8 分钟）
   ```
   python3 subsidiaries/cph4/tools/fleet/plan_convert.py --probe {conv} {inputs}
   ```
3. **03-验收**（≤4 分钟）
   ```
   python3 subsidiaries/cph4/tools/fleet/verify_done.py --hours 24
   ```
4. **04-交付**（≤4 分钟）
   ```
   python3 subsidiaries/cph4/tools/fleet/ship_ledger.py --dry
   ```

## 五、风险与前置
- 输入在盘检查：media（缺料则第 1 步以 BLOCKED 落盘并具名缺什么，不造假产物）
- 加工工具未指定时，第 2 步先产出"可执行骨架 + 输入/输出契约"，不许空跑
- 本规格不改变任何既有阈值；阈值仍只认 AUTONOMY-CONFIG.json

## 六、下一分钟能看到什么
`subsidiaries/cph4/fleet/conversions/20261105/MV-第7曲四闸复核并出母版/step1-取证.json`：输入在不在盘、各多少件、指纹。

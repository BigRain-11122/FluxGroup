# 终版审查（云 + 本地 + 正典三面）v1 · 2026-12-09

> 目的：定版前最后一次对齐。每一行都可复算；裁定分 GO / GO-WITH-DEBT / NO-GO。
> 本件只出裁定与最小动作，不替代 `REVIEW-20261209-SILICON-EARTH.md`（那是问题清单）。

---

## 一、云端 ↔ 本地 对齐（实测）

| # | 仓 | 云端体积 | 默认分支 | 最后推 | 本地 ↔ 远端 | 脏件 | 裁定 |
|---|---|---|---|---|---|---|---|
| 1 | FluxGroup（主仓） | 450 MB | main | 12-10 | **0/0** | 0 | GO |
| 2 | BigCompute | 113 MB | main | 11-17 | **0/0** | 0 | GO-WITH-DEBT（11-17 后再无推进） |
| 3 | BigDomain | 89 MB | main | 11-29 | **0/0** | 0 | GO |
| 4 | Biglife | 250 MB | main | 12-10 | **0/0** | 29 | GO-WITH-DEBT（29 件在飞） |
| 5 | BigMoney | 1.11 GB | main | 12-10 | **0/0** | 0 | GO-WITH-DEBT（写者 PAUSED） |
| 6 | BigGame | 1.52 GB | main | 12-10 | **0/0**（本次补推 4 提交） | 248 | GO-WITH-DEBT（248 件在飞） |
| — | SILICONVERSE | 350 MB | main | 12-08 | 已归档 | — | 归档，不参评 |

云端共 7 仓（6 在役 + 1 归档），本地 6 仓全部 `0/0`。本轮补推：BigGame `fab076b6..84214fcc`（PV 四笔）。

---

## 二、十道闸回执（主仓，2026-12-09 实跑）

| 闸 | 结果 |
|---|---|
| module_map --check | PASS（19 模块分层） |
| slices --check | PASS（片间无重叠/越界/漏覆盖） |
| plan_check --check | PASS（写集互斥 / 在飞 ≤4 / 同机单飞） |
| world_health --check | PASS |
| arch_check --check | PASS |
| doc_map --check | PASS |
| subsidiary_dirs --check | PASS |
| canon_check --check | PASS（19 模块正典不漂移） |
| gen_module_canon --check | PASS（生成件最新） |
| git_gov_check --check | PASS（仓拓扑/忽略/分叉/根白名单） |

---

## 三、逐线裁定（7 条）

| 线 | 裁定 | 依据 | 终版前必做 |
|---|---|---|---|
| **硅基宇宙**（silicon-earth） | **NO-GO** | P0 四条：①engine 无独立仓却有三份文档说它是（1975 件在主仓）；②Cozy 编译期硬依赖在 gitignore 区；③191 个 tracked 材质 + 2 个场景引用被忽略资产；④UGC 契约到引擎无产线（`StreamingAssets` 零包，`world/ugc` 1498 件素材） | ①engine 定性；②vendor 最小可编译集入库；③tracked 场景/材质换自研或入库引用资产；④UGC 产线 + 回执；⑤开一次编辑器验 Reimport All 零红 |
| **CPH4 实验室**（cph4） | **GO-WITH-DEBT** | 十闸全绿、正典齐（19+7）、法条与机检一一对应；债：`engine_guard` 未接电、writers 无机检、pre-commit 缺 Python 时 fail-open | 接 engine_guard 为第八闸；pre-commit 缺 python 改 `exit 1` |
| **金融**（quant） | **GO-WITH-DEBT** | 仓 0/0、数据面在仓外；债：唯一写者 bm-b 处于 PAUSED-BY-CEO → 该仓当前**无人可推** | CEO 放行或改派写者；补 `BACKTEST-CANON.md` |
| **自媒体**（media） | **GO-WITH-DEBT** | 本轮已修复「整条线 0 件入库」，cangku 五件恢复跟踪 | 补 `_External` 同类的「素材来源与授权」台账；拍一次端到端回执 |
| **游戏**（gaming） | **GO-WITH-DEBT** | BigGame 已推齐 0/0；工程 13.9 GB 在本地、远端 1.52 GB | 248 件在飞件按模块归口（提交或回滚）；补工程内 `docs/CANON.md` |
| **算力**（compute） | **NO-GO** | 唯一写者 bm-d 未装机、未入网；该线实质暂停（云端最后推 11-17） | 装机并登记，或明确归档 |
| **领域**（domain） | **GO-WITH-DEBT** | 仓 0/0；缺 README（正典已补） | 补 README；把「现实锚点 → world」写成契约 |

---

## 四、终版前最小动作清单（按依赖排序）

1. **给 engine 定性**（线 A 的一切都压在它上面）：独立仓 or 主仓子目录，写进 `silicon-earth/CANON.md` 与 `GIT-GOVERNANCE-v1.json`。
2. **vendor 最小可编译集入库**：Cozy Runtime（133 .cs）+ POLYGON 进构建子集；其余大件继续留本地。
3. **tracked 场景/材质去外部依赖**：`Hero_Toon.prefab`、`UgcStreetProof.unity`、`SiliconEarth_Main.unity`、191 个 `.mat`。
4. **UGC 产线**：`world/ugc` → AssetBundle → `StreamingAssets/ugc/<id>/<version>/` + 回执；无 rc=0 不许进包。
5. **开一次编辑器验收**：Reimport All → Console 零红 + 逐场景 MissingScript 计数回执（这是 P0 真假的唯一判据）。
6. **pre-commit fail-closed**：缺 python 时 `exit 1`；并把 `engine_guard.py` 接成第八闸。
7. **机器可用性单真源**：`MACHINES-v1.json` 定唯一真源，`PLAN.json` 引用；`available=false` 的机器不许派卡。
8. **两条线的工作区归零**：BigLife 29 件、BigGame 248 件按模块归口。

---

## 五、结论

- **可以定版的**：仓库结构（两线）、正典体系（19+7+索引）、十道闸、云端六仓对齐。
- **不能定版的**：硅基宇宙的引擎/资产/UGC 产线三条 P0，以及算力线（机器未装机）。
- 建议：先定「结构与治理」为 v1（已达标），把「引擎与内容产线」留作 v1.1，条件=上面 1–5 条做完并有编辑器回执。

---

## 六、未验证

- 云端分支保护：`gh api .../branches/main/protection` 未查（需权限，且属外部状态）。
- 编辑器内表现：只做静态与 GUID 比对，未开引擎、未构建、未跑测试。
- 第三方许可：`_External/SOURCES.md` 中 GUI/Shader/VFX/Water/MK-Toon 五项仍待补。
- 其余 4 台机器的接电状态：只在本机实测。
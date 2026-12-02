# 组织与决策委员会现状（2026-11-28 校正版）

> 本文是 2026-11-28 两轮工作的合并档：统筹全局 v2.1、组织四令校正、三席委员会首会。
> 正身（git 内）：`cph4/fleet/ORG-20261128.md`、`cph4/council/AMEND-20261128-org3.md`、`cph4/council/D-20261128-01-org-adapt.md`、`cph4/fleet/LINE-REGISTRY-v3.json`、`cph4/fleet/MASTER-DUTY-v2-20261128.md`。

## 一、四条时间线（现行组织的来源）

| 日期 | 令 | 关键约束 |
|---|---|---|
| 2026-11-02 | 组织最终版 | 所有子公司**都保留，只分优先级**；委员会=**三席**（风控/质检/产线）；48h；每周只审「停什么/开什么/哪条线降级」；**不做名义投票**，结论只写谁判/依据/谁复核 |
| 2026-11-13 | 主控职责 v3 | 主控只做六件事：赋能算力/调度下令/监督产出/审查质量/守契约/自身健康；**不生产** |
| 2026-11-20 | 内容线移交 | 自媒体/MV/漫剧/短剧/短视频/账号运营**全线归传家宝**（FLUXGROUP·100.123.74.104·K:\Fluxgroup）；公司生产力机只留城市+游戏；内容线在本机生产权=0 |
| 2026-11-27 | 硅基升格 | 硅基地球=集团主营，不再是子公司；Biggame 降为**世界下游衍生**，取用世界须授权 |

优先级（11-02）：内容/游戏 P0；策略 P1；城市 P2；算力/车机 P3。四条老规矩：不关停、只排队、空档给低优先级、连续两季零产物只降级不除名。

## 二、机器与工位（取自 STATIONS v1-20261111，状态为 11-14/11-18 探针，非 11-28 实测）

- delivery 公司生产力机 DASHENG 100.110.185.62：城市+游戏+提审/构建/图标；**forbidden_work 含全部内容生产与账号动作**。
- visual **传家宝** FLUXGROUP 100.123.74.104：内容线全责（KF/i2v/剪辑/字幕/装配/账号草稿）；11-18 掉线，非退役。
- audio 小钢炮 BIGMONEY 100.82.175.0：配音/混音；CEO 11-14 令未开机不用管。
- brain 算力大脑：未入网。
- control MacBook 100.75.133.10：文本/判据/账本/调度。

## 三、委员会（11-02 三席制）

- 席位：风控、质检、产线；老七席转**专家池，只供证不出票**。
- 只裁「机器判不了、又不到 CEO」：跨线停/开/降级、规则冲突、≥3 机或 ≥24h 资源重配、主线与器官争产能。
- 流程：证据包 → 三席独立书面意见（立场/依据/最担心的风险）→ 互见一轮（风控常任反方）→ 结论四字段（谁判/依据/谁复核/回访判据）。
- 48h；不一致且不收敛 → 升 CEO；T0（真金/红线/命名/使命/物理件/对外发布）只审议不终裁。
- 每周一次短会，固定三件；无件记「本周无件」。
- 落账：`cph4/council/D-YYYYMMDD-NN-*.md` + `docs/decisions.md` + `docs/orders.md`。

## 四、首会结论（D-20261128-01，三席一致，T1 可被 CEO 一句话否决）

1. **开什么**：主线四卡严格串行 `T01 → T02 → T03 → T11`。T01 改的是验收器（`tools/world_ops.py`），必须先带 5 个坏样本负控 + 干净副本正控，且由非执行者复核；T02 是世界写入并解锁 T12；T03 是第二层世界派生；T11 写 TASKS/HANDBOOK，放最后避免与领活抢写。
2. **停什么**：内容线本机生产权继续为零；`media/BigStream` 与 `cph4/fleet/mv*` 残留件=冷归档，**不删、不改、不提交**；主控派内容卡=`CARD-DEFECT`。
3. **降级什么**：不关停任何线，只做优先级映射（主线 > 游戏 P0 > 内容 P0 已移交 > 策略 P1 > 城市 P2 > 平台 P3）。

未裁（留 CEO/物理件）：内容残留的删除或迁移（不可逆）、传家宝接管凭据、三席具体执行体。

## 五、线表 v3 与主控盘语义

`LINE-REGISTRY-v3.json` 字段：`org` / `priority` / `owner_station` / `local_role`（produce|read-only|forbidden|none）/ `state_hint`（PARKED|HANDED-OVER|OUT-OF-SCOPE）/ `path` / `stale_hours`。

状态推导：`forbidden→HANDED-OVER`；`none→OUT-OF-SCOPE`；`read-only→READ-ONLY`；`produce` 才按年龄报 WORKING/STALE。**内容线不再按 STALE 报警**（849h 无提交是移交后的正常态）。

`Tools/master-board.py`：只读一屏；`--check` 有问题退出码 1；`--write` 写 `cph4/fleet/board/MASTER-BOARD-YYYYMMDD.md`（按日覆盖）。工作树脏件分诊：15 分钟内被改=在制件不碰；staged 面单独告警（裸 commit 会连带）。

## 六、踩过的错（勿重犯）

1. **把内容线当成本机器官**：错。11-20 起本机内容生产权为零，线表必须 `HANDED-OVER`，否则会把 54.7GB 移交面重新拉回本机。
2. **用 10 月七席章程**：错。11-02 已改三席、不记名；七席只作专家池。
3. **本地树当全量真相**：错。11 月组织正典只在 `origin/main`（本地 main 166 ahead / 15911 behind）；只按字节取需要的文件（`git checkout origin/main -- <path>`），**不做大合并**。
4. **把「主控五职责」当现行**：错。11-13 已改六职责；五职责只是 11-01 的起点。
5. **BigCompute「不单独立项」**：那是 11-01 旧方向盘口径；11-02 记为 P3、用空档、等外部资质。

## 七、路径与提交

- 组织一页：`D:\FluxGroup\cph4\fleet\ORG-20261128.md`
- 委员会修订：`D:\FluxGroup\cph4\council\AMEND-20261128-org3.md`
- 首会：`D:\FluxGroup\cph4\council\D-20261128-01-org-adapt.md`
- 线表：`D:\FluxGroup\cph4\fleet\LINE-REGISTRY-v3.json`
- 统筹规则：`D:\FluxGroup\cph4\fleet\MASTER-DUTY-v2-20261128.md`
- 主控盘：`D:\FluxGroup\Tools\master-board.py`
- 本地补回的原件：`cph4/fleet/ORG-20261102.md`、`HANDOVER-20261120-CONTENT-TO-VISUAL.md`、`PRODUCTS.json`、`STATIONS.json`、`MASTER-DUTIES-v3.json`
- 提交：`fc9e3d9cb`（组织校正+首会+线表 v3）、`11dd4de26`（组织页勘误）
- 回访日：2026-12-05

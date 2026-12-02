# 流程变更台账（PROCESS-LEDGER）

> append-only。每改一条**流程或规则**记一行：为什么改 / 指标前后 / 保留还是回退。
> 与 `META-RETRO-R*.md` 配套：复盘出数据 → 这里落决策 → QUEUE 顶部或 tools/ 落实现。
> 判据文件改动必须同时跑 `node tools/verify-pin.mjs --update` 并在此留痕。

| 轮次 | 改了什么 | 为什么（数据） | 指标（改前→改后） | 结论 |
|---|---|---|---|---|
| R25 | 新增 `tools/checkpoint.mjs`（语法+DOM+测试三合一闸）作为提交唯一闸门 | 之前"改完没验、会话断了才发现"；人工会话没有 worker 的 judge | 无→每次提交前 20 秒全量校验 | 保留 |
| R25 | 新增 `tools/resume.mjs` + `work/loop/RESUME.md`（续跑卡） | 状态只在对话里，断了就要重调研；本轮已发生两次进程中断 | 恢复成本：重新调研 → 读一卡 + 两条命令 | 保留 |
| R25 | 新增 `tools/meta-retro.mjs`（流程复盘，区别于模块复盘 retro.mjs） | 只复盘模块会看不到"空转/判据失效"这类系统问题 | 首次给出：通过率 52%、每次通过 1.9 次启动、空转 39% | 保留 |
| R25 | 判据钉死 `tools/verify-pin.mjs` + `tools/pin.json`（38 个文件 sha256） | 三份审计共同结论：judge 读被测方 stdout，换空壳单测仍 PASS | 判据改动从"无感"→`CHANGED/ADDED/REMOVED` 显式列出并退出 1 | 保留 |
| R25 | 新会话/新 worker 第一件事＝读 RESUME.md；收工顺序＝checkpoint→commit→enable 循环→刷新卡 | worker 的失败回滚曾覆盖未提交改动（io.js / validate-plot.mjs 丢失） | 未提交即丢失 → 提交后才启用 | 保留 |
| R26 | 布尔断言禁用 eq(cond, 用例名)，一律 ok(cond, 用例名) | M17 judge-fail 两次，根因是测试把用例名当期望值，永远判红 | 2 条假红→0；26 组全绿 | 保留 |
| R26 | 单飞锁按 pid 存活判定（原来只看锁龄<120min） | 杀掉 worker 后陈锁静默挡住循环约 9 小时且无日志 | 停摆 9h→0；新增 lock-reclaimed 事件 | 保留 |

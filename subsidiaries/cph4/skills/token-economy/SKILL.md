---
name: token-economy
description: 会话省 token 操作规程（select/compress/isolate 三层 + 本机通胀点清单）。Use when a task touches large files, long logs, repo-wide search, memory/skill loading, long tool output, or when the user asks to save tokens/cost, or context is growing large. Triggers on 省token/上下文太长/压缩上下文/token 预算/成本控制/context 太长.
---

# token-economy（省 token 操作规程）

来源与归属：结构取自 `keli-wen/agentic-harness-patterns-skill`（MIT，本机已装 `agentic-harness-patterns-zh`，深档在 `references/context-engineering/{select,compress,isolate}.md`）；机械压缩路线参考 `microsoft/LLMLingua`（MIT）；预算闸思路参考 `rbartoli/agent-usage-guard`（MIT）。本文件是本机落地版，不是上游拷贝。

## 三层法（先选，再压，压不动就隔离）

| 层 | 动作 | 本机落点 |
|---|---|---|
| **select** | 只取回答问题的最小片段 | `search_file_content` 定行号 → `read_file` 定向窗口（offset/limit）；`glob` 先定路径 |
| **compress** | 把大块压成结论 | 长档落 `memory/topics/`；工具输出取 `-q`/`--report`/分页；日志读尾+搜索关键字而非整读 |
| **isolate** | 把噪声关进子代理 | `task` 派 `context-min`（只回摘要），主上下文只留结论 |

## 硬规则

- **R1 禁重读**：本轮已注入的内容（系统提示、CODELY.md、已读文件）不再 `read_file` 全文重读；需要时只取变更段。
- **R2 禁全档扫读**：>2000 行的文件先 `search_file_content` 定位，再 read 窗口；`read_file` 默认不整读。
- **R3 输出取最小切片**：shell 用 `-q`/`--json`/`Select-Object -First N`；报错只看 ERROR/FAIL 行；大输出让它落文件再搜。
- **R4 批量并行**：独立调用同一 block 并行发出，减少往返轮次（每轮都有固定开销）。
- **R5 子代理隔离**：需要跨 10+ 文件调研、或输出注定很长时，派 `context-min`/`explore`，只取回 5-15 行结论。
- **R6 记忆分层**：跨机价值走 git；本机细节走 topics 指针；面上只留可执行律值（≤300 字/条）。
- **R7 图片/视频**：先低清/抽帧验证，禁整片高码流来回看。
- **R8 结果复用**：同一事实只取一次，后续引用本轮的结论，不重复调用工具求证。

## 本机通胀点（实测）

- 工作区 `CODELY.md` 每次会话全量注入 —— 已压到 32KB；超 40KB 就该再瘦身。
- 全局 `CODELY.md` 执法线 50KB/120 条（`python C:\Fluxgroup\FluxGroup\subsidiaries\cph4\tools\memory-budget-gate.py --report` 可查）。
- `.codely-cli` 一次性脚本/日志会堆成噪声 —— 归档到 `_archive/<日期>/`，别留在根目录。
- 训练/模型目录占体积不占 token，但会让 `glob` 变慢 —— 搜索一律限定目录，不 `**/*` 全域扫。
- 每个技能/子代理的 description 都会进注入面 —— 新增技能要问「这行描述值不值」。

## 度量

- 单次任务结束自检：有没有重复读同一文件、有没有整读大档、有没有该派子代理却自己扫。
- 记忆面月度：`python subsidiaries\cph4\tools\memory-budget-gate.py --report`（L0/L1 字节与条数）。
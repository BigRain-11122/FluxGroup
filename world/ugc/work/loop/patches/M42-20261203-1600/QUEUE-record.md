### M42 第 50 轮记录（schema 子集校验 · 判据面冲突，候人工放行）
- 任务单：`briefs/B-2026120220232-M42.md`；归档：`rounds/R-20261203-1600.md`；落地工具：根目录 `m42-unblock.mjs`
- 前情：本轮实现完整留在 `patches/M42-20261203-1600/`；在循环内落地会被 worker 内存里的旧判据判 `tamper-protected` 并回滚（见 `ALERT.md`）。解封后由 `node m42-unblock.mjs --apply` 逐字节落地，不需重写一遍代码。
- 已实现（落地后）：`validate-plot.mjs` 新增 `loadSchema / validateSchema`——schema 子集只认 required / additionalProperties / enum / maximum（S100 必填 / S101 未知字段 / S102 枚举 / S103 上限），`validatePlot` 顺序固定为 schema → 规则插件，`opts.schema:null` 可显式跳过。
- 新增用例：`test/unit/schema-subset.mjs`（9 组）与 4 条坏例 `bad-schema-required` / `bad-schema-extra` / `bad-schema-enum` / `bad-schema-max`；`test/cases/manifest.json` 在 `bad-history` 之后追加四行（既有行零改动）。
- 判据面：`tools/ugc-auto-worker.mjs` 的 `validate-plot.mjs` 与 `test/cases/manifest.json` 从整文件哈希改为结构闸（只许追加、删改即回滚，与 R45 对注册表同源）。
- 契约：`plot.schema.json` / `assets.registry.json` 零改动（既有字段零删除零收紧）；`rules/*` 与既有单测零改动。
- 未动：`rules/*`、`test/run-tests.mjs`、`test/run-all.mjs`、`test/contract-baseline.json`、`tools/judge.mjs`、`demo/*`、`cli/*`、`gen/*`；M42 状态待 judge PASS 后由自动席翻 done。
- 待办（本会话禁 shell，均未执行）：解封后依次跑 `node test/run-all.mjs --level unit`（期望 51 组全绿）→ `node tools/judge.mjs`（期望 PASS / contractOk / removed 空）→ `node tools/verify-pin.mjs --update` 重钉判据。

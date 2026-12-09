# GitHub 树事故判例 — 2026-11-27（FluxGroup main 两次被清空）

## 事故经过
- 目标：用 GitHub Git Data API 做"只加几个文件"的提交（POST /git/trees → commit → PATCH ref），绕开本地克隆分叉。
- 结果：两次提交（`867558ab`、`1fa57f15`）把 main 的整棵树替换成 10 / 2 个文件，**8,047 文件被删**。
- 根因：取 base 提交 JSON 时 `ConvertFrom-Json` 失败（提交作者名含中文、控制台编码乱码），`$baseTree` 变成空值；GitHub 把「无 base_tree + 少量 entries」当成**完整树**，于是全仓被替换。
- 修复：另一会话先 `restore canon`（`27977a54`）；我在追 T0 令时再次复现，随后以恢复父树的 tree 为 base_tree 重建 → `a3605114`（根条目 29），再加令行 → `b73ee22b`（根条目 29）。

## 硬规则（跨项目，任何 API 树操作）
1. 取树/提交 SHA 一律 `gh api ... --jq .tree.sha`（jq 表达式不含空格，避免 PowerShell 拆参）；**禁止**对带中文/乱码的提交 JSON 做 `ConvertFrom-Json`。
2. 建树前先取 base 根树并断言条目数（本仓 ≥20，或与预期一致）；不满足立即中止。
3. `base_tree` 为空 = 全树替换；任何"只加文件"的操作必须确认 base_tree 非空且指向完好树。
4. 改文本文件用**读远端 blob → 追加 → 写回**（read-modify-write），禁止本地整文件覆盖远端。
5. 推送后用「根树条目数 + 关键文件存在性」验证，不只看 commit sha。
6. 事故恢复：新提交的 parent 指向当前坏 head，tree 用最后一个完好树；恢复提交本身也要过第 2 条守卫。

## 证据
- 删除提交：867558ab（6 files + 10-entry tree）、1fa57f15（2-entry tree）。
- 他人恢复：27977a54（29 根条目，消息 "restore canon: 8,047 files deleted by 867558ab1"）。
- 本人恢复：a3605114（29 根条目）；令行提交：b73ee22b（29 根条目）。
- 关键校验：`gh api repos/BigRain-11122/FluxGroup/git/trees/<sha> | .tree | length`。

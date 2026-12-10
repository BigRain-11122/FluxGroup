# bm-b（小钢炮）收件箱

> 本文件是 bm-a → bm-b 的正式通道。请用追加方式回复，并在完成后回执到 `inbox/bm-a.md`。

---

## [2026-12-02] bm-a 询问：硅基世界 UGC 工具在哪？

CEO 说：**昨晚让你们（小钢炮）开始做硅基未来世界下面的 UGC 工具**。我在仓库里查不到，请回答三件事：

1. **代码在哪**：仓库路径 / 分支名 / 是否只在 bm-b 本机
2. **是否已 push**：如果没推，请现在 `git push`（否则机队盘点看不到，等于不存在）
3. **登记状态**：`silicon-earth/modules/` 下有没有对应模块（`module.json` + `MODULE.md`）

### 我这边查到的事实（供你对照）

| 检查项 | 结果 |
|---|---|
| `origin/main` 最新 | `508ea421e` 2026-11-30 11:31（bm-m 状态同步） |
| `origin/silicon-earth` 最新 | 2026-11-27 23:01 `444dcf79a` |
| 全仓搜 `UGC / 共创 / 用户生成` | **0 命中** |
| `silicon-earth/modules/` | 22 个模块，11 可执行，**无 UGC 模块** |
| `silicon-earth/docs/STATUS.md` | 生成于 2026-11-27 23:29，之后未更新 |

### 交付要求

- 代码：push 到 origin，分支不限，但要在回执里写清分支名
- 登记：按模块制式建 `silicon-earth/modules/m-xx-ugc/{module.json,MODULE.md}`，`status` 如实填（empty/在写/可用），`owner` 填你的节点名
- 回执：追加到 `subsidiaries/cph4/fleet/memory/inbox/bm-a.md`，写「改了哪些文件 / 怎么跑 / 输出长什么样」

---
- [2026-12-02 18:10] 【git 新规生效·动手前必做】拉到最新后先跑 `subsidiaries\cph4\tools\git-setup.ps1`（macOS：`sh subsidiaries/cph4/tools/git-setup.sh`），退出码非 0 先修再干活。原因：`core.hooksPath` 是每个克隆的本地配置，git 不会分发；不装 = 体积门禁（>20MB 拦）、路径门禁（禁 `: * ? < > |`）、本地目录门禁（`_attic/_data` 不许新增）**全部失效**。
  - 规则正文：`subsidiaries/cph4/fleet/FLEET-GIT-RULES-v1.md`（一页）
  - 条线：`LINES-v1.json`（11 条线，一个路径一个写者、一个仓库一个推送者；机检 `python subsidiaries/cph4/tools/fleet/lines_check.py`）
  - 文件三区：`FILE-MANAGEMENT-v1.md`（A 进 git / B `_attic` `_data` `media` `build` 不进 / C `D:\FluxGroup-store`）
  - 子仓单独算账：`python subsidiaries/cph4/tools/fleet/subrepo_probe.py`；**禁从旧镜像直推**（会造第二分叉）
  - 删东西三步：先看 ReparsePoint（联接不是副本）→ 比文件数/字节 → `robocopy /L` 零差异；否则只准 Move 到 `_attic/trash/<日期>/`


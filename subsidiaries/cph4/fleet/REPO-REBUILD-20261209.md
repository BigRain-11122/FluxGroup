# 仓库重建回执 2026-12-09

> 目的：本地与云端同时干净。结论：**工作仓 8.45GB → 0.39GB；远端旧仓已删、同名新仓只有 1 个干净基线提交。**

## 一、旧状态（重建前）

| 项 | 值 |
|---|---|
| 远端 main 提交数 | 18,521 |
| 远端历史大件 | 194 个 blob >20MB，合计 **5.8GB**（语料 jsonl、训练 ckpt、mp4、onnx） |
| 本地 `.git` | 8.45GB（含 3.07GB 松散对象 + 356MB 垃圾） |
| 本地引用 | 5 分支 + 26 标签 + 13 stash + 3 codex 检查点 |
| GitHub 仓库大小 | 5,187,343 KB ≈ 4.95GB |

## 二、为什么不是"重写历史"

- `git filter-repo`：Windows 上确定性崩溃（`OSError: [Errno 22]`，fast-import 管道写失败），三次复现。
- `git filter-branch`：实测 49/18,521 用了 43 秒，预计 **4.5 小时**，不可接受。
- **采用方案**：以当前树重建一个基线提交，旧史完整保留在本地镜像。

## 三、执行步骤

1. `subsidiaries/cph4/tools/models`（37MB onnx）移出版本库 + 加 `.gitignore`（文件仍在盘上，工具按路径读取）。
2. 当前索引建 **孤儿基线提交** `74205d2a2`（11,580 个文件，与原 tip 树一致，仅少 2 个模型）。
3. 强推 → 删除 GitHub 仓库（0 星 / 0 fork / 0 issue / 无 release，无社交资产损失）→ 同名重建 public 仓 → 推送。
4. 本地删除全部旧分支/标签/stash/codex 检查点 → `reflog expire --expire=now --all` → `gc --prune=now`。

## 四、新状态

| 项 | 值 |
|---|---|
| 远端 main | `74205d2a2`（1 个提交） |
| 远端 visibility | public，描述=「FLUX Group - 超体宇宙集团（2026-12-09 干净重建，旧史存本地镜像）」 |
| 本地 `.git` | **0.39GB**（12,445 对象 / 1 个 pack） |
| 本地引用 | `main` + `origin/main`，其余全清 |
| 工作区 | 全部文件在盘；仅另一会话的 16 处未提交改动 |

## 五、旧史备份（唯一副本）

`D:\FluxGroup-store\FluxGroup-clean.git` —— 重建前完整镜像（36 个引用：main + 26 归档标签 + 分支 + stash）。

需要查旧提交：`git -C D:\FluxGroup-store\FluxGroup-clean.git log --all`。

## 六、影响与注意

1. **所有机器必须重新 clone**（历史已换，旧 sha 全部失效）；本地工作副本已重置到新 main。
2. 旧标签 `gov/v1.0`、`gov/v1.1` 指向旧史，未迁移；如需版本标记，请在新区间重新打。
3. GitHub 的 `size` 字段是异步统计，新仓显示 0 属正常，稍后回填为真实大小。
4. 文档里引用过的旧 sha（如 816ca8824）在新仓不可解析，查证请用镜像。

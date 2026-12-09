# FLUX 仓库结构审计（2026-12-09）

> 触发：CEO「仓库的结构还是乱七八糟，你去全面理解一下，给我整理的思路列表」。
> 本文件是审计快照与整理方案，供后续会话直接接手，不必重查。

## 一、体积（最严重）
- .git = **8,492.6 MB（8.5GB）**，只跟踪 10,057 文件 —— 严重失衡。
- **7.6GB 是两个 blob**：
  - `silicon-earth/engine/.codely-cli/UnityInsight/index.8472fdc3-....db` = **5,594.7 MB**
  - 同名 `.db-wal` = **2,033.3 MB**
  - 这是 Unity Insight VFS 的**缓存索引**，不该进 git。
- 次大件（历史多版本各留一份）：`cph4/fleet/social/corpus/human/BAKED-v1.jsonl` 48.2MB ×多次、`own_collected.jsonl` 40.8MB ×多次、`cph4/fleet/mv0001-handover/outbound/krea2/30s-reel-v1/30s_reel_v4.mp4` 44.7MB（视频入 git）。
- **.gitignore 漏洞根因**：现有规则是「`**/.codely-cli/<具体子目录>` 逐个列 + `!settings.json !memory/ !evidence/` 白名单」。`UnityInsight` 不在列举名单内；根级 `.codely-cli/*` 只匹配根目录，管不到 `silicon-earth/engine/.codely-cli/` 深层。
- 正法：补 `**/.codely-cli/*` + 白名单保留三件；补 `*.db` `*.db-wal`；历史用 git filter-repo 拔掉（全机队需重新 clone，须 CEO 批）。

## 二、正典与现状不符
- `REPO-MAP.md` 称「顶层 17 个目录（唯一合法集合）」，实际 **19 个**。
- 正典列出的 `FamilyBuild_CAR/` **盘上不存在**。
- 实际多出：`.codely`（26 文件 1.7MB）、`__pycache__`（空）。
- `README.md` 的 Directory layout 是旧版：**连主营 `silicon-earth` 都没列**（只列 gaming/quant/media/domain/life/compute/cph4）。
- 正典根文件 `CANON-INDEX-20261020.md` 不在盘上。

## 三、顶层体量（2026-12-09 实测）
| 目录 | 文件数 | MB |
|---|---|---|
| silicon-earth | 309,635 | 33,080.9 |
| gaming | 24,436 | 14,210 |
| media | 1,599 | 3,078.3 |
| quant | 52,844 | 2,940.2 |
| build | 17,519 | 2,660.5 |
| .codely-cli | 25,599 | 2,500.6 |
| domain | 35,784 | 1,359.3 |
| cph4 | 5,675 | 976.6 |
| life | 16,366 | 635.7 |
| compute | 3,362 | 165.8 |
| Tools | 1,186 | 56.7 |
| docs | 160 | 11.6 |

git 跟踪分布：cph4 5,452 / silicon-earth 3,054 / Tools 1,168 / docs 151 / .codely-cli 146 / AI-KB 32 / quant 21 / life 10 / fleet-inbox 7 / media 4 / compute 2 / domain 1。
**gaming 在主仓 git 里 = 0 文件**（它自己是子仓）。

## 四、结构性问题
1. **两套 codely 状态目录并存**：`.codely`（26 文件）vs `.codely-cli`（25,599 文件 2.5GB）——易让会话读错配置，需确认 `.codely` 归属。
2. **根目录杂物**：6 个 `tblHEPBLD*.manifest.json/.ndjson`（飞书多维表格导出，含 base_token/table_id，2026-12-09 13:01 由某会话吐在根目录）。
3. **README 覆盖不全**：缺 README 的顶层 = silicon-earth（主营 33GB）、gaming（14GB）、Tools、docs、media、fleet-inbox。（有 README 的：AI-KB/compute/cph4/domain/life/quant）
4. **嵌套子仓 5 个**：compute/BigCompute、domain/BigDomain、life/BigLife、quant/bigmoney、gaming/MiniGame/09_吸嘟嘟_GimmeAll_CAR/GimmeAll。归属登记在 cph4/fleet/NESTED-REPOS-v1.md，需逐个核对推送状态与远程。
5. **盘体量与 git 脱节**：silicon-earth 盘上 33GB / git 仅 3,054 文件（大量 Library/生成物，gitignore 正确但盘上未清）。

## 五、整理方案（CEO 已看，等批）
1. **P0 体积**：.gitignore 补规则（`**/.codely-cli/*`+白名单、`*.db`/`*.db-wal`）；git filter-repo 拔 UnityInsight db（8.5GB→约 1GB）。**改写历史影响全机队，须 CEO 明确同意。**
2. **P1 杂物**：根目录 6 个 tblHEPBLD 移 docs/imports 或 _data 并 ignore；`__pycache__` 删。
3. **P1 正典**：重写 REPO-MAP 目录表 + README layout（以实际为准）；CANON-INDEX 找回或从正典删除。
4. **P1 README**：先补 silicon-earth / gaming 两个主营。
5. **P2**：理顺 .codely vs .codely-cli。
6. **P2**：5 个子仓逐个核对登记。

## 六、复用要点
- 查仓库体量失衡的第一招：`git rev-list --objects --all | git cat-file --batch-check` 按 blob 大小排序，一眼看出哪个缓存/媒体文件进了历史。
- `.codely-cli` 这类工具目录的 gitignore **必须用 `**/` 前缀 + 白名单**，否则深层子目录会漏。
- 顶层目录数以 `REPO-MAP.md` 的「唯一合法集合」为判据，但**必须先跟盘上实测对账**（本次就发现正典少了 silicon-earth 这个主营）。

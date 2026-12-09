# 对准 silicon-earth 基线 v1（对齐报告 + 合并处方）

> 2026-12-03 · 基线确认：**`FluxGroup@silicon-earth` = `2fce5ed`**
> （`8b61a45be` 是它的**祖先**：compare 显示 ahead 3 / behind 0，三个提交分别是
> `1e1f796 merge region view v1`、`161e7ab m-a4-engine first street`、`2fce5ed T13 register region view`）
> 结论：**之前读的 FluxVerse 是另一条线**（three.js 观测城），不是这个「硅基地球」。本文件按 silicon-earth 重校。

---

## 一、基线是什么（CHARTER v2.0 要点）

- 产品：**团结引擎驱动、Steam 优先的「硅基地球」**——真人 + 硅基居民同住，世界自主生长，作品经"采用"进入历史。
- 公理：硅基生命由人类长期使用沉淀；**死亡=记忆断裂**；行动由世界规则结算；创作靠"采用"生效。
- 硬边界（会拦）：
  1. **一模块一目录一 owner，只写 `module.json` 的 `writes`**；`validate` 查同路径多写者。
  2. **同时在飞 ≤4 模块；一机同一时刻只开一个模块。**
  3. **合并进 main 只由总控**（一任务一分支，`--no-ff`）。
  4. **不手写派生数据**（记忆/结算/关系从事件流派生）。
  5. **不在仓库根 `git add -A`**。
  6. 交付 = `python tools/deliver.py <任务号> <agent>` **退出码 0**，贴输出不算。
- 关键路径（在传家宝上，表现席顺序做）：`m-a1-tile` → `m-a2-bake` → `m-a3-scene`。

## 二、三处真实分歧（不是口味，是坐标/单位/技术栈）

| # | 项 | silicon-earth 规格 | 我们现有 | 处置 |
|---|---|---|---|---|
| 1 | **网格** | m-a1-tile：**12m 网格**；m-a3-scene：「3 种 tile 拼 4×4 地块」 | 64m 地块 / 2m 格 | 生成器保留 64m 作为"地块"层，**tile 层改 12m**；两者用 `tileId` 关联，不做单位互换 |
| 2 | **图元** | **384×384** PNG、**PPU 32**（=32px/m）、**Pivot 左下**、Point、无压缩 | 之前 512px、PPU 64、Pivot 中心 | **已按他们的重出**：`assets/voxel/tile12m/`（19 件，PNG 合计 42KB） |
| 3 | **技术栈** | run/verify 是 **Python** + 团结工程 | Node（渲染/生成/校验） | 我们只供**数据与规格**；脚本留给表现席用 Python 实现（不往他们 src/ 塞 Node） |

相机口径一致的部分（可直接用）：**pitch 56°**、`depth=sin56=0.829`、`height=cos56=0.559`。

## 三、落位映射（谁的东西进哪个模块）

| 我们的产物 | 目标模块 | 目标路径（module.json 的 writes 内） | 状态 |
|---|---|---|---|
| 12m 体素块（8 类 + atlas + `.meta` + spec.json） | `m-a1-tile` | `modules/m-a1-tile/data/voxel/` | ✅ 已按规格出好，待推送 |
| 相机/光照参数（56° 与 40° 对照图、轴线系数） | `m-a2-bake` | `modules/m-a2-bake/pipeline/` | ⏳ 需与表现席定稿（「一旦定稿不得逐图改动」） |
| 区域生成器（边网先行、seed 可复现） | `m-a3-scene` | `modules/m-a3-scene/src/` | ⏳ 需先定 12m tile 的拼接语义 |
| `plot.schema` / `rules` / `validate` | `m-f1-contracts` | 该模块 **writes 为空**，改契约走总控 | ⏳ 待总控分派 |

**明确不做的**：不往别的模块目录写；不改 `CONTRACTS/`；不自己合 main；不在仓库根 `git add -A`。

## 四、为什么这次没合进去（诚实记录）

- `git fetch --depth=1 --filter=blob:none fluxgroup silicon-earth` **refs 落地了**（`fluxgroup/silicon-earth=2fce5ed`），
  但对象包没落盘：`git rev-parse 2fce5ed^{tree}` 报 unknown revision，`.git/objects/pack` 里留下 `tmp_pack_*` 垃圾。
- 同一台机对 FluxVerse 也是这个毛病（codeload/克隆 5 分钟无输出）。**是网络对 GitHub 大对象的稳定性问题**，
  不是权限、不是决策。
- 因此：提交已在本机构造到一半（临时索引 `859KB` 已建），**推送这一步做不了**。

## 五、合并处方（网络恢复后一条命令）

```bash
# 1) 先让对象落地（必要时加重试）
git -C E:/Flux fetch --depth=1 --filter=blob:limit=1m fluxgroup silicon-earth
git -C E:/Flux rev-parse fluxgroup/silicon-earth^{tree}   # 必须成功，否则重试 fetch

# 2) 用临时索引构造提交（不碰工作区）
GIT_INDEX_FILE=.codely-cli/tmp/index.a1 git read-tree fluxgroup/silicon-earth
# 逐文件挂载（脚本已备：.codely-cli/tmp/commit-a1.mjs，改 BASE 为上面的 tree 对应提交）
node .codely-cli/tmp/commit-a1.mjs

# 3) 推到任务分支（不推 main）
git -C E:/Flux push fluxgroup <commit>:refs/heads/codex/ugc-import

# 4) 由总控验收合并
#    总控：git switch silicon-earth && git merge --no-ff codex/ugc-import
#    然后 python tools/ready.py + 三道门
```

## 六、下一步（按宪章的顺序）

1. 表现席定 `m-a2-bake` 的相机定稿（56° 还是 40°）——我们两张对照图已备；
2. `m-a1-tile` 扩到第二块（同建筑换皮 + 街角变体，验证"建模量=1块×N"）；
3. `m-a3-scene` 用 3 种 tile 拼 4×4 地块——我们的生成器可以直接供"边契约 + 可复现"的拼装规则。

## 七、v1.1 更正（2026-12-03 · CEO 定稿 56° + 接管表现三模块）

- 相机定稿 **pitch 56°**（40° 对照图留档，不采用）。
- 资产密度按 27″4K 实测改为 **96 px/m / 12m=1152px / PPU 192（=96px/m×2m 格）/ 0.5m 体素=48px**，
  产物在 `assets/voxel/tile12m-4k/`（8 类 + atlas 3456² + `.meta`）。
- **偏离 m-a1-tile 原 duty 的 PPU 32**：为 4K 不糊必须 96；对应团结相机 orthoSize 必须同步，
  否则同屏比例差 3 倍。这条要进 DECISIONS 或由总控确认后再改 module.json 的 duty。
- 过滤改为 mipmap + 三线性（原 Point 是像素画口径）。

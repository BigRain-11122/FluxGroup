# 嵌套仓库登记册 v1（2026-12-02 实测）

> 主仓 `D:\FluxGroup` 里存在 **33 个**独立 git 仓。主仓 `git status` 干净 **不代表**它们干净。
> 规则：新增嵌套仓必须在此登记；未登记视为违规。改动见 `FILE-MANAGEMENT-v1.md` §六。

---

## 一、自有子仓（5）——各自独立治理，必须有人对"已推送"负责

| 路径 | 远程 | 分支 | 脏文件 | 未推送 | 判读 |
|---|---|---|---|---|---|
| `life/BigLife` | `BigRain-11122/Biglife.git` | main | **55** | **领先 1,277 / 落后 27,955** | **P0 分叉**：本机与远端各长各的，人口数据两条历史 |
| `gaming/MiniGame/09_吸嘟嘟_GimmeAll_CAR/GimmeAll` | **本地路径** `...\vacuum-hero-cloud-mirror.git` | main | **419** | **1,142** | **伪远程**：所谓 mirror 在同盘，等于没有备份 |
| `compute/BigCompute` | `BigRain-11122/BigCompute.git` | main | 0 | 领先 1 / 落后 344 | 本机是过时镜像，别从它推 |
| `domain/BigDomain` | `BigRain-11122/BigDomain.git` | main | 0 | 领先 1 / 落后 2,467 | 同上 |
| `quant/bigmoney` | `BigRain-11122/BigMoney.git` | main | 0 | 落后 75 | 需要先 pull |

## 二、第三方克隆（25）——vendor，只读，不进主仓

`quant/toolstack/repos/` 下：abu、alpha-gfn、AlphaAgent、awesome-quant、awesome-systematic-trading、
backtrader、eastmoney-quant-mcp、FactorHub、FinanceMCP-Alpha、freqtrade、Guotai-Junan-191-Alpha、
Lean、Machine_Learning-Quant-Stock-Selection、ml-quant-trading、Multi-factor-Model-for-Stock-Selection、
myquant-mcp、pybroker、qlib、qlib-mcp、QMT-MCP、QUANTAXIS、RD-Agent、sequoia-x、stock、
tick-stock-panel、vectorbt、Vibe-Trading、vnpy（共 28 个目录，含少量重复命名）。

**政策**：视为 vendor 依赖。可整目录删除后用脚本重拉；**不得**在里面改代码后当自有成果。
共约 16.3 GB。

## 三、归档仓（2）——只读

| 路径 | 说明 |
|---|---|
| `_attic/retired/FluxGroup-RETIRED-20261130` | 老树快照，落后主仓 2723、脏 1566；**只读**，不再提交 |
| `_attic/trash/20261202-d/shangqi8838-emptyrepo` | 零提交空仓遗骸，待清 |

---

## 四、必须立刻处理的（按风险排序）

### 4.0 已处置：BigLife 分叉（2026-12-02 18:0x）

取证：分叉点 `2026-10-20 18:29`；本机 1,287 条（到 12-02）、远端 27,944 条（**到 11-27 为止，其后 0 提交**）；抽样 30 个 census 文件，**本机更新 30 / 远端 0**；两侧内容差异样本 0。
判定：远端已停更，本机是唯一活的一侧。
处置：
1. 双侧历史打成 bundle：`D:\FluxGroup-store\backups\BigLife-both-sides-20261202.bundle`（234 MB，`git bundle verify` 通过）
2. 远端旧历史保留为分支：`archive/pre-fork-20261127`（= b2ba58011）
3. 主分支归一：`--force-with-lease` 推本机历史，`origin/main` = 本机 = `94c2a60bd`（0 落后 0 领先）
结果：**不再分叉**；旧历史两条路可回（bundle + archive 分支）。

### 4.1 已定案：GimmeAll 归属 MiniGame 仓（2026-12-02 更正）

**定位**：BigGame 的**主项目**（吸嘟嘟车机），不是附属 demo。1,552 个提交，`.git` 2.06 GB，工作树 10.35 GB。

**就绪核查（2026-12-02 实测）**：
- 历史中 **0 个 blob 超过 50 MB** → 直推 GitHub 不受单文件 100 MB 红线限制
- 全量 bundle 已备：`D:\FluxGroup-store\backups\GimmeAll-20261202.bundle`（1.26 GB，可通过贴补）

**卡点**：`docs/orders-archive-2026-09.md` 明文写「GimmeAll 新仓 = CEO 物理件，已入待办物理件区，CEO 一句话即通」。
按 CEO 保留面规则（账号/建仓/物理件不代决），**我不自行建仓**。

**批了之后三条命令**（一次做完）：
```powershell
gh repo create BigRain-11122/GimmeAll --private --description "吸嘟嘟车机 · BigGame 主项目"
cd D:\FluxGroup\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll
git remote set-url origin git@github.com:BigRain-11122/GimmeAll.git
git push -u origin main
```

### 4.2 其余

2. **BigCompute / BigDomain 本机是过时镜像** —— 不要从本机推（会制造第二分叉），要推先 `pull --rebase` 并确认自己的 1 个提交是不是废案。
3. **quant/bigmoney 落后 75** —— 先 `pull --ff-only`，别直接推。
4. **shangqi8838 空仓遗骸** —— 删除。

---

## 五、机检口径（后续接巡检）

```bash
# 每个自有子仓：脏文件数 / 未推送数
for d in life/BigLife domain/BigDomain compute/BigCompute quant/bigmoney; do
  echo "== $d"
  git -C "$d" status --porcelain | wc -l
  git -C "$d" rev-list --count origin/main..HEAD
done
```

判据：**未推送 > 0 连续 3 天 = 报警**；远程是本地路径 = 直接判"无备份"。

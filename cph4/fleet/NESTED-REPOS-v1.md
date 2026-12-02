# 嵌套仓库登记册 v1（2026-12-02 实测）

> 主仓 `D:\FluxGroup` 里存在 **33 个**独立 git 仓。主仓 `git status` 干净 **不代表**它们干净。
> 规则：新增嵌套仓必须在此登记；未登记视为违规。改动见 `FILE-MANAGEMENT-v1.md` §六。

---

## 一、自有子仓（5）——各自独立治理，必须有人对"已推送"负责

| 路径 | 远程 | 分支 | 脏文件 | 未推送 | 判读 |
|---|---|---|---|---|---|
| `life/BigLife` | `BigRain-11122/Biglife.git` | main | **61** | **1274** | **最危险**：人口生产线，1274 个提交只在本机；盘一坏全没 |
| `gaming/MiniGame/09_吸嘟嘟_GimmeAll_CAR/GimmeAll` | **本地路径** `...\vacuum-hero-cloud-mirror.git` | main | **419** | **1142** | **伪远程**：所谓 mirror 就在同一个盘上，等于没有备份 |
| `compute/BigCompute` | `BigRain-11122/BigCompute.git` | main | 0 | 1 | 正常，等一次推送 |
| `domain/BigDomain` | `BigRain-11122/BigDomain.git` | main | 0 | 1 | 正常，等一次推送 |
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

1. **BigLife 1274 个未推送提交** —— 这是人口数据，丢了就重建不出来。下一步：`git -C life/BigLife push origin main`，并在推送前后各记一次 `rev-list` 数字。
2. **GimmeAll 的伪远程** —— 远程指向同盘目录，必须换成 GitHub 仓或异地路径；1142 个未推送提交同样是单点。
3. **quant/bigmoney 落后 75** —— 先 `pull --ff-only`，别直接推。
4. **BigCompute / BigDomain 各 1 个未推送** —— 顺手推掉。
5. **shangqi8838 空仓遗骸** —— 删除。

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

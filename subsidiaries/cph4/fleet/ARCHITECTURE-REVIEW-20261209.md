# 架构定版审查包 v1（2026-12-09）

> 目的：把「分层 / 模块化 / 契约 / 门禁 / 落地」一次审到可定版的程度。
> 三席并行独立审，各出编号问题与阻塞判定；本文件是**审查范围与判据**，结论回填在 §五。

---

## 一、定版对象（本次冻结面）

| 件 | 路径 | 版本 |
|---|---|---|
| 全集团分层单一真源 | `subsidiaries/cph4/fleet/ARCHITECTURE-v1.json` | v1.0 |
| 人读正典（由 JSON 渲染） | `subsidiaries/cph4/fleet/ARCHITECTURE-v1.md` | 生成件 |
| 线 A 七层细则 | `silicon-earth/docs/ARCHITECTURE-MODULES-v1.md` | v1 |
| 模块契约 | `silicon-earth/CONTRACTS/module.schema.json` | **v1.1** |
| 19 个模块定义 | `silicon-earth/modules/*/module.json` | 含 `layer`/`layer_name`/`slices` |
| 命名法 | `subsidiaries/cph4/fleet/NAMING-v1.md` | v1 |
| 子公司目录规整 | `subsidiaries/cph4/fleet/SUBSIDIARY-DIRS-v1.md` | v1 |
| 条线归口 | `subsidiaries/cph4/fleet/LINES-v1.json` 的 `org` | 2026-12-09 |

---

## 二、审查判据（每席都必须按这个判）

1. **单一真源**：同一事实只有一处定义，其余是渲染或指针；出现第二真理即 P0。
2. **写集互斥**：模块 `writes` 按路径前缀独占；同层/跨层/跨子公司都不许重叠。
3. **并行度真实**：可并行单元数必须由「写集不相交 + 物理锁允许」共同决定，不许把整目录算一个单元充数。
4. **契约先行**：改 `module.json` 必先改 schema（`additionalProperties:false`），schema 必须能拒绝非法值。
5. **门禁真红**：每道闸必须有 `--selftest` 负控，能打红也能转绿；「打印 BLOCK 但 exit 0」即 P0。
6. **路径实存**：架构里声明的每条 paths 必须真实存在，且不受 .gitignore 影响而失效。
7. **依赖单向**：只能向下依赖 + 走 L0 契约，禁下层依赖上层实现。
8. **失效条件写明**：每道闸要说清「什么情况下会漏」。

---

## 三、三席分工

| 席 | 专项 | 核心问题 |
|---|---|---|
| 席 1 | 模块化与边界 | 19 模块的层归属是否按工艺分层；写集是否过宽；粒度是否合理；子公司 L0~L6 是否名副其实 |
| 席 2 | 契约与门禁 | schema v1.1 是否真约束；四道闸是否假绿；三处口径是否一致；失效条件是否写明 |
| 席 3 | 工程落地 | paths 是否实存；run/verify 能否实跑；重建后有无断链；多机并行是机制还是口号 |

---

## 四、定版前必须全绿的五道（可复跑）

```bash
python subsidiaries/cph4/tools/fleet/arch_check.py --check          # 全集团分层
python silicon-earth/tools/module_map.py --check   # 线 A 模块层
python silicon-earth/tools/slices.py --check       # 模块内切片
python silicon-earth/tools/plan_check.py           # 写集相交 / 在飞
python subsidiaries/cph4/tools/fleet/naming_check.py --staged        # 命名（暂存面）
```

2026-12-09 实测：五道 **全部 rc=0**（arch 0/0 · module_map 0/0 · slices 0/0 · plan 19 模块/在飞 1/4 · naming 0 命中）。

---

## 五、三席结论（2026-12-09 已回填）

| 席 | 结论 | 阻塞定版 | P0 | P1 | P2 |
|---|---|---|---|---|---|
| 席 1 模块化与边界 | **FAIL** | 是（P0×4） | 4 | 4 | 3 |
| 席 2 契约与门禁 | **FAIL** | 是（P0×5） | 5 | 7 | 5 |
| 席 3 工程落地 | **CONCERNS** | 是（5 条） | 2 | 6 | 3 |

**定版裁决：FAIL —— 首轮不得定版。**

### 五之二、首轮 P0 修复记录（同日）

| # | 问题（去重后） | 处置 | 证据 |
|---|---|---|---|
| 1 | engine/SiliconEarth 影子树：404 跟踪文件、与权威树 36 文件分叉、两份 schema v1.0/v1.1 并存 | 45 个镜像独有 DESIGN 文档迁入权威树 → git rm -r 404 文件 → 残留 12.8MB 移入 _attic；run_checks.ps1 改指权威树 | git ls-files 该路径 = 0；Test-Path = False |
| 2 | 权威树世界事件流缺失（events/time/state/memory/bonds 全 MISSING） | 从镜像树回灌 8 个 data 文件（含 372KB events.jsonl） | world_ops validate：人 13977 · 记忆 722 · 事件 958 · 关系 387 |
| 3 | L0 契约层零写者（CONTRACTS 无主） | m-f1 写集 = modules/m-f1-contracts/ + silicon-earth/CONTRACTS/ | module.json writes 2 条 |
| 4 | 写集普遍漏报（b4 20 / a4 62 / b3 7 / w4 6 在声明外） | 18 个模块写集补 modules/&lt;id&gt;/ 前缀；有切片的 p1/w2 撤根前缀避免与切片冲突 | slices --check 0/0、module_map --check 0/0 |
| 5 | 四道闸从未接电（只有文档在说） | pre-commit 新增 ARCH-GATES：module_map / slices / plan_check / arch_check / doc_map 五道，任一 rc≠0 即拦 | hook 实跑 rc=0 |
| 6 | 线 B 写集指向垃圾（subsidiaries/quant/bigmoney/100 = 14B 的 True；bm-c = 0B） | 待修（见 §七 欠账 A） | — |

**复验（修复后）**：module_map 0/0 · slices 0/0 · plan_check 19 模块通过 · world_ops validate 通过 · arch_check 0/0 · doc_map 35 条 0/0 · pre-commit rc=0。

---

## 六、已知留白（定版时明确带债）

1. 三个子公司（金融/自媒体/游戏）的模块目前只活在 `ARCHITECTURE-v1.json`，**尚未下沉为各自 `modules/*/module.json`** —— 因此 `slices.py` 的切片租约目前只覆盖线 A。
2. `subsidiaries/cph4/` 根上仍有较多散落 .md（`subsidiary_dirs` 只告警不拦）。
3. 本地历史为单基线（仓库重建），旧 sha 不可解析，查旧史走 `D:\FluxGroup-store\FluxGroup-clean.git`。
4. 其他机器尚未重新 clone（历史已换）。

# 命名法 v1（2026-12-09 立）

> 一件事：**一个实体只有一个正名**；别名只准出现在「退役名单」里。
> 品牌总入口 `BRAND.md`；组织归口 `subsidiaries/cph4/fleet/LINES-v1.json` 的 `org`；本章程是命名的判据。

---

## 一、为什么立这条

2026-12-09 实测：线 1「硅基宇宙」在仓库里同时有 6 个名字在用 ——

| 名字 | 出现次数 | 实际指什么 |
|---|---|---|
| `FluxVerse` | 2344 | 旧 three.js 观测城线（仓已删），不是现役产品 |
| `City3D` | 350 | 世界里的「城」这一子域，不是产品名 |
| `硅基世界` | 249 | 产品旧称 |
| `硅基城市` | 280 | 子域（城市），不是产品名 |
| `SiliconEarth` | 115 | **代码命名空间**（asmdef / C# namespace） |
| `硅基宇宙` | 11 | 正确的产品正名 |

这就是"乱"的根源：**产品名、子域名、代码命名空间、已退役旧名混在同一层说话**。

---

## 二、正名（四段式）

| 层 | 中文正名 | 英文正名 | 目录 | 仓库 |
|---|---|---|---|---|
| 集团 | 超体宇宙集团 | FLUX Group | `D:\FluxGroup` | FluxGroup |
| 线 1 | **硅基宇宙** | **Silicon Universe** | `silicon-earth/` | FluxGroup（主仓） |
| 线 2 | 子公司条线 | Subsidiary Lines | — | FluxGroup（主仓） |
| 子公司 | 金融 | FLUX Quant | `subsidiaries/quant/` | BigMoney |
| 子公司 | 自媒体 | FLUX Media | `subsidiaries/media/` + `subsidiaries/media/cangku/` | BigStream |
| 子公司 | 游戏 | FLUX Gaming | `subsidiaries/gaming/` | BigGame |
| 子公司 | CPH4 实验室 | CPH4 Labs | `subsidiaries/cph4/` | FluxGroup（主仓） |

**代码命名空间**：线 1 的 C# 命名空间与 asmdef **固定为 `SiliconEarth.*`**（改它等于全工程重编译，无收益）。这是唯一允许与英文正名不一致的一处，且只准出现在代码里。

---

## 三、线 1 的内部层级（子域，不是产品名）

```
硅基宇宙 / Silicon Universe   （产品）
├─ 世界 World          engine/      团结 URP 世界本体
├─ 内容 UGC            world/       概念/资产/规格/原型
└─ 居民 Residents      silicon-earth/life/        居民智能体（BigLife 独立仓）
    └─ 城市 City       世界内子域    （旧 City3D 线已并入，不再单列）
```

说"城市"时讲的是**世界内的城**，不是产品；说"居民"时讲的是**世界内的人**。
对外/汇报一律："硅基宇宙（Silicon Universe）"，不写 FluxVerse。

---

## 四、退役名单（新文档禁写）

| 退役名 | 替代 | 说明 |
|---|---|---|
| `FluxVerse` | 硅基宇宙 | 旧 three.js 观测城线，仓已删（466MB），仅历史文档可留 |
| `City3D` | 世界内城市 | 旧城市线名，已并入世界 |
| `硅基世界` | 硅基宇宙 | 产品旧称 |
| `硅基地球` | 硅基宇宙 | 产品旧称 |
| `Silicon World` | Silicon Universe | 英文旧称 |
| `Silicon Earth`（作产品名） | Silicon Universe | 目录/命名空间可用，产品名不用 |
| `元宙城` / `FluxCity` 等 | 未登记 | 未登记名一律禁用 |

**豁免面**（可以出现旧名）：subsidiaries/cph4/docs/AI-KB/** （知识库条目）、`subsidiaries/cph4/docs/orders-archive*`、`subsidiaries/cph4/docs/decisions*`、`subsidiaries/cph4/evolution-ledger*`、`subsidiaries/cph4/fleet/archive/**`、`_attic/**`、`silicon-earth/world/**`（历史研究件）、`subsidiaries/gaming/FluxVerse/**`（本地遗留目录）。
理由：这些是**历史记录**，改了就篡改事实。

---

## 五、命名规则（写新东西时照这个）

1. **一个实体一个正名**；别名只进退役名单。
2. **目录/文件全小写连字符**：`silicon-earth`、`big-money`；禁大写、禁中文、禁空格。
3. **仓库名用品牌全名**（BigMoney / BigStream / BigGame / FluxGroup），不用目录名。
4. **对外材料**：`FLUX Group — CPH4 Labs` 式；集团中文名 = 超体宇宙集团。
5. **新实体上线必须三处同登记**：`BRAND.md` §1 + `LINES-v1.json` 的 `org` + 该目录 README 标题。
6. **禁自造**：新增 "Big\*" 前缀名必须有令；未登记名一律按违规处理。

---

## 六、机检

```bash
python subsidiaries/cph4/tools/fleet/naming_check.py            # 一屏：全量命中分布（只报告，rc=0）
python subsidiaries/cph4/tools/fleet/naming_check.py --staged   # 只查暂存文件 → pre-commit 闸用（命中 rc=2）
python subsidiaries/cph4/tools/fleet/naming_check.py --check    # 全量扫描，命中即 rc=2（清理战役用）
python subsidiaries/cph4/tools/fleet/naming_check.py --selftest # 负控：退役表与样例必须自洽
```

**闸的边界（重要）**：`--staged` 已装进 `subsidiaries/cph4/tools/hooks/pre-commit`（NAMING-GATE）。
即：**新增/修改的文件不得使用退役名**；历史文件（政策、章程、订单存档、研究件）不重写——
改它们等于篡改事实，只做报告。

2026-12-09 基线：全量命中 1,049 处（FluxVerse 568 / 硅基世界 309 / City3D 92 / 硅基地球 80），
全部位于豁免面；活文件的增量由闸守住。

**判定口径（2026-12-09 修，闸按「新写出来的字」判，不按文件名判）**：

| 动作 | 判法 | 理由 |
|---|---|---|
| 纯移动文件（相似度 100%） | 不计 | 搬运不是新写 |
| 改路径把整行重排（`subsidiaries/cph4/x.md` → `subsidiaries/cph4/fleet/x.md`） | 按 hunk 逐行配对相减：被替换掉的那行原有几个旧名，就先抵扣几个 | 历史叙述句里的旧名不是这次写的 |
| 真新增 / 真改写的字 | 净新增的旧名 → rc 2 | 这才是闸要守的 |

实测（2026-12-09 仓库整理战役）：旧写法按整文件判 → 命中 769，全是纯移动的误报；
改按行 → 197；再加配对相减 → 0。负控五项在场（新增行用旧名必红 / 纯移动必绿 / 同行路径改写必绿 /
替换行里新塞旧名必红 / 上下文旧名不算新写），另有一次实弹负控：暂存一个写 `FluxVerse` 的新文件 → rc 2，删掉 → rc 0。

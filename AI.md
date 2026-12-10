# AI.md — FluxGroup 集团总览（正典入口）

> 任何 AI 会话 / 新机器 / 新执行体，先读本页 3 分钟建立全局认知，再深潜。
> **规则细节一律去 `subsidiaries/cph4/fleet/RULES.md`**（唯一入口）；本页只给指针与结论。
> 版本 v4.0 · 2026-12-05 重写（v3.0 的"硅基世界主营 + 五子公司"已作废）

---

## 0. 一句话

**FluxGroup = 一人（CEO）+ AI 劳动力 + 机器机队。现在只做两条线：自媒体、金融。**

- 自媒体 = 视觉内容生产。唯一在制片：**《石刻之约》**。
- 金融 = BigMoney 量化。回测 / 策略 / 数据面。
- 游戏线已退役（2026-12-03 删仓、12-04 清残留）；城市/居民/商业化域已退役。

## 1. 两条线

| 线 | 干什么 | 在哪 | 正典 |
|---|---|---|---|
| 自媒体（视觉） | 出图 → i2v → 装配 → 交付 MV | `subsidiaries/cph4/fleet/mv-album-001-jay/` + `subsidiaries/media/` | `subsidiaries/cph4/fleet/STONE/00-CANON.md` |
| 金融（量化） | 数据采集 / 回测 / 策略 / 发布 | `subsidiaries/quant/bigmoney/`（独立 git 仓） | `subsidiaries/cph4/fleet/QUANT/00-CANON.md` |

资源分工：**GPU 归自媒体，CPU 归金融**；同一时刻单卡只烧一条。

## 2. 目录（顶层唯一合法集合）

| 目录 | 是什么 | 归属 |
|---|---|---|
| `subsidiaries/cph4/` | 中枢与机队（治理/调度/记忆/审计 + STONE/QUANT 正典） | L0 |
| `subsidiaries/cph4/tools/` | 共享脚本与门禁 | L0 |
| `subsidiaries/cph4/docs/` | 令台账 / 决策 / 文档 | L0 |
| `subsidiaries/cph4/docs/AI-KB/` | 知识库 | L0 |
| `subsidiaries/media/` | 媒体素材与模型（不进 git） | 自媒体 |
| `subsidiaries/media/cangku/` | 自媒体仓管 + 仓库雷达（索引随 git；克隆体/inbox/logs 忽略） | 自媒体 |
| `subsidiaries/quant/` | BigMoney 量化仓 | 金融 |
| `silicon-earth/` | 线 A 硅基世界（engine / world / life / CONTRACTS / modules） | 线 A |
| `.codely-cli/` | AI 工具状态（会话/记忆） | L0 |

根文件：`AI.md` `CODELY.md` `NOW.md` `README.md` `REPO-MAP.md` `RULES.md` `BRAND.md`。

## 3. 机队

| 机器 | 角色 | 边界 |
|---|---|---|
| 公司生产力机 bm-a | 交付 / 世界席 / 人席 | 工作日白天让路 CEO |
| 传家宝 bm-c（本机） | 视觉 / 表现席（唯一出片位） | 16GB 显存，单卡串行 |
| 小钢炮 bm-b | 音频 / 生意席 | 8GB 显存，不跑大模型 |
| MacBook bm-m | 主控（调度/监督/裁决） | 禁批量生成 |
| 算力大脑 bm-d | 本地模型中心 | 未入网，不排卡 |

## 4. 进门三件事

```bash
git pull --ff-only
python subsidiaries/cph4/tools/fleet/prechange.py            # 同步闸，READY 才动手
powershell -File subsidiaries\cph4\tools\git-setup.ps1       # 装钩子（macOS: sh subsidiaries/cph4/tools/git-setup.sh）
```

## 5. 去哪找细节

| 想知道 | 看 |
|---|---|
| 规则（唯一入口） | `subsidiaries/cph4/fleet/RULES.md` |
| 自媒体正典 | `subsidiaries/cph4/fleet/STONE/00-CANON.md` |
| 金融正典 | `subsidiaries/cph4/fleet/QUANT/00-CANON.md` |
| 目录地图 | `REPO-MAP.md` |
| 令台账 | `subsidiaries/cph4/docs/orders.md` |
| 教训 | `subsidiaries/cph4/fleet/RETRO-V2-20261202.md` |
| CEO 意图 | `NOW.md`（人写，AI 只读） |

## 6. 三条铁律

1. **一个路径只属于一条线**，一条线同一时刻只有一个写者。
2. **重要的结论必须有机器能复算的证据**，不许"我觉得"。
3. **删除默认可回**；硬删前先证明"这是联接不是副本"。

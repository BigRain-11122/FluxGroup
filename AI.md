# AI.md — FluxGroup 集团总览（正典入口）

> 任何 AI 会话 / 新机器 / 新执行体，先读本页 3 分钟建立全局认知，再按要求深潜。
> **规则细节一律去 `cph4/fleet/RULES.md`**（唯一入口）；本页只给指针与结论。
> 版本 v3.0 · 2026-12-02 重写（v2.0 的"七条业务线 + BigHouse"已作废）

---

## 0. 一句话

**FluxGroup = 一人（CEO Jason）+ AI 劳动力 + 机器机队的控股集团。**
一条主营（硅基未来世界）+ 三个存量子公司（内容 / 量化 / 游戏）+ 一个中枢 + 一支机队。

---

## 1. 组织（四层）

| 层 | 是什么 | 位置 | 正典 |
|---|---|---|---|
| **L0 集团** | 控股与治理 | 仓库根 `D:\FluxGroup` | `cph4/fleet/RULES.md` |
| **L1 主营业务** | **硅基未来世界** | `silicon-earth/` | `silicon-earth/CHARTER.md` |
| **L2 子公司 ×3** | 内容 · 量化 · 游戏 | 见下表 | `cph4/fleet/ORG-V3-20261202.md` |
| **L3 中枢 + 机队** | 调度/记忆/审计/法务 · 机器 | `cph4/` `Tools/` | `cph4/fleet/FLEET-SPEC.md` |

---

## 2. 现在有什么（2026-12-02 实况）

| 线 | 干什么 | 在哪 | 状态 |
|---|---|---|---|
| **硅基未来世界**（主营） | 固定俯视 · 3D 渲染烘焙 2D · 团结引擎 2022.3.62t17 | `silicon-earth/` | 在飞：第一块 12m tile 已出，等工程基座 |
| 居民域 | 人口 / 户籍 / 基因 / 年轮 | `life/BigLife`（独立仓） | OSLoop 在跑 |
| 商业化域 | 归属感经济 / 定价 / 共治 | `domain/BigDomain`（独立仓） | 蓝图定稿，循环已停 |
| **BigGame 游戏** | **主项目 GimmeAll（吸嘟嘟车机）** + 8 款小游戏 | `gaming/`，代码归属 `MiniGame` 仓 | 主项目 |
| **BigStream 内容** | MV / 漫剧 / 短视频 / 账号 | `cph4/fleet/` 下内容目录 | 存量维护 |
| **BigMoney 量化** | 回测 / 策略资产 | `quant/` | 存量维护 |
| 算力 | 本地模型 / 批处理 | `compute/` | 存量 |

---

## 3. 六个站点（人从哪来、钱从哪来）

- **人从哪来**：`life/BigLife` 生产户籍 → `silicon-earth/modules/m-p1-resident` 消费个体
- **钱从哪来**：`domain/BigDomain` 蓝图 → `m-b1-output`（内容）与 `m-b4-billing`（计费）
- 数据单向，不许回写（见 `silicon-earth/DOMAINS.md`）

---

## 4. 机队（五台，按机器名说话）

| 机器 | 角色 | 边界 |
|---|---|---|
| 公司生产力机 DASHENG | 交付 / 世界席 / 人席 | 工作日白天让路 CEO |
| 传家宝 FLUXGROUP | 视觉 / 表现席（唯一出片位） | 内存 <8G 不派 |
| 小钢炮 BIGMONEY | 音频 / 生意席 | 8G 显存，不跑大模型 |
| MacBook | 主控（调度/监督/裁决） | 禁批量生成 |
| 算力大脑 3×V100 | 本地模型中心 | 未入网，不排卡 |

---

## 5. 进门三件事（缺一不许干活）

```bash
git pull --ff-only
python Tools/fleet/prechange.py            # 同步闸，READY 才动手
powershell -File Tools\git-setup.ps1       # 装钩子（macOS: sh Tools/git-setup.sh）
```

---

## 6. 去哪找细节

| 想知道 | 看 |
|---|---|
| 规则（唯一入口） | `cph4/fleet/RULES.md` |
| 条线与写者 | `cph4/fleet/LINES-v1.json` |
| 文件放哪 / 能不能进 git | `cph4/fleet/FILE-MANAGEMENT-v1.md` |
| 目录地图 | `REPO-MAP.md` |
| 组织与产线 | `cph4/fleet/ORG-V3-20261202.md` |
| 令台账 | `docs/orders.md` |
| 教训 | `cph4/fleet/RETRO-V2-20261202.md` |
| CEO 意图 | `NOW.md`（人写，AI 只读） |

---

## 7. 三条铁律

1. **一个路径只属于一条线**，一条线同一时刻只有一个写者。
2. **重要的结论必须有机器能复算的证据**，不许"我觉得"。
3. **删除默认可回**；硬删前先证明"这是联接不是副本"。

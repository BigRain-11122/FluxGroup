# 自媒体仓管（cangku · 归 FLUX Media）

> 架构：`subsidiaries/cph4/fleet/ARCHITECTURE-v1.json`（本子公司 L0~L6 层与写集；机检 `subsidiaries/cph4/tools/fleet/arch_check.py`；人读 `subsidiaries/cph4/fleet/ARCHITECTURE-v1.md`）

> 立：2026-12-05（CEO 令「建立仓库雷达，你管理好自媒体公司 cangku，在 flux 下面」）
> 位置：`K:\Fluxgroup\cangku`（与 `FluxGroup` 平级；不进 git，索引在 `INDEX.json`）
> 归属：自媒体线（视觉生产）。金融线的依赖不进来（走 `subsidiaries/quant/bigmoney` 自己管）。

---

## 一、这里放什么

| 类型 | 例子 | 规则 |
|---|---|---|
| **第三方开源仓库**（克隆） | ComfyUI 节点、训练器、剪辑桥 | 放 `repos/<owner>__<name>/`，只读使用，不改上游 |
| **内部产线工具**（指针） | `subsidiaries/cph4/tools/selfsubsidiaries/media/*`、`subsidiaries/cph4/tools/kf_*.py` | 不复制，只在 `INDEX.json` 登记指针 |
| **候选（待评估）** | 雷达每日扫出的仓库 | 放 `inbox/`，评估后才进 `repos/` |
| **模型权重** | 不进来 | 权重在 `D:\ComfyUI\models` 或 `.tools/models`，这里只记来源 URL |

## 二、命名与落位

```
subsidiaries\media\cangku\
├── README.md          本文件（总则）
├── RADAR.md           雷达手册（检索式 / 评分 / 入库）
├── INDEX.json         机读清单（唯一事实源）
├── repos\             第三方仓库克隆（<owner>__<name>\）
├── inbox\             雷达候选（radar-YYYYMMDD.json）
└── logs\              扫描日志
```

## 三、入库四道门（缺一不进 `repos/`）

1. **许可**：MIT / Apache-2.0 / BSD 可直接用；GPL/AGPL 只作工具环境、不进交付链；无许可 = 不收。
2. **活跃**：近 90 天有提交或发布；star 数与领域匹配（自媒体域一般 ≥200，专项工具可放宽）。
3. **契合**：解决《石刻之约》或自媒体线一个真实问题（出图 / i2v / 一致性 / 剪辑 / 字幕 / 音画 / 超分）。
4. **可跑**：在本机（RTX 3070 16GB / Win）能装能跑；装不上要留判负原因。

## 四、退役与体积

- 单仓 >5GB 的不克隆，只登记 URL + 用法。
- 半年未用、且不在 `INDEX.json` 的 `active` 列表 → 移出 `repos/`（先登记退役原因）。
- 任何仓不得把模型权重放进 git。

## 五、与集团雷达的关系（不重复立法）

- 集团级雷达正典：`FluxGroup/subsidiaries/cph4/fleet/github-radar.md`（三源 / 五门 / 日频扫 / 72h 深研）。
- 本库的 `RADAR.md` 只做**自媒体域实现**：检索式、评分、落点。判据冲突时以集团正典为准。


## 目录角色（SUBSIDIARY-DIRS-v1）

| 槽位 | 路径 |
|---|---|
| docs | README.md / INDEX.json / RADAR.md / RADAR-LOG.md |
| work | repos/（克隆体，gitignored） |
| out | inbox/ logs/（本地，gitignored） |

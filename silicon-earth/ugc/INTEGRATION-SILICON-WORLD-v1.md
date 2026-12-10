# 接入硅基世界 v1（UGC → FluxVerse）

> 2026-12-03 · 依据 `work/research/SILICON-WORLD-CONTEXT-v1.md`（对 main@5550037 的通读）
> 原则：**只做零冲突接入，不动 CityWeb 本体**。凡是需要改城市渲染/资产禁令的事，全部留待拍板（见 §5）。

---

## 1. 接入面：三条，全部落在"数据"层

| # | 接缝 | 我们的产物 | 世界的消费方 | 状态 |
|---|---|---|---|---|
| 1 | **分区** | `plot.schema.json` 新增可选 `zone`（subsidiaries/gaming/subsidiaries/quant/subsidiaries/media/lab/core） | `world-state.json` 的 `zones[]` | ✅ 已加（只增不减，缺省不校验） |
| 2 | **事件** | `tools/emit-world-events.mjs` | `world/world-events-YYYYMMDD.jsonl` → 事件路由器 | ✅ 已通 |
| 3 | **参观面** | `tools/export-city-plots.mjs` | `world-public/city-plots.json`（同 `city-snapshot.json` 风格） | ✅ 已通 |

## 2. 事件映射（不新增事件族）

| UGC 事实 | 事件类型（协议 v0.1 已有） | 城市表现（由城方决定） |
|---|---|---|
| 地块通过机检 | `GATE_PASS` | 光门放行粒子 |
| 地块未过机检 | `GATE_BLOCK` | 红脉冲拦截 |
| 上世候选（等审阅） | `DEPLOY` | 建筑点亮旋转 |
| 一个区全部通过 | `LINE_OPEN` | 分区轮廓逐层点亮 |
| 提交/年轮 | `COMMIT`（沿用世界仓既有映射） | 信使奔向脑塔 |

行格式严格对齐协议：`{ts_utc,type,actor,repo,zone,summary,data?}`。

## 3. 参观面脱敏（协议 §六）

`city-plots.json` 只出白名单字段：

```json
{"id","zone","origin","tiles","status","activity","counts":{"items","kinds","rooms"}}
```

**不含** `content`、`author.name`、留言正文、房间家具明细。
`activity = min(1, items/120)`，供城市窗灯/热力用，不泄露具体内容。

## 4. 怎么跑

```bash
cd silicon-earth/world/ugc
node cli/gen-region.mjs --seed 42 --cols 4 --rows 4 --out tmp/r42 --check
node tools/emit-world-events.mjs --plots tmp/r42 --zone gaming --dry   # 先看
node tools/emit-world-events.mjs --plots tmp/r42 --zone gaming         # 追加到 world/world-events-<日期>.jsonl
node tools/export-city-plots.mjs --plots tmp/r42 --zone gaming         # 写 world-public/city-plots.json
```

`--plots` 目录里有 `manifest.json` 时，**只读清单内的文件**（防旧批次把块数算重——实测踩过：4×4 目录里残留上次 8×8 的 64 块）。

## 5. 明确没做的（等拍板，别偷偷做）

| 事 | 为什么不做 |
|---|---|
| 把体素图集接进 CityWeb | 城方路线「轻量化=正身，**禁接外部模型资产**」——接进去就是违反现行令 |
| 改城市相机/风格 | 城是 56° 视角 + 1 号高清赛博像素（09-23 定案）；我们资产是另一套，需一句话统一 |
| 换渲染底盘到团结 | 11-26 令已切 three.js；UGC 侧用团结只作为"资产导出目标"，不反过来改城 |
| 自造分发通道 | 上线件必须走 `world-public/*` 白名单投影，别另开 manifest 体系 |

## 6. 验证

- `test/unit/world-integration.mjs`（13 断言）：事件字段/类型/zone 枚举、坏地块必出 `GATE_BLOCK`、
  参观面无 `content`/`author`、`activity` 在 0..1、投影与直接机检口径一致。
- 实测：4×4 生成 → 16 条 `GATE_PASS` + 16 条 `DEPLOY` + 1 条 `LINE_OPEN`；`city-plots.json` 16 块，
  首块字段恰为 `id,zone,origin,tiles,status,activity,counts`。

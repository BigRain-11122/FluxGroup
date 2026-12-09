# 订单入口（B26 第 2 步）

一张订单只有一个入口 `src/entry.py:place()`；居民自己决定、真人操作、受托代理都走它，
定价 / 授权 / 库存 / 钱包 / 幂等一律回 `src/ledger.py`（不复制第二份结算逻辑）。

## 三个函数

```python
place(actor, shop_id, lines, request_id, day, authorization=None)
# actor: {"kind": "resident|player|agent", "id": ...} 或裸 id（P#### / player-* / agent-*）
# 返回 ledger.place_order 的结算 JSON（fulfilled / refused；重放带 replay=true）

from_intent(person, shop_id, day, request_id)
# person: {"id": "P0101", "intent": "recharge", ...}（本人一条意图）
# 成功 → 下单用的 order（契约字段 + settlement 回执；order["id"] 为账本单号）
# 跳过 → None（没货 / 没钱 / 没身份 / 没这家店），理由串在 from_intent.last_reason，不抛异常

from_player(player_id, shop_id, lines, request_id, day, authorization)
# authorization: {"kind": "owner|partner|delegate|self", "ref": "..."}
# 缺授权 → 契约形状的 refused 回执（UNAUTHORIZED），账本一个字节都不动
# 带授权 → 与居民同一条 place() 结算路径
```

## 单号与账本

- 单号续号 `O####`：取账本里最大号 +1；同一 `request_id` 重放沿用原单号，不烧新号、不生成第二张单。
- 写 `data/ledger-state.json`；单写者锁沿用 `ledger.acquire()/release()`，锁内**重读**账本再结算。
- 账本不存在时按 `day` 从 `data/seed.json` 立账（与 `billing.py init` 同构）。
- 返回的 `settlement` 是回执附件，**不写进账本**；账本里只有契约定义字段。

## 居民意图 → 买什么

`plan_intent()` 先按意图文本挑候选 sku，再落到「本店有货 + 他买得起」：

| 意图关键词 | 候选（按偏好顺序） |
|---|---|
| recharge / 算力 / 带宽 / 断电 / 灯 / 亮 / 换点 | lamp-bulb → cable-10m → wrench |
| work / 活 / 干活 / 修 / 工具 | wrench → toolbox → cable-10m |
| unfinished / 未了 / 推进 / 协议 / 写 / 记 | cable-10m → lamp-bulb → wrench |
| help / 帮 / 邻居 / 照料 / 街道 | wrench → lamp-bulb |
| repay / 人情 / 还 | wrench → lamp-bulb |
| seek_company / 陪 / 找人 | lamp-bulb |

- 没命中意图：按本店**现价由低到高**挑有货且买得起的。
- 数量 1–2：库存 ≥2 且余额够两份才买 2。
- 库存与余额读**当前账本**（不是 seed 期初），所以连买几次会真的买空。
- 没货 / 没钱 → **不下单、不落账**，只给理由串（"买不起：余额 0，本店最便宜的 toolbox 单价 60"）。

## 不做的事

- 不读世界事件写账（居民意图是人的决定，订单是账，二者不经事件流）。
- 不接真实收款、不带价格、不收跨日单、不写 `events.jsonl` —— 与 `MODULE.md` 边界一致。
- 不做退款/取消（本阶段只有 fulfilled / refused）。

## 手工验一张

```
python modules/m-b4-billing/src/entry.py intent --person P0101 --shop S01 \
    --request-id demo-order-0001 --day 1 --intent "去换点算力"
python modules/m-b4-billing/src/entry.py place --actor player:player-01 --shop S01 \
    --line wrench:1 --request-id demo-order-0002 --day 1 --auth delegate:chat-2026-12-05
python modules/m-b4-billing/src/entry.py verify
```

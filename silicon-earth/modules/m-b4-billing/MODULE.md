# m-b4-billing · 结算与定价

- **域**：生意
- **状态**：building（ORDER-ENTRY v0.1，2026-12-05：账本已有唯一入口——居民决定与真人操作走同一条 `place()` 结算；PRICING v0.1，2026-12-05：看免费/动收费已成机读界线；尚未接前端/居民主循环）
- **owner**：商业席
- **职责**：世界内订单的定价与结算。一张订单进来，按**价目表**算出金额，一次性改动库存与钱包，并把结果留档；拒绝也要留档。订单只有一个入口：`src/entry.py` 的 `place()`，居民/真人/代理都走它。**定价分界**另成机读规则（`data/pricing.json` + `src/pricing.py`）：看免费、动收费，先判动作再谈结算。
- **输入**：订单（`CONTRACTS/order.schema.json` draft）、`data/seed.json`（价目/库存/授权名单/期初钱包）、`data/pricing.json`（free/charged 定价分界）、世界日（`m-w2-clock`）、居民意图（`person.intent`）
- **输出**：`data/ledger-state.json`（订单/明细/库存/钱包/店铺收入）+ 一行结算 JSON + 动作判定（free/charged/unknown）与误收违例清单
- **怎么跑**：
  ```
  python modules/m-b4-billing/billing.py init                       # 从 seed 建账本（缺省取世界日）
  python modules/m-b4-billing/billing.py order --file <订单.json>    # 成交 rc=0 / 拒绝 rc=3
  python modules/m-b4-billing/billing.py report [--shop S01]
  python modules/m-b4-billing/billing.py verify                     # 四条不变量机检

  # 唯一入口（B26 第 2 步）：居民决定 / 真人操作
  python modules/m-b4-billing/src/entry.py intent --person P0101 --shop S01 \
      --request-id demo-order-0001 --day 1 --intent "去换点算力"
  python modules/m-b4-billing/src/entry.py place --actor player:player-01 --shop S01 \
      --line wrench:1 --request-id demo-order-0002 --day 1 --auth delegate:chat-2026-12-05

  # 定价分界（机器可查）：判一条动作 / 规则自检 / 账本误收检测
  python modules/m-b4-billing/src/pricing.py classify view_resident
  python modules/m-b4-billing/src/pricing.py audit
  python modules/m-b4-billing/src/pricing.py check
  ```
- **怎么验**：`python modules/m-b4-billing/tests/run_all.py`（`test_ledger.py` 24 项四条不变量 + `test_order_entry.py` 25 项统一入口 + `test_pricing.py` 38 项定价分界，全绿 rc=0）
- **下一步**：把定价分界接到「人」上——调用方先 `pricing.classify` 判 free/charged（unknown 按 free 打标），charged 再走 `place()`；居民主循环用 `from_intent` 把当日意图变成真的采购；之后才谈平台收款（现实收费另立项）

## 四条不变量（`verify` 机检，写死在代码里）

1. **幂等**：同一 `request_id` 重复提交只产生一次效果，返回首次结果（`replay=true`）；被拒的单重放仍是同一条拒绝，不许重试成成交。
2. **不越权**：下单人必须在店铺授权名单里（`resident`/`player`/`agent` 一视同仁）；真人/代理还须给出 `authorization.kind/ref`。
3. **不超卖、不透支**：任一 sku 库存不足即整单拒绝（不做部分成交）；钱包不足即拒绝；库存与钱包永不为负。
4. **钱对得上**：每条明细 `金额=单价×数量`；店铺收入=其全部明细之和；钱包=期初−本人全部支出。

## 定价分界（`data/pricing.json` + `src/pricing.py`）

一句话判据：

> 看别人的世界免费；让世界为你保存/生成/持续占用资源才收费

- **free（5 条，永不收费，每条带 reason）**：查看居民、看记忆链、看周卡日报、看自己钱包、走街区。
- **charged（4 条，unit=world-credit，每条带计价方式与示例价）**：下单买货（per_unit）、托管世界（per_day）、定制档案/年鉴（fixed）、创作者算力（per_unit）。
- **未登记动作**：`classify` 返回 `kind="unknown"`，**默认按 free 处理并打标**（`chargeable=false` / `flagged=true`）——宁可少收，不可误收。
- **误收检测**：`check_ledger(state)` 扫账本全部成交，free 动作只要扣了钱就记一条违例（返回列表，空=干净）。
- **三条红线**：写进 `red_lines` / `forbidden_actions`（禁炒地、禁包装溢价叙事、共治权永不出售），`tests/test_pricing.py` 与 `DOMAINS.md §四` 逐条比对。

```python
classify(action, rules=None)   # {"kind": "free|charged|unknown", "why": ..., "price": ...}
check_ledger(state, rules=None)  # [{"entry_id", "order_id", "action", "amount", "why"}, ...]
```

## 边界（不做的事，写在契约里）

- 只结算世界内货币 **world-credit**。**不接真实收款、不接平台账号、不算创作者分账**——现实收费按 `DOMAINS.md §四` 另立项，合规阶段门控不变。
- **订单不改世界事件流**：世界内订单是账，不是事件；需要叙事时由 `m-b1-output` 从账本读，不反向写入（DOMAINS：订单和打赏不生成正式世界操作）。
- **订单不能自带价格**：单价只取价目表；契约 `additionalProperties:false`，夹带 `total` 这类字段直接 `BAD_ORDER`。
- **不收跨日单**：订单 `day` 必须等于结算日，防离线补单改写历史。
- **取消/退款不预留空状态**：本阶段只有 `fulfilled`/`refused`；真实收款立项后再加，不为将来留空壳。

## 文件

| 文件 | 作用 |
|---|---|
| `billing.py` | CLI 壳（参数交给 `src/ledger.py`，实现只一份） |
| `src/ledger.py` | 定价、授权、库存、钱包、明细、`verify_state` 四条不变量 |
| `src/entry.py` | **唯一入口**：`place()` / `from_intent()` / `from_player()`（单号续号、写账本、锁内重读，逻辑仍交 ledger） |
| `subsidiaries/cph4/docs/order-entry.md` | 入口说明：三个函数签名、意图→候选表、跳过理由、不做的事 |
| `data/seed.json` | 隔离样本：价目 4 项 / 2 家店 / 授权名单 / 期初钱包 |
| `data/pricing.json` | **定价分界**：free 5 条 / charged 4 条 / `boundary_rule` 机读映射 / 三条红线与禁止项 |
| `src/pricing.py` | 判定器：`classify(action)` → free/charged/unknown（unknown 默认 free 打标）；`check_ledger(state)` → free 动作被收费的违例；`audit_rules()` + CLI |
| `tests/test_pricing.py` | 38 项定价分界验收（free 逐个遍历、charged 带价、unknown 不崩、误收必报、三红线不冲突、确定性） |
| `samples/orders/*.json` | 11 张样本单：成交、真人带授权、缺货、越权、余额不足、幂等重放、跨日、夹带价格 |
| `tests/test_ledger.py` | 23 项账本验收（临时副本里跑真实 CLI） |
| `tests/test_order_entry.py` | 25 项入口验收（居民决定 / 真人授权 / 同一条 place / 跨日 / 不写事件流） |
| `tests/run_all.py` | 两道闸一起跑（`module.json` 的 verify 指向这里） |

## 不许做

- 不改其他模块目录
- 不私改 `CONTRACTS/`（本模块的 `order.schema.json` 是 draft，评审后才转正）
- 不接真实支付通道、不写平台账号、不产生真实资金流
- 不把订单写进 `events.jsonl`

## 交接

改完请更新 `module.json` 的 `status` 与 `next`，并在交付里写：改了哪些文件、怎么跑、输出长什么样。

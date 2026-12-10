# m-b4-billing · 结算与定价

> 本文件由 `silicon-earth/tools/gen_module_canon.py` 从同目录 `module.json` 生成，**禁手改**。
> 改内容：先改 `module.json`，再跑 `python silicon-earth/tools/gen_module_canon.py`。

## 一、我是谁

世界内订单的定价与结算：订单→库存/钱包一次性变动，幂等、授权、不超卖不透支、账实相符；居民决定与真人操作走同一个入口 place()（只结算 world-credit，不接真实收款）。定价分界：看免费、动收费，成机读规则（data/pricing.json + src/pricing.py）

层 **L6 · 商业**　域 生意　状态 **building**　owner **生意席**

## 二、我能改哪些目录（写集，硬边界）

- `modules/m-b4-billing/`
- `modules/m-b4-billing/data/`

未列出的目录一律不许改；要改先领租约，或开 worktree 后交集成席合。

## 三、我读谁的

- `modules/m-w2-clock/data/time.json`

## 四、产出与验收

- 产出：账本 data/ledger-state.json（订单/明细/库存/钱包/店铺收入）+ 一行结算 JSON + 动作判定（free/charged/unknown）与误收违例清单
- 跑法：`python modules/m-b4-billing/billing.py init && python modules/m-b4-billing/src/entry.py intent --person P0101 --shop S01 --request-id demo-order-0001 --day 1 --intent 去换点算力 && python modules/m-b4-billing/src/pricing.py audit`
- 验收：`python modules/m-b4-billing/tests/run_all.py`

## 五、依赖的契约（改契约先改 L0）

- `CONTRACTS/order.schema.json`
- `CONTRACTS/world.schema.json`
- `CONTRACTS/module.schema.json`

## 六、禁做

不得修改其他模块目录；不得私改契约；不得接真实收款/平台账号/创作者分账；订单不得写入世界事件流；订单不得自带价格；居民决定不得绕过 place() 直接写账

## 七、下一步

把定价分界接到人和前端：调用方先 pricing.classify 判 free/charged（unknown 按 free 打标），charged 再走 place() 结算；随后才谈现实收款（另立项）

## 八、提交规矩

1. 按路径提交：只 add 本模块 writes 里的路径；禁裸 git add -A。
2. 一分支一推送者；不同时开两个 engine 实例。
3. 推前跑闸：module_map / slices / plan_check / world_health / arch_check / doc_map / naming / canon_check。
4. 推后验 rev-list 左右计数必须 0 0。

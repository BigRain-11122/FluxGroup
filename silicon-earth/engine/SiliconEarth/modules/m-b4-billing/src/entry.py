# -*- coding: utf-8 -*-
"""m-b4-billing · 订单唯一入口（B26 第 2 步，2026-12-05）

一张订单只有一个入口 **place()**：
  居民自己决定  → from_intent(person, shop_id, day, request_id)
  真人操作      → from_player(player_id, shop_id, lines, request_id, day, authorization)
  受托代理      → place({"kind": "agent", "id": ...}, ..., authorization={"kind": ..., "ref": ...})

定价、授权、库存、钱包、幂等全部交回 `src/ledger.py`（本文件不复制任何结算逻辑）：
  - 价目 / 店铺授权 / 期初钱包只从 `data/seed.json` 取（ledger 用的同一份）
  - 订单号续号 O####，订单写进 `data/ledger-state.json`，单写者锁用 ledger.acquire / release
  - 结算调 `ledger.place_order`，返回它的结算 JSON（成交/拒绝都原样透出，不改判）

边界同 MODULE.md：只 world-credit、不接真实收款、不写 events.jsonl、订单不带价格、不收跨日单。
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import ledger  # noqa: E402  （同目录；定价/授权/结算只此一份）

OID = re.compile(r"^O(\d{4,})$")
KINDS = ("resident", "player", "agent")

# 居民意图 → 想买的货（只给偏好顺序，有货没货/买不买得起由店铺与钱包决定）
INTENT_RULES = (
    (("recharge", "算力", "带宽", "断电", "灯", "亮", "换点"), ("lamp-bulb", "cable-10m", "wrench")),
    (("work", "活儿", "活", "干活", "修", "repair", "工具"), ("wrench", "toolbox", "cable-10m")),
    (("unfinished", "未了", "推进", "协议", "写", "记"), ("cable-10m", "lamp-bulb", "wrench")),
    (("help", "帮", "邻居", "照料", "street", "街道"), ("wrench", "lamp-bulb")),
    (("repay", "人情", "还"), ("wrench", "lamp-bulb")),
    (("seek_company", "陪", "待一会儿", "待一会", "找人"), ("lamp-bulb",)),
)


# ---------------------------------------------------------------- 身份 / 单号
def _norm_actor(actor):
    """把 actor 归一成契约形状 {kind, id}；裸 id 按前缀认身份（P####/player-/agent-）。"""
    if isinstance(actor, dict):
        kind, aid = actor.get("kind"), actor.get("id")
        for extra in ("person_id", "player_id"):
            if not aid and actor.get(extra):
                aid = actor[extra]
    elif isinstance(actor, str):
        aid = actor
        kind = ("player" if actor.startswith("player-")
                else "agent" if actor.startswith("agent-") else "resident")
    else:
        kind, aid = None, None
    if kind not in KINDS:
        kind = kind if isinstance(kind, str) and kind.strip() else "resident"
    return {"kind": kind.strip(), "id": aid if isinstance(aid, str) else ""}


def _order_id_for(state, request_id):
    """续号 O####；同一 request_id 重放沿用原单号（不烧新号、不生成第二张单）。"""
    prior = (state.get("by_request") or {}).get(request_id)
    if prior in (state.get("orders") or {}):
        return prior
    n = 0
    for oid in (state.get("orders") or {}):
        m = OID.match(str(oid))
        if m:
            n = max(n, int(m.group(1)))
    return "O%04d" % (n + 1)


# ---------------------------------------------------------------- 统一入口
def place(actor, shop_id, lines, request_id, day, authorization=None):
    """唯一的下单入口：居民 / 真人 / 代理都走这里，结算只发生一次。

    返回 ledger.place_order 的结算 JSON（status=fulfilled|refused；重放带 replay=true）。
    账本不存在时按 day 从 seed 立账（期初钱包/库存来自 seed，与 billing.py init 同构）。
    """
    seed = ledger.load(ledger.SEED)
    if seed is None:
        raise FileNotFoundError("缺 data/seed.json：价目 / 库存 / 授权 / 期初钱包")

    state_before = ledger.load(ledger.STATE)
    if day is None:
        day = int((state_before or {}).get("day", 1))
    day = int(day)
    rid = (request_id or "").strip() if isinstance(request_id, str) else ""
    given = lines if isinstance(lines, list) else []

    order = {
        "day": day,
        "shop_id": shop_id,
        "request_id": rid,
        "actor": _norm_actor(actor),
        # 明细只留契约字段（sku/qty）：价格一律取价目表，入口不接收任何价格入参
        "lines": [{"sku": (x or {}).get("sku"), "qty": (x or {}).get("qty")}
                  for x in given if isinstance(x, dict)],
    }
    if authorization is not None:
        order["authorization"] = authorization

    token = ledger.acquire()
    if not token:
        raise RuntimeError("另一个结算进程正在写账本（%s 存在），本次不结算" % ledger.LOCK)
    try:
        state = ledger.load(ledger.STATE)          # 锁内重读：单写者的关键一步
        if state is None:
            state = ledger.init_state(seed, day if day >= 1 else 1)
        order["id"] = _order_id_for(state, rid)
        state, settle = ledger.place_order(state, order, seed)
        ledger.dump(ledger.STATE, state)
    finally:
        ledger.release(token)
    return settle


# ---------------------------------------------------------------- 居民侧：决定 → 下单
def _intent_text(person):
    """取居民今天的意图文本：intent/need/action/behavior 任一，或未了的事/角色。"""
    if not isinstance(person, dict):
        return ""
    for key in ("intent", "need", "action", "behavior"):
        v = person.get(key)
        if isinstance(v, str) and v.strip():
            return v.strip()
        if isinstance(v, dict):
            for k in ("kind", "type", "what", "text"):
                if isinstance(v.get(k), str) and v[k].strip():
                    return v[k].strip()
    return " ".join(str(person.get(k) or "") for k in ("unfinished", "role", "called"))


def _preferred_skus(text):
    """意图文本 → 候选 sku 偏好顺序（没命中就给空表，由 plan_intent 兜底按价目挑）。"""
    low = (text or "").lower()
    for keys, skus in INTENT_RULES:
        if any(k.lower() in low for k in keys):
            return list(skus)
    return []


def _wallet_of(person_id, seed):
    """当前钱包：有账本读账本，没账本就取 seed 期初（与 place() 立账口径一致）。"""
    state = ledger.load(ledger.STATE)
    if state is None:
        return int((seed.get("wallets") or {}).get(person_id, 0))
    return int((state.get("wallets") or {}).get(person_id, 0))


def _stock_of(shop_id, seed):
    """当前库存：有账本读账本（成交会扣），没账本就取 seed 期初。"""
    state = ledger.load(ledger.STATE)
    if state is not None:
        s = (state.get("shops") or {}).get(shop_id)
        if s is not None:
            return {k: int(v) for k, v in (s.get("stock") or {}).items()}
    return {k: int(v) for k, v in ((seed.get("shops") or {}).get(shop_id, {}).get("stock") or {}).items()}


def plan_intent(person, shop_id, day, request_id):
    """把一条居民意图翻成一次采购计划（纯规划，不写账本）。

    返回 (order, None) 或 (None, 理由)：没货 / 买不起 就不下单，理由串说明为什么。
    挑选规则：本店有货、他买得起的第一个候选 sku；数量 1–2（库存与余额都够才买 2）。
    """
    pid = person.get("id") if isinstance(person, dict) else (person if isinstance(person, str) else None)
    if not pid:
        return None, "没有居民身份（person.id 缺失），不知道谁去买"
    seed = ledger.load(ledger.SEED)
    if seed is None:
        return None, "缺 data/seed.json：价目 / 库存 / 授权"
    prices = seed.get("prices") or {}
    shop = (seed.get("shops") or {}).get(shop_id)
    if not shop:
        return None, "本城没有这家店：%s" % shop_id
    stock = _stock_of(shop_id, seed)
    wallet = _wallet_of(pid, seed)

    text = _intent_text(person)
    preferred = [s for s in _preferred_skus(text) if s in prices]
    cheaper_first = sorted((s for s in stock if s in prices),
                           key=lambda s: int((prices.get(s) or {}).get("unit_price", 10 ** 9)))
    candidates = preferred + [s for s in cheaper_first if s not in preferred]

    in_stock = [s for s in candidates if stock.get(s, 0) > 0]
    if not in_stock:
        return None, ("本店 %s 没有他要的东西（意图=%r；候选=%s；现存=%s）"
                      % (shop_id, text[:24], "/".join(candidates) or "无",
                         "、".join("%s=%d" % (k, v) for k, v in sorted(stock.items())) or "全空"))
    cheapest = min(in_stock, key=lambda s: int((prices.get(s) or {}).get("unit_price", 10 ** 9)))
    unit = int((prices.get(cheapest) or {}).get("unit_price", 0))
    if wallet < unit:
        return None, "买不起：余额 %d，本店最便宜的 %s 单价 %d（不赊账、不透支）" % (wallet, cheapest, unit)

    pick = next(s for s in in_stock if int((prices.get(s) or {}).get("unit_price", 0)) <= wallet)
    price = int((prices.get(pick) or {}).get("unit_price", 0))
    qty = 2 if stock.get(pick, 0) >= 2 and wallet >= price * 2 else 1

    if day is None:
        day = int((ledger.load(ledger.STATE) or {}).get("day", 1))
    order = {
        "id": None,   # 由 place() 续号后回填
        "day": int(day),
        "shop_id": shop_id,
        "request_id": request_id,
        "actor": {"kind": "resident", "id": pid},
        "lines": [{"sku": pick, "qty": qty}],
    }
    return order, None


def from_intent(person, shop_id, day, request_id):
    """居民的一条意图（"去换点算力 / 找点活干"）→ 一次可结算的采购。

    成功：返回下单用的 order（contract 字段 + `settlement` 回执），order["id"] 为账本单号。
    跳过：返回 None（没货 / 没钱 / 没身份），理由串见 from_intent.last_reason —— 不抛异常。
    被店家拒（如未在授权名单）不算跳过：照样落账，order["settlement"]["status"] == "refused"。
    """
    order, reason = plan_intent(person, shop_id, day, request_id)
    if order is None:
        from_intent.last_reason = reason
        return None

    settle = place(order["actor"], shop_id, order["lines"], request_id, day)
    order["id"] = settle.get("order_id")
    order["settlement"] = settle          # 回执附件：不写进账本（账本里只有契约字段）
    from_intent.last_reason = None if settle.get("status") == "fulfilled" \
        else (settle.get("reason") or {}).get("message")
    return order


from_intent.last_reason = None            # 最近一次跳过的理由（None=没跳过）


# ---------------------------------------------------------------- 真人侧：操作 → 下单
def from_player(player_id, shop_id, lines, request_id, day, authorization):
    """真人操作入口：必须带 authorization.kind/ref；缺授权直接拒（UNAUTHORIZED，不落账）。

    带授权：与居民同一条 place() 结算路径，返回结算 JSON。
    缺授权：返回契约形状的拒绝回执（status=refused），账本一个字节都不动。
    """
    auth = authorization if isinstance(authorization, dict) else {}
    ref = auth.get("ref")
    if auth.get("kind") not in ledger.AUTH_KINDS or not isinstance(ref, str) or not ref.strip():
        return {
            "order_id": "O0000",
            "request_id": request_id if isinstance(request_id, str) else "-",
            "status": "refused",
            "day": int(day) if isinstance(day, int) and day >= 1 else 1,
            "shop_id": shop_id,
            "actor": {"kind": "player", "id": player_id},
            "currency": ledger.CURRENCY,
            "total": 0,
            "reason": {"code": "UNAUTHORIZED",
                       "message": "真人下单必须给出 authorization.kind/ref；未授权不落账"},
        }
    return place({"kind": "player", "id": player_id}, shop_id, lines, request_id, day, auth)


# ---------------------------------------------------------------- 自检 / 演示
def verify():
    """读当前账本跑 ledger.verify_state（四条不变量）；返回问题清单。"""
    state = ledger.load(ledger.STATE)
    if state is None:
        return ["还没有账本（data/ledger-state.json）"]
    return ledger.verify_state(state)


def _cli(argv):
    """最小命令行：只为手工验一张单，逻辑全在 place()。

    python src/entry.py place --actor resident:P0101 --shop S01 --line wrench:1 --request-id demo-order-0001 --day 1
    python src/entry.py intent --person P0101 --shop S01 --request-id demo-order-0002 --day 1
    python src/entry.py verify
    """
    import argparse
    import json

    ap = argparse.ArgumentParser(description="m-b4-billing · 订单唯一入口")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("place")
    p.add_argument("--actor", required=True, help="kind:id，例如 resident:P0101 / player:player-01")
    p.add_argument("--shop", required=True)
    p.add_argument("--line", action="append", dest="lines", required=True, help="sku:qty，可给多次")
    p.add_argument("--request-id", required=True)
    p.add_argument("--day", type=int, required=True)
    p.add_argument("--auth", default=None, help="kind:ref，真人/代理必填")
    i = sub.add_parser("intent")
    i.add_argument("--person", required=True)
    i.add_argument("--shop", required=True)
    i.add_argument("--request-id", required=True)
    i.add_argument("--day", type=int, required=True)
    i.add_argument("--intent", default=None, help="意图文本，缺省读居民数据里的意图")
    sub.add_parser("verify")
    args = ap.parse_args(argv)

    if args.cmd == "verify":
        problems = verify()
        for x in problems:
            print("✗ " + x)
        print("✓ 四条不变量全过" if not problems else "结论：%d 处不一致" % len(problems))
        return 0 if not problems else 1

    if args.cmd == "place":
        kind, _, aid = args.actor.partition(":")
        auth = None
        if args.auth:
            ak, _, ar = args.auth.partition(":")
            auth = {"kind": ak, "ref": ar}
        lines = []
        for item in args.lines:
            sku, _, qty = item.partition(":")
            lines.append({"sku": sku, "qty": int(qty or 1)})
        settle = place({"kind": kind, "id": aid}, args.shop, lines, args.request_id, args.day, auth)
        print(json.dumps(settle, ensure_ascii=False))
        return 0 if settle.get("status") == "fulfilled" else 3

    person = {"id": args.person}
    if args.intent:
        person["intent"] = args.intent
    order = from_intent(person, args.shop, args.day, args.request_id)
    if order is None:
        print(json.dumps({"status": "skipped", "reason": from_intent.last_reason}, ensure_ascii=False))
        return 3
    print(json.dumps(order["settlement"], ensure_ascii=False))
    return 0 if order["settlement"].get("status") == "fulfilled" else 3


if __name__ == "__main__":
    sys.exit(_cli(sys.argv[1:]))

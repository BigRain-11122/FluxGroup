# -*- coding: utf-8 -*-
"""m-b4-billing · 世界内订单结算（ORDER-SETTLE v0.1，2026-12-04）

契约=CONTRACTS/order.schema.json（draft）；设计=DOMAINS.md §四（商业化域）+ ROADMAP 第 2 阶段「订单可结算」。

只做一件事：把一张订单按**价目表**结算成一次库存与钱包变动，并把结果留档。
四条不变量（verify 机检）：
  1 幂等：同一 request_id 重复提交只有一次效果（返回首次结果，replay=true）
  2 不越权：下单人必须在店铺授权名单里；真人/代理还须给出授权来源
  3 不超卖/不透支：库存与钱包都不许为负，也不做部分成交
  4 钱对得上：每条成交明细的金额=单价×数量；店铺收入=其全部明细之和；钱包=期初−本人全部支出

边界（不做的事，写死在契约里）：
  - 只结算世界内货币 world-credit；**不接真实收款、不接平台账号、不算创作者分账**（DOMAINS.md §四：现实收费另立项）。
  - 订单不改世界事件流：世界内订单是账，不是事件；需要叙事时由 m-b1-output 从账本读，不反向写入。
  - 单价只取价目表，订单里没有价格字段（防篡改）；跨日单不接受（防离线补单改写历史）。

用法：
  python modules/m-b4-billing/billing.py init                        # 从 data/seed.json 建隔离样本账本
  python modules/m-b4-billing/billing.py order --file <订单.json>     # 结算一张订单（stdout 一行结算 JSON）
  python modules/m-b4-billing/billing.py report [--shop S01]         # 人读账本
  python modules/m-b4-billing/billing.py verify                      # 四条不变量机检（rc=0 全过）
"""
import argparse
import json
import os
import re
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, ".."))
DATA = os.path.join(MOD, "data")
SEED = os.path.join(DATA, "seed.json")
STATE = os.path.join(DATA, "ledger-state.json")
LOCK = os.path.join(DATA, "billing.lock")
STALE = 120

CURRENCY = "world-credit"
CID = re.compile(r"^O\d{4,}$")
RID = re.compile(r"^[a-z0-9][a-z0-9-]{7,47}$")
SID = re.compile(r"^S\d{2,}$")
SKU = re.compile(r"^[a-z0-9][a-z0-9-]{2,47}$")
AUTH_KINDS = ("owner", "partner", "delegate", "self")
ORDER_KEYS = {"id", "day", "shop_id", "request_id", "actor", "authorization", "lines"}


def load(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def dump(p, obj):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


# ---------------------------------------------------------------- 账本
def init_state(seed, day=1):
    """从种子建账本：期初钱包与库存原样留档（opening），之后一切变动都能从期初复算。"""
    shops = {}
    for sid, s in (seed.get("shops") or {}).items():
        shops[sid] = {"balance": 0, "stock": dict(s.get("stock") or {})}
    return {
        "version": "1.0",
        "day": int(day),
        "currency": CURRENCY,
        "opening": {"wallets": dict(seed.get("wallets") or {}),
                    "stock": {sid: dict(s.get("stock") or {}) for sid, s in (seed.get("shops") or {}).items()}},
        "wallets": dict(seed.get("wallets") or {}),
        "shops": shops,
        "orders": {},
        "by_request": {},
        "entries": [],
    }


def _refuse(state, order, code, message, lines=None):
    """拒绝也留档：同一 request_id 再来一次，必须还是同一条拒绝（不许重试成成交）。"""
    sid = order.get("id") or "O0000"
    settle = {"order_id": sid, "request_id": order.get("request_id") or "-",
              "status": "refused", "day": int(order.get("day") or state["day"]),
              "currency": CURRENCY, "total": 0, "reason": {"code": code, "message": message}}
    if order.get("shop_id"):
        settle["shop_id"] = order["shop_id"]
    if isinstance(order.get("actor"), dict):
        settle["actor"] = {"kind": order["actor"].get("kind"), "id": order["actor"].get("id")}
    if lines:
        settle["lines"] = lines
    state["orders"][sid] = settle
    state["by_request"][settle["request_id"]] = sid
    return state, dict(settle)


def place_order(state, order, seed):
    """纯函数式结算（除入参 state 外不读盘）。返回 (state, settlement)。"""
    rid = order.get("request_id")
    if isinstance(rid, str) and rid in state["by_request"]:
        prior = dict(state["orders"][state["by_request"][rid]])
        prior["replay"] = True
        return state, prior

    oid = order.get("id")
    # ---- 结构：先挡住脏单，再谈钱
    if not (isinstance(oid, str) and CID.match(oid)):
        return _refuse(state, order, "BAD_ORDER", "订单号必须形如 O0001")
    if not (isinstance(rid, str) and RID.match(rid)):
        return _refuse(state, order, "BAD_ORDER", "request_id 缺失或格式不符（8–48 位小写字母/数字/连字符）")
    extra = set(order) - ORDER_KEYS
    if extra:
        # 契约 additionalProperties:false 的执法点：订单自带 total/price 一律拒，不给"夹带价格"留口子
        return _refuse(state, order, "BAD_ORDER", "订单含未定义字段：%s" % "、".join(sorted(extra)))
    if int(order.get("day") or 0) != int(state["day"]):
        return _refuse(state, order, "DAY_MISMATCH",
                       "订单日 %s 与结算日 %s 不一致：不接受跨日补单" % (order.get("day"), state["day"]))
    sid = order.get("shop_id")
    if not (isinstance(sid, str) and SID.match(sid) and sid in state["shops"]):
        return _refuse(state, order, "BAD_ORDER", "店铺不存在：%s" % sid)
    actor = order.get("actor") or {}
    kind, aid = actor.get("kind"), actor.get("id")
    if kind not in ("resident", "player", "agent") or not isinstance(aid, str) or not aid:
        return _refuse(state, order, "BAD_ORDER", "下单人身份缺失或类型不符")
    lines = order.get("lines")
    if not isinstance(lines, list) or not lines:
        return _refuse(state, order, "BAD_ORDER", "订单没有明细")
    skus = [x.get("sku") for x in lines if isinstance(x, dict)]
    if len(skus) != len(lines) or len(set(skus)) != len(skus):
        return _refuse(state, order, "DUPLICATE_LINE", "同一 sku 不许重复出现")
    for x in lines:
        if not (isinstance(x.get("sku"), str) and SKU.match(x["sku"])) or not isinstance(x.get("qty"), int) or x["qty"] < 1:
            return _refuse(state, order, "BAD_ORDER", "明细行格式不符：%s" % json.dumps(x, ensure_ascii=False))
        if x["sku"] not in (seed.get("prices") or {}):
            return _refuse(state, order, "UNKNOWN_SKU", "价目表里没有这个货：%s" % x["sku"])

    # ---- 授权：居民看店铺名单；真人/代理还要说明代办来源
    shop_seed = (seed.get("shops") or {}).get(sid, {})
    allowed = {(a.get("kind"), a.get("id")) for a in (shop_seed.get("authorized") or []) if isinstance(a, dict)}
    if (kind, aid) not in allowed:
        return _refuse(state, order, "UNAUTHORIZED", "%s %s 不在 %s 的授权名单里" % (kind, aid, sid))
    if kind in ("player", "agent"):
        auth = order.get("authorization")
        if not isinstance(auth, dict) or auth.get("kind") not in AUTH_KINDS or not auth.get("ref"):
            return _refuse(state, order, "UNAUTHORIZED", "%s 下单必须给出授权来源（authorization.kind/ref）" % kind)

    # ---- 定价（只认价目表）+ 库存 + 余额
    prices = seed.get("prices") or {}
    priced, total = [], 0
    stock = state["shops"][sid]["stock"]
    for x in lines:
        unit = int(prices[x["sku"]].get("unit_price", 0))
        amount = unit * int(x["qty"])
        priced.append({"sku": x["sku"], "qty": int(x["qty"]), "unit_price": unit, "amount": amount})
        total += amount
    for x in lines:
        have = int(stock.get(x["sku"], 0))
        if have < int(x["qty"]):
            return _refuse(state, order, "OUT_OF_STOCK",
                           "%s 现存 %d，要 %d：不做部分成交" % (x["sku"], have, int(x["qty"])), priced)
    wallet = int(state["wallets"].get(aid, 0))
    if wallet < total:
        return _refuse(state, order, "INSUFFICIENT_FUNDS", "余额 %d，需 %d" % (wallet, total), priced)

    # ---- 成交：先记账再扣动，全部按 priced 这一份事实
    state["wallets"][aid] = wallet - total
    for x in priced:
        stock[x["sku"]] = int(stock.get(x["sku"], 0)) - x["qty"]
    state["shops"][sid]["balance"] = int(state["shops"][sid].get("balance", 0)) + total
    for x in priced:
        state["entries"].append({"id": "L%04d" % (len(state["entries"]) + 1), "day": int(state["day"]),
                                 "order_id": oid, "shop_id": sid, "sku": x["sku"], "qty": x["qty"],
                                 "unit_price": x["unit_price"], "amount": x["amount"],
                                 "actor_kind": kind, "actor_id": aid})
    settle = {"order_id": oid, "request_id": rid, "status": "fulfilled", "day": int(state["day"]),
              "shop_id": sid, "actor": {"kind": kind, "id": aid}, "currency": CURRENCY,
              "total": total, "lines": priced}
    state["orders"][oid] = settle
    state["by_request"][rid] = oid
    return state, dict(settle)


def verify_state(state):
    """四条不变量 + 账实相符。返回问题清单（空=全过）。"""
    problems = []
    entries = state.get("entries") or []
    by_order, by_shop, by_actor = {}, {}, {}
    seen = set()
    for e in entries:
        if e.get("id") in seen:
            problems.append("明细号重复：%s" % e.get("id"))
        seen.add(e.get("id"))
        if int(e.get("amount") or 0) != int(e.get("unit_price") or 0) * int(e.get("qty") or 0):
            problems.append("%s 金额≠单价×数量" % e.get("id"))
        by_order[e.get("order_id")] = by_order.get(e.get("order_id"), 0) + int(e.get("amount") or 0)
        by_shop[e.get("shop_id")] = by_shop.get(e.get("shop_id"), 0) + int(e.get("amount") or 0)
        by_actor[e.get("actor_id")] = by_actor.get(e.get("actor_id"), 0) + int(e.get("amount") or 0)

    orders = state.get("orders") or {}
    for e in entries:
        if e.get("order_id") not in orders:
            problems.append("%s 指向不存在的订单 %s" % (e.get("id"), e.get("order_id")))
    for oid, s in orders.items():
        if s.get("status") == "fulfilled":
            if by_order.get(oid, 0) != int(s.get("total") or 0):
                problems.append("%s 成交但明细合计 %d ≠ 总额 %d" % (oid, by_order.get(oid, 0), int(s.get("total") or 0)))
            skus = [x.get("sku") for x in (s.get("lines") or [])]
            if len(skus) != len(set(skus)):
                problems.append("%s 明细里同一 sku 出现多次" % oid)
        elif s.get("status") == "refused":
            if not (s.get("reason") or {}).get("code"):
                problems.append("%s 拒绝但没有原因码" % oid)
            if by_order.get(oid):
                problems.append("%s 拒绝却产生了明细" % oid)
        else:
            problems.append("%s 状态非法：%s" % (oid, s.get("status")))

    for sid, shop in (state.get("shops") or {}).items():
        for sku, qty in (shop.get("stock") or {}).items():
            if int(qty) < 0:
                problems.append("%s 库存为负：%s=%s" % (sid, sku, qty))
        if int(shop.get("balance") or 0) != by_shop.get(sid, 0):
            problems.append("%s 店铺收入 %d ≠ 明细合计 %d" % (sid, int(shop.get("balance") or 0), by_shop.get(sid, 0)))

    opening = (state.get("opening") or {}).get("wallets") or {}
    for aid, amt in (state.get("wallets") or {}).items():
        if int(amt) < 0:
            problems.append("%s 钱包为负：%s" % (aid, amt))
        expect = int(opening.get(aid, 0)) - by_actor.get(aid, 0)
        if int(amt) != expect:
            problems.append("%s 钱包 %d ≠ 期初 %d − 支出 %d" % (aid, int(amt), int(opening.get(aid, 0)), by_actor.get(aid, 0)))

    by_request = state.get("by_request") or {}
    if len(by_request) != len(orders):
        problems.append("幂等表 %d 条与订单 %d 条对不上（同单多键或漏键）" % (len(by_request), len(orders)))
    for rid, oid in by_request.items():
        if oid not in orders:
            problems.append("幂等键 %s 指向不存在的订单 %s" % (rid, oid))
    return problems


# ---------------------------------------------------------------- 写者互斥
def acquire():
    """单写者锁：同一时刻只许一个结算进程改账本；陈旧锁（>STALE 秒）自动清。"""
    token = str(os.getpid())
    for _ in (1, 2):
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, token.encode())
            os.close(fd)
            return token
        except FileExistsError:
            try:
                if (time.time() - os.path.getmtime(LOCK)) > STALE:
                    os.remove(LOCK)
            except FileNotFoundError:
                pass
    return None


def release(token):
    try:
        with open(LOCK, encoding="utf-8") as f:
            holder = f.read().strip()
    except FileNotFoundError:
        return
    if holder == token:
        try:
            os.remove(LOCK)   # 必须在文件句柄关闭之后再删：Windows 下句柄没关会 WinError 32
        except FileNotFoundError:
            pass


def main(argv):
    ap = argparse.ArgumentParser(description="m-b4-billing · 世界内订单结算")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_init = sub.add_parser("init", help="从 seed 建隔离样本账本")
    p_init.add_argument("--day", type=int, default=None, help="账本日（缺省取世界时钟）")
    p_order = sub.add_parser("order", help="结算一张订单")
    p_order.add_argument("--file", required=True)
    p_rep = sub.add_parser("report", help="人读账本")
    p_rep.add_argument("--shop", default=None)
    sub.add_parser("verify", help="四条不变量机检")
    args = ap.parse_args(argv)

    seed = load(SEED)
    if seed is None:
        print("✗ 缺 data/seed.json（价目/库存/授权/期初钱包）", file=sys.stderr)
        return 2

    if args.cmd == "init":
        day = args.day
        if day is None:
            t = load(os.path.join(MOD, "..", "m-w2-clock", "data", "time.json"), {"day": 1})
            day = int(t.get("day", 1))
        dump(STATE, init_state(seed, day))
        print("✓ 账本已建：第 %d 天 · 店铺 %s" % (day, "、".join(sorted((seed.get("shops") or {})))))
        return 0

    state = load(STATE)
    if state is None:
        print("✗ 还没有账本，先跑 init", file=sys.stderr)
        return 2

    if args.cmd == "order":
        order = load(args.file)
        if order is None:
            print("✗ 读不到订单文件：" + args.file, file=sys.stderr)
            return 2
        token = acquire()
        if not token:
            print("✗ 另一个结算进程正在写账本，退出", file=sys.stderr)
            return 1
        try:
            state, settle = place_order(state, order, seed)
            dump(STATE, state)
            print(json.dumps(settle, ensure_ascii=False))
            # 退出码只看这一单的结论（脚本可判）：成交 0 / 拒绝 3；是否重放看 replay 字段，不改结论
            return 0 if settle["status"] == "fulfilled" else 3
        finally:
            release(token)

    if args.cmd == "verify":
        problems = verify_state(state)
        if problems:
            for p in problems[:10]:
                print("✗ " + p)
            print("结论：%d 处不一致" % len(problems))
            return 1
        print("✓ 幂等 / 授权 / 不超卖不透支 / 钱对得上 —— 四条全过（订单 %d · 明细 %d）"
              % (len(state["orders"]), len(state["entries"])))
        return 0

    # report
    if args.shop:
        s = state["shops"].get(args.shop)
        if not s:
            print("✗ 没有这个店铺：" + args.shop, file=sys.stderr)
            return 1
        print("%s · 第 %d 天 · 收入 %d %s" % (args.shop, state["day"], s["balance"], CURRENCY))
        print("  库存：" + "、".join("%s=%d" % (k, v) for k, v in sorted(s["stock"].items())))
        mine = [e for e in state["entries"] if e["shop_id"] == args.shop]
        for e in mine[-5:]:
            print("  %s 第%d天 %s %s×%d = %d（%s %s）"
                  % (e["id"], e["day"], e["sku"], "×", e["qty"], e["amount"], e["actor_kind"], e["actor_id"]))
        return 0
    print("第 %d 天 · %s · 订单 %d（成交 %d / 拒绝 %d）· 明细 %d"
          % (state["day"], CURRENCY, len(state["orders"]),
             sum(1 for s in state["orders"].values() if s["status"] == "fulfilled"),
             sum(1 for s in state["orders"].values() if s["status"] == "refused"),
             len(state["entries"])))
    for sid, s in sorted(state["shops"].items()):
        print("  %s 收入 %d · 库存 %s" % (sid, s["balance"], "、".join("%s=%d" % (k, v) for k, v in sorted(s["stock"].items()))))
    for aid, amt in sorted(state["wallets"].items()):
        print("  钱包 %s = %d" % (aid, amt))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

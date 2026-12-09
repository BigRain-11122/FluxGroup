# -*- coding: utf-8 -*-
"""
receipt · 回来对账（B37 第 3 件，2026-12-05）

一句话：**你不在的这些天，谁替你做了什么、动了多少**——逐条 + 汇总，数字只从账本读。

读两份东西（都只读）：
  · `modules/m-v3-interact/data/delegations.jsonl` —— 代做回执（谁替谁做、出了哪一单）
  · `modules/m-b4-billing/data/ledger-state.json`  —— 账本（金额、店铺剩余库存、钱包余额）

输出：
  { player_id, from_day, to_day,
    items:   [{day, resident, order_id, status, amount,
               lines: [{sku, qty, amount}], remaining_stock: {sku: 当天结算后的现存}, reason}],
    summary: {count, total_spent, wallet_balance} }

口径：
  · 金额一律取账本里那一单的 total（不抄回执里的副本，账本才是钱的正本）
  · remaining_stock = 账本里该店当前库存（账本只存当前值；这是"到现在还剩多少"）
  · 总支出 = 逐条金额之和；它必然等于账本 entries 里 actor_id == player_id 的金额之和
    （代做的单挂在玩家账上——付款人是玩家，决策人写在 by_resident 里）
  · 没有记录 → items 为空、summary 记 0（空清单不是错误）

用法：
  from receipt import receipt
  receipt("P0101", 5, 9)
  python modules/m-v3-interact/src/receipt.py --player P0101 --from 5 --to 9 [--json]
"""
import importlib.util
import json
import os
import sys

__all__ = ["receipt", "DELEGATIONS", "BILLING"]

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, ".."))                    # modules/m-v3-interact
SE = os.path.abspath(os.path.join(MOD, "..", ".."))                # silicon-earth/
DELEGATIONS = os.path.join(SE, "modules", "m-v3-interact", "data", "delegations.jsonl")
BILLING = os.path.join(SE, "modules", "m-b4-billing")

_MODS = {}


def _mod(name, path):
    key = name + "@" + os.path.abspath(path)
    if key in _MODS:
        return _MODS[key]
    spec = importlib.util.spec_from_file_location(name, os.path.abspath(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _MODS[key] = mod
    return mod


def ledger(billing_dir=None):
    return _mod("ledger", os.path.join(billing_dir or BILLING, "src", "ledger.py"))


def _read_jsonl(path):
    out = []
    if not path or not os.path.exists(path):
        return out
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if isinstance(rec, dict):
                out.append(rec)
    return out


def _int(v, default=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def receipt(player_id, from_day, to_day, delegations_path=None, billing_dir=None):
    """→ 一份可读的对账单（逐条 + 汇总）。查不到记录 = 空清单，不报错。"""
    pid = player_id.strip() if isinstance(player_id, str) else ""
    lo, hi = _int(from_day), _int(to_day)
    if lo > hi:
        lo, hi = hi, lo

    led = ledger(billing_dir)
    state = led.load(led.STATE) or {}
    orders = state.get("orders") or {}
    shops = state.get("shops") or {}
    wallets = state.get("wallets") or {}
    wallet = _int(wallets.get(pid)) if pid else 0

    items = []
    for rec in _read_jsonl(delegations_path or DELEGATIONS):
        if rec.get("player_id") != pid:
            continue
        day = _int(rec.get("day"))
        if not (lo <= day <= hi):
            continue
        oid = rec.get("order_id")
        settle = orders.get(oid) if oid else None
        # 金额只认账本；账本里没有这一单（例如测试换了账本）才退回回执里的副本
        amount = _int((settle or {}).get("total")) if settle is not None \
            else _int(((rec.get("settlement") or {}).get("total")))
        lines = [{"sku": x.get("sku"), "qty": _int(x.get("qty")), "amount": _int(x.get("amount"))}
                 for x in ((settle or {}).get("lines") or []) if isinstance(x, dict)]
        stock = ((shops.get((settle or {}).get("shop_id") or "") or {}).get("stock") or {})
        remaining = {x["sku"]: _int(stock.get(x["sku"])) for x in lines}
        items.append({
            "day": day,
            "resident": rec.get("by_resident"),
            "order_id": oid,
            "status": (settle or {}).get("status") or (rec.get("settlement") or {}).get("status"),
            "amount": amount,
            "lines": lines,
            "remaining_stock": remaining,
            "reason": rec.get("reason"),
        })
    items.sort(key=lambda x: (x["day"], str(x["order_id"] or "")))

    return {
        "player_id": pid,
        "from_day": lo,
        "to_day": hi,
        "items": items,
        "summary": {"count": len(items),
                    "total_spent": sum(i["amount"] for i in items),
                    "wallet_balance": wallet},
    }


# ---------------------------------------------------------------- 人读
def render(out):
    s = out["summary"]
    lines = ["【%s】第 %d–%d 天 · 你不在时，别人替你做了 %d 件事 · 共花 %d world-credit · 钱包余额 %d"
             % (out["player_id"], out["from_day"], out["to_day"], s["count"], s["total_spent"], s["wallet_balance"])]
    if not out["items"]:
        lines.append("  （这几天没有人替你做事。）")
        return "\n".join(lines)
    for it in out["items"]:
        what = "、".join("%s×%d" % (x["sku"], x["qty"]) for x in it["lines"]) or "（无明细）"
        left = "、".join("%s=%d" % (k, v) for k, v in sorted(it["remaining_stock"].items())) or "—"
        flag = "" if it["status"] != "refused" else "（被拒：%s）" % (it["reason"] or "?")
        lines.append("  第 %d 天 · %s 代做 · %s · %s · %d · 现存 %s%s"
                     % (it["day"], it["resident"] or "?", it["order_id"] or "未出单",
                        what, it["amount"], left, flag))
    return "\n".join(lines)


def _main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    import argparse
    ap = argparse.ArgumentParser(description="回来对账（只读）")
    ap.add_argument("--player", required=True)
    ap.add_argument("--from", dest="from_day", type=int, required=True)
    ap.add_argument("--to", dest="to_day", type=int, required=True)
    ap.add_argument("--delegations", default=None, help="（测试用）delegations.jsonl 路径")
    ap.add_argument("--billing-dir", default=None, help="（测试用）m-b4-billing 副本目录")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    out = receipt(a.player, a.from_day, a.to_day, a.delegations, a.billing_dir)
    print(json.dumps(out, ensure_ascii=False, indent=1) if a.json else render(out))
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))

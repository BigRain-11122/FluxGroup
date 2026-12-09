# -*- coding: utf-8 -*-
"""m-b4-billing · 定价分界判定（FREE-vs-CHARGED v0.1，2026-12-05）

把 DOMAINS.md §四「卖归属不卖地」落成一条**机器可查**的界线：
看别人的世界免费；让世界为你保存/生成/持续占用资源才收费。

规则只写一份：`data/pricing.json`
  free    永不收费的动作（每条带 reason）
  charged 世界内收费动作（unit=world-credit / pricing=fixed|per_unit|per_day / example_price）
  boundary_rule.sentence   一句话判据
  boundary_rule.mechanical 动作名 → free|charged 的映射表（判据的机械表达）
  red_lines / forbidden_actions  三条红线（禁炒地、禁包装溢价叙事、共治权永不出售）

两个对外函数：
  classify(action, rules=None)
      返回 {"kind": "free|charged|unknown", "why": ..., "price": ...}
      未登记动作 → kind="unknown"，**默认按 free 处理并打标**（宁可少收，不可误收）。
  check_ledger(state, rules=None)
      扫描账本里所有成交（state["entries"]），找「free 动作被收费」的违例；
      返回违例列表（空=干净）。成交条目可用 entry["action"] 标注动作；
      没标 action 但有 sku 的，按买货（buy_goods）理解。

用法（机器可查）：
  python modules/m-b4-billing/src/pricing.py classify view_resident   # 一条动作的判定（JSON）
  python modules/m-b4-billing/src/pricing.py audit                    # 规则自检（rc=0 全过）
  python modules/m-b4-billing/src/pricing.py check [--state <账本>]    # 误收检测（rc=0 干净 / 1 有违例）

边界：只判世界内货币 world-credit 的收费动作；不接真实收款、不读订单金额反推价格。
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, ".."))
PRICING = os.path.join(MOD, "data", "pricing.json")
STATE = os.path.join(MOD, "data", "ledger-state.json")

KINDS = ("free", "charged")
PRICING_MODES = ("fixed", "per_unit", "per_day")
DEFAULT_CURRENCY = "world-credit"


def load_rules(path=PRICING):
    """读定价规则（每次读盘，不缓存：同一文件两次结果必须一致，测试会验）。"""
    with open(path, encoding="utf-8-sig") as f:
        rules = json.load(f)
    for key in ("free", "charged", "boundary_rule"):
        if not isinstance(rules.get(key), dict):
            raise ValueError("pricing.json 缺 %s 段" % key)
    return rules


def classify(action, rules=None):
    """动作 → {"kind": "free|charged|unknown", "why": str, "price": int}。

    - free：永不收费，price=0
    - charged：世界内收费，price=示例价（world-credit，>0）
    - unknown：未登记，默认按 free 处理并打标（chargeable=False / flagged=True）
    非字符串动作（None、数字、字典）一律按 unknown 处理，不抛异常。
    """
    rules = load_rules() if rules is None else rules
    free = rules.get("free") or {}
    charged = rules.get("charged") or {}
    name = action if isinstance(action, str) else ("" if action is None else repr(action))

    if isinstance(action, str) and action in free:
        spec = free[action] or {}
        return {"kind": "free", "why": spec.get("reason") or "在 free 清单里：永不收费",
                "price": 0, "action": action, "chargeable": False}

    if isinstance(action, str) and action in charged:
        spec = charged[action] or {}
        price = int(spec.get("example_price") or 0)
        unit = spec.get("unit") or rules.get("currency") or DEFAULT_CURRENCY
        mode = spec.get("pricing")
        why = "%s 按 %s 计价，示例价 %d %s" % (spec.get("label") or action, mode, price, unit)
        if spec.get("why"):
            why += "（%s）" % spec["why"]
        return {"kind": "charged", "why": why, "price": price, "action": action,
                "chargeable": True, "unit": unit, "pricing": mode}

    return {"kind": "unknown",
            "why": "未登记动作 %r：默认按 free 处理并打标（宁可少收，不可误收）" % name,
            "price": 0, "action": name, "chargeable": False, "flagged": True, "default": "free"}


def _action_of_entry(entry, rules):
    """成交条目 → 动作名：显式 action 优先；只有 sku 的按买货理解。"""
    action = entry.get("action")
    if isinstance(action, str) and action.strip():
        return action.strip()
    if entry.get("sku") and "buy_goods" in (rules.get("charged") or {}):
        return "buy_goods"
    return None


def check_ledger(state, rules=None):
    """扫描账本全部成交，返回「free 动作被收费」违例列表（空=干净）。

    只查 amount>0 的成交：free 动作没有发生扣款就不算误收。
    unknown 动作不报违例（宁可少收，不可误收）——但 classify 会给它打标。
    """
    rules = load_rules() if rules is None else rules
    violations = []
    for entry in (state or {}).get("entries") or []:
        if not isinstance(entry, dict):
            continue
        amount = int(entry.get("amount") or 0)
        if amount <= 0:
            continue
        action = _action_of_entry(entry, rules)
        verdict = classify(action, rules)
        if verdict["kind"] == "free":
            violations.append({
                "entry_id": entry.get("id"),
                "order_id": entry.get("order_id"),
                "action": action,
                "amount": amount,
                "why": "free 动作被收费：%s" % verdict["why"],
            })
    return violations


def audit_rules(rules=None):
    """规则自检：free/charged 与 mechanical 双向一致、收费项有价、禁止项不被收费。"""
    rules = load_rules() if rules is None else rules
    problems = []
    free = rules.get("free") or {}
    charged = rules.get("charged") or {}
    mechanical = (rules.get("boundary_rule") or {}).get("mechanical") or {}
    currency = rules.get("currency") or DEFAULT_CURRENCY

    declared = {name: "free" for name in free}
    declared.update({name: "charged" for name in charged})
    if set(declared) != set(mechanical):
        problems.append("mechanical 与 free/charged 动作集不一致：多 %s / 少 %s"
                        % (sorted(set(mechanical) - set(declared)) or "无",
                           sorted(set(declared) - set(mechanical)) or "无"))
    for name, kind in sorted(mechanical.items()):
        if kind != declared.get(name):
            problems.append("%s：mechanical=%s 但清单=%s" % (name, kind, declared.get(name)))

    for name, spec in sorted(free.items()):
        if not (spec or {}).get("reason"):
            problems.append("free.%s 缺 reason" % name)
        if (spec or {}).get("example_price"):
            problems.append("free.%s 标了价格（free 必须为 0）" % name)

    for name, spec in sorted(charged.items()):
        spec = spec or {}
        if spec.get("unit") != currency:
            problems.append("charged.%s unit=%r，应为 %s" % (name, spec.get("unit"), currency))
        if spec.get("pricing") not in PRICING_MODES:
            problems.append("charged.%s pricing=%r 不在 %s" % (name, spec.get("pricing"), PRICING_MODES))
        if int(spec.get("example_price") or 0) <= 0:
            problems.append("charged.%s 示例价必须 >0" % name)

    forbidden = set(rules.get("forbidden_actions") or {})
    for name in sorted(forbidden & set(charged)):
        problems.append("%s 同时在 forbidden_actions 与 charged 里" % name)
    for key in ("no_land_sale", "no_packaging_premium", "no_governance_sale"):
        if key not in (rules.get("red_lines") or {}):
            problems.append("缺红线 %s" % key)
    return problems


def _cmd_check(path):
    if not os.path.exists(path):
        print("✗ 读不到账本：%s" % path, file=sys.stderr)
        return 2
    with open(path, encoding="utf-8-sig") as f:
        state = json.load(f)
    bad = check_ledger(state)
    if bad:
        for v in bad:
            print("✗ %s（%s）%s：%d world-credit 被收" % (v["entry_id"], v["order_id"], v["action"], v["amount"]))
        print("结论：%d 条 free 动作被收费" % len(bad))
        return 1
    print("✓ 无误收：成交 %d 条，没有 free 动作被收费" % len(state.get("entries") or []))
    return 0


def main(argv):
    ap = argparse.ArgumentParser(description="m-b4-billing · 定价分界判定")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_cls = sub.add_parser("classify", help="判定一条动作 free/charged/unknown")
    p_cls.add_argument("action")
    p_chk = sub.add_parser("check", help="扫描账本，找 free 动作被收费的违例")
    p_chk.add_argument("--state", default=STATE)
    sub.add_parser("audit", help="规则自检")
    args = ap.parse_args(argv)

    if args.cmd == "classify":
        print(json.dumps(classify(args.action), ensure_ascii=False))
        return 0
    if args.cmd == "check":
        return _cmd_check(args.state)

    problems = audit_rules()
    for p in problems:
        print("✗ " + p)
    if problems:
        print("结论：%d 处规则问题" % len(problems))
        return 1
    rules = load_rules()
    print("✓ 定价规则自检通过：free %d 条 / charged %d 条 / mechanical %d 条"
          % (len(rules["free"]), len(rules["charged"]),
             len((rules["boundary_rule"].get("mechanical") or {}))))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))

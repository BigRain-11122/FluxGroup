# 硅基世界原创
"""世界事件卡引擎 v1（2026-12-09）。纯 Python3 stdlib。
规则：公开权重；落后方对 catchup 卡加权；strong 卡整局≤cap；无"直接判胜"卡；确定性可复算。
用法：
  python subsidiaries/cph4/tools/world_events.py --self-test
  python subsidiaries/cph4/tools/world_events.py --demo --seed 7 [--days 12]
"""
import json, random, argparse, sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent
CARDS = ENGINE / "SiliconEarth" / "DESIGN" / "spec" / "world-event-cards-v1.json"
TIERS = ("normal", "strong", "catchup")

def load(path):
    with open(path, "r", encoding="utf-8") as f:
        d = json.load(f)
    return d

def validate(d):
    errs = []
    cards = d.get("cards", [])
    if not cards:
        errs.append("no_cards")
    ids = set()
    for c in cards:
        for k in ("id", "name", "tier", "weight", "target", "effect", "safe"):
            if k not in c:
                errs.append("missing_field:%s:%s" % (c.get("id"), k))
        if c.get("tier") not in TIERS:
            errs.append("bad_tier:%s" % c.get("id"))
        if not isinstance(c.get("weight"), (int, float)) or c.get("weight") <= 0:
            errs.append("bad_weight:%s" % c.get("id"))
        if str(c.get("effect")) in ("win", "instant_win", "kill"):
            errs.append("forbidden_effect:%s" % c.get("id"))
        if c.get("id") in ids:
            errs.append("dup_id:%s" % c.get("id"))
        ids.add(c.get("id"))
    return errs

def _weight(c, trailing, strong_used, cfg):
    if c["tier"] == "strong" and strong_used >= cfg["strong_cap_per_match"]:
        return 0.0
    w = float(c["weight"])
    if trailing and c["tier"] == "catchup":
        w *= float(cfg["catchup_factor"])
    return w

def draw(cards, rng, cfg, trailing, strong_used):
    pairs = [(c, _weight(c, trailing, strong_used, cfg)) for c in cards]
    total = sum(w for _c, w in pairs)
    if total <= 0:
        return None
    r = rng.random() * total
    cum = 0.0
    for c, w in pairs:
        cum += w
        if r <= cum:
            return c
    return pairs[-1][0]

def self_test():
    checks = []
    def ck(n, ok, d=""):
        checks.append((n, bool(ok), d))
    d = load(CARDS); cfg = d
    cards = d["cards"]
    # 1 静态校验通过
    ck("validate_ok", validate(d) == [], str(validate(d)))
    # 2 确定性：同 seed 同序列
    a = [draw(cards, random.Random(42), cfg, False, 0)["id"] for _ in range(20)]
    b = [draw(cards, random.Random(42), cfg, False, 0)["id"] for _ in range(20)]
    ck("deterministic", a == b)
    # 3 catchup 加权：落后时 catchup 卡占比更高
    def share(trailing):
        rng = random.Random(7); n = 4000; hit = 0
        for _ in range(n):
            c = draw(cards, rng, cfg, trailing, 0)
            if c["tier"] == "catchup": hit += 1
        return hit / n
    s_lead = share(False); s_trail = share(True)
    ck("catchup_boost", s_trail > s_lead + 0.05, "lead=%.3f trail=%.3f" % (s_lead, s_trail))
    # 4 strong 上限：用满后不再抽到 strong
    cap = cfg["strong_cap_per_match"]; leaked = False
    for _ in range(2000):
        c = draw(cards, random.Random(1), cfg, True, cap)
        if c["tier"] == "strong": leaked = True; break
    ck("strong_cap", not leaked)
    # 5 无判胜卡
    ck("no_win_card", all(str(c["effect"]) not in ("win", "instant_win", "kill") for c in cards))
    # 6 validate 能抓坏样本
    bad = json.loads(json.dumps(d)); bad["cards"].append({"id": "x", "name": "x", "tier": "normal", "weight": 0, "target": "random", "effect": "win", "safe": True})
    ck("validate_catches_bad", validate(bad) != [])
    failed = [n for n, ok, _ in checks if not ok]
    for n, ok, det in checks:
        print(("OK   " if ok else "FAIL ") + n + " " + det)
    print("checks=%d failed=%d" % (len(checks), len(failed)))
    print("SELFTEST=%s" % ("FAIL" if failed else "PASS"))
    return 1 if failed else 0

def demo(seed, days):
    d = load(CARDS); cards = d["cards"]; cfg = d
    rng = random.Random(seed)
    score = {"A": 0, "B": 0}
    strong_used = 0
    print("== MATCH demo seed=%d days=%d ==" % (seed, days))
    for day in range(1, days + 1):
        trailing = "A" if score["A"] <= score["B"] else "B"
        c = draw(cards, rng, cfg, True, strong_used)
        if c["tier"] == "strong":
            strong_used += 1
        tgt = trailing if c["target"] == "trailing" else rng.choice(["A", "B"])
        if c["effect"] in ("positivity_up", "momentum_up"):
            score[tgt] += 2
        elif c["effect"] in ("positivity_down", "quota_down"):
            score[tgt] -= 1
        elif c["effect"] == "more_help":
            score[tgt] += 1
        print("day%02d trailing=%s card=%-12s tier=%-7s -> %s  score A=%d B=%d strong_used=%d" % (
            day, trailing, c["id"], c["tier"], tgt, score["A"], score["B"], strong_used))
    print("strong_used=%d cap=%d ok=%s" % (strong_used, cfg["strong_cap_per_match"], strong_used <= cfg["strong_cap_per_match"]))
    return 0

def main(argv=None):
    ap = argparse.ArgumentParser(prog="world_events.py")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--days", type=int, default=12)
    a = ap.parse_args(argv)
    if a.self_test: return self_test()
    if a.demo: return demo(a.seed, a.days)
    ap.print_help(); return 2

if __name__ == "__main__":
    sys.exit(main())

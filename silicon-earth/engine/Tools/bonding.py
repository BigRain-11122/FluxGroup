# 硅基世界原创
"""结缘原型 v1（ARK 驯化 DNA -> 硅基「被记住->常客」）。纯 Python3 stdlib。无战斗/无失败。
用法：python subsidiaries/cph4/tools/bonding.py --self-test ; python subsidiaries/cph4/tools/bonding.py --demo
"""
import argparse, sys

SPAN = {
    "all":        (22.0, 1.5),
    "three_year": (20.0, 2.0),
    "three_day":  (16.0, 4.0),
    "forgetful":  (12.0, 8.0),
}
BOND_TRUST = 60.0
BOND_MIN_HELPS = 3
GRACE_DAYS = 2

class Resident:
    def __init__(self, span):
        self.span = span; self.trust = 0.0; self.helps = 0; self.last_help = None; self.partner = False
    def help(self, day):
        g, _d = SPAN[self.span]
        self.trust = min(100.0, self.trust + g)
        self.helps += 1
        self.last_help = day
        self._eval()
    def tick(self, day):
        if self.last_help is not None:
            idle = day - self.last_help
            if idle > GRACE_DAYS:
                _g, d = SPAN[self.span]
                self.trust = max(0.0, self.trust - d * (idle - GRACE_DAYS))
        self._eval()
    def _eval(self):
        self.partner = (self.trust >= BOND_TRUST and self.helps >= BOND_MIN_HELPS)

def simulate(span, help_days, total_days):
    r = Resident(span)
    for day in range(1, total_days + 1):
        if day in help_days:
            r.help(day)
        r.tick(day)
    return r

def self_test():
    checks = []
    def ck(n, ok, d=""):
        checks.append((n, bool(ok), d))
    r = simulate("all", {1, 2, 3, 4}, 8); ck("consistent_bonds", r.partner, "trust=%.0f helps=%d" % (r.trust, r.helps))
    r = simulate("all", {1}, 8); ck("no_insta_bond", not r.partner, "trust=%.0f helps=%d" % (r.trust, r.helps))
    r = simulate("three_day", {1, 2, 3, 4, 5}, 30); ck("stop_decays", not r.partner, "trust=%.0f helps=%d" % (r.trust, r.helps))
    easy = simulate("all", {1, 2, 3, 4, 5}, 6); hard = simulate("forgetful", {1, 2, 3, 4, 5}, 6)
    ck("forgetful_harder", hard.trust < easy.trust, "easy=%.0f hard=%.0f" % (easy.trust, hard.trust))
    reach = simulate("forgetful", set(range(1, 10)), 10); ck("forgetful_reachable", reach.partner, "trust=%.0f helps=%d" % (reach.trust, reach.helps))
    a = simulate("all", {1, 3, 5, 7}, 10); b = simulate("all", {1, 3, 5, 7}, 10)
    ck("deterministic", (round(a.trust, 3), a.partner) == (round(b.trust, 3), b.partner))
    failed = [n for n, ok, _ in checks if not ok]
    for n, ok, d in checks:
        print(("OK   " if ok else "FAIL ") + n + " " + d)
    print("checks=%d failed=%d" % (len(checks), len(failed)))
    print("SELFTEST=%s" % ("FAIL" if failed else "PASS"))
    return 1 if failed else 0

def demo():
    print("== bond demo: all(remember-all) vs forgetful ==")
    help_days = {1, 2, 3, 4, 6, 8, 10, 12}
    for span in ("all", "forgetful"):
        r = Resident(span)
        for day in range(1, 13):
            helped = day in help_days
            if helped:
                r.help(day)
            r.tick(day)
            print("day%02d %-9s help=%-5s trust=%5.1f helps=%d partner=%s" % (day, span, helped, r.trust, r.helps, r.partner))
    return 0

def main(argv=None):
    ap = argparse.ArgumentParser(prog="bonding.py")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test: return self_test()
    if a.demo: return demo()
    ap.print_help(); return 2

if __name__ == "__main__":
    sys.exit(main())

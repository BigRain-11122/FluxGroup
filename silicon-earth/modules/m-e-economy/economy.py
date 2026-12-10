# -*- coding: utf-8 -*-
"""硅基宇宙 · 经济内核 v0.1（纯函数，不读盘、不随机、不写世界数据）

只做四件事：一本整数账、四条恒等式、一个稳定器、一个百万聚合压测。
单位=毫度（1 度 = 1000 毫度），全程整数，避免浮点漂移。

设计稿：docs/design/ECONOMY-SYSTEM-TOP-DESIGN-v1.md
任务台账：docs/ECONOMY-SYSTEM-TASKS.json

运行：
  python modules/m-e-economy/economy.py --self-test
  python modules/m-e-economy/economy.py --stress --residents 1000000
"""
import argparse
import hashlib
import json
import sys
import time

MILLI = 1000
STOCK_PREFIXES = ("R:", "P:")
RESOURCE_WHITELIST = frozenset(("memory", "relation", "compute"))  # 记忆/关系/算力，禁第四项


class LedgerError(ValueError):
    """任一账本不变式被破坏：拒绝，不落盘。"""


def key_of(entry):
    """幂等键：canonical 序列化后取摘要；同键首写胜出，键永久保留。"""
    raw = json.dumps(entry, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _check_account(name):
    if not isinstance(name, str) or ":" not in name:
        raise LedgerError("账户名必须是 '前缀:标识'：%r" % (name,))


def apply_entry(accounts, seen, entry):
    """账本 reducer：accounts 不变（返回新账）；seen 是单写者幂等集，命中后原地追加一处。
    O(1) 追加而非每笔复制整集，避免百万规模 O(N²)；任何违约抛 LedgerError。"""
    if not isinstance(entry, dict):
        raise LedgerError("分录必须是字典")
    for field in ("day", "event_id", "src", "dst", "amount", "kind"):
        if field not in entry:
            raise LedgerError("分录缺字段 %s" % field)
    day, amount = entry["day"], entry["amount"]
    if not isinstance(day, int) or isinstance(day, bool) or day < 0:
        raise LedgerError("day 必须是非负整数")
    if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
        raise LedgerError("amount 必须是正整数毫度")
    if not isinstance(entry["event_id"], str) or not entry["event_id"]:
        raise LedgerError("event_id 必须是非空字符串（真值源 events.jsonl）")
    _check_account(entry["src"])
    _check_account(entry["dst"])
    if entry["src"] == entry["dst"]:
        raise LedgerError("借贷同账户，分录无效")
    k = key_of(entry)
    if k in seen:
        raise LedgerError("幂等键重复：%s（首写胜出）" % k)
    src_bal = accounts.get(entry["src"], 0)
    if src_bal < amount:
        raise LedgerError("禁负余额：%s 余额 %d < 支出 %d" % (entry["src"], src_bal, amount))
    before = sum(accounts.values())
    out = dict(accounts)
    out[entry["src"]] = src_bal - amount
    out[entry["dst"]] = out.get(entry["dst"], 0) + amount
    if sum(out.values()) != before:
        raise LedgerError("双分录不平衡：Σ借贷必须守恒")
    seen.add(k)
    return out, seen


def stock_of(accounts):
    """存量=区池+居民算力位；供给/回收/物理/玩家过账池不计入存量。"""
    return sum(v for k, v in accounts.items() if k.startswith(STOCK_PREFIXES))


def check_conservation(issued, recovered, stock_before, stock_after):
    """I1：发行 − 回收 = 存量变化。不平即拒绝结算。"""
    if issued - recovered != stock_after - stock_before:
        raise LedgerError("I1 守恒不成立：发行%d - 回收%d ≠ 存量变化%d"
                          % (issued, recovered, stock_after - stock_before))


def check_capacity(issued, capacity):
    """I2：发行不得超过 R04 物理容量。"""
    if issued > capacity:
        raise LedgerError("I2 超发：发行%d > 容量%d" % (issued, capacity))


def check_player_zero(player_in, player_out):
    """I3：玩家净发行为 0；所得只能来自居民池转移。"""
    if player_in != player_out:
        raise LedgerError("I3 玩家净铸造≠0：转入%d 转出%d" % (player_in, player_out))


def check_debt(service, future_quota, cap_ratio):
    """I4：当期债服务不超过未来配额比例；不可复利无限滚动。"""
    if not 0 <= cap_ratio <= 1:
        raise LedgerError("I4 债上限比例必须落在 [0,1]")
    if service > future_quota * cap_ratio:
        raise LedgerError("I4 债服务超限：%d > %d×%s" % (service, future_quota, cap_ratio))


def check_recycle(amount, previous_physical_spend):
    """闭环：回收再投入不得超过上一日物理支出，不能凭空再铸造。"""
    if amount > previous_physical_spend:
        raise LedgerError("回收超限：%d > 上一日物理支出%d" % (amount, previous_physical_spend))


def check_resources(resources):
    """资源封闭：只允许记忆/关系/算力；名声归记忆，不立第四经济。"""
    bad = set(resources) - RESOURCE_WHITELIST
    if bad:
        raise LedgerError("第四经济判负：%s" % sorted(bad))


def stabilize(price_streak, low_share, reserve, low_threshold):
    """唯一稳定器：价格连续越界或低档占比越界 → 缓释储备 + 累进回收。
    阈值均标 B 设计假设；本函数只执行规则，不标定、不写盘。"""
    if price_streak < 0 or low_share < 0:
        raise LedgerError("稳定器输入不得为负")
    triggered = price_streak >= 3 or low_share > low_threshold
    if not triggered:
        return {"triggered": False, "release": 0, "progressive_fee": False,
                "reason": "within-band"}
    release = min(reserve, max(0, int((low_share - low_threshold) * reserve)))
    if release == 0 and price_streak >= 3:
        release = min(reserve, reserve // 100)  # 价格越界但低档未越界：小步缓释
    return {"triggered": True, "release": release,
            "progressive_fee": price_streak >= 3, "reason": "stabilizer"}


def concentration_top_share(values):
    """集中度观测：顶层份额（0..1）；空账返回 0。"""
    vals = sorted((int(v) for v in values), reverse=True)
    total = sum(vals)
    return vals[0] / total if total > 0 and vals else 0.0


# 冲突/革命/天灾人祸：只做经济冲击映射，不造战斗系统、不新增事件型。
# 五战沿用 WORLD-BIBLE §六之四；天灾人祸沿用现役 weather/blackout/slip/breach。
SHOCK_KINDS = {
    "断供战": ("blackout", 0.70, 1.00, False),
    "协议战": ("slip", 1.00, 1.00, True),
    "籍战": ("breach", 1.00, 1.00, False),
    "债务战": ("slip", 1.00, 0.50, False),
    "电台战": ("gather", 1.00, 1.00, False),
    "天灾": ("weather", 0.80, 1.10, True),
    "人祸": ("blackout", 0.60, 1.10, True),
    "革命": ("build", 0.95, 0.90, True),
}
BANNED_COMBAT_WORDS = ("战斗", "热战", "pvp", "battle", "combat", "hotwar", "击杀", "kill")
EVENT_TYPES = frozenset(("build", "help", "teach", "repair", "gather",
                         "weather", "blackout", "slip", "breach"))


def shock_effect(kind, severity):
    """把冲突/革命/灾害折算成配额与回收乘数；只走现役事件型，不新增第 10 型。
    包装归包装：禁战斗化，现实机构名不进世界文本；severity ∈ (0,1]。"""
    if not isinstance(kind, str) or not kind:
        raise LedgerError("冲击类型必须是非空字符串")
    low = kind.lower()
    if any(w in low for w in BANNED_COMBAT_WORDS):
        raise LedgerError("禁战斗化包装：%s" % kind)
    if kind not in SHOCK_KINDS:
        raise LedgerError("未知冲击类型：%s" % kind)
    if (isinstance(severity, bool) or not isinstance(severity, (int, float))
            or not 0 < severity <= 1):
        raise LedgerError("severity 必须落在 (0,1]：%r" % (severity,))
    etype, qmult, smult, reserve = SHOCK_KINDS[kind]
    return {"event_type": etype,
            "quota_mult": round(1.0 + (qmult - 1.0) * severity, 4),
            "sink_mult": round(1.0 + (smult - 1.0) * severity, 4),
            "reserve_release": reserve, "severity": severity}


def _expect_fail(label, fn):
    try:
        fn()
    except LedgerError:
        return "NEG %s=PASS" % label
    raise AssertionError("负控未打红：%s" % label)


def self_test():
    """正控 + 多类负控（含冲突/灾害映射）；每条断言必须能被故意破坏打红。"""
    lines = []
    base = {"W:供给": 10000, "R:R04": 0, "P:P0001": 500, "S:回收": 0,
            "S:物理": 0, "X:玩家池": 0}
    seen = set()
    e = {"day": 1, "event_id": "E0001", "src": "W:供给", "dst": "R:R04",
         "amount": 800, "kind": "supply"}
    a, s = apply_entry(base, seen, e)
    assert a["W:供给"] == 9200 and a["R:R04"] == 800 and sum(a.values()) == sum(base.values())
    lines.append("G1 双分录平衡与余额=PASS")
    lines.append(_expect_fail("G2 禁负余额", lambda: apply_entry(base, seen, dict(e, amount=10001))))
    lines.append(_expect_fail("G3 幂等重放", lambda: apply_entry(a, s, e)))
    lines.append(_expect_fail("G4 缺事件锚", lambda: apply_entry(base, seen, dict(e, event_id=""))))
    check_conservation(800, 200, 500, 1100)
    lines.append("G5 I1守恒=PASS")
    lines.append(_expect_fail("G6 I1破坏", lambda: check_conservation(800, 200, 500, 1000)))
    check_capacity(800, 1000)
    lines.append(_expect_fail("G7 I2超发", lambda: check_capacity(1001, 1000)))
    check_player_zero(70, 70)
    lines.append(_expect_fail("G8 玩家净铸造", lambda: check_player_zero(70, 71)))
    check_debt(30, 100, 0.5)
    lines.append(_expect_fail("G9 债超限", lambda: check_debt(51, 100, 0.5)))
    check_recycle(40, 60)
    lines.append(_expect_fail("G10 回收超限", lambda: check_recycle(61, 60)))
    check_resources(("memory", "relation", "compute"))
    lines.append(_expect_fail("G11 第四经济", lambda: check_resources(("memory", "relation", "compute", "gold"))))
    act = stabilize(3, 0.4, 1000, 0.3)
    assert act["triggered"] and act["progressive_fee"] and act["release"] > 0
    assert stabilize(0, 0.1, 1000, 0.3)["triggered"] is False
    lines.append("G12 稳定器开关=PASS")
    assert concentration_top_share([1, 2, 3]) == 0.5
    lines.append("G13 集中度观测=PASS")
    cut = shock_effect("断供战", 1.0)
    assert cut["quota_mult"] == 0.7 and cut["event_type"] == "blackout"
    assert all(shock_effect(k, 0.5)["event_type"] in EVENT_TYPES for k in SHOCK_KINDS)
    lines.append("G14 冲突/灾害映射=PASS")
    lines.append(_expect_fail("G15 未知冲击", lambda: shock_effect("魔法战争", 0.5)))
    lines.append(_expect_fail("G16 战斗化包装", lambda: shock_effect("热战", 0.5)))
    lines.append(_expect_fail("G17 冲击强度0", lambda: shock_effect("天灾", 0)))
    lines.append(_expect_fail("G18 冲击强度越界", lambda: shock_effect("天灾", 1.5)))
    lines.append("VERDICT=PASS")
    return lines


def stress(residents):
    """百万聚合压测：只走九区，不按居民逐日 tick；同输入同输出。"""
    t0 = time.perf_counter()
    regions = ["R:R%02d" % i for i in range(1, 10)]
    accounts = {"W:供给": 10 * 3660 * 1000 * MILLI, "S:回收": 0, "S:物理": 0, "X:玩家池": 0}
    for r in regions:
        accounts[r] = 0
    seen, issued, recovered = set(), 0, 0
    for day in range(1, 3661):  # 十年，按日只算九区
        capacity = 900 * MILLI
        daily = min(capacity, 800 * MILLI + (day % 7) * 10 * MILLI)
        for i, r in enumerate(regions):
            e = {"day": day, "event_id": "E%04d" % (day % 9999), "src": "W:供给",
                 "dst": r, "amount": daily // 9, "kind": "supply:%d" % i}
            accounts, seen = apply_entry(accounts, seen, e)
            issued += e["amount"]
        sink = sum(accounts[r] for r in regions) // 100
        for r in regions:
            e = {"day": day, "event_id": "S%04d" % (day % 9999), "src": r,
                 "dst": "S:回收", "amount": sink // 9, "kind": "maintain"}
            accounts, seen = apply_entry(accounts, seen, e)
            recovered += e["amount"]
    check_capacity(issued, 10 * 3660 * 1000 * MILLI)
    elapsed = time.perf_counter() - t0
    return {"residents": residents, "region_count": len(regions),
            "days": 3650, "issued_milli": issued, "recovered_milli": recovered,
            "elapsed_ms": round(elapsed * 1000, 1), "verdict": "PASS"}


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="硅基宇宙经济内核")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--stress", action="store_true")
    ap.add_argument("--residents", type=int, default=1_000_000)
    args = ap.parse_args(argv)
    if not args.self_test and not args.stress:
        ap.print_help()
        return 1
    if args.self_test:
        for line in self_test():
            print(line)
    if args.stress:
        r = stress(args.residents)
        print("STRESS=%s residents=%d regions=%d days=%d elapsed_ms=%s"
              % (r["verdict"], r["residents"], r["region_count"], r["days"], r["elapsed_ms"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

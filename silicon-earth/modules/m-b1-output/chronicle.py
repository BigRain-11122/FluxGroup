# -*- coding: utf-8 -*-
"""
m-b1-output · 编年史卡（周卡）：从事件流派生，确定性、零模型

chronicle(events, day, days=7) -> {
    "period":  [from, to],                 # 期末日 day、往回 days 天（含）；世界未开张（day 0）→ [0, 0]
    "headline": "这一周，……",              # 一句话钩子
    "lines":   ["第N天·区·text", ...],     # ≤8 条，按时间排
    "stats":   {...},                      # 事件数 / 各类型数 / 代价占比 / 九区变化 / 意图事件数
    "card_md": "..."                       # 固定版式，可直接贴出
}

规则（B43）：
  统计      只从事件推，不读 state.json：
            事件数、各类型数、代价事件占比（weights.cost > 0）、
            九区状态变化（按 region_id 计数：好事数 − 代价数，另记 blackout 次数与倾向）、
            意图事件数（type == build 且 actors 是同一个人出现两次，见 m-w2-clock/engine.py pick_intent）
  headline  有 blackout → "这一周，X断过电"；否则有 breach → "这一周，X有人背了约"；
            否则最活跃区 → "这一周，X最热闹"；没事件 → "这一周，街上照旧"
            （X = 这一类事件里出事最多的区，平手取最早出现的那件）
  lines     先按分量选，再按时间排：blackout/breach > slip > repair/build > help/teach > weather；
            超过 8 条先丢最轻的（同分量留早的）
  card_md   标题行 / 一句 headline / 三行统计 / ≤8 条事件 / 落款"硅基地球·第 N 天"

同一份事件流、同一个 day，永远出同一张卡：没有随机、没有时钟、没有模型。

CLI：
  python modules/m-b1-output/chronicle.py                                        # 打印最近 7 天的卡
  python modules/m-b1-output/chronicle.py --days 7 --out REPORTS/CHRONICLE-WEEKLY.md
  可选：--day N（期末日，默认取事件流最大天）--events PATH（事件流，默认 m-w2-clock 的 events.jsonl）
  --events / --out 写相对路径时，按 silicon-earth 根解析。
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
EVENTS = os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl")
REGIONS = os.path.join(ROOT, "modules", "m-w1-regions", "data", "regions.json")

SIGN = "硅基地球"
DEFAULT_DAYS = 7
MAX_LINES = 8
# 分量：越大越有分量；表里没有的类型按 0 算（最轻，但不丢）
TIER = {"blackout": 5, "breach": 5, "slip": 4, "repair": 3, "build": 3, "gather": 3, "help": 2, "teach": 2, "weather": 1}
HEADLINE_RULES = (("blackout", "断过电"), ("breach", "有人背了约"))


# ---------------------------------------------------------------- 小工具
def _int(v, default=None):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def _seq(e):
    """事件序号：E0012 → 12；认不出的 id 排最后。"""
    n = _int(str(e.get("id") or "")[1:]) if e.get("id") else None
    return n if n is not None else 1 << 30


def _cost(e):
    w = e.get("weights")
    return _int(w.get("cost"), 0) if isinstance(w, dict) else 0


def _is_intent(e):
    """意图事件：居民意图转成的 build，actors 是同一个人出现两次。"""
    a = e.get("actors")
    return e.get("type") == "build" and isinstance(a, list) and len(a) == 2 and a[0] == a[1]


def _clean_text(text, region_name):
    """展示级清洗：引擎漏替换的 {r} 还原成区名、叠句号收成一个；别的一字不动。"""
    t = " ".join(str(text or "").split()).replace("{r}", region_name)
    while "。。" in t:
        t = t.replace("。。", "。")
    return t


def _trend(rs):
    if rs["blackout"]:
        return "断过电"
    if rs["net"] > 0:
        return "回暖"
    if rs["net"] < 0:
        return "吃紧"
    return "持平" if rs["events"] else "安静"


def _top_region(events):
    """出事最多的区；平手取在（按时间排好的）事件里最早出现的那个。"""
    counts = {}
    for e in events:
        rid = e.get("region_id")
        if rid:
            counts[rid] = counts.get(rid, 0) + 1
    return max(counts, key=counts.get) if counts else None


# ---------------------------------------------------------------- 读文件
def load_regions(path=None):
    """九区名单（id + 名字），只用来把 region_id 译成名字；缺文件就只认事件里出现过的区。"""
    out = []
    p = path or REGIONS
    if not os.path.exists(p):
        return out
    try:
        with open(p, encoding="utf-8-sig") as f:
            rows = json.load(f).get("regions", [])
    except (OSError, ValueError, AttributeError):
        return out
    for r in rows if isinstance(rows, list) else []:
        rid = r.get("id") if isinstance(r, dict) else None
        if rid:
            out.append({"id": rid, "name": r.get("name") or rid})
    return out


def load_events(path):
    """读 events.jsonl：跳过空行与坏行，只收字典。"""
    out = []
    if not path or not os.path.exists(path):
        return out
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if isinstance(e, dict):
                out.append(e)
    return out


def latest_day(events):
    days = [d for d in (_int(e.get("day")) for e in events if isinstance(e, dict)) if d is not None]
    return max(days, default=0)


# ---------------------------------------------------------------- 核心
def chronicle(events, day, days=DEFAULT_DAYS, regions=None):
    """从事件流派生一张编年史卡。regions 可传 [{"id","name"}, ...]；不传则读 regions.json。"""
    to = max(0, _int(day, 0))
    n = max(1, _int(days, DEFAULT_DAYS))
    start = 0 if to == 0 else max(1, to - n + 1)

    # 本期事件（按天、按序号排好；输入顺序不影响结果）
    window = []
    for e in events or []:
        if not isinstance(e, dict):
            continue
        d = _int(e.get("day"))
        if d is None or d < start or d > to:
            continue
        window.append((d, e))
    window.sort(key=lambda de: (de[0], _seq(de[1])))
    window = [e for _, e in window]

    # 九区名单：给定的/regions.json 的在前，事件里冒出来的按 id 排在后
    names, order = {}, []
    for r in (load_regions() if regions is None else regions) or []:
        rid = r.get("id") if isinstance(r, dict) else None
        if rid and rid not in names:
            names[rid] = r.get("name") or rid
            order.append(rid)
    extra = sorted({e.get("region_id") for e in window if e.get("region_id")} - set(names))
    for rid in extra:
        names[rid] = rid
        order.append(rid)

    # 统计
    total = len(window)
    types = {}
    for e in window:
        t = str(e.get("type") or "?")
        types[t] = types.get(t, 0) + 1
    types = dict(sorted(types.items(), key=lambda kv: (-kv[1], kv[0])))
    cost_events = sum(1 for e in window if _cost(e) > 0)
    intents = sum(1 for e in window if _is_intent(e))
    cost_ratio = round(cost_events / total, 4) if total else 0.0

    region_stats = {rid: {"id": rid, "name": names[rid], "events": 0, "good": 0, "cost": 0,
                          "blackout": 0, "net": 0, "trend": "安静"} for rid in order}
    for e in window:
        rs = region_stats.get(e.get("region_id"))
        if rs is None:
            continue
        rs["events"] += 1
        rs["cost" if _cost(e) > 0 else "good"] += 1
        if e.get("type") == "blackout":
            rs["blackout"] += 1
    for rs in region_stats.values():
        rs["net"] = rs["good"] - rs["cost"]
        rs["trend"] = _trend(rs)
    stats = {
        "events": total,
        "cost_events": cost_events,
        "cost_ratio": cost_ratio,
        "intents": intents,
        "busiest": _top_region(window),
        "types": types,
        "regions": list(region_stats.values()),
    }

    # headline
    headline = "这一周，街上照旧"
    for etype, verb in HEADLINE_RULES:
        rid = _top_region([e for e in window if e.get("type") == etype])
        if rid:
            headline = "这一周，%s%s" % (names.get(rid, rid), verb)
            break
    else:
        rid = stats["busiest"]
        if rid:
            headline = "这一周，%s最热闹" % names.get(rid, rid)

    # lines：先按分量选（同分量留早的），再按时间排
    ranked = sorted(range(total), key=lambda i: (-TIER.get(window[i].get("type"), 0), i))
    lines = []
    for i in sorted(ranked[:MAX_LINES]):
        e = window[i]
        name = names.get(e.get("region_id"), e.get("region_id") or "某处")
        lines.append("第%d天·%s·%s" % (_int(e.get("day"), 0), name, _clean_text(e.get("text"), name)))

    card_md = _render(start, to, headline, lines, stats)
    return {"period": [start, to], "headline": headline, "lines": lines, "stats": stats, "card_md": card_md}


def _render(start, to, headline, lines, stats):
    span = "第 %d 天" % to if start == to else "第 %d–%d 天" % (start, to)
    pct = int(round(100 * stats["cost_ratio"]))
    s1 = "事件 %d · 代价 %d（%d%%）· 意图 %d" % (stats["events"], stats["cost_events"], pct, stats["intents"])
    s2 = "类型：" + (" / ".join("%s %d" % kv for kv in stats["types"].items()) or "无")
    s3 = "九区：" + (" · ".join("%s%+d" % (r["name"], r["net"]) if r["net"] else "%s0" % r["name"]
                               for r in stats["regions"]) or "无记录")
    body = ["- " + x for x in lines] or ["- 这一周没有留下记录。"]
    parts = ["# %s·编年史（%s）" % (SIGN, span), "", headline, "", s1, s2, s3, ""] + body + ["", "%s·第 %d 天" % (SIGN, to)]
    return "\n".join(parts)


# ---------------------------------------------------------------- CLI
def _resolve(path):
    return path if os.path.isabs(path) else os.path.join(ROOT, path)


def write_card(card_md, path):
    path = _resolve(path)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(card_md.rstrip("\n") + "\n")
    return path


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="硅基地球 · 编年史卡（周卡）：从事件流派生，确定性、零模型")
    ap.add_argument("--days", type=int, default=DEFAULT_DAYS, help="往回看几天（默认 7）")
    ap.add_argument("--day", type=int, default=None, help="期末日（默认取事件流最大天）")
    ap.add_argument("--events", default=EVENTS, help="事件流 jsonl（默认 m-w2-clock/data/events.jsonl）")
    ap.add_argument("--out", default=None, help="写到这个 markdown 文件（相对 silicon-earth 根）；不带则只打印")
    args = ap.parse_args(argv)

    events = load_events(_resolve(args.events))
    day = args.day if args.day is not None else latest_day(events)
    result = chronicle(events, day, args.days)
    print(result["card_md"])
    if args.out:
        path = write_card(result["card_md"], args.out)
        a, b = result["period"]
        print("✓ 已写入 %s（第 %d–%d 天 · %d 条事件 · %d 行）" % (
            os.path.relpath(path, ROOT).replace("\\", "/"), a, b, result["stats"]["events"], len(result["lines"])),
            file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

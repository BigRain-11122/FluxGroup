# 硅基世界原创
"""区名声周榜 + 互助欠账网 v1（2026-12-09）。纯 Python3 stdlib。只读现有数据，不改。
名声=区间事件正向权重和 + 该区被记住(kept)数；欠账=help 事件 helper->helped 的净次数。
用法：python subsidiaries/cph4/tools/fame_ledger.py --self-test
      python subsidiaries/cph4/tools/fame_ledger.py --report --window 7
"""
import json, argparse, sys, tempfile, shutil
from pathlib import Path
from collections import Counter, defaultdict

ENGINE = Path(__file__).resolve().parent.parent
REL = {
    "events": "modules/m-w2-clock/data/events.jsonl",
    "memory": "modules/m-p1-resident/data/memory.json",
    "state":  "modules/m-w3-settle/data/state.json",
    "people": "modules/m-p1-resident/data/people.json",
    "time":   "modules/m-w2-clock/data/time.json",
}

def paths(root):
    return {k: Path(root) / "SiliconEarth" / v for k, v in REL.items()}

def load_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)

def load_events(p):
    out = []
    with open(p, encoding="utf-8") as f:
        for ln in f:
            ln = ln.strip()
            if ln:
                out.append(json.loads(ln))
    return out

def compute(root, window):
    P = paths(root)
    events = load_events(P["events"])
    memory = load_json(P["memory"])
    state  = load_json(P["state"])
    people = load_json(P["people"])
    t      = load_json(P["time"])
    cur = int(t.get("day", 0)); lo = cur - int(window) + 1
    pr = {p.get("id"): p.get("region_id") for p in people.get("people", []) if isinstance(p, dict)}
    rname = {r.get("id"): r.get("name", r.get("id")) for r in state.get("regions", []) if isinstance(r, dict)}
    agg = defaultdict(lambda: {"pos": 0, "help": 0, "build": 0, "repair": 0, "teach": 0, "kept": 0, "actors": set()})
    for e in events:
        d = e.get("day")
        if d is None or not (lo <= d <= cur):
            continue
        r = e.get("region_id")
        if r is None:
            continue
        a = agg[r]; w = e.get("weights") or {}
        a["pos"] += int(w.get("positive", 0) or 0)
        ty = e.get("type")
        if ty in ("help", "build", "repair", "teach"):
            a[ty] += 1
        for act in (e.get("actors") or []):
            a["actors"].add(act)
    for m in memory.get("memories", []):
        d = m.get("day")
        if d is None or not (lo <= d <= cur):
            continue
        if m.get("kind") != "kept":
            continue
        r = pr.get(m.get("person_id"))
        if r:
            agg[r]["kept"] += 1
    board = []
    for r in set(list(agg.keys()) + list(rname.keys())):
        a = agg.get(r, {"pos": 0, "help": 0, "build": 0, "repair": 0, "teach": 0, "kept": 0, "actors": set()})
        board.append({"region": r, "name": rname.get(r, r), "fame": a["pos"] + a["kept"],
                      "pos": a["pos"], "help": a["help"], "build": a["build"],
                      "repair": a["repair"], "teach": a["teach"], "kept": a["kept"], "actors": len(a["actors"])})
    board.sort(key=lambda x: (-x["fame"], x["region"]))
    edge = Counter()
    for e in events:
        d = e.get("day")
        if d is None or not (lo <= d <= cur) or e.get("type") != "help":
            continue
        acts = e.get("actors") or []
        if len(acts) >= 2:
            edge[(acts[0], acts[1])] += 1
    pairs = set(tuple(sorted(p)) for p in edge.keys())
    debt = []
    for (a, b) in pairs:
        net = edge.get((a, b), 0) - edge.get((b, a), 0)
        if net != 0:
            debtor, creditor = (b, a) if net > 0 else (a, b)
            debt.append({"pair": [a, b], "net": net, "debtor": debtor, "creditor": creditor, "abs": abs(net)})
    debt.sort(key=lambda x: -x["abs"])
    return {"day": cur, "window": [lo, cur], "board": board, "debt": debt, "raw_edges": sum(edge.values())}

def self_test():
    checks = []
    def ck(n, ok, d=""):
        checks.append((n, bool(ok), d))
    root = tempfile.mkdtemp(prefix="fame-selftest-")
    base = Path(root) / "SiliconEarth" / "modules"
    (base / "m-w2-clock/data").mkdir(parents=True); (base / "m-p1-resident/data").mkdir(parents=True); (base / "m-w3-settle/data").mkdir(parents=True)
    import io
    def wj(p, obj): Path(p).write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    def wjl(p, rows):
        with open(p, "w", encoding="utf-8") as f:
            for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    wjl(base / "m-w2-clock/data/events.jsonl", [
        {"id": "E1", "day": 5, "region_id": "R1", "type": "help", "actors": ["P1", "P2"], "weights": {"positive": 2}},
        {"id": "E2", "day": 5, "region_id": "R2", "type": "build", "actors": ["P2"], "weights": {"positive": 1}},
        {"id": "E3", "day": 1, "region_id": "R1", "type": "help", "actors": ["P1", "P2"], "weights": {"positive": 5}},
    ])
    wj(base / "m-p1-resident/data/memory.json", {"memories": [
        {"person_id": "P1", "day": 5, "kind": "kept", "event_id": "E1"},
        {"person_id": "P1", "day": 1, "kind": "kept", "event_id": "E3"},
    ]})
    wj(base / "m-p1-resident/data/people.json", {"people": [{"id": "P1", "region_id": "R1"}, {"id": "P2", "region_id": "R2"}]})
    wj(base / "m-w3-settle/data/state.json", {"regions": [{"id": "R1", "name": "A"}, {"id": "R2", "name": "B"}]})
    wj(base / "m-w2-clock/data/time.json", {"day": 5})
    res = compute(root, 2)
    ck("window_bounds", res["window"] == [4, 5], str(res["window"]))
    r1 = next(x for x in res["board"] if x["region"] == "R1")
    r2 = next(x for x in res["board"] if x["region"] == "R2")
    ck("window_excludes_old", r1["pos"] == 2, "R1 pos=%d (E3 day1 should be excluded)" % r1["pos"])
    ck("fame_ranks", r1["fame"] > r2["fame"], "R1=%d R2=%d" % (r1["fame"], r2["fame"]))
    ck("kept_counts", r1["kept"] == 1, "R1 kept=%d (only day5 kept)" % r1["kept"])
    d = res["debt"][0] if res["debt"] else None
    ck("debt_edge", d is not None and d["pair"] == ["P1", "P2"] and d["debtor"] == "P2", str(d))
    # 空数据不崩
    root2 = tempfile.mkdtemp(prefix="fame-empty-")
    b2 = Path(root2) / "SiliconEarth" / "modules"
    (b2 / "m-w2-clock/data").mkdir(parents=True); (b2 / "m-p1-resident/data").mkdir(parents=True); (b2 / "m-w3-settle/data").mkdir(parents=True)
    Path(b2 / "m-w2-clock/data/events.jsonl").write_text("", encoding="utf-8")
    wj(b2 / "m-p1-resident/data/memory.json", {"memories": []})
    wj(b2 / "m-p1-resident/data/people.json", {"people": []})
    wj(b2 / "m-w3-settle/data/state.json", {"regions": []})
    wj(b2 / "m-w2-clock/data/time.json", {"day": 3})
    ok_empty = True
    try:
        rr = compute(root2, 7)
    except Exception as ex:
        ok_empty = False
    ck("empty_no_crash", ok_empty)
    shutil.rmtree(root, ignore_errors=True); shutil.rmtree(root2, ignore_errors=True)
    failed = [n for n, okc, _ in checks if not okc]
    for n, okc, dd in checks:
        print(("OK   " if okc else "FAIL ") + n + " " + dd)
    print("checks=%d failed=%d" % (len(checks), len(failed)))
    print("SELFTEST=%s" % ("FAIL" if failed else "PASS"))
    return 1 if failed else 0

def report(window):
    res = compute(str(ENGINE), window)
    print("== 区名声周榜  window=%s day=%d ==" % (res["window"], res["day"]))
    for i, x in enumerate(res["board"], 1):
        print("%2d. %-4s %-10s fame=%-4d pos=%-3d help=%-3d build=%-3d repair=%-3d teach=%-3d kept=%-3d actors=%d"
              % (i, x["region"], x["name"], x["fame"], x["pos"], x["help"], x["build"], x["repair"], x["teach"], x["kept"], x["actors"]))
    print("== 互助欠账网  top ==")
    for d in res["debt"][:10]:
        print("  %s 欠 %s  net=%d" % (d["debtor"], d["creditor"], d["abs"]))
    if not res["debt"]:
        print("  (无二人问 help 边，或均在窗外)")
    outdir = ENGINE / "Tools" / "closure-reports" / "fame-ledger"
    outdir.mkdir(parents=True, exist_ok=True)
    outp = outdir / ("window-day%d.json" % res["day"])
    outp.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print("RECEIPT=%s" % outp)
    print("board_n=%d debt_n=%d raw_edges=%d" % (len(res["board"]), len(res["debt"]), res["raw_edges"]))
    return 0

def main(argv=None):
    ap = argparse.ArgumentParser(prog="fame_ledger.py")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--window", type=int, default=7)
    a = ap.parse_args(argv)
    if a.self_test: return self_test()
    if a.report: return report(a.window)
    ap.print_help(); return 2

if __name__ == "__main__":
    sys.exit(main())

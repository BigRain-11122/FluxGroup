# -*- coding: utf-8 -*-
"""m-w2-clock · 1000 天长跑漂移观测（B16）

在**临时副本**里把世界推进 N 天（默认 1000），量六项漂移，输出 JSON（stdout / --json-out），
并可渲染人读报告（--report-out）。真实仓库只读：脚本把 modules/ CONTRACTS/ tools/ 复制到
tempfile 目录，先用 tools/setup.py 建一个第 0 天的干净世界，之后每一天的推进（意图 → 引擎 →
派生 → 结算）都发生在副本里。

为什么要副本：引擎按日写 events.jsonl / time.json，派生写 memory.json / bonds.json，结算写
state.json，全是 gitignore 的运行时状态；在真树里跑 1000 天就是把真实世界推进 1000 天。
本脚本跑完会复核真树（本工作树 + 主工作树）的运行时文件 sha256 未变，写进 JSON 的 isolation 段。

指标（六项）
  1. 事件类型分布  build/help/teach/repair/gather/weather/blackout/slip/breach 前后占比
  2. 九区 positivity 均值 / 极差 / growing 区数（用 m-w3-settle/settle.py 的 fold_state 折叠）
  3. 居民记忆条数与人均（memory.json）
  4. 意图 → 事件转换率（intent-conversions.jsonl 行数 / 天）
  5. 速度：总耗时、每天平均秒
  6. 单调性/爆炸：任一类型在**连续 200 天窗口**内占比 >60% = 塌缩；
     positivity 原始折叠值 <0 或 >100 = 越界

seed 的含义：引擎的随机按绝对日号派生（random.Random(day*7919)），所以一条轨迹由**起始日**唯一
确定。--seed 就是起始日，默认 0（从第 1 天起跑）；同 seed + 同 days 逐字节可复跑，换 seed 就是
换一段 1000 天。种子世界（data/regions/*.json、seed.json 等）来自 git 里的输入，不是运行时状态。

运行：
  python modules/m-w2-clock/tools/drift_1000.py --days 1000 --seed 0
  python modules/m-w2-clock/tools/drift_1000.py --days 60 --seed 0 --report-out /tmp/r.md
"""
import argparse
import collections
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(MOD))  # silicon-earth/
PY = sys.executable

TYPES = ["build", "help", "teach", "repair", "gather", "weather", "blackout", "slip", "breach"]
# 运行时状态（gitignore 的生成物）：复制时一律不带走，保证从 git 输入起跑
GENERATED = {
    "events.jsonl", "time.json", "intent-conversions.jsonl", "faction-trace.jsonl",
    "state.json", "supply.json", "baseline-migration.jsonl", "memory.json", "people.json",
    "bonds.json", "player-receipts.jsonl",
}
RUNTIME_REL = [
    "modules/m-w2-clock/data/events.jsonl",
    "modules/m-w2-clock/data/time.json",
    "modules/m-w2-clock/data/intent-conversions.jsonl",
    "modules/m-p1-resident/data/memory.json",
    "modules/m-p1-resident/data/people.json",
    "modules/m-p1-resident/data/bonds.json",
    "modules/m-w3-settle/data/state.json",
]
COLLAPSE_SHARE = 0.60
COLLAPSE_WINDOW = 200


# ---------------------------------------------------------------- 基础设施
def read_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def sha256(path):
    if not os.path.exists(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sh(cwd, *args, timeout=3600):
    return subprocess.run([PY] + list(args), cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def fresh():
    """modules/ + CONTRACTS/ + tools/ 的干净副本（写法对齐 m-p1-resident/tests/test_intent_loop.py: fresh()）。"""
    tmp = tempfile.mkdtemp(prefix="drift-")

    def ign(_d, names):
        skip = {"__pycache__", ".git", "dist", "behavior", "Library", "Temp", "Logs", "obj",
                "Build", "UserSettings", "project", "Archive", "Builds"}
        return [n for n in names if n in skip or n.endswith(".pyc") or n in GENERATED]

    for d in ("modules", "CONTRACTS", "tools"):
        shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, d), ignore=ign)
    return tmp


def real_trees():
    """真树清单：本工作树 + git 记的主工作树（副本跑完后要复核它们没被动过）。"""
    trees = [("worktree", ROOT)]
    try:
        p = subprocess.run(["git", "-C", ROOT, "worktree", "list", "--porcelain"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if p.returncode == 0:
            for line in p.stdout.splitlines():
                if line.startswith("worktree "):
                    main = line[len("worktree "):].strip()
                    cand = os.path.join(main, "silicon-earth")
                    if os.path.isdir(cand) and os.path.abspath(cand) != os.path.abspath(ROOT):
                        trees.append(("main", cand))
                    break
    except Exception:
        pass
    return trees


def snapshot(trees):
    out = {}
    for label, root in trees:
        for rel in RUNTIME_REL:
            h = sha256(os.path.join(root, rel))
            if h:
                out["%s|%s" % (label, rel)] = h
    return out


class Tail(object):
    """只读追加进来的新行（引擎/痕迹是单写者、逐行 flush+fsync，按字节偏移取即可）。"""

    def __init__(self, path):
        self.path = path
        self.off = os.path.getsize(path) if os.path.exists(path) else 0

    def new_lines(self):
        if not os.path.exists(self.path):
            return []
        size = os.path.getsize(self.path)
        if size <= self.off:
            return []
        with open(self.path, "rb") as f:
            f.seek(self.off)
            data = f.read()
        self.off = size
        return [ln for ln in data.decode("utf-8", "replace").splitlines() if ln.strip()]


# ---------------------------------------------------------------- 指标
def path_in(tmp, rel):
    return os.path.join(tmp, rel)


def regions_and_base(tmp):
    regions = read_json(path_in(tmp, "modules/m-w1-regions/data/regions.json"))["regions"]
    base = (read_json(path_in(tmp, "modules/m-w3-settle/data/baseline.json")) or {"baseline": {}})["baseline"]
    bands = read_json(path_in(tmp, "CONTRACTS/world.schema.json"))["state_bands"]
    bands = {k: v for k, v in bands.items() if k != "note"}
    return regions, base, bands


def fold(tmp, regions, base):
    """positivity 的确定性折叠（唯一实现来自 m-w3-settle/settle.py: fold_state），返回原始值（不 clamp）。"""
    settle = load_module(path_in(tmp, "modules/m-w3-settle/settle.py"), "drift_settle")
    pos, counts, bad = settle.fold_state(regions, base, path_in(tmp, "modules/m-w2-clock/data/events.jsonl"))
    return pos, counts, bad


def band_of(p, bands):
    for name, (lo, hi) in bands.items():
        if lo <= p <= hi:
            return name
    return "waiting"


def positivity_block(tmp, regions, base, bands, day):
    pos, counts, bad = fold(tmp, regions, base)
    rows = []
    for r in regions:
        raw = pos[r["id"]]
        p = max(0, min(100, int(round(raw))))
        rows.append({"id": r["id"], "name": r["name"], "positivity": p, "raw": round(raw, 2),
                     "state": band_of(p, bands), "events": counts[r["id"]]})
    vals = [x["positivity"] for x in rows]
    return {
        "day": day,
        "mean": round(sum(vals) / len(vals), 2) if vals else 0.0,
        "spread": (max(vals) - min(vals)) if vals else 0,
        "growing": sum(1 for x in rows if x["state"] == "growing"),
        "bad_lines": bad,
        "regions": rows,
        "raw_min": round(min(x["raw"] for x in rows), 2) if rows else 0.0,
        "raw_max": round(max(x["raw"] for x in rows), 2) if rows else 0.0,
    }


def memory_block(tmp, people_n, day):
    mem = (read_json(path_in(tmp, "modules/m-p1-resident/data/memory.json")) or {}).get("memories", [])
    n = len(mem)
    return {"day": day, "entries": n, "per_capita": round(n / people_n, 3) if people_n else 0.0,
            "people": people_n}


def type_shares(counts):
    total = sum(counts.values())
    return {t: (round(counts.get(t, 0) / total, 4) if total else 0.0) for t in TYPES}, total


def window_counts(day_counts, days_list):
    agg = collections.Counter()
    for d in days_list:
        agg.update(day_counts.get(d, {}))
    return agg


def monotonic_block(day_counts, days_list, pos_min, pos_max, days):
    """塌缩（连续 200 天某类型 >60%）与越界（positivity <0 或 >100）。"""
    n = len(days_list)
    prefix = [collections.Counter()]
    for d in days_list:
        c = prefix[-1].copy()
        c.update(day_counts.get(d, {}))
        prefix.append(c)

    max_share = {t: {"share": 0.0, "window": None} for t in TYPES}
    collapse_windows = []
    # 判据要满 200 天才成立；不满时仍按现有长度算最高占比，只为看清趋势（不判塌缩）
    wsize = min(COLLAPSE_WINDOW, n)
    if wsize:
        for s in range(0, n - wsize + 1):
            e = s + wsize
            agg = collections.Counter()
            for t in TYPES:
                agg[t] = prefix[e].get(t, 0) - prefix[s].get(t, 0)
            shares, total = type_shares(agg)
            if not total:
                continue
            for t in TYPES:
                if shares[t] > max_share[t]["share"]:
                    max_share[t] = {"share": shares[t], "window": [days_list[s], days_list[e - 1]]}
                if wsize == COLLAPSE_WINDOW and shares[t] > COLLAPSE_SHARE:
                    collapse_windows.append({"type": t, "share": shares[t],
                                             "window": [days_list[s], days_list[e - 1]]})

    oor = []
    if pos_min < 0 or pos_max > 100:
        oor.append({"metric": "positivity", "min": pos_min, "max": pos_max})

    return {
        "collapse_threshold": COLLAPSE_SHARE,
        "collapse_window_days": COLLAPSE_WINDOW,
        "collapse_checked": n >= COLLAPSE_WINDOW,
        "collapse": bool(collapse_windows),
        "collapse_windows": collapse_windows[:20],
        "collapse_window_count": len(collapse_windows),
        "max_share": {t: max_share[t] for t in TYPES},
        "out_of_range": oor,
        "positivity_range": {"min": pos_min, "max": pos_max},
    }


# ---------------------------------------------------------------- 主流程
def run(days, seed, keep=False, verbose=False):
    t_all = time.time()
    trees = real_trees()
    guards0 = snapshot(trees)

    tmp = fresh()
    try:
        p = sh(tmp, "tools/setup.py")
        if p.returncode != 0:
            raise RuntimeError("setup 失败：%s" % ((p.stdout or "") + (p.stderr or ""))[-600:])

        time_path = path_in(tmp, "modules/m-w2-clock/data/time.json")
        events_path = path_in(tmp, "modules/m-w2-clock/data/events.jsonl")
        trace_path = path_in(tmp, "modules/m-w2-clock/data/intent-conversions.jsonl")
        people_path = path_in(tmp, "modules/m-p1-resident/data/people.json")

        # seed = 起始日：引擎按绝对日号派生随机，所以轨迹由起始日唯一确定
        if seed != 0:
            with open(time_path, "w", encoding="utf-8") as f:
                json.dump({"version": "1.1", "day": seed, "seq": 0}, f, ensure_ascii=False, indent=2)
            open(events_path, "w").close()
            if os.path.exists(trace_path):
                os.remove(trace_path)

        people_n = len(read_json(people_path)["people"])
        regions, base, bands = regions_and_base(tmp)
        start_day = int(read_json(time_path)["day"])

        # ---- 基线
        pos0 = positivity_block(tmp, regions, base, bands, start_day)
        mem0 = memory_block(tmp, people_n, start_day)
        baseline = {
            "day": start_day,
            "positivity": pos0,
            "memory": mem0,
            "intent_lines": 0,
            "events": 0,
        }

        day_counts = {}
        intent_per_day = {}
        ev_tail = Tail(events_path)
        ic_tail = Tail(trace_path)
        checkpoints = []
        pos_min, pos_max = pos0["raw_min"], pos0["raw_max"]
        check_every = max(25, min(50, days // 10 or 25))

        t0 = time.time()
        step_sec = collections.Counter()
        for i in range(days):
            d = start_day + i
            out = "modules/m-p1-resident/data/behavior/agent-%d.json" % d
            ta = time.time()
            p = sh(tmp, "modules/m-p1-resident/src/cognition/agent_core.py", "intents",
                   "--day", str(d), "--out", out)
            step_sec["intents"] += time.time() - ta
            if p.returncode != 0:
                raise RuntimeError("意图清单失败（第 %d 天）：%s" % (d, (p.stderr or p.stdout)[-400:]))
            ta = time.time()
            p = sh(tmp, "modules/m-w2-clock/engine.py", "1")
            step_sec["engine"] += time.time() - ta
            if p.returncode != 0:
                raise RuntimeError("引擎推进失败（第 %d 天）：%s" % (d, (p.stderr or p.stdout)[-400:]))
            for line in ev_tail.new_lines():
                try:
                    ev = json.loads(line)
                    d2 = int(ev["day"])
                    day_counts.setdefault(d2, collections.Counter())[ev.get("type", "?")] += 1
                except Exception:
                    continue
            for line in ic_tail.new_lines():
                try:
                    intent_per_day[int(json.loads(line)["day"])] = intent_per_day.get(int(json.loads(line)["day"]), 0) + 1
                except Exception:
                    continue
            ta = time.time()
            p = sh(tmp, "modules/m-p1-resident/cli.py", "derive")
            step_sec["derive"] += time.time() - ta
            if p.returncode != 0:
                raise RuntimeError("派生失败（第 %d 天）：%s" % (d, (p.stderr or p.stdout)[-400:]))
            ta = time.time()
            p = sh(tmp, "modules/m-w3-settle/settle.py")
            step_sec["settle"] += time.time() - ta
            if p.returncode != 0:
                raise RuntimeError("结算失败（第 %d 天）：%s" % (d, (p.stderr or p.stdout)[-400:]))

            if (i + 1) % check_every == 0 or i == days - 1:
                pb = positivity_block(tmp, regions, base, bands, d + 1)
                pos_min, pos_max = min(pos_min, pb["raw_min"]), max(pos_max, pb["raw_max"])
                checkpoints.append({"day": d + 1, "mean": pb["mean"], "spread": pb["spread"],
                                    "growing": pb["growing"], "raw_min": pb["raw_min"],
                                    "raw_max": pb["raw_max"]})
            if verbose or (i + 1) % 100 == 0:
                sys.stderr.write("  · 第 %d/%d 天 · 已用 %.0fs\n" % (i + 1, days, time.time() - t0))
                sys.stderr.flush()
        total_sec = time.time() - t0

        end_day = start_day + days
        pos1 = positivity_block(tmp, regions, base, bands, end_day)
        mem1 = memory_block(tmp, people_n, end_day)
        pos_min, pos_max = min(pos_min, pos1["raw_min"]), max(pos_max, pos1["raw_max"])

        days_list = list(range(start_day + 1, end_day + 1))
        w = 60 if days >= 180 else max(1, days // 3)
        base_window = days_list[:w]
        final_window = days_list[-w:]

        cb, tb = type_shares(window_counts(day_counts, base_window))
        cf, tf = type_shares(window_counts(day_counts, final_window))
        cc, tc = type_shares(window_counts(day_counts, days_list))

        intent_total = sum(intent_per_day.values())
        base_intent = sum(intent_per_day.get(d, 0) for d in base_window)
        final_intent = sum(intent_per_day.get(d, 0) for d in final_window)

        mono = monotonic_block(day_counts, days_list, pos_min, pos_max, days)

        guards1 = snapshot(trees)
        changed = {k: {"before": guards0.get(k), "after": guards1.get(k)}
                   for k in set(guards0) | set(guards1) if guards0.get(k) != guards1.get(k)}

        def pct(x):
            return round(x * 100, 1)

        res = {
            "version": "1.0",
            "task": "B16",
            "generated_by": "modules/m-w2-clock/tools/drift_1000.py",
            "seed": seed,
            "start_day": start_day,
            "days": days,
            "end_day": end_day,
            "window_days": w,
            "people": people_n,
            "regions": len(regions),
            "isolation": {
                "mode": "temp-copy",
                "source": ROOT,
                "copy": tmp,
                "kept": bool(keep),
                "real_trees": [{"label": l, "root": r} for l, r in trees],
                "guarded_files": len(guards0),
                "real_state_unchanged": not changed,
                "changed": changed,
            },
            "metrics": {
                "event_types": {
                    "baseline": {"window": [base_window[0], base_window[-1]], "counts": {t: window_counts(day_counts, base_window).get(t, 0) for t in TYPES}, "shares": cb, "total": tb},
                    "final": {"window": [final_window[0], final_window[-1]], "counts": {t: window_counts(day_counts, final_window).get(t, 0) for t in TYPES}, "shares": cf, "total": tf},
                    "cumulative": {"counts": {t: cc[t] for t in TYPES}, "shares": cc, "total": tc},
                    "delta_pp": {t: round((cf[t] - cb[t]) * 100, 1) for t in TYPES},
                    "baseline_pct": {t: pct(cb[t]) for t in TYPES},
                    "final_pct": {t: pct(cf[t]) for t in TYPES},
                    "cumulative_pct": {t: pct(cc[t]) for t in TYPES},
                },
                "positivity": {
                    "baseline": {k: pos0[k] for k in ("day", "mean", "spread", "growing", "raw_min", "raw_max")},
                    "final": {k: pos1[k] for k in ("day", "mean", "spread", "growing", "raw_min", "raw_max")},
                    "regions": [{"id": a["id"], "name": a["name"],
                                 "baseline": a["positivity"], "final": b["positivity"],
                                 "delta": b["positivity"] - a["positivity"],
                                 "state_baseline": a["state"], "state_final": b["state"]}
                                for a, b in zip(pos0["regions"], pos1["regions"])],
                    "checkpoints": checkpoints,
                },
                "memory": {
                    "baseline": mem0,
                    "final": mem1,
                    "delta_entries": mem1["entries"] - mem0["entries"],
                    "growth_x": round(mem1["entries"] / mem0["entries"], 2) if mem0["entries"] else None,
                },
                "intent_conversion": {
                    "baseline": {"window": [base_window[0], base_window[-1]], "lines": base_intent,
                                 "per_day": round(base_intent / len(base_window), 2)},
                    "final": {"window": [final_window[0], final_window[-1]], "lines": final_intent,
                              "per_day": round(final_intent / len(final_window), 2)},
                    "cumulative": {"lines": intent_total, "per_day": round(intent_total / days, 2)},
                    "events_per_day": round(tc / days, 2) if days else 0.0,
                },
                "speed": {
                    "total_sec": round(total_sec, 1),
                    "sec_per_day": round(total_sec / days, 3) if days else 0.0,
                    "events_per_day": round(tc / days, 2) if days else 0.0,
                    "step_sec_per_day": {k: round(step_sec[k] / days, 3) for k in ("intents", "engine", "derive", "settle")} if days else {},
                },
                "monotonic": mono,
            },
        }

        res["verdict"] = {
            "collapse": mono["collapse"],
            "collapse_checked": mono["collapse_checked"],
            "out_of_range": bool(mono["out_of_range"]),
            "real_state_unchanged": not changed,
        }
        res["report_anchors"] = anchors(res)
        return res
    finally:
        if keep:
            sys.stderr.write("副本保留在：%s\n" % tmp)
        else:
            shutil.rmtree(tmp, ignore_errors=True)


def f1(x):
    return "%.1f" % x


def f2(x):
    return "%.2f" % x


def f3(x):
    return "%.3f" % x


def anchors(res):
    m = res["metrics"]
    return {
        "days": str(res["days"]),
        "people": str(res["people"]),
        "event_total": str(m["event_types"]["cumulative"]["total"]),
        "event_total_baseline_window": str(m["event_types"]["baseline"]["total"]),
        "event_total_final_window": str(m["event_types"]["final"]["total"]),
        "positivity_mean_baseline": f2(m["positivity"]["baseline"]["mean"]),
        "positivity_mean_final": f2(m["positivity"]["final"]["mean"]),
        "positivity_spread_baseline": str(m["positivity"]["baseline"]["spread"]),
        "positivity_spread_final": str(m["positivity"]["final"]["spread"]),
        "growing_baseline": str(m["positivity"]["baseline"]["growing"]),
        "growing_final": str(m["positivity"]["final"]["growing"]),
        "memory_baseline": str(m["memory"]["baseline"]["entries"]),
        "memory_final": str(m["memory"]["final"]["entries"]),
        "memory_per_capita_final": f3(m["memory"]["final"]["per_capita"]),
        "intent_per_day_baseline": f2(m["intent_conversion"]["baseline"]["per_day"]),
        "intent_per_day_final": f2(m["intent_conversion"]["final"]["per_day"]),
        "intent_total": str(m["intent_conversion"]["cumulative"]["lines"]),
        "total_sec": f1(m["speed"]["total_sec"]),
        "sec_per_day": f3(m["speed"]["sec_per_day"]),
        "collapse": "是" if res["verdict"]["collapse"] else "否",
        "out_of_range": "是" if res["verdict"]["out_of_range"] else "否",
    }


# ---------------------------------------------------------------- 报告
def render_report(res):
    m = res["metrics"]
    a = res["report_anchors"]
    et = m["event_types"]
    po = m["positivity"]
    me = m["memory"]
    ic = m["intent_conversion"]
    sp = m["speed"]
    mo = m["monotonic"]
    iso = res["isolation"]

    L = []
    L.append("# B16 · 1000 天长跑漂移观测")
    L.append("")
    L.append("> 由 `modules/m-w2-clock/tools/drift_1000.py` 在**临时副本**里跑出，报告与 JSON 同一份数据，"
             "字段逐一对齐（见依赖 §复跑）。真实仓库只读。")
    L.append("")
    L.append("## 结论")
    L.append("")
    if res["verdict"]["collapse"]:
        L.append("- **塌缩：有** —— 有类型在连续 %d 天窗口内占比超过 %.0f%%，明细见 §6。"
                 % (mo["collapse_window_days"], mo["collapse_threshold"] * 100))
    elif mo["collapse_checked"]:
        L.append("- **塌缩：无** —— %d 天全程没有任何类型在连续 %d 天窗口内占比超过 %.0f%%。"
                 % (res["days"], mo["collapse_window_days"], mo["collapse_threshold"] * 100))
    else:
        L.append("- **塌缩：未判定** —— 样本不足 %d 天，构不成一个完整判据窗口。" % mo["collapse_window_days"])
    if res["verdict"]["out_of_range"]:
        L.append("- **越界：有** —— positivity 原始折叠值越出 0–100：%s。" % json.dumps(mo["out_of_range"], ensure_ascii=False))
    else:
        L.append("- **越界：无** —— 全程 positivity 原始折叠值都落在 [%.1f, %.1f]，未越出 0–100。"
                 % (mo["positivity_range"]["min"], mo["positivity_range"]["max"]))
    L.append("- **真实世界零改动**：%s（复核 %d 个运行时文件 sha256）。"
             % ("是" if iso["real_state_unchanged"] else "**否**", iso["guarded_files"]))
    L.append("- 速度：%s 秒 / %s 天 = **%s 秒每天**（%s 条事件）。" % (a["total_sec"], a["days"], a["sec_per_day"], a["event_total"]))
    L.append("")
    L.append("## 1 方法与口径")
    L.append("")
    L.append("| 项 | 值 |")
    L.append("| --- | --- |")
    L.append("| 隔离方式 | 把 `modules/` + `CONTRACTS/` + `tools/` 复制到临时目录，`tools/setup.py` 建第 %d 天干净世界 |" % res["start_day"])
    L.append("| 副本位置 | `%s`（跑完%s） |" % (iso["copy"], "保留" if iso["kept"] else "删除"))
    L.append("| seed（起始日） | %d —— 引擎按绝对日号派生随机，同 seed 同天数逐字节可复跑 |" % res["seed"])
    L.append("| 天数 | %d（第 %d 天 → 第 %d 天） |" % (res["days"], res["start_day"], res["end_day"]))
    L.append("| 世界规模 | %s 名居民 · %d 块区域 |" % (a["people"], res["regions"]))
    L.append("| 每日流水线 | 意图清单 → 引擎推进 → 派生（记忆/关系）→ 结算（positivity），与 `tools/advance.py` 同序 |")
    L.append("| 基线窗口 | 第 %d–%d 天（%d 天） |" % (et["baseline"]["window"][0], et["baseline"]["window"][1], res["window_days"]))
    L.append("| 末期窗口 | 第 %d–%d 天（%d 天） |" % (et["final"]["window"][0], et["final"]["window"][1], res["window_days"]))
    L.append("")
    L.append("## 2 六项指标前后对照")
    L.append("")
    L.append("### 2.1 事件类型分布（窗口内占比 %）")
    L.append("")
    L.append("| 类型 | 基线窗口 | 末期窗口 | Δ（百分点） | 全程 |")
    L.append("| --- | ---: | ---: | ---: | ---: |")
    for t in TYPES:
        L.append("| %s | %s | %s | %+.1f | %s |"
                 % (t, f1(et["baseline_pct"][t]), f1(et["final_pct"][t]), et["delta_pp"][t], f1(et["cumulative_pct"][t])))
    L.append("| **合计条数** | %d | %d | — | %d |"
             % (et["baseline"]["total"], et["final"]["total"], et["cumulative"]["total"]))
    L.append("")
    L.append("### 2.2 九区 positivity")
    L.append("")
    L.append("| 指标 | 基线（第 %d 天） | 第 %d 天 | Δ |" % (po["baseline"]["day"], po["final"]["day"]))
    L.append("| --- | ---: | ---: | ---: |")
    L.append("| 均值 | %s | %s | %+.2f |" % (a["positivity_mean_baseline"], a["positivity_mean_final"],
                                               po["final"]["mean"] - po["baseline"]["mean"]))
    L.append("| 极差（max−min） | %s | %s | %+d |" % (a["positivity_spread_baseline"], a["positivity_spread_final"],
                                                     po["final"]["spread"] - po["baseline"]["spread"]))
    L.append("| growing 区数（70–100） | %s | %s | %+d |" % (a["growing_baseline"], a["growing_final"],
                                                            po["final"]["growing"] - po["baseline"]["growing"]))
    L.append("| 原始折叠最小值 | %.2f | %.2f | — |" % (po["baseline"]["raw_min"], po["final"]["raw_min"]))
    L.append("| 原始折叠最大值 | %.2f | %.2f | — |" % (po["baseline"]["raw_max"], po["final"]["raw_max"]))
    L.append("")
    L.append("| 区域 | 基线 | 末期 | Δ | 基线状态 | 末期状态 |")
    L.append("| --- | ---: | ---: | ---: | --- | --- |")
    for r in po["regions"]:
        L.append("| %s（%s） | %d | %d | %+d | %s | %s |"
                 % (r["name"], r["id"], r["baseline"], r["final"], r["delta"], r["state_baseline"], r["state_final"]))
    L.append("")
    L.append("### 2.3 居民记忆")
    L.append("")
    L.append("| 指标 | 基线（第 %d 天） | 第 %d 天 | Δ |" % (me["baseline"].get("day", res["start_day"]), res["end_day"]))
    L.append("| --- | ---: | ---: | ---: |")
    L.append("| 记忆条数 | %s | %s | %+d |" % (a["memory_baseline"], a["memory_final"], me["delta_entries"]))
    L.append("| 人均条数 | %s | %s | %+.3f |" % (f3(me["baseline"]["per_capita"]), a["memory_per_capita_final"],
                                                 me["final"]["per_capita"] - me["baseline"]["per_capita"]))
    L.append("| 增长倍数 | — | %s× | — |" % (f2(me["growth_x"]) if me["growth_x"] is not None else "—"))
    L.append("")
    L.append("### 2.4 意图 → 事件转换率")
    L.append("")
    L.append("| 指标 | 基线窗口 | 末期窗口 | 全程 |")
    L.append("| --- | ---: | ---: | ---: |")
    L.append("| 转换行数 | %d | %d | %s |" % (ic["baseline"]["lines"], ic["final"]["lines"], a["intent_total"]))
    L.append("| 行 / 天 | %s | %s | %s |" % (a["intent_per_day_baseline"], a["intent_per_day_final"],
                                            f2(ic["cumulative"]["per_day"])))
    L.append("")
    L.append("### 2.5 速度")
    L.append("")
    L.append("| 指标 | 值 |")
    L.append("| --- | ---: |")
    L.append("| 总耗时（秒） | %s |" % a["total_sec"])
    L.append("| 每天平均（秒） | %s |" % a["sec_per_day"])
    L.append("| 每天平均事件 | %s |" % f2(sp["events_per_day"]))
    for k, label in (("intents", "意图清单"), ("engine", "引擎推进"), ("derive", "派生（记忆/关系）"), ("settle", "结算")):
        if k in sp.get("step_sec_per_day", {}):
            L.append("| └ %s（秒/天） | %s |" % (label, f3(sp["step_sec_per_day"][k])))
    L.append("")
    L.append("### 2.6 单调性 / 爆炸")
    L.append("")
    L.append("判据：某类型在**连续 %d 天窗口**内占比 >%.0f%% 记为塌缩；positivity 原始折叠值 <0 或 >100 记为越界。"
             "下表按 min(%d, 天数) 的滑动窗口统计最高占比。" % (mo["collapse_window_days"], mo["collapse_threshold"] * 100,
                                                       mo["collapse_window_days"]))
    L.append("")
    L.append("| 类型 | 窗口内最高占比 | 出现窗口 |")
    L.append("| --- | ---: | --- |")
    for t in TYPES:
        ms = mo["max_share"][t]
        win = "%d–%d" % tuple(ms["window"]) if ms["window"] else "—"
        L.append("| %s | %s%% | %s |" % (t, f1(ms["share"] * 100), win))
    L.append("")
    L.append("- 塌缩：**%s**（命中窗口 %d 个%s）" % (
        a["collapse"], mo["collapse_window_count"],
        "" if mo["collapse_checked"] else "；样本不足 %d 天，此处只给最高占比" % mo["collapse_window_days"]))
    L.append("- 越界：**%s**（positivity 全程范围 [%.1f, %.1f]）" % (a["out_of_range"], mo["positivity_range"]["min"], mo["positivity_range"]["max"]))
    L.append("")
    L.append("## 3 建议")
    L.append("")
    for s in suggestions(res):
        L.append("- " + s)
    L.append("")
    L.append("## 4 复跑")
    L.append("")
    L.append("```bash")
    L.append("# 1000 天（约 %s 分钟），JSON 到 stdout" % f1(res["metrics"]["speed"]["total_sec"] / 60))
    L.append("python modules/m-w2-clock/tools/drift_1000.py --days 1000 --seed %d" % res["seed"])
    L.append("")
    L.append("# 小样本自检（测试用的那一档）")
    L.append("python modules/m-w2-clock/tools/drift_1000.py --days 60 --seed %d --report-out /tmp/drift-60.md" % res["seed"])
    L.append("```")
    L.append("")
    L.append("数字依赖：本报告里所有数字都取自同一次运行的 JSON（`report_anchors`），"
             "`tests/test_drift_1000.py` 会核对报告与 JSON 一致。")
    L.append("")
    return "\n".join(L)


def suggestions(res):
    m = res["metrics"]
    out = []
    if res["verdict"]["collapse"]:
        worst = sorted(((t, m["monotonic"]["max_share"][t]["share"]) for t in TYPES), key=lambda x: -x[1])[:2]
        out.append("先查塌缩类型 %s 的抽样权重（FACTION-MATRIX 的倍率叠加 + WEIGHTS 池），把单一类型压回 60% 以下再谈长跑。"
                   % "、".join("%s=%s%%" % (t, f1(s * 100)) for t, s in worst))
    if res["verdict"]["out_of_range"]:
        out.append("positivity 越界说明结算的 clamp 之外还有出口（原始折叠越界），先修 m-w3-settle 的回落/衰减再复跑。")
    if not res["verdict"]["collapse"] and not res["verdict"]["out_of_range"]:
        out.append("分布与状态在 %d 天内都没塌没爆，长跑可以继续；后续把判据往更细的粒度推（例如按区看类型分布）。" % res["days"])
    et = m["event_types"]
    gather = et["final_pct"]["gather"]
    if gather == 0.0 and et["baseline_pct"]["gather"] == 0.0:
        out.append("gather 只在节日当天产生；这次节日表没有落在末期窗口，看节日覆盖率要按年（365 天）切窗口。")
    top = max(TYPES, key=lambda t: et["final_pct"][t])
    out.append("末期占比最高的是 %s（%s%%）；若要压低单一类型，优先调它在池里的权重，而不是加新类型。"
               % (top, f1(et["final_pct"][top])))
    me = m["memory"]
    if me["final"]["per_capita"] and me["final"]["per_capita"] > 50:
        out.append("人均记忆 %s 条，注意下游（人物页/日报）渲染成本随人均条数线性涨。"
                   % f3(me["final"]["per_capita"]))
    return out


# ---------------------------------------------------------------- CLI
def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="B16 · 1000 天长跑漂移观测（临时副本里跑）")
    ap.add_argument("--days", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=0, help="起始日；引擎按绝对日号派生随机，同 seed 可复跑")
    ap.add_argument("--json-out", default=None, help="把 JSON 也写一份到文件")
    ap.add_argument("--report-out", default=None, help="渲染人读报告（Markdown）到文件")
    ap.add_argument("--keep", action="store_true", help="保留临时副本")
    ap.add_argument("--verbose", action="store_true", help="每天打一行进度")
    args = ap.parse_args(argv)
    if args.days < 1:
        print("✗ --days 必须 ≥ 1", file=sys.stderr)
        return 2

    res = run(args.days, args.seed, keep=args.keep, verbose=args.verbose)

    text = json.dumps(res, ensure_ascii=False, indent=2)
    if args.json_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.json_out)), exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text + "\n")
    if args.report_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.report_out)), exist_ok=True)
        with open(args.report_out, "w", encoding="utf-8", newline="\n") as f:
            f.write(render_report(res))

    if not args.json_out:
        print(text)
    else:
        sys.stderr.write("✓ JSON → %s\n" % args.json_out)
    if args.report_out:
        sys.stderr.write("✓ 报告 → %s\n" % args.report_out)
    if not res["verdict"]["real_state_unchanged"]:
        sys.stderr.write("✗ 真树运行时文件发生变化：%s\n" % json.dumps(res["isolation"]["changed"], ensure_ascii=False))
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())

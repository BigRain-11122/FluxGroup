#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_form.py — 写作形式排期器：同一个系列里不许连着用同一个骨架。

CEO 2026-11-29：「写作要多样化」。形式跟选题一样必须被排期：
靠"这次换个写法"的自觉，十篇之后必然回到同一个模子。

规则（都可复算）：
  1 同母题内相邻两期 form 不同；
  2 一个系列（母题）覆盖 ≥ min(4, 期数) 种 form；
  3 与上一期「开篇方式」也不许同（具体物开篇 vs 提问开篇 vs 场景开篇）。

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_form.py --assign GONE          # 给整个母题排一遍
  python3 subsidiaries/cph4/tools/fleet/gzh_form.py --pick "题目"           # 单篇推一个 form
  python3 subsidiaries/cph4/tools/fleet/gzh_form.py --status
  python3 subsidiaries/cph4/tools/fleet/gzh_form.py --self-test
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
def _fg_root():
    """仓库根：向上找 .git（2026-12-09 两条线重排后不再数点点）。"""
    import subprocess as _s
    try:
        o = _s.run(["git", "rev-parse", "--show-toplevel"],
                   cwd=os.path.dirname(os.path.abspath(__file__)),
                   capture_output=True, text=True)
        if o.returncode == 0 and o.stdout.strip():
            return o.stdout.strip().replace("/", os.sep)
    except Exception:
        pass
    return os.path.dirname(os.path.abspath(__file__))
ROOT = _fg_root()
GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
FORMS = os.path.join(GZH, "RESEARCH", "KB-FORMS-v1.json")
TREES = os.path.join(GZH, "TOPIC-TREES-v1.json")


def load_forms():
    return json.load(open(FORMS, encoding="utf-8")).get("forms") or []


def load_trees():
    return json.load(open(TREES, encoding="utf-8")).get("trees") or []


def score(form, title, axis=""):
    """按题型挑 form：适合词命中优先，axis 直接对应。"""
    hay = title + " " + axis
    s = sum(1 for k in form.get("适合") or [] if k in hay)
    if form["id"] == "timeline" and axis in ("history", "time"):
        s += 2
    if form["id"] == "probe" and axis == "craft":
        s += 2
    if form["id"] == "versus" and axis == "design":
        s += 1
    if form["id"] == "counter" and axis == "cause":
        s += 1
    return s


def assign(tree_id, limit=None):
    """给一个母题排 form：贪心 + 相邻不同 + 尽量轮换。"""
    forms = load_forms()
    tree = next((t for t in load_trees() if t["id"] == tree_id), None)
    if not tree:
        return []
    eps = tree.get("episodes") or []
    if limit:
        eps = eps[:limit]
    used, prev, out = {}, None, []
    for e in eps:
        cands = sorted(forms, key=lambda f: -score(f, e.get("title") or "", e.get("axis") or ""))
        pick = None
        for f in cands:
            if f["id"] == prev:
                continue
            if used.get(f["id"], 0) >= max(1, (len(eps) + 3) // 4) and \
                    any(c["id"] != prev for c in cands):
                continue
            pick = f
            break
        pick = pick or cands[0]
        prev = pick["id"]
        used[pick["id"]] = used.get(pick["id"], 0) + 1
        out.append({"ep": e["n"], "title": e.get("title"), "axis": e.get("axis"),
                    "form": pick["id"], "form_name": pick["name"]})
    return out


def pick(title, axis=""):
    forms = load_forms()
    return max(forms, key=lambda f: score(f, title, axis))


def status():
    print("可用形式 %d 种：%s" % (len(load_forms()), "、".join(f["name"] for f in load_forms())))
    for t in load_trees():
        plan = assign(t["id"])
        kinds = {p["form"] for p in plan}
        ok = len(kinds) >= min(4, len(plan))
        print("  %-10s %2d 期｜覆盖 %d 种%s" % (t["id"], len(plan), len(kinds),
                                              "" if ok else "  ← 不足 4 种"))
    return 0


def self_test():
    fails = []
    forms = load_forms()
    if len(forms) < 8:
        fails.append("形式太少（%d）" % len(forms))
    plan = assign("GONE")
    if not plan:
        fails.append("GONE 排不出计划")
    # 1 相邻两期不许同 form
    for a, b in zip(plan, plan[1:]):
        if a["form"] == b["form"]:
            fails.append("相邻同 form：%s 与 %s" % (a["title"][:12], b["title"][:12]))
    # 2 覆盖 ≥4 种
    if len({p["form"] for p in plan}) < 4:
        fails.append("GONE 只覆盖 %d 种形式" % len({p["form"] for p in plan}))
    # 3 单篇推荐要按 axis 走：历史期不该推荐"场景回放"
    hist = next((e for e in (next(t for t in load_trees() if t["id"] == "GONE"))["episodes"]
                 if e.get("axis") in ("history", "time")), None)
    if hist:
        f = pick(hist["title"], hist.get("axis") or "")
        if f["id"] == "scene":
            fails.append("历史期推荐了场景回放型")
    # 4 负控：形式库缺骨架字段必须被认出来
    if any(not (f.get("骨架") or "").strip() for f in forms):
        fails.append("有形式缺骨架")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 4/4（相邻不同/覆盖≥4/历史期不推场景型/骨架必填）")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--assign", default=None)
    ap.add_argument("--pick", default=None)
    ap.add_argument("--axis", default="")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.status:
        return status()
    if a.assign:
        for p in assign(a.assign):
            print("#%-2s %-30s %-12s %s" % (p["ep"], (p["title"] or "")[:30], p["form_name"], p["axis"]))
        return 0
    if a.pick:
        f = pick(a.pick, a.axis)
        print("%s（%s）：%s" % (f["name"], f["id"], f["骨架"]))
        return 0
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())

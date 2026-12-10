#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_retro.py — 复盘：把打磨/班次台账变成下一轮的判据，而不是一篇感想。

CEO 2026-12-01：「要有反思，复盘，迭代，打磨，群审等一系列的科学安排」。

三条纪律（都是从别处的复盘席搬过来的，别在这里重新发明）：
  1. **推广 ≠ 写在报告里**：每条结论必须落成下一轮会读到的东西
     （`state/gzh-lessons.json` 会被 gzh_polish 注入提示词），否则不算推广。
  2. **只统计能复算的量**：接受率、红座位减少数、单步有效率——都从 jsonl 台账算，
     不写"感觉改好了"。
  3. **判据可能错，要先怀疑判据**：某个座位连续 N 轮判红且没有任何一次修法成功，
     记 SUSPECT-GATE 交人看判定是否过严——但**不自动放宽**（放宽会让全部稿一起假绿）。

产出：
  · `state/gzh-lessons.json`  机读，注入打磨提示词（最多 6 条）
  · `RETRO.md`                一屏人读，编号列表，先给结论再给证据

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_retro.py
  python3 subsidiaries/cph4/tools/fleet/gzh_retro.py --self-test
退出码：0 正常（含"没有台账"）/ 4 自检失败
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = HERE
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
STATE = os.path.join(GZH, "state")
POLISH_LOG = os.path.join(STATE, "polish.jsonl")
SHIFT_LOG = os.path.join(STATE, "shift.jsonl")
LESSONS = os.path.join(STATE, "gzh-lessons.json")
SCREEN = os.path.join(GZH, "RETRO.md")
SUSPECT_MIN = 5          # 同一座位判红这么多次且零次修成功 → 怀疑判据


def _rows(path):
    out = []
    try:
        for ln in open(path, encoding="utf-8"):
            ln = ln.strip()
            if ln:
                out.append(json.loads(ln))
    except Exception:
        pass
    return out


def analyse(polish=None, shift=None):
    """从台账算四个量：接受率、单步有效率、卡住的座位、卡住的稿。"""
    polish = _rows(POLISH_LOG) if polish is None else polish
    shift = _rows(SHIFT_LOG) if shift is None else shift

    accepted = [r for r in polish if r.get("accepted")]
    step_hit = Counter()      # 步骤 → 出现次数
    step_win = Counter()      # 步骤 → 该轮真的减了红座位
    seat_red = Counter()      # 座位 → 判红次数
    seat_fixed = Counter()    # 座位 → 被修掉次数
    stuck = Counter()         # 稿 → 连续无改善轮数
    for r in polish:
        before = set(r.get("before_seats") or [])
        after = set(r.get("after_seats") or [])
        for s in before:
            seat_red[s] += 1
        for s in before - after:
            seat_fixed[s] += 1
        for st in (r.get("steps") or []):
            # 步骤文本里带数量（"断长句 3 处"），统计前先剥掉数字，否则同类步骤被拆成几十条
            key = __import__("re").sub(r"\s*\d+\s*(处|段|句|次)", "", st)
            key = key.split("（")[0].split("：")[0].strip()[:14]
            step_hit[key] += 1
            if after < before:
                step_win[key] += 1
        slug = r.get("slug") or ""
        if not r.get("accepted"):
            stuck[slug] += 1
        else:
            stuck[slug] = 0

    shift_done = Counter((r.get("action") or "?") for r in shift)
    shift_fail = sum(1 for r in shift if r.get("rc") not in (0, None))
    return {
        "rounds": len(polish),
        "accepted": len(accepted),
        "accept_rate": round(len(accepted) / len(polish), 3) if polish else 0.0,
        "step_hit": dict(step_hit), "step_win": dict(step_win),
        "seat_red": dict(seat_red), "seat_fixed": dict(seat_fixed),
        "stuck": {k: v for k, v in stuck.items() if v >= 2},
        "shift": dict(shift_done), "shift_fail": shift_fail,
        "suspect": [s for s, n in seat_red.items()
                    if n >= SUSPECT_MIN and seat_fixed.get(s, 0) == 0],
    }


def lessons(a):
    """把统计压成「下一轮照着做」的短句。只写有证据的，不写感想。"""
    tips = []
    for step, n in sorted(a["step_hit"].items(), key=lambda x: -x[1]):
        win = a["step_win"].get(step, 0)
        if n >= 3:
            rate = win / n
            if rate >= 0.2:
                tips.append("%s：%d 次里 %d 次真的减少了红座位，优先做" % (step, n, win))
            elif rate == 0:
                tips.append("%s：%d 次零收获，别再把它当主要手段" % (step, n))
    worst = sorted(a["seat_red"].items(), key=lambda x: -x[1])[:2]
    for seat, n in worst:
        fixed = a["seat_fixed"].get(seat, 0)
        if fixed:
            tips.append("「%s」判红 %d 次、修掉 %d 次：这类问题要早修，拖到后面更难改"
                        % (seat, n, fixed))
        else:
            tips.append("「%s」判红 %d 次一次没修掉：先补素材或论点，不要硬改句子"
                        % (seat, n))
    for s in a["suspect"]:
        tips.append("SUSPECT-GATE：「%s」连续判红且零修复，先核对判据是否过严（不许自动放宽）" % s)
    return tips[:6]


def write(a, tips, log=print):
    os.makedirs(STATE, exist_ok=True)
    json.dump({"ts": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
               "stats": {k: v for k, v in a.items() if k != "stuck"},
               "tips": tips}, open(LESSONS, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    lines = ["# 公众号线复盘（自动生成，最近一轮）", "",
             "## 结论", ""]
    lines += ["%d. %s" % (i + 1, t) for i, t in enumerate(tips)] or ["1. 台账还不够，先跑几拍"]
    lines += ["", "## 证据", "",
              "- 打磨轮数 %d｜接受 %d（%.0f%%）"
              % (a["rounds"], a["accepted"], 100 * a["accept_rate"]),
              "- 班次动作 %s｜失败 %d" % (a["shift"] or "（未跑）", a["shift_fail"])]
    if a["stuck"]:
        lines.append("- 连续无改善：%s"
                     % "、".join("%s(%d 轮)" % (k[:18], v) for k, v in
                                sorted(a["stuck"].items(), key=lambda x: -x[1])[:5]))
    if a["suspect"]:
        lines.append("- 疑似判据过严：%s" % "、".join(a["suspect"]))
    lines += ["", "> 这些结论会被 gzh_polish 读进提示词；只写有台账支撑的条目。"]
    open(SCREEN, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    log("复盘已写：%s（%d 条结论）" % (os.path.relpath(SCREEN, ROOT), len(tips)))
    return tips


def self_test():
    fails = []
    polish = [
        {"slug": "a", "accepted": True, "before_seats": ["事实", "好看"],
         "after_seats": ["好看"], "steps": ["删无源数字 2 处"]},
        {"slug": "a", "accepted": False, "before_seats": ["好看"], "after_seats": ["好看"],
         "steps": ["断长句 3 处"]},
        {"slug": "a", "accepted": False, "before_seats": ["好看"], "after_seats": ["好看"],
         "steps": ["断长句 3 处"]},
        {"slug": "b", "accepted": False, "before_seats": ["好看"], "after_seats": ["好看"],
         "steps": ["断长句 3 处"]},
    ]
    a = analyse(polish, [{"action": "POLISH", "rc": 0}, {"action": "GATE", "rc": 1}])
    if a["rounds"] != 4 or a["accepted"] != 1:
        fails.append("计数错：%s" % a)
    if a["seat_fixed"].get("事实") != 1:
        fails.append("修掉的座位没算出来")
    if a["stuck"].get("a") != 2:
        fails.append("卡住的稿没算出来")
    tips = lessons(a)
    if not tips or not any("断长句" in t for t in tips):
        fails.append("零收获的步骤没被写进结论：%s" % tips)
    # 判据过严要能被抓到：同一座位 5 次判红且零修复
    bad = [{"slug": "c", "accepted": False, "before_seats": ["严谨"],
            "after_seats": ["严谨"], "steps": ["断长句 1 处"]} for _ in range(5)]
    a2 = analyse(bad, [])
    if "严谨" not in a2["suspect"]:
        fails.append("SUSPECT-GATE 没抓到：%s" % a2["suspect"])
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 5/5（计数/修掉座位/卡住稿/零收获入结论/SUSPECT-GATE 能抓到）")
    return 0


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="公众号线复盘")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    st = analyse()
    tips = lessons(st)
    if a.dry_run:
        print("\n".join(tips))
        return 0
    write(st, tips)
    print("\n".join("%d. %s" % (i + 1, t) for i, t in enumerate(tips)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

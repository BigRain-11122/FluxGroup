#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_plan24.py — 24 小时排班：每小时该干什么，以及重活不许撞车。

CEO 2026-11-29「按你的计划科学决策，但我要求是24小时科学运转，排好」。
正身：social/gzh/PLAN-24H-v1.json。

三件事：
  1 --show      打印 24 小时表（含每段允许的活与上限）
  2 --check     体检计划本身：24 小时全覆盖、写稿与训练不重叠、heavy 合计不超上限、
                每小时至少一件能落盘的活
  3 --mode H    给第 H 小时一个模式（heavy/light）与理由，供循环调用

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_plan24.py --show
  python3 subsidiaries/cph4/tools/fleet/gzh_plan24.py --check
  python3 subsidiaries/cph4/tools/fleet/gzh_plan24.py --mode 11
  python3 subsidiaries/cph4/tools/fleet/gzh_plan24.py --self-test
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
PLAN = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh", "PLAN-24H-v1.json")
MAX_GPU_MIN = 300
MAX_WRITE_PER_DAY = 3


def load():
    return json.load(open(PLAN, encoding="utf-8"))


def phase_at(h, plan=None):
    plan = plan or load()
    for p in plan["phases"]:
        if p["from"] <= h <= p["to"]:
            return p
    return None


def mode_at(h):
    p = phase_at(h)
    if not p:
        return "unplanned", "这一小时没有排班（计划有洞）"
    return p["mode"], "%s：%s" % (p["name"], "、".join(p["jobs"]))


def show():
    plan = load()
    print("24 小时排班（%s）" % plan.get("_version"))
    print("%-6s %-8s %s" % ("时段", "模式", "干什么"))
    for p in plan["phases"]:
        print("%02d-%02d  %-8s %s" % (p["from"], p["to"], p["mode"], "、".join(p["jobs"])))
    print("\n日产出预期：%s" % json.dumps(plan.get("expected_daily"), ensure_ascii=False))
    print("护栏：")
    for g in plan.get("_guards") or []:
        print("  - %s（%s）" % (g["rule"], g["why"]))
    return 0


def check():
    plan = load()
    why = []
    # 1 24 小时全覆盖、不重叠
    covered = {}
    for p in plan["phases"]:
        for h in range(p["from"], p["to"] + 1):
            if h in covered:
                why.append("%d 点被两个时段覆盖（%s 与 %s）" % (h, covered[h], p["name"]))
            covered[h] = p["name"]
    missing = [h for h in range(24) if h not in covered]
    if missing:
        why.append("%s 点没有排班" % missing)
    # 2 写稿与训练不许同段
    for p in plan["phases"]:
        jobs = " ".join(p["jobs"])
        if "训练" in jobs and "写稿" in jobs:
            why.append("%s 同时排了训练与写稿（同 GPU 必换页）" % p["name"])
    # 3 GPU 分钟预算：小时数会骗人（一小时里真正占 GPU 可能只有 8 分钟）
    gpu = sum(int(p.get("gpu_min") or 0) for p in plan["phases"])
    if gpu > MAX_GPU_MIN:
        why.append("GPU 预算合计 %d 分钟 > 上限 %d" % (gpu, MAX_GPU_MIN))
    # 3b 训练与写稿永不同段（查 jobs 文本）
    for p in plan["phases"]:
        j = " ".join(p["jobs"])
        if "train" in j and "写" in j:
            why.append("%s 同段既有训练又有写稿" % p["name"])
    # 4 每小时至少一件活
    for p in plan["phases"]:
        if not p.get("jobs"):
            why.append("%s 没排活" % p["name"])
    # 5 写稿日上限必须写在护栏里（读计划，不读代码常量）
    if not any("写稿日上限" in (g.get("rule") or "") for g in plan.get("_guards") or []):
        why.append("护栏里没写写稿日上限")
    return (not why), why, {"gpu_min": gpu, "phases": len(plan["phases"])}


def self_test():
    fails = []
    ok, why, st = check()
    if not ok:
        fails.append("计划体检不过：%s" % why[:3])
    if st["phases"] < 6:
        fails.append("时段太少（%d）" % st["phases"])
    # 正样：11 点应是 heavy（写稿），6 点应是 light（交班）
    if mode_at(11)[0] != "heavy":
        fails.append("11 点不是 heavy")
    if mode_at(6)[0] != "light":
        fails.append("6 点不是 light")
    # 负控：删掉一个时段，check 必须报洞
    plan = load()
    broken = json.loads(json.dumps(plan))
    broken["phases"] = [p for p in broken["phases"] if p["from"] != 8]
    saved = broken
    # 直接测 check 逻辑：用临时文件
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "plan.json")
        json.dump(saved, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        globals()["PLAN"] = p
        ok2, why2, _ = check()
        globals()["PLAN"] = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh", "PLAN-24H-v1.json")
    if ok2:
        fails.append("负控失效：删掉 8 点时段也判过")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 4/4（计划体检过/11点heavy/6点light/删时段能红）")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--mode", type=int, default=None)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.show:
        return show()
    if a.mode is not None:
        m, why = mode_at(a.mode)
        print("%d 点：%s｜%s" % (a.mode, m, why))
        return 0
    ok, why, st = check()
    print("计划体检：%s｜GPU 预算 %d 分钟／%d 个时段" % ("过" if ok else "有问题", st["gpu_min"], st["phases"]))
    for w in why:
        print("  -", w)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

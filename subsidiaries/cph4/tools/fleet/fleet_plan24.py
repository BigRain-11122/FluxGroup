#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fleet_plan24.py — 机队级 24 小时排班：同一台机器，同一块 GPU，同一把浏览器。

CEO 2026-11-29「你的设计现在升级，让他们都执行」。
每条线各排各的必然撞车（实锚：9B 常驻把公众号判成 QUEUED；B 站两 profile 占满浏览器
单线程 2 槽；训练持租约时写稿空等 40 分钟）。所以排班只能有一张表。

用法：
  python3 subsidiaries/cph4/tools/fleet/fleet_plan24.py --show
  python3 subsidiaries/cph4/tools/fleet/fleet_plan24.py --check          # 体检：覆盖/互斥/预算
  python3 subsidiaries/cph4/tools/fleet/fleet_plan24.py --lanes 9        # 第 9 小时允许哪些线
  python3 subsidiaries/cph4/tools/fleet/fleet_plan24.py --self-test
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
PLAN = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "FLEET-PLAN-24H-v1.json")
BROWSER_LANES = ("bili", "zhihu")   # 抢浏览器槽的线


def load():
    return json.load(open(PLAN, encoding="utf-8"))


def phase_at(h, plan=None):
    plan = plan or load()
    return next((p for p in plan["phases"] if p["from"] <= h <= p["to"]), None)


def lanes_at(h):
    p = phase_at(h)
    return (p or {}).get("lanes") or {}


def allowed(lane, h):
    """这条线此刻是否被排上班。ops 永远允许（只读）。"""
    if lane == "ops":
        return True, "只读，任何时段可跑"
    ls = lanes_at(h)
    if lane in ls:
        return True, ls[lane]
    return False, "本小时未排班（当前时段：%s）" % ((phase_at(h) or {}).get("name") or "无")


def check():
    plan = load()
    why = []
    # 1 24 小时全覆盖
    cover = {}
    for p in plan["phases"]:
        for h in range(p["from"], p["to"] + 1):
            if h in cover:
                why.append("%d 点被两段覆盖" % h)
            cover[h] = p["name"]
    miss = [h for h in range(24) if h not in cover]
    if miss:
        why.append("未排班小时：%s" % miss)
    # 2 浏览器互斥：**只看真的占浏览器的线**（写着"浏览器"的），
    #    zhihu 用 4B 起草回复不占浏览器槽，不能算冲突。
    for p in plan["phases"]:
        br = [l for l, what in (p["lanes"] or {}).items()
              if l in BROWSER_LANES and "浏览器" in str(what)
              and not any(neg in str(what) for neg in ("不占浏览器", "不抢", "不占"))]
        if len(br) > 1:
            why.append("%s 同段排了两条抢浏览器的线：%s" % (p["name"], br))
    # 3 GPU 预算
    gpu = sum(int(p.get("gpu_min") or 0) for p in plan["phases"])
    cap = int(plan["_resources"]["GPU"]["daily_min"])
    if gpu > cap:
        why.append("GPU 预算 %d > 上限 %d" % (gpu, cap))
    # 4 训练与写稿不同段
    for p in plan["phases"]:
        ls = p["lanes"] or {}
        if "train" in ls and "gzh" in ls and "写" in str(ls.get("gzh")):
            why.append("%s 训练与写稿同段" % p["name"])
    # 5 每条线一天至少一段
    seen = set()
    for p in plan["phases"]:
        seen |= set((p["lanes"] or {}).keys())
    for lane in ("gzh", "bili", "zhihu", "collect", "train", "measure", "ops"):
        if lane not in seen:
            why.append("线 %s 一整天没有被排上" % lane)
    return (not why), why, {"gpu_min": gpu, "phases": len(plan["phases"]), "lanes": len(seen)}


def show():
    plan = load()
    print("机队 24 小时排班（%s）｜GPU 日预算 %s 分钟" % (plan["_version"],
                                                     plan["_resources"]["GPU"]["daily_min"]))
    for p in plan["phases"]:
        print("\n%02d-%02d %s（GPU %d 分钟）" % (p["from"], p["to"], p["name"], p.get("gpu_min") or 0))
        for lane, what in (p["lanes"] or {}).items():
            print("    %-8s %s" % (lane, what))
    return 0


def self_test():
    fails = []
    ok, why, st = check()
    if not ok:
        fails.append("计划体检不过：%s" % why[:3])
    if st["phases"] < 8:
        fails.append("时段太少：%d" % st["phases"])
    # 正样：9 点应允许 bili，12 点应允许 gzh，4 点应允许 train 的 collect 邻线
    if not allowed("bili", 9)[0]:
        fails.append("9 点没排上 bili")
    if not allowed("gzh", 12)[0]:
        fails.append("12 点没排上 gzh")
    if allowed("zhihu", 12)[0]:
        fails.append("12 点不该排 zhihu（与 gzh 抢模型且不在表内）")
    if not allowed("ops", 3)[0]:
        fails.append("ops 应任何时段可跑")
    # 负控：把 bili 与 zhihu 同时排进一段（都占浏览器），check 必须红
    plan = load()
    broken = json.loads(json.dumps(plan))
    broken["phases"][3]["lanes"]["zhihu"] = "浏览器槽 2（养号）"
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "plan.json")
        json.dump(broken, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        globals()["PLAN"] = p
        ok2, why2, _ = check()
        globals()["PLAN"] = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "FLEET-PLAN-24H-v1.json")
    if ok2:
        fails.append("负控失效：两条浏览器线同段也判过")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 5/5（体检过/9点bili/12点gzh/12点不排zhihu/ops常开/浏览器冲突能红）")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--lanes", type=int, default=None)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.show:
        return show()
    if a.lanes is not None:
        p = phase_at(a.lanes)
        print("%d 点｜%s（GPU %s 分钟）" % ((a.lanes), (p or {}).get("name"),
                                         (p or {}).get("gpu_min")))
        for lane, what in ((p or {}).get("lanes") or {}).items():
            print("   %-8s %s" % (lane, what))
        return 0
    ok, why, st = check()
    print("机队排班体检：%s｜GPU %d 分钟／%d 段／%d 条线"
          % ("过" if ok else "有问题", st["gpu_min"], st["phases"], st["lanes"]))
    for w in why:
        print("  -", w)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""全量行为快照与比对：规则改动前后，到底多少人的行为变了、为什么。

跑法：
  python modules/m-p1-resident/tests/behavior_snapshot.py dump  --out <path>
  python modules/m-p1-resident/tests/behavior_snapshot.py diff  --against <path>

语义：
  · dump：对全体居民跑一遍 next_action，落一份 JSONL（按 id 排序，同输入同输出）。
  · diff：用当前代码重算，与快照逐人比对，按「旧码→新码 × 记忆跨度」分组报数，
          并给可见/跨度外的记忆统计，用来解释「为什么变」。

只读真实 data/，快照写到 data/behavior/（派生区，不进 git）。
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(MODULE, "src"))

import agent  # noqa: E402
from paths import DATA  # noqa: E402

DEFAULT_OUT = os.path.join(DATA, "behavior", "_baseline.jsonl")


def _ref_day(own):
    """T1 前旧代码没有这个函数，退回「本人最新记忆日」等价实现。"""
    fn = getattr(agent, "person_reference_day", None)
    if fn is not None:
        return fn(own)
    return max((int(m.get("day") or 0) for m in own), default=0)


def _visible(p, day, own):
    fn = getattr(agent, "visible_memories", None)
    if fn is not None:
        return fn(p, day, own)
    return list(own)  # T1 前：无跨度过滤，全部可见


def compute():
    people, memories, bonds, _ = agent.load_all()
    ctx = agent.build_context(memories, bonds)
    rows = {}
    for p in people:
        act = agent.next_action(p, memories, bonds, people, ctx)
        own = ctx["by_person"].get(p["id"], [])
        day = _ref_day(own)
        vis = _visible(p, day, own)
        rows[p["id"]] = {
            "id": p["id"],
            "code": act["code"],
            "text": act["text"],
            "span": p.get("memory_span") or "-",
            "own": len(own),
            "visible": len(vis),
            "ref_day": day,
        }
    return rows


def dump(path):
    rows = compute()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for pid in sorted(rows):
            f.write(json.dumps(rows[pid], ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(tmp, path)
    print("✓ 快照 %s · %d 人" % (path, len(rows)))
    return 0


def diff(path):
    if not os.path.exists(path):
        print("✗ 没有快照 %s，先跑 dump" % path)
        return 2
    old = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                r = json.loads(line)
                old[r["id"]] = r
    new = compute()

    only_new = sorted(set(new) - set(old))
    only_old = sorted(set(old) - set(new))
    groups = {}
    samples = {}
    changed = 0
    for pid in sorted(new):
        o, n = old.get(pid), new[pid]
        if o is None:
            continue
        if o["code"] == n["code"] and o["text"] == n["text"]:
            continue
        changed += 1
        key = (o["code"], n["code"], o["span"])
        groups[key] = groups.get(key, 0) + 1
        samples.setdefault(key, []).append(pid)

    print("快照人数 %d · 当前人数 %d" % (len(old), len(new)))
    if only_new:
        print("  仅当前有：%d 人（%s）" % (len(only_new), "、".join(only_new[:5])))
    if only_old:
        print("  仅快照有：%d 人（%s）" % (len(only_old), "、".join(only_old[:5])))
    print("行为改变 %d 人 · 未变 %d 人" % (changed, len(new) - changed - len(only_new)))

    if groups:
        print("\n按「旧码 → 新码 · 记忆跨度」分组：")
        for (oc, nc, span), cnt in sorted(groups.items(), key=lambda kv: (-kv[1], kv[0])):
            print("  %-18s → %-18s %-4s %6d 人  例：%s" % (
                oc, nc, span, cnt, "、".join(samples[(oc, nc, span)][:3])))

    print("\n当前规则命中分布：")
    dist = {}
    for r in new.values():
        dist[r["code"]] = dist.get(r["code"], 0) + 1
    for code, cnt in sorted(dist.items(), key=lambda kv: -kv[1]):
        print("  %-20s %6d 人" % (code, cnt))

    hidden = sum(1 for r in new.values() if r["own"] > r["visible"])
    print("\n跨度外有记忆的人 %d · 总跨度外条数 %d" % (
        hidden, sum(r["own"] - r["visible"] for r in new.values())))
    print("\n结果：%s" % ("有行为变化（核对是否都是该变的）" if changed else "无变化"))
    return 0


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["dump", "diff"])
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--against", default=DEFAULT_OUT)
    a = ap.parse_args()
    if a.mode == "dump":
        return dump(a.out)
    return diff(a.against)


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""全量行为快照与比对：规则改动前后，到底多少人的行为变了、为什么。

跑法（只读，推荐 · 本脚本一个字节都不落盘）：
  python modules/m-p1-resident/tests/behavior_snapshot.py print
  python modules/m-p1-resident/tests/behavior_snapshot.py diff --against -
  python modules/m-p1-resident/tests/behavior_snapshot.py diff --against <已有基线.jsonl>

跑法（显式写盘 · 会写 data/behavior/，不进只读巡检）：
  python modules/m-p1-resident/tests/behavior_snapshot.py dump --out <path>

语义：
  · print：对全体居民跑一遍 next_action，把快照打到标准输出。取基线不必先 dump：
          要留档由调用方自己 `print > 你选的路径`，落哪儿、落不落由调用方决定，
          本脚本不参与写盘，所以能安全用在「全程只读」的巡检里。
  · diff：用当前代码重算，与基线逐人比对，按「旧码→新码 × 记忆跨度」分组报数，
          并给可见/跨度外的记忆统计，用来解释「为什么变」。基线可以是文件路径，
          也可以是 `-`（从标准输入读，配 pipe 用）；两种来源都只读不写。
  · dump：脚本里唯一的写盘入口，落一份 JSONL 到 --out（缺省 data/behavior/，派生区不进 git）。
          属显式写操作，只在确实要长期留档时用。

只读真实 data/。print 与 dump 共用同一套序列化，两条路由逐字节一致。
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


def serialize(rows):
    """快照的统一序列化：按 id 排序、一行一条、同输入同输出。print 与 dump 共用。"""
    return "".join(
        json.dumps(rows[pid], ensure_ascii=False, sort_keys=True) + "\n"
        for pid in sorted(rows)
    )


def dump(path):
    text = serialize(compute())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)
    print("✓ 快照 %s · 已写盘" % path)
    return 0


def print_snapshot():
    """只读快照：结果走标准输出，不碰磁盘。写不写、写到哪由调用方决定。"""
    sys.stdout.write(serialize(compute()))
    return 0


def load_baseline(path):
    """读基线：path 为 '-' 从标准输入读，否则读文件。全程只读。"""
    if path == "-":
        return sys.stdin.read()
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return f.read()


def diff(path):
    text = load_baseline(path)
    if text is None:
        print("✗ 没有基线 %s" % path)
        print("  只读取法（不落盘）：python %s print | python %s diff --against -" % (__file__, __file__))
        return 2
    old = {}
    for line in text.splitlines():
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
    ap.add_argument("mode", choices=["print", "dump", "diff"])
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--against", default=DEFAULT_OUT)
    a = ap.parse_args()
    if a.mode == "print":
        return print_snapshot()
    if a.mode == "dump":
        return dump(a.out)
    return diff(a.against)


if __name__ == "__main__":
    sys.exit(main())

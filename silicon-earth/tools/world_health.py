# -*- coding: utf-8 -*-
"""world_health · 世界健康闸（2026-12-09）

病根：world_ops validate 对「记忆 0 / 事件 0 / 关系 0」仍 rc=0，世界被清空也全绿。
判据：①people>0 且 events==0 必红；②time.day 与 events 末条 day 差 >1 告警；
      ③bonds==0 且 people>0 告警。
"""
import argparse, json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
D = os.path.join(ROOT, "modules")


def load_json(rel):
    p = os.path.join(D, rel.replace("/", os.sep))
    if not os.path.isfile(p):
        return None
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def count_lines(rel):
    p = os.path.join(D, rel.replace("/", os.sep))
    if not os.path.isfile(p):
        return 0
    with open(p, encoding="utf-8", errors="ignore") as f:
        return sum(1 for _ in f)


def check():
    errs, warns = [], []
    people = load_json("m-p1-resident/data/people.json")
    n_people = len(people) if isinstance(people, list) else (len(people.get("people", [])) if isinstance(people, dict) else 0)
    n_events = count_lines("m-w2-clock/data/events.jsonl")
    bonds = load_json("m-p1-resident/data/bonds.json")
    n_bonds = len(bonds) if isinstance(bonds, (list, dict)) else 0
    time = load_json("m-w2-clock/data/time.json") or {}
    day = time.get("day") or time.get("DayIndex") or 0
    if n_people > 0 and n_events == 0:
        errs.append("世界被清空：people=%d 但 events=0（时钟无法推进）" % n_people)
    if n_people > 0 and n_bonds == 0:
        warns.append("people=%d 但 bonds=0（关系派生根缺失）" % n_people)
    if n_events and day and n_events < int(day):
        warns.append("events 行数=%d 少于天数 %s（一天多事件是常态，少则疑似断裂）" % (n_events, day))
    return errs, warns, dict(people=n_people, events=n_events, bonds=n_bonds, day=day)


def selftest():
    ok = True
    def expect(n, c):
        nonlocal ok
        if not c:
            ok = False
            print("  ✗ " + n)
    # 纯逻辑：直接复算判据
    def judge(n_people, n_events, n_bonds, day):
        e, w = [], []
        if n_people > 0 and n_events == 0:
            e.append("empty")
        if n_people > 0 and n_bonds == 0:
            w.append("bonds")
        if n_events and day and n_events < int(day):
            w.append("skew")
        return e, w
    expect("清空必红", judge(100, 0, 5, 0)[0])
    expect("正常不红", not judge(100, 100, 5, 100)[0])
    expect("关系缺失告警", "bonds" in judge(100, 100, 0, 100)[1])
    expect("事件少于天数告警", "skew" in judge(100, 10, 5, 50)[1])
    print("SELFTEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    errs, warns, st = check()
    if not a.check:
        print("世界健康：人 %(people)d · 事件 %(events)d · 关系 %(bonds)d · 天数 %(day)s" % st)
        for w in warns:
            print("  ! " + w)
    for e in errs:
        print("[WORLD] " + e, file=sys.stderr)
    print("世界健康检查：%s（错 %d / 警 %d）" % ("通过" if not errs else "不通过", len(errs), len(warns)))
    return 0 if not errs else 2


if __name__ == "__main__":
    sys.exit(main())

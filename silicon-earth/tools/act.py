# -*- coding: utf-8 -*-
"""tools/act.py · 玩家动作写进世界 v1

一次「帮」要落三条腿，缺一条就不算闭环：
  事件  events.jsonl 追加一条 type=help、by=player（只有被帮的人进 actors）
  记忆  居民 CLI derive 从事件派生：那个人记下「有个外来的人帮过我。」
  数值  settle.py 从事件权重重算：该区 positivity 加分

边界（刻意不做的事）：
  · 玩家是外来者、没有户籍，所以不写 people.json，也不伪造"玩家居民"；
  · 不推进天数（天数只由 engine.py 推进，动作发生在当天）；
  · 只写本模块该写的事件流与时钟 seq，锁与修尾复用 m-w2-clock/engine.py，不复制危险逻辑。

用法：
  python tools/act.py --act help --person P10959 --dry-run   # 只打印，不落盘
  python tools/act.py --act help --person P10959             # 真写
  python tools/act.py --verify E0686                         # 核三条腿

退出码：0 成功/验证通过；1 锁被占、找不到人、验证失败；2 参数或未实现
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
CLOCK = os.path.join(ROOT, "modules", "m-w2-clock")
sys.path.insert(0, CLOCK)

import engine  # noqa: E402  只借锁/修尾/原子写，不改它

PEOPLE = os.path.join(ROOT, "modules", "m-p1-resident", "data", "people.json")
STATE = os.path.join(ROOT, "modules", "m-w3-settle", "data", "state.json")
MEM = os.path.join(ROOT, "modules", "m-p1-resident", "data", "memory.json")
PLAYER = "一个外来的人"


def _out():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def find_person(pid):
    for p in load(PEOPLE)["people"]:
        if p.get("id") == pid:
            return p
    return None


def read_events():
    out = []
    if not os.path.exists(engine.EVENTS):
        return out
    with open(engine.EVENTS, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except Exception:
                continue
    return out


def act_help(pid, dry_run=False):
    person = find_person(pid)
    if person is None:
        print(f"✗ 没有这个人 {pid}", file=sys.stderr)
        return 1

    me = engine.acquire_lock()
    if not me:
        return 1
    try:
        engine.repair_tail()
        t = engine.read_json(engine.TIME) if os.path.exists(engine.TIME) else {"version": "1.1", "day": 1, "seq": 0}
        seq = max(int(t.get("seq", 0)), engine.last_seq()) + 1
        day = max(1, int(t.get("day", 1)))
        # 玩家动作固定用第一条句式（主语是"外来的人"，读起来不会把受害者当主语）。
        # 多样性以后由 after-the-fact 模板分层解决，不在这里随机。
        tpl = engine.TEMPLATES["help"][0]
        event = {
            "id": "E%04d" % seq,
            "day": day,
            "region_id": person["region_id"],
            "type": "help",
            "text": tpl.format(a=PLAYER, b=person.get("called") or pid),
            "actors": [pid],
            "by": "player",
            "causes": [],
            "weights": {"positive": 2, "cost": 0},
        }
        if dry_run:
            print(json.dumps(event, ensure_ascii=False, indent=1))
            print("· dry-run：未落盘")
            return 0
        with open(engine.EVENTS, "a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        t["seq"] = seq
        engine.write_atomic(engine.TIME, t)
        print(f"✓ {event['id']} · 第 {day} 天 · {event['region_id']} · {event['text']}")
        return 0
    finally:
        engine.release_lock(me)


def verify(eid):
    """三条腿逐条核，任何一条不成立就 FAIL（rc=1）。"""
    fails = []
    evs = read_events()
    ev = next((e for e in evs if e.get("id") == eid), None)
    if ev is None:
        print(f"✗ 事件 {eid} 不在事件流里")
        return 1
    if ev.get("by") != "player" or ev.get("type") != "help" or len(ev.get("actors") or []) != 1:
        fails.append(f"事件形状不对: type={ev.get('type')} by={ev.get('by')} actors={ev.get('actors')}")
    pid, rid, day = ev["actors"][0], ev["region_id"], int(ev["day"])

    mem = next((m for m in load(MEM)["memories"]
                if m.get("event_id") == eid and m.get("person_id") == pid), None)
    if mem is None:
        fails.append("记忆缺失：被帮的人没有以该事件为锚的记忆（先跑居民 CLI derive）")
    elif mem.get("kind") != "kept":
        fails.append(f"记忆类型应是 kept，实际 {mem.get('kind')}")

    st = load(STATE)
    t = engine.read_json(engine.TIME)
    if st.get("day") != t.get("day"):
        fails.append(f"结算过期：state.day={st.get('day')} time.day={t.get('day')}（先跑 settle.py）")
    region = next((r for r in st.get("regions", []) if r.get("id") == rid), None)
    if region is None:
        fails.append(f"结算里没有 {rid}")
    else:
        live = sum(1 for e in evs if e.get("region_id") == rid)
        if region.get("events") != live:
            fails.append(f"区事件数不一致：state={region.get('events')} 事件流={live}（先跑 settle.py）")

    print(f"事件 {eid} · 第 {day} 天 · {rid} · 被帮 {pid}")
    print(f"  · 事件  {ev.get('text')}")
    if mem:
        print(f"  · 记忆  {mem.get('id')} · {mem.get('kind')} · {mem.get('text')}")
    if region:
        print(f"  · 结算  {region.get('name')} positivity={region.get('positivity')} 事件 {region.get('events')}")

    # 第四条腿：人眼可看。页面是快照，动作不在页面里就等于没发生。
    page = os.path.join(ROOT, "DESIGN", "proto", "entry.html")
    if os.path.exists(page):
        with open(page, encoding="utf-8") as f:
            html = f.read()
        if ev.get("text") and ev["text"] not in html:
            fails.append("页面里还没有这条动作（重跑 DESIGN/proto/build_entry.py）")
        else:
            print("  · 页面  已在 entry.html 里可见")

    if fails:
        for f in fails:
            print("  ✗ " + f)
        print("FAIL")
        return 1
    print("PASS · 四条腿齐（事件 / 记忆 / 结算 / 页面）")
    return 0


def main():
    _out()
    ap = argparse.ArgumentParser()
    ap.add_argument("--act", choices=["help", "ask", "mark"])
    ap.add_argument("--person")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--verify")
    a = ap.parse_args()

    if a.verify:
        return verify(a.verify)
    if not a.act:
        ap.print_help()
        return 2
    if a.act != "help":
        print(f"· 「{a.act}」还没接世界：问 需要新的 given 事件类型（契约变更），记 只写你的册子、不进事件流（设计如此）。",
              file=sys.stderr)
        return 2
    if not a.person:
        print("✗ 缺 --person", file=sys.stderr)
        return 2
    return act_help(a.person, a.dry_run)


if __name__ == "__main__":
    sys.exit(main())

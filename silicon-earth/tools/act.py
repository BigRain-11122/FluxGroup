# -*- coding: utf-8 -*-
"""tools/act.py · 玩家动作写进世界 v2（帮 / 问 / 记）

一次动作要落三条腿，缺一条就不算闭环（WORLD-CLASS-BARS-v1 §0.4 / §1）：
  事件  events.jsonl 追加一条玩家事件：by=player，actors 只放真实居民
  记忆  m-p1-resident/src/memory.py 从事件派生：那个人记下这次接触
  数值  m-w3-settle/settle.py 从事件权重重算：该区 positivity 与事件数
第四条腿（人眼可看）由 DESIGN/proto/entry.html 承担，verify 一并核。

三动作到契约 event.type 的映射（CONTRACTS 不在本席授权范围，故不改枚举）：
  帮 help → type=help，weights.positive=2，被帮者 kept「有个外来的人帮过我。」
  问 ask  → type=teach，weights.positive=1，被问者 kept「有个外来的人问过我一件事…」
  记 mark → type=build，weights.positive=1，被记者 kept「有个外来的人把我的事记了下来。」
分流判据是 `by=player` + actors 恰好一人，普通 teach/build 语义完全不变。

边界（刻意不做的事）：
  · 玩家是外来者、没有户籍：不写 people.json，不伪造"玩家居民"，不写玩家记忆；
  · 不推进天数（天数只由 engine.py 推进，动作发生在当天）；
  · 同一天同一人同一动作同一文案只写一次——断电重跑不会重复计数；
  · 锁与修尾复用 m-w2-clock/engine.py，不复制危险逻辑；
  · 所有路径可用 SILICON_* 环境变量注入临时目录，测试不碰真实 data/。

用法：
  python tools/act.py --act help --person P10959 --dry-run   # 只打印，不落盘
  python tools/act.py --act ask  --person P10959             # 真写
  python tools/act.py --act mark --person P10959
  python tools/act.py --verify E0574                         # 核四条腿

退出码：0 成功/验证通过（含幂等跳过）；1 锁被占、找不到人、验证失败；2 参数错误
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


def _env_path(key, default):
    return os.environ.get(key) or default


PEOPLE = _env_path("SILICON_PEOPLE", os.path.join(ROOT, "modules", "m-p1-resident", "data", "people.json"))
STATE = _env_path("SILICON_STATE", os.path.join(ROOT, "modules", "m-w3-settle", "data", "state.json"))
MEM = _env_path("SILICON_MEMORY", os.path.join(ROOT, "modules", "m-p1-resident", "data", "memory.json"))
EVENTS = _env_path("SILICON_EVENTS", engine.EVENTS)
TIME = _env_path("SILICON_TIME", engine.TIME)
LOCK = _env_path("SILICON_LOCK", engine.LOCK)
ENTRY_PAGE = _env_path("SILICON_ENTRY_PAGE", os.path.join(ROOT, "DESIGN", "proto", "entry.html"))
PLAYER = "一个外来的人"

# action → (契约类型, 区域正向权重, 事件文案, 被留痕者的记忆种类/文案)
ACTIONS = {
    "help": {"type": "help", "positive": 2,
             "text": "{a} 帮 {b} 把一段断掉的记忆接了回去。",
             "kind": "kept", "memory": "有个外来的人帮过我。"},
    "ask": {"type": "teach", "positive": 1,
            "text": "{a} 问了 {b} 一件旧事，{b} 把知道的说了。",
            "kind": "kept", "memory": "有个外来的人问过我一件事，我把知道的说了。"},
    "mark": {"type": "build", "positive": 1,
             "text": "{a} 把 {b} 的事记在了册子上。",
             "kind": "kept", "memory": "有个外来的人把我的事记了下来。"},
}
BY_TYPE = {v["type"]: k for k, v in ACTIONS.items()}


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
    if not os.path.exists(EVENTS):
        return out
    with open(EVENTS, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except Exception:
                continue
    return out


def action_of(ev):
    """从事件本身反查是哪个玩家动作；不是玩家单人动作就返回 None。"""
    if not isinstance(ev, dict) or ev.get("by") != "player":
        return None
    actors = ev.get("actors") or []
    if len(actors) != 1:
        return None
    return BY_TYPE.get(ev.get("type"))


def same_action(ev, candidate):
    """幂等判据：同一天、同一动作、同一人、同一文案、同一权重。"""
    return (ev.get("day") == candidate["day"]
            and ev.get("type") == candidate["type"]
            and ev.get("actors") == candidate["actors"]
            and ev.get("text") == candidate["text"]
            and ev.get("weights") == candidate["weights"]
            and ev.get("by") == "player")


def act(action, pid, dry_run=False):
    spec = ACTIONS.get(action)
    if spec is None:
        print(f"✗ 不认识的动作 {action}", file=sys.stderr)
        return 2
    person = find_person(pid)
    if person is None:
        print(f"✗ 没有这个人 {pid}", file=sys.stderr)
        return 1

    me = engine.acquire_lock(LOCK)
    if not me:
        return 1
    try:
        engine.repair_tail(EVENTS)
        t = engine.read_json(TIME) if os.path.exists(TIME) else {"version": "1.1", "day": 1, "seq": 0}
        seq = max(int(t.get("seq", 0)), engine.last_seq(EVENTS)) + 1
        day = max(1, int(t.get("day", 1)))
        event = {
            "id": "E%04d" % seq,
            "day": day,
            "region_id": person["region_id"],
            "type": spec["type"],
            "text": spec["text"].format(a=PLAYER, b=person.get("called") or pid),
            "actors": [pid],          # 只有真实居民；玩家没有 P 号（D10 / I10）
            "by": "player",
            "causes": [],
            "weights": {"positive": spec["positive"], "cost": 0},
        }
        existing = next((e for e in read_events() if same_action(e, event)), None)
        if existing is not None:
            print(f"· 幂等跳过：{existing['id']} 已是同一天同一动作，未重复写")
            return 0
        if dry_run:
            print(json.dumps(event, ensure_ascii=False, indent=1))
            print("· dry-run：未落盘")
            return 0
        with open(EVENTS, "a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        t["seq"] = seq
        engine.write_atomic(TIME, t)
        print(f"✓ {event['id']} · {action} · 第 {day} 天 · {event['region_id']} · {event['text']}")
        return 0
    finally:
        engine.release_lock(me, LOCK)


def verify(eid):
    """四条腿逐条核，任何一条不成立就 FAIL（rc=1）。帮/问/记同一套判据。"""
    fails = []
    evs = read_events()
    ev = next((e for e in evs if e.get("id") == eid), None)
    if ev is None:
        print(f"✗ 事件 {eid} 不在事件流里")
        return 1
    action = action_of(ev)
    if action is None:
        print(f"✗ 事件 {eid} 不是玩家单人动作（帮/问/记只认 by=player + 单个真实 actors）")
        return 1
    spec = ACTIONS[action]
    pid, rid, day = ev["actors"][0], ev["region_id"], int(ev["day"])
    if ev.get("weights", {}).get("positive") != spec["positive"]:
        fails.append(f"事件权重不对：positive={ev.get('weights', {}).get('positive')}"
                     f" 应为 {spec['positive']}")

    mem = next((m for m in load(MEM)["memories"]
                if m.get("event_id") == eid and m.get("person_id") == pid), None)
    if mem is None:
        fails.append("记忆缺失：那个人没有以该事件为锚的记忆（先跑 cli.py derive）")
    else:
        if mem.get("kind") != spec["kind"]:
            fails.append(f"记忆类型应是 {spec['kind']}，实际 {mem.get('kind')}")
        if mem.get("text") != spec["memory"]:
            fails.append(f"记忆文案不对：{mem.get('text')}")

    st = load(STATE)
    t = engine.read_json(TIME)
    if st.get("day") != t.get("day"):
        fails.append(f"结算过期：state.day={st.get('day')} time.day={t.get('day')}（先跑 settle.py）")
    region = next((r for r in st.get("regions", []) if r.get("id") == rid), None)
    if region is None:
        fails.append(f"结算里没有 {rid}")
    else:
        live = sum(1 for e in evs if e.get("region_id") == rid)
        if region.get("events") != live:
            fails.append(f"区事件数不一致：state={region.get('events')} 事件流={live}（先跑 settle.py）")

    print(f"事件 {eid} · {action} · 第 {day} 天 · {rid} · 被留痕 {pid}（by={ev.get('by')}）")
    print(f"  · 事件  {ev.get('text')}")
    if mem:
        print(f"  · 记忆  {mem.get('id')} · {mem.get('kind')} · {mem.get('text')}")
    if region:
        print(f"  · 结算  {region.get('name')} positivity={region.get('positivity')} 事件 {region.get('events')}")

    # 第四条腿：人眼可看。页面是快照，动作不在页面里就等于没发生。
    if os.path.exists(ENTRY_PAGE):
        with open(ENTRY_PAGE, encoding="utf-8") as f:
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
    ap.add_argument("--act", choices=sorted(ACTIONS))
    ap.add_argument("--person")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--verify")
    a = ap.parse_args()

    if a.verify:
        return verify(a.verify)
    if not a.act:
        ap.print_help()
        return 2
    if not a.person:
        print("✗ 缺 --person", file=sys.stderr)
        return 2
    return act(a.act, a.person, a.dry_run)


if __name__ == "__main__":
    sys.exit(main())

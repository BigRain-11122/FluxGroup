# -*- coding: utf-8 -*-
"""
memory_chain · 点开一个人，看他的记忆链（B2）

一句话：把一个人"此刻还记得什么、忘了多少、丢了谁、跟谁有来往、今天最该做什么"排成一条能读的链。
纯函数、只读、不调模型、不看时钟、不用随机——同输入同输出。

口径（不另立一套）：
  · 可见性 = m-p1-resident 的 memory_sys.visible_memories（跨度之外的记忆"看不见、没删"，
    所以 hidden_count 只报条数、不列内容）
  · 今天最该做的事 = m-p1-resident 的 agent_core.decide（import，按 `agent_core.py next` 同样的取数路径）
  · 关系的 trust = m-p1-resident 的 social.trust（直接调；一个"与谁"一行，双向多条合成一行再算）

chain(person_id, day, data=None) → dict | None（查无此人）
  { person: {id, called, region_id, power, org, role, memory_span, unfinished},
    visible: [{day, kind, text, event_id}],      # 跨度内、按 day 升序
    hidden_count: int,                            # 跨度外看不见的条数
    loss: [{event_id, text}],                     # 跨度内 kind=lost 且 unrecognized 的"认不出"
    bonds: [{with, helped, taught, breached, last_day, trust}],
    today: {action, text, reasons, scores} }

用法：
  from memory_chain import chain
  out = chain("P0101", 830)
  python modules/m-v3-interact/src/memory_chain.py --person P0101 [--day N] [--json] [--data-dir DIR]

只读：本文件不写任何 data 文件；--data-dir 只换读哪一份 people/memory/bonds（测试用）。
"""
import importlib.util
import json
import os
import sys

__all__ = ["chain", "load_data", "load_world", "DATA_DIR"]

HERE = os.path.dirname(os.path.abspath(__file__))
SE = os.path.abspath(os.path.join(HERE, "..", "..", ".."))      # silicon-earth/
RESIDENT = os.path.join(SE, "modules", "m-p1-resident")
DATA_DIR = os.path.join(RESIDENT, "data")
COGNITION = os.path.join(RESIDENT, "src", "cognition")
PROFILES = os.path.join(RESIDENT, "spec", "faction-profiles.json")

# 展示用的动作文案（与 agent_core.py intents 的 TEXT 同句；只决定怎么说，不决定做什么）
VIEW_TEXT = {
    "find_unrecognized": "去找那个自己认不出的人，确认有没有认错。",
    "vague_loss": "去翻自己的记录，看看丢了什么。",
    "write_down": "趁还记得，先把要紧的事写下来。",
    "repay": "去把欠下的人情还了。",
    "recharge": "去换一点算力/温度/带宽。",
    "seek_company": "去找人待一会儿。",
    "unfinished": "回到街区，把那件未了的事往前推一步。",
    "help_neighbor": "去帮一把上次帮过的人。",
    "attend_street": "去把街上的事做一件。",
}
KIND = {"given": "被给予", "taken": "被拿走", "kept": "留下", "lost": "丢失"}

_MODS = {}


# ---------------------------------------------------------------- 读（只读）
def _mod(name, path):
    """按文件路径加载 m-p1-resident 的模块（不复制规则，直接用它们的）。"""
    if name in _MODS:
        return _MODS[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _MODS[name] = mod
    return mod


def memory_sys():
    return _mod("memory_sys", os.path.join(COGNITION, "memory_sys.py"))


def social():
    return _mod("social", os.path.join(COGNITION, "social.py"))


def agent_core():
    return _mod("agent_core", os.path.join(COGNITION, "agent_core.py"))


def _read_json(path, default=None):
    if not path or not os.path.exists(path):
        return default
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _read_jsonl(path):
    out = []
    if not path or not os.path.exists(path):
        return out
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if isinstance(e, dict):
                out.append(e)
    return out


def _rows(payload, key):
    """people.json 是 {"people": [...]}；也吃裸列表 / 首个列表值。"""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        if isinstance(payload.get(key), list):
            return payload[key]
        for v in payload.values():
            if isinstance(v, list):
                return v
    return []


def load_data(data_dir=None):
    """读 people / memory / bonds 三份（缺文件当空表，不编）。"""
    dd = data_dir or DATA_DIR
    return {
        "people": _rows(_read_json(os.path.join(dd, "people.json"), {}), "people"),
        "memory": _rows(_read_json(os.path.join(dd, "memory.json"), {}), "memories"),
        "bonds": _rows(_read_json(os.path.join(dd, "bonds.json"), {}), "bonds"),
        "regions": None, "events": None, "intents": None, "profiles": None, "today": None,
    }


def _pick(dd, name, fallback_rel):
    """先看 --data-dir 里有没有同名文件，没有再用仓里的世界文件（都只读）。"""
    p = os.path.join(dd, name)
    return p if os.path.exists(p) else os.path.join(SE, fallback_rel)


def _intents(dd, day):
    """当日意图清单 behavior/agent-<day>.json（决定"群体倾向"）；没有则空。"""
    for p in (os.path.join(dd, "behavior", "agent-%d.json" % day),
              os.path.join(DATA_DIR, "behavior", "agent-%d.json" % day)):
        payload = _read_json(p, None)
        if payload is None:
            continue
        return [x for x in _rows(payload, "behaviors")
                if isinstance(x, dict) and "person_id" in x and "code" in x]
    return []


def load_world(data_dir=None, day=None):
    """世界侧只读输入：今天第几天 / 九区状态 / 公开事件流 / 势力剖面 / 当日意图。"""
    dd = data_dir or DATA_DIR
    time = _read_json(_pick(dd, "time.json", "modules/m-w2-clock/data/time.json"), {})
    try:
        today = int(time.get("day", 0))
    except (TypeError, ValueError):
        today = 0
    regions = {}
    state = _read_json(_pick(dd, "state.json", "modules/m-w3-settle/data/state.json"), {})
    for r in (state.get("regions") or []) if isinstance(state, dict) else []:
        if isinstance(r, dict) and r.get("id"):
            regions[r["id"]] = (r.get("positivity"), r.get("state"))
    day = today if day is None else int(day)
    return {
        "today": today,
        "regions": regions,
        "events": _read_jsonl(_pick(dd, "events.jsonl", "modules/m-w2-clock/data/events.jsonl")),
        "intents": _intents(dd, day),
        "profiles": _read_json(PROFILES, {"profiles": {}, "default": {}}),
    }


# ---------------------------------------------------------------- 算
def _find_person(people, pid):
    for p in people:
        if isinstance(p, dict) and p.get("id") == pid:
            return p
    return None


def _day_of(m, default=0):
    for k in ("day", "event_day", "last_day"):
        if k in m:
            try:
                return int(m[k])
            except (TypeError, ValueError):
                pass
    return default


def _visible(person, my_memories, day):
    """跨度过滤只借 memory_sys（看不见 ≠ 删了）；按 day 升序、同日按 id 定序。"""
    vis, hidden = memory_sys().visible_memories(person, my_memories, day)
    vis = sorted(vis, key=lambda m: (_day_of(m, day), str(m.get("id") or "")))
    return vis, int(hidden)


def _loss(vis):
    """认不出的：跨度内 kind=lost 且 unrecognized 非空（跨度外的不列——他看不见）。"""
    return [{"event_id": m.get("event_id"), "text": m.get("text")}
            for m in vis
            if m.get("kind") == "lost" and m.get("unrecognized")]


def _bonds(pid, bonds):
    """一个"与谁"一行：双向多条合成一行，trust 交给 social.trust 算（不自己发明公式）。"""
    social_mod = social()
    by = {}
    for b in bonds:
        if not isinstance(b, dict):
            continue
        a, c = b.get("a"), b.get("b")
        if a == pid and c:
            other = c
        elif c == pid and a:
            other = a
        else:
            continue
        g = by.setdefault(other, {"pair": [], "helped": 0, "taught": 0, "breached": 0, "last_day": None})
        g["pair"].append(b)
        for k in ("helped", "taught", "breached"):
            try:
                g[k] += int(b.get(k) or 0)
            except (TypeError, ValueError):
                pass
        d = b.get("last_day")
        if d is not None:
            try:
                d = int(d)
            except (TypeError, ValueError):
                d = None
        if d is not None and (g["last_day"] is None or d > g["last_day"]):
            g["last_day"] = d
    rows = [{"with": other, "helped": g["helped"], "taught": g["taught"], "breached": g["breached"],
             "last_day": g["last_day"], "trust": social_mod.trust(g["pair"], pid)}
            for other, g in by.items()]
    rows.sort(key=lambda r: (-(r["last_day"] if r["last_day"] is not None else -1), str(r["with"])))
    return rows


def _today(person, memories, bonds, day, world, people):
    """今天最该做的一件事：与 `agent_core.py next` 同一条取数路径（context → 当日意图 → decide）。"""
    core = agent_core()
    pid = person.get("id")
    rid = person.get("region_id")
    my_memories = [m for m in memories if isinstance(m, dict) and m.get("person_id") == pid]
    my_bonds = [b for b in bonds if isinstance(b, dict) and pid in (b.get("a"), b.get("b"))]
    recent = [e for e in world["events"]
              if e.get("region_id") == rid and day - _day_of(e, 0) <= core.RECENT_DAYS]
    index = {p.get("id"): p for p in people if isinstance(p, dict)}
    group = core.social.Group(index, world["intents"], day) if world["intents"] else None
    r = core.decide(person, my_memories, my_bonds, day, world["regions"], recent,
                    world["profiles"], people=group, events=world["events"])
    return {"action": r["action"], "text": VIEW_TEXT.get(r["action"], ""),
            "reasons": list(r.get("reasons") or []), "scores": dict(r.get("scores") or {})}


def chain(person_id, day=None, data=None, data_dir=None):
    """→ 上述 dict；查无此人返回 None。纯读：不改 data、不写盘、不看时钟。"""
    if data is None:
        data = load_data(data_dir)
    people = data.get("people") or []
    person = _find_person(people, person_id)
    if person is None:
        return None

    if day is None:
        day = data.get("today")
    if day is None:
        day = load_world(data_dir)["today"]
    day = int(day)

    world = {}
    if any(data.get(k) is None for k in ("regions", "events", "intents", "profiles")):
        world = load_world(data_dir, day)
    for k in ("regions", "events", "intents", "profiles"):
        world[k] = data.get(k) if data.get(k) is not None else world.get(k)

    memories = [m for m in (data.get("memory") or []) if isinstance(m, dict)]
    bonds = [b for b in (data.get("bonds") or []) if isinstance(b, dict)]
    my_memories = [m for m in memories if m.get("person_id") == person_id]
    vis, hidden = _visible(person, my_memories, day)

    return {
        "person": {
            "id": person.get("id"),
            "called": person.get("called") or person.get("id"),
            "region_id": person.get("region_id"),
            "power": person.get("power"),
            "org": person.get("org"),
            "role": person.get("role"),
            "memory_span": person.get("memory_span"),
            "unfinished": person.get("unfinished"),
        },
        "visible": [{"day": _day_of(m), "kind": m.get("kind"), "text": m.get("text"),
                     "event_id": m.get("event_id")} for m in vis],
        "hidden_count": hidden,
        "loss": _loss(vis),
        "bonds": _bonds(person_id, bonds),
        "today": _today(person, memories, bonds, day, world, people),
    }


# ---------------------------------------------------------------- 人读输出（每段 ≤6 行）
def _section(title, lines, cap=5):
    out = [title]
    out.extend(lines[:cap])
    if len(lines) > cap:
        out.append("  …… 还有 %d 条" % (len(lines) - cap))
    return out


def render(out, day):
    """身份七面 → 记忆链（按天）→ 认不出的 → 关系 → 今天最该做的事；每段不超过 6 行。"""
    p = out["person"]
    blocks = []

    # 身份七面 = id / 称呼 / 区 / 势力 / 组织 / 职责 / 跨度（外加未了的事），压进 5 行
    ident = [
        "【%s】%s · %s · %s · %s" % (p["called"], p["id"], p["region_id"] or "?", p["power"] or "?",
                                    p["org"] or "?"),
        "  他每天做：%s" % (p["role"] or "?"),
        "  记忆跨度：%s" % (p["memory_span"] or "?"),
        "  未了的事：%s" % (p["unfinished"] or "（没有记下来的）"),
    ]
    blocks.append(ident)

    vis = out["visible"]
    total = len(vis) + out["hidden_count"]
    mem = ["记忆链（跨度 %s · 此刻看得见 %d 条 / 共 %d 条）"
           % (p["memory_span"] or "?", len(vis), total)]
    if vis:
        tail = vis[-3:]
        if len(vis) > len(tail):
            mem.append("  …… 更早还有 %d 条" % (len(vis) - len(tail)))
        for m in tail:
            mem.append("  第 %s 天 · %s · %s%s" % (
                m["day"], KIND.get(m["kind"], m["kind"]), m["text"] or "",
                ("（%s）" % m["event_id"]) if m["event_id"] else ""))
    else:
        mem.append("  （空的——这本身就是一件事）")
    if out["hidden_count"]:
        mem.append("  另有 %d 条在跨度之外——他记不起来，但确实发生过。" % out["hidden_count"])
    blocks.append(mem)

    loss = out["loss"]
    if loss:
        blocks.append(_section("认不出的（%d 条）" % len(loss),
                               ["  %s%s" % (m["text"] or "",
                                            ("（%s）" % m["event_id"]) if m["event_id"] else "")
                                for m in loss], cap=4))
    else:
        blocks.append(["认不出的", "  没有——他还认得出身边的人。"])

    bonds = out["bonds"]
    if bonds:
        rows = ["  %s · 帮 %d / 教 %d / 背约 %d · 最近 第 %s 天 · trust %+.2f"
                % (b["with"], b["helped"], b["taught"], b["breached"],
                   b["last_day"] if b["last_day"] is not None else "?", b["trust"]) for b in bonds]
        blocks.append(_section("关系（%d 条）" % len(bonds), rows, cap=4))
    else:
        blocks.append(["关系", "  没有来往记录——一个人也没打过交道。"])

    t = out["today"]
    why = " · ".join(t["reasons"][:4]) + (" …" if len(t["reasons"]) > 4 else "")
    blocks.append([
        "今天最该做的一件事（第 %d 天 · %s）" % (day, t["action"]),
        "  → %s" % (t["text"] or t["action"]),
        "  为什么：%s" % (why or "（无理由码）"),
    ])

    lines = []
    for b in blocks:
        if lines:
            lines.append("")
        lines.extend(b)
    return "\n".join(lines)


def _main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    import argparse
    ap = argparse.ArgumentParser(description="点开一个人，看他的记忆链（只读）")
    ap.add_argument("--person", required=True, help="居民 id，例如 P0101")
    ap.add_argument("--day", type=int, default=None, help="公开日；缺省读 time.json")
    ap.add_argument("--json", action="store_true", help="整份机读输出")
    ap.add_argument("--data-dir", default=None, help="（测试用）people/memory/bonds 所在目录")
    a = ap.parse_args(argv)

    out = chain(a.person, a.day, data_dir=a.data_dir)
    if out is None:
        print("✗ 没有这个人 %s（people.json 里查不到）" % a.person, file=sys.stderr)
        if a.json:
            print("null")
        return 1
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    day = a.day if a.day is not None else int(load_world(a.data_dir)["today"])
    print(render(out, day))
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))

# -*- coding: utf-8 -*-
"""测试夹具：造隔离世界、独立重算、断言收集。

原则：
  · 测试永远不写真实 data/，一切在临时目录里；
  · 期望值用「独立实现」算，不调用被测代码；
  · 每个断言都打印，失败不中断（收集后统一返回）。
"""
import hashlib
import json
import os
import random
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(MODULE, "src"))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

REGIONS = [{"id": "R01", "name": "甲区"}, {"id": "R02", "name": "乙区"}, {"id": "R03", "name": "丙区"}]
EVENT_TYPES = ["build", "help", "teach", "repair", "blackout", "breach", "slip", "weather"]
SPANS = ["三天", "三年", "全部", "记不住"]
NEEDS_POOL = ["算力", "温度", "带宽", "陪伴"]


class Suite:
    def __init__(self, name):
        self.name = name
        self.ok = 0
        self.fails = []
        print("\n== %s ==" % name)

    def check(self, name, cond, detail=""):
        if cond:
            self.ok += 1
            print("  ✓ " + name + (("  · " + detail) if detail else ""))
        else:
            self.fails.append(name)
            print("  ✗ " + name + (("  · " + detail) if detail else ""))

    def done(self):
        print("\n%s：通过 %d · 失败 %d" % (self.name, self.ok, len(self.fails)))
        if self.fails:
            print("失败项：" + "、".join(self.fails))
            return 1
        return 0


def make_people(n, rng):
    out = []
    for i in range(1, n + 1):
        rid = rng.choice([r["id"] for r in REGIONS])
        spans = rng.choices(SPANS, weights=[25, 30, 25, 20])[0]
        needs = rng.sample(NEEDS_POOL, k=rng.randint(0, 2))
        out.append({
            "id": "P%04d" % i,
            "called": "人%d" % i,
            "name": None,
            "region_id": rid,
            "role": "守望 · 航道",
            "unfinished": "把第 %d 件事做完。" % i,
            "species": rng.choice(["carbon", "silicon", "city"]),
            "host": rng.choice(["自立", "机源", "人源"]),
            "function": "守望",
            "guild": "航道",
            "vital": ["记忆", "回响"],
            "needs": needs,
            "memory_span": spans,
            "faction": "newcomer",
            "gender": "无定",
            "age": None,
            "block": rng.choice(["东一街", "旧市口", "七号桥"]),
        })
    return out


def make_events(people, days, rng):
    ids = [p["id"] for p in people]
    events = []
    seq = 0
    for day in range(1, days + 1):
        etype = rng.choice(EVENT_TYPES)
        seq += 1
        ev = {"id": "E%04d" % seq, "day": day, "region_id": rng.choice([r["id"] for r in REGIONS]),
              "type": etype, "text": "%s 事件" % etype, "actors": [], "causes": [],
              "weights": {"positive": 1, "cost": 0}}
        if etype in ("build", "repair", "slip", "weather"):
            ev["actors"] = [rng.choice(ids)]
        elif etype == "help" and rng.random() < 0.15:
            ev["actors"] = [rng.choice(ids)]
            ev["by"] = "player"
        else:
            ev["actors"] = rng.sample(ids, 2)
        pool = [p for p in ids if p not in ev["actors"]]
        ev["witnesses"] = rng.sample(pool, k=min(len(pool), rng.randint(0, 4)))
        events.append(ev)
    return events


def make_seed():
    return [
        {"id": "M0001", "person_id": "P0001", "day": 0, "kind": "kept",
         "text": "种子一。", "event_id": None, "unrecognized": None},
        {"id": "M0002", "person_id": "P0002", "day": 0, "kind": "given",
         "text": "种子二。", "event_id": None, "unrecognized": None},
    ]


def make_world(tmp, n_people=60, days=120, seed=7, bad_lines=0):
    """造一个隔离世界，返回路径与原始数据（不写真实 data/）。"""
    rng = random.Random(seed)
    people = make_people(n_people, rng)
    events = make_events(people, days, rng)
    seed_mem = make_seed()

    os.makedirs(tmp, exist_ok=True)
    people_p = os.path.join(tmp, "people.json")
    events_p = os.path.join(tmp, "events.jsonl")
    seed_p = os.path.join(tmp, "seed.json")
    memory_p = os.path.join(tmp, "memory.json")
    bonds_p = os.path.join(tmp, "bonds.json")

    with open(people_p, "w", encoding="utf-8") as f:
        json.dump({"version": "test", "people": people}, f, ensure_ascii=False, indent=1)
    with open(seed_p, "w", encoding="utf-8") as f:
        json.dump({"note": "test", "memories": seed_mem}, f, ensure_ascii=False, indent=2)
    with open(events_p, "w", encoding="utf-8") as f:
        for ev in events:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")
        if bad_lines:
            rng2 = random.Random(seed + 999)
            for _ in range(bad_lines):
                pos = rng2.randint(0, max(0, len(events) - 1))
                f.write('{"id": "E9\n')  # 半行
    return {
        "dir": tmp, "people": people, "events": events, "seed": seed_mem,
        "people_path": people_p, "events_path": events_p, "seed_path": seed_p,
        "memory_path": memory_p, "bonds_path": bonds_p, "bad_lines": bad_lines,
    }


# ---------------- 独立重算（不调用被测实现） ----------------

# 独立口径：玩家单人动作与 event.type 的对应关系（与 memory.PLAYER_MEMORY 逐字独立重述）
PLAYER_MEMORY_EXPECT = {
    "help": "有个外来的人帮过我。",
    "teach": "有个外来的人问过我一件事，我把知道的说了。",
    "build": "有个外来的人把我的事记了下来。",
}


def expected_memories(events, seed_mem):
    """独立重算期望记忆。witnesses 不写入（v1.5）：在场不等于被记住。"""
    rows = [(m["person_id"], m["kind"], m["text"], m.get("unrecognized"), None) for m in seed_mem]
    for ev in events:
        etype = ev.get("type")
        actors = ev.get("actors") or []
        if not actors:
            continue
        if ev.get("by") == "player" and len(actors) == 1:
            if etype in PLAYER_MEMORY_EXPECT:
                rows.append((actors[0], "kept", PLAYER_MEMORY_EXPECT[etype], None, ev["id"]))
        elif etype in ("build", "repair"):
            rows.append((actors[0], "kept", "我做过这件事。", None, ev["id"]))
        elif etype == "help" and len(actors) >= 2:
            rows.append((actors[1], "kept", "有人帮过我。", None, ev["id"]))
        elif etype == "teach" and len(actors) >= 2:
            rows.append((actors[1], "given", "有人教过我一件事。", None, ev["id"]))
        elif etype == "blackout" and len(actors) >= 2:
            rows.append((actors[0], "lost", "那一段被断电截断了。", actors[1], ev["id"]))
        # witnesses：故意不产生记忆。这里没有 elif 是设计，不是遗漏。
    return rows


def substantive(memories):
    """实质被记住的人（排除任何在场类文案）。"""
    return {m["person_id"] for m in memories if m.get("text") != "那天我在场。"}


def expected_bonds(events):
    idx = {}
    fields = {"help": "helped", "teach": "taught", "breach": "breached"}
    for ev in events:
        f = fields.get(ev.get("type"))
        actors = ev.get("actors") or []
        if not f or len(actors) < 2:
            continue
        a, b = actors[0], actors[1]
        if a == b:
            continue
        rec = idx.setdefault((a, b), {"helped": 0, "taught": 0, "breached": 0,
                                      "last_day": 0, "last_event": None})
        rec[f] += 1
        if int(ev.get("day") or 0) >= rec["last_day"]:
            rec["last_day"] = int(ev.get("day") or 0)
            rec["last_event"] = ev.get("id")
    return idx


# ---------------- 不变量检查（独立于 world_ops） ----------------

def validate_world(people, memories, bonds):
    problems = []
    ids = [p.get("id") for p in people]
    if len(ids) != len(set(ids)):
        problems.append("people: id 重复")
    pids = set(ids)
    mids = [m.get("id") for m in memories]
    if len(mids) != len(set(mids)):
        problems.append("memories: id 重复")
    for m in memories:
        if m.get("person_id") not in pids:
            problems.append("%s: person_id 不存在" % m.get("id"))
        if m.get("kind") == "lost" and m.get("event_id") and not m.get("unrecognized"):
            problems.append("%s: lost 缺 unrecognized" % m.get("id"))
        if m.get("unrecognized"):
            if m["unrecognized"] not in pids:
                problems.append("%s: unrecognized 不存在" % m.get("id"))
            if m["unrecognized"] == m.get("person_id"):
                problems.append("%s: unrecognized 是自己" % m.get("id"))
    seen_pairs = set()
    for b in bonds:
        pair = (b.get("a"), b.get("b"))
        if b.get("a") == b.get("b"):
            problems.append("bonds: 自指 %s" % b.get("a"))
        if b.get("a") not in pids:
            problems.append("bonds: a 不存在 %s" % b.get("a"))
        if b.get("b") not in pids:
            problems.append("bonds: b 不存在 %s" % b.get("b"))
        for field in ("helped", "taught", "breached", "last_day"):
            v = b.get(field)
            if isinstance(v, int) and not isinstance(v, bool) and v < 0:
                problems.append("bonds: %s 为负数 %s" % (field, v))
        if pair in seen_pairs:
            problems.append("bonds: (a,b) 重复 %s→%s" % pair)
        seen_pairs.add(pair)
    return problems


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fresh_dir(prefix="resident-test-"):
    return tempfile.mkdtemp(prefix=prefix)


def cleanup(path):
    shutil.rmtree(path, ignore_errors=True)

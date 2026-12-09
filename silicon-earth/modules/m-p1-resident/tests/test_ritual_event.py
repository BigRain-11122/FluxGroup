# -*- coding: utf-8 -*-
"""B41 接入验收 · 节日 → 世界事件（gather）

在临时副本里：给 rituals.json 加一条 day+1 的试节日 → 引擎推进 1 天必须写出一条 gather 事件，
区按 scope、actors 在本区、causes 指向真实事件、可追溯（festival-trace）、可复算（同一天同一份）；
gather 进记忆与契约；没有节日时世界不多写；rituals 层缺失时世界照常推进。真实数据只读。
rc=0 全过 / 1 失败。"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
ok = True


def check(cond, msg):
    global ok
    print(("PASS  " if cond else "FAIL  ") + msg)
    ok = ok and cond


def run(cwd, *args):
    return subprocess.run([sys.executable] + list(args), cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def fresh():
    tmp = tempfile.mkdtemp(prefix="ritual-")

    def ign(d, names):
        skip = {"__pycache__", "Library", "Temp", "Logs", "obj", "Build", "UserSettings", ".git", "dist", "behavior", "project"}
        return [n for n in names if n in skip or n.endswith(".pyc")]
    for d in ("modules", "CONTRACTS", "tools"):
        shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, d), ignore=ign)
    return tmp


def read_events(tmp):
    p = os.path.join(tmp, "modules", "m-w2-clock", "data", "events.jsonl")
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def jload(p):
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def add_festival(tmp, day, scope, fid="fixture-day"):
    p = os.path.join(tmp, "modules", "m-p1-resident", "spec", "rituals.json")
    d = jload(p)
    d["festivals"].append({"id": fid, "day": day, "name": "试节日", "note": "测试夹具：只存在于临时副本",
                           "scope": scope, "basis": "test_ritual_event.py 夹具，不入正典"})
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


def seed_intents(tmp):
    """按真实闭环顺序：先出当日意图清单（引擎消费 day-1 的那份），再推进。"""
    day = jload(os.path.join(tmp, "modules", "m-w2-clock", "data", "time.json"))["day"]
    out = os.path.join("modules", "m-p1-resident", "data", "behavior", "agent-%d.json" % day)
    return run(tmp, "modules/m-p1-resident/src/cognition/agent_core.py", "intents", "--day", str(day), "--out", out)


tmp = fresh()
seed_intents(tmp)
day = jload(os.path.join(tmp, "modules", "m-w2-clock", "data", "time.json"))["day"]
people = {x["id"]: x for x in jload(os.path.join(tmp, "modules", "m-p1-resident", "data", "people.json"))["people"]}
before = read_events(tmp)

# 1 有节日（scope=区）→ 当天 3 条事件：环境 + 节日 + 意图
add_festival(tmp, day + 1, "R09")
p = run(tmp, "modules/m-w2-clock/engine.py", "1")
check(p.returncode == 0, "引擎推进 rc=0（" + (p.stdout or p.stderr).strip().splitlines()[-1][:70] + "）")
new = read_events(tmp)[len(before):]
check(len(new) == 3, "第 %d 天有 3 条事件（环境 1 + 节日 1 + 意图 1），实际 %d" % (day + 1, len(new)))
gathers = [e for e in new if e["type"] == "gather"]
check(len(gathers) == 1, "其中有且只有 1 条 gather")
ge = gathers[0] if gathers else None
if ge:
    check(ge["day"] == day + 1 and ge["region_id"] == "R09", "节日事件落在正日与 scope 指定的区（第 %d 天 · %s）" % (ge["day"], ge["region_id"]))
    check(all(people[a]["region_id"] == "R09" for a in ge["actors"]), "actors 都在 R09")
    ids = {e["id"] for e in read_events(tmp)}
    check(all(c in ids for c in ge["causes"]), "causes 指向真实事件")
    check(ge["weights"] == {"positive": 1, "cost": 0}, "节日是正事件（positive=1 cost=0）且不改他人权重")
    check("试节日" in ge["text"] or "节" in ge["text"], "text 提到这个节日")

# 2 可追溯：festival-trace 一行，指向上面那条事件
tp = os.path.join(tmp, "modules", "m-w2-clock", "data", "festival-trace.jsonl")
trace = [json.loads(l) for l in open(tp, encoding="utf-8") if l.strip()] if os.path.exists(tp) else []
mine = [t for t in trace if t.get("day") == day + 1]
check(len(mine) == 1 and ge and mine[0]["event_id"] == ge["id"] and mine[0]["festival_id"] == "fixture-day",
      "节日→事件可追溯（festival-trace 指向 gather 事件）")

# 3 记忆与契约：gather 进记忆；validate 接受新类型
run(tmp, "modules/m-p1-resident/cli.py", "derive")
mem = jload(os.path.join(tmp, "modules", "m-p1-resident", "data", "memory.json"))["memories"]
gmem = [m for m in mem if m.get("day") == day + 1 and "街上的人都到齐了" in str(m.get("text"))]
check(len(gmem) == 2, "两个在场的人都记下了这一天（%d 条记忆）" % len(gmem))
run(tmp, "modules/m-w3-settle/settle.py")
run(tmp, "modules/m-p1-resident/cli.py", "derive")
p = run(tmp, "tools/world_ops.py", "validate")
check(p.returncode == 0, "副本 validate rc=0（契约接受 gather）" + ("" if p.returncode == 0 else " · " + (p.stdout or p.stderr).strip()[-200:]))

# 4 可复算：同一份输入再跑一次 → 新事件逐字节一致
tmp2 = fresh()
seed_intents(tmp2)
add_festival(tmp2, day + 1, "R09")
run(tmp2, "modules/m-w2-clock/engine.py", "1")
ep = os.path.join("modules", "m-w2-clock", "data", "events.jsonl")
a = [l for l in open(os.path.join(tmp, ep), encoding="utf-8") if l.strip()][len(before):]
b = [l for l in open(os.path.join(tmp2, ep), encoding="utf-8") if l.strip()][len(before):]
check(a == b, "同一份节日表 + 同一天 → 事件逐字节一致")

# 5 无节日：世界不多写（当前正典表在 day+1 没有节日）
tmp3 = fresh()
seed_intents(tmp3)
run(tmp3, "modules/m-w2-clock/engine.py", "1")
n3 = read_events(tmp3)[len(before):]
check(len(n3) == 2 and not [e for e in n3 if e["type"] == "gather"], "没有正日节日 → 仍是 2 条事件（环境 1 + 意图 1），不造节日")

# 6 降级：rituals 层缺失 → 世界照常推进
tmp4 = fresh()
seed_intents(tmp4)
os.remove(os.path.join(tmp4, "modules", "m-p1-resident", "spec", "rituals.json"))
p = run(tmp4, "modules/m-w2-clock/engine.py", "1")
n4 = read_events(tmp4)[len(before):]
check(p.returncode == 0 and len(n4) == 2, "节日表缺失 → 世界照常推进（2 条事件）")

for t in (tmp, tmp2, tmp3, tmp4):
    shutil.rmtree(t, ignore_errors=True)
print("\n结论：" + ("全部通过" if ok else "有失败"))
sys.exit(0 if ok else 1)

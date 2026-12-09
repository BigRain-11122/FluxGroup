# -*- coding: utf-8 -*-
"""闭环 S1 verify · 居民意图 → 世界事件（T20 生产者 / T21 消费者共用的验收）

在临时副本里：认知核心出当日意图清单 → 引擎推进 1 天并消费 ≤1 条意图 → 新事件过契约、可追溯；
意图层缺失时世界照常推进；意图清单幂等。真实数据只读。rc=0 全过 / 1 失败。"""
import hashlib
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
    return subprocess.run([sys.executable] + list(args), cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def fresh():
    tmp = tempfile.mkdtemp(prefix="loop-")

    def ign(d, names):
        skip = {"__pycache__", "Library", "Temp", "Logs", "obj", "Build", "UserSettings", ".git", "dist", "behavior", "project"}
        return [n for n in names if n in skip or n.endswith(".pyc")]
    for d in ("modules", "CONTRACTS", "tools"):
        shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, d), ignore=ign)
    return tmp


tmp = fresh()
day = json.load(open(os.path.join(tmp, "modules", "m-w2-clock", "data", "time.json"), encoding="utf-8-sig"))["day"]
people_n = len(json.load(open(os.path.join(tmp, "modules", "m-p1-resident", "data", "people.json"), encoding="utf-8-sig"))["people"])
events0 = [l for l in open(os.path.join(tmp, "modules", "m-w2-clock", "data", "events.jsonl"), encoding="utf-8") if l.strip()]

# 1 生产者：意图清单
out = os.path.join("modules", "m-p1-resident", "data", "behavior", "agent-%d.json" % day)
p = run(tmp, "modules/m-p1-resident/src/cognition/agent_core.py", "intents", "--day", str(day), "--out", out)
check(p.returncode == 0, "意图清单生成 rc=0（" + (p.stdout or p.stderr).strip()[-90:] + "）")
d1 = json.load(open(os.path.join(tmp, out), encoding="utf-8"))
check(len(d1["behaviors"]) == people_n and all(b["person_id"] and b["code"] for b in d1["behaviors"]), "一人一条意图（%d 条）" % len(d1["behaviors"]))
h1 = hashlib.sha256(open(os.path.join(tmp, out), "rb").read()).hexdigest()
p = run(tmp, "modules/m-p1-resident/src/cognition/agent_core.py", "intents", "--day", str(day), "--out", out)
check(hashlib.sha256(open(os.path.join(tmp, out), "rb").read()).hexdigest() == h1, "意图清单幂等（同日重跑字节一致）")

# 2 消费者：引擎推进 1 天，消费 1 条意图
p = run(tmp, "modules/m-w2-clock/engine.py", "1")
check(p.returncode == 0, "引擎推进 rc=0")
lines = [l for l in open(os.path.join(tmp, "modules", "m-w2-clock", "data", "events.jsonl"), encoding="utf-8") if l.strip()]
new = [json.loads(l) for l in lines[len(events0):]]
check(len(new) == 2 and all(e["day"] == day + 1 for e in new), "第 %d 天有 2 条事件（环境 1 + 意图 1）" % (day + 1))
trace_path = os.path.join(tmp, "modules", "m-w2-clock", "data", "intent-conversions.jsonl")
# 只看"今天"的痕迹（真实痕迹文件随循环累积几十行，不能用整文件长度判）
_all = [json.loads(l) for l in open(trace_path, encoding="utf-8") if l.strip()] if os.path.exists(trace_path) else []
trace = [t for t in _all if t.get("day") == day + 1]
check(len(trace) == 1 and trace[0]["event_id"] in [e["id"] for e in new], "转换可追溯（痕迹指向新事件）")
ievent = next((e for e in new if e["id"] == trace[0]["event_id"]), None) if trace else None
people = {x["id"]: x for x in json.load(open(os.path.join(tmp, "modules", "m-p1-resident", "data", "people.json"), encoding="utf-8-sig"))["people"]}
if ievent:
    check(ievent["type"] in ("help", "repair", "build") and ievent["actors"][0] == trace[0]["person_id"], "意图事件类型合法且 actors[0]=意图本人（%s）" % ievent["type"])
    check(all(people[a]["region_id"] == ievent["region_id"] for a in ievent["actors"]), "actors 都在本区")
    ids = {json.loads(l)["id"] for l in lines}
    check(all(c in ids for c in ievent["causes"]), "causes 指向真实事件")
    if trace[0]["code"] == "repay":
        check(ievent["type"] == "help" and ievent["actors"][0] == trace[0]["person_id"], "repay 方向正确：给出方=还人情的人")
    print("意图事件：" + ievent["text"])
# 3 契约与派生一致（按 advance 的顺序：派生→结算，再 validate——否则 validate 会正确地报结算过期）
run(tmp, "modules/m-p1-resident/cli.py", "derive")
run(tmp, "modules/m-w3-settle/settle.py")
p = run(tmp, "tools/world_ops.py", "validate")
check(p.returncode == 0, "副本 validate rc=0（事件过契约、派生新鲜）" + ("" if p.returncode == 0 else " · " + (p.stdout or p.stderr).strip()[-200:]))
# 4 降级：删掉意图层，世界照常推进
shutil.rmtree(os.path.join(tmp, "modules", "m-p1-resident", "data", "behavior"), ignore_errors=True)
p = run(tmp, "modules/m-w2-clock/engine.py", "1")
lines2 = [l for l in open(os.path.join(tmp, "modules", "m-w2-clock", "data", "events.jsonl"), encoding="utf-8") if l.strip()]
new2 = [json.loads(l) for l in lines2[len(lines):]]
check(p.returncode == 0 and len(new2) == 1, "意图层缺失 → 世界照常推进（当天 1 条事件）")
shutil.rmtree(tmp, ignore_errors=True)
sys.exit(0 if ok else 1)

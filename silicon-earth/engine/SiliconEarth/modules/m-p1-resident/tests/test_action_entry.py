# -*- coding: utf-8 -*-
"""T25 verify · 首街最小动作入口（基于 T24）：机会稳定 ID + 请求 ID 幂等。
隔离存档（临时副本）四项：①选中正确居民 ②无效 ID 被拒 ③重复请求只写一条事件且返回原回执 ④居民下一步变化可从事件追回。
附：过期机会（--saw-day≠今天）明确拒绝。rc=0 全过 / 1 失败。"""
import importlib.util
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


def ign(d, names):
    skip = {"__pycache__", "Library", "Temp", "Logs", "obj", "Build", "UserSettings", ".git", "dist", "behavior", "project"}
    return [n for n in names if n in skip or n.endswith(".pyc")]


tmp = tempfile.mkdtemp(prefix="entry-")
for d in ("modules", "CONTRACTS", "tools"):
    shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, d), ignore=ign)
# 意图清单是 gitignore 的运行时文件：从真实树只读拷一份今天的（没有也能跑：机会生成器会现算兜底）
bdir_src, bdir_dst = os.path.join(ROOT, "modules", "m-p1-resident", "data", "behavior"), os.path.join(tmp, "modules", "m-p1-resident", "data", "behavior")
if os.path.isdir(bdir_src):
    shutil.copytree(bdir_src, bdir_dst)
spec = importlib.util.spec_from_file_location("opportunities", os.path.join(tmp, "modules", "m-p1-resident", "src", "cognition", "opportunities.py"))
op = importlib.util.module_from_spec(spec)
spec.loader.exec_module(op)
core = op.core
people = {p["id"]: p for p in core.first_list(core.load(core.PEOPLE, [])) if isinstance(p, dict)}
events = core.load_events()
day = int(core.load(core.TIME, {"day": 0})["day"])
regions = core.region_state()
intents = op.load_intents(day)
profiles = core.load(core.PROFILES, None)
memories = core.first_list(core.load(core.MEMORY))
table = op.build(day, regions, people, intents, events, [], [], None, memories, profiles)
# 挑一个"帮了之后决策真的会变"的居民的机会
pick = None
for rid, inv in sorted(table.items()):
    for x in inv:
        pid = x.get("person_id")
        if not pid:
            continue
        my_m = [m for m in memories if isinstance(m, dict) and m.get("person_id") == pid]
        if core.decide(people[pid], my_m, [], day, regions, [], profiles)["action"] not in ("find_unrecognized", "vague_loss", "write_down", "repay"):
            pick = x
            break
    if pick:
        break
check(pick is not None, "找到可用机会（%s）" % (pick or {}).get("id"))
ev_path = os.path.join(tmp, "modules", "m-w2-clock", "data", "events.jsonl")
n0 = sum(1 for l in open(ev_path, encoding="utf-8") if l.strip())
CLI = [sys.executable, os.path.join("modules", "m-p1-resident", "src", "cognition", "opportunities.py"), "act"]


def run(args):
    p = subprocess.run(CLI + args, cwd=tmp, capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        return p.returncode, json.loads((p.stdout or "").strip().splitlines()[-1])
    except Exception:
        return p.returncode, {"raw": (p.stdout or p.stderr)[-200:]}


# ① 选中正确居民（--apply 真写）
rc, r1 = run(["--opportunity", pick["id"], "--request", "req-001", "--apply"])
lines = [json.loads(l) for l in open(ev_path, encoding="utf-8") if l.strip()][n0:]
check(rc == 0 and r1.get("status") == "accepted" and r1.get("person_id") == pick["person_id"], "① 接受并选中正确居民（%s）" % r1.get("person_id"))
check(len(lines) == 1 and lines[0].get("by") == "player" and lines[0].get("actors") == [pick["person_id"]] and r1.get("event_id") == lines[0]["id"],
      "① 事件 actors=选中居民，by=player，回执带事件 ID（%s）" % r1.get("event_id"))
# ③ 重复请求 → 原回执，不再写事件
rc, r2 = run(["--opportunity", pick["id"], "--request", "req-001", "--apply"])
n_after = sum(1 for l in open(ev_path, encoding="utf-8") if l.strip())
check(rc == 0 and r2.get("duplicated") is True and r2.get("event_id") == r1.get("event_id") and n_after == n0 + 1,
      "③ 同一请求重试返回原回执，事件仍只有 1 条")
# ② 无效 ID
rc, r3 = run(["--opportunity", "opp-does-not-exist", "--request", "req-002", "--apply"])
check(rc == 2 and r3.get("status") == "rejected" and r3.get("reason") == "invalid_opportunity_id" and sum(1 for l in open(ev_path, encoding="utf-8") if l.strip()) == n0 + 1,
      "② 无效机会 ID 被拒（invalid_opportunity_id），未写事件")
# 过期机会
rc, r4 = run(["--opportunity", pick["id"], "--request", "req-003", "--saw-day", str(day - 1), "--apply"])
check(rc == 2 and r4.get("reason") == "expired_opportunity", "过期机会（昨天看到的）被明确拒绝")
# ④ 居民下一步变化可从事件追回：决策=repay 且理由 debt:player；kept 记忆指向该事件
mem2 = core.first_list(core.load(core.MEMORY))
kept = [m for m in mem2 if isinstance(m, dict) and m.get("person_id") == pick["person_id"] and m.get("kind") == "kept" and m.get("event_id") == r1.get("event_id")]
my_m = [m for m in mem2 if isinstance(m, dict) and m.get("person_id") == pick["person_id"]]
after = core.decide(people[pick["person_id"]], my_m, [], day, regions, [], profiles)
check(len(kept) == 1 and after["action"] == "repay" and any(s.startswith("debt:player") for s in after["reasons"]),
      "④ kept 记忆指向事件 %s，决策变为 repay（debt:player）——可从事件追回" % r1.get("event_id"))
shutil.rmtree(tmp, ignore_errors=True)
sys.exit(0 if ok else 1)

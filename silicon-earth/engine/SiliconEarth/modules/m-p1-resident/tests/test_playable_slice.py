# -*- coding: utf-8 -*-
"""T24 verify · 首街可玩切片后端（D21③）：玩家点一个机会 → by=player 的 help 事件 → 派生记忆 → 该居民决策改变（欠玩家人情→去还）。
在临时副本里真跑；真实世界只读。rc=0 全过 / 1 失败。"""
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


tmp = tempfile.mkdtemp(prefix="slice-")
for d in ("modules", "CONTRACTS", "tools"):
    shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, d), ignore=ign)
ev_path = os.path.join(tmp, "modules", "m-w2-clock", "data", "events.jsonl")
n0 = sum(1 for l in open(ev_path, encoding="utf-8") if l.strip())

p = subprocess.run([sys.executable, os.path.join("modules", "m-p1-resident", "src", "cognition", "opportunities.py"), "act", "--apply", "--region", "R01"],
                   cwd=tmp, capture_output=True, text=True, encoding="utf-8", errors="replace")
out = (p.stdout or "") + (p.stderr or "")
check(p.returncode == 0, "点机会→写事件→派生→决策改变 rc=0")
check("动手后" in out and "repay" in out and "debt:player" in out, "居民决策变为「去还」且理由是欠玩家人情")
lines = [l for l in open(ev_path, encoding="utf-8") if l.strip()]
new = [json.loads(l) for l in lines[n0:]]
check(len(new) == 1 and new[0].get("by") == "player" and new[0].get("type") == "help" and len(new[0].get("actors", [])) == 1,
      "新增 1 条 by=player 的 help 事件，被帮的人在 actors（可追溯）")
mem = json.load(open(os.path.join(tmp, "modules", "m-p1-resident", "data", "memory.json"), encoding="utf-8"))
kept = [m for m in (mem if isinstance(mem, list) else next(v for v in mem.values() if isinstance(v, list)))
        if m.get("kind") == "kept" and "外来" in str(m.get("text", "")) and m.get("event_id") == new[0]["id"]]
check(len(kept) == 1, "被帮的人记下「有个外来的人帮过我」，event_id 指向该事件（记忆↔事件闭环）")
for l in out.splitlines()[-4:]:
    print("  " + l[:120])
shutil.rmtree(tmp, ignore_errors=True)
sys.exit(0 if ok else 1)

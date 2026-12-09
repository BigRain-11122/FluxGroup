# -*- coding: utf-8 -*-
"""T20 verify · 意图层生产者：认知核心为全体居民出当日意图清单。
只验生产者（消费者在 T21）：一人一条 · 幂等 · 不写世界数据。rc=0 全过 / 1 失败。"""
import hashlib
import json
import os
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


world_files = [os.path.join(ROOT, "modules", "m-w2-clock", "data", f) for f in ("time.json", "events.jsonl")] + \
              [os.path.join(ROOT, "modules", "m-w3-settle", "data", "state.json"), os.path.join(ROOT, "modules", "m-p1-resident", "data", "memory.json")]
before = [hashlib.sha256(open(p, "rb").read()).hexdigest() for p in world_files if os.path.exists(p)]
day = json.load(open(os.path.join(ROOT, "modules", "m-w2-clock", "data", "time.json"), encoding="utf-8-sig"))["day"]
people_n = len(json.load(open(os.path.join(ROOT, "modules", "m-p1-resident", "data", "people.json"), encoding="utf-8-sig"))["people"])
tmp = tempfile.mkdtemp(prefix="intents-")
out = os.path.join(tmp, "agent-%d.json" % day)


def gen():
    return subprocess.run([sys.executable, os.path.join(ROOT, "modules", "m-p1-resident", "src", "cognition", "agent_core.py"),
                           "intents", "--day", str(day), "--out", out], capture_output=True, text=True, encoding="utf-8", errors="replace")


p = gen()
check(p.returncode == 0, "意图清单生成 rc=0")
d = json.load(open(out, encoding="utf-8"))
b = d["behaviors"]
check(len(b) == people_n and len({x["person_id"] for x in b}) == people_n, "一人一条、id 唯一（%d 条）" % len(b))
check(all(x["code"] and x["day"] == day for x in b), "每条带 code 与 day")
h = hashlib.sha256(open(out, "rb").read()).hexdigest()
gen()
check(hashlib.sha256(open(out, "rb").read()).hexdigest() == h, "同日重跑字节一致（幂等）")
after = [hashlib.sha256(open(p_, "rb").read()).hexdigest() for p_ in world_files if os.path.exists(p_)]
check(before == after, "不写世界数据（时钟/事件/结算/记忆哈希不变）")
print("分布：" + json.dumps(dict(__import__("collections").Counter(x["code"] for x in b).most_common()), ensure_ascii=False))
sys.exit(0 if ok else 1)

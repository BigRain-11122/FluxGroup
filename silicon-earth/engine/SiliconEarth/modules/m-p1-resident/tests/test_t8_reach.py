# -*- coding: utf-8 -*-
"""T14 verify · T8 兜底可达（2026-12-03）

在临时目录重新派生行为清单（不污染 data/behavior），断言：
  ① unfinished 占比 ≥ 20%（迁移前实测 0%）；
  ② 被迁移者（户籍源带 needs_orig）needs 必须为空且 needs_orig 保留原值；
  ③ 创始 27 人一个都没被动过。
rc=0 全过 / 1 任一失败。
"""
import collections
import json
import os
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(MOD, "..", ".."))


def load(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


day = load(os.path.join(ROOT, "modules", "m-w2-clock", "data", "time.json"), {"day": 0})["day"]
tmp = tempfile.mkdtemp(prefix="t8-")
out = os.path.join(tmp, "behavior.json")
r = subprocess.run([sys.executable, os.path.join(MOD, "cli.py"), "behavior", "--day", str(day), "--out", out],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
if r.returncode != 0:
    print("FAIL behavior 派生 rc=%d\n%s" % (r.returncode, (r.stderr or r.stdout)[-400:]))
    sys.exit(1)
data = load(out)
recs = next((v for v in data.values() if isinstance(v, list)), []) if isinstance(data, dict) else []
if not recs or not isinstance(recs[0], dict):
    print("FAIL 行为清单结构未知：%s" % (list(data.keys()) if isinstance(data, dict) else type(data)))
    sys.exit(1)
akey = next((k for k in ("code", "action", "rule", "next_action", "intent") if k in recs[0]), None)
if not akey:
    print("FAIL 行为记录无动作字段：%s" % list(recs[0].keys()))
    sys.exit(1)
dist = collections.Counter(x.get(akey) for x in recs)
total, unf = len(recs), dist.get("unfinished", 0)

migrated = bad = 0
for i in range(1, 10):
    d = load(os.path.join(MOD, "data", "regions", "R%02d.json" % i))
    if d is None:
        continue
    people = d.get("people", d) if isinstance(d, dict) else d
    for person in people:
        if isinstance(person, dict) and "needs_orig" in person:
            migrated += 1
            if person.get("needs") != [] or not person.get("needs_orig"):
                bad += 1
seed = load(os.path.join(MOD, "data", "people.seed27.json"), [])
seed_people = seed.get("people", seed) if isinstance(seed, dict) else seed
seed_mig = sum(1 for x in seed_people if isinstance(x, dict) and "needs_orig" in x)

ok = True


def check(cond, msg):
    global ok
    print(("PASS  " if cond else "FAIL  ") + msg)
    ok = ok and cond


check(total > 0 and unf * 100 >= total * 20, "unfinished 占比 %.1f%%（%d/%d）≥ 20%%" % (100.0 * unf / max(1, total), unf, total))
check(migrated >= 3000 and bad == 0, "被迁移者 %d 人：needs 为空且 needs_orig 保留，异常 %d" % (migrated, bad))
check(seed_mig == 0, "创始 27 人未被动（含 needs_orig 的 %d 人）" % seed_mig)
print("分布：" + "，".join("%s=%d" % kv for kv in dist.most_common()))
sys.exit(0 if ok else 1)

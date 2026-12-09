# -*- coding: utf-8 -*-
"""T22 verify · 单人可持续性：玩家机会生成器（D19）。
核心判据=**九区永不断档**：每个区每天 ≥3 条由真实居民/事件推导的机会，≥3 种类型，每条带理由与后果预览，确定性。
rc=0 全过 / 1 失败。"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(MOD, "..", ".."))
ok = True


def check(cond, msg):
    global ok
    print(("PASS  " if cond else "FAIL  ") + msg)
    ok = ok and cond


spec = importlib.util.spec_from_file_location("opportunities", os.path.join(MOD, "src", "cognition", "opportunities.py"))
op = importlib.util.module_from_spec(spec)
spec.loader.exec_module(op)
core = op.core

people = {p["id"]: p for p in core.first_list(core.load(core.PEOPLE, [])) if isinstance(p, dict)}
events = core.load_events()
day = int(core.load(core.TIME, {"day": 0})["day"])
regions = core.region_state()
intents = op.load_intents(day)
check(bool(intents), "当日意图清单已加载（%d 条）——闭环 S1 在跑" % len(intents))
pm = [m for m in core.first_list(core.load(core.MEMORY)) if isinstance(m, dict) and "外来" in str(m.get("text", ""))]
memories = core.first_list(core.load(core.MEMORY))
profiles = core.load(core.PROFILES, None)
table = op.build(day, regions, people, intents, events, pm, [], None, memories, profiles)
counts = {rid: len(v) for rid, v in table.items()}
check(len(counts) == 9 and all(n >= 3 for n in counts.values()), "九区每个 ≥3 条机会（%s）" % counts)
kinds = {x["kind"] for v in table.values() for x in v}
check(len(kinds) >= 3, "≥3 种机会类型（%s）" % sorted(kinds))
check(all(x["why"] and x["consequence"] for v in table.values() for x in v), "每条机会带理由码与后果预览")
check(all(x["person_id"] in people for v in table.values() for x in v if x["person_id"]), "指向的居民都真实存在")
t2 = op.build(day, regions, people, intents, events, pm, [], None, memories, profiles)
check(json.dumps(table, ensure_ascii=False, sort_keys=True) == json.dumps(t2, ensure_ascii=False, sort_keys=True), "确定性：同输入两次结果相同")
bad = [rid for rid in ("R07", "R08", "R09") if counts.get(rid, 0) < 3]
check(not bad, "烂地三区也不断档（%s）" % {r: counts.get(r) for r in ("R07", "R08", "R09")})
# evaluate 子命令（自动循环用的机检）
tmp = tempfile.mkdtemp(prefix="opp-")
out = os.path.join(tmp, "OPP.json")
p = subprocess.run([sys.executable, os.path.join(MOD, "src", "cognition", "opportunities.py"), "evaluate", "--json", out],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
check(p.returncode == 0 and json.load(open(out, encoding="utf-8"))["pass"], "evaluate --json rc=0 且 pass=true（九区不断档机检可进循环）")
# 意图层完全缺失也不断档（兜底现算）
t3 = op.build(day, regions, people, {}, events, pm, [], None, memories, profiles)
check(all(len(v) >= 3 for v in t3.values()), "意图层缺失 → 现算兜底，九区仍 ≥3 条")
first = table[sorted(table)[0]]
sample = first[0] if first else None
if sample:
    print("样例：" + "[%s] %s ｜%s" % (sample["kind"], sample["what"], sample["consequence"]))
# 冷启动（元宇宙痛点）：每区至少一条 ≤5 分钟的首动作
check(all(any(x["effort"].startswith("5") for x in v) for v in table.values()), "每区都有 ≤5 分钟的首动作（冷启动不断档）")
# 创作机会（UGC 痛点：发现/门槛/割裂）：世界告诉创作者缺什么
crow = op.creative(day, regions, people, intents, events)
check(len(crow) >= 3 and all(r["affects_target"] and r["need"] for r in crow), "创作机会 ≥3 条，每条带需求与影响目标（%d 条）" % len(crow))
check(any(r["kind"] == "tool" for r in crow) == (regions.get("R04", (None, None))[1] is not None), "创作机会含工具类需求（与算力稀缺对应）")
sys.exit(0 if ok else 1)

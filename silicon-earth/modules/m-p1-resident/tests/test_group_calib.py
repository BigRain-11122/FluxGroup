# -*- coding: utf-8 -*-
"""S2 收口 verify · 群体面标定 + 公开名声（wave 3）。
标定事实（代理实测）：群体项只能在"同层"内改变排序——全数据里只有能量洲的能量方满足 recharge>unfinished 的两层结构；
`能量方.street_base=0.26` 时 500 人抽样 group_shift_rate≈0.034，未了的事占比仍 60% 左右。
rc=0 全过 / 1 失败。"""
import importlib.util
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, ".."))


def load_mod(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(MOD, rel))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


core = load_mod("agent_core", os.path.join("src", "cognition", "agent_core.py"))
soc = load_mod("social", os.path.join("src", "cognition", "social.py"))
ok = True


def check(cond, msg):
    global ok
    print(("PASS  " if cond else "FAIL  ") + msg)
    ok = ok and cond


people = {p["id"]: p for p in core.first_list(core.load(core.PEOPLE, [])) if isinstance(p, dict)}
memories, bonds = core.first_list(core.load(core.MEMORY)), core.first_list(core.load(core.BONDS))
events = core.load_events()
day = int(core.load(core.TIME, {"day": 0})["day"])
regions = core.region_state()
profiles = core.load(core.PROFILES, None)
check(profiles["profiles"]["能量方"].get("street_base") == 0.26, "能量方 street_base=0.26（实测标定窗口 0.234–0.282）")

# 合成：能量方·能量洲·在修·无缺口 → 80% 同群体去照料街区 → attend_street 胜；0% → unfinished 胜
me = {"id": "PX", "needs": [], "memory_span": "三年", "region_id": "R04", "alignment": "核心", "power": "能量方", "called": "PX"}
pop = {"PX": me}
for i in range(1, 6):
    pop["Q%d" % i] = dict(me, id="Q%d" % i, called="Q%d" % i)
int80 = [{"person_id": "Q%d" % i, "code": "attend_street" if i <= 4 else "unfinished", "day": day} for i in range(1, 6)] + [{"person_id": "PX", "code": "unfinished", "day": day}]
int0 = [{"person_id": "Q%d" % i, "code": "unfinished", "day": day} for i in range(1, 6)] + [{"person_id": "PX", "code": "unfinished", "day": day}]
reg_poor = dict(regions, R04=(60, "repairing"))
r80 = core.decide(me, [], [], day, reg_poor, [], profiles, people=pop, intents=int80)
r0 = core.decide(me, [], [], day, reg_poor, [], profiles, people=pop, intents=int0)
check(r80["action"] == "attend_street" and any(x.startswith("group:") for x in r80["reasons"]), "合成：80%% 同群体去照料街区 → 本人 attend_street 胜出（%s）" % r80["scores"].get("attend_street"))
check(r0["action"] == "attend_street" and abs((r80["scores"]["attend_street"] - r0["scores"]["attend_street"]) - 0.12) < 1e-6,
      "合成：0%% 群体时基础项 0.26+0.15 已让无缺口的能量方去照料街区；80%% 群体再多 0.12（只放大不创生）")
reg_ok = dict(regions, R04=(90, "growing"))
check(core.decide(me, [], [], day, reg_ok, [], profiles, people=pop, intents=int80)["action"] == "unfinished", "本区在长（不需要人手）→ 街道基础项不计入 → unfinished")

# 真实世界：group_shift_rate ≥ 0.03，未了的事占比 40–75%
out = core.evaluate(people, memories, bonds, events, day, regions, profiles, 500, regions_alt=dict(regions, R04=(90, "growing")))
dist = out["distribution"]
tot = sum(dist.values())
check(out.get("group_shift_rate", 0) >= 0.03, "真实世界 500 人 group_shift_rate=%.3f ≥ 0.03（群体面真的改变排序）" % out.get("group_shift_rate", 0))
check(0.40 <= dist.get("unfinished", 0) / tot <= 0.75, "未了的事占比 %.1f%% 仍在 40–75%%（不倒向另一边）" % (100 * dist.get("unfinished", 0) / tot))

# 公开名声：只读公开事件流
evs = [{"day": day - 1, "type": "help", "actors": ["PX", "Q1"], "region_id": "R04"}, {"day": day - 2, "type": "teach", "actors": ["PX", "Q1"], "region_id": "R04"},
       {"day": day - 3, "type": "help", "actors": ["PX", "Q2"], "region_id": "R04"}]
check(abs(soc.public_reputation("PX", evs, day) - 0.75) < 1e-9, "公开名声：近 30 天帮 3 次 → 0.75")
evs_bad = [{"day": day - 1, "type": "breach", "actors": ["PX", "Q1"], "region_id": "R04"}, {"day": day - 2, "type": "breach", "actors": ["PX", "Q2"], "region_id": "R04"}]
check(soc.public_reputation("PX", evs_bad, day) == -1, "背约 2 次 → −4/3 钳到 −1")
check(soc.public_reputation("PX", evs + evs_bad, day) < 0, "好事与背约混合 → 负名声")
check(soc.public_reputation("PX", [{"day": day - 40, "type": "help", "actors": ["PX", "Q1"], "region_id": "R04"}], day) == 0, "30 天前的不计")
check(soc.public_reputation("PX", [{"day": day - 1, "type": "help", "actors": ["Q1", "PX"], "region_id": "R04"}], day) == 0, "作为接受方（actors[1]）不计——只算自己做过的好事")
# 名声接入 help_neighbor：需要 bonds（helped_in>0）才有基础效用
b = [{"a": "Q1", "b": "PX", "helped": 2, "taught": 0, "breached": 0, "last_day": day - 90, "last_event": None}]
fam = core.decide(dict(me, needs=["算力"]), [], b, day, reg_ok, [], profiles, events=evs)
check(any(x.startswith("fame:") for x in fam["reasons"]) and fam["scores"].get("help_neighbor", 0) > 0.10, "名声接入：help_neighbor × (1+0.3×0.75)，理由带 fame:（%s）" % fam["scores"].get("help_neighbor"))
check(core.decide(me, [], [], day, reg_poor, [], profiles, people=pop, intents=int80) == r80, "确定性")
sys.exit(0 if ok else 1)

# -*- coding: utf-8 -*-
"""B38 verify · 节奏导演 v1：一天只突出一个、张力曲线（大事间隔 N=5、死水提权）、不刷屏、确定性。
rc=0 全过 / 1 失败。跑法：python modules/m-v3-interact/tests/test_director.py
夹具全是手写的最小机会表（照 opportunities.build 的条目形态）；末尾另跑一次真实九区表做冒烟。"""
import importlib.util
import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(MOD, "..", ".."))
ok = True


def check(cond, msg):
    global ok
    print(("PASS  " if cond else "FAIL  ") + msg)
    ok = ok and bool(cond)


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


d = load("director", os.path.join("modules", "m-v3-interact", "src", "director.py"))


# ---------------------------------------------------------------- 夹具
def opp(kind, text, effort, rid="R01", called=None, pid=None, why=None, **extra):
    row = {"kind": kind, "person_id": pid, "called": called, "region_id": rid, "what": text,
           "why": why or ["test:" + kind], "effort": effort, "consequence": "后果预览"}
    row.update(extra)
    return row


def table():
    """两个区、十一条，六种机会齐全；长短线混着，专门用来验时间预算与大事间隔。"""
    return {
        "R01": [opp("return_visit", "阿守 还记得你这个外来的人帮过他，回去看看他现在怎么样。", "5 分钟",
                    "R01", "阿守", "P0101", ["memory:kept(player)"]),
                opp("resident_intent", "去街口看看 阿守 今天在忙什么，五分钟就能搭上话。", "5 分钟", "R01", "阿守", "P0101",
                    ["street:first_minute"]),
                opp("resident_intent", "阿守 今天要去换一点算力，顺路可以一起。", "10–20 分钟", "R01", "阿守", "P0101",
                    ["need:算力=0.60;goal:progress=0"]),
                opp("resident_intent", "校准协议 要把要紧的事写下来，你可以帮他记。", "10–20 分钟", "R01", "校准协议", "P0102",
                    ["span:记不住"]),
                opp("street_need", "R01 正在repairing：需要人手把日常维持下去。", "5–10 分钟", "R01",
                    why=["street:R01=60/repairing"])],
        "R02": [opp("blackout_help", "R02 近 7 天断过电：有人需要帮忙把记忆备份。", "5–10 分钟", "R02",
                    why=["event:blackout≤7d"]),
                opp("mediate", "R02 近 7 天有一桩背约：双方都需要一个中间人。", "10–20 分钟", "R02",
                    why=["event:breach≤7d"]),
                opp("partner", "校线 在推进那件未了的事，缺一个搭档。", "20–40 分钟", "R02", "校线", "P0201",
                    ["goal:progress=3"]),
                opp("street_need", "R02 正在repairing：需要人手把日常维持下去。", "5–10 分钟", "R02",
                    why=["street:R02=68/repairing"]),
                opp("resident_intent", "校线 今天要去换一点算力，顺路可以一起。", "10–20 分钟", "R02", "校线", "P0201",
                    ["need:算力=0.60;goal:progress=0"]),
                opp("resident_intent", "装配 今天要去换一点温度，顺路可以一起。", "10–20 分钟", "R02", "装配", "P0202",
                    ["need:温度=0.60;goal:progress=0"]),
                opp("return_visit", "装配 还记得你这个外来的人帮过他，回去看看他现在怎么样。", "5 分钟", "R02",
                    "装配", "P0202", ["memory:kept(player)"])],
    }


REGIONS = {"R01": (60, "repairing"), "R02": (68, "repairing"), "R03": (62, "repairing"),
           "R04": (56, "repairing"), "R05": (49, "waiting"), "R06": (74, "growing"),
           "R07": (33, "dispersing"), "R08": (38, "dispersing"), "R09": (42, "waiting")}
BIG_EVENT_KINDS = ("blackout_help", "mediate")


def profile(identity="visitor", familiarity=0.3, minutes=15, last=None):
    return {"familiarity": familiarity, "identity": identity, "minutes": minutes, "last_big_event_day": last}


def hi(row):
    return d.effort_range(row)[1]


def short(row):
    if not row:
        return "None"
    return "[%s] %s（%s · %s · big=%s）" % (row.get("kind"), (row.get("what") or row.get("need") or "")[:22],
                                          row.get("effort") or "时长未知", row.get("region_id"), row.get("big"))


def dump(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True)


# ---------------------------------------------------------------- ① 时间是硬的
r = d.direct(profile("visitor", 0.1, 5, None), table(), 10, REGIONS)
check(r["focus"] and hi(r["focus"]) is not None and hi(r["focus"]) <= 5,
      "① 低熟悉度 + 5 分钟（从未有大事）→ 焦点 effort ≤5 分钟：" + short(r["focus"]))
r = d.direct(profile("visitor", 0.1, 5, 9), table(), 10, REGIONS)
check(r["focus"] and hi(r["focus"]) <= 5, "① 低熟悉度 + 5 分钟（昨天有大事）→ 焦点 effort ≤5 分钟：" + short(r["focus"]))
check(r["focus"]["kind"] == "return_visit", "① 同为 5 分钟时，低熟悉度优先回访（有人记得你）：" + short(r["focus"]))
r = d.direct(profile("resident", 0.7, 60, 9), table(), 10, REGIONS)
check(r["focus"] and hi(r["focus"]) > 5, "① 对照：放宽到 60 分钟 → 焦点不再是 ≤5 分钟首动作：" + short(r["focus"]))
r = d.direct(profile("resident", 0.7, 5, 9),
             {"R01": [x for x in table()["R01"] if x["kind"] == "resident_intent" and x["effort"] == "10–20 分钟"]}, 10, REGIONS)
check(r["focus"] and hi(r["focus"]) > 5 and any("fallback:over-budget" in c for c in r["why"]),
      "① 全表都超时 → 退而取最高分并在 why 写明 fallback：" + short(r["focus"]))

# ---------------------------------------------------------------- ② 身份匹配
r = d.direct(profile("creator", 0.6, 60, 9), table(), 10, REGIONS)
check(r["focus"] and r["focus"]["kind"] == "partner", "② creator → 焦点为 partner（搭档推进未了的事）：" + short(r["focus"]))
t2 = {"R02": [table()["R01"][1], table()["R02"][3],
              {"region_id": "R02", "kind": "tool", "need": "低算力维修工具", "who": "20 人今天要去换算力",
               "affects_target": {"power": -0.3, "cost": -0.1}, "urgency": 3, "reference": ""}]}
r = d.direct(profile("creator", 0.6, 60, 9), t2, 10, REGIONS)
check(r["focus"] and r["focus"].get("kind") == "tool" and r["focus"].get("cls") == "creative",
      "② creator → 表里没有 partner 时焦点为创作类（creative() 的 tool 行）：" + short(r["focus"]))
r = d.direct(profile("creator", 0.6, 60, 9), {"R01": table()["R01"]}, 10, REGIONS)
check(r["focus"] and any(c.startswith("creator:hint=") for c in r["focus"]["reasons"]),
      "② creator → 只有居民意图时，带创作线索的那条（写下来/帮他记）优先：" + short(r["focus"]))
r = d.direct(profile("visitor", 0.6, 60, 9), table(), 10, REGIONS)
check(r["focus"] and r["focus"]["kind"] != "partner" and not any(c.startswith("creator:") for c in r["focus"]["reasons"]),
      "② 对照：同一张表给 visitor → 焦点不是 partner：" + short(r["focus"]))
r = d.direct(profile("resident", 0.6, 20, 9), {"R01": table()["R01"], "R02": table()["R02"][:1] + table()["R02"][3:]}, 10, REGIONS)
check(r["focus"] and r["focus"]["kind"] in ("street_need", "resident_intent"),
      "② resident → 焦点落在街区/居民自发：" + short(r["focus"]))

# ---------------------------------------------------------------- ③ 大事有间隔（N=5）
# t3 故意不放街区需要：没有冷却降权时，背约（调解）本身就是这张表的最高分——这条检查对降权是敏感的
t3 = {"R02": [table()["R02"][0], table()["R02"][1], table()["R02"][4], table()["R02"][6]]}
r = d.direct(profile("resident", 0.7, 30, 9), t3, 10, REGIONS)
check(r["focus"] and r["focus"]["kind"] not in BIG_EVENT_KINDS and not r["focus"].get("big")
      and not any("cooldown=" in c for c in r["focus"]["reasons"]),
      "③ 昨天刚有大事 → 今天大事类不成为焦点（表里没有街区需要，全靠降权）：" + short(r["focus"]))
r = d.direct(profile("resident", 0.7, 30, 9), table(), 10, REGIONS)
check(r["focus"] and r["focus"]["kind"] not in BIG_EVENT_KINDS and not r["focus"].get("big"),
      "③ 昨天刚有大事 → 全表（六种机会）下大事类同样不成为焦点：" + short(r["focus"]))
check(any(c.startswith("tension:cooldown=1d<5:") for c in r["why"]) and r["tension"] == "low",
      "③ why 带冷却理由码、张力 low（大事过后喘口气）：" + " | ".join(r["why"]))
r = d.direct(profile("resident", 0.7, 30, 10), t3, 10, REGIONS)
check(r["focus"] and r["focus"].get("big") and r["tension"] == "high" and any("fresh-today" in c for c in r["focus"]["reasons"]),
      "③ 对照：大事今天刚发生（距上次 0 天＝新闻）→ 可当焦点，张力 high：" + short(r["focus"]))
r = d.direct(profile("resident", 0.7, 30, 4), t3, 10, REGIONS)
check(r["focus"] and r["focus"].get("big") in ("blackout", "breach"),
      "③ 对照：距上次大事 6 天（≥5）→ 大事类解禁，可被提权成焦点：" + short(r["focus"]))
r = d.direct(profile("resident", 0.7, 30, 9), {"R02": [table()["R02"][0]]}, 10, REGIONS)
check(r["focus"] and r["focus"]["kind"] == "blackout_help" and any("cooldown=1d" in c for c in r["focus"]["reasons"]),
      "③ 降权不是硬禁：表里只剩冷却中的大事时仍给焦点，理由码写明冷却：" + short(r["focus"]))
# 区状态跌档 = 大事（只有调用方给了 prev_state 才判得出）
reg_drop = dict(REGIONS)
reg_drop["R02"] = {"positivity": 38, "state": "dispersing", "prev_state": "waiting"}
r = d.direct(profile("resident", 0.7, 30, 9), table(), 10, reg_drop)
check(r["focus"] and r["focus"]["kind"] == "street_need" and r["focus"].get("big") == "region_drop" and r["tension"] == "high"
      and any(c.startswith("tension:region_drop=R02:waiting→dispersing") for c in r["why"]),
      "③ 区状态跌档（waiting→dispersing）算大事：当日新闻，可当焦点：" + short(r["focus"]))
r = d.direct(profile("resident", 0.7, 30, 9), table(), 10,
             {"regions": [{"id": k, "positivity": 38 if k == "R02" else v[0], "state": "dispersing" if k == "R02" else v[1],
                           **({"prev_state": "waiting"} if k == "R02" else {})} for k, v in REGIONS.items()]})
check(r["focus"] and r["focus"].get("big") == "region_drop" and r["focus"].get("region_id") == "R02",
      "③ 九区状态给 state.json 形态（{'regions': […]}）也认得跌档：" + short(r["focus"]))
reg_same = dict(REGIONS)
reg_same["R02"] = {"positivity": 68, "state": "repairing", "prev_state": "repairing"}
r = d.direct(profile("resident", 0.7, 30, 9), table(), 10, reg_same)
check(not any("region_drop" in c for c in r["why"]), "③ 没跌档（prev=当前档）→ 不误报")

# ---------------------------------------------------------------- ④ 死水有提权（连续 3 天无大事）
r = d.direct(profile("visitor", 0.9, 20, 7), table(), 10, REGIONS)
check(r["focus"] and r["focus"]["kind"] in d.WORLD_NEED_KINDS and r["tension"] == "mid"
      and any("boost=street_need@" in c for c in r["why"]) and any(c.startswith("boost:") for c in r["focus"]["reasons"]),
      "④ 连续 3 天无大事 → 世界需要类被提权成焦点，张力 mid：" + short(r["focus"]))
r = d.direct(profile("visitor", 0.9, 20, 9), table(), 10, REGIONS)
check(r["focus"] and r["focus"]["kind"] == "return_visit" and not any("→boost=" in c for c in r["why"]),
      "④ 对照：昨天有大事 → 不提权，焦点回到回访：" + short(r["focus"]))
r = d.direct(profile("visitor", 0.9, 20, None), table(), 3, REGIONS)
check(r["focus"] and r["focus"]["kind"] in d.WORLD_NEED_KINDS and r["tension"] == "mid",
      "④ 从未有大事（None）且已到第 3 天 → 同样提权：" + short(r["focus"]))
r = d.direct(profile("visitor", 0.9, 20, None), table(), 2, REGIONS)
check(r["focus"] and r["focus"]["kind"] == "return_visit", "④ 对照：新世界第 2 天（静默不足 3 天）→ 不提权：" + short(r["focus"]))
r = d.direct(profile("visitor", 0.1, 5, 7), table(), 10, REGIONS)
check(r["focus"] and hi(r["focus"]) <= 5 and any("boost:none-eligible" in c for c in r["why"]),
      "④ 时间是硬的：世界需要类都超时 → 提权落空，焦点仍 ≤5 分钟：" + short(r["focus"]))
r = d.direct(profile("resident", 0.7, 30, 7), table(), 10, REGIONS)
check(r["focus"] and r["focus"]["kind"] == "street_need" and not r["focus"].get("big"),
      "④ 冷却未满 5 天时，提权避开大事类，落到街区需要：" + short(r["focus"]))

# ---------------------------------------------------------------- ⑤ 确定性、纯函数
p, t, day = profile("resident", 0.4, 25, 6), table(), 12
a = d.direct(p, t, day, REGIONS)
b = d.direct(p, t, day, REGIONS)
check(dump(a) == dump(b), "⑤ 同输入两次，输出逐字节一致")
snap = dump([p, t, day, sorted(REGIONS.items())])
shuffled = {k: list(reversed(t[k])) for k in reversed(list(t))}
c = d.direct(p, shuffled, day, dict(reversed(list(REGIONS.items()))))
check(dump(a) == dump(c), "⑤ 区顺序 / 区内顺序打乱 → 输出不变（并列按内容定序，不看输入顺序）")
check(dump([p, t, day, sorted(REGIONS.items())]) == snap, "⑤ 纯函数：入参（画像 / 机会表 / 九区状态）一个字没动")
a["focus"]["what"] = "被改了"
a["side"].clear()
a["why"].append("被改了")
check(t["R01"][0]["what"] != "被改了" and len(t["R02"]) == 7 and t["R01"][0]["why"] == ["memory:kept(player)"],
      "⑤ 输出是深拷贝：改输出不动输入")
code = ("import importlib.util,json,sys;"
        "s=importlib.util.spec_from_file_location('d',sys.argv[1]);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);"
        "t={'R01':[{'kind':'return_visit','region_id':'R01','called':'甲','person_id':'P1','what':'回去看看','why':['memory:kept(player)'],'effort':'5 分钟'},"
        "{'kind':'resident_intent','region_id':'R01','called':'乙','person_id':'P2','what':'换算力','why':['goal:progress=0'],'effort':'10–20 分钟'}],"
        "'R02':[{'kind':'street_need','region_id':'R02','what':'需要人手','why':['street:R02=68/repairing'],'effort':'5–10 分钟'}]};"
        "print(json.dumps(m.direct({'familiarity':0.4,'identity':'resident','minutes':15,'last_big_event_day':11},t,12,{'R01':(60,'repairing'),'R02':(68,'repairing')}),ensure_ascii=False,sort_keys=True))")
outs = []
for seed in ("1", "777"):
    pr = subprocess.run([sys.executable, "-B", "-c", code, os.path.join(MOD, "src", "director.py")],
                        capture_output=True, text=True, encoding="utf-8", errors="replace",
                        env=dict(os.environ, PYTHONHASHSEED=seed))
    outs.append(pr.stdout.strip())
check(len(outs) == 2 and outs[0] and outs[0] == outs[1], "⑤ 跨进程（PYTHONHASHSEED 1 / 777）输出一致")

# ---------------------------------------------------------------- ⑥ 一个焦点、旁边 ≤5、不刷屏
big_table = {}
for i in range(1, 10):
    rid = "R0%d" % i
    big_table[rid] = [opp("resident_intent", "居民%d%d 今天要去换一点算力，顺路可以一起。" % (i, j), "10–20 分钟",
                          rid, "居民%d%d" % (i, j), "P%d0%d" % (i, j), ["need:算力=0.60;goal:progress=0"]) for j in range(1, 4)]
    big_table[rid].append(opp("street_need", "%s 正在repairing：需要人手把日常维持下去。" % rid, "5–10 分钟", rid,
                              why=["street:%s=60/repairing" % rid]))
r = d.direct(profile("resident", 0.8, 60, 9), big_table, 10, REGIONS)
check(isinstance(r["focus"], dict) and len(r["side"]) == d.SIDE_MAX == 5,
      "⑥ 36 条候选（只有两种机会）→ 恰好 1 个焦点 + 旁边 5 条：先每类 ≤2 保多样，不够再按分数补齐（side=%d）" % len(r["side"]))
check(max(sum(1 for x in [r["focus"]] + r["side"][:3] if x["kind"] == k) for k in {x["kind"] for x in r["side"]}) <= d.SIDE_KIND_CAP,
      "⑥ 旁边列表前三条里同一种类 ≤%d 条（含焦点那类）——多样优先" % d.SIDE_KIND_CAP)
check(set(r.keys()) == {"focus", "side", "tension", "why"} and r["tension"] in ("low", "mid", "high"),
      "⑥ 输出固定四键 {focus, side, tension, why}，tension ∈ low/mid/high")
check(all(x is not r["focus"] and x["what"] != r["focus"]["what"] for x in r["side"]),
      "⑥ 焦点不在旁边列表里")
check(len({(x["kind"], x["called"], x["what"]) for x in r["side"]}) == len(r["side"]),
      "⑥ 旁边无重复条目（同文同人的只留一条）")
r = d.direct(profile("resident", 0.8, 60, 9), big_table, 10, REGIONS)
check(max(sum(1 for x in [r["focus"]] + r["side"] if x["kind"] == k) for k in {x["kind"] for x in r["side"]}) >= 2
      and len({x["kind"] for x in r["side"]}) == 2, "⑥ 只有两种机会时，补齐后旁边列表仍两种都有（不剩空位）")
check(all(isinstance(x.get("score"), (int, float)) and isinstance(x.get("reasons"), list) for x in [r["focus"]] + r["side"]),
      "⑥ 每条输出带 score 与 reasons（能解释为什么是它）")
dup = {"R01": [opp("resident_intent", "阿守 要把要紧的事写下来，你可以帮他记。", "10–20 分钟", "R01", "阿守", "P0101",
                   ["span:记不住"]) for _ in range(8)]}
r = d.direct(profile("resident", 0.5, 20, 9), dup, 10, REGIONS)
check(r["focus"] and len(r["side"]) == 0, "⑥ 八条一模一样的机会 → 只突出一条，旁边不重复刷（side=%d）" % len(r["side"]))
r = d.direct(profile(), {}, 1, REGIONS)
check(r["focus"] is None and r["side"] == [] and r["tension"] == "low" and set(r.keys()) == {"focus", "side", "tension", "why"}
      and r["why"][0] == "focus=none:empty-table", "⑥ 空表 → focus=None、side=[]、不崩、why 说明空表")
r = d.direct(profile(last=7), {}, 10, REGIONS)
check(r["focus"] is None and r["tension"] == "mid" and r["why"][1] == "tension=mid:quiet=3d",
      "⑥ 空表但已静默 3 天 → 张力仍按曲线记 mid（世界在等人）")
r = d.direct(profile(), None, 10, REGIONS)
check(r["focus"] is None, "⑥ 机会表为 None → 同空表，不崩")

# ---------------------------------------------------------------- 解析与纠偏
for text, exp in [("5 分钟", (5, 5)), ("5–10 分钟", (5, 10)), ("20–40 分钟", (20, 40)), ("约 1 分钟", (1, 1)),
                  ("1 小时", (60, 60)), (7, (7, 7)), ((15, 30), (15, 30)), ("", (None, None)), (None, (None, None)),
                  (True, (None, None)), ("看心情", (None, None))]:
    got = d.effort_range({"effort": text})
    check(got == exp, "解析 effort %r → %s" % (text, exp))
r = d.direct({"familiarity": 1.4, "identity": "wizard", "minutes": 3, "last_big_event_day": "8"}, {"R01": table()["R01"]}, 10, REGIONS)
check(any("familiarity=1.4→clamp" in c for c in r["why"]) and any("identity=wizard→visitor" in c for c in r["why"])
      and any("minutes=3→clamp[5,60]" in c for c in r["why"])
      and r["focus"] and r["focus"]["effort"] == "5 分钟" and r["why"][0] == "focus=return_visit@R01:eligible",
      "画像越界/未知身份 → 纠偏并在 why 说明（分钟夹到 5，所以 5 分钟那条算合时间），不崩：" + " | ".join(
          c for c in r["why"] if c.startswith("profile:")))

# ---------------------------------------------------------------- 真实九区表冒烟（三种画像各一个焦点样例）
try:
    op = load("opportunities", os.path.join("modules", "m-p1-resident", "src", "cognition", "opportunities.py"))
    core = op.core
    people = {x["id"]: x for x in core.first_list(core.load(core.PEOPLE, [])) if isinstance(x, dict)}
    memories, bonds = core.first_list(core.load(core.MEMORY)), core.first_list(core.load(core.BONDS))
    events = core.load_events()
    today = int(core.load(core.TIME, {"day": 0})["day"])
    regs = core.region_state()
    intents = op.load_intents(today)
    pm = [m for m in memories if isinstance(m, dict) and "外来" in str(m.get("text", ""))]
    real = op.build(today, regs, people, intents, events, pm, bonds, None, memories, core.load(core.PROFILES, None))
    flat = [x for v in real.values() for x in v]
    print("\n真实九区表：第 %d 天 · %d 区 · %d 条机会" % (today, len(real), len(flat)))
    samples = {}
    for ident, fam, mins, last in (("visitor", 0.1, 5, None), ("resident", 0.6, 20, today - 3), ("creator", 0.3, 40, today - 1)):
        rr = d.direct(profile(ident, fam, mins, last), real, today, regs)
        f = rr["focus"]
        mine = f is not None and any(x is f or (x.get("what") == f.get("what") and x.get("person_id") == f.get("person_id")
                                                   and x.get("kind") == f.get("kind")) for x in flat)
        fits = f is not None and (hi(f) is None or hi(f) <= mins)
        if any(hi(x) is not None and hi(x) <= mins for x in flat):
            check(mine and fits, "真实表 · %s %.0f 分钟 → 焦点来自表里且合时间：%s" % (ident, mins, short(f)))
        else:
            check(mine, "真实表 · %s（表里没有 ≤%g 分钟的机会，允许退而取之）：%s" % (ident, mins, short(f)))
        samples[ident] = rr
    check(dump(samples["visitor"]) == dump(d.direct(profile("visitor", 0.1, 5, None), real, today, regs)),
          "真实表 · 同输入再跑一次逐字节一致")
    for ident, rr in samples.items():
        print("   样例 %-8s 张力 %-4s 焦点 %s" % (ident, rr["tension"], short(rr["focus"])))
except Exception as e:  # noqa: BLE001
    check(False, "真实九区表冒烟异常：%s: %s" % (type(e).__name__, e))

print("\n结果：" + ("全部通过" if ok else "有失败"))
sys.exit(0 if ok else 1)

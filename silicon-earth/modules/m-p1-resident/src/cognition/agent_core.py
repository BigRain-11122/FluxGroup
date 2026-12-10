# -*- coding: utf-8 -*-
"""
agent_core · 居民认知核心 v1.3：状态化驱力 + 势力剖面 + 硬约束 + 效用评估 + 关系/群体项（确定性、可解释、无全知、不依赖算力）

架构=modules/m-p1-resident/subsidiaries/cph4/docs/AGENT-ARCHITECTURE-v1.md；剖面=spec/faction-profiles.json；关系与群体=src/cognition/social.py。
智能来自结构：近 7 天本区事件 × 势力显著性 → 驱力强度（缺口/被满足）→ 效用 → 决策 → 理由码。
只用"我的记忆/我的关系/本区公开事件/区状态/公共日"；纯函数无随机。

S2 关系与群体（只进效用层，硬约束顺序不变）：
  help_neighbor × (1 + trust) × (1 + 0.3×max(0, 公开名声)) × (1 + 0.3×同区同势力互助比例)
        trust=关系资本（帮出−背约出+被帮×0.5）/关系条数，钳 −1..1                         → 理由码 trust:
        公开名声=近 30 天公开事件流里本人作为主事人（actors[0]）的 help/teach − breach×2，
        除以 (1+事件数) 钳 −1..1（social.public_reputation，只读公开事件、不读任何人的记忆）  → 理由码 fame:
        同区同势力互助比例=同区同势力今天去 help_neighbor 的人占比（不含本人，外区/外势力不计）→ 理由码 group_help:
  attend_street = street_base + 0.15×归属×势力街区权重×(1 + 群体倾向[attend_street])
        群体倾向=同区同势力居民今天的意图分布（不含本人）                                 → 理由码 group:
        street_base=街区基础项（剖面可按势力覆盖，缺省 0.12）：本区在修/在等/在散/停滞时，
        不看同伴也会去搭把手的底数——保证第一遍就有人去，群体项才有东西可放大          → 理由码 street_base=
"今天的意图"是循环量（我的意图取决于同伴的意图）：intents 命令跑两遍——第一遍只按个人条件出意图，
第二遍拿第一遍的分布当群体倾向。第一遍是锚，群体项只做一次性校正，不跨天累积。

用法：
  python modules/m-p1-resident/src/cognition/agent_core.py next P0101 [--day N]
  python modules/m-p1-resident/src/cognition/agent_core.py evaluate --sample 1000 [--json 路径]
"""
import collections
import importlib.util
import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))


def _sibling(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


memory_sys = _sibling("memory_sys")
social = _sibling("social")
MOD = os.path.abspath(os.path.join(HERE, "..", ".."))
SE = os.path.abspath(os.path.join(MOD, "..", ".."))
PEOPLE = os.path.join(MOD, "data", "people.json")
MEMORY = os.path.join(MOD, "data", "memory.json")
BONDS = os.path.join(MOD, "data", "bonds.json")
PROFILES = os.path.join(MOD, "spec", "faction-profiles.json")
TIME = os.path.join(SE, "modules", "m-w2-clock", "data", "time.json")
STATE = os.path.join(SE, "modules", "m-w3-settle", "data", "state.json")
EVENTS = os.path.join(SE, "modules", "m-w2-clock", "data", "events.jsonl")
INTENTS_DIR = os.path.join(MOD, "data", "behavior")

W_NEEDS, W_SCARCITY, W_GOAL, W_RECIPROCITY, W_STREET = 0.35, 0.20, 0.35, 0.15, 0.15
W_FAME = 0.3                 # 公开名声对 help_neighbor 的乘数强度：名声 1 → ×1.3；负名声不乘（只抬高，不再罚一次）
W_GROUP_HELP = 0.3           # FAC-06：同区同势力互助比例对 help_neighbor 的乘数强度：全员互助 → ×1.3；外区/外势力不进比例
STREET_BASE_DEFAULT = 0.12   # 剖面里没写 street_base 时的缺省（faction-profiles.json 的 default / 各势力可覆盖）
RECENT_DAYS = 7
ENERGY_REGION = "R04"
STREET_BAD = {"repairing", "waiting", "dispersing", "stalled"}
ALIGN = {"核心": 1.0, "依附": 0.6, "底层": 0.4, "烂地": 0.8}
ORDER = ["find_unrecognized", "vague_loss", "write_down", "repay", "recharge", "seek_company", "unfinished", "help_neighbor", "attend_street"]


def load(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def first_list(obj):
    if isinstance(obj, list):
        return obj
    for v in (obj or {}).values():
        if isinstance(v, list):
            return v
    return []


def load_events():
    out = []
    if os.path.exists(EVENTS):
        with open(EVENTS, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        e = json.loads(line)
                        if isinstance(e, dict) and "region_id" in e:
                            out.append(e)
                    except Exception:
                        pass
    return out


def profile_for(person, profiles):
    return profiles["profiles"].get(person.get("power"), profiles["default"])


def street_base(prof, profiles):
    """街区基础项：本区需要人手时，本人不看同伴也会去搭把手的底数。
    取 faction-profiles.json 的 profiles.<势力>.street_base，没写则取 default.street_base，再没有按 0.12。"""
    default = profiles.get("default") if isinstance(profiles, dict) else None
    return float(prof.get("street_base", (default or {}).get("street_base", STREET_BASE_DEFAULT)))


def drives(person, recent_events, profiles):
    """状态化驱力：静态需求=慢性缺口(chronic) + 近 7 天本区事件 × 势力显著性。返回 {需求: 强度 0–1} 与来源。"""
    rules = profiles.get("drive_rules", {})
    chronic = float(profiles.get("chronic_need_intensity", 0.6))
    prof = profile_for(person, profiles)
    sal = prof.get("salience", {})
    d = {k: 0.0 for k in ("算力", "温度", "带宽", "陪伴")}
    src = {k: [] for k in d}
    for n in person.get("needs") or []:
        if n in d:
            d[n] = chronic
            src[n].append("chronic")
    for e in recent_events:
        for need, delta in rules.get(e.get("type"), {}).items():
            if need in d:
                v = delta * sal.get(e.get("type"), 1.0)
                d[need] += v
                src[need].append("%s%+.2f@%s" % (e.get("type"), v, e.get("day")))
    for k in d:
        d[k] = max(0.0, min(1.0, d[k]))
        src[k] = src[k][-3:]
    return d, src


def region_state():
    return {x["id"]: (x.get("positivity"), x.get("state")) for x in load(STATE, {"regions": []})["regions"]}


def load_intents(day):
    """当日意图清单 behavior/agent-<day>.json → [{person_id, code, ...}]；没有则空（单看一个人时群体倾向按无影响算）。"""
    d = load(os.path.join(INTENTS_DIR, "agent-%d.json" % day), {})
    return [x for x in first_list(d) if isinstance(x, dict) and "person_id" in x and "code" in x]


def decide(person, my_memories, my_bonds, day, regions, recent_events=None, profiles=None, people=None, intents=None, events=None):
    """纯函数。recent_events=本人所在区近 7 天的公开事件（调用方按区过滤，函数内再按 day 过滤）。
    people/intents（S2，可选）：户籍 {id: 居民}（或 social.Group 索引）+ 今天的意图清单 → 同区同势力的群体倾向；缺省=无群体影响。
    events（S2 收口，可选）：公开事件流 → 本人的公开名声（social.public_reputation，函数内切近 30 天）；缺省=无名声加成。"""
    pid = person.get("id")
    reasons = []
    # 记忆先按本人跨度过滤（memory_sys.visible_memories）：跨度之外的记忆"看不见、没删"，不再驱动决策。
    my_memories, hidden = memory_sys.visible_memories(person, my_memories, day)
    if hidden:
        reasons.append("forgotten:%d" % hidden)
    for m in my_memories:
        if m.get("person_id") == pid and m.get("kind") == "lost" and m.get("unrecognized"):
            return {"action": "find_unrecognized", "scores": {}, "reasons": ["memory:lost+unrecognized"], "drives": {}}
    for m in my_memories:
        if m.get("person_id") == pid and m.get("kind") == "lost":
            return {"action": "vague_loss", "scores": {}, "reasons": ["memory:lost"], "drives": {}}
    if person.get("memory_span") == "记不住":
        return {"action": "write_down", "scores": {}, "reasons": ["span:记不住"], "drives": {}}
    if [b for b in my_bonds if b.get("b") == pid and day - int(b.get("last_day", 0)) <= 30]:
        return {"action": "repay", "scores": {}, "reasons": ["debt:helped_within_30d"], "drives": {}}
    # 玩家帮过他（D10：事件 by=player → kept「有个外来的人帮过我」）→ 近 30 天内他想去还这份人情（可玩切片 D21③）
    player_debts = [m for m in my_memories if m.get("kind") == "kept" and "外来" in str(m.get("text", "")) and day - memory_sys.memory_day(m, day) <= 30]
    if player_debts:
        return {"action": "repay", "scores": {}, "reasons": ["debt:player:%s" % player_debts[0].get("event_id", "?")], "drives": {}}

    profiles = profiles or load(PROFILES, {"profiles": {}, "default": {}})
    recent = [e for e in (recent_events or []) if day - int(e.get("day", 0)) <= RECENT_DAYS]
    d, src = drives(person, recent, profiles)
    prof = profile_for(person, profiles)
    w = prof.get("weights", {})
    scores = {a: 0.0 for a in ORDER}
    energy_pos, energy_band = regions.get(ENERGY_REGION, (None, None))
    scarcity = 1.0 if energy_band in STREET_BAD else 0.0
    res_need = max(d["算力"], d["温度"], d["带宽"])
    if res_need > 0:
        scores["recharge"] += W_NEEDS * res_need * w.get("needs", 1.0)
        reasons.append("need:%s=%.2f" % ("/".join(k for k in ("算力", "温度", "带宽") if d[k] > 0), res_need))
        if scarcity:
            scores["recharge"] += W_SCARCITY * res_need * sal_scaled(prof, "blackout")
            reasons.append("scarcity:%s=%s/%s" % (ENERGY_REGION, energy_pos, energy_band))
    if d["陪伴"] > 0:
        scores["seek_company"] += W_NEEDS * d["陪伴"] * w.get("needs", 1.0)
        reasons.append("need:陪伴=%.2f" % d["陪伴"])
    progress = int(person.get("unfinished_progress", 0))
    scores["unfinished"] += W_GOAL * (1 + 0.1 * progress) * w.get("goal", 1.0)
    reasons.append("goal:progress=%d" % progress)
    # S2 群体倾向：同区同势力今天的意图分布（不含本人）；一次算出，供 help_neighbor 与 attend_street 共用
    group = social.group_bias(person, people, intents, day) if people is not None else {}
    helped_count = sum(int(b.get("helped", 0)) for b in my_bonds if b.get("b") == pid)
    # S2 关系项：关系资本越高越愿意还这一把（乘数 1+trust ∈ 0..2）；trust 只用本人的关系算，不看别人的
    t = social.trust(my_bonds, pid)
    # 公开名声（S2 收口）：只读公开事件流里本人作为主事人的事迹，不读任何人的记忆；只抬高不惩罚（负名声不乘）
    fame = social.public_reputation(pid, events, day)
    # FAC-06 群体互助项：同区同势力今天去 help_neighbor 的比例越高，本人还人情的效用越被放大
    #   （乘数 1+W_GROUP_HELP×比例 ∈ 1..1.3）；只放大已有的 reciprocity 效用，没有受助史不无中生有；
    #   外区/外势力的互助意图不进 group（social.group_bias 按 region+power 分桶），天然不连坐。
    help_bias = float(group.get("help_neighbor", 0.0))
    scores["help_neighbor"] += (W_RECIPROCITY * min(1.0, helped_count / 3.0) * w.get("reciprocity", 1.0) * (1.0 + t)
                                * (1.0 + W_FAME * max(0.0, fame)) * (1.0 + W_GROUP_HELP * help_bias))
    if helped_count:
        reasons.append("reciprocity:helped_in=%d" % helped_count)
        reasons.append("trust:%+.2f" % t)
        if fame > 0:
            reasons.append("fame:%+.2f" % fame)
        if help_bias > 0:
            reasons.append("group_help:%.2f" % help_bias)
    rid = person.get("region_id")
    pos, band = regions.get(rid, (None, None))
    # S2 群体项：同区同势力的人今天去照料街区的比例越高，本人越可能跟着去（乘数 1+比例 ∈ 1..2）；只放大，不无中生有
    bias = float(group.get("attend_street", 0.0))
    if band in STREET_BAD:
        # 街区基础项（不看同伴也会去的底数）+ 群体项：基础项保证第一遍（无群体信息）就有人去，第二遍的群体分布才有东西可放大
        base = street_base(prof, profiles)
        scores["attend_street"] += base + W_STREET * ALIGN.get(person.get("alignment"), 0.5) * w.get("street", 1.0) * (1.0 + bias)
        reasons.append("street:%s=%s" % (rid, band))
        reasons.append("street_base=%.2f" % base)
        if group:
            reasons.append("group:attend_street=%.2f" % bias)
    for k in src:
        if src[k] and src[k] != ["chronic"]:
            reasons.append("events:%s<-%s" % (k, ",".join(src[k])))
    best = max(ORDER, key=lambda a: (scores[a], -ORDER.index(a)))
    return {"action": best, "scores": {a: round(v, 3) for a, v in scores.items() if v}, "reasons": reasons,
            "drives": {k: round(v, 2) for k, v in d.items()}}


def sal_scaled(prof, key):
    return min(1.5, prof.get("salience", {}).get(key, 1.0))


def context(person, memories, bonds, events, day):
    pid = person.get("id")
    rid = person.get("region_id")
    return ([m for m in memories if isinstance(m, dict) and m.get("person_id") == pid],
            [b for b in bonds if isinstance(b, dict) and pid in (b.get("a"), b.get("b"))],
            [e for e in events if e.get("region_id") == rid and day - int(e.get("day", 0)) <= RECENT_DAYS])


def entropy(counter):
    tot = sum(counter.values())
    return -sum((c / tot) * math.log2(c / tot) for c in counter.values()) if tot else 0.0


def evaluate(people, memories, bonds, events, day, regions, profiles, sample, regions_alt=None, groups=True):
    """抽样评测。groups=True（缺省）时按 intents 命令同款两遍法接入群体项（第一遍的个人意图是锚），
    多给一个 group_shift_rate=因群体项改变动作的人占比；群体分布按抽样人群估计。
    events=公开事件流，同时供驱力（本区近 7 天）与公开名声（近 30 天）使用。"""
    dist = collections.Counter()
    by_faction = collections.defaultdict(collections.Counter)
    changed = mem_used = goal = shifted = 0
    rows, base = [], {}
    for pid in sorted(people)[:sample]:
        p = people[pid]
        m, b, ev = context(p, memories, bonds, events, day)
        rows.append((p, m, b, ev))
        base[pid] = decide(p, m, b, day, regions, ev, profiles, events=events)["action"]
    group = social.Group(people, [{"person_id": pid, "code": c, "day": day} for pid, c in base.items()], day) if groups else None
    for p, m, b, ev in rows:
        r = decide(p, m, b, day, regions, ev, profiles, people=group, events=events)
        dist[r["action"]] += 1
        by_faction[p.get("power") or "?"][r["action"]] += 1
        mem_used += any(x.startswith("memory:") or x.startswith("debt:") for x in r["reasons"])
        goal += r["action"] == "unfinished"
        shifted += r["action"] != base[p["id"]]
        if regions_alt is not None:
            changed += decide(p, m, b, day, regions_alt, ev, profiles, people=group, events=events)["action"] != r["action"]
    tot = sum(dist.values())
    return {"day": day, "sample": tot, "distribution": dict(dist.most_common()), "entropy_bits": round(entropy(dist), 3),
            "memory_driven_rate": round(mem_used / tot, 4), "goal_rate": round(goal / tot, 4),
            "by_faction": {f: dict(c.most_common()) for f, c in sorted(by_faction.items())},
            "adaptation_rate_vs_energy_rich": round(changed / tot, 4) if regions_alt is not None else None,
            "group_shift_rate": round(shifted / tot, 4) if group is not None else None}


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    people = {p["id"]: p for p in first_list(load(PEOPLE, [])) if isinstance(p, dict)}
    memories, bonds = first_list(load(MEMORY)), first_list(load(BONDS))
    profiles = load(PROFILES, {"profiles": {}, "default": {}})
    events = load_events()
    day = int(argv[argv.index("--day") + 1]) if "--day" in argv else int(load(TIME, {"day": 0})["day"])
    regions = region_state()
    if argv[0] == "intents":
        # 闭环 S1：给全部居民出"今天最该做的一件事"清单（意图层，不是事件）。--out 必填；不写世界数据。
        if "--out" not in argv:
            print("需要 --out <路径>");
            return 2
        out_path = argv[argv.index("--out") + 1]
        TEXT = {"find_unrecognized": "去找那个自己认不出的人，确认有没有认错。", "vague_loss": "去翻自己的记录，看看丢了什么。",
                "write_down": "趁还记得，先把要紧的事写下来。", "repay": "去把欠下的人情还了。",
                "recharge": "去换一点算力/温度/带宽。", "seek_company": "去找人待一会儿。", "unfinished": "回到街区，把那件未了的事往前推一步。",
                "help_neighbor": "去帮一把上次帮过的人。", "attend_street": "去把街上的事做一件。"}
        ev_by_region = collections.defaultdict(list)
        for e in events:
            ev_by_region[e.get("region_id")].append(e)
        mem_by, bond_by = collections.defaultdict(list), collections.defaultdict(list)
        for m in memories:
            if isinstance(m, dict):
                mem_by[m.get("person_id")].append(m)
        for b in bonds:
            if isinstance(b, dict):
                bond_by[b.get("a")].append(b)
                if b.get("b") != b.get("a"):
                    bond_by[b.get("b")].append(b)
        rows = []
        for pid in sorted(people):
            p = people[pid]
            ev = [e for e in ev_by_region.get(p.get("region_id"), []) if day - int(e.get("day", 0)) <= RECENT_DAYS]
            rows.append((pid, p, mem_by.get(pid, []), bond_by.get(pid, []), ev))
        # 两遍：第一遍只按个人条件出意图（锚）；第二遍拿第一遍的分布当群体倾向重算（一次性校正，可复算）
        base = [{"person_id": pid, "code": decide(p, m, b, day, regions, ev, profiles, events=events)["action"], "day": day}
                for pid, p, m, b, ev in rows]
        group = social.Group(people, base, day)
        behaviors = []
        for (pid, p, m, b, ev), _ in zip(rows, base):
            r = decide(p, m, b, day, regions, ev, profiles, people=group, events=events)
            behaviors.append({"day": day, "person_id": pid, "code": r["action"], "text": TEXT.get(r["action"], ""), "reasons": r["reasons"]})
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with open(out_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"day": day, "source": "agent_core v1.3", "behaviors": behaviors}, ensure_ascii=False) + "\n")
        dist = collections.Counter(b["code"] for b in behaviors)
        print("✓ 意图清单 第%s天 %d 人 → %s · %s" % (day, len(behaviors), out_path, dict(dist.most_common())))
        return 0
    if argv[0] == "next":
        p = people.get(argv[1])
        if not p:
            print("无此人 " + argv[1])
            return 1
        m, b, ev = context(p, memories, bonds, events, day)
        today_intents = load_intents(day)
        group = social.Group(people, today_intents, day) if today_intents else None
        r = decide(p, m, b, day, regions, ev, profiles, people=group, events=events)
        print("%s %s · 势力 %s · %s · 跨度 %s · 近7天本区事件 %d 条\n→ %s\n理由 %s\n驱力 %s\n效用 %s" % (
            p["id"], p.get("role"), p.get("power"), p.get("region_id"), p.get("memory_span"), len(ev), r["action"], r["reasons"], r["drives"], r["scores"]))
        print("关系 trust=%+.2f · 被记住 %.4f · 公开名声 %+.2f · 同区同势力群体 %s%s" % (
            social.trust(b, p["id"]), social.reputation(memories, p["id"], events), social.public_reputation(p["id"], events, day),
            group.bias(p) if group else {}, "" if today_intents else "（当日意图清单 behavior/agent-%d.json 不在，按无群体影响算）" % day))
        return 0
    if argv[0] == "evaluate":
        n = int(argv[argv.index("--sample") + 1]) if "--sample" in argv else 300
        alt = dict(regions)
        alt[ENERGY_REGION] = (90, "growing")
        out = evaluate(people, memories, bonds, events, day, regions, profiles, n, alt)
        text = json.dumps(out, ensure_ascii=False)
        if "--json" in argv:
            with open(argv[argv.index("--json") + 1], "w", encoding="utf-8") as f:
                f.write(text + "\n")
        print(text)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

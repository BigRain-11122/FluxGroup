# -*- coding: utf-8 -*-
"""
opportunities · 玩家机会生成器 v1（单人可持续性的地基，D19）

原则：内容从模拟里长出来。每条"机会"都指向一位真实居民/一件真实事件，带理由码与后果预览；
玩家按与不做，世界照常走。零剧本、零模型、确定性（同一天同一份）。

四层来源：
  A 居民自发  —— 本区居民今天的意图（还人情/帮邻居/照料街区/推进未了的事/去找认不出的人）
  B 世界需要  —— 区在修/在等/在散 → 需要人手；近 7 天断电 → 有人要备份记忆；背约 → 需要中间人
  C 关系回访  —— 记得玩家的人（"有个外来的人帮过我"）→ 回访邀请
  D 长线搭档  —— 未了的事有进度的人 → 缺一个搭档

用法：
  python modules/m-p1-resident/src/cognition/opportunities.py today [--region R01] [--player player]
  python modules/m-p1-resident/src/cognition/opportunities.py evaluate --json <路径>   # 九区不断档机检
"""
import collections
import hashlib
import importlib.util
import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("agent_core", os.path.join(HERE, "agent_core.py"))
core = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(core)

MIN_PER_REGION = 3
KINDS = {"resident_intent", "street_need", "blackout_help", "mediate", "return_visit", "partner"}
PREVIEW = {
    "resident_intent": "他会记得你来过；做了什么会进他的记忆。",
    "street_need": "街区状态会因为你做的事变化（在修→在长）。",
    "blackout_help": "被帮的人多一段 kept 记忆，不会忘掉这次。",
    "mediate": "两个人的关系账会改写；你能查到来龙去脉。",
    "return_visit": "他还记得你上次帮的忙；回访会看到后果。",
    "partner": "他推进的进度会涨；以后他可能主动找你。",
}


def load_intents(day):
    """优先读当日清单；当日尚未产出（推进前后时差）则退回最新一份 ≤day 的清单；都没有则空（由 for_region 现算兜底）。"""
    bdir = os.path.join(core.MOD, "data", "behavior")
    cands = []
    if os.path.isdir(bdir):
        for f in os.listdir(bdir):
            if f.startswith("agent-") and f.endswith(".json"):
                try:
                    d_ = int(f[6:-5])
                except ValueError:
                    continue
                if d_ <= day:
                    cands.append(d_)
    if not cands:
        return {}
    path = os.path.join(bdir, "agent-%d.json" % max(cands))
    try:
        d = json.load(open(path, encoding="utf-8-sig"))
        return {b["person_id"]: b for b in d.get("behaviors", []) if "person_id" in b}
    except Exception:
        return {}


FALLBACK_TEXT = {"recharge": "今天要去换一点算力/温度/带宽，顺路可以一起。", "seek_company": "想找人待一会儿。",
                 "write_down": "要把要紧的事写下来，你可以帮他记。", "unfinished": "要回到街区把那件未了的事往前推一步。",
                 "help_neighbor": "要去帮一把上次帮过的人。", "attend_street": "打算去把街上的事做一件。", "repay": "要去还一个人情。"}
FALLBACK_K = 8  # 意图清单缺失时，每区现算前 K 位居民的决策作基底，保证不断档


def invite(kind, person, text, why, effort="10–20 分钟", where=""):
    return {"id": "opp-" + hashlib.sha1(("%s|%s|%s|%s" % (kind, (person or {}).get("id"), (person or {}).get("region_id") or where, text)).encode("utf-8")).hexdigest()[:10],
            "kind": kind, "person_id": person.get("id") if person else None, "called": (person or {}).get("called"),
            "region_id": (person or {}).get("region_id") or where, "what": text, "why": why, "effort": effort,
            "consequence": PREVIEW[kind]}


def for_region(rid, people_by_region, intents, events, day, regions, player_memories, bonds, memories=None, profiles=None):
    out = []
    rname = regions.get(rid, (None, None))
    pos, band = rname
    members = people_by_region.get(rid, [])
    recent = [e for e in events if e.get("region_id") == rid and day - int(e.get("day", 0)) <= 7]
    # A 居民自发（意图清单缺失时现算：算到本区够 ≥MIN+2 条为止，最多 40 人，兜底不断档）
    computed = 0
    base_count = 0
    for i, p in enumerate(members):
        it = intents.get(p["id"])
        if not it:
            if memories is None or base_count >= MIN_PER_REGION + 2 or computed >= 40:
                continue
            my_m = [m for m in memories if isinstance(m, dict) and m.get("person_id") == p["id"]]
            my_b = [b for b in bonds if isinstance(b, dict) and p["id"] in (b.get("a"), b.get("b"))]
            r = core.decide(p, my_m, my_b, day, regions, recent, profiles)
            computed += 1
            it = {"code": r["action"], "reasons": r["reasons"]}
        c = it["code"]
        if c in ("help_neighbor", "attend_street", "repay", "find_unrecognized", "recharge", "seek_company", "write_down"):
            base_count += 1
            text = {"find_unrecognized": "%s 要去找一个自己认不出的人，确认有没有认错。" % p["called"]}.get(
                c, "%s %s" % (p["called"], FALLBACK_TEXT.get(c, "今天有事要做。")))
            out.append(invite("resident_intent", p, text, it.get("reasons", ["intent:" + c])))
        elif c == "unfinished" and int(p.get("unfinished_progress", 0)) > 0:
            out.append(invite("partner", p, "%s 在推进那件未了的事，缺一个搭档。" % p["called"], ["goal:progress=%d" % int(p.get("unfinished_progress", 0))], effort="20–40 分钟"))
    # B 世界需要
    if band in ("repairing", "waiting", "dispersing", "stalled"):
        out.append(invite("street_need", None, "%s 正在%s：需要人手把日常维持下去。" % (rid, band), ["street:%s=%s/%s" % (rid, pos, band)], effort="5–10 分钟", where=rid))
    if any(e.get("type") == "blackout" for e in recent):
        out.append(invite("blackout_help", None, "%s 近 7 天断过电：有人需要帮忙把记忆备份。" % rid, ["event:blackout≤7d"], effort="5–10 分钟", where=rid))
    if any(e.get("type") == "breach" for e in recent):
        out.append(invite("mediate", None, "%s 近 7 天有一桩背约：双方都需要一个中间人。" % rid, ["event:breach≤7d"], effort="10–20 分钟", where=rid))
    # C 关系回访：记得玩家的人
    for p in members:
        if any(m.get("person_id") == p["id"] for m in player_memories):
            out.append(invite("return_visit", p, "%s 还记得你这个外来的人帮过他，回去看看他现在怎么样。" % p["called"], ["memory:kept(player)"], effort="5 分钟"))
            break
    # 排序：关系回访 > 居民自发 > 断电 > 背约 > 街区
    rank = {"return_visit": 0, "resident_intent": 1, "blackout_help": 2, "mediate": 3, "partner": 1, "street_need": 4}
    # 冷启动保障（元宇宙痛点：前几分钟没事做就流失）：每区至少一条 ≤5 分钟的首动作，从本区想找人陪的居民推导
    if not any(x["effort"].startswith("5") for x in out):
        pick = next((p for p in members if (intents.get(p["id"]) or {}).get("code") == "seek_company"), None) \
            or next((p for p in members if intents.get(p["id"])), None) or (members[0] if members else None)
        if pick is not None:
            it = intents.get(pick["id"]) or {"reasons": ["street:first_minute"]}
            text = ("%s 今天想找人待一会儿——去陪他坐五分钟，听他讲讲这条街。" % pick["called"]) if it.get("code") == "seek_company" \
                else ("去街口看看 %s 今天在忙什么，五分钟就能搭上话。" % pick["called"])
            out.append(invite("resident_intent", pick, text, it.get("reasons", ["street:first_minute"]), effort="5 分钟"))
    out.sort(key=lambda x: (rank[x["kind"]], x["called"] or ""))
    return out


def build(day, regions, people, intents, events, player_memories, bonds, only=None, memories=None, profiles=None):
    by_region = collections.defaultdict(list)
    for p in people.values():
        by_region[p.get("region_id")].append(p)
    out = {}
    for rid in (sorted(by_region) if not only else [only]):
        out[rid] = for_region(rid, by_region, intents, events, day, regions, player_memories, bonds, memories, profiles)
    return out


def creative(day, regions, people, intents, events):
    """创作机会（世界→创作，ROADMAP「小钢炮 UGC 工具对接」第一行）：从居民真实缺口推导"缺什么作品"。
    每条带影响目标（affects 目标值），创作者做出包并被采用后，世界按 affects 结算——UGC 从需求长出来，不是外挂小游戏。"""
    out = []
    by_region = collections.defaultdict(list)
    for p in people.values():
        by_region[p.get("region_id")].append(p)
    scarcity = regions.get("R04", (None, None))[1] in ("repairing", "waiting", "dispersing", "stalled")
    for rid, members in sorted(by_region.items()):
        need_compute = sum(1 for p in members if (intents.get(p["id"]) or {}).get("code") == "recharge")
        recent = [e for e in events if e.get("region_id") == rid and day - int(e.get("day", 0)) <= 7]
        if need_compute >= 20:
            out.append({"region_id": rid, "kind": "tool", "need": "低算力维修工具", "who": "%d 人今天要去换算力" % need_compute,
                        "affects_target": {"power": -0.3, "cost": -0.1}, "urgency": 3 if scarcity else 2,
                        "reference": "ugc-samples/ugc-tool-wrench-001"})
        if any(e.get("type") == "blackout" for e in recent):
            out.append({"region_id": rid, "kind": "prop", "need": "记忆备份器", "who": "近 7 天断过电，有人怕丢记忆",
                        "affects_target": {"cost": -0.05, "power": 0.1}, "urgency": 3, "reference": ""})
        band = regions.get(rid, (None, None))[1]
        if band in ("repairing", "waiting", "dispersing", "stalled"):
            out.append({"region_id": rid, "kind": "sign", "need": "街区营业牌/日程牌", "who": "街区在%s，居民需要知道去哪搭手" % band,
                        "affects_target": {"lead_days": -0.2}, "urgency": 2, "reference": ""})
    out.sort(key=lambda x: (-x["urgency"], x["region_id"]))
    return out


RECEIPTS = os.path.join(core.MOD, "data", "player-receipts.jsonl")


def _receipts_load():
    out = {}
    if os.path.exists(RECEIPTS):
        for l in open(RECEIPTS, encoding="utf-8"):
            if l.strip():
                try:
                    r = json.loads(l)
                    out[r["request_id"]] = r
                except Exception:
                    pass
    return out


def _receipt_save(rec):
    os.makedirs(os.path.dirname(RECEIPTS), exist_ok=True)
    with open(RECEIPTS, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def act_by_id(argv, table, people, day, regions, memories_all=None):
    """首街最小动作入口（T25，基于 T24）：玩家提交 {机会稳定 ID, 请求 ID} → 按选中的机会执行。
    无效/过期机会明确拒绝；同一请求重试返回原回执（幂等，不重复写事件）；回执 JSON 落 data/player-receipts.jsonl。
    rc=0 接受（或重复返回原回执）/ 2 拒绝 / 1 执行后决策未按预期变化。"""
    import time
    if "--request" not in argv:
        print(json.dumps({"status": "rejected", "reason": "missing_request_id"}, ensure_ascii=False))
        return 2
    req = argv[argv.index("--request") + 1]
    oid = argv[argv.index("--opportunity") + 1]
    receipts = _receipts_load()
    if req in receipts:
        rec = dict(receipts[req])
        rec["duplicated"] = True
        print(json.dumps(rec, ensure_ascii=False))
        return 0 if rec.get("status") == "accepted" else 2
    base = {"request_id": req, "opportunity_id": oid, "day": day, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    saw = int(argv[argv.index("--saw-day") + 1]) if "--saw-day" in argv else None
    if saw is not None and saw != day:
        rec = dict(base, status="rejected", reason="expired_opportunity", saw_day=saw)
        _receipt_save(rec)
        print(json.dumps(rec, ensure_ascii=False))
        return 2
    hit = None
    for rid, inv in table.items():
        for x in inv:
            if x.get("id") == oid:
                hit = x
                break
        if hit:
            break
    if hit is None:
        rec = dict(base, status="rejected", reason="invalid_opportunity_id")
    elif not hit.get("person_id"):
        rec = dict(base, status="rejected", reason="opportunity_has_no_resident")
    else:
        pid = hit["person_id"]
        profiles_ = core.load(core.PROFILES, None)
        memories_all = memories_all if memories_all is not None else core.first_list(core.load(core.MEMORY))
        my_m = [m for m in memories_all if isinstance(m, dict) and m.get("person_id") == pid]
        before = core.decide(people[pid], my_m, [], day, regions, [], profiles_)["action"]
        if before in ("find_unrecognized", "vague_loss", "write_down", "repay"):
            rec = dict(base, status="rejected", reason="resident_unavailable", person_id=pid, before=before)
        else:
            ev_path = os.path.join(core.SE, "modules", "m-w2-clock", "data", "events.jsonl")
            n0 = sum(1 for l in open(ev_path, encoding="utf-8") if l.strip()) if os.path.exists(ev_path) else 0
            dry = "--apply" not in argv
            args = [sys.executable, os.path.join(core.SE, "tools", "act.py"), "--act", "help", "--person", pid] + (["--dry-run"] if dry else [])
            r = subprocess.run(args, cwd=core.SE, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if dry:
                rec = dict(base, status="dry-run", person_id=pid, before=before, act_output=(r.stdout or r.stderr).strip()[-200:])
            elif r.returncode != 0:
                rec = dict(base, status="rejected", reason="world_write_failed", person_id=pid, act_output=(r.stdout or r.stderr).strip()[-200:])
            else:
                subprocess.run([sys.executable, os.path.join(core.MOD, "cli.py"), "derive"], cwd=core.SE, capture_output=True)
                memories2 = core.first_list(core.load(core.MEMORY))
                my_m2 = [m for m in memories2 if isinstance(m, dict) and m.get("person_id") == pid]
                after = core.decide(people[pid], my_m2, [], day, regions, [], profiles_)
                lines = [l for l in open(ev_path, encoding="utf-8") if l.strip()]
                new = [json.loads(l) for l in lines[n0:]]
                ev = next((e for e in new if e.get("by") == "player" and e.get("actors") == [pid]), None)
                rec = dict(base, status="accepted", person_id=pid, before=before, after=after["action"], reasons=after["reasons"],
                           event_id=ev["id"] if ev else None)
    _receipt_save(rec)
    print(json.dumps(rec, ensure_ascii=False))
    if rec["status"] == "rejected":
        return 2
    if rec["status"] == "accepted":
        return 0 if rec.get("event_id") and rec.get("after") == "repay" else 1
    return 0


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    people = {p["id"]: p for p in core.first_list(core.load(core.PEOPLE, [])) if isinstance(p, dict)}
    memories, bonds = core.first_list(core.load(core.MEMORY)), core.first_list(core.load(core.BONDS))
    events = core.load_events()
    day = int(argv[argv.index("--day") + 1]) if "--day" in argv else int(core.load(core.TIME, {"day": 0})["day"])
    regions = core.region_state()
    intents = load_intents(day)
    player = argv[argv.index("--player") + 1] if "--player" in argv else "player"
    pm = [m for m in memories if isinstance(m, dict) and (m.get("by") == player or "外来" in str(m.get("text", "")) or "外来" in str(m.get("note", "")))]
    only = argv[argv.index("--region") + 1] if "--region" in argv else None
    table = build(day, regions, people, intents, events, pm, bonds, only, memories, core.load(core.PROFILES, None))
    if argv[0] == "today":
        for rid, inv in table.items():
            print("== %s（%d 条机会）" % (rid, len(inv)))
            for x in inv[:8]:
                print("  [%s] %s ｜为什么 %s ｜后果 %s" % (x["kind"], x["what"], ";".join(x["why"])[:70], x["consequence"]))
        return 0
    if argv[0] == "act":
        if "--opportunity" in argv:
            return act_by_id(argv, table, people, day, regions, memories_all=None)
        # 可玩切片（D21③）：玩家点一个机会 → 真写一条 by=player 的 help 事件（tools/act.py）→ 派生记忆 → 该居民下一步决策改变（欠玩家人情→去还）
        # 默认干跑；--apply 才写世界（act.py 复用引擎的锁与原子写）。
        rid = argv[argv.index("--region") + 1] if "--region" in argv else sorted(table)[0]
        idx = int(argv[argv.index("--index") + 1]) if "--index" in argv else 0
        inv = [x for x in table.get(rid, []) if x["person_id"]]
        if not inv:
            print("✗ 该区没有指向居民的机会")
            return 1
        profiles_ = core.load(core.PROFILES, None)
        memories_all = core.first_list(core.load(core.MEMORY))
        # 挑一个"帮了之后决策真的会变"的居民：跳过正被更高硬约束占住的人（找认不出的人/说不清丢了什么/记不住要先写下来）
        chosen = None
        for j, cand in enumerate(inv):
            pid_ = cand["person_id"]
            my_m_ = [m for m in memories_all if isinstance(m, dict) and m.get("person_id") == pid_]
            act_ = core.decide(people[pid_], my_m_, [], day, regions, [], profiles_)["action"]
            if act_ not in ("find_unrecognized", "vague_loss", "write_down", "repay"):
                chosen = (j, cand, act_)
                break
        if chosen is None:
            print("✗ 该区没有帮了之后决策会变的居民（全被更高优先级占住）")
            return 1
        j, x, before = chosen
        pid = x["person_id"]
        print("机会#%d：" % j)
        print("机会：%s（%s）｜%s" % (x["what"], ";".join(x["why"]), x["consequence"]))
        print("动手前 %s 的决策：%s" % (pid, before))
        args = [sys.executable, os.path.join(core.SE, "tools", "act.py"), "--act", "help", "--person", pid]
        args += [] if "--apply" in argv else ["--dry-run"]
        r = subprocess.run(args, cwd=core.SE, capture_output=True, text=True, encoding="utf-8", errors="replace")
        print((r.stdout or r.stderr).strip()[-300:])
        if "--apply" not in argv:
            print("（干跑：加 --apply 才写世界）")
            return r.returncode
        subprocess.run([sys.executable, os.path.join(core.MOD, "cli.py"), "derive"], cwd=core.SE, capture_output=True)
        memories2 = core.first_list(core.load(core.MEMORY))
        my_m = [m for m in memories2 if isinstance(m, dict) and m.get("person_id") == pid]
        after = core.decide(people[pid], my_m, [], day, regions, [], profiles_)
        print("动手后 %s 的决策：%s ｜理由 %s" % (pid, after["action"], after["reasons"]))
        return 0 if after["action"] == "repay" and any(s.startswith("debt:player") for s in after["reasons"]) else 1
    if argv[0] == "create":
        # 世界→创作：告诉创作者今天缺什么作品（给小钢炮 UGC 工具的需求侧输入）
        rows = creative(day, regions, people, intents, events)
        text = json.dumps({"day": day, "creative_opportunities": rows}, ensure_ascii=False)
        if "--json" in argv:
            with open(argv[argv.index("--json") + 1], "w", encoding="utf-8") as f:
                f.write(text + "\n")
        for r in rows[:12]:
            print("[%s] %s · %s · %s · 影响 %s" % (r["region_id"], r["kind"], r["need"], r["who"], r["affects_target"]))
        print("创作机会 %d 条" % len(rows))
        return 0
    if argv[0] == "evaluate":
        counts = {rid: len(v) for rid, v in table.items()}
        kinds = collections.Counter(x["kind"] for v in table.values() for x in v)
        dead = [rid for rid, n in counts.items() if n < MIN_PER_REGION]
        # 冷启动（痛点：元宇宙前几分钟没事做）：每区至少一条 ≤5 分钟的首动作
        first_ok = all(any(x["effort"].startswith("5") for x in v) for v in table.values())
        out = {"day": day, "intents_loaded": bool(intents), "regions": counts, "kinds": dict(kinds), "dead_regions": dead,
               "total": sum(counts.values()), "min_per_region": MIN_PER_REGION, "first_minute_ok": first_ok,
               "creative_count": len(creative(day, regions, people, intents, events)),
               "pass": not dead and len(kinds) >= 3 and first_ok}
        text = json.dumps(out, ensure_ascii=False)
        if "--json" in argv:
            with open(argv[argv.index("--json") + 1], "w", encoding="utf-8") as f:
                f.write(text + "\n")
        print(text)
        return 0 if out["pass"] else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

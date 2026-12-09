# -*- coding: utf-8 -*-
"""
delegate · 居民代做（B37 第 2 件，2026-12-05）

一句话：**真人离场了，同区的居民替他把今天最该做的那件事做掉**——单子落在玩家的账上，
回执写清是谁代做的。回来能对账（`receipt.receipt`）。

一次代做经过的手：
  1 只认离场：presence 里状态必须 away（在场的人自己会做，不需要代做）
  2 只挑同区：候补 = 玩家所在区的其他居民（people.json 里 region_id 相同、id ≠ 玩家）
  3 谁最该做：对每名候补跑 `agent_core.decide`（与 `agent_core.py next` / `memory_chain._today`
    同一条取数路径），取"今日动作分最高"的那一位；同分按 person_id 升序，保证确定性
  4 替玩家下单：`m-b4-billing` 的 `entry.from_intent`（**唯一入口**，不复制任何结算逻辑）。
     付款人是玩家（钱包按 player_id 扣），决策人是居民（记在回执的 by_resident 里）——
     "代做"是有代价的：钱从你账上出，事由他定
  5 写回执：`modules/m-v3-interact/data/delegations.jsonl` 一行
     {day, player_id, by_resident, order_id|None, reason, settlement}

幂等（两道）：
  · 同一天同一玩家已经代做过（回执里已有 order_id）→ 直接返回原回执（replay=true），不再下单
  · request_id = delegate-<player>-<day>-<动作>，天然幂等：账本按 request_id 认单

不做的事：不改 people.json / bonds.json / memory.json（居民的户籍与记忆不是代做的产物）；
        不写 events.jsonl（订单是账，不是世界事件）；不接真实收款。

用法：
  from delegate import act_for
  rec = act_for("P0101", 5, "S01")          # 成功 → 回执 dict；不该代做 → None + act_for.last_reason
  python modules/m-p1-resident/src/delegate.py --player P0101 --shop S01 --day 5 [--json]
"""
import importlib.util
import json
import os
import re
import sys

__all__ = ["act_for", "DELEGATIONS", "TEXT"]

HERE = os.path.dirname(os.path.abspath(__file__))                 # modules/m-p1-resident/src
MOD = os.path.abspath(os.path.join(HERE, ".."))                   # modules/m-p1-resident
SE = os.path.abspath(os.path.join(MOD, "..", ".."))               # silicon-earth/
COGNITION = os.path.join(MOD, "src", "cognition")
PRESENCE_MOD = os.path.join(SE, "modules", "m-v3-interact", "src", "presence.py")
DELEGATIONS = os.path.join(SE, "modules", "m-v3-interact", "data", "delegations.jsonl")
BILLING = os.path.join(SE, "modules", "m-b4-billing")

# 展示用的动作文案（与 agent_core.py intents 的 TEXT 同句；只决定"以什么由头去买"，不决定结算）
TEXT = {
    "find_unrecognized": "去找那个自己认不出的人，确认有没有认错。",
    "vague_loss": "去翻自己的记录，看看丢了什么。",
    "write_down": "趁还记得，先把要紧的事写下来。",
    "repay": "去把欠下的人情还了。",
    "recharge": "去换一点算力/温度/带宽。",
    "seek_company": "去找人待一会儿。",
    "unfinished": "回到街区，把那件未了的事往前推一步。",
    "help_neighbor": "去帮一把上次帮过的人。",
    "attend_street": "去把街上的事做一件。",
}
RID_SAFE = re.compile(r"[^a-z0-9-]+")

_MODS = {}


# ---------------------------------------------------------------- 按路径加载兄弟模块（不复制规则）
def _mod(name, path):
    key = name + "@" + os.path.abspath(path)
    if key in _MODS:
        return _MODS[key]
    spec = importlib.util.spec_from_file_location(name, os.path.abspath(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _MODS[key] = mod
    return mod


def presence():
    return _mod("presence", PRESENCE_MOD)


def agent_core():
    return _mod("agent_core", os.path.join(COGNITION, "agent_core.py"))


def entry(billing_dir=None):
    return _mod("entry", os.path.join(billing_dir or BILLING, "src", "entry.py"))


# ---------------------------------------------------------------- 取数（只读）
def _rows(payload, key):
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        if isinstance(payload.get(key), list):
            return payload[key]
        for v in payload.values():
            if isinstance(v, list):
                return v
    return []


def _load_world(day):
    """世界侧只读输入（与 memory_chain / agent_core 同一条取数路径）。"""
    core = agent_core()
    people = [p for p in _rows(core.load(core.PEOPLE, {}), "people") if isinstance(p, dict)]
    return {
        "people": people,
        "memory": [m for m in _rows(core.load(core.MEMORY, {}), "memories") if isinstance(m, dict)],
        "bonds": [b for b in _rows(core.load(core.BONDS, {}), "bonds") if isinstance(b, dict)],
        "events": core.load_events(),
        "regions": core.region_state(),
        "profiles": core.load(core.PROFILES, {"profiles": {}, "default": {}}),
        "intents": core.load_intents(day),
    }


def _norm_world(world, day):
    """测试可只给一半；缺的按空世界补（不编数据）。"""
    w = dict(world or {})
    w.setdefault("people", [])
    w.setdefault("memory", [])
    w.setdefault("bonds", [])
    w.setdefault("events", [])
    w.setdefault("regions", {})
    w.setdefault("profiles", {"profiles": {}, "default": {}})
    w.setdefault("intents", [])
    return w


# ---------------------------------------------------------------- 挑人：今天最该做的那一位
def _pick(candidates, world, day):
    """对每名候补跑 decide，取今日动作分最高者（同分按 id 升序）。
    → (person_id, action, 该动作分, 理由码)；没有候补 → (None, None, 0.0, [])。"""
    core = agent_core()
    index = {p.get("id"): p for p in world["people"] if isinstance(p, dict) and p.get("id")}
    group = core.social.Group(index, world["intents"], day) if world["intents"] else None
    best_id, best_action, best_score, best_reasons = None, None, None, []
    for person in sorted((p for p in candidates if isinstance(p, dict) and p.get("id")),
                         key=lambda p: str(p.get("id"))):
        mem, bonds, recent = core.context(person, world["memory"], world["bonds"], world["events"], day)
        r = core.decide(person, mem, bonds, day, world["regions"], recent, world["profiles"],
                        people=group, events=world["events"])
        action = r.get("action")
        try:
            score = float((r.get("scores") or {}).get(action) or 0.0)
        except (TypeError, ValueError):
            score = 0.0
        if best_score is None or score > best_score:
            best_id, best_action, best_score, best_reasons = person["id"], action, score, list(r.get("reasons") or [])
    return best_id, best_action, (best_score if best_score is not None else 0.0), best_reasons


def request_id_for(player_id, day, action):
    """代做的单号：player + day + 动作 → 幂等键（8–48 位小写字母/数字/连字符）。"""
    body = RID_SAFE.sub("-", ("%s-%d-%s" % (player_id, int(day), action or "act")).lower()).strip("-")
    return ("delegate-" + body)[:48].rstrip("-")


# ---------------------------------------------------------------- 回执
def _read_jsonl(path):
    out = []
    if not path or not os.path.exists(path):
        return out
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if isinstance(rec, dict):
                out.append(rec)
    return out


def _append(rec, path=None):
    p = path or DELEGATIONS
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def _prior(player_id, day, path=None):
    """同一天同一玩家已经写过、且真的出了单的那条回执（用来做第二次调用的幂等）。"""
    for rec in reversed(_read_jsonl(path or DELEGATIONS)):
        if rec.get("player_id") == player_id and int(rec.get("day") or 0) == int(day) and rec.get("order_id"):
            return rec
    return None


def _skip(reason):
    act_for.last_reason = reason
    return None


# ---------------------------------------------------------------- 唯一入口
def act_for(player_id, day, shop_id, presence_path=None, delegations_path=None,
            billing_dir=None, people=None, world=None):
    """居民替离场的玩家做今天最该做的那件事。

    返回：回执 dict（含 order_id / settlement）；不该代做 → None，理由见 act_for.last_reason。
    不抛业务异常：玩家在场、没登记、同区没人可代做、没货、没钱——都只是"这次没做"。
    """
    act_for.last_reason = None
    if not isinstance(player_id, str) or not player_id.strip():
        return _skip("player_id 必须是非空字符串：%r" % (player_id,))
    player_id = player_id.strip()
    try:
        day = int(day)
    except (TypeError, ValueError):
        return _skip("day 必须是整数：%r" % (day,))

    pres = presence()
    rec = pres.get(player_id, presence_path)
    if rec is None:
        return _skip("玩家 %s 没有在场登记（presence.json 里查不到），不代做" % player_id)
    if rec.get("status") != "away":
        return _skip("玩家 %s 还在场（present），自己的事自己做，不代做" % player_id)
    last_day = int(rec.get("last_day") or 0)
    if last_day > day:
        return _skip("第 %d 天时玩家 %s 还没离场（最后在线日 %d），不代做" % (day, player_id, last_day))

    prior = _prior(player_id, day, delegations_path)
    if prior:
        return dict(prior, replay=True)

    region = rec.get("region_id")
    pool = _load_world(day) if (people is None or world is None) else None
    people_list = people if people is not None else pool["people"]
    candidates = [p for p in people_list
                  if isinstance(p, dict) and p.get("region_id") == region and p.get("id") != player_id]
    if not candidates:
        return _skip("同区 %s 没有可代做的居民（除玩家外 0 人），不代做" % region)

    world = _norm_world(world if world is not None else pool, day)
    by_resident, action, score, reasons = _pick(candidates, world, day)
    if not by_resident:
        return _skip("同区 %s 的居民都推不出今天该做什么，不代做" % region)

    request_id = request_id_for(player_id, day, action)
    ent = entry(billing_dir)
    # 付款人是玩家、决策人是居民：from_intent 只认"谁付钱"，居民是谁写进回执
    order = ent.from_intent({"id": player_id, "intent": TEXT.get(action, action)},
                            shop_id, day, request_id)
    if order is None:
        reason = ent.from_intent.last_reason or "没有可成交的东西"
        row = {"day": day, "player_id": player_id, "by_resident": by_resident,
               "order_id": None, "reason": reason, "settlement": None,
               "action": action, "region_id": region, "request_id": request_id,
               "decide_score": round(score, 3), "decide_reasons": reasons[:6]}
        _append(row, delegations_path)
        return _skip(reason)

    settle = order.get("settlement") or {}
    row = {"day": day, "player_id": player_id, "by_resident": by_resident,
           "order_id": order.get("id"), "reason": None if settle.get("status") == "fulfilled"
           else (settle.get("reason") or {}).get("message"),
           "settlement": settle, "action": action, "region_id": region,
           "request_id": request_id, "decide_score": round(score, 3), "decide_reasons": reasons[:6]}
    _append(row, delegations_path)
    return row


act_for.last_reason = None


# ---------------------------------------------------------------- 命令行
def _main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    import argparse
    ap = argparse.ArgumentParser(description="居民代做（离场玩家的事有人接手）")
    ap.add_argument("--player", required=True)
    ap.add_argument("--shop", required=True)
    ap.add_argument("--day", type=int, required=True)
    ap.add_argument("--presence", default=None, help="（测试用）presence.json 路径")
    ap.add_argument("--delegations", default=None, help="（测试用）delegations.jsonl 路径")
    ap.add_argument("--billing-dir", default=None, help="（测试用）m-b4-billing 副本目录")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    rec = act_for(a.player, a.day, a.shop, a.presence, a.delegations, a.billing_dir)
    if rec is None:
        print("✗ 没做：%s" % act_for.last_reason)
        return 3
    if a.json:
        print(json.dumps(rec, ensure_ascii=False, indent=1))
        return 0
    s = rec.get("settlement") or {}
    print("第 %d 天 · %s 离场 · 由 %s 代做 → 单 %s（%s · 合计 %s %s）"
          % (rec["day"], rec["player_id"], rec["by_resident"], rec["order_id"],
             s.get("status"), s.get("total"), s.get("currency")))
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))

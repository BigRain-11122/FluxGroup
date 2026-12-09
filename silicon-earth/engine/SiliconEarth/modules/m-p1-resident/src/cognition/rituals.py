# -*- coding: utf-8 -*-
"""rituals · 仪式与节日 v1（B41：关系可庆祝、时代有纪念日）

两件事，都不靠模型、不写盘、同一天同一份：
  节日  —— 世界纪年日（第二协议发布日、开城日）与街区纪念日（真实事件里挑出来的），
           当天与前后 7 天都算"纪念窗"，让错过一天的人还能赶上。
  个人仪式 —— 从户籍里的 unfinished_progress 与 memory_span 推：
           · 进度每满 3 进一档（「把未了的事推进到第 N 档」），只庆祝当前最高档，旧档不重复；
           · 记忆跨度「记不住」的人，每 7 天一次「写下来日」。

优先级：节日 → 里程碑 → 写下来日 → 无。

用法：
  python modules/m-p1-resident/src/cognition/rituals.py --day 685
  python modules/m-p1-resident/src/cognition/rituals.py --day 812 --person P0901
"""
import argparse
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, "..", ".."))
SPEC = os.path.join(MOD, "spec", "rituals.json")
DATA = os.path.join(MOD, "data")

WINDOW = 7          # 节日纪念窗：当天 ±7 天
LEVEL = 3           # 未了的事每满 3 进一档
WRITE_DOWN_EVERY = 7  # 记不住的人每 7 天写一次
FORGETFUL = "记不住"
DEFAULT_PERSON = "P0101"


def _load(path, default):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except Exception:
        return default


def load_festivals(path=SPEC):
    """节日表。读不到就空——宁可不庆祝，也不编一个节日出来。"""
    d = _load(path, {})
    out = []
    for f in (d.get("festivals") or []):
        if isinstance(f, dict) and f.get("id") and isinstance(f.get("day"), int):
            out.append(dict(f))
    return out


def _scope_ok(festival, person):
    scope = (festival.get("scope") or "world").strip()
    if scope.lower() in ("world", "all", ""):
        return True
    return scope == (person or {}).get("region_id")


def todays(festivals, day):
    """今天的节日：day 相等，或落在 ±7 天纪念窗内。按"离今天近"排序，同距按日、按 id。"""
    day = int(day)
    out = []
    for f in festivals or []:
        try:
            fd = int(f.get("day"))
        except (TypeError, ValueError):
            continue
        delta = day - fd        # >0 已过，<0 还没到
        if abs(delta) <= WINDOW:
            item = dict(f)
            item["day"] = fd
            item["delta"] = delta
            item["before"] = delta < 0
            out.append(item)
    out.sort(key=lambda x: (abs(x["delta"]), x["day"], str(x.get("id"))))
    return out


def milestones(person, day):
    """个人仪式清单（纯函数）：每档里程碑一条 + 记不住的人的写下来日一条。

    每满 LEVEL 进一档，同一档在清单里只出现一次；只有当前最高档会被"轮值"（due）。
    写下来日每 7 天一次（day % 7 == 0）。
    """
    person = person or {}
    day = int(day)
    try:
        progress = int(person.get("unfinished_progress") or 0)
    except (TypeError, ValueError):
        progress = 0
    top = progress // LEVEL
    unfinished = person.get("unfinished") or "那件未了的事"
    out = []
    for n in range(1, top + 1):
        due = (n == top) and (day % WRITE_DOWN_EVERY == n % WRITE_DOWN_EVERY)
        out.append({
            "kind": "milestone",
            "tier": n,
            "due": due,
            "title": "把未了的事推进到第 %d 档" % n,
            "why": "「%s」已推进 %d 次，满 %d 次进一档，现在是第 %d 档%s"
                   % (unfinished, progress, LEVEL, n,
                      "；今天正是第 %d 档的轮值日" % n if due else "（旧档不再重复庆祝）"),
        })
    if person.get("memory_span") == FORGETFUL:
        due = day % WRITE_DOWN_EVERY == 0
        out.append({
            "kind": "write_down",
            "tier": None,
            "due": due,
            "title": "写下来日",
            "why": "他记不住（记忆跨度=%s）：每 %d 天写下来一次%s"
                   % (FORGETFUL, WRITE_DOWN_EVERY, "；今天就是写下来日" if due else "，下一个写下来日再提醒"),
        })
    return out


def _latest(memory):
    """本人记忆里最近的一条（同日按 id 定序），只用于补一句理由。"""
    items = [m for m in (memory or []) if isinstance(m, dict) and isinstance(m.get("day"), int)]
    if not items:
        return None
    items.sort(key=lambda m: (m["day"], str(m.get("id"))))
    return items[-1]


def celebrate(person, memory, day, festivals):
    """今天该不该给他一个仪式提示。节日 → 里程碑 → 写下来日 → None。纯函数。

    memory 只用来给理由补一句最近的记忆；不参与判定，缺了也不影响。
    """
    person = person or {}
    day = int(day)
    for f in todays(festivals, day):
        if not _scope_ok(f, person):
            continue
        if f["delta"] == 0:
            when = "今天"
        elif f["delta"] > 0:
            when = "已过 %d 天" % f["delta"]
        else:
            when = "还有 %d 天" % (-f["delta"])
        why = "%s · %s（第 %d 天）" % (when, f.get("note") or f.get("id"), f["day"])
        return {"kind": "festival", "title": f.get("name") or f["id"], "why": why}

    items = milestones(person, day)
    for kind in ("milestone", "write_down"):
        for m in items:
            if m["kind"] == kind and m["due"]:
                why = m["why"]
                last = _latest(memory)
                if kind == "write_down" and last and last.get("text"):
                    why += "（他还留着的最近一条：「%s」）" % last["text"]
                return {"kind": m["kind"], "title": m["title"], "why": why}

    return None


def _person_of(pid, people):
    for p in people:
        if p.get("id") == pid:
            return p
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description="仪式与节日（B41）")
    ap.add_argument("--day", type=int, required=True, help="世界日")
    ap.add_argument("--person", default=DEFAULT_PERSON, help="居民 id（默认 %s）" % DEFAULT_PERSON)
    args = ap.parse_args(argv)

    festivals = load_festivals()
    people = (_load(os.path.join(DATA, "people.json"), {}) or {}).get("people") or []
    memories = (_load(os.path.join(DATA, "memory.json"), {}) or {}).get("memories") or []

    person = _person_of(args.person, people)
    if person is None:
        print("找不到居民：%s" % args.person)
        return 1

    today = todays(festivals, args.day)
    print("第 %d 天 · 世界节日" % args.day)
    if not today:
        print("  （今天没有节日，±%d 天窗内也没有）" % WINDOW)
    for f in today:
        if f["delta"] == 0:
            when = "今天"
        elif f["delta"] > 0:
            when = "已过 %d 天" % f["delta"]
        else:
            when = "还有 %d 天" % (-f["delta"])
        print("  · %s（%s，%s）— %s" % (f.get("name") or f["id"], f.get("scope") or "world", when,
                                       f.get("note") or ""))

    own = [m for m in memories if m.get("person_id") == person["id"]]
    hint = celebrate(person, own, args.day, festivals)
    print("%s · %s（%s · 记忆跨度 %s）" % (person["id"], person.get("called") or "",
                                          person.get("region_id") or "", person.get("memory_span") or "?"))
    if hint:
        print("  仪式：%s（%s）" % (hint["title"], hint["kind"]))
        print("  为什么：%s" % hint["why"])
    else:
        print("  今天没有该给他的仪式提示。")

    items = milestones(person, args.day)
    if items:
        print("  个人仪式清单：")
        for m in items:
            print("    - [%s] %s%s" % (m["kind"], m["title"], "（今天）" if m["due"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())

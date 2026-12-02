# -*- coding: utf-8 -*-
"""m-p1-resident · 居民智能体 v1.0

三件事，全部确定性、可复算、不调模型：
  看   show / list / stats   —— 一个人被记住了多少、缺了哪段、认不出谁
  想   next                  —— 按记忆、关系、需求推今天最该做的一件事
  做   （写世界由 m-w2-clock / tools/act.py 负责，本模块只读事件流）

为什么 next 是规则不是 LLM：
  一万两千人的世界，按人上模型一天就是数万美元（见 DESIGN/WORLD-REFERENCES-v1）。
  规则版先立住「因为什么做什么」，模型只做锦上添花的那一句。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import paths  # noqa: E402
from store import load_json, load_memories  # noqa: E402

KIND = {"given": "被给予", "taken": "被拿走", "kept": "留下", "lost": "丢失"}
REPAY_WINDOW = 30  # 天：最近一个月受过人好处，就会想着还


def load_all():
    people = (load_json(paths.PEOPLE, {}) or {}).get("people", [])
    memories = load_memories(paths.MEMORY)
    bonds = (load_json(paths.BONDS, {}) or {}).get("bonds", [])
    regions = (load_json(paths.REGIONS, {}) or {}).get("regions", [])
    rname = {r.get("id"): r.get("name", "") for r in regions}
    return people, memories, bonds, rname


def _who(people, pid):
    for p in people:
        if p.get("id") == pid:
            return p
    return None


def memories_of(pid, memories):
    return [m for m in memories if m.get("person_id") == pid]


def next_action(person, memories, bonds, people):
    """返回 {"code", "text"}；同样输入永远同样输出。"""
    mine = memories_of(person["id"], memories)

    # 1 最疼的：丢过记忆，还认不出人
    lost = [m for m in mine if m.get("kind") == "lost" and m.get("unrecognized")]
    if lost:
        last = max(lost, key=lambda m: (m.get("day", 0), m.get("id", "")))
        who = _who(people, last["unrecognized"])
        name = (who or {}).get("called") or last["unrecognized"]
        return {"code": "find_unrecognized",
                "text": "去找%s，确认自己有没有认错人。" % name}

    # 2 最近受过谁的好处：去还
    received = [b for b in bonds if b.get("b") == person["id"] and b.get("last_day", 0) > 0]
    if received:
        last = max(received, key=lambda b: (b.get("last_day", 0), b.get("a", "")))
        if last["last_day"] >= _latest_day(memories) - REPAY_WINDOW:
            who = _who(people, last["a"])
            name = (who or {}).get("called") or last["a"]
            return {"code": "repay",
                    "text": "去还%s一次；第 %d 天的事，还没还。" % (name, last["last_day"])}

    # 3 记得住的人怕忘，记不住的人先写下来
    if person.get("memory_span") == "记不住":
        return {"code": "write_down",
                "text": "趁还记得，把今天的事写下来——明天可能就不认得了。"}

    # 4 需求决定去向
    needs = person.get("needs") or []
    if "陪伴" in needs:
        return {"code": "seek_company",
                "text": "去%s找个人待一会儿。" % _place(person)}
    for need in ("算力", "温度", "带宽"):
        if need in needs:
            return {"code": "recharge",
                    "text": "去%s换一点%s。" % (_place(person), need)}

    # 5 没有急事：回到那件未了的事
    return {"code": "unfinished",
            "text": "回到%s，把「%s」往前推一步。" % (person.get("block") or _place(person),
                                                    person.get("unfinished") or "那件事")}


def _latest_day(memories):
    days = [int(m.get("day") or 0) for m in memories]
    return max(days) if days else 0


def _place(person):
    return person.get("block") or person.get("region_id") or "城里"


def show(pid):
    people, memories, bonds, rname = load_all()
    person = _who(people, pid)
    if not person:
        print("✗ 没有这个人 %s" % pid)
        return 1

    mine = memories_of(pid, memories)
    print("【%s】%s · %s" % (person.get("called", ""), person.get("name") or "（正名待定）",
                            rname.get(person.get("region_id"), "?")))
    if person.get("power"):
        print("  势力：%s · %s（%s）" % (person["power"], person.get("org", ""),
                                        person.get("alignment", "-")))
    if person.get("host"):
        print("  族源：%s · 宿主：%s · 记忆跨度：%s" % (
            person.get("species", "-"), person["host"], person.get("memory_span", "-")))
        print("  体征：%s　需求：%s" % ("、".join(person.get("vital", [])) or "-",
                                        "、".join(person.get("needs", [])) or "-"))
    print("  他每天做：%s" % person.get("role", ""))
    print("  未了的事：%s" % person.get("unfinished", ""))

    gave = [b for b in bonds if b.get("a") == pid]
    got = [b for b in bonds if b.get("b") == pid]
    if gave or got:
        print("  关系：帮过人 %d 次 · 被人帮 %d 次" % (
            sum(b["helped"] + b["taught"] for b in gave),
            sum(b["helped"] + b["taught"] for b in got)))

    print("  记忆 %d 条：" % len(mine))
    if not mine:
        print("    （空的——这本身就是一件事）")
    for m in mine:
        line = "    第 %s 天 · %s · %s" % (m.get("day"), KIND.get(m.get("kind"), m.get("kind")),
                                          m.get("text"))
        if m.get("unrecognized"):
            who = _who(people, m["unrecognized"])
            line += "  →  他认不出%s了" % ((who or {}).get("called") or m["unrecognized"])
        print(line)
    lost = sum(1 for m in mine if m.get("kind") == "lost")
    if lost:
        print("  丢失 %d 条。丢过的人，还是原来那个人吗？" % lost)

    nxt = next_action(person, memories, bonds, people)
    print("  今天最该做：%s" % nxt["text"])
    return 0


def list_people(limit=None):
    people, memories, _, rname = load_all()
    print("%d 个人：" % len(people))
    cnt = {}
    for m in memories:
        cnt[m["person_id"]] = cnt.get(m["person_id"], 0) + 1
    rows = people if not limit else people[:limit]
    for p in rows:
        print("  %s  %-10s %-6s 记忆 %d 条" % (
            p.get("id"), p.get("called", ""), rname.get(p.get("region_id"), "?"),
            cnt.get(p.get("id"), 0)))
    return 0


def stats():
    people, memories, bonds, _ = load_all()
    named = {m["person_id"] for m in memories}
    lost = sum(1 for m in memories if m.get("kind") == "lost")
    unrecognized = sum(1 for m in memories if m.get("unrecognized"))
    print("%d 人 · %d 条记忆 · %d 人被点名过（%.2f%%）" % (
        len(people), len(memories), len(named), len(named) * 100.0 / max(1, len(people))))
    print("lost %d 条 · 认不出人 %d 条 · 关系 %d 对（help %d / teach %d / breach %d）" % (
        lost, unrecognized, len(bonds),
        sum(b["helped"] for b in bonds), sum(b["taught"] for b in bonds),
        sum(b["breached"] for b in bonds)))
    return 0


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    if not args:
        print("用法: agent.py <P0101> | --list [N] | --stats")
        return 2
    if args[0] == "--list":
        return list_people(int(args[1]) if len(args) > 1 else None)
    if args[0] == "--stats":
        return stats()
    return show(args[0])


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""m-p1-resident · 居民智能体 v1.1

三件事，全部确定性、可复算、不调模型：
  看   show / list / stats   —— 一个人被记住了多少、缺了哪段、认不出谁
  想   next                  —— 按记忆、关系、需求推今天最该做的一件事
  做   （写世界由 m-w2-clock / tools/act.py 负责，本模块只读事件流）

为什么 next 是规则不是 LLM：
  一万两千人的世界，按人上模型一天就是数万美元（DESIGN/WORLD-REFERENCES-v1）。
  规则版先立住「因为什么做什么」，模型只做锦上添花的那一句。

**本文件的 RULES 是设计规格的可执行版**：顺序、条件、输出与
`spec/agent-spec.json` 的 decision.rules 一一对应，`tests/selftest.py` 会校验两边不许漂移。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import paths  # noqa: E402
from store import load_json, load_memories  # noqa: E402

KIND = {"given": "被给予", "taken": "被拿走", "kept": "留下", "lost": "丢失"}
REPAY_WINDOW = 30  # 天：最近一个月受过人好处，就会想着还
LIST_DEFAULT_LIMIT = 50  # list 默认只打前 50 人（全量加 --all）

# 记忆跨度 → 他能往回看几天（None = 不截断）。
# 口径：age = 当下日 - 记忆日；age <= 该值才看得见（当天为 age=0）。
#   三天/三年 含端点：day-3 看得见、day-4 看不见；day-1095 看得见、day-1096 看不见。
SPAN_DAYS = {"三天": 3, "三年": 1095, "全部": None, "记不住": 0}
DEFAULT_SPAN = "全部"  # 缺字段时保守取「全部」：不凭空让一个人失忆


def span_days(person):
    """该人的跨度天数上限；None 表示不截断。未知取值按不截断处理。"""
    return SPAN_DAYS.get(person.get("memory_span") or DEFAULT_SPAN, None)


def person_reference_day(own_memories):
    """他自己的「当下」= 本人最新一条记忆的那一天；一条没有则为 0。

    刻意不用全局最新日：那等于让他知道全世界发生了什么（AGENT-DESIGN §6）。
    """
    return max((int(m.get("day") or 0) for m in own_memories), default=0)


_TODAY_CACHE = {}


def world_today(refresh=False):
    """世界公开时间：今天是第几天（读 m-w2-clock/data/time.json 的 day）。

    这是**公共信息**——所有居民都知道今天是第几天，正如所有人都看得见天色；
    它不等于全知（AGENT-DESIGN §6 禁的是偷看别人的记忆，不是公共日历）。
    读不到（文件缺失/损坏/没有整数 day）返回 None，由调用方决定退路。
    同一进程内按路径缓存：show / next / stats / behavior 共用一次读盘结果。
    """
    path = paths.TIME
    if not refresh and path in _TODAY_CACHE:
        return _TODAY_CACHE[path]
    data = load_json(path, None)
    day = data.get("day") if isinstance(data, dict) else None
    if not isinstance(day, int) or isinstance(day, bool):
        day = None
    _TODAY_CACHE[path] = day
    return day


def visible_memories(person, day, memories):
    """按记忆跨度筛出他现在还记得的那部分——只筛不删，memory.json 一条不少。

    day 传本人可见的最新记忆日（person_reference_day），不要传全局日、更不要传未来。
    未来的记忆（age < 0）一律看不见：他不该记得还没发生的事。
    """
    limit = span_days(person)
    out = []
    for m in memories:
        age = int(day) - int(m.get("day") or 0)
        if age < 0:
            continue
        if limit is None or age <= limit:
            out.append(m)
    return out


# 规则表：order 越小越优先；命中第一条即停止。
# condition 是给人和 AI 读的自然语言；真正执行在 _EVAL 里，一码一函数。
RULES = [
    {
        "order": 1,
        "code": "find_unrecognized",
        "condition": "跨度内可见记忆中，存在 kind=lost 且 unrecognized 非空的；取 (day,id) 最大的一条",
        "output": "去找{who}，确认自己有没有认错人。",
    },
    {
        "order": 2,
        "code": "vague_loss",
        "condition": "跨度内可见记忆中，存在 kind=lost 且 unrecognized 为空的（知道自己丢了，但不知道丢了谁）",
        "output": "去翻自己的记录，确认到底丢了什么。",
    },
    {
        "order": 3,
        "code": "write_down",
        "condition": "memory_span == 记不住",
        "output": "趁还记得，把今天的事写下来——明天可能就不认得了。",
    },
    {
        "order": 4,
        "code": "repay",
        "condition": "收到过 help/teach（b=本人）且 last_day >= 世界公开日 today - 30；取 (last_day,a) 最大的一条",
        "output": "去还{who}一次；第 {day} 天的事，还没还。",
    },
    {
        "order": 5,
        "code": "seek_company",
        "condition": "needs 含 陪伴",
        "output": "去{place}找个人待一会儿。",
    },
    {
        "order": 6,
        "code": "recharge",
        "condition": "needs 含 算力/温度/带宽（按此顺序取第一个命中的）",
        "output": "去{place}换一点{need}。",
    },
    {
        "order": 7,
        "code": "unfinished",
        "condition": "默认（没有更急的事）",
        "output": "回到{block}，把「{unfinished}」往前推一步。",
    },
]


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


def build_context(memories, bonds, today=None):
    """一次扫描建索引，供全量推演复用；只做索引，不改任何语义。

    ref_day 按人预存：每个人的「当下」是他自己最新一条记忆的日子。
    today = 世界公开时间（今天是第几天），供 repay 的「最近 30 天」判定：
      · 传入 today 用传入值（behavior --day 用它对齐清单日期）；
      · 缺省读 m-w2-clock/data/time.json（所有居民共享的公共日历，见 world_today）；
      · time.json 读不到才退回 max(memory.day)——退化口径，仅保证世界不瘫痪。
    latest_day 仍保留为 max(memory.day)：仅作数据观测，不再驱动任何规则。
    """
    by_person = {}
    for m in memories:
        by_person.setdefault(m.get("person_id"), []).append(m)
    latest_day = max((int(m.get("day") or 0) for m in memories), default=0)
    if today is None:
        today = world_today()
    if today is None:
        today = latest_day
    ref_day = {pid: person_reference_day(ms) for pid, ms in by_person.items()}
    incoming = {}
    for b in bonds:
        if b.get("last_day", 0) > 0:
            incoming.setdefault(b.get("b"), []).append(b)
    return {"by_person": by_person, "latest_day": latest_day, "today": int(today),
            "ref_day": ref_day, "incoming": incoming}


def own_visible(person, ctx):
    """这个人在自己跨度内还记得的那部分记忆。"""
    mine = ctx["by_person"].get(person["id"], [])
    day = ctx["ref_day"].get(person["id"])
    if day is None:
        day = person_reference_day(mine)
    return visible_memories(person, day, mine)


def _place(person):
    return person.get("block") or person.get("region_id") or "城里"


# ---------- 规则实现：一条规则一个函数，返回文字或 None ----------
# 统一签名 (person, ctx, people)；ctx 由 build_context 建。

def _r_find_unrecognized(person, ctx, people):
    """只在「他还记得的」那次丢失里找——跨度外的丢失，他自己都不知道丢了。"""
    lost = [m for m in own_visible(person, ctx)
            if m.get("kind") == "lost" and m.get("unrecognized")]
    if not lost:
        return None
    last = max(lost, key=lambda m: (m.get("day", 0), m.get("id", "")))
    who = _who(people, last["unrecognized"])
    name = (who or {}).get("called") or last["unrecognized"]
    return "去找%s，确认自己有没有认错人。" % name


def _r_vague_loss(person, ctx, people):
    """lost 但没写 unrecognized：他知道自己丢了东西，却说不出丢了谁。

    这不等于没丢——公理 2 说死亡是记忆断裂，断裂本身就是一等待办。
    没有这条规则时，这种人会被 needs 直接带走，丢失在行为上被抹平（D10）。
    """
    if any(m.get("kind") == "lost" and not m.get("unrecognized")
           for m in own_visible(person, ctx)):
        return "去翻自己的记录，确认到底丢了什么。"
    return None


def _r_repay(person, ctx, people):
    received = ctx["incoming"].get(person["id"], [])
    if not received:
        return None
    last = max(received, key=lambda b: (b.get("last_day", 0), b.get("a", "")))
    if last["last_day"] < ctx["today"] - REPAY_WINDOW:
        return None
    who = _who(people, last["a"])
    name = (who or {}).get("called") or last["a"]
    return "去还%s一次；第 %d 天的事，还没还。" % (name, last["last_day"])


def _r_write_down(person, ctx, people):
    if person.get("memory_span") == "记不住":
        return "趁还记得，把今天的事写下来——明天可能就不认得了。"
    return None


def _r_seek_company(person, ctx, people):
    if "陪伴" in (person.get("needs") or []):
        return "去%s找个人待一会儿。" % _place(person)
    return None


def _r_recharge(person, ctx, people):
    for need in ("算力", "温度", "带宽"):
        if need in (person.get("needs") or []):
            return "去%s换一点%s。" % (_place(person), need)
    return None


def _r_unfinished(person, ctx, people):
    return "回到%s，把「%s」往前推一步。" % (
        person.get("block") or _place(person),
        person.get("unfinished") or "那件事",
    )


_EVAL = {
    "find_unrecognized": _r_find_unrecognized,
    "vague_loss": _r_vague_loss,
    "repay": _r_repay,
    "write_down": _r_write_down,
    "seek_company": _r_seek_company,
    "recharge": _r_recharge,
    "unfinished": _r_unfinished,
}


def next_action(person, memories, bonds, people, ctx=None, today=None):
    """按 RULES 顺序取第一条命中的规则；同样输入永远同样输出。

    ctx 可复用 build_context 的结果（全量推演用），不传则现场建，语义完全相同。
    today 只在现场建 ctx 时生效（见 build_context）；传了 ctx 就以 ctx["today"] 为准。
    """
    ctx = ctx or build_context(memories, bonds, today=today)
    for rule in RULES:
        text = _EVAL[rule["code"]](person, ctx, people)
        if text:
            return {"code": rule["code"], "text": text}
    raise AssertionError("规则表没有兜底：%s" % person.get("id"))


def show(pid):
    people, memories, bonds, rname = load_all()
    person = _who(people, pid)
    if not person:
        print("✗ 没有这个人 %s" % pid)
        return 1

    ctx = build_context(memories, bonds)
    mine_all = ctx["by_person"].get(pid, [])
    mine = visible_memories(person, person_reference_day(mine_all), mine_all)
    hidden = len(mine_all) - len(mine)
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

    span = person.get("memory_span") or "-"
    print("  记忆 %d 条（跨度 %s · 此刻看得见）：" % (len(mine), span))
    if not mine:
        print("    （空的——这本身就是一件事）")
    for m in mine:
        line = "    第 %s 天 · %s · %s" % (m.get("day"), KIND.get(m.get("kind"), m.get("kind")),
                                          m.get("text"))
        if m.get("unrecognized"):
            who = _who(people, m["unrecognized"])
            line += "  →  他认不出%s了" % ((who or {}).get("called") or m["unrecognized"])
        print(line)
    if hidden:
        print("    另有 %d 条在跨度之外——他记不起来，但确实发生过。" % hidden)
    lost = sum(1 for m in mine if m.get("kind") == "lost")
    if lost:
        print("  丢失 %d 条。丢过的人，还是原来那个人吗？" % lost)

    nxt = next_action(person, memories, bonds, people, ctx)
    print("  今天最该做：%s" % nxt["text"])
    return 0


def list_people(limit=LIST_DEFAULT_LIMIT, all_people=False):
    """列人。默认只打前 LIST_DEFAULT_LIMIT 人（一万两千行直接刷屏，等于没有输出）；
    要全量传 all_people=True（cli.py list --all）。"""
    people, memories, _, rname = load_all()
    cnt = {}
    for m in memories:
        cnt[m["person_id"]] = cnt.get(m["person_id"], 0) + 1
    total = len(people)
    if all_people:
        rows, shown = people, total
        head = "%d 个人（全量）：" % total
    else:
        n = limit if isinstance(limit, int) and limit > 0 else LIST_DEFAULT_LIMIT
        rows, shown = people[:n], min(n, total)
        head = "%d 个人（显示前 %d，全量加 --all）：" % (total, shown)
    print(head)
    for p in rows:
        print("  %s  %-10s %-6s 记忆 %d 条" % (
            p.get("id"), p.get("called", ""), rname.get(p.get("region_id"), "?"),
            cnt.get(p.get("id"), 0)))
    if shown < total:
        print("  ... 另有 %d 人未显示（cli.py list --all 看全量）" % (total - shown))
    return 0


WITNESS_TEXT = "那天我在场。"  # 在场类文案，不计入「被记住」


def stats():
    people, memories, bonds, _ = load_all()
    ctx = build_context(memories, bonds)

    # 三个口径，逐层收紧：档案有记录 → 剔除在场水分 → 按他自己的跨度此刻真记得
    named_all = {m["person_id"] for m in memories}
    named_real = {m["person_id"] for m in memories if m.get("text") != WITNESS_TEXT}
    named_visible = 0
    hidden_total = 0
    for p in people:
        mine = ctx["by_person"].get(p["id"], [])
        if not mine:
            continue
        vis = visible_memories(p, ctx["ref_day"].get(p["id"], 0), mine)
        if vis:
            named_visible += 1
        hidden_total += len(mine) - len(vis)

    lost = sum(1 for m in memories if m.get("kind") == "lost")
    unrecognized = sum(1 for m in memories if m.get("unrecognized"))
    n_people = max(1, len(people))
    print("%d 人 · %d 条记忆" % (len(people), len(memories)))
    print("实质被记住（对外口径 · 剔除在场）：%d 人（%.2f%%）" % (
        len(named_real), len(named_real) * 100.0 / n_people))
    print("全部有记录（含历史在场水分）：%d 人（%.2f%%）" % (
        len(named_all), len(named_all) * 100.0 / n_people))
    print("按各自记忆跨度此刻真记得：%d 人（%.2f%%）· 跨度之外 %d 条（看不见，没删）" % (
        named_visible, named_visible * 100.0 / n_people, hidden_total))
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
        rest = args[1:]
        if "--all" in rest:
            return list_people(all_people=True)
        return list_people(int(rest[0]) if rest else LIST_DEFAULT_LIMIT)
    if args[0] == "--stats":
        return stats()
    return show(args[0])


if __name__ == "__main__":
    sys.exit(main())

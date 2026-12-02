# -*- coding: utf-8 -*-
"""记忆跨度时效单测：visible_memories 的四种跨度、端点边界与集成效果。

跑法：python modules/m-p1-resident/tests/test_span.py

对应缺陷 D1：跨度写在户籍里但从未参与任何判定，「三天」的人能看到 685 天前的事。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import agent  # noqa: E402
from harness import Suite  # noqa: E402


def person(**kw):
    base = {"id": "P0001", "called": "甲", "region_id": "R01", "role": "守望",
            "unfinished": "把那段路修到头。", "block": "东一街",
            "needs": [], "memory_span": "三年"}
    base.update(kw)
    return base


def mem(pid, day, kind="kept", mid="M0001", text="x", unrec=None):
    return {"id": mid, "person_id": pid, "day": day, "kind": kind,
            "text": text, "event_id": None, "unrecognized": unrec}


def days(vis):
    return sorted(int(m["day"]) for m in vis)


def main():
    s = Suite("记忆跨度时效")

    # ---------- 1 三天：端点 age=3 看得见，age=4 看不见 ----------
    p3 = person(memory_span="三天")
    ms = [mem("P0001", d, mid="M%04d" % d) for d in (1, 681, 682, 683, 684, 685)]
    vis = agent.visible_memories(p3, 685, ms)
    s.check("三天：age 3 含、age 4 不含（681 看不见，682~685 看得见）",
            days(vis) == [682, 683, 684, 685], str(days(vis)))

    # ---------- 2 三年：1095 看得见，1096 看不见 ----------
    p3y = person(memory_span="三年")
    ms = [mem("P0001", d, mid="M%05d" % d) for d in (1, 1095 - 1, 1095, 1096, 2000)]
    # ref=2000 → age: 1999 / 1004 / 905 / 904 / 0，都 <=1095 除第一条
    vis = agent.visible_memories(p3y, 2000, ms)
    s.check("三年：age=1095 内全看得见，age>1095 看不见",
            days(vis) == [1094, 1095, 1096, 2000], str(days(vis)))
    edge = [mem("P0001", 899, mid="MA"), mem("P0001", 904, mid="MB"), mem("P0001", 905, mid="MC")]
    # ref=1999: 899→age1100 看不见；904→age1095 看得见；905→age1094 看得见
    vis = agent.visible_memories(p3y, 1999, edge)
    s.check("三年端点：age 1095 含、1096 不含", days(vis) == [904, 905], str(days(vis)))
    vis = agent.visible_memories(p3y, 1999, [mem("P0001", 899, mid="MA")])
    s.check("三年端点：age 1100 看不见", days(vis) == [], str(days(vis)))

    # ---------- 3 记不住：只有当天 ----------
    p0 = person(memory_span="记不住")
    ms = [mem("P0001", d, mid="M%04d" % d) for d in (682, 683, 684, 685)]
    vis = agent.visible_memories(p0, 685, ms)
    s.check("记不住：只看得到当天", days(vis) == [685], str(days(vis)))

    # ---------- 4 全部：不截断 ----------
    pall = person(memory_span="全部")
    ms = [mem("P0001", d, mid="M%05d" % d) for d in (1, 2, 300, 684, 685)]
    vis = agent.visible_memories(pall, 685, ms)
    s.check("全部：一条都不截断", days(vis) == [1, 2, 300, 684, 685], str(days(vis)))

    # ---------- 5 未来记忆看不见（不得有预知） ----------
    vis = agent.visible_memories(pall, 100, [mem("P0001", 101, mid="MF"),
                                             mem("P0001", 100, mid="MT"),
                                             mem("P0001", 99, mid="MP")])
    s.check("未来记忆不可见（即使跨度=全部）", days(vis) == [99, 100], str(days(vis)))

    # ---------- 6 缺 span 字段 → 保守取全部，不凭空失忆 ----------
    vis = agent.visible_memories(person(memory_span=None), 685,
                                 [mem("P0001", 1, mid="MX"), mem("P0001", 685, mid="MY")])
    s.check("缺 memory_span 时不截断", days(vis) == [1, 685], str(days(vis)))
    vis = agent.visible_memories(person(memory_span="外星跨度"), 685,
                                 [mem("P0001", 1, mid="MX")])
    s.check("未知跨度取值时不截断", days(vis) == [1], str(days(vis)))

    # ---------- 7 参照日 = 本人最新记忆日，不是全局日 ----------
    own = [mem("P0001", 100, mid="MA"), mem("P0001", 400, mid="MB")]
    s.check("本人当下日 = 本人最新记忆日",
            agent.person_reference_day(own) == 400,
            str(agent.person_reference_day(own)))
    s.check("无任何记忆时当下日为 0", agent.person_reference_day([]) == 0)
    # 全局是 685，但本人最新是 400 → 三天的人应看到 398..400，绝不该看到 685
    mixed = own + [mem("P0002", 685, mid="MC")]
    ref = agent.person_reference_day(agent.memories_of("P0001", mixed))
    vis = agent.visible_memories(person(memory_span="三天"), ref,
                                 agent.memories_of("P0001", mixed))
    s.check("参照日用本人日：看不到别人的 685 也不看自己的旧账",
            days(vis) == [400], str(days(vis)))

    # ---------- 8 集成：lost 落在跨度外 → 不再驱动行为（D1 的行为面） ----------
    others = [{"id": "P0002", "called": "乙"}]
    p = person(memory_span="三天", needs=[])
    # 本人最新记忆在 685；lost 在 680（age=5，跨度外）
    mems = [mem("P0001", 685, mid="MT"),
            mem("P0001", 680, kind="lost", mid="ML", unrec="P0002")]
    r = agent.next_action(p, mems, [], [p] + others)
    s.check("lost 在跨度外 → 不再去找人（他不知道自己丢了）",
            r["code"] != "find_unrecognized", "%s / %s" % (r["code"], r["text"]))

    # lost 落在跨度内 → 仍然第一优先
    mems2 = [mem("P0001", 685, mid="MT"),
             mem("P0001", 683, kind="lost", mid="ML", unrec="P0002")]
    r = agent.next_action(p, mems2, [], [p] + others)
    s.check("lost 在跨度内 → 仍第一优先",
            r["code"] == "find_unrecognized" and "乙" in r["text"], r["text"])

    # 记不住的人：lost 必然在跨度外（除非当天），故不再被 lost 驱动
    p0b = person(memory_span="记不住")
    mems3 = [mem("P0001", 685, mid="MT"),
             mem("P0001", 684, kind="lost", mid="ML", unrec="P0002")]
    r = agent.next_action(p0b, mems3, [], [p0b] + others)
    s.check("记不住的人：昨天的 lost 驱动不了他",
            r["code"] == "write_down", "%s / %s" % (r["code"], r["text"]))

    # ---------- 9 只筛不删：memory.json 一条不少 ----------
    src = [mem("P0001", d, mid="M%04d" % d) for d in (1, 2, 3, 4, 5)]
    out = agent.visible_memories(person(memory_span="记不住"), 5, src)
    s.check("visible_memories 不修改入参列表",
            len(src) == 5 and days(src) == [1, 2, 3, 4, 5], str(days(src)))
    s.check("返回的是原对象引用（不复制、不改写）",
            all(any(o is m for m in src) for o in out))

    # ---------- 10 确定性 + ctx 与无 ctx 等价 ----------
    ctx = agent.build_context(mems2, [])
    a1 = agent.next_action(p, mems2, [], [p] + others, ctx)
    a2 = agent.next_action(p, mems2, [], [p] + others, ctx)
    a3 = agent.next_action(p, mems2, [], [p] + others)
    s.check("跨度生效后 next 仍确定（ctx 与无 ctx 一致）", a1 == a2 == a3, a1["code"])

    # ---------- 11 own_visible 与手工算一致 ----------
    ctx = agent.build_context(mems, [])
    ov = agent.own_visible(p, ctx)
    s.check("own_visible 等于 visible_memories(本人日, 本人记忆)",
            days(ov) == days(agent.visible_memories(
                p, agent.person_reference_day(agent.memories_of("P0001", mems)),
                agent.memories_of("P0001", mems))), str(days(ov)))

    return s.done()


if __name__ == "__main__":
    sys.exit(main())

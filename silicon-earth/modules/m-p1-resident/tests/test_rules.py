# -*- coding: utf-8 -*-
"""规则单测：六条规则的命中、优先级、边界与确定性。

跑法：python modules/m-p1-resident/tests/test_rules.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import agent  # noqa: E402
from harness import Suite  # noqa: E402

CODES = {r["code"] for r in agent.RULES}


def person(**kw):
    base = {"id": "P0001", "called": "甲", "region_id": "R01", "role": "守望",
            "unfinished": "把那段路修到头。", "block": "东一街",
            "needs": [], "memory_span": "三年"}
    base.update(kw)
    return base


def mem(pid, kind, day=1, mid="M0001", text="x", unrec=None, eid=None):
    return {"id": mid, "person_id": pid, "day": day, "kind": kind,
            "text": text, "event_id": eid, "unrecognized": unrec}


def bond(a, b, helped=1, taught=0, breached=0, last_day=1, last_event="E1"):
    return {"a": a, "b": b, "helped": helped, "taught": taught,
            "breached": breached, "last_day": last_day, "last_event": last_event}


def run(p, memories=None, bonds=None, people=None):
    memories = memories or []
    bonds = bonds or []
    people = people or [p]
    return agent.next_action(p, memories, bonds, people)


def main():
    s = Suite("规则单测")
    p = person()
    others = [{"id": "P0002", "called": "乙"}, {"id": "P0003", "called": "丙"}]
    everyone = [p] + others

    # 1 兜底
    r = run(p, people=everyone)
    s.check("默认落到 unfinished", r["code"] == "unfinished" and "东一街" in r["text"], r["text"])

    r = run(person(block=None), people=[person(block=None)])
    s.check("无 block 时落到 region", r["code"] == "unfinished" and "R01" in r["text"], r["text"])

    r = run(person(block=None, region_id=None), people=[person(block=None, region_id=None)])
    s.check("无 block/region 时落到「城里」", "城里" in r["text"], r["text"])

    # 2 第一优先：丢记忆且认不出人
    lost = mem("P0001", "lost", day=5, mid="M0003", unrec="P0002")
    r = run(p, [lost], people=everyone)
    s.check("lost+unrecognized 第一优先", r["code"] == "find_unrecognized" and "乙" in r["text"], r["text"])

    # 压过「还人情」
    b = bond("P0003", "P0001", last_day=100)
    r = run(p, [lost, mem("P0002", "kept", day=100, mid="M0002")], [b], everyone)
    s.check("lost 压过 repay", r["code"] == "find_unrecognized", r["code"])

    # 多条 lost 取 (day,id) 最大
    lost2 = mem("P0001", "lost", day=5, mid="M0004", unrec="P0003")
    r = run(p, [lost, lost2], people=everyone)
    s.check("多条 lost 取 day,id 最大", "丙" in r["text"], r["text"])

    # lost 但没写认不出谁 → 不触发 find_unrecognized，改触发 vague_loss（D10）
    bare_lost = mem("P0001", "lost", day=9, mid="M0009", unrec=None)
    r = run(p, [bare_lost], people=everyone)
    s.check("lost 缺 unrecognized 不触发 find_unrecognized",
            r["code"] != "find_unrecognized", r["code"])
    s.check("lost 无 unrec → vague_loss（知道自己丢了，不知丢了谁）",
            r["code"] == "vague_loss" and "翻自己的记录" in r["text"], r["text"])

    r = run(person(memory_span="三天", needs=["算力"]), [
        mem("P0001", "lost", day=100, mid="MB", unrec=None),
        mem("P0001", "kept", day=200, mid="MK"),
    ], people=everyone)
    s.check("跨度外的模糊丢失不驱动（lost day100 距当下 100 天 > 3）",
            r["code"] == "recharge", r["code"])

    both = [mem("P0001", "lost", day=8, mid="MB2", unrec=None),
            mem("P0001", "lost", day=9, mid="MU", unrec="P0002")]
    r = run(p, both, people=everyone)
    s.check("同时有清晰/模糊丢失 → 清晰优先", r["code"] == "find_unrecognized", r["code"])

    r = run(p, [bare_lost], [bond("P0003", "P0001", last_day=9)], everyone)
    s.check("vague_loss 压过 repay", r["code"] == "vague_loss", r["code"])

    # 3 repay 边界：latest=100，窗口 30
    glob = [mem("P0002", "kept", day=100, mid="M0100")]
    r = run(p, glob, [bond("P0003", "P0001", last_day=70)], everyone)
    s.check("repay 边界 70/100 恰好命中", r["code"] == "repay" and "第 70 天" in r["text"], r["text"])

    r = run(p, glob, [bond("P0003", "P0001", last_day=69)], everyone)
    s.check("repay 边界 69/100 不命中", r["code"] != "repay", r["code"])

    r = run(p, glob, [bond("P0002", "P0001", last_day=90), bond("P0003", "P0001", last_day=95)], everyone)
    s.check("repay 取 last_day 最大", "丙" in r["text"], r["text"])

    r = run(p, glob, [bond("P0002", "P0001", last_day=95), bond("P0003", "P0001", last_day=95)], everyone)
    s.check("repay 同 day 取 a 最大", "丙" in r["text"], r["text"])

    r = run(p, glob, [bond("P0003", "P0002", last_day=99)], everyone)
    s.check("repay 忽略不是欠自己的", r["code"] == "unfinished", r["code"])

    r = run(p, glob, [bond("P0003", "P0001", last_day=0)], everyone)
    s.check("repay 忽略 last_day=0", r["code"] == "unfinished", r["code"])

    # 4 write_down
    r = run(person(memory_span="记不住"), people=everyone)
    s.check("记不住 → write_down", r["code"] == "write_down", r["text"])

    # D6：记忆断裂优先于债务——记不住的人不能被派去还人情
    r = run(person(memory_span="记不住"), glob,
            [bond("P0003", "P0001", last_day=95)], everyone)
    s.check("记不住 + 欠人情 → write_down 压过 repay（D6）",
            r["code"] == "write_down", r["code"])
    r = run(person(memory_span="三年"), glob,
            [bond("P0003", "P0001", last_day=95)], everyone)
    s.check("非记不住的人仍走 repay（write_down 不误伤）",
            r["code"] == "repay", r["code"])

    # 5 陪伴优先于补给
    r = run(person(needs=["陪伴", "算力"]), people=everyone)
    s.check("陪伴优先于算力", r["code"] == "seek_company", r["text"])

    # 6 补给顺序 算力 > 温度 > 带宽
    r = run(person(needs=["带宽", "温度"]), people=everyone)
    s.check("补给取 温度 先于 带宽", r["code"] == "recharge" and "温度" in r["text"], r["text"])

    r = run(person(needs=["带宽", "温度", "算力"]), people=everyone)
    s.check("补给取 算力 最优先", "算力" in r["text"], r["text"])

    r = run(person(needs=["带宽"]), people=everyone)
    s.check("只有带宽也能补给", "带宽" in r["text"], r["text"])

    # 7 确定性（含 ctx 复用）
    ctx = agent.build_context([lost, mem("P0002", "kept", day=100, mid="M0100")], [b])
    a1 = agent.next_action(p, [lost], [b], everyone, ctx)
    a2 = agent.next_action(p, [lost], [b], everyone, ctx)
    a3 = agent.next_action(p, [lost], [b], everyone)
    s.check("next 确定性（ctx 与无 ctx 一致）", a1 == a2 == a3, a1["code"])

    # 8 输出契约
    samples = [run(p, people=everyone), run(p, [lost], people=everyone),
               run(person(needs=["陪伴"]), people=everyone), run(person(memory_span="记不住"), people=everyone)]
    ok = all(isinstance(x, dict) and x.get("code") in CODES and isinstance(x.get("text"), str)
             and x["text"].strip() for x in samples)
    s.check("输出恒为 {code∈规则表, text 非空}", ok, "、".join(sorted({x["code"] for x in samples})))

    # 9 空输入不崩
    try:
        r = agent.next_action(p, [], [], [p])
        ok = r["code"] == "unfinished"
    except Exception as e:  # noqa: BLE001
        ok = False
    s.check("空 memory/bonds 不崩", ok)

    # 10 规则表兜底存在
    s.check("规则表最后一条是兜底", agent.RULES[-1]["code"] == "unfinished")

    return s.done()


if __name__ == "__main__":
    sys.exit(main())

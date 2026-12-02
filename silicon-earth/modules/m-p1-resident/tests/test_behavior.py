# -*- coding: utf-8 -*-
"""行为派生单测（D3：让 intent 有契约、可被消费、但不越界写世界）。

跑法：python modules/m-p1-resident/tests/test_behavior.py

覆盖：幂等、全量覆盖、不写 events.jsonl、同输入同输出、参数校验、真实数据验收。
真实事件流只读（前后 sha 必须一致）。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import agent  # noqa: E402
import behavior  # noqa: E402
import paths  # noqa: E402
from harness import Suite, cleanup, fresh_dir, sha  # noqa: E402

CODES = {r["code"] for r in agent.RULES}


def world(tmp):
    """一个可控小世界，写在临时目录里；不碰真实 data/。

    记忆/关系落在第 40 天，清单出在第 50 天：last_day 40 >= 50-30，
    所以 P0002 仍该被派去还 P0001 的人情（时间基准是清单自己的 day）。
    """
    people = [{"id": "P%04d" % i, "called": "人%d" % i, "region_id": "R01",
               "role": "守望", "unfinished": "第 %d 件事。" % i, "block": "东一街",
               "needs": [], "memory_span": "全部"} for i in range(1, 6)]
    memories = [{"id": "M0001", "person_id": "P0002", "day": 40, "kind": "kept",
                 "text": "有人帮过我。", "event_id": None, "unrecognized": None}]
    bonds = [{"a": "P0001", "b": "P0002", "helped": 1, "taught": 0, "breached": 0,
              "last_day": 40, "last_event": None}]
    return people, memories, bonds


def main():
    s = Suite("行为派生")
    tmp = fresh_dir("resident-beh-")
    try:
        people, memories, bonds = world(tmp)
        out1 = os.path.join(tmp, "behavior", "50.json")

        r1 = behavior.derive(50, out_path=out1, people=people, memories=memories, bonds=bonds)
        doc = json.load(open(out1, encoding="utf-8"))
        rows = doc["behaviors"]

        s.check("顶层结构 = {day, behaviors}", set(doc.keys()) == {"day", "behaviors"}
                and doc["day"] == 50, "键 %s" % sorted(doc.keys()))
        s.check("一人一条 · 全量覆盖", len(rows) == len(people), "%d 条" % len(rows))
        s.check("person_id 唯一且真实",
                sorted(r["person_id"] for r in rows) == sorted(p["id"] for p in people))
        s.check("每条字段 = {day, person_id, code, text}",
                all(set(r.keys()) == {"day", "person_id", "code", "text"} for r in rows))
        s.check("day 透传到每条", all(r["day"] == 50 for r in rows))
        s.check("code 全部 ∈ 规则表", all(r["code"] in CODES for r in rows),
                "、".join(sorted({r["code"] for r in rows})))
        s.check("text 全部非空", all(r["text"].strip() for r in rows))
        s.check("按 person_id 升序（确定序）",
                [r["person_id"] for r in rows] == sorted(r["person_id"] for r in rows))

        # repay 方向核对：P0002 欠 P0001，intent 应指向去找 P0001
        r_p2 = next(r for r in rows if r["person_id"] == "P0002")
        s.check("欠人情者 intent 指向给出方",
                r_p2["code"] == "repay" and "人1" in r_p2["text"], r_p2["text"])

        # 幂等
        h1 = sha(out1)
        behavior.derive(50, out_path=out1, people=people, memories=memories, bonds=bonds)
        s.check("同 day 重跑字节一致（幂等）", sha(out1) == h1)

        # 同输入同输出（另一路径重建）
        out2 = os.path.join(tmp, "other", "50.json")
        behavior.derive(50, out_path=out2, people=people, memories=memories, bonds=bonds)
        s.check("同输入 → 同输出（换路径无环境依赖）", sha(out2) == h1)

        # 删掉可重建
        os.remove(out1)
        behavior.derive(50, out_path=out1, people=people, memories=memories, bonds=bonds)
        s.check("删掉可重建", sha(out1) == h1)

        # 不同 day 只改 day 字段，规则结论不变
        out3 = os.path.join(tmp, "behavior", "51.json")
        behavior.derive(51, out_path=out3, people=people, memories=memories, bonds=bonds)
        rows3 = json.load(open(out3, encoding="utf-8"))["behaviors"]
        s.check("换 day 只改 day，code/text 不变",
                [(r["person_id"], r["code"], r["text"]) for r in rows3]
                == [(r["person_id"], r["code"], r["text"]) for r in rows])

        # 参数校验
        s.check("main 缺 --day 返回 2", behavior.main([]) == 2)
        s.check("main 非整数 day 返回 2", behavior.main(["--day", "abc"]) == 2)
    finally:
        cleanup(tmp)

    # ---------- 真实数据：只读验收 + 绝不写事件流 ----------
    try:
        before = sha(paths.EVENTS)
        people, memories, bonds, _ = agent.load_all()
        rows = behavior.build(685, people=people, memories=memories, bonds=bonds)
        s.check("真实数据 12661 人全量出 intent",
                len(rows) == len(people), "%d 条" % len(rows))
        s.check("真实数据 code 合法且 text 非空",
                all(r["code"] in CODES and r["text"].strip() for r in rows))
        s.check("真实数据 person_id 唯一",
                len({r["person_id"] for r in rows}) == len(rows))
        s.check("build 不改入参记忆", len(memories) == len(agent.load_memories(paths.MEMORY)))
        s.check("全程未写 events.jsonl（sha 不变）", sha(paths.EVENTS) == before)
    except Exception as e:  # noqa: BLE001
        s.check("真实数据行为派生", False, "%s: %s" % (type(e).__name__, e))

    return s.done()


if __name__ == "__main__":
    sys.exit(main())

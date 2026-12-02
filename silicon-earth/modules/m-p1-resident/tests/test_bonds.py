# -*- coding: utf-8 -*-
"""关系派生单测：方向、计数、自指、最新事件、幂等、随机世界对账。

跑法：python modules/m-p1-resident/tests/test_bonds.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import bonds as bonds_mod  # noqa: E402
from harness import (Suite, cleanup, expected_bonds, fresh_dir, make_world,  # noqa: E402
                     sha)


def main():
    s = Suite("关系派生单测")
    tmp = fresh_dir("resident-bonds-")
    try:
        events = [
            {"id": "E0001", "day": 5, "type": "help", "actors": ["P0001", "P0002"], "witnesses": []},
            {"id": "E0002", "day": 12, "type": "help", "actors": ["P0001", "P0002"], "witnesses": []},
            {"id": "E0003", "day": 7, "type": "teach", "actors": ["P0001", "P0003"], "witnesses": []},
            {"id": "E0004", "day": 8, "type": "breach", "actors": ["P0002", "P0001"], "witnesses": []},
            {"id": "E0005", "day": 9, "type": "help", "actors": ["P0004", "P0004"], "witnesses": []},
            {"id": "E0006", "day": 10, "type": "help", "actors": ["P0004"], "witnesses": []},
            {"id": "E0007", "day": 3, "type": "help", "actors": ["P0001", "P0002"], "witnesses": []},
        ]
        events_p = os.path.join(tmp, "events.jsonl")
        out_p = os.path.join(tmp, "bonds.json")
        with open(events_p, "w", encoding="utf-8") as f:
            for ev in events:
                f.write(json.dumps(ev, ensure_ascii=False) + "\n")

        bonds_mod.derive(events_path=events_p, out_path=out_p)
        got = json.load(open(out_p, encoding="utf-8"))["bonds"]
        by = {(b["a"], b["b"]): b for b in got}
        exp = expected_bonds(events)

        s.check("关系对数 == 独立重算", len(got) == len(exp), "%d vs %d" % (len(got), len(exp)))
        s.check("每对计数与最新事件 == 独立重算",
                all(by[k]["helped"] == v["helped"] and by[k]["taught"] == v["taught"]
                    and by[k]["breached"] == v["breached"] and by[k]["last_day"] == v["last_day"]
                    and by[k]["last_event"] == v["last_event"] for k, v in exp.items()))

        s.check("方向固定 a 给出 b 接受",
                by[("P0001", "P0002")]["helped"] == 3 and by[("P0002", "P0001")]["breached"] == 1)
        s.check("不串方向（P0002→P0001 不记 help）", by[("P0002", "P0001")]["helped"] == 0)
        s.check("自指被跳过", not any(b["a"] == b["b"] for b in got))
        s.check("单人也跳过", ("P0004", "P0004") not in by)
        s.check("last_day 取最大、last_event 对得上",
                by[("P0001", "P0002")]["last_day"] == 12
                and by[("P0001", "P0002")]["last_event"] == "E0002")
        s.check("输出按 (a,b) 排序（可重建）",
                [(b["a"], b["b"]) for b in got] == sorted((b["a"], b["b"]) for b in got))

        h = sha(out_p)
        bonds_mod.derive(events_path=events_p, out_path=out_p)
        s.check("连跑两次字节一致（幂等）", sha(out_p) == h)

        # 没有事件文件
        empty_out = os.path.join(tmp, "empty-bonds.json")
        r = bonds_mod.derive(events_path=os.path.join(tmp, "nope.jsonl"), out_path=empty_out)
        s.check("事件流缺失：空关系不崩", r["pairs"] == 0 and os.path.exists(empty_out))

        # 随机世界对账
        for round_no, (n, days) in enumerate([(40, 100), (80, 250)], 1):
            tmp2 = fresh_dir("resident-bonds-rand-")
            try:
                w = make_world(tmp2, n_people=n, days=days, seed=200 + round_no)
                bonds_mod.derive(events_path=w["events_path"], out_path=w["bonds_path"])
                got2 = json.load(open(w["bonds_path"], encoding="utf-8"))["bonds"]
                exp2 = expected_bonds(w["events"])
                ok = {b["a"] + ">" + b["b"]: b for b in got2}
                same = len(got2) == len(exp2) and all(
                    ok[k[0] + ">" + k[1]]["helped"] == v["helped"]
                    and ok[k[0] + ">" + k[1]]["taught"] == v["taught"]
                    and ok[k[0] + ">" + k[1]]["breached"] == v["breached"]
                    for k, v in exp2.items())
                s.check("随机世界 %d 关系对账（%d 人/%d 天）" % (round_no, n, days), same,
                        "%d 对" % len(got2))
                h2 = sha(w["bonds_path"])
                bonds_mod.derive(events_path=w["events_path"], out_path=w["bonds_path"])
                s.check("随机世界 %d 幂等" % round_no, sha(w["bonds_path"]) == h2)
            finally:
                cleanup(tmp2)
    finally:
        cleanup(tmp)

    return s.done()


if __name__ == "__main__":
    sys.exit(main())

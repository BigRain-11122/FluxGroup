# -*- coding: utf-8 -*-
"""记忆派生单测：每条事件规则、种子、ID、坏行、幂等、随机世界对账。

跑法：python modules/m-p1-resident/tests/test_memory.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import memory  # noqa: E402
from harness import (Suite, cleanup, expected_memories, fresh_dir, make_world,  # noqa: E402
                     sha, substantive)


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    s = Suite("记忆派生单测")
    tmp = fresh_dir("resident-mem-")
    try:
        people = [{"id": "P%04d" % i, "called": "人%d" % i, "region_id": "R01",
                   "role": "守望", "unfinished": "未了。"} for i in range(1, 5)]
        seed = [
            {"id": "M0001", "person_id": "P0001", "day": 0, "kind": "kept",
             "text": "种子一。", "event_id": None, "unrecognized": None},
            {"id": "M0002", "person_id": "P0002", "day": 0, "kind": "given",
             "text": "种子二。", "event_id": None, "unrecognized": None},
        ]
        events = [
            {"id": "E0001", "day": 1, "type": "build", "actors": ["P0001"], "witnesses": ["P0004"]},
            {"id": "E0002", "day": 2, "type": "repair", "actors": ["P0002"], "witnesses": []},
            {"id": "E0003", "day": 3, "type": "help", "actors": ["P0001", "P0002"], "witnesses": []},
            {"id": "E0004", "day": 4, "type": "help", "actors": ["P0003"], "by": "player", "witnesses": []},
            {"id": "E0005", "day": 5, "type": "help", "actors": ["P0001", "P0004"], "by": "player",
             "witnesses": []},
            {"id": "E0006", "day": 6, "type": "teach", "actors": ["P0001", "P0002"], "witnesses": []},
            {"id": "E0007", "day": 7, "type": "blackout", "actors": ["P0001", "P0002"], "witnesses": []},
            {"id": "E0008", "day": 8, "type": "blackout", "actors": ["P0003"], "witnesses": []},
            {"id": "E0009", "day": 9, "type": "weather", "actors": ["P0003"], "witnesses": []},
            {"id": "E0010", "day": 10, "type": "breach", "actors": ["P0001", "P0003"], "witnesses": []},
            # W1 三动作：问复用 teach、记复用 build，都是 by=player + 单人 actors
            {"id": "E0011", "day": 11, "type": "teach", "actors": ["P0001"], "by": "player", "witnesses": []},
            {"id": "E0012", "day": 12, "type": "build", "actors": ["P0002"], "by": "player", "witnesses": []},
        ]

        people_p = os.path.join(tmp, "people.json")
        seed_p = os.path.join(tmp, "seed.json")
        events_p = os.path.join(tmp, "events.jsonl")
        out_p = os.path.join(tmp, "memory.json")

        write(people_p, json.dumps({"people": people}, ensure_ascii=False))
        write(seed_p, json.dumps({"memories": seed}, ensure_ascii=False))
        lines = [json.dumps(e, ensure_ascii=False) for e in events]
        lines += ['{"id": "E9', "[1, 2]", '{"day": 99}']  # 半行 / 非对象 / 缺 type
        write(events_p, "\n".join(lines) + "\n")

        stats = memory.derive(events_path=events_p, seed_path=seed_p, out_path=out_p)
        out = json.load(open(out_p, encoding="utf-8"))["memories"]

        expected = expected_memories(events, seed)
        actual = [(m["person_id"], m["kind"], m["text"], m.get("unrecognized"), m.get("event_id"))
                  for m in out]

        s.check("记忆总数 == 独立重算", len(out) == len(expected), "%d vs %d" % (len(out), len(expected)))
        s.check("记忆内容与顺序 == 独立重算", actual == expected)

        s.check("坏行统计（缺 type）", stats["bad"] == 1, "bad=%d" % stats["bad"])
        s.check("种子原样保留", [m for m in out if m["id"] in ("M0001", "M0002")] == seed)
        s.check("ID 从种子最大号往后接", out[2]["id"] == "M0003", out[2]["id"])
        s.check("ID 连续无跳号", [m["id"] for m in out] == ["M%04d" % i for i in range(1, len(out) + 1)])

        # 具体语义
        p3 = [m for m in out if m["person_id"] == "P0003"]
        s.check("玩家帮 1 人：被帮者记「外来的人」",
                len(p3) == 1 and p3[0]["kind"] == "kept" and "外来" in p3[0]["text"],
                p3[0]["text"] if p3 else "无")
        s.check("玩家不留自己的记忆", not any(m["person_id"] == "player" for m in out))
        s.check("help 带玩家但 2 人：走正常分支（被帮者=actors[1]）",
                any(m["person_id"] == "P0004" and m["kind"] == "kept" and m["event_id"] == "E0005"
                    for m in out))
        s.check("blackout 单人：不产生记忆", not any(m["event_id"] == "E0008" for m in out))
        s.check("weather：不产生记忆", not any(m["event_id"] == "E0009" for m in out))
        lost = [m for m in out if m["kind"] == "lost"]
        s.check("blackout 记 lost 并写认不出谁",
                len(lost) == 1 and lost[0]["unrecognized"] == "P0002", lost[0]["unrecognized"] if lost else "无")
        # D2：见证不写记忆——在场不等于被记住
        # P0004 在 E0001 是见证（不应有记忆），在 E0005 是被帮者（应有 1 条）
        p4 = [m for m in out if m["person_id"] == "P0004"]
        s.check("见证人 P0004 只保留被帮记忆，不含在场记忆",
                len(p4) == 1 and p4[0]["event_id"] == "E0005",
                "%d 条 %s" % (len(p4), [m["event_id"] for m in p4]))
        s.check("玩家问（teach 单人）：被问者记下被问过",
                any(m["person_id"] == "P0001" and m["event_id"] == "E0011" and m["kind"] == "kept"
                    and "问" in m["text"] for m in out))
        s.check("玩家记（build 单人）：被记者记下被记录",
                any(m["person_id"] == "P0002" and m["event_id"] == "E0012" and m["kind"] == "kept"
                    and "记" in m["text"] for m in out))
        s.check("「那天我在场。」出现 0 次",
                not any(m["text"] == "那天我在场。" for m in out))
        s.check("实质被记住的人数 == 全部有记忆人数（无在场水分）",
                len(substantive(out)) == len({m["person_id"] for m in out}),
                "%d 人" % len(substantive(out)))

        # 幂等与可重建
        h1 = sha(out_p)
        memory.derive(events_path=events_p, seed_path=seed_p, out_path=out_p)
        s.check("连跑两次字节一致（幂等）", sha(out_p) == h1)
        os.remove(out_p)
        memory.derive(events_path=events_p, seed_path=seed_p, out_path=out_p)
        s.check("删掉重跑字节一致（可重建）", sha(out_p) == h1)

        # 换目录重算也必须一致
        tmp2 = fresh_dir("resident-mem2-")
        try:
            out2 = os.path.join(tmp2, "memory.json")
            memory.derive(events_path=events_p, seed_path=seed_p, out_path=out2)
            s.check("换目录重算字节一致（无环境依赖）", sha(out2) == h1)
        finally:
            cleanup(tmp2)

        # 随机世界对账
        for round_no, (n, days) in enumerate([(40, 80), (80, 200)], 1):
            tmp3 = fresh_dir("resident-mem-rand-")
            try:
                w = make_world(tmp3, n_people=n, days=days, seed=100 + round_no, bad_lines=2)
                memory.derive(events_path=w["events_path"], seed_path=w["seed_path"],
                              out_path=w["memory_path"])
                got = json.load(open(w["memory_path"], encoding="utf-8"))["memories"]
                exp = expected_memories(w["events"], w["seed"])
                got_t = [(m["person_id"], m["kind"], m["text"], m.get("unrecognized"), m.get("event_id"))
                         for m in got]
                s.check("随机世界 %d 内容对账（%d 人/%d 天）" % (round_no, n, days), got_t == exp,
                        "%d 条" % len(got))
                h = sha(w["memory_path"])
                memory.derive(events_path=w["events_path"], seed_path=w["seed_path"],
                              out_path=w["memory_path"])
                s.check("随机世界 %d 幂等" % round_no, sha(w["memory_path"]) == h)
            finally:
                cleanup(tmp3)
    finally:
        cleanup(tmp)

    return s.done()


if __name__ == "__main__":
    sys.exit(main())

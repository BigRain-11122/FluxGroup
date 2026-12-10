# -*- coding: utf-8 -*-
"""m-p1-resident · 行为派生（intent 契约，v1.0）

给全体居民产出一份「今天每个人最该做什么」的清单：

    data/behavior/<day>.json
    {"day": 685, "behaviors": [{"day": 685, "person_id": "P0101",
                                "code": "recharge", "text": "..."}, ...]}

性质（不许破）：
  · **派生**：完全由 people / memory / bonds 决定，同输入同输出，删了可重建；
  · **幂等**：重跑字节一致；
  · **只出 intent，不执行**：本文件不是事件，也不写 events.jsonl——
    世界事件的唯一 writer 是 m-w2-clock（AGENT-DESIGN §1、不变量 I9）。
    谁消费、怎么把 intent 变成事件，看 subsidiaries/cph4/subsidiaries/cph4/docs/behavior-contract.md。

路径可注入（测试用），缺省写模块自己的 data/behavior/。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import agent  # noqa: E402
import paths  # noqa: E402
from store import dump_json  # noqa: E402


def build(day, people=None, memories=None, bonds=None):
    """对全体居民跑一遍 next_action，返回行为清单（按 person_id 排序，确定序）。

    today = 本清单对应的 day：「最近 30 天」以这一天为基准（世界公开时间口径）。
    不传世界时钟也不读——清单是哪一天的，就用哪一天算，保证同输入同输出。
    """
    if people is None:
        people, memories, bonds, _ = agent.load_all()
    ctx = agent.build_context(memories, bonds, today=int(day))
    out = []
    for p in sorted(people, key=lambda x: str(x.get("id"))):
        act = agent.next_action(p, memories, bonds, people, ctx)
        out.append({"day": int(day), "person_id": p["id"],
                    "code": act["code"], "text": act["text"]})
    return out


def derive(day, out_path=None, people=None, memories=None, bonds=None):
    out_path = out_path or os.path.join(paths.BEHAVIOR, "%d.json" % int(day))
    behaviors = build(day, people=people, memories=memories, bonds=bonds)
    dump_json(out_path, {"day": int(day), "behaviors": behaviors}, indent=1)
    return {"total": len(behaviors), "path": out_path}


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    argv = list(sys.argv[1:] if argv is None else argv)
    day, out = None, None
    for i, a in enumerate(argv):
        if a == "--day" and i + 1 < len(argv):
            try:
                day = int(argv[i + 1])
            except ValueError:
                print("✗ --day 需要整数")
                return 2
        elif a == "--out" and i + 1 < len(argv):
            out = argv[i + 1]
    if day is None:
        print("用法: cli.py behavior --day <day> [--out <文件>]")
        return 2
    if out is not None and not out.lower().endswith(".json"):
        print("✗ --out 需要 .json 文件路径")
        return 2
    s = derive(day, out_path=out)
    print("行为派生完成：第 %d 天 · %d 条 intent → %s" % (day, s["total"], s["path"]))
    print("（派生文件，不进 git；消费契约见 subsidiaries/cph4/subsidiaries/cph4/docs/behavior-contract.md）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

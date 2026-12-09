# -*- coding: utf-8 -*-
"""m-p1-resident · 记忆派生 v1.5

不变量（不许破）：
  memory.json = seed.json + events.jsonl 的纯函数，可删可重建；
  种子记忆只存 seed.json，派生记忆永远不写回种子。

写入记忆的规则：
  build / repair  → actors[0] 记 kept「我做过这件事。」
  help（≥2 人）   → actors[1] 记 kept「有人帮过我。」
  help + by=player → actors[0] 记 kept「有个外来的人帮过我。」
                     （玩家没有户籍，不写玩家记忆）
  teach（≥2 人）  → actors[1] 记 given「有人教过我一件事。」
  blackout（≥2 人）→ actors[0] 记 lost「那一段被断电截断了。」并记下认不出谁

witnesses[] **不写入记忆**（v1.5 起）。在场只是「他当时在场」，不是「他被记住了」；
以前每人一条「那天我在场。」把 8804 条记忆灌成 94% 的水分，实质被记住只有 389 人。
在场关系仍完整保留在事件的 witnesses 字段里，谁要查都在，只是不再冒充一个人的记忆。

ID 从种子里最大编号往后接，不用列表位置，新增种子不会让已有记忆重编号。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import paths  # noqa: E402
from store import dump_json, load_events, load_json  # noqa: E402


def mid_num(mid):
    try:
        return int(str(mid)[1:])
    except Exception:
        return 0


def ensure_seed(seed_path=None, out_path=None):
    seed_path = seed_path or paths.SEED
    out_path = out_path or paths.MEMORY
    if os.path.exists(seed_path):
        return (load_json(seed_path, {}) or {}).get("memories", [])
    seeded = []
    if os.path.exists(out_path):
        seeded = [m for m in (load_json(out_path, {}) or {}).get("memories", [])
                  if not m.get("event_id")]
    dump_json(seed_path, {
        "note": "种子记忆，不属于任何事件；派生记忆不得写入本文件",
        "memories": seeded,
    }, indent=2)
    return seeded


def derive(events_path=None, seed_path=None, out_path=None):
    """派生记忆。三个路径可注入（测试用），缺省读模块自己的 data/。"""
    events_path = events_path or paths.EVENTS
    out_path = out_path or paths.MEMORY
    seeded = ensure_seed(seed_path, out_path)
    memories = [dict(m) for m in seeded]
    n = max([mid_num(m.get("id")) for m in seeded] or [0])
    bad = 0

    for ev in load_events(events_path):
        if "type" not in ev:
            bad += 1
            continue
        etype = ev["type"]
        actors = ev.get("actors", [])
        if not actors:
            continue

        if etype in ("build", "repair"):
            rows = [(actors[0], "kept", "我做过这件事。", None)]
        elif etype == "help" and len(actors) >= 2:
            rows = [(actors[1], "kept", "有人帮过我。", None)]
        elif etype == "help" and ev.get("by") == "player" and len(actors) == 1:
            rows = [(actors[0], "kept", "有个外来的人帮过我。", None)]
        elif etype == "teach" and len(actors) >= 2:
            rows = [(actors[1], "given", "有人教过我一件事。", None)]
        elif etype == "blackout" and len(actors) >= 2:
            rows = [(actors[0], "lost", "那一段被断电截断了。", actors[1])]
        elif etype == "gather" and len(actors) >= 2:
            # 节日是共同记忆：在场的两个人都记下同一天（其他在场者按 v1.5 规则不写记忆）
            rows = [(actors[0], "kept", "那天街上的人都到齐了。", None),
                    (actors[1], "kept", "那天街上的人都到齐了。", None)]
        else:
            rows = []

        for person_id, kind, text, unrecognized in rows:
            n += 1
            memories.append({
                "id": "M%04d" % n,
                "person_id": person_id,
                "day": ev["day"],
                "kind": kind,
                "text": text,
                "event_id": ev["id"],
                "unrecognized": unrecognized,
            })

        # witnesses 不写记忆（v1.5）：在场不等于被记住，见模块文档头。

    dump_json(out_path, {"version": "1.5", "memories": memories}, indent=2)
    lost = sum(1 for m in memories if m["kind"] == "lost")
    return {"total": len(memories), "seed": len(seeded), "lost": lost, "bad": bad}


def main(argv=None):
    """命令行入口。支持 --out <文件>：派生结果改道到别处（测试/灰度用），默认写 data/memory.json。"""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    argv = list(sys.argv[1:] if argv is None else argv)
    out = argv[argv.index("--out") + 1] if "--out" in argv else None
    if out is not None and not out.lower().endswith(".json"):
        print("✗ --out 需要 .json 文件路径")
        return 2
    s = derive(out_path=out)
    extra = f" · 跳过坏行 {s['bad']}" if s["bad"] else ""
    target = out or paths.MEMORY
    print(f"记忆派生完成：{s['total']} 条（种子 {s['seed']} · 派生 {s['total'] - s['seed']} · lost {s['lost']}）{extra} → {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

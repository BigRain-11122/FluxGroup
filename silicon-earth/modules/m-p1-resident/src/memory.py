# -*- coding: utf-8 -*-
"""m-p1-resident · 记忆派生 v1.0

不变量（不许破）：
  memory.json = seed.json + events.jsonl 的纯函数，可删可重建；
  种子记忆只存 seed.json，派生记忆永远不写回种子。

规则（v0.4 原样保留，勿改语义）：
  build / repair  → actors[0] 记 kept「我做过这件事。」
  help（≥2 人）   → actors[1] 记 kept「有人帮过我。」
  help + by=player → actors[0] 记 kept「有个外来的人帮过我。」
                     （玩家没有户籍，不写玩家记忆）
  teach（≥2 人）  → actors[1] 记 given「有人教过我一件事。」
  blackout（≥2 人）→ actors[0] 记 lost「那一段被断电截断了。」并记下认不出谁
  witnesses[]     → 每人记 kept「那天我在场。」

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

        for wid in ev.get("witnesses", []):
            n += 1
            memories.append({
                "id": "M%04d" % n, "person_id": wid, "day": ev["day"],
                "kind": "kept", "text": "那天我在场。",
                "event_id": ev["id"], "unrecognized": None,
            })

    dump_json(out_path, {"version": "1.4", "memories": memories}, indent=2)
    lost = sum(1 for m in memories if m["kind"] == "lost")
    return {"total": len(memories), "seed": len(seeded), "lost": lost, "bad": bad}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    s = derive()
    extra = f" · 跳过坏行 {s['bad']}" if s["bad"] else ""
    print(f"记忆派生完成：{s['total']} 条（种子 {s['seed']} · 派生 {s['total'] - s['seed']} · lost {s['lost']}）{extra}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

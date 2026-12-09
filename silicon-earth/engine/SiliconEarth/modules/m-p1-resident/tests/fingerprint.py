# -*- coding: utf-8 -*-
"""世界指纹与全量推演摘要（AD-014 确定性地基）

可独立跑（打印 JSON），也被 selftest 当子进程调用做【跨进程复算】断言：
两个互不相关的进程对同一份数据跑出的 digest 必须逐字节一致 —— 这才叫可复算。

输出字段：
  people_order_ok  people.json 是否严格按 id 数字升序（顺序规范化防线）
  world            世界指纹：四类数据的摘要 + 规则指纹
  sweep_digest     全量 next_action 的逐人 (id, code, text) 摘要
  rules_hash       spec + 四份契约的版本/内容联合摘要（规则变了它就变）

跑法：python modules/m-p1-resident/tests/fingerprint.py
真实 data/ 只读。
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(MODULE, "src"))

import agent  # noqa: E402
import paths  # noqa: E402
from store import load_json, load_events, load_memories  # noqa: E402


def _d(obj):
    return hashlib.sha256(
        json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()


def people_ids(people):
    return [p.get("id") for p in people]


def order_ok(people):
    ids = people_ids(people)
    try:
        nums = [int(i[1:]) for i in ids]
    except (ValueError, TypeError):
        return False
    return nums == sorted(nums)


def rules_hash():
    parts = {}
    for rel in ("modules/m-p1-resident/spec/agent-spec.json",
                "CONTRACTS/world.schema.json",
                "CONTRACTS/factions.schema.json",
                "CONTRACTS/snapshot.schema.json",
                "CONTRACTS/module.schema.json"):
        p = os.path.join(paths.ROOT, rel)
        if os.path.exists(p):
            parts[rel] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return _d(parts)


def compute():
    people = load_json(paths.PEOPLE, {}) or {}
    plist = people.get("people", [])
    memories = load_memories(paths.MEMORY)
    bonds = (load_json(paths.BONDS, {}) or {}).get("bonds", [])
    events = load_events(paths.EVENTS)

    world = {
        "people": _d(plist),
        "memory": _d(memories),
        "bonds": _d(bonds),
        "events": _d(events),
        "rules": rules_hash(),
    }
    ctx = agent.build_context(memories, bonds)
    rows = []
    for p in sorted(plist, key=lambda x: str(x.get("id"))):
        act = agent.next_action(p, memories, bonds, plist, ctx)
        rows.append([p.get("id"), act["code"], act["text"]])
    return {
        "people_order_ok": order_ok(plist),
        "counts": {"people": len(plist), "memories": len(memories),
                   "bonds": len(bonds), "events": len(events)},
        "world": world,
        "rules_hash": world["rules"],
        "sweep_digest": _d(rows),
    }


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(compute(), ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

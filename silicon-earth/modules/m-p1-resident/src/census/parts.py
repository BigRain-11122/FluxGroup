# -*- coding: utf-8 -*-
"""m-p1-resident.census · 分区分片与合并

people.json 是生成物（不进 git）；真源是 data/regions/Rxx.json（每区一份，diff 只落在被改的区）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import paths  # noqa: E402
from store import dump_json, load_json  # noqa: E402


def merge():
    if not os.path.isdir(paths.PARTS):
        print("✗ 没有分区目录（先跑 split）")
        return 1
    rows = []
    for name in sorted(os.listdir(paths.PARTS)):
        if not name.endswith(".json"):
            continue
        rows += (load_json(os.path.join(paths.PARTS, name), {}) or {}).get("people", [])
    rows.sort(key=lambda p: int(p["id"][1:]))
    dump_json(paths.PEOPLE, {"version": "3.1", "people": rows})
    print(f"✓ 合并 {len(rows)} 人 → people.json（生成物）")
    return 0


def split():
    if not os.path.exists(paths.PEOPLE):
        print("✗ 没有 people.json（先跑 merge）")
        return 1
    people = (load_json(paths.PEOPLE, {}) or {}).get("people", [])
    groups = {}
    for p in people:
        groups.setdefault(p["region_id"], []).append(p)
    os.makedirs(paths.PARTS, exist_ok=True)
    for rid, rows in sorted(groups.items()):
        dump_json(os.path.join(paths.PARTS, rid + ".json"),
                  {"region": rid, "count": len(rows), "people": rows})
    print("✓ 拆成 %d 个分区文件：%s" % (
        len(groups), "、".join(f"{k}={len(v)}" for k, v in sorted(groups.items()))))
    return 0

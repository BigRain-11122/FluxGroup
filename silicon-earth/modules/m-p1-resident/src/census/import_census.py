# -*- coding: utf-8 -*-
"""m-p1-resident.census · 把 BigLife 户籍接进世界

创始 27 人保留原 id（他们的事件与记忆还活着）；
其余从 P10001 起接在后面，互不冲突；P id → 原户籍记录存 origin-map.json。
用法：python cli.py import [--apply]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import paths  # noqa: E402
from store import dump_json, load_json  # noqa: E402

DISTRICT = {"NS": "R01", "GM": "R02", "OR": "R03", "RV": "R04",
            "MD": "R05", "QT": "R06", "": "R01"}
START = 10001


def run(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not os.path.exists(paths.CENSUS_SRC):
        print(f"✗ 找不到户籍源：{paths.CENSUS_SRC}")
        return 1
    apply = "--apply" in argv

    rows = []
    with open(paths.CENSUS_SRC, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(__import__("json").loads(line))
            except Exception:
                continue

    founders = (load_json(paths.SEED27, {}) or {}).get("people", [])
    print(f"户籍 {len(rows)} 人 · 创始 {len(founders)} 人")

    people = list(founders)
    origin = {}
    counts = {}
    for p in founders:
        counts[p["region_id"]] = counts.get(p["region_id"], 0) + 1

    for i, r in enumerate(rows):
        pid = "P%05d" % (START + i)
        rid = DISTRICT.get(r.get("district", ""), "R01")
        counts[rid] = counts.get(rid, 0) + 1
        role = (r.get("profession") or "居民").strip() or "居民"
        unc = (r.get("hook") or r.get("creed") or "").strip() or "还有一件事没做完。"
        people.append({"id": pid, "called": role, "name": r.get("name") or None,
                       "region_id": rid, "role": role, "unfinished": unc[:80],
                       "species": r.get("species") or "silicon",
                       "faction": r.get("faction") or "newcomer",
                       "gender": r.get("gender") or "无定",
                       "age": r.get("age") if isinstance(r.get("age"), int) else None,
                       "block": r.get("block") or ""})
        origin[pid] = {"census_id": r.get("id"), "name": r.get("name"),
                       "species": r.get("species"), "faction": r.get("faction"),
                       "gender": r.get("gender"), "age": r.get("age"),
                       "district": r.get("district"), "block": r.get("block")}

    print("区域分布：", counts)
    if not apply:
        print("（试跑，未写盘。加 --apply 落盘）")
        return 0

    dump_json(paths.PEOPLE, {"version": "2.0", "people": people})
    dump_json(paths.ORIGIN, {"note": "P id → 原户籍记录（字段不丢）", "map": origin})

    regs = load_json(paths.REGIONS, {}) or {"regions": []}
    for r in regs.get("regions", []):
        r["population"] = counts.get(r["id"], 0)
    dump_json(paths.REGIONS, regs, indent=2)

    size = os.path.getsize(paths.PEOPLE) / 1048576.0
    print(f"✓ 共 {len(people)} 人（创始 {len(founders)} + 户籍 {len(rows)}）· {size:.1f}MB")
    return 0

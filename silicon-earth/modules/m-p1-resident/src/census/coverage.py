# -*- coding: utf-8 -*-
"""m-p1-resident.census · 覆盖率

被点名 = 在 memory.json 里至少有一条记忆。
用法：python cli.py coverage [--min 30]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import paths  # noqa: E402
from store import load_json, load_memories  # noqa: E402


def run(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    th = 30.0
    if "--min" in argv:
        th = float(argv[argv.index("--min") + 1])
    people = (load_json(paths.PEOPLE, {}) or {}).get("people", [])
    named = {m["person_id"] for m in load_memories(paths.MEMORY)}
    pct = len(named) * 100.0 / max(1, len(people))
    print(f"覆盖率 {pct:.2f}%（{len(named)}/{len(people)}），门槛 {th:.0f}%")
    return 0 if pct >= th else 1

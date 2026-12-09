# -*- coding: utf-8 -*-
"""check_coverage · 覆盖率达到门槛就 0，否则 1

用法：python tools/check_coverage.py [--min 30]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PEOPLE = os.path.join(ROOT, "modules", "m-p1-resident", "data", "people.json")
MEM = os.path.join(ROOT, "modules", "m-p1-resident", "data", "memory.json")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    th = 30.0
    if "--min" in sys.argv:
        th = float(sys.argv[sys.argv.index("--min") + 1])
    people = json.load(open(PEOPLE, encoding="utf-8"))["people"]
    named = set()
    if os.path.exists(MEM):
        for m in json.load(open(MEM, encoding="utf-8"))["memories"]:
            named.add(m["person_id"])
    pct = len(named) * 100.0 / max(1, len(people))
    print(f"覆盖率 {pct:.2f}%（{len(named)}/{len(people)}），门槛 {th:.0f}%")
    return 0 if pct >= th else 1


if __name__ == "__main__":
    sys.exit(main())

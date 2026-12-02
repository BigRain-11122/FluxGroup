# -*- coding: utf-8 -*-
"""m-b1-output · 每日日报（按势力叙事，≤100 字）"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
EVENTS = os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl")
REGIONS = os.path.join(ROOT, "modules", "m-w1-regions", "data", "regions.json")
PEOPLE = os.path.join(ROOT, "modules", "m-p1-resident", "data", "people.json")

ACT = {"build": "动工", "help": "搭手", "teach": "教人", "repair": "修好了",
       "weather": "挨着", "slip": "出了错", "breach": "没做到", "blackout": "断了电"}


def load(p, key, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f).get(key, default)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    events = []
    if os.path.exists(EVENTS):
        with open(EVENTS, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        events.append(json.loads(line))
                    except Exception:
                        pass
    if not events:
        print("第0天：还没有事情发生。")
        return 0

    day = max(e["day"] for e in events)
    if len(sys.argv) >= 3 and sys.argv[1] == "--day":
        day = int(sys.argv[2])
    today = [e for e in events if e["day"] == day]

    names = {r["id"]: r["name"] for r in load(REGIONS, "regions", [])}
    ppl = {p["id"]: p for p in load(PEOPLE, "people", [])}

    def who(e):
        p = ppl.get((e.get("actors") or [""])[0], {})
        return p.get("power") or names.get(e["region_id"], "某处")

    good = [e for e in today if not e["weights"]["cost"]]
    bad = [e for e in today if e["weights"]["cost"]]
    parts = []
    if good:
        parts.append(f"{who(good[0])}在{names.get(good[0]['region_id'],'某处')}{ACT.get(good[0]['type'],'做事')}")
    if len(good) > 1:
        parts.append(f"{who(good[1])}也{ACT.get(good[1]['type'],'动了')}")
    if bad:
        parts.append(f"{who(bad[0])}那边{ACT.get(bad[0]['type'],'出状况')}")
    if not parts:
        parts.append("这一天什么都没发生")

    print((f"第{day}天：" + "；".join(parts) + "。")[:100])
    return 0


if __name__ == "__main__":
    sys.exit(main())

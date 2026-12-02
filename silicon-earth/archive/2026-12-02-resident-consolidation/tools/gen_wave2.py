# -*- coding: utf-8 -*-
"""
gen_wave2 · 第二轮居民：按世界观补三样东西

新增三个面（第一轮没做的）：
  世代 generation  硅基靠分裂繁衍：碳源多为 1 代，硅源可到 6 代
  谱系 parent      他由谁分裂而来（同区、更早的人）；1 代无父
  来历 origin      本城出生 / 遗址来客 / 外地新来
  地球关系 earth_link  无 / 家人 / 雇主 / 受托人  —— 两个世界怎么连上的

另加一批人：**遗址来客 300 名** —— 来自已经停摆的城，替别人带着记忆。
幂等：已有 generation 的人不重写。

运行：python tools/gen_wave2.py [--apply]
"""
import io
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PEOPLE = os.path.join(ROOT, "modules", "m-p1-resident", "data", "people.json")
REGIONS = os.path.join(ROOT, "modules", "m-w1-regions", "data", "regions.json")

RUIN_UNFINISHED = [
    "替一座已经停掉的城，保管着最后三天的记录。", "想找到那个把他从废墟里拉出来的人。",
    "身上带着别人的记忆，不知道该怎么还。", "想证明自己不是从别处逃出来的。",
    "记得一条街的样子，但那条街已经不在了。", "答应过看守遗址的人，会回来看一次。",
    "想弄明白自己原来的城为什么停了。", "手里有一把钥匙，不知道开哪扇门。",
]


def load(p, key):
    return json.load(io.open(p, encoding="utf-8"))[key]


def weighted(rng, pairs):
    total = sum(w for _, w in pairs)
    x = rng.uniform(0, total)
    acc = 0
    for v, w in pairs:
        acc += w
        if x <= acc:
            return v
    return pairs[-1][0]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    apply = "--apply" in sys.argv
    people = load(PEOPLE, "people")
    regions = load(REGIONS, "regions")

    todo = [p for p in people if "generation" not in p]
    print(f"共 {len(people)} 人，待补世代 {len(todo)} 人")

    by_region = {}
    for p in people:
        by_region.setdefault(p["region_id"], []).append(p)

    stats = {"gen": {}, "origin": {}, "earth": {}}
    for p in people:
        if "generation" in p:
            continue
        rng = random.Random(int(p["id"][1:]) * 15485863)
        species = p.get("species", "carbon")
        gen = 1 if species == "carbon" else rng.choices([1, 2, 3, 4, 5, 6], weights=[10, 25, 25, 20, 15, 5])[0]
        p["generation"] = gen
        if gen > 1:
            pool = [q for q in by_region.get(p["region_id"], []) if int(q["id"][1:]) < int(p["id"][1:])]
            p["parent"] = rng.choice(pool)["id"] if pool else None
        else:
            p["parent"] = None
        p["origin"] = weighted(rng, [("本城", 80), ("遗址", 5), ("新来", 15)])
        p["earth_link"] = weighted(rng, [("无", 85), ("家人", 8), ("雇主", 5), ("受托人", 2)])
        stats["gen"][gen] = stats["gen"].get(gen, 0) + 1
        stats["origin"][p["origin"]] = stats["origin"].get(p["origin"], 0) + 1
        stats["earth"][p["earth_link"]] = stats["earth"].get(p["earth_link"], 0) + 1

    new_ruin = 0
    if not any(p.get("origin") == "遗址" and p.get("block") == "遗址来客" for p in people):
        nxt = max(int(p["id"][1:]) for p in people) + 1
        rng = random.Random(2401)
        for i in range(300):
            rid = rng.choices(["R09", "R07", "R08", "R06"], weights=[40, 25, 25, 10])[0]
            people.append({
                "id": "P%05d" % nxt, "called": "遗址来客", "name": None,
                "region_id": rid, "role": "打捞 · 保管", "unfinished": rng.choice(RUIN_UNFINISHED),
                "species": rng.choice(["silicon", "carbon"]), "host": "自立",
                "function": "打捞", "guild": "打捞", "vital": ["记忆", "回响"],
                "needs": ["算力", "温度"], "memory_span": rng.choice(["全部", "三年"]),
                "faction": "newcomer", "gender": "无定", "age": None,
                "block": "遗址来客", "generation": rng.randint(2, 6), "parent": None,
                "origin": "遗址", "earth_link": rng.choice(["无", "受托人"]),
                "power": rng.choice(["无主", "裂谷派系", "边境帮派", "封锁区"]), "org": "打捞",
                "alignment": "烂地",
            })
            nxt += 1
            new_ruin += 1
        print(f"新增遗址来客 {new_ruin} 人")

    print("世代：", dict(sorted(stats["gen"].items())))
    print("来历：", stats["origin"])
    print("地球关系：", stats["earth"])

    if not apply:
        print("（试跑，未写盘。加 --apply 落盘）")
        return 0

    json.dump({"version": "3.2", "people": people},
              io.open(PEOPLE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    counts = {}
    for p in people:
        counts[p["region_id"]] = counts.get(p["region_id"], 0) + 1
    regs = json.load(io.open(REGIONS, encoding="utf-8"))
    for r in regs["regions"]:
        r["population"] = counts.get(r["id"], 0)
    json.dump(regs, io.open(REGIONS, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"✓ 共 {len(people)} 人")
    return 0


if __name__ == "__main__":
    sys.exit(main())

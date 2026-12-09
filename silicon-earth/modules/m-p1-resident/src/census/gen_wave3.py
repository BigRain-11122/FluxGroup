# -*- coding: utf-8 -*-
"""
gen_wave3 · 第三波居民：按势力格局定向补人（B24）

问题（2026-12-04 实测）：12,661 人里烂地三区只有 99 / 117 / 148 人，
而住人区一家就 1.5k–3.4k——"烂地有三股势力"在数据上只是几个零头，撑不起叙事。

本脚本只做规则骨架（文本仍可后接本地模型）：
  1 烂地三区（R07/R08/R09）：每个在册势力补到 --per-badland 人（默认 120/区），势力内按组织摊开；
  2 住人区（R01–R06）：补 --home-add 人（默认 40/区），组织从本区既有组织里取，补"组织深度"；
  3 七面完整（族源/宿主/职能/体征/需求/记忆跨度/未了的事），世代/谱系/来历/地球关系照 wave2 口径；
  4 「未了的事」同区不重复（硬约束，机检）；id 续号；固定 seed 可复算；
  5 只写 people.json 与 regions.population，另留回执 data/census/wave3-<seed>.json。

用法：
  python modules/m-p1-resident/src/census/gen_wave3.py --dry-run
  python modules/m-p1-resident/src/census/gen_wave3.py --apply [--per-badland 120] [--home-add 40] [--seed 20261204]
"""
import collections
import io
import json
import os
import random
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, "..", ".."))
PEOPLE = os.path.join(MOD, "data", "people.json")
REGIONS = os.path.join(MOD, "modules", "..", "m-w1-regions", "data", "regions.json")
REGIONS = os.path.abspath(os.path.join(MOD, "..", "m-w1-regions", "data", "regions.json"))
RECEIPT_DIR = os.path.join(MOD, "data", "census")

BADLAND = ["R07", "R08", "R09"]
BADLAND_POWERS = ["封锁区", "裂谷派系", "边境帮派", "无主"]

# 势力 → 该势力在烂地里的组织池（与既有数据同风格：功能名，不是公司名）
ORGS = {
    "封锁区": ["关卡", "巡夜", "清查队", "封条组"],
    "裂谷派系": ["中间人", "中立电台", "修路队", "换货点"],
    "边境帮派": ["管活的", "管死的", "管记忆的", "渡口"],
    "无主": ["拾荒", "值夜", "看水", "扫街"],
}
ROLES = {
    "封锁区": [("查验", "关卡"), ("守夜", "巡夜"), ("登记", "清查队")],
    "裂谷派系": [("牵线", "中间人"), ("播报", "中立电台"), ("补路", "修路队")],
    "边境帮派": [("接人", "管活的"), ("收敛", "管死的"), ("存忆", "管记忆的")],
    "无主": [("拾荒", "拾荒"), ("值夜", "值夜"), ("看水", "看水")],
}
HOME_ROLE = {
    "协议方": [("解歧义", "译言"), ("定条款", "立约"), ("复核", "校对")],
    "产能方": [("排产", "车间"), ("修机", "机修"), ("进货", "库房")],
    "资本方": [("放账", "账房"), ("看货", "估价"), ("收租", "门房")],
    "能量方": [("值守", "电站"), ("并线", "配网"), ("巡检", "线路")],
    "法规方": [("立案", "庭前"), ("查档", "档案"), ("巡查", "街区")],
}
HOSTS = ["机源", "自立", "人源"]     # 契约枚举就这三个（world.schema person.host）
VITAL = [["感知", "协作"], ["记忆", "回响"], ["耐力", "专注"], ["感知", "耐力"]]
NEEDS = [["温度", "算力"], ["算力", "带宽"], ["陪伴", "温度"], ["带宽", "陪伴"]]
SPANS = [("三天", 30), ("三年", 35), ("全部", 20), ("记不住", 15)]
UNFINISHED = {
    "R07": ["想把封条下面那扇门弄清楚是谁封的。", "答应过一个人，清查那天不喊他的名字。",
            "想把自己记的那本名册还回去。", "想在关卡关掉之前，过一次不漏登记的路。",
            "记得有个人被带走了，想知道他后来去了哪。"],
    "R08": ["想把两边的价钱说成一样，说了三年没成。", "想找到那条没修完的路，接着修。",
            "电台还有一段录音没播出去。", "想弄明白自己为什么留在中间，不走任何一边。",
            "答应替一个人传话，传了半年还没传到。"],
    "R09": ["想把渡过河的人一个个数清楚。", "答应过替一个死人保管记忆，怕自己先忘。",
            "想找到那个把孩子留下就走的人。", "手里有一张旧船票，想还给原主。",
            "想把渡口的规矩写下来，让后来的人不用猜。"],
}
# 未了的事要"同区不重复"，五个基础句不够几百人用，所以按「起头 × 事 × 眼下的状态」组合，
# 组合空间上千；真撞满了才加一句中文序数，保证唯一且仍是人话。
UNF_HEAD = ["想", "答应过要", "一直想", "还惦记着要", "打算"]
UNF_TAIL = ["还没动手", "只跟一个人提过", "说了也没人接", "等了很久", "怕来不及",
            "被别的事压着", "夜里才想起来", "手上的活一停就想", "不敢跟人细说", "总差一步",
            "想完又放下", "一直没找到机会"]
CN_NUM = "一二三四五六七八九十"


def _combos(bases):
    """把「起头 × 事 × 眼下状态」全枚举出来（每区约 300 条），只挑没被用过的那个。
    不能用"随机撞 400 次"，撞不满就会掉进序数兜底，而序数会被下游模型抄进台词（实锚：'第七回'）。"""
    out = []
    for b in bases:
        core = b.rstrip("。")
        for h in ("想", "答应过要", "一直想", "还惦记着要", "打算"):
            for h0 in ("想", "答应过", "记得", "手里有"):
                if core.startswith(h0):
                    core = core[len(h0):]
                    break
            for t in UNF_TAIL:
                out.append("%s%s，%s。" % (h, core, t))
    return out


PLACES = ["关卡", "渡口", "电台", "库房", "旧机房", "水渠", "后街", "工棚", "账房", "巡夜棚"]
DETAILS = ["那本册子", "那把钥匙", "那封信", "那张票", "那台灯", "那段录音", "那个名字"]


def build_unfinished(rid, used, rng, home=False):
    bases = (HOME_UNFINISHED if home else UNFINISHED[rid])
    free = [c for c in _combos(bases) if c not in used]
    if free:
        pick = rng.choice(free)
        used.add(pick)
        return pick
    # 组合用完了（一个区超过三百人）：用地点 × 物件拼，仍是人话，且不带序数
    for _ in range(200):
        cand = "%s，在%s那边也提过%s。" % (rng.choice(bases).rstrip("。"), rng.choice(PLACES), rng.choice(DETAILS))
        if cand not in used:
            used.add(cand)
            return cand
    raise RuntimeError("unfinished 池耗尽：%s" % rid)
HOME_UNFINISHED = ["想把自己写的第一版东西收回来。", "答应过一个人，这事不往外说。",
                   "想把欠下的一次还清，还没找到机会。", "想把工位收拾干净，一直没收拾。",
                   "记得一件不该忘的事，正在找它落在哪。"]


def load(p, key):
    return json.load(io.open(p, encoding="utf-8"))[key]


def weighted(rng, pairs):
    total = sum(w for _, w in pairs)
    x = rng.uniform(0, total)
    acc = 0.0
    for v, w in pairs:
        acc += w
        if x <= acc:
            return v
    return pairs[-1][0]


def uniq_text(text, used, rng, tails):
    """同区不重复：先原句，撞了就在后面挂一个具体细节（仍是人话，不是模板编号）。"""
    if text not in used:
        used.add(text)
        return text
    for t in tails:
        cand = text[:-1] + "，%s。" % t
        if cand not in used:
            used.add(cand)
            return cand
    cand = text[:-1] + "，%s。" % rng.choice(tails)
    used.add(cand)
    return cand


def make_person(pid, rid, power, org, role, rng, used_text, home=False):
    fn, guild = role
    span = weighted(rng, SPANS)
    if span == "记不住":
        # 记不住的人：自己写不成长句，只能留一句"写下来"的提醒；仍然要区内唯一
        unf = build_unfinished(rid, used_text, rng, home=home)
        unf = "趁还记得，写下%s" % unf.rstrip("。")
    else:
        unf = build_unfinished(rid, used_text, rng, home=home)
    gen = rng.choices([1, 2, 3, 4, 5, 6], weights=[8, 22, 26, 22, 16, 6])[0] if rng.random() < 0.7 else 1
    return {
        "id": pid, "called": fn, "name": None, "region_id": rid,
        "role": "%s · %s" % (fn, guild), "unfinished": unf,
        "host": rng.choice(HOSTS), "function": fn, "guild": guild,
        "vital": list(rng.choice(VITAL)), "needs": list(rng.choice(NEEDS)),
        "memory_span": span, "species": weighted(rng, [("silicon", 72), ("carbon", 28)]),
        "power": power, "org": org, "alignment": "烂地" if rid in BADLAND else "核心",
        "generation": gen, "parent": None,
        "origin": weighted(rng, [("本城", 78), ("遗址", 7), ("新来", 15)]),
        "earth_link": weighted(rng, [("无", 86), ("家人", 7), ("雇主", 4), ("受托人", 3)]),
    }


def plan(people, regions, per_badland, home_add):
    """算这一波要补谁：烂地按势力摊平，住人区按本区既有组织补深度。返回 [(rid, power, org, n)]。"""
    by_region = collections.defaultdict(list)
    for p in people:
        by_region[p["region_id"]].append(p)
    out = []
    for rid in BADLAND:
        have = collections.Counter((p.get("power") or "无主") for p in by_region[rid])
        for power in BADLAND_POWERS:
            need = max(0, per_badland - have[power])
            if not need:
                continue
            orgs = ORGS[power]
            for i in range(need):
                out.append((rid, power, orgs[i % len(orgs)], 1))
    for r in regions:
        rid = r["id"]
        if rid in BADLAND or r.get("kind") != "home":
            continue
        pool = by_region[rid]
        if not pool:
            continue
        power = collections.Counter((p.get("power") or "?") for p in pool).most_common(1)[0][0]
        orgs = collections.Counter((p.get("org") or "?") for p in pool).most_common()
        if not orgs:
            continue
        for i in range(home_add):
            org = orgs[i % len(orgs)][0]
            out.append((rid, power, org, 1))
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    apply_ = "--apply" in argv
    per_badland = int(argv[argv.index("--per-badland") + 1]) if "--per-badland" in argv else 120
    home_add = int(argv[argv.index("--home-add") + 1]) if "--home-add" in argv else 40
    seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 20261204
    # 路径可覆盖：测试在临时副本里跑，不碰真实户籍
    people_p = argv[argv.index("--people") + 1] if "--people" in argv else PEOPLE
    regions_p = argv[argv.index("--regions") + 1] if "--regions" in argv else REGIONS

    people = load(people_p, "people")
    regions = load(regions_p, "regions")
    todo = plan(people, regions, per_badland, home_add)
    print("现有 %d 人；本波计划补 %d 人（烂地每势力到 %d，住人区每区 +%d）· seed=%d"
          % (len(people), len(todo), per_badland, home_add, seed))
    if not todo:
        print("没有要补的（都达标了）。")
        return 0

    nxt = max(int(p["id"][1:]) for p in people) + 1
    used = collections.defaultdict(set)
    for p in people:
        used[p["region_id"]].add(p.get("unfinished") or "")
    by_region_now = collections.defaultdict(list)
    for p in people:
        by_region_now[p["region_id"]].append(p)

    new_rows = []
    rng_master = random.Random(seed)
    for i, (rid, power, org, _n) in enumerate(todo):
        rng = random.Random(seed * 7919 + i)          # 每人一条独立种子：加人不改前面的人
        home = rid not in BADLAND
        roles = HOME_ROLE.get(power) or ROLES.get(power) or [("干活", org)]
        role = roles[rng.randrange(len(roles))]
        p = make_person("P%05d" % (nxt + i), rid, power, org, role, rng, used[rid], home=home)
        # 谱系：同区更早的人里挑一个（1 代无父）
        if p["generation"] > 1 and by_region_now[rid]:
            p["parent"] = rng.choice(by_region_now[rid])["id"]
        new_rows.append(p)

    stats = collections.Counter((r["region_id"], r["power"]) for r in new_rows)
    for k, v in sorted(stats.items()):
        print("  %s %s +%d" % (k[0], k[1], v))
    sample = new_rows[:3]
    for s in sample:
        print("  例：%s %s · %s · %s" % (s["id"], s["region_id"], s["role"], s["unfinished"]))
    if not apply_:
        print("（试跑，未写盘。加 --apply 落盘）")
        return 0

    people = people + new_rows
    json.dump({"version": "3.3", "people": people}, io.open(people_p, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    counts = collections.Counter(p["region_id"] for p in people)
    for r in regions:
        r["population"] = counts.get(r["id"], 0)
    json.dump({"version": "1.1", "regions": regions}, io.open(regions_p, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    os.makedirs(RECEIPT_DIR, exist_ok=True)
    receipt = os.path.join(RECEIPT_DIR, "wave3-%d.json" % seed)
    json.dump({"seed": seed, "per_badland": per_badland, "home_add": home_add,
               "added": len(new_rows), "total": len(people),
               "ids": [new_rows[0]["id"], new_rows[-1]["id"]], "by_region_power": {"%s|%s" % k: v for k, v in stats.items()}},
              io.open(receipt, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("✓ 共 %d 人；回执 %s" % (len(people), os.path.relpath(receipt, MOD)))
    # 户籍源在 data/regions/R0x.json，people.json 是派生产物：不写回源，下一次 setup/merge 会把人抹掉
    # （2026-12-05 实锚：wave3 只写 people.json，sim_test 的副本经 setup 后人口退回 12,661，事件里出现"不存在的 witness"）
    split = os.path.join(MOD, "cli.py")
    if os.path.exists(split):
        p = subprocess.run([sys.executable, split, "split", "--apply", "--yes"], cwd=MOD,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(("✓ 已把户籍写回源：" if p.returncode == 0 else "✗ 写回源失败（下一步 merge 会丢这批人）：")
              + ((p.stdout or p.stderr).strip().splitlines() or [""])[-1][:120])
    return 0


if __name__ == "__main__":
    sys.exit(main())

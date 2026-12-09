# -*- coding: utf-8 -*-
"""B24 验收：gen_wave3 按势力补人（临时副本里跑，不碰真实户籍）

判据：
  W1 烂地三区每个在册势力补到 --per-badland（不多不少）
  W2 住人区每区 +--home-add
  W3 新增人七面完整（族源/宿主/职能/体征/需求/记忆跨度/未了的事）+ id 唯一续号
  W4 「未了的事」同区不重复
  W5 固定 seed 可复算：同一输入跑两次，新增行逐字节一致
  W6 势力不越界：烂地只出现四个在册势力；地区人口回写正确
rc=0 全过 / 1 失败。
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
GEN = os.path.join(ROOT, "modules", "m-p1-resident", "src", "census", "gen_wave3.py")
BADLAND = ["R07", "R08", "R09"]
POWERS = ["封锁区", "裂谷派系", "边境帮派", "无主"]
ok = True


def check(c, m):
    global ok
    print(("PASS  " if c else "FAIL  ") + m)
    ok = ok and c


def jload(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def seed_env(tmp):
    """最小世界：烂地三区各 30 人（四个势力分摊），住人区一个区 100 人。"""
    people = []
    n = 1
    for rid in BADLAND:
        for i in range(30):
            people.append({"id": "P%05d" % n, "called": "干活", "name": None, "region_id": rid,
                           "role": "干活 · 值夜", "unfinished": "原有第 %d 条。" % i,
                           "host": "机源", "function": "干活", "guild": "值夜",
                           "vital": ["感知"], "needs": ["温度"], "memory_span": "三年",
                           "species": "silicon", "power": POWERS[i % 4], "org": "值夜",
                           "alignment": "烂地", "generation": 1, "parent": None,
                           "origin": "本城", "earth_link": "无"})
            n += 1
    for i in range(100):
        people.append({"id": "P%05d" % n, "called": "排产", "name": None, "region_id": "R02",
                       "role": "排产 · 车间", "unfinished": "原有住人区 %d。" % i,
                       "host": "工坊", "function": "排产", "guild": "车间",
                       "vital": ["耐力"], "needs": ["算力"], "memory_span": "三年",
                       "species": "silicon", "power": "产能方", "org": "车间",
                       "alignment": "核心", "generation": 1, "parent": None,
                       "origin": "本城", "earth_link": "无"})
        n += 1
    regions = [{"id": r, "name": r, "kind": "badland" if r in BADLAND else "home", "population": 0, "note": ""}
               for r in BADLAND + ["R02"]]
    pp = os.path.join(tmp, "people.json")
    rp = os.path.join(tmp, "regions.json")
    json.dump({"version": "3.2", "people": people}, open(pp, "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"version": "1.0", "regions": regions}, open(rp, "w", encoding="utf-8"), ensure_ascii=False)
    return pp, rp


def run(pp, rp, tmp, *extra):
    cmd = [sys.executable, GEN, "--apply", "--per-badland", "60", "--home-add", "10",
           "--seed", "20261204", "--people", pp, "--regions", rp] + list(extra)
    return subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, encoding="utf-8", errors="replace")


tmp = tempfile.mkdtemp(prefix="wave3-")
pp, rp = seed_env(tmp)
before = jload(pp)["people"]
p = run(pp, rp, tmp)
check(p.returncode == 0, "生成器 rc=0（" + (p.stdout or p.stderr).strip().splitlines()[-1][:60] + "）")
after = jload(pp)["people"]
new = after[len(before):]

# W1/W2 数量
import collections
cnt = collections.Counter((x["region_id"], x["power"]) for x in new)
tot = collections.Counter((x["region_id"], x["power"]) for x in after)
check(all(tot[(r, pw)] == 60 for r in BADLAND for pw in POWERS),
      "烂地每区每势力补到 60（补入 %s）" % dict(cnt))
check(cnt[("R02", "产能方")] == 10, "住人区 +10（R02=%d）" % cnt[("R02", "产能方")])

# W3 七面 + id
need = {"species", "host", "function", "guild", "vital", "needs", "memory_span", "unfinished"}
check(all(need <= set(x) for x in new), "七面字段齐全（%d 人）" % len(new))
ids = [x["id"] for x in after]
check(len(ids) == len(set(ids)) and ids == sorted(ids), "id 唯一且续号（%s…%s）" % (ids[0], ids[-1]))

# W4 同区未了的事不重复
dup = {}
for rid in set(x["region_id"] for x in after):
    texts = [x["unfinished"] for x in after if x["region_id"] == rid]
    if len(texts) != len(set(texts)):
        dup[rid] = len(texts) - len(set(texts))
check(not dup, "未了的事同区不重复（重复区：%s）" % (dup or "无"))

# W6 势力不越界 + 人口回写
bad = [(x["region_id"], x["power"]) for x in new if x["region_id"] in BADLAND and x["power"] not in POWERS]
check(not bad, "烂地不出现名单外势力")
regs = jload(rp)["regions"]
check(all(r["population"] == sum(1 for x in after if x["region_id"] == r["id"]) for r in regs), "地区人口回写正确")

# W5 可复算：同一输入再跑一遍
tmp2 = tempfile.mkdtemp(prefix="wave3b-")
pp2, rp2 = seed_env(tmp2)
run(pp2, rp2, tmp2)
new2 = jload(pp2)["people"][len(before):]
same = [json.dumps(x, ensure_ascii=False, sort_keys=True) for x in new] == \
       [json.dumps(x, ensure_ascii=False, sort_keys=True) for x in new2]
check(same, "固定 seed 两次生成逐字节一致（%d 行）" % len(new))

shutil.rmtree(tmp, ignore_errors=True)
shutil.rmtree(tmp2, ignore_errors=True)
print("\n结论：" + ("全部通过" if ok else "有失败"))
sys.exit(0 if ok else 1)

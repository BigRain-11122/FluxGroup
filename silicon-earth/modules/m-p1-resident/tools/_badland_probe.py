# -*- coding: utf-8 -*-
"""FAC-07 临时探针：算烂地四势力行为签名两两可区分度。跑完即删。

口径 D(A,B)=TVD(同一批标准人群分别套 A/B 的 profile 跑 evaluate 的行为分布)，
控制人口构成，差异纯粹来自 profile 数值。同时算真实人群分布两两 TVD 作对照。
"""
import copy
import importlib.util
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
SE = os.path.abspath(os.path.join(MOD, "..", ".."))
spec = importlib.util.spec_from_file_location("agent_core", os.path.join(MOD, "src", "cognition", "agent_core.py"))
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)
spec2 = importlib.util.spec_from_file_location("faction_signature", os.path.join(HERE, "faction_signature.py"))
fs = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(fs)

people, memories, bonds, events, day, regions, profiles, alt = fs.load_world()
BAD = ["封锁区", "裂谷派系", "边境帮派", "无主"]


def dist_for_profile(faction, sample_people=None):
    """让所有居民都套 faction 的 profile，跑 evaluate，返回行为分布。"""
    p = copy.deepcopy(profiles)
    target = p["profiles"][faction]
    for f in p["profiles"]:
        p["profiles"][f] = copy.deepcopy(target)
    pp = sample_people or people
    out = core.evaluate(pp, memories, bonds, events, day, regions, p, len(pp))
    return out["distribution"]


def real_dist(faction):
    return fs.signatures({})[0]["by_faction"].get(faction, {})  # 占位，下面单独算


# 真实人群分布（用一次 evaluate）
real = core.evaluate(people, memories, bonds, events, day, regions, profiles, len(people))
print("=== 真实人群行为分布两两 TVD（含人口构成差异）===")
for i in range(len(BAD)):
    for j in range(i + 1, len(BAD)):
        a, b = BAD[i], BAD[j]
        d = fs.tvd(real["by_faction"].get(a, {}), real["by_faction"].get(b, {}))
        print("  %-6s vs %-6s TVD=%.4f" % (a, b, d))

# 标准人群：取烂地四势力全部居民（控制为同一批人）
standard = {pid: p for pid, p in people.items() if p.get("power") in BAD}
print("\n标准人群 %d 人（烂地四势力全取），同一批人套不同 profile：" % len(standard))
dists = {}
for f in BAD:
    dists[f] = dist_for_profile(f, standard)
    print("  %-6s %s" % (f, dict(sorted(dists[f].items()))))

print("\n=== 纯 profile 两两可区分度 D(A,B)=TVD ===")
mind = (9, None)
for i in range(len(BAD)):
    for j in range(i + 1, len(BAD)):
        a, b = BAD[i], BAD[j]
        d = fs.tvd(dists[a], dists[b])
        if d < mind[0]:
            mind = (d, (a, b))
        print("  %-6s vs %-6s D=%.4f" % (a, b, d))
print("最小差值：%.4f（%s）" % mind)

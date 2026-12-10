# -*- coding: utf-8 -*-
"""FAC-07 临时：搜索能同时让边境帮派 vs 其余三势力都可区分的旋钮组合。跑完即删。"""
import copy
import importlib.util
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location("agent_core", os.path.join(MOD, "src", "cognition", "agent_core.py"))
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)
spec2 = importlib.util.spec_from_file_location("faction_signature", os.path.join(HERE, "faction_signature.py"))
fs = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(fs)
spec3 = importlib.util.spec_from_file_location("badland_distinction", os.path.join(HERE, "badland_distinction.py"))
bd = importlib.util.module_from_spec(spec3)
spec3.loader.exec_module(bd)

standard, memories, bonds, events, day, regions, orig = bd.load_standard()


def minD(profiles):
    dists = {f: bd.dist_for(f, profiles, standard, memories, bonds, events, day, regions) for f in bd.BAD}
    pairs = [(a, b, fs.tvd(dists[a], dists[b])) for i, a in enumerate(bd.BAD) for b in bd.BAD[i + 1:]]
    return min(pairs, key=lambda x: x[2]), pairs


# 边境帮派当前 goal=0.5（已改）。基线
m, pairs = minD(orig)
print("当前 goal=0.5 最小 D=%.4f（%s vs %s）" % (m[2], m[0], m[1]))
for a, b, d in pairs:
    if "边境帮派" in (a, b):
        print("   %s vs %s = %.4f" % (a, b, d))

# 搜索：边境帮派 goal 在 [0.5..1.2] × needs/street_base 组合，找最小 D 最大者
best = (-1, None)
for goal in (0.5, 0.7, 0.9, 1.1, 1.2):
    for needs in (0.6, 0.8, 1.0, 1.5, 2.0):
        for sb in (None, 0.18, 0.26, 0.4):
            p = copy.deepcopy(orig)
            p["profiles"]["边境帮派"]["weights"]["goal"] = goal
            p["profiles"]["边境帮派"]["weights"]["needs"] = needs
            if sb is not None:
                p["profiles"]["边境帮派"]["street_base"] = sb
            m, _ = minD(p)
            if m[2] > best[0]:
                best = (m[2], (goal, needs, sb, m[0], m[1]))
print("\n最优：最小D=%.4f  goal=%s needs=%s street_base=%s  瓶颈对=%s vs %s" % (best[0], *best[1]))

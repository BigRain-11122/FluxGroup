# -*- coding: utf-8 -*-
"""FAC-07 临时探针：负控证明 D 度量可打红 + 找能让边境帮派/无主可区分的旋钮。跑完即删。"""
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

people, memories, bonds, events, day, regions, profiles, alt = fs.load_world()
standard = {pid: p for pid, p in people.items() if p.get("power") in {"封锁区", "裂谷派系", "边境帮派", "无主"}}


def dist_for(faction, profiles_override=None):
    p = copy.deepcopy(profiles_override or profiles)
    target = p["profiles"][faction]
    for f in p["profiles"]:
        p["profiles"][f] = copy.deepcopy(target)
    return core.evaluate(standard, memories, bonds, events, day, regions, p, len(standard))["distribution"]


D_border_owner = fs.tvd(dist_for("边境帮派"), dist_for("无主"))
print("基线 边境帮派vs无主 D=%.4f" % D_border_owner)

# 负控：同 profile → D=0（度量非恒正）；完全相同分布 → TVD=0
p_same = copy.deepcopy(profiles)
p_same["profiles"]["无主"] = copy.deepcopy(p_same["profiles"]["边境帮派"])
D_same = fs.tvd(dist_for("边境帮派", p_same), dist_for("无主", p_same))
print("负控：无主profile换成边境帮派后 D=%.4f（应为0）" % D_same)

# 找旋钮：对边境帮派加 street_base（让它在烂地在修时 attend_street 与无主拉开）
for sb in (0.18, 0.26, 0.4, 0.6):
    p = copy.deepcopy(profiles)
    p["profiles"]["边境帮派"]["street_base"] = sb
    d = fs.tvd(dist_for("边境帮派", p), dist_for("无主"))
    print("边境帮派 street_base=%.2f → D=%.4f" % (sb, d))

# 旋钮2：改 needs 权重让 recharge 与无主拉开
for nv in (0.6, 1.4, 2.0):
    p = copy.deepcopy(profiles)
    p["profiles"]["边境帮派"]["weights"]["needs"] = nv
    d = fs.tvd(dist_for("边境帮派", p), dist_for("无主"))
    print("边境帮派 needs=%.2f → D=%.4f" % (nv, d))

# 旋钮3：改 goal 让 unfinished 比例拉开
for gv in (0.5, 0.7, 1.6, 2.0):
    p = copy.deepcopy(profiles)
    p["profiles"]["边境帮派"]["weights"]["goal"] = gv
    d = fs.tvd(dist_for("边境帮派", p), dist_for("无主"))
    print("边境帮派 goal=%.2f → D=%.4f" % (gv, d))

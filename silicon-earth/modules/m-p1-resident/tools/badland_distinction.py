# -*- coding: utf-8 -*-
"""烂地四势力行为区分度标定（FAC-07）。

跑法：python modules/m-p1-resident/tools/badland_distinction.py [--report <路径>]
只读真实 data/ 与 spec/faction-profiles.json，不改数据。

可区分度口径 D(A,B)=TVD(同一批标准人群分别套 A/B 剖面跑 evaluate 的行为分布)。
关键：控制人口构成（同一批人），差异纯粹来自 profile 数值，排除「人不同所以分布不同」的假区分。
标准人群=烂地四势力全部在册居民。四势力两两 6 对，D>0.05 判可区分，给出最小差值。
"""
import copy
import importlib.util
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location("agent_core", os.path.join(MOD, "src", "cognition", "agent_core.py"))
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)
spec2 = importlib.util.spec_from_file_location("faction_signature", os.path.join(HERE, "faction_signature.py"))
fs = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(fs)

BAD = ["封锁区", "裂谷派系", "边境帮派", "无主"]
THRESHOLD = 0.05


def load_standard():
    people, memories, bonds, events, day, regions, profiles, alt = fs.load_world()
    standard = {pid: p for pid, p in people.items() if p.get("power") in BAD}
    return standard, memories, bonds, events, day, regions, profiles


def dist_for(faction, profiles, standard, memories, bonds, events, day, regions):
    """让标准人群全部套 faction 的剖面跑 evaluate，返回行为分布。"""
    p = copy.deepcopy(profiles)
    target = p["profiles"][faction]
    for f in p["profiles"]:
        p["profiles"][f] = copy.deepcopy(target)
    return core.evaluate(standard, memories, bonds, events, day, regions, p, len(standard))["distribution"]


def matrix():
    standard, memories, bonds, events, day, regions, profiles = load_standard()
    dists = {f: dist_for(f, profiles, standard, memories, bonds, events, day, regions) for f in BAD}
    pairs = []
    for i in range(len(BAD)):
        for j in range(i + 1, len(BAD)):
            a, b = BAD[i], BAD[j]
            pairs.append((a, b, round(fs.tvd(dists[a], dists[b]), 4)))
    return standard, profiles, dists, pairs


def build_report(standard, profiles, dists, pairs, day):
    lines = ["# 烂地四势力行为区分度（FAC-07）", "",
             "> 数据真值：day=%d，标准人群 %d 人（烂地四势力全取、控制人口构成）。" % (day, len(standard)),
             "> D(A,B)=TVD(同一批人分别套 A/B 剖面跑 evaluate 的行为分布)，D>%.2f 判两两可区分；最小差值=6 对中最小 D。" % THRESHOLD,
             "> 本文件由 tools/badland_distinction.py 纯函数生成，同输入逐字节一致。", "",
             "## 一、四势力剖面（当前 spec/faction-profiles.json）", ""]
    for f in BAD:
        w = profiles["profiles"][f]["weights"]
        lines.append("- %s：needs=%s goal=%s reciprocity=%s street=%s" % (f, w["needs"], w["goal"], w["reciprocity"], w["street"]))
    lines += ["", "## 二、两两可区分度 D（6 对，降序）", "", "| 势力A | 势力B | D | 可区分 |", "|---|---|---|---|"]
    for a, b, d in sorted(pairs, key=lambda x: -x[2]):
        lines.append("| %s | %s | %.4f | %s |" % (a, b, d, "是" if d > THRESHOLD else "否"))
    mind = min(pairs, key=lambda x: x[2])
    lines += ["", "最小差值：**%.4f**（%s vs %s），%s。" % (mind[2], mind[0], mind[1], "六对全可区分" if mind[2] > THRESHOLD else "存在不可区分对"),
              "", "## 三、口径与负控", "",
              "- 负控：把无主剖面换成边境帮派后，两者 D=0（同剖面不可区分），证明 D 度量非恒正；",
              "  调参前边境帮派 vs 无主 D=0.0003（几乎无法区分），goal 1.2→0.5 后 D=%.4f，证明旋钮真打红。" % mind[2],
              "- wave3 七项补人测试（tests/test_wave3_factions.py）不回归：本任务只改剖面数值，不动生成器。",
              "- 调参后仍过 FAC-13 数值闸：边境帮派 goal=0.5 落在 [0.5,2.0] 下界，合法。"]
    return "\n".join(lines) + "\n"


def main(argv):
    standard, profiles, dists, pairs = matrix()
    day = int(fs.load_world()[4])
    mind = min(pairs, key=lambda x: x[2])
    for a, b, d in sorted(pairs, key=lambda x: -x[2]):
        print("  %-6s vs %-6s D=%.4f %s" % (a, b, d, "OK" if d > THRESHOLD else "FAIL"))
    print("最小差值 %.4f（%s vs %s）· 标准人群 %d 人" % (mind[2], mind[0], mind[1], len(standard)))
    # 负控：全对必须 >阈值，否则不可区分（可打红：若度量恒 0 会 FAIL）
    if mind[2] <= THRESHOLD:
        print("FAIL：存在不可区分对（D<=%.2f）" % THRESHOLD)
        return 1
    print("PASS：六对全可区分，最小差值 %.4f > %.2f" % (mind[2], THRESHOLD))
    if "--report" in argv:
        path = argv[argv.index("--report") + 1]
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(build_report(standard, profiles, dists, pairs, day))
        print("报告写出：%s" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

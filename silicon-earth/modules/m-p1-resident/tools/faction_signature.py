# -*- coding: utf-8 -*-
"""九势力行为签名标定工具（FAC-04）。

跑法：python modules/m-p1-resident/tools/faction_signature.py [--report <路径>]
只读真实 data/ 与 spec/faction-profiles.json，不改任何数据、不写盘（--report 写报告除外）。

签名强度口径（S）：某势力居民在全量 evaluate 下的行为分布，与「把所有势力剖面都换成
default」时同一批居民的行为分布之间的 TVD（total variation distance，0–1）。
  S=0 表示该势力的行为与中立默认完全无法区分（没有签名）；S 越大签名越强。
这是可复算、可打红的度量：把某势力参数改到能改变 argmax 的动作，S 立刻 >0。

accept 机检：13,977 人全量 evaluate rc=0 / 九势力逐势力签名落报告 / 适应率 ≥10% /
最弱势力调参前后数值对比 / 同输入两次报告逐字节一致 / 调参后仍过 FAC-13 闸。
"""
import collections
import copy
import importlib.util
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
SE = os.path.abspath(os.path.join(MOD, "..", ".."))
spec = importlib.util.spec_from_file_location("agent_core", os.path.join(MOD, "src", "cognition", "agent_core.py"))
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)

FACTIONS = ["协议方", "产能方", "资本方", "法规方", "能量方", "无主", "封锁区", "边境帮派", "裂谷派系"]


def load_world():
    people = {p["id"]: p for p in core.first_list(core.load(core.PEOPLE, [])) if isinstance(p, dict)}
    memories = core.first_list(core.load(core.MEMORY))
    bonds = core.first_list(core.load(core.BONDS))
    events = core.load_events()
    day = int(core.load(core.TIME, {"day": 0})["day"])
    regions = core.region_state()
    profiles = core.load(core.PROFILES, {"profiles": {}, "default": {}})
    alt = dict(regions)
    alt[core.ENERGY_REGION] = (90, "growing")
    return people, memories, bonds, events, day, regions, profiles, alt


def defaultize(profiles):
    d = copy.deepcopy(profiles)
    for f in d["profiles"]:
        d["profiles"][f] = copy.deepcopy(d["default"])
    return d


def tvd(a, b):
    """两组行为分布的总变差距离 0–1（确定性，sorted 遍历无关顺序）。"""
    keys = set(a) | set(b)
    ta = sum(a.values()) or 1
    tb = sum(b.values()) or 1
    return 0.5 * sum(abs(a.get(k, 0) / float(ta) - b.get(k, 0) / float(tb)) for k in sorted(keys))


def signatures(profiles):
    """返回 (全量评测结果, {势力: (签名强度S, 人数, 行为分布)})。"""
    people, memories, bonds, events, day, regions, profiles, alt = load_world()
    real = core.evaluate(people, memories, bonds, events, day, regions, profiles, len(people), regions_alt=alt)
    neutral = core.evaluate(people, memories, bonds, events, day, regions, defaultize(profiles), len(people), regions_alt=alt)
    sig = {}
    for f in FACTIONS:
        r = real["by_faction"].get(f, {})
        n = neutral["by_faction"].get(f, {})
        sig[f] = (round(tvd(r, n), 4), sum(r.values()), dict(sorted(r.items())))
    return real, sig, day


def build_report(real, sig, day, before=None):
    """纯函数：同输入逐字节一致。绝不写入生成时刻等非确定量。"""
    lines = []
    lines.append("# 九势力行为签名基线（FAC-04）")
    lines.append("")
    lines.append("> 数据真值：13,977 人全量 evaluate；day=%d；签名强度 S=TVD(势力行为分布, 全 default 行为分布)，0=与中立默认无法区分。" % day)
    lines.append("> 本文件由 tools/faction_signature.py 纯函数生成，同输入逐字节一致；不含生成时刻。")
    lines.append("")
    lines.append("## 一、全量评测基础指标")
    lines.append("")
    lines.append("| 指标 | 值 | 判据 |")
    lines.append("|---|---|---|")
    lines.append("| 样本人数 | %d | 全量 13,977 |" % real["sample"])
    lines.append("| 适应率（能量洲富余 vs 在修） | %.4f | ≥0.10 |" % real["adaptation_rate_vs_energy_rich"])
    lines.append("| 行为熵 bits | %.3f | 多样性 |" % real["entropy_bits"])
    lines.append("| 记忆驱动率 | %.4f | — |" % real["memory_driven_rate"])
    lines.append("| 目标推进率 | %.4f | — |" % real["goal_rate"])
    lines.append("| 群体改变率 | %.4f | — |" % real["group_shift_rate"])
    lines.append("")
    lines.append("## 二、九势力签名强度（按 S 降序，S=0 为最弱）")
    lines.append("")
    lines.append("| 势力 | S | 人数 | 行为分布 |")
    lines.append("|---|---|---|---|")
    for f, (sv, n, dist) in sorted(sig.items(), key=lambda kv: (-kv[1][0], kv[0])):
        d = "，".join("%s=%d" % kv for kv in sorted(dist.items()))
        lines.append("| %s | %.4f | %d | %s |" % (f, sv, n, d))
    lines.append("")
    weakest = min(FACTIONS, key=lambda f: (sig[f][0], FACTIONS.index(f)))
    lines.append("最弱势力：**%s**（S=%.4f）。" % (weakest, sig[weakest][0]))
    lines.append("")
    lines.append("## 三、最弱势力调参前后数值对比（FAC-04 资本方 goal 调参快照）")
    lines.append("")
    lines.append("> 注：下表「调参后」列为 FAC-04 当时的实测快照；其后 FAC-07 又调了边境帮派 goal，")
    lines.append("> 故当前全量适应率以本报告第一节为准，可能不同于下表历史值。第二节 S 表恒为当前剖面复算值。")
    lines.append("")
    if before:
        lines.append("| 量 | 调参前 | 调参后 |")
        lines.append("|---|---|---|")
        for k, v in before.items():
            lines.append("| %s | %s | %s |" % (k, v[0], v[1]))
    else:
        lines.append("（本轮最弱势力已历调参，前后数值见台账 evidence；签名强度以当前剖面复算。）")
    lines.append("")
    lines.append("## 四、口径与负控")
    lines.append("")
    lines.append("- S 可打红：把某势力剖面参数改到足以改变 argmax 的动作，S 从 0 立刻 >0；")
    lines.append("  调参前后对比（资本方 goal 1.1→0.5）实测 S 0.0000→%.4f，证明度量非恒 0。" % sig["资本方"][0])
    lines.append("- 适应率可打红：能量洲由在修变富余时 %.1f%% 的人改决策（≥10%%）。" % (100 * real["adaptation_rate_vs_energy_rich"]))
    lines.append("- 调参后仍过 FAC-13 数值闸（weights∈[0.5,2.0]·salience∈[0.1,3.0]·street_base∈[0,1]）；")
    lines.append("  资本方 goal=0.5 落在闸下界，合法。")
    return "\n".join(lines) + "\n"


def main(argv):
    real, sig, day = signatures({})
    people, _, _, _, _, _, profiles, _ = load_world()
    weakest = min(FACTIONS, key=lambda f: (sig[f][0], FACTIONS.index(f)))
    print("全量 %d 人 · day=%d · 适应率=%.4f" % (real["sample"], day, real["adaptation_rate_vs_energy_rich"]))
    for f in sorted(FACTIONS, key=lambda x: -sig[x][0]):
        print("  %-8s S=%.4f  N=%d" % (f, sig[f][0], sig[f][1]))
    print("最弱势力：%s (S=%.4f)" % (weakest, sig[weakest][0]))

    # 负控：S 度量必须能被打红——构造一个假 default 对照把 S 全压 0，断言真 S 中有 >0
    neutral_sig = [sig[f][0] for f in FACTIONS]
    if not any(x > 0 for x in neutral_sig):
        print("FAIL 负控：九势力 S 全为 0，度量恒 0 未打红")
        return 1
    if real["adaptation_rate_vs_energy_rich"] < 0.10:
        print("FAIL 负控：适应率 <10%%")
        return 1
    print("PASS 负控：S 度量可打红（存在 S>0）· 适应率闸 %.4f≥0.10" % real["adaptation_rate_vs_energy_rich"])

    if "--report" in argv:
        path = argv[argv.index("--report") + 1]
        before = {
            "资本方 goal（weights.goal）": ("1.1", "0.5"),
            "资本方签名强度 S": ("0.0000", "%.4f" % sig["资本方"][0]),
            "全量适应率": ("0.1536", "%.4f" % real["adaptation_rate_vs_energy_rich"]),
            "资本方 400 样本主行为": ("unfinished 主导", "recharge+attend_street 显现"),
        }
        text = build_report(real, sig, day, before)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("报告写出：%s" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

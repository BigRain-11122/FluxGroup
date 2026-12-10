# -*- coding: utf-8 -*-
"""T18 verify · 居民认知核心 v1.1（状态化驱力 + 势力剖面 + 效用评估；AGENT-ARCHITECTURE v1 §四）

九项：确定性 · 无全知 · 硬约束×5 · 多样性 · 目标推进 · 稀缺 · 事件驱动驱力（断电↑/受助↓）· 势力签名 · 适应率。rc=0 全过 / 1 失败。
追加（S1 收尾 + S2，feat/rel-groups，见文件末尾 11–14 节）：检索分排序 · 反思触发 · 信任/名声 · 群体影响。"""
import collections
import importlib.util
import json as _json
import math
import os
import sys


def json_dumps(x):
    return _json.dumps(x, ensure_ascii=False)

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, ".."))
spec = importlib.util.spec_from_file_location("agent_core", os.path.join(MOD, "src", "cognition", "agent_core.py"))
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)

ok = True


def check(cond, msg):
    global ok
    print(("PASS  " if cond else "FAIL  ") + msg)
    ok = ok and cond


people = {p["id"]: p for p in core.first_list(core.load(core.PEOPLE, [])) if isinstance(p, dict)}
memories, bonds = core.first_list(core.load(core.MEMORY)), core.first_list(core.load(core.BONDS))
profiles = core.load(core.PROFILES, {"profiles": {}, "default": {}})
events = core.load_events()
day = int(core.load(core.TIME, {"day": 0})["day"])
regions = core.region_state()
some = next(iter(sorted(people)))

# 1 确定性
p = people[some]
m1, b1, e1 = core.context(p, memories, bonds, events, day)
r1, r2 = core.decide(p, m1, b1, day, regions, e1, profiles), core.decide(p, m1, b1, day, regions, e1, profiles)
check(r1 == r2, "同一输入两次决策完全相同（%s）" % r1["action"])

# 2 无全知
foreign = m1 + [{"person_id": "P9999", "kind": "lost", "unrecognized": "P0001"}, {"person_id": "P9998", "kind": "lost"}]
check(core.decide(p, foreign, b1, day, regions, e1, profiles) == r1, "塞入他人记忆后决策不变")

# 3 硬约束
base = {"id": "PX", "needs": [], "memory_span": "三年", "region_id": "R01", "alignment": "核心", "power": "协议方"}
check(core.decide(base, [{"person_id": "PX", "kind": "lost", "unrecognized": "P1"}], [], day, regions, [], profiles)["action"] == "find_unrecognized", "丢过记忆且认不出谁 → 去找")
check(core.decide(base, [{"person_id": "PX", "kind": "lost"}], [], day, regions, [], profiles)["action"] == "vague_loss", "丢了但说不出谁 → 翻记录")
check(core.decide(dict(base, memory_span="记不住"), [], [], day, regions, [], profiles)["action"] == "write_down", "记不住 → 先写下来")
check(core.decide(base, [], [{"a": "P1", "b": "PX", "helped": 1, "last_day": day - 3}], day, regions, [], profiles)["action"] == "repay", "近 30 天受过好处 → 去还")
check(core.decide(base, [], [{"a": "P1", "b": "PX", "helped": 1, "last_day": day - 40}], day, regions, [], profiles)["action"] != "repay", "40 天前的好处不再构成债务")

# 4 多样性（真实 300 人）
dist = collections.Counter()
for pid in sorted(people)[:300]:
    q = people[pid]
    mm, bb, ee = core.context(q, memories, bonds, events, day)
    dist[core.decide(q, mm, bb, day, regions, ee, profiles)["action"]] += 1
tot = sum(dist.values())
ent = -sum((c / tot) * math.log2(c / tot) for c in dist.values())
check(len(dist) >= 3 and ent >= 0.8, "300 人 ≥3 种动作（%d 种），熵 %.2f bit ≥ 0.8" % (len(dist), ent))

# 5 目标推进
g0 = core.decide(base, [], [], day, regions, [], profiles)
g5 = core.decide(dict(base, unfinished_progress=5), [], [], day, regions, [], profiles)
check(g0["action"] == "unfinished" and g5["action"] == "unfinished" and g5["scores"]["unfinished"] > g0["scores"]["unfinished"], "无缺口者走未了的事，进度越高效用越高")

# 6 稀缺
need = dict(base, needs=["算力"])
rich = dict(regions, R04=(90, "growing"))
poor = dict(regions, R04=(60, "repairing"))
check(core.decide(need, [], [], day, poor, [], profiles)["scores"]["recharge"] > core.decide(need, [], [], day, rich, [], profiles)["scores"]["recharge"], "能量洲在修时 recharge 效用上升")

# 7 事件驱动驱力：断电↑ / 受助↓（同一个人，只改本区近 7 天事件）
calm = core.decide(need, [], [], day, rich, [], profiles)
black = core.decide(need, [], [], day, rich, [{"type": "blackout", "region_id": "R01", "day": day - 1}], profiles)
check(black["drives"]["算力"] > calm["drives"]["算力"], "近 7 天本区断电 → 算力缺口 %.2f > %.2f" % (black["drives"]["算力"], calm["drives"]["算力"]))
lonely = dict(base, needs=["陪伴"])
helped = core.decide(lonely, [], [], day, rich, [{"type": "help", "region_id": "R01", "day": day - 1}], profiles)
check(helped["drives"]["陪伴"] < core.decide(lonely, [], [], day, rich, [], profiles)["drives"]["陪伴"], "近 7 天本区有互助 → 陪伴缺口下降")

# 8 势力签名：能量方对算力缺口比协议方更敏感（同需求、同事件）
en = core.decide(dict(need, power="能量方"), [], [], day, poor, [{"type": "blackout", "region_id": "R01", "day": day - 1}], profiles)
pr = core.decide(dict(need, power="协议方"), [], [], day, poor, [{"type": "blackout", "region_id": "R01", "day": day - 1}], profiles)
check(en["scores"]["recharge"] > pr["scores"]["recharge"], "同一断电：能量方 recharge 效用 %.3f > 协议方 %.3f" % (en["scores"]["recharge"], pr["scores"]["recharge"]))

# 9 适应率：能量洲富余 vs 在修，≥10% 的人决策改变
out = core.evaluate(people, memories, bonds, events, day, regions, profiles, 400, regions_alt=rich)
check(out["adaptation_rate_vs_energy_rich"] is not None and out["adaptation_rate_vs_energy_rich"] >= 0.10,
      "能量洲由在修变富余 → %.0f%% 的人改变决策（≥10%%）" % (100 * out["adaptation_rate_vs_energy_rich"]))

print("分布（400 人）：" + "，".join("%s=%d" % kv for kv in sorted(collections.Counter(out["distribution"]).items())))
print("按势力：" + json_dumps(out["by_faction"]))

# 10 记忆可见性：跨度之外的记忆不驱动决策（看不见、没删）
mspec = importlib.util.spec_from_file_location("memory_sys", os.path.join(MOD, "src", "cognition", "memory_sys.py"))
msys = importlib.util.module_from_spec(mspec)
mspec.loader.exec_module(msys)
old_lost = [{"person_id": "PX", "kind": "lost", "unrecognized": "P1", "day": day - 10}]
vis3, hidden3 = msys.visible_memories(dict(base, memory_span="三天"), old_lost, day)
check(hidden3 == 1 and vis3 == [], "三天跨度：10 天前的丢失已看不见（但没删）")
check(core.decide(dict(base, memory_span="三天"), old_lost, [], day, regions, [], profiles)["action"] != "find_unrecognized", "忘掉的丢失不再驱动「去找」")
check(core.decide(dict(base, memory_span="全部"), old_lost, [], day, regions, [], profiles)["action"] == "find_unrecognized", "全部跨度：10 天前的丢失仍驱动「去找」")
wm = msys.working_memory(dict(base, unfinished="x"), old_lost, day)
check(wm["top"][0]["salience"] >= 0.9 and wm["hidden"] == 0, "工作记忆：丢失类显著性最高（%.1f）" % wm["top"][0]["salience"])
# ===== 追加 · S1 收尾 + S2（feat/rel-groups）：11 检索分 · 12 反思触发 · 13 信任/名声 · 14 群体影响 =====
sspec = importlib.util.spec_from_file_location("social", os.path.join(MOD, "src", "cognition", "social.py"))
soc = importlib.util.module_from_spec(sspec)
sspec.loader.exec_module(soc)
calm = dict(regions, R04=(90, "growing"))      # 能量洲富余：排除稀缺项的干扰

# 11 检索分（GA 三元：新近度 + 重要度 + 相关性，等权；小时级指数项权重 0）
fresh = {"person_id": "PX", "kind": "kept", "day": day}
stale = {"person_id": "PX", "kind": "kept", "day": day - 30}
s_fresh, s_stale = msys.retrieval_score(fresh, day, 0.4, 0.0), msys.retrieval_score(stale, day, 0.4, 0.0)
check(s_fresh > s_stale and abs(s_fresh - (1.0 + 0.4) / 3) < 1e-9 and abs(s_stale - (0.5 + 0.4) / 3) < 1e-9,
      "检索分：新记忆 %.3f 高于 30 天前的旧记忆 %.3f（新近度 1.0 vs 0.5，重要度相同）" % (s_fresh, s_stale))
s_hi, s_lo = msys.retrieval_score(dict(fresh, kind="lost"), day, 1.0, 0.0), msys.retrieval_score(fresh, day, 0.4, 0.0)
s_rel = msys.retrieval_score(fresh, day, 0.4, 1.0)
check(s_hi > s_lo and abs(s_hi - 2.0 / 3) < 1e-9 and s_rel > s_hi, "检索分：重要度高（lost 1.0 → %.3f）高于低（kept 0.4 → %.3f）；相关性 1.0 把 kept 抬到 %.3f" % (s_hi, s_lo, s_rel))
check([msys.importance({"kind": k}) for k in ("lost", "taken", "kept", "given")] == [1.0, 0.8, 0.4, 0.4]
      and msys.importance({"kind": "kept", "text": "有人对我失约。"}) == 0.8,
      "重要度估表：lost 1.0 · taken 0.8 · 背约相关 0.8 · kept/given 0.4")
old_lost60 = dict(fresh, kind="lost", day=day - 60)
wm2 = msys.working_memory(base, [old_lost60, fresh], day)
check(wm2["top"][0]["kind"] == "kept" and wm2["top"][1]["kind"] == "lost" and wm2["top"][0]["score"] > wm2["top"][1]["score"]
      and wm2["top"][1]["salience"] > wm2["top"][0]["salience"],
      "工作记忆改按检索分排序：新 kept %.3f 排在 60 天前的 lost %.3f 前（旧显著性 %.1f 仍更高，只作对照）" % (
          wm2["top"][0]["score"], wm2["top"][1]["score"], wm2["top"][1]["salience"]))
wm3 = msys.working_memory(dict(base, unfinished="x"), [], day, helped_within_30d=True)
check(wm3["top"][0]["kind"] == "debt" and wm3["top"][1]["kind"] == "goal", "债务与目标条目仍在，顺序不变（债务 %.2f > 目标 %.2f）" % (wm3["top"][0]["score"], wm3["top"][1]["score"]))

# 12 反思触发（纯规则，不调模型）
two_lost = [dict(fresh, kind="lost"), dict(fresh, kind="lost", unrecognized="P1")]
w_ref = msys.working_memory(base, two_lost, day)
check(w_ref["reflect"] is True and w_ref["importance_sum"] == 2.0, "反思触发：本人 2 条 lost（可见重要度累计 2.0 ≥ 1.5）→ reflect=True")
w_kept = msys.working_memory(base, [fresh], day)
check(w_kept["reflect"] is False and w_kept["importance_sum"] == 0.4, "反思不触发：1 条 kept（累计 0.4）→ reflect=False")
w_hid = msys.working_memory(dict(base, memory_span="三天"), [dict(m, day=day - 10) for m in two_lost], day)
check(w_hid["reflect"] is False and w_hid["hidden"] == 2, "看不见的不算：三天跨度下两条 10 天前的 lost 已不可见 → reflect=False")
w_rel = msys.working_memory(base, [fresh], day, relevance=lambda m: 1.0 if m.get("kind") == "kept" else 0.0)
check(w_rel["top"][0]["relevance"] == 1.0 and w_rel["top"][0]["score"] > w_kept["top"][0]["score"], "工作记忆可带相关性（当下处境）抬分：%.3f > %.3f" % (w_rel["top"][0]["score"], w_kept["top"][0]["score"]))
check(msys.working_memory(base, two_lost, day) == w_ref, "工作记忆确定：同输入两次结果相同")

# 13 信任与名声（S2 · social.py）
t3 = soc.trust([{"a": "PX", "b": "P%d" % i, "helped": 1} for i in (1, 2, 3)], "PX")
check(t3 > 0.5, "信任：帮过 3 人、没背约 → %.2f > 0.5" % t3)
tbr = soc.trust([{"a": "PX", "b": "P1", "breached": 1}, {"a": "PX", "b": "P2", "breached": 1}], "PX")
check(tbr < 0, "信任：背约 2 次 → %.2f < 0" % tbr)
check(soc.trust([], "PX") == 0.0 and soc.trust([{"a": "P1", "b": "PX", "helped": 1}], "PX") == 0.5
      and soc.trust([{"a": "PX", "b": "P1", "helped": 9}], "PX") == 1.0 and soc.trust([{"a": "PX", "b": "P1", "breached": 9}], "PX") == -1.0
      and soc.trust([{"a": "Q9", "b": "Q8", "helped": 5}], "PX") == 0.0,
      "信任边界：无关系=0 · 只被帮过=0.5 · 上下钳 ±1 · 别人之间的关系不算")
hb = [{"a": "P1", "b": "PX", "helped": 1, "last_day": day - 40}]   # 40 天前受过帮助：出了还人情的 30 天窗口，落到效用层
r_good = core.decide(base, [], hb + [{"a": "PX", "b": "Q1", "helped": 1}, {"a": "PX", "b": "Q2", "helped": 1}], day, calm, [], profiles)
r_bad = core.decide(base, [], hb + [{"a": "PX", "b": "Q1", "breached": 1}, {"a": "PX", "b": "Q2", "breached": 1}], day, calm, [], profiles)
r_none = core.decide(base, [], hb, day, calm, [], profiles)
hg, hbad, hnone = r_good["scores"]["help_neighbor"], r_bad["scores"]["help_neighbor"], r_none["scores"]["help_neighbor"]
check(hg > hnone > hbad > 0 and "trust:+0.83" in r_good["reasons"] and "trust:+0.50" in r_none["reasons"] and "trust:-0.50" in r_bad["reasons"],
      "接线 help_neighbor × (1+trust)：帮过人 %.3f > 只有被帮 %.3f > 背过约 %.3f，理由带 trust: 码" % (hg, hnone, hbad))
check(not any(x.startswith("trust:") for x in core.decide(base, [], [{"a": "PX", "b": "Q1", "helped": 1}], day, calm, [], profiles)["reasons"]),
      "trust 码只出现在它真乘了效用的时候（没受过帮助 → help_neighbor 为 0，不挂理由）")
mem_rep = [{"id": "M1", "person_id": "PA", "kind": "kept", "text": "有人帮过我。", "event_id": "E1"},
           {"id": "M2", "person_id": "PB", "kind": "kept", "text": "PZ 帮过我。", "event_id": None},
           {"id": "M3", "person_id": "PZ", "kind": "kept", "text": "我做过这件事。", "event_id": "E2"},
           {"id": "M4", "person_id": "PC", "kind": "lost", "text": "那一段被断电截断了。", "unrecognized": "PZ"}]
ev_rep = [{"id": "E1", "type": "help", "actors": ["PZ", "PA"]}, {"id": "E2", "type": "build", "actors": ["PZ"]}]
rp = soc.reputation(mem_rep, "PZ", ev_rep)
check(rp == 0.5 and soc.reputation(mem_rep, "PZ") == 0.25 and soc.reputation(mem_rep, "PA", ev_rep) == 0.0
      and soc.reputation({"version": "1.5", "memories": mem_rep}, "PZ", ev_rep) == 0.5,
      "名声：被 2 个人在 kept 里提到 / 4 条 = 0.50（不给事件只认文本 0.25；自己/lost 不算；字典形输入同）")

# 14 群体影响（S2：同区同势力居民今天的意图分布）
me = dict(base, region_id="R02", power="协议方")
street = dict(regions, R02=(68, "repairing"))              # 本区在修 → attend_street 有基础效用
pop = {"PX": me}
for i in range(1, 6):
    pop["Q%d" % i] = dict(me, id="Q%d" % i)
pop["FAR"] = dict(me, id="FAR", region_id="R01")           # 同势力、不同区
pop["OTHER"] = dict(me, id="OTHER", power="资本方")         # 同区、不同势力
int80 = [{"person_id": "Q%d" % i, "code": "attend_street" if i <= 4 else "unfinished", "day": day} for i in range(1, 6)]
int80 += [{"person_id": "FAR", "code": "attend_street", "day": day}, {"person_id": "OTHER", "code": "attend_street", "day": day},
          {"person_id": "PX", "code": "unfinished", "day": day}]                      # 本人今天也有意图：不许算进群体
int0 = [{"person_id": "Q%d" % i, "code": "unfinished", "day": day} for i in range(1, 6)]
int0.append({"person_id": "PX", "code": "attend_street", "day": day})
gb = soc.group_bias(me, pop, int80, day)
check(abs(gb.get("attend_street", 0) - 0.8) < 1e-9 and abs(gb.get("unfinished", 0) - 0.2) < 1e-9,
      "群体倾向：同区同势力 5 人（去本人 4 人去照料街区）→ %s（外区/外势力/本人都不计）" % gb)
check(soc.group_bias(me, pop, [{"person_id": "PX", "code": "attend_street", "day": day}], day) == {}, "只剩本人有意图 → 没有群体（自己不给自己加码）")
r80 = core.decide(me, [], [], day, street, [], profiles, people=pop, intents=int80)
r0 = core.decide(me, [], [], day, street, [], profiles, people=pop, intents=int0)
check(r80["scores"]["attend_street"] > r0["scores"]["attend_street"]
      and abs((r80["scores"]["attend_street"] - r0["scores"]["attend_street"]) - 0.12) < 1e-6,
      "群体影响：同区同势力 80%% 去 attend_street 时本人效用比 0%% 时多 0.12（加性基础项 + 边际 0.15×归属×势力×0.8）")
check("group:attend_street=0.80" in r80["reasons"] and "group:attend_street=0.00" in r0["reasons"], "理由码带 group:（0.80 / 0.00）")
ry = core.decide(me, [], [], day, street, [], profiles, people=pop, intents=[dict(x, day=day - 1) for x in int80])
check(ry["scores"]["attend_street"] == r0["scores"]["attend_street"] and not any(x.startswith("group:") for x in ry["reasons"]),
      "昨天的意图不算今天的群体倾向（没有群体信息 → 按无影响算）")
check(core.decide(me, [], [], day, street, [], profiles, people=soc.Group(pop, int80, day)) == r80, "Group 索引（全员跑用）与逐人计算逐位相同")
check(core.decide(me, [{"person_id": "Q1", "kind": "lost"}], [], day, street, [], profiles, people=pop, intents=int80) == r80, "无全知仍成立：塞入他人记忆不改决策")
check(core.decide(me, [], [], day, street, [], profiles, people=pop, intents=int80) == r80 and soc.group_bias(me, pop, int80, day) == gb,
      "S2 接入后仍确定：同输入两次决策完全相同")
r_hd = core.decide(dict(me, memory_span="三天"), [{"person_id": "PX", "kind": "lost", "unrecognized": "P1"}], hb, day, street, [], profiles, people=pop, intents=int80)
check(r_hd["action"] == "find_unrecognized", "硬约束顺序不变：八成群体去照料街区 + 有信任，也压不过「去找认不出的人」")
out2 = core.evaluate(people, memories, bonds, events, day, regions, profiles, 300)
check(out2["group_shift_rate"] is not None and core.evaluate(people, memories, bonds, events, day, regions, profiles, 300) == out2,
      "evaluate 接入群体项（两遍法）可复算：group_shift_rate=%.3f" % out2["group_shift_rate"])
# ===== FAC-06：同区同势力互助对 help_neighbor 的放大（只进效用层，硬约束顺序不变） =====
me6 = dict(base, region_id="R02", power="协议方")
hb6 = [{"a": "P1", "b": "PX", "helped": 1, "last_day": day - 40}]   # 出了 30 天还债窗口 → 落到 help_neighbor 效用层
pop6 = {"PX": dict(me6, id="PX")}
for i in range(1, 6):
    pop6["Q%d" % i] = dict(me6, id="Q%d" % i)
pop6["FAR"] = dict(me6, id="FAR", region_id="R01")      # 同势力、外区
pop6["OTHER"] = dict(me6, id="OTHER", power="资本方")   # 同区、外势力
# 受助人是 PX（本人），必须把 b 指向 PX：pop 里用显式 id，事故避免 hb6 里 last_day 触发 repay 硬约束
int_help80 = [{"person_id": "Q%d" % i, "code": "help_neighbor" if i <= 4 else "unfinished", "day": day} for i in range(1, 6)]
int_nohelp = [{"person_id": "Q%d" % i, "code": "unfinished", "day": day} for i in range(1, 6)]
int_outhelp = list(int_nohelp) + [
    {"person_id": "FAR", "code": "help_neighbor", "day": day},
    {"person_id": "OTHER", "code": "help_neighbor", "day": day},
]
me6 = dict(me6, id="PX")
r_help80 = core.decide(me6, [], hb6, day, calm, [], profiles, people=pop6, intents=int_help80)
r_nohelp = core.decide(me6, [], hb6, day, calm, [], profiles, people=pop6, intents=int_nohelp)
r_outhelp = core.decide(me6, [], hb6, day, calm, [], profiles, people=pop6, intents=int_outhelp)
h80, h0, hout = (r_help80["scores"]["help_neighbor"], r_nohelp["scores"]["help_neighbor"], r_outhelp["scores"]["help_neighbor"])
hbias80 = soc.group_bias(me6, pop6, int_help80, day).get("help_neighbor", 0.0)
# scores 返回时 round(v,3)，故用 round 后的 h0 重建期望值，避免比值放大 round 误差
check(h0 > 0 and h80 > h0 and hbias80 > 0 and abs(h80 - round(h0 * (1 + 0.3 * hbias80), 3)) < 1e-9,
      "同区同势力 %.0f%% 互助 → help_neighbor 效用 %.4f > 无互助 %.4f，放大因子 1+0.3×%.2f=%.3f（+group_help）" % (100 * hbias80, h80, h0, hbias80, 1 + 0.3 * hbias80))
check("group_help:%.2f" % hbias80 in r_help80["reasons"] and not any(x.startswith("group_help:") for x in r_nohelp["reasons"]),
      "理由码 group_help:%.2f 只在真放大时出现（无互助不挂码）" % hbias80)
check(hout == h0,
      "外区/外势力互助不放大：外区+外势力都去 help_neighbor 时 %.4f == 无互助 %.4f（不连坐）" % (hout, h0))
check(core.decide(me6, [], [], day, calm, [], profiles, people=pop6, intents=int_help80)["scores"].get("help_neighbor", 0) == 0,
      "无受助史者不无中生有：同区同势力互助也不凭空生出 help_neighbor 效用")
# 原 14 项行为断言不回归：硬约束顺序仍压过互助群体项
r_hard6 = core.decide(dict(me6, memory_span="三年"), [{"person_id": "PX", "kind": "lost", "unrecognized": "P1"}], hb6, day, calm, [], profiles, people=pop6, intents=int_help80)
check(r_hard6["action"] == "find_unrecognized", "硬约束顺序不变：八成同势力互助 + 有信任，也压不过「去找认不出的人」")

# ===== FAC-11：跨区同势力弱互动（关系型弱放大，系数严格小于同区；纯外势力零影响） =====
me11 = {"id": "PX", "region_id": "R02", "power": "协议方"}
F1 = dict(me11, id="F1", region_id="R01")    # 同势力、跨区
F2 = dict(me11, id="F2", region_id="R03")    # 同势力、跨区
N1 = dict(me11, id="N1", region_id="R02")    # 同势力、同区
O1 = dict(me11, id="O1", region_id="R01", power="资本方")   # 外势力、跨区
O2 = dict(me11, id="O2", region_id="R02", power="资本方")   # 外势力、同区
pop11 = {p["id"]: p for p in (me11, F1, F2, N1, O1, O2)}
int_far11 = [{"person_id": "F1", "code": "help_neighbor", "day": day},
             {"person_id": "F2", "code": "help_neighbor", "day": day}]
int_near11 = [{"person_id": "N1", "code": "help_neighbor", "day": day}]
int_out11 = [{"person_id": "O1", "code": "help_neighbor", "day": day},
             {"person_id": "O2", "code": "help_neighbor", "day": day}]
cb_far = soc.cross_region_bias(me11, pop11, int_far11, day)
weak_far = soc.weak_mutual(me11, pop11, int_far11, day)
check(cb_far.get("help_neighbor", 0) > 0 and weak_far > 0,
      "跨区同势力 2 人互助 → 跨区分布 %.2f·弱强度 %.3f（通道存在）" % (cb_far.get("help_neighbor", 0), weak_far))
check(soc.CROSS_REGION_FACTOR < 1.0 and abs(weak_far - round(soc.CROSS_REGION_FACTOR * cb_far["help_neighbor"], 4)) < 1e-9,
      "弱互动系数 %.2f 严格小于同区 1.0，弱强度=系数×跨区比例（严格小于同区放大）" % soc.CROSS_REGION_FACTOR)
check(soc.weak_mutual(me11, pop11, int_out11, day) == 0.0 and soc.cross_region_bias(me11, pop11, int_out11, day) == {},
      "负控：纯外势力（跨区+同区）零影响（可打红）")
check(soc.cross_region_bias(me11, pop11, int_near11, day).get("help_neighbor", 0) == 0,
      "同区同势力意图不进跨区桶（与 group_bias 不双计）")
mixed = int_far11 + int_near11 + int_out11
check(soc.cross_region_bias(me11, pop11, mixed, day) == cb_far,
      "混合意图里只挑跨区同势力：外区外势力与同区都不混入")
check(soc.weak_mutual(me11, pop11, mixed, day) == soc.weak_mutual(me11, pop11, mixed, day)
      and soc.cross_region_bias(me11, pop11, mixed, day) == cb_far,
      "确定性逐字节保持：同输入两次跨区信号完全相同")

print("S1/S2 追加：检索分排序 · 反思触发 · 信任/名声 · 群体倾向已接入（300 人分布：%s）" % "，".join("%s=%d" % kv for kv in sorted(out2["distribution"].items())))
print("FAC-06 追加：同区同势力互助放大 help_neighbor（外区/外势力不放大·无受助史不无中生有·硬约束顺序不变）")
print("FAC-11 追加：跨区同势力弱互动（系数 0.3<1·纯外势力零·不双计·确定性）")
sys.exit(0 if ok else 1)

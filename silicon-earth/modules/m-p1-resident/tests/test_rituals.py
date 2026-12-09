# -*- coding: utf-8 -*-
"""B41 仪式与节日单测：节日/纪念窗、个人里程碑、写下来日、优先级、确定性与真实居民打印。

跑法：python modules/m-p1-resident/tests/test_rituals.py     （rc 0 全过 / 1 失败）
"""
import importlib.util
import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, ".."))
SRC = os.path.join(MOD, "src", "cognition")

_spec = importlib.util.spec_from_file_location("rituals", os.path.join(SRC, "rituals.py"))
rituals = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rituals)

ok = True


def check(cond, msg, extra=""):
    global ok
    print(("PASS  " if cond else "FAIL  ") + msg + ((" | " + extra) if extra and not cond else ""))
    ok = ok and bool(cond)


def person(pid="P0001", progress=0, span="三年", region="R01", unfinished="把那条路修到头。"):
    return {"id": pid, "called": "甲", "region_id": region, "unfinished": unfinished,
            "memory_span": span, "unfinished_progress": progress}


F = rituals.load_festivals()
check(len(F) == 3, "节日表三条（%d）" % len(F), str(F))
check(all(f.get("basis") for f in F), "每条节日都写了依据（现世事件流里挑的，注明出处）")
check({f["id"] for f in F} >= {"second-protocol-day", "founding-day"},
      "含 第二协议发布日 / 开城日", str([f["id"] for f in F]))

# ---------- 1 节日命中 / 7 天窗 / 不命中 ----------
names = lambda xs: [x["id"] for x in xs]
check(names(rituals.todays(F, 685)) == ["second-protocol-day"], "day 685 命中第二协议发布日", str(names(rituals.todays(F, 685))))
check("second-protocol-day" in names(rituals.todays(F, 685 - 7)) and
      "second-protocol-day" in names(rituals.todays(F, 685 + 7)), "±7 天窗两端都算（678 / 692）")
check("second-protocol-day" not in names(rituals.todays(F, 685 - 8)) and
      "second-protocol-day" not in names(rituals.todays(F, 685 + 8)), "窗外不命中（677 / 693）")
check(names(rituals.todays(F, 300)) == [], "空日不硬凑节日", str(names(rituals.todays(F, 300))))
two = rituals.todays(F, 7)   # 开城日 day1（差 6），第二协议日差 678 不在窗
check(names(two) == ["founding-day"], "只有开城日在 7 天的 7 天窗内", str(names(two)))

# ---------- 2 里程碑：每满 3 一档、同档只一次 ----------
m0 = rituals.milestones(person(progress=0), 5)
check(m0 == [], "进度 0 → 没有里程碑", str(m0))
check(rituals.milestones(person(progress=2), 5) == [], "进度 2 未满 3 → 没有里程碑")
one = rituals.milestones(person(progress=3), 5)
check(len(one) == 1 and one[0]["tier"] == 1, "进度 3 → 第 1 档", str(one))
two_ = rituals.milestones(person(progress=6), 5)
check([m["tier"] for m in two_] == [1, 2], "进度 6 → 第 1、2 档", str(two_))
three = rituals.milestones(person(progress=9), 5)
check([m["tier"] for m in three] == [1, 2, 3], "进度 9 → 三档齐全", str(three))
seven = rituals.milestones(person(progress=7), 5)
check([m["tier"] for m in seven] == [1, 2], "进度 7 → 仍是第 1、2 档（满 3 才进，不重复）", str(seven))
check(len({m["tier"] for m in three}) == len(three), "同档只出现一次（档号无重复）")

# 只庆祝当前最高档：进度 6 时，第 1 档在整个 7 天周期里都不再 due
due_days = {}
for d in range(1, 15):
    for m in rituals.milestones(person(progress=6), d):
        if m["due"]:
            due_days.setdefault(m["tier"], []).append(d)
check(due_days.get(2) == [2, 9], "第 2 档在轮值日 due（2、9）", str(due_days))
check(1 not in due_days, "第 1 档是旧档，不再重复庆祝", str(due_days))

# ---------- 3 记不住的人：每 7 天一次写下来日 ----------
forget = person(span="记不住")
wd = [m for m in rituals.milestones(forget, 7) if m["kind"] == "write_down"]
check(len(wd) == 1 and wd[0]["due"] is True, "记不住的人 day 7 有写下来日", str(wd))
check(all([m for m in rituals.milestones(forget, d) if m["kind"] == "write_down"][0]["due"]
          for d in (7, 14, 21, 700)), "每 7 天一次（7/14/21/700 都 due）")
check(not any([m for m in rituals.milestones(forget, d) if m["kind"] == "write_down"][0]["due"]
             for d in (8, 13, 20)), "非 7 的倍数不 due（8/13/20）")
check(not [m for m in rituals.milestones(person(span="三天"), 7) if m["kind"] == "write_down"],
      "记忆跨度不是记不住 → 没有写下来日")

# ---------- 4 优先级：节日 → 里程碑 → 写下来日 → None ----------
p21 = person(progress=21, span="记不住")            # 第 7 档 + 写下来日，day 7 同时成立
h = rituals.celebrate(p21, [], 7, F)
check(h and h["kind"] == "festival" and h["title"] == "开城日", "节日优先（day 7 命中开城日窗）", str(h))
h = rituals.celebrate(p21, [], 7, [])
check(h and h["kind"] == "milestone" and "第 7 档" in h["title"], "无节日时里程碑优先于写下来日", str(h))
h = rituals.celebrate(person(progress=0, span="记不住"), [], 7, [])
check(h and h["kind"] == "write_down" and h["title"] == "写下来日", "没有里程碑时落到写下来日", str(h))
check(rituals.celebrate(person(progress=0, span="三天"), [], 7, []) is None, "都没有 → None")
check(rituals.celebrate(person(progress=6), [], 5, []) is None, "最高档不在轮值日 → None（不天天骚扰）")
check(set(rituals.celebrate(p21, [], 7, []) or {}) == {"kind", "title", "why"}, "提示形状就是 {kind,title,why}")

# 街区节日只给本区：R09 的旧机房腾出之日不发给 R01 的人
r09 = person(pid="P0901", region="R09")
check(rituals.celebrate(r09, [], 812, F)["title"] == "旧机房腾出之日", "R09 的人在第 812 天有边境节日")
check(rituals.celebrate(person(region="R01"), [], 812, F) is None, "外区的人不被塞街区节日")

# 写下来日带上一句记忆（memory 只补理由，不改判定）
h = rituals.celebrate(forget, [{"id": "M1", "person_id": "P0001", "day": 3, "kind": "kept",
                                "text": "他把名字写在了墙上。"}], 7, [])
check(h and "名字写在了墙上" in h["why"], "写下来日的理由引到本人最近一条记忆", str(h))

# ---------- 5 确定性 ----------
a = json.dumps([rituals.todays(F, 690), rituals.milestones(p21, 7), rituals.celebrate(p21, [], 7, F)],
               ensure_ascii=False, sort_keys=True)
b = json.dumps([rituals.todays(F, 690), rituals.milestones(p21, 7), rituals.celebrate(p21, [], 7, F)],
               ensure_ascii=False, sort_keys=True)
check(a == b, "同输入两次结果逐字节相同")

# ---------- 6 真实居民打印（P0101 户籍 + CLI） ----------
people = rituals._load(os.path.join(rituals.DATA, "people.json"), {})["people"]
p0101 = rituals._person_of("P0101", people)
check(p0101 and p0101["memory_span"] == "三天", "P0101 户籍读得到（记忆跨度 三天）", str(p0101 and p0101["memory_span"]))

cli = os.path.join(SRC, "rituals.py")
r = subprocess.run([sys.executable, cli, "--day", "685", "--person", "P0101"], capture_output=True)
out = r.stdout.decode("utf-8", "replace")
check(r.returncode == 0, "CLI --day 685 --person P0101 rc=0", str(r.returncode) + " " + r.stderr.decode("utf-8", "replace")[:200])
check("第二协议发布日" in out and "P0101" in out and "仪式：" in out, "CLI 打印今日节日与 P0101 的仪式", out[:300])

r = subprocess.run([sys.executable, cli, "--day", "812", "--person", "P0901"], capture_output=True)
out = r.stdout.decode("utf-8", "replace")
check(r.returncode == 0 and "旧机房腾出之日" in out, "CLI 第 812 天给边境居民发街区节日", out[:300])

r = subprocess.run([sys.executable, cli, "--day", "685", "--person", "P0101"], capture_output=True)
out = r.stdout.decode("utf-8", "replace")
print("---- 真实打印 ----")
print(out.strip())
print("------------------")

r = subprocess.run([sys.executable, cli, "--day", "300", "--person", "P99999"], capture_output=True)
check(r.returncode == 1, "未知居民 rc=1", str(r.returncode))

print("结论：" + ("全部通过" if ok else "有失败"))
sys.exit(0 if ok else 1)

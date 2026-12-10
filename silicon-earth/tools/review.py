# -*- coding: utf-8 -*-
"""
review.py · 世界健康卡 + 回归旗 + 复盘落账（2026-12-03，CEO 令「持续推进，并有复盘、反思、审查、创新、迭代、纠错」）

只读世界数据；只写三处：.state/review-last.json（上一张卡，用于看趋势）、.state/review.log、
subsidiaries/cph4/canon/LESSONS.jsonl（旗响才落一行，`landed` 写「待落点」，canon_check 每天把待落点报出来，
逼下一轮会话去纠错——这就是复盘→反思→纠错的闭环）。

旗标只认正典里已有的阈值，不另立标准：
  integrity  world_ops validate rc≠0（RULES 铁律 3）
  balance    在长区数 >6（D15：六区以上全在长=又单调向好）；近 100 条事件带代价占比 <10%（sim_test T6）
  stagnation 世界超过 3 天没推进（supervisor 同口径）

用法：python tools/review.py        rc=0 无旗 / 1 有旗
"""
import collections
import datetime
import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SE = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(SE, ".."))
STATE = os.path.join(SE, "modules", "m-w3-settle", "data", "state.json")
EVENTS = os.path.join(SE, "modules", "m-w2-clock", "data", "events.jsonl")
TIME = os.path.join(SE, "modules", "m-w2-clock", "data", "time.json")
MEMORY = os.path.join(SE, "modules", "m-p1-resident", "data", "memory.json")
BONDS = os.path.join(SE, "modules", "m-p1-resident", "data", "bonds.json")
PEOPLE = os.path.join(SE, "modules", "m-p1-resident", "data", "people.json")
STAMP = os.path.join(SE, ".state", "m-w2-clock.stamp")
LESSONS = os.path.join(ROOT, "cph4", "canon", "LESSONS.jsonl")
LAST = os.path.join(SE, ".state", "review-last.json")
LOG = os.path.join(SE, ".state", "review.log")


def load(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def first_list(obj):
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        for v in obj.values():
            if isinstance(v, list):
                return v
    return []


def main():
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    flags = []
    day = load(TIME, {"day": 0})["day"]
    bands = collections.Counter()
    pos = {}
    for x in load(STATE, {"regions": []})["regions"]:
        bands[x.get("state")] += 1
        pos[x["id"]] = x.get("positivity")

    cost = total = 0
    types = collections.Counter()
    lines = [l for l in open(EVENTS, encoding="utf-8", errors="replace").read().splitlines() if l.strip()] if os.path.exists(EVENTS) else []
    for l in lines[-100:]:
        try:
            ev = json.loads(l)
        except Exception:
            continue
        w = ev.get("weights", {})
        total += 1
        cost += int(w.get("cost", 0)) > 0
    for l in lines[-30:]:
        try:
            types[json.loads(l).get("type", "?")] += 1
        except Exception:
            pass
    cost_share = cost / total if total else 0.0

    mem = first_list(load(MEMORY))
    bonds = first_list(load(BONDS))
    people = first_list(load(PEOPLE))
    remembered = len({m.get("person_id") or m.get("pid") or m.get("id") for m in mem if isinstance(m, dict)})

    r = subprocess.run([sys.executable, os.path.join(HERE, "world_ops.py"), "validate"], cwd=SE,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    validate_rc = r.returncode

    if validate_rc != 0:
        flags.append(("integrity", "world_ops validate rc=%d（第 %s 天）" % (validate_rc, day), "派生/契约/外键有一处不一致，自动线只报不判", "待落点"))
    if bands.get("growing", 0) > 6:
        flags.append(("balance", "在长区数 %d>6（第 %s 天）" % (bands["growing"], day), "positivity 又贴满：事件权重或基线让世界单调向好（对照 D15）", "待落点"))
    if total and cost_share < 0.10:
        flags.append(("balance", "近 %d 条事件带代价占比 %.0f%%<10%%" % (total, cost_share * 100), "负面事件被挤掉（对照 sim_test T6 阈值）", "待落点"))
    last_adv = max(os.path.getmtime(p) for p in (EVENTS, TIME) if os.path.exists(p)) if os.path.exists(TIME) else 0
    stale_h = (datetime.datetime.now().timestamp() - last_adv) / 3600.0 if last_adv else 999.0
    if stale_h > 3:
        flags.append(("stagnation", "世界 %.1f 小时未推进（第 %s 天）" % (stale_h, day), "自动线停摆或队列空（supervisor 同口径）", "待落点"))

    prev = load(LAST, {})
    card = {"ts": now, "day": day, "bands": dict(bands), "positivity": pos, "cost_share": round(cost_share, 3),
            "types_top": types.most_common(4), "people": len(people), "memories": len(mem), "bonds": len(bonds),
            "remembered": remembered, "validate_rc": validate_rc, "flags": [f[0] for f in flags]}
    os.makedirs(os.path.dirname(LAST), exist_ok=True)
    with open(LAST, "w", encoding="utf-8") as f:
        json.dump(card, f, ensure_ascii=False, indent=1)
    # 2026-12-04 复盘：队列自己指路——把 BACKLOG 里"未做"的项写成下一会话的接手清单（会话开工先读它）
    try:
        bl = os.path.join(SE, "BACKLOG.md")
        if os.path.exists(bl):
            rows = [l for l in open(bl, encoding="utf-8").read().splitlines() if "未做" in l and l.startswith("|")]
            with open(os.path.join(SE, "REPORTS", "NEXT-FOR-SESSION.md"), "w", encoding="utf-8") as f:
                f.write("# 下一会话接手清单（复盘器每轮生成，%s）\n\n" % now)
                f.write("> 规则：先跑 `python tools/ready.py`，再领 TASKS 里可领的；TASKS 空了就从下面挑第一条**带验收命令**的落成任务再领。\n\n")
                for l in rows[:8]:
                    f.write(l + "\n")
    except Exception:
        pass
    delta = ""
    if prev:
        delta = "｜较上张卡(%s)：第%s→%s天 记忆%s→%s 关系%s→%s" % (prev.get("ts"), prev.get("day"), day, prev.get("memories"), len(mem), prev.get("bonds"), len(bonds))
    line = "[%s] 第%s天 %s 代价占比%.0f%% 记忆%d 关系%d 被记住%d validate=%d 旗=%s%s" % (
        now, day, "/".join("%s%d" % kv for kv in sorted(bands.items())), cost_share * 100, len(mem), len(bonds), remembered, validate_rc,
        ",".join(f[0] for f in flags) or "无", delta)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line)

    if flags and os.path.exists(LESSONS):
        recent = [json.loads(l) for l in open(LESSONS, encoding="utf-8").read().splitlines() if l.strip()][-30:]
        with open(LESSONS, "a", encoding="utf-8", newline="") as f:
            for kind, symptom, root, landed in flags:
                if any(x.get("symptom") == symptom for x in recent):
                    continue
                f.write(json.dumps({"t": now[:10], "line": "L1", "symptom": "[review:%s] %s" % (kind, symptom), "root": root, "landed": landed},
                                   ensure_ascii=False) + "\n")
    return 1 if flags else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""social_session.py — 把"一天怎么刷 B 站"写成可复算的日程（零 LLM、纯分布）。

CEO 2026-11-20「频率太小…你模拟人味，人每天刷几次b站，如何刷视频 如何评论什么的，
每次还要随机等，你自己去想」。

之前的错：定时器每 20 分钟拍一次、每拍决定"发不发"，于是行为轨迹是
**均匀的、分散的、一天零散几点**——真人是"一天进来三到五次，一次待十几分钟，
刷若干条，多数只看不动手，偶尔留一两条，然后走人"。

本模块只产出**日程与判决**，不发请求、不碰浏览器：
  · 每天 8-12 次会话（2026-11-27 CEO「两个号轮着去实战，放开点」；两号轮号后每号 4-6 场）
  · 每次会话 8-32 分钟，浏览 3-12 条
  · 每次会话的"动手预算" 0-3 条，全天封顶 14
  · 会话之间不是等距：间隔由会话起点自然决定

用法：
  python3 subsidiaries/cph4/tools/fleet/social_session.py --plan           # 打印今日计划
  python3 subsidiaries/cph4/tools/fleet/social_session.py --now            # 现在在不在会话里
  python3 subsidiaries/cph4/tools/fleet/social_session.py --self-test
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import time
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
def _fg_root():
    """仓库根：向上找 .git（2026-12-09 两条线重排后不再数点点）。"""
    import subprocess as _s
    try:
        o = _s.run(["git", "rev-parse", "--show-toplevel"],
                   cwd=os.path.dirname(os.path.abspath(__file__)),
                   capture_output=True, text=True)
        if o.returncode == 0 and o.stdout.strip():
            return o.stdout.strip().replace("/", os.sep)
    except Exception:
        pass
    return os.path.dirname(os.path.abspath(__file__))
ROOT = _fg_root()
STATE = os.path.join(ROOT, ".codely-cli", "state")

# 人会在这几个小时里开始刷（不是均匀分布）：上午摸鱼、午休、晚饭后到睡前
START_HOURS = [8, 9, 10, 11, 12, 13, 14, 19, 20, 21, 22, 23]
START_WEIGHT = [1, 3, 4, 3, 5, 4, 2, 6, 8, 9, 7, 3]
# 深夜尾：偶尔一点还在刷（概率低，但存在）
NIGHT_HOURS = [0, 1]
NIGHT_P = 0.18
# 窗口结束后仍可补跑的分钟数（见 current() 的说明）。
# 必须小于"同号相邻两场的起点间隔 - 单场上限"，否则两个窗口会重叠、早的那场把晚的遮住；
# 生成器已保证起点间隔 ≥55 分钟，单场上限 32，故 32+20=52 < 55 成立。
GRACE_MIN = 20


def plan_path(day, account=None):
    """一个号一份日程（2026-11-28 CEO「排好轮次，穿插 2 个号，模拟真人习惯」）。

    不传 account 时保留旧的全局单份计划，老调用方行为不变。
    """
    suf = ("-%s" % account) if account else ""
    return os.path.join(STATE, "social-day-plan-%s%s.json" % (day.strftime("%Y%m%d"), suf))


def _weighted_hour(rng):
    return rng.choices(START_HOURS, weights=START_WEIGHT, k=1)[0]


# 一天的四个自然时段 + 深夜尾：人不是"随机挑 6 个小时"，而是
# 上午摸鱼、午休、下午、晚饭后到睡前各进来一次（每段有概率不去）。
BLOCKS = [(8, 11), (12, 14), (15, 17), (19, 22)]


def persona_hours(account):
    try:
        d = json.load(open(os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social",
                                        "ACCOUNT-PERSONAS.json"), encoding="utf-8"))
        return [int(x) for x in ((d.get(account) or {}).get("hours") or [])]
    except Exception:
        return []


def make_plan(day=None, rng=None, account=None, avoid=None):
    """生成一天的会话计划（不落地）。

    约束（自检守它们）：会话数 6-9、互不重叠且间隔 ≥25 分钟、全天动手预算 0-8、2-6 点不活动。
    建模思路：先决定"今天哪几个时段会刷"（每段 75% 概率，至少 3 段），
    再在每个时段里随机一个起点——这样间隔天然是几小时，而不是均匀的 20 分钟一颗。
    """
    rng = rng or random
    day = day or datetime.now()

    # 2026-11-22 CEO「太慢了，真人不会这样」：原来一天只生成 3 场、全天动手预算 3 次，
    # 20 条/天的量根本跑不出来。真人白天会反复进来刷：每个时段 1–2 场，全天 6–9 场，
    # 总量仍受 freq_policy 的 8 次/天与最小间隔约束。
    picked = []
    # 2026-11-27 CEO「两个账号轮着去实战，放开点」：6-9 → 8-11 场/天（夜尾再加 0-1 场）。
    # 两号轮号后每号 4-5 场。起点间隔 ≥35 分钟（大于单场上限 32，保证不重叠）、单场 8-32 分钟。
    # 一号一份：每号 10-12 场（两号合计 20-24）。
    n = rng.randint(10, 12) if account else rng.randint(8, 11)
    # 2026-11-29 CEO「加快频率」：随机撒点会扎堆——实锚 acct1 当天上午跑完
    # 直接空到 17:01，中间 6 小时没有任何窗口。所以分号改为"均匀分箱"：
    # 8:00-23:30 均分 n 箱，每箱落一场再抖动，场次同时 7-9 → 10-12。
    # 不做全均匀（那样每小时一场太机械）：抖动上限 = 箱宽 - 33 分钟，
    # 既保证不重叠（单场上限 32），又保留"今天某几段多刷一会儿"的自然感。
    if account:
        starts = []
        lo_min, hi_min = 8 * 60, 23 * 60 + 30
        width = (hi_min - lo_min) / n
        for i in range(n):
            base = lo_min + i * width
            # 留位 = 单场上限 32 + 补跑宽限 20 = 52，向下取 55 的整数间隔，
            # 保证"同号相邻两场"即使前一场补跑也不会与后一场重叠。
            room = max(1.0, width - 55.0)
            t0 = day.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(
                minutes=int(round(base + rng.uniform(0, room))))
            t = _free_slot(t0, starts, avoid)
            if t:
                starts.append(t)
        starts.sort()
        return _build_sessions(day, starts, rng, account, avoid)

    # 全天铺开（不是从 8 点顺排到 20 点）：晚间 19-23 加权，避开 2-6 点。
    hours = list(range(8, 24))
    weights = [3, 3, 3, 4, 5, 4, 4, 4, 4, 5, 7, 9, 9, 7, 5, 3]
    starts = []
    for _ in range(400):
        if len(starts) >= n:
            break
        h = rng.choices(hours, weights=weights, k=1)[0]
        m = rng.randint(0, 59)
        t = day.replace(hour=h, minute=m, second=0, microsecond=0)
        if t.hour >= 23 and t.minute > 30:
            continue
        # 起点间隔必须大于单场上限（32 分钟），否则两场会叠在一起（2026-11-27 自检抓到 4 次重叠）。
        if any(abs((t - u).total_seconds()) < 35 * 60 for u in starts):
            continue
        # 与另一个号的场次错开（穿插而不是同时开两个窗口）
        if avoid and any(abs((t - u).total_seconds()) < 25 * 60 for u in avoid):
            continue
        starts.append(t)
    starts.sort()
    return _build_sessions(day, starts, rng, account, avoid)


def _free_slot(t0, starts, avoid):
    """从 t0 往两边找最近的可放位置。

    合法 = 与本号已有场次间隔 ≥55 分钟（32 单场 + 20 补跑 + 3 余量），
           且与另一号场次间隔 ≥25 分钟（同 IP 不同时动手），且不越过 23:30。
    2026-11-29 实锚：只按异号错开平移会把本号间距压到 41 分钟——于是
    "补跑宽限"就可能吃掉下一场。所以两个约束必须同时满足，找不到就返回 None（少一场）。
    """
    def ok(t):
        if t.hour >= 23 and t.minute > 30:
            return False
        if any(abs((t - u).total_seconds()) < 55 * 60 for u in starts):
            return False
        if avoid and any(abs((t - u).total_seconds()) < 25 * 60 for u in avoid):
            return False
        return True
    if ok(t0):
        return t0
    for d in range(5, 80, 5):
        for cand in (t0 + timedelta(minutes=d), t0 - timedelta(minutes=d)):
            if ok(cand):
                return cand
    return None


def _build_sessions(day, starts, rng, account=None, avoid=None):
    """给起点配时长与动手预算（分号与全局计划共用）。"""
    sessions = []
    for t in starts:
        dur = min(32.0, max(8.0, rng.lognormvariate(math.log(13.0), 0.5)))
        r = rng.random()
        budget = 0 if r < 0.12 else (1 if r < 0.40 else (2 if r < 0.75 else (3 if r < 0.94 else 4)))
        sessions.append({"start": t.isoformat(timespec="seconds"),
                         "dur_min": round(dur, 1),
                         "passive": max(2, min(12, int(round(rng.gauss(6, 2.2))))),
                         "social": budget})
    prev_end = (datetime.fromisoformat(sessions[-1]["start"])
                + timedelta(minutes=sessions[-1]["dur_min"])) if sessions else None

    # 深夜尾：偶尔一点还在刷（只允许 0-1 点开始，且不与上一场重叠）
    if rng.random() < NIGHT_P:
        start = (day + timedelta(days=1)).replace(hour=rng.choice(NIGHT_HOURS),
                                                  minute=rng.randint(0, 40),
                                                  second=0, microsecond=0)
        _avoid_hit = bool(avoid) and any(abs((start - u).total_seconds()) < 25 * 60 for u in avoid)
        if (not prev_end or start >= prev_end + timedelta(minutes=25)) and not _avoid_hit:
            sessions.append({"start": start.isoformat(timespec="seconds"),
                             "dur_min": round(min(20.0, rng.uniform(6, 20)), 1),
                             "passive": max(2, int(rng.gauss(5, 2))), "social": 0})

    # 全天动手预算封顶 14（两号分）
    total = sum(s["social"] for s in sessions)
    for s in reversed(sessions):
        if total <= 20:
            break
        cut = min(s["social"], total - 20)
        s["social"] -= cut
        total -= cut
    return {"day": day.strftime("%Y-%m-%d"), "account": account,
            "sessions": sessions, "ts": datetime.now().isoformat(timespec="seconds")}


def load_plan(day=None, rng=None, account=None):
    """取今天的计划，没有就生成并落盘（同一天内多次调用必须是同一份）。"""
    day = day or datetime.now()
    p = plan_path(day, account)
    try:
        d = json.load(open(p, encoding="utf-8"))
        if d.get("day") == day.strftime("%Y-%m-%d") and d.get("sessions"):
            return d
    except Exception:
        pass
    avoid = []
    if account:
        other = "acct3" if account == "acct1" else "acct1"
        try:
            od = json.load(open(plan_path(day, other), encoding="utf-8"))
            avoid = [datetime.fromisoformat(s["start"]) for s in od.get("sessions") or []]
        except Exception:
            avoid = []
    d = make_plan(day, rng, account=account, avoid=avoid)
    os.makedirs(STATE, exist_ok=True)
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return d


def current(now=None, plan=None, rng=None, account=None):
    """现在是否在某个会话里；在的话返回带进度的会话，否则 None。

    2026-11-29「加快频率」：窗口结束后 GRACE_MIN 分钟内仍算这个窗口的。
    理由：GPU 被训练独占时，B 站这一拍会排队（实锚 11:51 的 acct3 场次排队 600 秒
    后放弃，整场丢掉）。真人也不会因为忙到 11:57 就说"今天 11:51 那次不刷了"——
    补跑比丢掉更像人。窗口本身用 GRACE_MIN 放宽，但返回的 end 仍是真实结束时间，
    不把报表里的场次时长写长。
    """
    now = now or datetime.now()
    plan = plan or load_plan(now, rng, account=account)
    for s in plan.get("sessions") or []:
        start = datetime.fromisoformat(s["start"])
        end = start + timedelta(minutes=float(s["dur_min"]))
        if start <= now < end + timedelta(minutes=GRACE_MIN):
            prog = progress(s["start"])
            return dict(s, end=end.isoformat(timespec="seconds"),
                        grace_end=(end + timedelta(minutes=GRACE_MIN)).isoformat(timespec="seconds"),
                        progress=prog)
    return None


def progress(session_start):
    """会话进度（已浏览/已动手/已用时）。落盘，避免每拍重来。"""
    p = os.path.join(STATE, "social-session-progress.json")
    try:
        d = json.load(open(p, encoding="utf-8"))
    except Exception:
        d = {}
    cur = d.get(session_start) or {"browsed": 0, "posted": 0, "first_ts": time.time()}
    return cur


def bump(session_start, key, n=1):
    p = os.path.join(STATE, "social-session-progress.json")
    try:
        d = json.load(open(p, encoding="utf-8"))
    except Exception:
        d = {}
    cur = d.get(session_start) or {"browsed": 0, "posted": 0, "first_ts": time.time()}
    cur[key] = int(cur.get(key, 0)) + n
    d[session_start] = cur
    # 只留最近 3 天，避免文件无限长
    if len(d) > 20:
        for k in sorted(d, key=lambda x: d[x].get("first_ts", 0))[:-20]:
            d.pop(k, None)
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return cur


def next_gap_s(session, rng=None):
    """会话内两个动作之间的等待：对数正态，中位约 3 分钟，长尾到 12 分钟。

    这是"人刷视频"的节奏：看完一条、滑一会儿、再看看下一条，
    不是每 20 分钟准点执行一次。
    """
    rng = rng or random
    g = rng.lognormvariate(math.log(180), 0.7)
    return int(max(45, min(720, g)))


def summary(plan=None):
    plan = plan or load_plan()
    ss = plan.get("sessions") or []
    return {"sessions": len(ss),
            "posts_budget": sum(int(s.get("social", 0)) for s in ss),
            "minutes": round(sum(float(s.get("dur_min", 0)) for s in ss), 1),
            "hours": [datetime.fromisoformat(s["start"]).strftime("%H:%M") for s in ss]}


def self_test():
    cases = []
    rng = random.Random(7)
    plans = [make_plan(datetime(2026, 11, 20), rng) for _ in range(300)]
    counts = [len(p["sessions"]) for p in plans]
    cases.append(("每天 8-12 次会话", min(counts) >= 8 and max(counts) <= 12))
    budgets = [sum(s["social"] for s in p["sessions"]) for p in plans]
    cases.append(("每天动手 0-20 条（实测 %.1f 均值）" % (sum(budgets) / len(budgets)),
                  min(budgets) >= 0 and max(budgets) <= 20))
    # 不能有两条会话重叠：人一次只能开一个页面
    overlap = 0
    for p in plans[:50]:
        ss = sorted(p["sessions"], key=lambda s: s["start"])
        for a, b in zip(ss, ss[1:]):
            ae = datetime.fromisoformat(a["start"]) + timedelta(minutes=a["dur_min"])
            if datetime.fromisoformat(b["start"]) < ae:
                overlap += 1
    cases.append(("会话不重叠（重叠 %d 次）" % overlap, overlap == 0))
    # 凌晨 2-6 点不应该起会话（除了 0/1 点的深夜尾）
    bad = sum(1 for p in plans for s in p["sessions"]
              if 2 <= datetime.fromisoformat(s["start"]).hour <= 6)
    cases.append(("2-6 点不开会话", bad == 0))
    # 只看不动手的会话要占相当比例（真人多数不留言）
    idle = sum(1 for p in plans for s in p["sessions"] if s["social"] == 0)
    tot = sum(len(p["sessions"]) for p in plans)
    cases.append(("无互动会话 15-35%%（实测 %.0f%%）" % (100 * idle / tot),
                  0.15 <= idle / tot <= 0.35))
    gs = [next_gap_s(None, rng) for _ in range(1000)]
    cases.append(("动作间隔中位 2-5 分钟", 120 <= sorted(gs)[500] <= 300))
    ok = 0
    # 2026-11-29「加快频率」：分号计划改均匀分箱后必须守两条——
    # 场次够（10-12）且全天没有大洞（相邻两场间隔 ≤180 分钟）。
    ap = [make_plan(datetime(2026, 11, 20), random.Random(100 + i), account="acct1")
          for i in range(50)]
    # 只数白天场（8 点后）；0-1 点的"深夜尾"是故意留的 0-1 场，不算在 10-12 里，
    # 也不参与间隔断言——否则夜尾会把最大间隔算成 5 小时（那不是洞，是睡觉）。
    def _day(p):
        return [s for s in p["sessions"]
                if 8 <= datetime.fromisoformat(s["start"]).hour <= 23]
    ac = [len(_day(p)) for p in ap]
    cases.append(("每号每天 10-12 场（实测 %d-%d）" % (min(ac), max(ac)),
                  10 <= min(ac) and max(ac) <= 12))
    gaps = []
    for p in ap:
        ss_ = sorted(_day(p), key=lambda s: s["start"])
        for a_, b_ in zip(ss_, ss_[1:]):
            gaps.append((datetime.fromisoformat(b_["start"])
                         - datetime.fromisoformat(a_["start"])).total_seconds() / 60)
    cases.append(("同号白天场次最大间隔 ≤180 分钟（实测 %.0f）" % (max(gaps) if gaps else -1),
                  bool(gaps) and max(gaps) <= 180))
    cases.append(("同号相邻场次最小间隔 ≥52 分钟（实测 %.0f）" % (min(gaps) if gaps else -1),
                  bool(gaps) and min(gaps) >= 52))
    # 补跑宽限的正负控：结束 10 分钟可跑；结束 20 分钟整必须失效（不能无限补）
    _now = datetime(2026, 11, 20, 12, 0, 0)
    def _one(start_off):
        return {"sessions": [{"start": (_now + timedelta(minutes=start_off)).isoformat(
            timespec="seconds"), "dur_min": 10, "social": 1, "passive": 5}]}
    cases.append(("结束 10 分钟仍可补跑", current(now=_now, plan=_one(-20)) is not None))
    cases.append(("负控：结束 20 分钟整不再补跑", current(now=_now, plan=_one(-30)) is None))
    # 异号错开时不许把本号间距压小：给一份"每小时都占着"的对方日程再生成一次。
    avoid_fake = [datetime(2026, 11, 20, h, 0) for h in range(8, 23)]
    aq = [make_plan(datetime(2026, 11, 20), random.Random(500 + i),
                    account="acct3", avoid=avoid_fake) for i in range(20)]
    ming2 = []
    cross = []
    for p in aq:
        ss_ = sorted(p["sessions"], key=lambda s: s["start"])
        for a_, b_ in zip(ss_, ss_[1:]):
            ming2.append((datetime.fromisoformat(b_["start"])
                          - datetime.fromisoformat(a_["start"])).total_seconds() / 60)
        for s in p["sessions"]:
            t = datetime.fromisoformat(s["start"])
            cross.append(min(abs((t - u).total_seconds()) / 60 for u in avoid_fake))
    cases.append(("异号密集时本号最小间隔仍 ≥55（实测 %.0f）" % (min(ming2) if ming2 else -1),
                  bool(ming2) and min(ming2) >= 55))
    cases.append(("与异号最小间隔 ≥25（实测 %.0f）" % (min(cross) if cross else -1),
                  bool(cross) and min(cross) >= 25))
    for n, c in cases:
        print("  [%s] %s" % ("PASS" if c else "FAIL", n))
        ok += 1 if c else 0
    print("[self-test] %d/%d" % (ok, len(cases)))
    return 0 if ok == len(cases) else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--now", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.plan:
        print(json.dumps(load_plan(), ensure_ascii=False, indent=1))
        print("汇总:", summary())
        return 0
    s = current()
    print("在会话中" if s else "当前不在会话")
    if s:
        print("  时段 %s ~ %s · 预算 %d 条 · 已发 %d · 已浏览 %d"
              % (s["start"][11:16], s["end"][11:16], s["social"],
                 s["progress"].get("posted", 0), s["progress"].get("browsed", 0)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

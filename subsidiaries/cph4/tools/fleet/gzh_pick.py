#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_pick.py — 选题决策器（CEO 2026-11-29「以后选题都是你负责 做好」）。

选题不再由"感觉有意思"决定，按五条第一性判据打分，并且**能给出一条理由链**——
这样选题可以被质疑、被否决、被替换，而不是变成我的偏好。

五条判据（都能复算）：
  1 读者用得上   普通车主/准车主能不能据此做判断或做动作
  2 我们能讲     必须落在座舱/外观视觉/触感这一层；纯商业、纯销量、纯政策解读=0 分
  3 有论可下     题目里存在一个可取舍的冲突（A 与 B 的账），我能给出主张+反例+代价
  4 事实可核     有来源或可临写前核；纯预测/纯内幕=0 分
  5 不重复       与最近 12 篇正文的二元组重合要低；同母题优先取未写期

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_pick.py --week            # 本周建议选题（带理由）
  python3 subsidiaries/cph4/tools/fleet/gzh_pick.py --top 10          # 全库打分排序
  python3 subsidiaries/cph4/tools/fleet/gzh_pick.py --why "题目"       # 单题拆解打分
  python3 subsidiaries/cph4/tools/fleet/gzh_pick.py --self-test
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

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
GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
TREES = os.path.join(GZH, "TOPIC-TREES-v1.json")
DRAFTS = os.path.join(GZH, "drafts")

# 判据 2：只写座舱/视觉/触感这一层——这是本号唯一有资格开口的地方
DESIGN_WORDS = ("屏", "界面", "图标", "字", "菜单", "层级", "配色", "色阶", "深色", "留白", "动效",
                "按键", "触控", "漆", "玻璃", "镀膜", "材质", "缝", "反光", "眩", "手感", "座舱", "内饰")
# 判据 3：可取舍的冲突信号（有对比才有账）
CONFLICT_WORDS = ("为什么", "代价", "取舍", "反而", "还能", "到底", "错在", "值不值", "换", "不如",
                  "得与失", "留下", "改写", "砍")
# 判据 4：不可核的题（预测/内幕/纯财务）
UNVERIFIABLE = ("内幕", "预测", "将倒闭", "崩盘", "爆料", "据说", "某高管")


def load_trees():
    return json.load(open(TREES, encoding="utf-8")).get("trees") or []


def _bgs(s):
    s = "".join(ch for ch in (s or "") if "\u4e00" <= ch <= "\u9fff")
    return {s[i:i + 2] for i in range(len(s) - 1)}


def recent_bodies(limit=12):
    out = []
    for f in sorted(glob.glob(os.path.join(DRAFTS, "*", "*", "draft.md")),
                    key=os.path.getmtime)[-limit:]:
        try:
            out.append(open(f, encoding="utf-8").read())
        except Exception:
            pass
    return out


def score(title, question="", evidence="", axis="", recents=None, written=False):
    """返回 (总分, 明细 dict)。分项 0-5，权重合计 100。"""
    hay = title + " " + (question or "")
    recents = recents if recents is not None else recent_bodies()

    # 1 读者用得上：有具体场景或判断动作
    r1 = 4 if re.search(r"你|车主|买车|提车|洗车|停车|下雨|夜里|副驾|后排|新手", hay) else 2
    if re.search(r"设计哲学|品牌基因|战略", hay):
        r1 = 1

    # 2 我们能讲：设计相关词命中数
    hits = sum(1 for w in DESIGN_WORDS if w in hay)
    if axis in ("design", "craft"):
        hits += 1
    r2 = 0 if hits == 0 else min(5, 2 + hits // 2)

    # 3 有论可下：冲突信号
    ch = sum(1 for w in CONFLICT_WORDS if w in hay)
    r3 = min(5, 1 + ch)

    # 4 事实可核：有来源=5；标 needs-confirm=3；不可核词=0
    if any(w in hay for w in UNVERIFIABLE):
        r4 = 0
    elif "http" in (evidence or "") or "公告" in (evidence or "") or "报告" in (evidence or ""):
        r4 = 5
    elif (evidence or "").strip():
        r4 = 3
    else:
        r4 = 1

    # 5 不重复：与最近正文的二元组重合率
    tb = _bgs(title)
    worst = 0.0
    for body in recents:
        bb = _bgs(body)
        if not tb or not bb:
            continue
        worst = max(worst, len(tb & bb) / max(1, len(tb)))
    r5 = 5 if worst < 0.25 else (3 if worst < 0.45 else 1)
    if written:
        r5 = 0

    total = r1 * 15 + r2 * 25 + r3 * 15 + r4 * 20 + r5 * 25
    return total, {"读者用得上": r1, "我们能讲": r2, "有论可下": r3,
                   "事实可核": r4, "不重复": r5, "重复率": round(worst, 2)}


def written_titles():
    """已经写过的题目（含隔离区）。按二元组重合 ≥0.6 判，别只看目录名——
    改名、换 slug、进隔离区都会让"目录名比对"漏掉，于是同一题被反复推荐。
    """
    out = []
    for f in glob.glob(os.path.join(DRAFTS, "*", "*", "manifest.json")) + \
            glob.glob(os.path.join(DRAFTS, "*", "*", "panel.json")):
        try:
            d = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        t = d.get("topic") or d.get("title")
        if t:
            out.append(t)
    return out


def candidates():
    out, recents = [], recent_bodies()
    done = written_titles()
    done_b = [_bgs(t) for t in done]
    for t in load_trees():
        for e in t.get("episodes") or []:
            tb = _bgs(e["title"])
            written = any(tb and db and len(tb & db) / max(1, len(tb)) >= 0.6 for db in done_b)
            s, d = score(e["title"], e.get("question"), e.get("evidence"), e.get("axis"),
                         recents, written)
            out.append({"tree": t["id"], "ep": e["n"], "title": e["title"],
                        "axis": e.get("axis"), "score": s, "detail": d, "written": written})
    return sorted(out, key=lambda x: -x["score"])


def enforce_gates(c):
    """硬门槛：我们能讲=0 或 有论可下<2 或 事实可核=0 → 不许进本周名单。"""
    d = c["detail"]
    return d["我们能讲"] > 0 and d["有论可下"] >= 2 and d["事实可核"] > 0 and not c["written"]


def why(title):
    c = next((x for x in candidates() if x["title"] == title), None)
    if not c:
        s, d = score(title)
        c = {"title": title, "score": s, "detail": d}
    print("%s｜%d 分" % (c["title"], c["score"]))
    for k, v in c["detail"].items():
        print("  %-6s %s" % (k, v))
    ok = enforce_gates(c) if "written" in c else (
        c["detail"]["我们能讲"] > 0 and c["detail"]["有论可下"] >= 2)
    print("结论：%s" % ("可用" if ok else "不用（不满足硬门槛）"))
    return 0 if ok else 1


def self_test():
    fails = []
    recents = []
    # 1 设计取舍题估高分
    hi, _ = score("屏幕军备：从一块竖屏到三联屏和副驾屏", "为什么最先崩的是层级",
                  "http://example.com/report", "design", recents)
    # 2 纯商业销量题必须低分或不合格
    lo, dl = score("某品牌 2025 年销量排名与毛利分析", "谁卖得最多", "needs-confirm", "cause", recents)
    if hi <= lo:
        fails.append("负控失效：纯商业题没被压低（%d vs %d）" % (hi, lo))
    if dl["我们能讲"] > 0:
        fails.append("负控失效：纯商业题被判成我们能讲")
    # 3 不可核题（预测/内幕）事实可核必须为 0
    _s, d3 = score("某品牌将倒闭的内幕预测", "", "", "cause", recents)
    if d3["事实可核"] != 0:
        fails.append("负控失效：内幕/预测题事实分不为 0")
    # 4 硬门槛：我们能讲=0 的题不许进名单
    c = {"title": "x", "detail": {"我们能讲": 0, "有论可下": 3, "事实可核": 5}, "written": False}
    if enforce_gates(c):
        fails.append("负控失效：我们能讲=0 仍被判可用")
    # 5 已写期不许再进名单
    c2 = {"title": "y", "detail": {"我们能讲": 3, "有论可下": 3, "事实可核": 5}, "written": True}
    if enforce_gates(c2):
        fails.append("负控失效：已写的期又被推荐")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 5/5（设计题高分/商业题压低/不可核为0/硬门槛生效/已写不重复）")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--week", action="store_true")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--why", default=None)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.why:
        return why(a.why)
    cs = candidates()
    pick = [c for c in cs if enforce_gates(c)][: (a.top if a.top else 10)]
    if a.week:
        pick = pick[:2]
    print("选题建议（%s）" % ("本周" if a.week else "全库前 %d" % len(pick)))
    for c in pick:
        d = c["detail"]
        print("  %3d 分｜%s（第 %d 期／%s）" % (c["score"], c["title"], c["ep"], c["tree"]))
        print("        理由：读者用得上 %d／我们能讲 %d／有论可下 %d／事实可核 %d／不重复 %d"
              % (d["读者用得上"], d["我们能讲"], d["有论可下"], d["事实可核"], d["不重复"]))
    if not pick:
        print("  没有满足硬门槛的题：先补知识库或补论点，不许硬凑")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

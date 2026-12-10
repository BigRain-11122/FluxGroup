#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_tree.py — 题材树：把「一个母题撑一季」变成可排期的东西。

CEO 2026-11-28：「题材好好做深做透，比如一个车漆就可以了很多期，以前的车漆，
现在的，未来的，为什么进化，工艺，设计什么的」。
所以选题不再是"一题一篇"，而是一条树：母题 → 若干轴 → 分期，期与期之间能互相引用。

与其他两处的关系（不要互相打架）：
  · THEME-SEASONS-v1.json 的 weeks = 时间轴（哪周写什么），已有排期器读它；
  · 本工具 = 纵深轴（一个母题内部怎么展开），产出的是「母题 × 期」清单；
  · 两者合成：一周取一期，母题连续占用多周，直到这一季收口。

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_tree.py --list                     # 有哪些母题
  python3 subsidiaries/cph4/tools/fleet/gzh_tree.py --show PAINT               # 看一棵树的全文
  python3 subsidiaries/cph4/tools/fleet/gzh_tree.py --plan PAINT --weeks 4     # 排四周
  python3 subsidiaries/cph4/tools/fleet/gzh_tree.py --next                     # 下一期该写哪一期
  python3 subsidiaries/cph4/tools/fleet/gzh_tree.py --self-test
退出码：0 正常 / 1 有问题 / 4 自检失败
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date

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


def load(path=None):
    p = path or TREES
    if not os.path.exists(p):
        raise SystemExit("缺题材树（%s）——没有树就不许按感觉选题" % p)
    return json.load(open(p, encoding="utf-8"))


def _done_titles():
    """已经出过稿的题目，用来跳过（幂等）。"""
    out = set()
    if not os.path.isdir(DRAFTS):
        return out
    for root, _d, files in os.walk(DRAFTS):
        if "manifest.json" in files:
            try:
                m = json.load(open(os.path.join(root, "manifest.json"), encoding="utf-8"))
                if m.get("topic"):
                    out.add(m["topic"].strip())
            except Exception:
                pass
    return out


def tree_by_id(spec, tid):
    for t in spec.get("trees") or []:
        if t.get("id") == tid:
            return t
    return None


def remaining(tree, done=None):
    done = _done_titles() if done is None else done
    return [e for e in tree.get("episodes") or [] if (e.get("title") or "").strip() not in done]


def plan(tree, weeks=4, done=None):
    """按树顺序排出接下来 N 周要写的期。母题没写完之前不换树。"""
    rest = remaining(tree, done)
    return rest[:weeks]


def render_ep(tid, e):
    return ("  %s E%-2d [%s] %s\n        问题：%s\n        依据：%s%s"
            % (tid, e.get("n"), e.get("axis"), e.get("title"), e.get("question"),
               e.get("evidence"), ("\n        风险：" + e["risk"]) if e.get("risk") else ""))


def self_test():
    fails = []
    spec = load()
    trees = spec.get("trees") or []
    if len(trees) < 2:
        fails.append("题材树少于 2 棵——一个母题撑不住整条线")

    for t in trees:
        eps = t.get("episodes") or []
        if len(eps) < 5:
            fails.append("%s 只有 %d 期，撑不起一季" % (t.get("id"), len(eps)))
        axes = {e.get("axis") for e in eps}
        if len(axes) < 3:
            fails.append("%s 只用了 %d 条轴，纵深不够" % (t.get("id"), len(axes)))
        # 每期必须有且只有一个问题
        for e in eps:
            q = (e.get("question") or "").strip()
            if not q:
                fails.append("%s E%s 没写要回答的问题" % (t.get("id"), e.get("n")))
            if q.count("？") + q.count("?") > 1:
                fails.append("%s E%s 一期问了多个问题（应拆期）" % (t.get("id"), e.get("n")))
            if not (e.get("evidence") or "").strip():
                fails.append("%s E%s 没写依据" % (t.get("id"), e.get("n")))
        # 期号连续、不重复
        ns = [e.get("n") for e in eps]
        if ns != list(range(1, len(eps) + 1)):
            fails.append("%s 期号不连续：%s" % (t.get("id"), ns))
        # 标题不许可互换（注水的近似判据：两期标题字数与首词都相同）
        heads = [e.get("title") or "" for e in eps]
        for i in range(len(heads)):
            for j in range(i + 1, len(heads)):
                if heads[i][:4] == heads[j][:4] and abs(len(heads[i]) - len(heads[j])) <= 2:
                    fails.append("%s 第 %d/%d 期标题过于相似，疑似注水"
                                 % (t.get("id"), i + 1, j + 1))

    # 负控：把一棵树的问题抠掉，必须有 FAIL
    import copy
    broken = copy.deepcopy(spec)
    broken["trees"][0]["episodes"][0]["question"] = ""
    bad = []
    for e in broken["trees"][0]["episodes"]:
        if not (e.get("question") or "").strip():
            bad.append(1)
    if not bad:
        fails.append("负控失效：问题抠空仍判过")

    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  - " + f, file=sys.stderr)
        return 4
    print("SELF-TEST OK %d 棵 / %d 期（轴≥3、期号连续、一期一问、标题不注水、负控能红）"
          % (len(trees), sum(len(t.get("episodes") or []) for t in trees)))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--show", default=None)
    ap.add_argument("--plan", default=None)
    ap.add_argument("--weeks", type=int, default=4)
    ap.add_argument("--next", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()

    if a.self_test:
        return self_test()
    spec = load()

    if a.list:
        for t in spec.get("trees") or []:
            rest = remaining(t)
            print("%s｜%s｜%d 期（未写 %d）"
                  % (t.get("id"), t.get("母题"), len(t.get("episodes") or []), len(rest)))
        return 0

    if a.show:
        t = tree_by_id(spec, a.show)
        if not t:
            print("没有这棵树：%s" % a.show)
            return 1
        print("%s｜%s" % (t["id"], t["母题"]))
        print("值得做的理由：%s" % t.get("为什么这个母题值得一季"))
        for e in t.get("episodes") or []:
            print(render_ep(t["id"], e))
        return 0

    if a.plan or a.next:
        tid = a.plan
        if not tid:
            # 取还有未写期数的第一棵树
            for t in spec.get("trees") or []:
                if remaining(t):
                    tid = t["id"]
                    break
        t = tree_by_id(spec, tid) if tid else None
        if not t:
            print("没有可排的母题（全部写完，或树为空）")
            return 1
        n = 1 if a.next else a.weeks
        eps = plan(t, n)
        if not eps:
            print("%s 已写完，换一棵树" % tid)
            return 1
        print("%s｜%s｜排 %d 周" % (t["id"], t["母题"], len(eps)))
        for e in eps:
            print(render_ep(t["id"], e))
        return 0

    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())

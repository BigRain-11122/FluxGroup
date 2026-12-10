#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_batch.py — 批量出稿：一篇一个目录，只生产不发布。

CEO 2026-11-27：「本地写稿试着生产不要发表，存足够多的货」。
所以这里做的是**库存机**，不是发布器：
  · 一次按题目清单连着出 N 篇，每篇独立目录 drafts/<date>/<slug>/；
  · 每篇都过三闸（结构/严谨/权威）并把闸结论写进 manifest；
  · 状态一律 NEEDS-HUMAN —— 模型初稿永远不是可发布物；
  · 发布另走 gzh_publish，而它现在被 state/GZH-NO-PUBLISH 总闸挡着。

题目来源（按优先级，任意一处用完就换下一处）：
  1 本周/下周主题里的「篇」（THEME-SEASONS-v1.json 的 weeks）
  2 选题库 TOPICS-v4.json（按 quadrant 分池）
  3 --topic 手工指定

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_batch.py --count 3
  python3 subsidiaries/cph4/tools/fleet/gzh_batch.py --count 5 --budget-s 1800
  python3 subsidiaries/cph4/tools/fleet/gzh_batch.py --self-test
退出码：0 有产出 / 1 无产出 / 3 算力让路 / 4 自检失败
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from datetime import date, timedelta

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
sys.path.insert(0, HERE)

GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
DRAFTS = os.path.join(GZH, "drafts")
TOPICS = os.path.join(GZH, "TOPICS-v4.json")
NO_PUBLISH = os.path.join(ROOT, ".codely-cli", "state", "GZH-NO-PUBLISH")


def slugify(topic):
    """题目 → 目录名。只留中文/字母/数字，长度封顶，避免路径超长。"""
    s = re.sub(r"[^\w\u4e00-\u9fff]+", "-", topic or "").strip("-")
    return (s[:40] or "untitled")


def topic_pool(days_ahead=21):
    """按优先级把候选题目攒成一个去重列表：[{week, week_theme, topic, quadrant}]。"""
    import gzh_week
    out, seen = [], set()
    today = date.today()
    for i in range(days_ahead + 1):
        w = gzh_week.for_date(today + timedelta(days=i))
        if not w:
            continue
        for p in w.get("篇") or []:
            t = (p.get("topic") or "").strip()
            if not t or t in seen:
                continue
            seen.add(t)
            out.append({"week": w["week"], "week_theme": w["主题"],
                        "topic": t, "quadrant": p.get("quadrant") or "大众"})
    # 选题由决策器定（CEO 2026-11-29「以后选题都是你负责」）：
    # 先取 gzh_pick 按五条判据打分且过硬门槛的前几名，再退回题材树原顺序。
    try:
        import gzh_pick
        for c in [x for x in gzh_pick.candidates() if gzh_pick.enforce_gates(x)][:6]:
            title = (c.get("title") or "").strip()
            if not title or title in seen:
                continue
            seen.add(title)
            out.append({"week": c.get("tree") or "PICK", "week_theme": c.get("tree") or "",
                        "topic": title, "quadrant": "大众", "kind": "short",
                        "tree": c.get("tree"), "ep": c.get("ep"), "why": "选题器 %d 分" % c["score"]})
    except Exception:
        pass
    # 题材树次之：一个母题要连续做几周，不能一题一篇跳着来。
    # CEO 2026-11-28「题材好好做深做透」——树的次序就是"深做"的执行顺序。
    try:
        import gzh_tree
        spec = gzh_tree.load()
        for t in spec.get("trees") or []:
            for e in gzh_tree.remaining(t):
                title = (e.get("title") or "").strip()
                if not title or title in seen:
                    continue
                seen.add(title)
                # 树里的期一律走短篇：CEO 2026-11-28「不要长篇大论，尽量分很多期」。
                out.append({"week": t["id"], "week_theme": t["母题"],
                            "topic": title, "quadrant": "大众", "kind": "short",
                            "tree": t["id"], "ep": e.get("n")})
    except Exception:
        pass
    try:
        d = json.load(open(TOPICS, encoding="utf-8"))
        for t in d.get("topics") or []:
            title = (t.get("title") or "").strip()
            if not title or title in seen:
                continue
            seen.add(title)
            out.append({"week": "POOL", "week_theme": t.get("cat") or "",
                        "topic": title,
                        "quadrant": "硬核" if t.get("cat") == "A" else "大众"})
    except Exception:
        pass
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=3)
    ap.add_argument("--budget-s", type=int, default=1500, help="整批总预算；到点收工")
    ap.add_argument("--per-s", type=int, default=420, help="单篇预算（含一次重写）")
    ap.add_argument("--topic", action="append", default=None)
    ap.add_argument("--kind", default="auto", choices=["auto", "long", "short"])
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()

    if a.self_test:
        pool = topic_pool(3)
        fails = []
        if not pool:
            fails.append("候选题目为空——周主题与选题库都没读到")
        if slugify("") != "untitled" or "/" in slugify("a/b"):
            fails.append("slugify 没处理空值或斜杠")
        # 总闸必须在：只生产不发布的时期，发布器必须被挡住
        if not os.path.exists(NO_PUBLISH):
            fails.append("发布总闸不在（%s）——库存期绝不允许发布" % NO_PUBLISH)
        if fails:
            print("SELF-TEST FAIL", file=sys.stderr)
            for f in fails:
                print("  -", f, file=sys.stderr)
            return 4
        print("SELF-TEST OK 3/3（题池非空/slug 安全/发布总闸在）")
        return 0

    import gzh_write
    today = date.today().isoformat()
    pool = ([{"week": "MANUAL", "week_theme": "手工", "topic": t, "quadrant": "硬核"}
             for t in a.topic] if a.topic else topic_pool())
    if not pool:
        print("没有可选题目。")
        return 1

    # 跳过今天已经出过的题（幂等：反复跑不会重复烧算力）
    done = set()
    base = os.path.join(DRAFTS, today)
    if os.path.isdir(base):
        for n in os.listdir(base):
            done.add(n)

    t0 = time.time()
    made, skipped = [], []
    for item in pool:
        if len(made) >= a.count or time.time() - t0 > a.budget_s:
            break
        slug = slugify(item["topic"])
        if slug in done:
            skipped.append(slug)
            continue
        left = a.budget_s - (time.time() - t0)
        if left < 90:
            break
        print("\n=== [%d/%d] %s（%s）===" % (len(made) + 1, a.count, item["topic"], item["quadrant"]))
        rc, info = gzh_write.write_one(
            {"week": item["week"], "主题": item["week_theme"],
             "from": today, "to": today, "关键词": []},
            item["topic"], item["quadrant"], item.get("kind") or a.kind,
            attempts=2, budget_s=min(a.per_s, int(left)), slug=slug)
        if rc == 3:
            print("[batch] 算力让路，收工")
            break
        if rc in (0, 2):
            # 出稿后立刻跑后段（重排/图位/渲染/门禁/发布包）：24 小时无人值守时，
            # "写了但没做后段"等于没产出——夜里没人会补这一步。
            try:
                import gzh_pipeline
                prc, pwhy = gzh_pipeline.post(slug)
                print("[post] %s %s" % (slug, pwhy))
            except Exception as e:  # noqa: BLE001
                print("[post] 后段没跑起来：%s" % str(e)[:60])
            made.append((slug, rc, info.get("chars"), info.get("gate_rc")))
        else:
            print("[batch] 该篇未出稿：%s" % (info or {}).get("why"))

    print("\n库存新增 %d 篇（跳过已存在 %d 篇）｜用时 %.0fs"
          % (len(made), len(skipped), time.time() - t0))
    for slug, rc, chars, gates in made:
        print("  %-42s %s 字｜闸 %s" % (slug[:42], chars,
                                      ",".join("%s=%s" % (k, v) for k, v in (gates or {}).items())))
    print("状态一律 NEEDS-HUMAN；发布被 %s 挡着。" % os.path.basename(NO_PUBLISH))
    return 0 if made else 3


if __name__ == "__main__":
    sys.exit(main())

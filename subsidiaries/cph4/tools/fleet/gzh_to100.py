#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_to100.py — 把成稿逐篇调到 100 分的调试循环。

CEO 2026-12-01「不断调试，把成稿都优化到100分」。

每轮对每篇：
  ① 打分（gzh_score 四项口径）
  ② 按缺项派修：
       缺发布包 → 重排/图位/渲染/发布包（纯 CPU，可自动）
       打磨缺   → 跑一次 gzh_look --fix 再重判 strict
       准入缺但只是格式类 → 同上
       缺素材 / 事实类红 / 专家 FAIL → **不自动改内容**，输出"要补什么"
  ③ 复评并记一笔到 state/to100.jsonl

为什么内容类不自动改：编造与主张只能靠素材与人，交给模型重写只会换一批编造
（2026-12-01 实测：4 篇重写里挂掉的 3 篇全是无素材稿）。

用法：
  gzh_to100.py --rounds 2              # 全库跑两轮
  gzh_to100.py --only 萨博 --rounds 3   # 只调一篇
  gzh_to100.py --report                # 只出表，不动手
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = HERE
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
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import gzh_score  # noqa: E402
from gzh_core import gates, metrics, state  # noqa: E402

GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
LEDGER = os.path.join(GZH, "state", "to100.jsonl")
CONTENT_SEATS = {"事实", "权威", "主张", "不骗人", "有观点", "跟我有关", "有用", "读者价值"}


def _sh(script, *args, timeout=300):
    p = subprocess.run([sys.executable, os.path.join(TOOLS, script)] + list(args),
                       capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def build_package(d):
    """重排 → 图位 → 渲染 → 发布包。只补缺的，不覆盖已有的。"""
    did = []
    if not os.path.exists(os.path.join(d, "draft.display.md")):
        _sh("gzh_look.py", "--in", os.path.join(d, "draft.md"), "--fix")
        did.append("look")
    if not os.path.exists(os.path.join(d, "IMAGES.json")):
        _sh("gzh_images.py", "--plan", os.path.join(d, "draft.md"))
        did.append("images")
    if not os.path.exists(os.path.join(d, "draft.wechat.html")):
        _sh("gzh_render.py", "--in", os.path.join(d, "draft.display.md"))
        did.append("render")
    if not os.path.exists(os.path.join(d, "RELEASE.md")):
        import gzh
        try:
            open(os.path.join(d, "RELEASE.md"), "w", encoding="utf-8").write(gzh._release_md(d))
            did.append("release")
        except Exception:
            pass
    return did


def fix_once(d):
    """尝试一轮机械修。返回做了什么。"""
    acts = []
    s = gzh_score.score(d, cache={d: (0.0, -1)})          # 先不算专家，省时间
    if s["素材"] < 15:
        pass                                              # 素材要靠人查，不在这里动
    if s.get("打磨缺") or s["打磨"] == 0.0:
        _sh("gzh_look.py", "--in", os.path.join(d, "draft.md"), "--fix")
        acts.append("look")
    if s["发布包"] < 10:
        acts += build_package(d)
    # 闸结论可能已经旧了，修完重判两档
    gates.run(d, "admission", write=True)
    gates.run(d, "strict", write=True)
    state.refresh(d, "to100 调试")
    return acts


def deficits(d, full=True):
    """这篇还差什么（人能读的清单）。"""
    s = gzh_score.score(d) if full else gzh_score.score(d, cache={d: (0.0, -1)})
    out = []
    for k in ("准入缺", "打磨缺"):
        if s.get(k):
            out.append("%s：%s" % (k.replace("缺", ""), "、".join(s[k])))
    if s["素材"] < 15:
        out.append("素材：%s" % (s.get("素材说明") or "缺 SOURCES.md 或未探活"))
    if s["专家"] < 15:
        out.append("专家：%s" % (s.get("专家说明") or "有席位 FAIL"))
    if s["发布包"] < 10:
        out.append("发布包：未齐")
    return s["总分"], out


def research_brief(d):
    """缺素材时给检索清单：题目 + 该找哪三类事实。"""
    title = ""
    try:
        for ln in open(os.path.join(d, "THESIS.md"), encoding="utf-8"):
            if ln.startswith("# "):
                title = ln[2:].replace("论点卡：", "").strip()
                break
    except Exception:
        title = os.path.basename(d)
    return ("搜索：「%s」；要 3-5 条带出处的可引用事实（结构/工艺/年代/对比数据），"
            "并写明存在的分歧" % title)


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="把成稿调到 100 分")
    ap.add_argument("--only", default=None)
    ap.add_argument("--rounds", type=int, default=1)
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--seats", action="store_true", help="连专家席一起算（慢）")
    a = ap.parse_args(argv)
    rows = [r for r in metrics.scan() if not a.only or a.only in r["slug"]]
    rows = [r for r in rows if os.path.exists(os.path.join(r["dir"], "draft.md"))]
    for rnd in range(1, a.rounds + 1):
        print("== 第 %d 轮（%d 篇）" % (rnd, len(rows)))
        for r in rows:
            d = r["dir"]
            before, _ = deficits(d, full=a.seats)
            acts = [] if a.report else fix_once(d)
            after, todolist = deficits(d, full=a.seats)
            tag = "满 100" if after >= 99.5 else ("%+.1f" % (after - before))
            print("  %-40s %5.1f → %5.1f %s%s" % (r["slug"][:40], before, after, tag,
                                                  ("｜重做了:" + ",".join(acts)) if acts else ""))
            if after < 99.5 and todolist:
                for x in todolist[:3]:
                    print("       - %s" % x)
                if any("素材" in x for x in todolist):
                    print("       - 建议：%s" % research_brief(d))
            os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
            with open(LEDGER, "a", encoding="utf-8") as f:
                f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "dir": d,
                                    "round": rnd, "before": before, "after": after,
                                    "acts": acts, "todo": todolist}, ensure_ascii=False) + "\n")
    full = 0
    for r in rows:
        if deficits(r["dir"], full=False)[0] >= 99.5:
            full += 1
    # 专家席要跑二十个判定，单轮太慢；这里分开报，避免"没跑专家"被算成扣分或满分
    print("\n机检满分（不含专家席）：%d / %d" % (full, len(rows)))
    print("说明：专家席 15 分需逐篇跑 gzh_panel2 才计分，"
          "用 `gzh_score.py --only <slug>` 单独核。")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

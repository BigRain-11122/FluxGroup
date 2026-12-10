#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_status.py — 一屏：哪些期可发、哪些待修、哪些待人签、还缺什么。

只读，不改任何东西。CEO 偶尔过来看一眼，就该看到"现在能发什么、卡在哪一步"。
"""
from __future__ import annotations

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
DRAFTS = os.path.join(GZH, "drafts")


def rows():
    out = []
    for d in sorted(glob.glob(os.path.join(DRAFTS, "*", "*"))):
        if "_quarantine" in d:
            continue
        dp = os.path.join(d, "draft.md")
        if not os.path.exists(dp):
            if os.path.exists(os.path.join(d, "THESIS.md")):
                out.append({"dir": os.path.relpath(d, DRAFTS), "state": "待写（论点卡已备）",
                            "title": "", "sign": False})
            continue
        md = open(dp, encoding="utf-8").read()
        title = md.splitlines()[0].lstrip("# ").strip() if md.startswith("# ") else ""
        has_html = os.path.exists(os.path.join(d, "draft.wechat.html"))
        has_rel = os.path.exists(os.path.join(d, "RELEASE.md"))
        has_img = os.path.exists(os.path.join(d, "IMAGES.json"))
        sign = os.path.exists(os.path.join(d, "SIGNOFF.md"))
        if has_html and has_rel and has_img:
            state = "可发（差人签）" if not sign else "可发（已签）"
        elif has_html:
            state = "待修（缺发布包或图位）"
        else:
            state = "在写（未渲染）"
        out.append({"dir": os.path.relpath(d, DRAFTS), "state": state, "title": title, "sign": sign})
    return out


def tree_left():
    try:
        t = json.load(open(os.path.join(GZH, "TOPIC-TREES-v1.json"), encoding="utf-8"))
    except Exception:
        return []
    done = " ".join(os.path.basename(d) for d in glob.glob(os.path.join(DRAFTS, "*", "*")))
    left = []
    for tr in t.get("trees") or []:
        for e in tr.get("episodes") or []:
            slug = re.sub(r"[^\w\u4e00-\u9fff]+", "-", e["title"]).strip("-")
            if slug not in done:
                left.append((tr["id"], e["n"], e["title"]))
    return left


def main():
    rs = rows()
    ok = [r for r in rs if r["state"].startswith("可发")]
    wait = [r for r in rs if r["state"].startswith("待写")]
    other = [r for r in rs if r not in ok and r not in wait]
    print("# 公众号一屏（%s）" % __import__("datetime").datetime.now().isoformat(timespec="minutes"))
    print("\n## 可发（%d）" % len(ok))
    for r in ok:
        print("- %s｜%s" % (r["title"][:34] or r["dir"], r["state"]))
    print("\n## 在写/待修（%d）" % len(other))
    for r in other[:10]:
        print("- %s｜%s" % (r["title"][:34] or r["dir"], r["state"]))
    print("\n## 论点卡已备、等算力（%d）" % len(wait))
    for r in wait[:10]:
        print("- %s" % r["dir"])
    left = tree_left()
    print("\n## 题目库存：未写 %d 期（前十）" % len(left))
    for tid, n, t in left[:10]:
        print("- [%s #%d] %s" % (tid, n, t))
    return 0


if __name__ == "__main__":
    sys.exit(main())

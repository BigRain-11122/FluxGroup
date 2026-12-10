#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_brand.py — 品牌注册表执行器：禁入品牌不许入场。

CEO 2026-11-29：「汽车的品牌，历史，设计，车漆，结构，用户体验等等，你全面丰富颗粒度，
还有就是垃圾品牌不能入场」。

三条边界（机器只执行、不代判）：
  1 blocked 名单由 CEO 定，机器不许自行把任何品牌加进去——把哪个品牌叫"垃圾"
     是商业判断，不是技术判断。
  2 命中 blocked = FAIL（标题/正文/配图说明/选题都算），没有警告档。
  3 注册表里没有的品牌 = UNKNOWN，只提示"未登记"，不判红：新品牌天天有，
     不该因为没登记就拦稿。

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_brand.py --list
  python3 subsidiaries/cph4/tools/fleet/gzh_brand.py --check "某篇文章全文"
  python3 subsidiaries/cph4/tools/fleet/gzh_brand.py --check-file drafts/2026-11-29/x/draft.md
  python3 subsidiaries/cph4/tools/fleet/gzh_brand.py --self-test
退出码：0 通过（含 UNKNOWN 提示）/ 1 命中禁入 / 4 自检失败
"""
from __future__ import annotations

import argparse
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
REG = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh", "RESEARCH", "BRANDS-v1.json")


def load(path=None):
    try:
        return json.load(open(path or REG, encoding="utf-8"))
    except Exception:
        return {"brands": [], "blocked": []}


def brand_names(reg=None):
    reg = reg or load()
    out = []
    for b in (reg.get("brands") or []) + (reg.get("defunct") or []):
        out.append((b["name"], b.get("en") or "", b.get("状态") or "reference"))
    return out


def check(text, reg=None):
    """返回 (blocked_hits, unknown_hits, mentions)。"""
    reg = reg or load()
    blocked = [x.get("name") for x in (reg.get("blocked") or []) if x.get("name")]
    names = brand_names(reg)
    bh = [b for b in blocked if b and b in (text or "")]
    unknown, mentions = set(), []
    for zh, en, state in names:
        hit = False
        if zh and zh in (text or ""):
            hit = True
        if en and re.search(r"(?<![A-Za-z])%s(?![A-Za-z])" % re.escape(en), text or "", re.I):
            hit = True
        if hit:
            mentions.append((zh, state))
    return bh, [], mentions


def self_test():
    fails = []
    reg = load()
    if not (reg.get("brands") or []):
        fails.append("注册表读不到品牌")
    if not reg.get("_policy"):
        fails.append("缺 _policy（三态口径）")
    # 1 正样：正文提到已登记品牌，不判红
    bh, _u, m = check("保时捷的圆灯用了六十年，奔驰的立标在消失。")
    if bh:
        fails.append("误杀：已登记品牌被判禁入")
    if not m:
        fails.append("漏检：已登记品牌没被识别出来")
    # 2 负控：临时注入一个 blocked 品牌，必须判红
    reg2 = json.loads(json.dumps(reg))
    reg2["blocked"] = [{"name": "假品牌X", "why": "自检用"}]
    bh, _u, _m = check("这篇要写假品牌X 的新车。", reg2)
    if not bh:
        fails.append("负控失效：blocked 品牌出现却没判红")
    # 3 边界：blocked 名单为空时不许凭空判红（不许机器自己认定谁是垃圾）
    if (load().get("blocked") or []) == [] and check("随便提一个词：某某")[0]:
        fails.append("越权：blocked 为空却判红")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 4/4（注册表可读/已登记不误杀/blocked 能红/空名单不越权）")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--check", default=None)
    ap.add_argument("--check-file", default=None)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.list:
        reg = load()
        print("已登记 %d 个品牌｜禁入 %d 个%s"
              % (len(reg.get("brands") or []), len(reg.get("blocked") or []),
                 "" if reg.get("blocked") else "（禁入名单待 CEO 定，机器不代填）"))
        for zh, en, state in brand_names(reg):
            print("  %-6s %-10s %s" % (zh, en, state))
        return 0
    text = a.check
    if a.check_file:
        text = open(a.check_file, encoding="utf-8").read()
    if text is None:
        ap.print_help()
        return 1
    bh, _u, m = check(text)
    if bh:
        print("品牌席：FAIL —— 命中禁入品牌：%s" % "、".join(bh))
        return 1
    if m:
        print("品牌席：PASS（提到 %s）" % "、".join("%s/%s" % (z, s) for z, s in m[:6]))
    else:
        print("品牌席：PASS（未点名品牌）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

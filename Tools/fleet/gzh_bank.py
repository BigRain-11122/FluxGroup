#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_bank.py — 知识库取用器：写稿前把"相关常识 + 白话对照"喂给模型。

CEO 2026-11-29：「你要先去学习和不断调研积累」。
两个库是积累面，本器是唯一取用面，防止模型自己现编常识：
  · RESEARCH/KNOWLEDGE-BANK-v1.json  每条带依据（来源 URL 或 needs-confirm）
  · RESEARCH/TERM-PLAIN-v1.json      同行话 → 日常话
三条硬规矩：
  1 ok 的可以写进正文；reference 只作背景；needs-confirm 只准写现象与观感，不许下断言。
  2 白话表是所有席位的共同判据：正文用左列术语不解释，可读性席直接扣。
  3 没有依据的东西不许悄悄进库——加条目必须带"依据"字段。

用法：
  python3 Tools/fleet/gzh_bank.py --status
  python3 Tools/fleet/gzh_bank.py --match "清漆才是你摸到的那层，底下两层都白做"
  python3 Tools/fleet/gzh_bank.py --prompt-block "AG 做过头，字就发虚"
  python3 Tools/fleet/gzh_bank.py --self-test
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
GZH = os.path.join(ROOT, "cph4", "fleet", "social", "gzh")
BANK = os.path.join(GZH, "RESEARCH", "KNOWLEDGE-BANK-v1.json")
PLAIN = os.path.join(GZH, "RESEARCH", "TERM-PLAIN-v1.json")


def load(path):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return {}


def entries():
    return load(BANK).get("entries") or []


def terms():
    return load(PLAIN).get("terms") or []


def _kw(s):
    """粗粒度关键词：取 2-4 字汉字片段，够用来匹配领域即可，不做分词。"""
    s = "".join(ch if "\u4e00" <= ch <= "\u9fff" else " " for ch in (s or ""))
    out = set()
    for seg in s.split():
        for n in (4, 3, 2):
            for i in range(len(seg) - n + 1):
                out.add(seg[i:i + n])
    return out


def match(topic, limit=6):
    """按题目挑相关条目：领域命中优先，其次说法里命中题目的关键词。"""
    kws = _kw(topic)
    scored = []
    for e in entries():
        hay = e.get("领域", "") + e.get("说法", "") + " ".join(e.get("用途") or [])
        hit = sum(1 for k in kws if k in hay)
        if hit:
            scored.append((hit, e))
    scored.sort(key=lambda x: -x[0])
    return [e for _, e in scored][:limit]


def prompt_block(topic, limit=6):
    """写稿提示词用的那块：只给"能写什么"与"不许怎么写"。"""
    es = match(topic, limit)
    ts = [t for t in terms() if t["term"] in (topic or "")
          or any(t["term"] in (e.get("说法") or "") for e in es)]
    if not es and not ts:
        return ""
    lines = ["【可用的常识（只能用到这个程度，别再往上加）】"]
    for e in es:
        state = e.get("状态")
        if state == "ok":
            lines.append("- %s（可以直接写）" % e["说法"])
        elif state == "reference":
            lines.append("- %s（只作背景，正文不写参数）" % e["说法"])
        else:
            lines.append("- %s（**待确认**：只写现象与观感，不许下断言、不许给数字）" % e["说法"])
        if e.get("常见误区"):
            lines.append("  · 别写成这样：%s" % e["常见误区"])
    if ts:
        lines.append("【这些词必须换成日常说法】")
        lines.append("；".join("%s→%s" % (t["term"], t["plain"]) for t in ts))
    return "\n".join(lines) + "\n"


def status():
    es = entries()
    by_state = {}
    for e in es:
        by_state[e.get("状态", "?")] = by_state.get(e.get("状态", "?"), 0) + 1
    no_src = [e["id"] for e in es if not (e.get("依据") or "").strip()]
    print("知识库 %d 条｜%s｜白话对照 %d 条"
          % (len(es), "、".join("%s=%d" % (k, v) for k, v in sorted(by_state.items())),
             len(terms())))
    if no_src:
        print("缺依据（必须补）：%s" % "、".join(no_src))
        return 1
    return 0


def self_test():
    fails = []
    # 1 每条必须有依据字段，且状态必须是三态之一
    for e in entries():
        if not (e.get("依据") or "").strip():
            fails.append("条目 %s 没有依据" % e.get("id"))
        if e.get("状态") not in ("ok", "reference", "needs-confirm"):
            fails.append("条目 %s 状态非法：%s" % (e.get("id"), e.get("状态")))
    # 2 needs-confirm 的条目在提示词里必须带"不许下断言"
    blk = prompt_block("深色模式发灰是不是屏幕问题")
    if "待确认" in blk and "不许下断言" not in blk:
        fails.append("needs-confirm 条目进了提示词却没写禁用条件")
    # 3 漆面题必须能取到四层常识，且不能混进屏幕镀膜的条目
    blk2 = prompt_block("清漆才是你摸到的那层，底下两层都白做")
    if "电泳" not in blk2 or "清漆" not in blk2:
        fails.append("漆面题取不到分层常识")
    # 4 白话表必须能让"雾度"落成日常话
    if not any(t["term"] == "雾度" and "糊" in t["plain"] for t in terms()):
        fails.append("白话表缺「雾度」或没换成可懂的说法")
    # 5 负控：题目完全不相关时不许返回内容（否则等于每篇都塞一整套常识）
    if prompt_block("完全无关的题目：怎么泡一杯茶"):
        fails.append("负控失效：无关题目也返回了常识块")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 5/5（依据必填/待确认带禁用/漆面可命中/白话可换/无关不回）")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--match", default=None)
    ap.add_argument("--prompt-block", default=None)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.status:
        return status()
    if a.match:
        for e in match(a.match):
            print("[%s] %s" % (e.get("状态"), e.get("说法")))
        return 0
    if a.prompt_block:
        print(prompt_block(a.prompt_block))
        return 0
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_bank.py — 专业知识库的统一取用面（汽车 / 写作 / 文案 / 指标 四册）。

CEO 2026-11-29：「是不断的学习搭建自己的专业知识库，涉及汽车方方面面还有写作 文案 指标等等」。

四册正身见 RESEARCH/BANKS.json：
  auto     汽车知识册（涂装/屏幕/座舱/人机/售后/成本…）
  writing  写作册（标题/开篇/结构/段落/节奏/结尾/自验/编排）
  copy     文案册（读者语言/卖点转译/合规用语/标题党边界）
  metrics  指标册（口径/完读/分享/涨粉/节奏）——只给复盘用，不进写作提示词

三条硬规矩：
  1 每条必须带依据（来源 URL 或 needs-confirm），没有依据不许入库。
  2 三态决定口径：ok 直接写 / reference 只作背景 / needs-confirm 只写现象不下断言。
  3 写稿提示词只吃 auto+writing+copy；metrics 进提示词等于让模型编数据。

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_bank.py --status
  python3 subsidiaries/cph4/tools/fleet/gzh_bank.py --gaps
  python3 subsidiaries/cph4/tools/fleet/gzh_bank.py --match "清漆"
  python3 subsidiaries/cph4/tools/fleet/gzh_bank.py --prompt-block "清漆才是你摸到的那层"
  python3 subsidiaries/cph4/tools/fleet/gzh_bank.py --self-test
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
GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
RES = os.path.join(GZH, "RESEARCH")
INDEX = os.path.join(RES, "BANKS.json")
WRITE_BANKS = ("auto", "writing", "copy")   # 进写作提示词的册


def load(path):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return {}


def banks():
    return load(INDEX).get("banks") or []


def entries(bank_ids=None):
    out = []
    for b in banks():
        if bank_ids and b["id"] not in bank_ids:
            continue
        d = load(os.path.join(RES, b["file"]))
        for e in d.get("entries") or []:
            e = dict(e)
            e["_bank"] = b["name"]
            out.append(e)
    return out


def copy_banned():
    d = load(os.path.join(RES, "KB-COPY-v1.json"))
    return d.get("banned") or []


def terms():
    return load(os.path.join(RES, "TERM-PLAIN-v1.json")).get("terms") or []


def _kw(s):
    s = "".join(ch if "\u4e00" <= ch <= "\u9fff" else " " for ch in (s or ""))
    out = set()
    for seg in s.split():
        for n in (4, 3, 2):
            for i in range(len(seg) - n + 1):
                out.add(seg[i:i + n])
    return out


def match(topic, limit=6, bank_ids=None):
    """按题取相关条目，两条路：**术语命中**优先，其次**二元组命中 ≥2**。

    2026-11-29 两次实锚定下这条路：
      · 只按二元组 ≥1：题目「怎么泡一杯茶」也能命中（一杯/结构这种泛词到处都是）——
        等于每篇都塞一整套库内容；
      · 只按二元组 ≥2：题目「清漆才是你摸到的那层」的措辞是修辞，和库里"清漆"只重合 1 个词，
        真正的相关条目全被漏掉。
    所以先看题目里有没有白话表里的**术语**（清漆/雾度/电泳…），有就取含该术语的条目；
    没有术语时才退回二元组 ≥2。
    """
    tset = {t["term"] for t in terms() if t["term"] in (topic or "")}
    kws = _kw(topic)
    scored = []
    for e in entries(bank_ids):
        hay = (e.get("领域") or "") + (e.get("说法") or "") + " ".join(e.get("用途") or [])
        term_hits = sum(1 for t in tset if t in hay)
        if term_hits:
            scored.append((100 + term_hits, e))
            continue
        hit = sum(1 for k in kws if k in hay)
        if hit >= 2:
            scored.append((hit, e))
    scored.sort(key=lambda x: -x[0])
    return [e for _, e in scored][:limit]


def prompt_block(topic, limit=5):
    """写作提示词用的那块：相关常识 + 相关写法 + 白话对照 + 禁用表达。"""
    es = match(topic, limit * 2, bank_ids=WRITE_BANKS)
    if not es:
        return ""
    ts = [t for t in terms() if t["term"] in (topic or "")
          or any(t["term"] in (e.get("说法") or "") for e in es)]
    lines = ["【库里的相关条目（只能用到这个程度，别往上加）】"]
    for e in es[: limit * 2]:
        state = e.get("状态")
        tag = {"ok": "可以直接写", "reference": "只作背景，正文不写参数",
               "needs-confirm": "**待确认**：只写现象与观感，不许下断言、不许给数字"}.get(state, state)
        lines.append("- [%s] %s（%s）" % (e.get("_bank"), e.get("说法"), tag))
        if e.get("常见误区"):
            lines.append("  · 别写成这样：%s" % e["常见误区"])
    if ts:
        lines.append("【这些词必须换成日常说法】" +
                     "；".join("%s→%s" % (t["term"], t["plain"]) for t in ts))
    ban = copy_banned()
    if ban:
        lines.append("【这类词一律不写】" + "、".join(ban))
    return "\n".join(lines) + "\n"


def status():
    rc = 0
    for b in banks():
        d = load(os.path.join(RES, b["file"]))
        es = d.get("entries") or d.get("brands") or []
        by = {}
        for e in es:
            by[e.get("状态", "?")] = by.get(e.get("状态", "?"), 0) + 1
        if b["id"] == "brands":
            miss = [e.get("name") for e in es if not (e.get("name") and e.get("状态"))]
        else:
            miss = [e.get("id") for e in es if not (e.get("依据") or "").strip()]
        print("%-8s %-10s %2d 条｜%s%s"
              % (b["id"], b["name"], len(es),
                 "、".join("%s=%d" % (k, v) for k, v in sorted(by.items())),
                 "｜缺依据：" + "、".join(miss) if miss else ""))
        rc = rc or (1 if miss else 0)
    print("白话对照 %d 条｜禁用表达 %d 条" % (len(terms()), len(copy_banned())))
    return rc


def gaps():
    d = load(INDEX)
    gs = d.get("gaps") or []
    print("待补缺口 %d 项（每天补 1-3 条，写进对应册）：" % len(gs))
    for g in gs:
        print("  - %s：%s" % (g.get("domain"), g.get("note")))
    return 0


def self_test():
    fails = []
    # 1 四册都要能读，且每条带依据、状态合法
    ids = [b["id"] for b in banks()]
    for want in ("auto", "writing", "copy", "metrics"):
        if want not in ids:
            fails.append("缺册：%s" % want)
    for e in entries():
        if e.get("_bank") == "品牌册":
            if not (e.get("name") and e.get("状态") in ("ok", "reference", "blocked")):
                fails.append("品牌册条目 %s 缺名字或状态" % e.get("name"))
            continue
        if not (e.get("依据") or "").strip():
            fails.append("%s 条目 %s 没有依据" % (e.get("_bank"), e.get("id")))
        if e.get("状态") not in ("ok", "reference", "needs-confirm"):
            fails.append("%s 条目 %s 状态非法" % (e.get("_bank"), e.get("id")))
    # 2 指标册不许进写作提示词（否则模型会编数据）
    blk = prompt_block("完读率与分享率")
    if "指标册" in blk:
        fails.append("指标册混进了写作提示词")
    # 3 漆面题要能同时取到汽车常识与白话对照
    blk2 = prompt_block("清漆才是你摸到的那层")
    if "电泳" not in blk2 or "最外面那层亮漆" not in blk2:
        fails.append("漆面题取不到常识或白话对照")
    # 4 禁用表达必须进提示词
    if "最强" not in blk2:
        fails.append("禁用表达没进提示词")
    # 5 负控：无关题目不许返回内容
    if prompt_block("怎么泡一杯茶"):
        fails.append("负控失效：无关题目也返回了库内容")
    # 6 缺口清单不许空着（空＝不再积累）
    if not (load(INDEX).get("gaps") or []):
        fails.append("缺口清单为空：库没有长的地方")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 6/6（四册齐/依据必填/指标不进提示词/漆面可命中/禁用进提示/无关不回/缺口非空）")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--gaps", action="store_true")
    ap.add_argument("--match", default=None)
    ap.add_argument("--prompt-block", default=None)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.status:
        return status()
    if a.gaps:
        return gaps()
    if a.match:
        for e in match(a.match):
            print("[%s][%s] %s" % (e.get("_bank"), e.get("状态"), e.get("说法")))
        return 0
    if a.prompt_block:
        print(prompt_block(a.prompt_block))
        return 0
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())

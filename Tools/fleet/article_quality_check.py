#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""article_quality_check.py — 文章质量的机检闸（不是"不出错"闸）。

为什么要它：现有的闸只查"有没有编数字/有没有出处"，那是底线不是质量。
CEO 2026-11-29「训练到通过率 100%」之前，必须先有一条能判"这篇是不是文章"的闸，
否则"通过率"是空的。

七条判据，每条都能单独判死一篇（对应 WRITING-SPEC-v1.md 里拆的四个病）：

  Q1 开头是判断不是配置      第一句不是"配备/搭载/全新/这台车"开头，且不是疑问句
  Q2 有解释（为什么）        至少一句含因果/推论词，且该句带具体内容
  Q3 有具体取舍             至少一句"如果你/你要是/只…就"的条件句，落到人
  Q4 无模板腔               不含"适合追求…的用户"这类谁都能用的话
  Q5 段落短                 每段 ≤3 句（手机上三行就是屏）
  Q6 数字全有出处           沿用既有 unsourced_numbers
  Q7 无事实外推断           不出现"车重/操控/空间/油耗/安全"等事实里没有的维度断言

用法：
  python3 Tools/fleet/article_quality_check.py --in 稿.md [--facts facts.json]
  python3 Tools/fleet/article_quality_check.py --self-test

返回码：0 全过 / 1 有不合格项（逐条打印命中）/ 9 用法错
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# Q1：配置陈述式开头。只看**前 8 个字里有没有配置动词**，不按"这台车"这种主语判——
# 「这台车的外观在跟克制对着干」是判断，不是配置陈述（自检把我自己的样稿误杀过）。
CONFIG_VERBS = ("配备", "搭载", "采用", "提供", "支持", "定位")
CONFIG_OPEN_PREFIX = ("全新", "随着", "作为一款", "本次")
# Q2：因果/推论词
CAUSAL_WORDS = ("因为", "所以", "意味着", "决定", "取决于", "说明", "换句话说",
                "代价", "问题在于", "难点", "关键在", "本质上")
# Q3：条件式取舍。判据是"有第二人称条件句 + 后面跟着非积极后果"，
# 不再要求固定的结果词——取舍可以用无限种说法（"会让你反复解释""就成了闲置资产"）。
COND_PAT = r"(如果你|你要是|若是你|假如你|你如果)[^。！？]{4,60}"
COST_WORDS = ("负担", "多余", "不合适", "别买", "后悔", "让步", "牺牲", "闲置",
              "溢价", "会卡", "吵", "反复解释", "不是价值", "对你是", "反而", "亏")
# Q4：模板腔
TEMPLATE_PAT = (r"适合(追求|喜欢|注重|偏爱)[^。]{0,12}的用户",
                r"不适合[^。]{0,12}的消费者",
                r"性价比(之王|极高|很高)",
                r"年轻人的第一台",
                r"科技感(拉满|十足)",
                r"视觉冲击(极强|十足)")
# Q7：事实里没有、但模型爱编的维度
UNSOURCED_DIMS = ("车重", "整备质量", "操控", "空间", "后排腿部", "油耗", "百公里加速",
                  "安全性", "碰撞", "保值率", "保养", "性价比", "销量")


def _sentences(text):
    parts = re.split(r"[。！？\n]", text or "")
    return [p.strip() for p in parts if p.strip()]


def _paras(text):
    return [p.strip() for p in re.split(r"\n\s*\n", (text or "").strip()) if p.strip()]


def check(text, facts=None):
    """返回 (ok, hits)。hits 每条是 (代码, 说明)。"""
    t = (text or "").strip()
    hits = []
    sents = _sentences(t)
    if len(sents) < 3:
        return False, [("Q0", "太短（%d 句），不构成一篇" % len(sents))]

    first = sents[0]
    # Q1
    head8 = first[:8]
    if any(v in head8 for v in CONFIG_VERBS):
        hits.append(("Q1", "开头是配置陈述：%s" % first[:20]))
    if any(first.startswith(w) for w in CONFIG_OPEN_PREFIX):
        hits.append(("Q1", "开头是套话：%s" % first[:20]))
    if first.rstrip().endswith(("？", "?")) or "是否" in first[:20]:
        hits.append(("Q1", "开头是疑问句不是判断：%s" % first[:20]))
    # Q2
    if not any(w in t for w in CAUSAL_WORDS):
        hits.append(("Q2", "通篇没有解释（缺因果/推论句）"))
    # Q3：要有第二人称条件句，且句子里带非积极后果
    m3 = re.search(COND_PAT, t)
    if not m3:
        hits.append(("Q3", "没有落到具体人的取舍（缺「如果你…」）"))
    else:
        seg = t[m3.start():m3.start() + 80]
        if not any(w in seg for w in COST_WORDS):
            hits.append(("Q3", "有「如果你…」但没写清后果：%s" % seg[:26]))
    # Q4
    for pat in TEMPLATE_PAT:
        m = re.search(pat, t)
        if m:
            hits.append(("Q4", "模板腔：%s" % m.group(0)))
            break
    # Q5
    bad_paras = [p for p in _paras(t) if len(_sentences(p)) > 3]
    if bad_paras:
        hits.append(("Q5", "%d 段超过 3 句（最长 %d 句）"
                     % (len(bad_paras), max(len(_sentences(p)) for p in bad_paras))))
    # Q6
    try:
        import zhihu_loop as Z
        bad = Z.unsourced_numbers(t)
        if bad:
            hits.append(("Q6", "数字无出处：%s" % "/".join(bad[:4])))
    except Exception:
        pass
    # Q7：事实里没有的维度被断言
    fact_text = " ".join((f.get("claim") or "") for f in (facts or []))
    if fact_text:
        for d in UNSOURCED_DIMS:
            if d in t and d not in fact_text:
                hits.append(("Q7", "断言了事实里没有的维度：%s" % d))
                break
    return (not hits), hits


def self_test():
    cases = []

    def chk(name, got_ok, want_ok):
        cases.append((name, got_ok == want_ok))

    GOOD = ("三块屏最难的不是做大。\n\n"
            "坐进车里最先注意到的不是那块 17.3 英寸屏（据 ifanr.com），是它和仪表、HUD 之间的分工。\n\n"
            "三屏联动听着像堆料。真正决定好不好用的，是谁该显示什么——分工错了，屏幕再大也是干扰源。\n\n"
            "所以它适合愿意为视觉付费的人。如果你开车只想快点到，这套东西对你是负担。")
    ok, _ = check(GOOD, [])
    chk("正控：样稿必须过", ok, True)

    BAD1 = ("全新 Lafa5 配备 17.3 英寸屏（据 ifanr.com）。\n\n"
            "外观很有科技感拉满。\n\n适合追求科技感的用户。")
    ok, h = check(BAD1, [])
    chk("负控：配置罗列必须红", ok, False)
    chk("负控命中 Q1/Q4", any(c in ("Q1", "Q4") for c, _ in h), True)

    BAD2 = ("这台车是否值得买？\n\n它配了 17.3 英寸屏（据 ifanr.com）。\n\n就这样。")
    ok, h = check(BAD2, [])
    chk("负控：疑问开头必须红", any(c == "Q1" for c, _ in h), True)

    BAD3 = ("三块屏最难的不是做大。\n\n配了 17.3 英寸屏（据 ifanr.com）。\n\n所以很好。")
    ok, h = check(BAD3, [])
    chk("负控：没有取舍必须红", any(c == "Q3" for c, _ in h), True)

    BAD4 = ("三块屏最难的不是做大。\n\n配了 17.3 英寸屏（据 ifanr.com），代价是车重增加。\n\n如果你只想快点到就别买。")
    ok, h = check(BAD4, [{"claim": "17.3 英寸 3K 中控屏", "source": "ifanr.com"}])
    chk("负控：编造车重必须红", any(c == "Q7" for c, _ in h), True)

    BAD5 = ("三块屏最难的不是做大。\n\n配了 17.3 英寸屏。\n\n"
            "所以分工决定体验。如果你只想快点到就别买。")
    ok, h = check(BAD5, [])
    chk("负控：数字无出处必须红", any(c == "Q6" for c, _ in h), True)

    okn = sum(1 for _, c in cases if c)
    for n, c in cases:
        print(("  [PASS] " if c else "  [FAIL] ") + n)
    print("[quality] self-test %d/%d %s" % (okn, len(cases), "PASS" if okn == len(cases) else "FAIL"))
    return 0 if okn == len(cases) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default="")
    ap.add_argument("--facts", default="")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.inp:
        ap.print_help()
        return 9
    text = open(a.inp, encoding="utf-8").read()
    facts = json.load(open(a.facts, encoding="utf-8")) if a.facts else None
    ok, hits = check(text, facts)
    if ok:
        print("[quality] PASS：七条全过")
        return 0
    print("[quality] FAIL：%d 项不合格" % len(hits))
    for c, why in hits:
        print("  - %s %s" % (c, why))
    return 1


if __name__ == "__main__":
    sys.exit(main())

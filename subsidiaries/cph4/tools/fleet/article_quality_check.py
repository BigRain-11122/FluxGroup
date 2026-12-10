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
  python3 subsidiaries/cph4/tools/fleet/article_quality_check.py --in 稿.md [--facts facts.json]
  python3 subsidiaries/cph4/tools/fleet/article_quality_check.py --self-test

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
              "溢价", "会卡", "吵", "反复解释", "不是价值", "对你是", "反而", "亏",
              # 2026-11-30 补：模型写「就不该买」被判"没写后果"，是词表漏同义，
              # 不是文章没写。判据要认同一种意思，不能只认固定几个字。
              "不该买", "不值得", "用不上", "不划算", "浪费")
# Q4：模板腔
TEMPLATE_PAT = (r"适合(追求|喜欢|注重|偏爱)[^。]{0,12}的用户",
                r"不适合[^。]{0,12}的消费者",
                r"性价比(之王|极高|很高)",
                r"年轻人的第一台",
                r"科技感(拉满|十足)",
                r"视觉冲击(极强|十足)")
# Q7：事实里没有、但模型爱编的维度
# 2026-11-29 夜补：9B 写 Lafa5（事实只有屏/芯片/轮毂/套件）时第一句就写「难弥补动力的短板」
# ——原来的表里没有"动力"，七条全过。模型爱用这种"我不确定但我敢下结论"的维度收尾，
# 所以表要覆盖到它能凭空断言的常见项；事实里出现过的词一律放行（见 check）。
UNSOURCED_DIMS = ("车重", "整备质量", "操控", "空间", "后排腿部", "油耗", "百公里加速",
                  "安全性", "碰撞", "保值率", "保养", "性价比", "销量",
                  "动力", "加速", "续航", "底盘", "悬挂", "隔音", "噪音",
                  "后备箱", "储物", "空调", "转向")

# 多义维度：只有挨着这些语境词时才算"断言了该维度"（判据见 Q7）。
# 「空间」在车文里既可能是车内空间，也可能是"余地/份额"——实测「挤压了展现个性的空间」
# 被当成车内空间判红，那是判据不认语境，不是文章编了事实。
DIM_CONTEXT = {
    "空间": ("车内", "后排", "前排", "乘坐", "腿部", "头部", "储物", "后备箱", "坐"),
}

# Q8：切题。题目问什么，文章就得谈什么。
# 为什么必须有这条：LoRA 训完后，给一个全新题目（"芯片够用几年"）它输出的却是
# 训练集里那篇讲外观的文章——答非所问，但七条全过（2026-11-29 实测）。
# 没有切题判据，"背样本"会被当成"学会写"，100% 是假的。
SURFACE_WORDS = ("值不值得", "到底怎么样", "聊聊", "值不值得等", "这车", "是否值得")
TOPIC_SYNONYM = {
    "座舱": ("座舱", "屏", "中控", "仪表", "HUD", "内饰", "界面", "交互"),
    "内饰": ("内饰", "座舱", "中控", "座椅", "饰板"),
    "外观": ("外观", "车身", "轮毂", "车门", "姿态", "套件", "侧窗", "宽体"),
    "芯片": ("芯片", "算力", "SA8295", "处理器", "高通"),
    "屏幕": ("屏", "显示", "界面", "HUD"),
    "设计": ("设计", "取向", "分工", "布局", "排布"),
    "配置": ("配置", "标配", "标配", "版本", "套件"),
    "三屏": ("三屏", "屏", "HUD", "仪表"),
    "五屏": ("五屏", "屏", "HUD", "仪表"),
}


def _topic_terms(title):
    """从题目里抽出"读者真正想问的东西"，去掉车名、客套话与虚词。

    必须用滑动窗口：贪婪匹配 `[汉字]{2,6}` 会把「座舱与外观」当成一个 6 字词，
    于是文章明明写了「外观」也匹配不上（2026-11-29 实测）。
    「的/与/和」先去掉，否则会切出「的座舱」这种无意义词去匹配。
    """
    import dcd_loop as _D
    names = _D._car_names()
    t = title or ""
    for n in sorted(names, key=len, reverse=True):
        t = t.replace(n, " ")
    for w in SURFACE_WORDS:
        t = t.replace(w, " ")
    t = re.sub(r"[的与和、，。？?]", " ", t)
    toks = []
    for seg in re.findall(r"[\u4e00-\u9fa5]+", t):
        for n in (2, 3):
            for i in range(len(seg) - n + 1):
                toks.append(seg[i:i + n])
    toks += re.findall(r"[A-Za-z][A-Za-z0-9\-]{1,11}", t)
    return [x for x in dict.fromkeys(toks) if x.strip()]


def _sentences(text):
    parts = re.split(r"[。！？\n]", text or "")
    return [p.strip() for p in parts if p.strip()]


def _paras(text):
    return [p.strip() for p in re.split(r"\n\s*\n", (text or "").strip()) if p.strip()]


def check(text, facts=None, title=""):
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
            if d not in t or d in fact_text:
                continue
            # 多义词必须看语境。「空间」在车文里既指车内空间，也指"余地/份额"；
            # 实测「挤压了展现个性的空间」被当成车内空间判红——这是判据不认语境，
            # 不是文章编了事实。只有挨着车内语境词时才算断言车内空间。
            ctx = DIM_CONTEXT.get(d)
            if ctx and not any(re.search(r"%s.{0,12}%s|%s.{0,12}%s" % (d, c, c, d), t)
                               for c in ctx):
                continue
            hits.append(("Q7", "断言了事实里没有的维度：%s" % d))
            break
    # Q8：切题。题目问的东西，文章里必须真的谈到。
    if title:
        terms = _topic_terms(title)
        if terms:
            def _on(pool, word):
                syn = TOPIC_SYNONYM.get(word, (word,))
                return any(s and s in pool for s in syn)
            if not any(_on(t, w) for w in terms):
                hits.append(("Q8", "答非所问：题目问「%s」，文章一处都没谈"
                             % "/".join(terms[:3])))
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

    # 2026-11-30 实锚：Q7 曾把「挤压了展现个性的空间」当车内空间判红（多义词不认语境）。
    # 判据要能分开这两句，否则好稿被误杀、真编造又该红。
    _F = [{"claim": "17.3 英寸 3K 中控屏", "source": "ifanr.com"}]
    ok, h = check("大屏未必是价值。\n\n配了 17.3 英寸 3K 中控屏（据 ifanr.com）。\n\n"
                  "因为这挤掉了自定义的空间。如果你只想快点到就别买，那是负担。", _F)
    chk("正控：抽象的「空间」不算车内空间", not any(c == "Q7" for c, _ in h), True)
    ok, h = check("大屏未必是价值。\n\n配了 17.3 英寸 3K 中控屏（据 ifanr.com）。\n\n"
                  "因为后排腿部空间局促。如果你只想快点到就别买，那是负担。", _F)
    chk("负控：车内空间仍必须红", any(c == "Q7" for c, _ in h), True)
    # 当时七条全过。这条负控钉住那个洞，别让它随表缩水复发。
    BAD6 = ("十七寸大屏虽亮眼，却难弥补动力配置的短板。\n\n"
            "配了 17.3 英寸 3K 中控屏（据 ifanr.com）。\n\n"
            "所以屏幕大不等于好用。如果你只想快点到就别买。")
    ok, h = check(BAD6, [{"claim": "17.3 英寸 3K 中控屏", "source": "ifanr.com"}])
    chk("负控：编造动力必须红", any(c == "Q7" for c, _ in h), True)
    # 事实里真写了动力时不许误杀
    ok, h = check(BAD6, [{"claim": "17.3 英寸 3K 中控屏", "source": "ifanr.com"},
                         {"claim": "动力系统为 200kW 单电机", "source": "gasgoo"}])
    chk("正控：事实含动力时 Q7 不误杀", not any(c == "Q7" for c, _ in h), True)

    # Q8 切题：给一个讲外观的文章、问芯片，必须红
    OUT_OF_TOPIC = GOOD  # GOOD 讲的是屏幕分工
    ok, h = check(OUT_OF_TOPIC, [], title="Lafa5 的高通芯片够用几年")
    chk("负控：答非所问必须红", any(c == "Q8" for c, _ in h), True)
    ok, h = check(OUT_OF_TOPIC, [], title="Lafa5 的屏幕与座舱，值不值得等")
    chk("正控：切题不误杀", not any(c == "Q8" for c, _ in h), True)

    okn = sum(1 for _, c in cases if c)
    for n, c in cases:
        print(("  [PASS] " if c else "  [FAIL] ") + n)
    print("[quality] self-test %d/%d %s" % (okn, len(cases), "PASS" if okn == len(cases) else "FAIL"))
    return 0 if okn == len(cases) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default="")
    ap.add_argument("--facts", default="")
    ap.add_argument("--title", default="", help="题目（用于切题判据 Q8）")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.inp:
        ap.print_help()
        return 9
    text = open(a.inp, encoding="utf-8").read()
    facts = json.load(open(a.facts, encoding="utf-8")) if a.facts else None
    title = ""
    m = re.search(r"题目[:：]\s*(.+)", text.split("\n")[0] if text else "")
    if not title and a.title:
        title = a.title
    ok, hits = check(text, facts, title=title)
    if ok:
        print("[quality] PASS：七条全过")
        return 0
    print("[quality] FAIL：%d 项不合格" % len(hits))
    for c, why in hits:
        print("  - %s %s" % (c, why))
    return 1


if __name__ == "__main__":
    sys.exit(main())

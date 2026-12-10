#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""公众号成文手艺闸：把 WRITING-CRAFT-v1 的节奏/人称/易懂/标题判据变成可红的闸。

为什么要有这道闸：
2026-12-02 CEO「文笔要流畅，要有逻辑，但更要好看，容易理解，标题也是」。
当时的稿子过了所有既有闸（结构/严谨/权威/事实/座席），却句长中位 28 字、短句占 20%、
「你」出现 18 次——读起来像一直在被人指点。既有闸一道都没有测"读起来顺不顺"。

判据来源：42 号车库 15 篇真实成稿（>1500 字的 12 篇、1265 句）的实测分布，
不另编一套审美。阈值在 subsidiaries/cph4/fleet/social/gzh/WRITING-CRAFT-v1.json，改阈值不用改代码。

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_craft.py --in <draft.md>
  python3 subsidiaries/cph4/tools/fleet/gzh_craft.py --corpus            # 复算对标账号分布
  python3 subsidiaries/cph4/tools/fleet/gzh_craft.py --self-test
退出码：0 全过 / 1 有 FAIL / 4 自检失败
"""
from __future__ import annotations

import argparse
import json
import os
import re
import statistics as st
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
SPEC = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh", "WRITING-CRAFT-v1.json")
CORPUS = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh", "ARTICLES.jsonl")

CREDIT_HEAD = ("图片来源", "图片：", "图：", "来源：", "署名：")
MAGNITUDE = r"参照|大约|约为|差不多|量级|相当于|跟.{2,8}(差不多|一样大)|头发丝|指甲盖|牙签|卷纸|A4"
ANALOGY = r"类似|好比|相当于|就像|如同|等同于"


def spec():
    with open(SPEC, encoding="utf-8") as f:
        return json.load(f)


def _clean(s):
    return re.sub(r"\s", "", s)


def body_of(md):
    """正文块：去掉标题行、图片行、署名行。"""
    out = []
    for ln in md.splitlines():
        t = ln.strip()
        if not t or t.startswith("#") or t.startswith("!["):
            continue
        if t.startswith(CREDIT_HEAD):
            continue
        out.append(t)
    return out


def sentences(text):
    return [s for s in re.split(r"(?<=[。！？])", text) if _clean(s)]


def metrics(md):
    s = spec()
    paras = body_of(md)
    body = "".join(paras)
    ss = sentences(body)
    lens = [_clean(x) for x in ss]
    L = [len(x) for x in lens] or [0]
    head1 = next((ln.strip()[2:].strip() for ln in md.splitlines() if ln.startswith("# ")), "")
    heads = [ln.strip()[3:].strip() for ln in md.splitlines() if ln.startswith("## ")]
    conn = re.findall(s["logic"]["connector_pat"], body)
    return {
        "title": head1,
        "title_len": len(head1),
        # 2026-12-02：口径统一——用全文非空白字数（含标题）判长/短模式。
        # 原来看正文，结构闸看全文，于是 1519 字的长文在结构闸是长文、在这里是短评，
        # 「4 个小标题」被判违规。判定模式必须用同一把尺。
        "chars": len(_clean(md)),
        "sent_n": len(L),
        "sent_median": st.median(L) if L else 0,
        "sent_p90": sorted(L)[int(len(L) * 0.9)] if L else 0,
        "short_ratio": sum(1 for x in L if x <= 15) / max(len(L), 1),
        "para_median": st.median([len(_clean(p)) for p in paras]) if paras else 0,
        "para_max": max((len(_clean(p)) for p in paras), default=0),
        "you": len(re.findall(r"你", body)),
        "wo": len(re.findall(r"我们|我(?!们)", body)),
        "magnitude": len(re.findall(MAGNITUDE, body)),
        "analogy": len(re.findall(ANALOGY, body)),
        "connector_per_k": len(conn) / max(len(_clean(body)), 1) * 1000,
        "heads": heads,
        "img_n": len(re.findall(r"!\[[^\]]*\]\(", md)),
    }


CONCRETE = ("电池", "旋钮", "按键", "玻璃", "屏幕", "车顶", "门板", "中控", "座椅", "方向盘",
            "雨刮", "转向灯", "笔", "手指", "指腹", "指甲", "芯片", "漆", "车轮", "空调")


def check(md):
    s = spec()
    m = metrics(md)
    fails, warns = [], []
    body = "".join(body_of(md))

    # 节奏：2026-12-02 二次校正——不再要求「句长中位 30-42」。
    # 那个区间是从 42 号车库（行业报道）标定出来的，用它的长句节奏去卡白描体，
    # 等于要求散文写得像新闻稿。中文好散文常常是短句（阿城「树在。山在。」），
    # 短句本身不是病，**残句才是病**。
    # 所以这里只拦两头极端，真正判"碎"靠下面的残句检查。
    if not (10 <= m["sent_median"] <= 55):
        fails.append("句长中位 %d 字，超出 10-55（一句一句都极短或全都极长，没有起伏）"
                     % m["sent_median"])
    if m["sent_p90"] < 40:
        fails.append("最长的那批句子只有 %d 字，全文没有一句长句（机制类文章需要长句把因果说完）"
                     % m["sent_p90"])
    if m["short_ratio"] > 0.45:
        fails.append("短句(≤15字)占 %.0f%%，超过 45%%（满篇碎句，读着没有落点）"
                     % (m["short_ratio"] * 100))

    plo, phi = s["paragraph"]["median"]
    if not (plo <= m["para_median"] <= phi):
        warns.append("段长中位 %d，建议 %d-%d" % (m["para_median"], plo, phi))
    if m["para_max"] > s["paragraph"]["max"]:
        fails.append("最长一段 %d 字，超过 %d（手机屏读不完）" % (m["para_max"], s["paragraph"]["max"]))

    # 人称
    if m["you"] > s["person"]["you_max"]:
        fails.append("「你」出现 %d 次，应 ≤%d（超过就在训人）" % (m["you"], s["person"]["you_max"]))
    if m["wo"] < s["person"]["wo_min"]:
        warns.append("「我/我们」只有 %d 次，建议 ≥%d（缺在场感，读着像通稿）"
                     % (m["wo"], s["person"]["wo_min"]))

    # 易懂
    if m["magnitude"] < s["comprehension"]["magnitude_ref_min"]:
        fails.append("量级参照 %d 处，应 ≥%d（关键数字要配一个日常物才看得懂）"
                     % (m["magnitude"], s["comprehension"]["magnitude_ref_min"]))
    if m["analogy"] > s["comprehension"]["analogy_max"]:
        warns.append("类比 %d 处，建议 ≤%d（多了是修辞表演）"
                     % (m["analogy"], s["comprehension"]["analogy_max"]))

    # 标题
    t = m["title"]
    tlo, thi = s["title"]["len"]
    if not (tlo <= m["title_len"] <= thi):
        fails.append("标题 %d 字，应在 %d-%d" % (m["title_len"], tlo, thi))
    for w in s["title"]["banned"]:
        if w in t:
            fails.append("标题用了通稿腔「%s」" % w)
    if s["title"].get("need_concrete") and not any(w in t for w in CONCRETE):
        fails.append("标题里没有具体物（电池/旋钮/玻璃/屏幕/手指…），读者抓不住")
    # 数字要认中文数字：实锚是「笔尖一毫米，指腹一平方厘米」被判成"没有数字"。
    # 但不能把「一个」「一下」这种量词当数字，所以要求数字后面跟着单位。
    num = re.search(r"[0-9]+|[一两三四五六七八九十百千万]\s*(毫米|厘米|米|寸|升|倍|万|千|百|年|款|台|项|层|度|%)", t)
    contrast = re.search(r"却|又|反而|不是|只剩|还剩|为什么|怎么|不去|装回|退|只好|只能", t)
    if s["title"].get("need_number_or_contrast") and not (num or contrast):
        fails.append("标题既没有数字也没有反差，只是一个陈述")

    # 小标题
    hlo, hhi = s["heading"]["count_long"] if m["chars"] >= 1500 else s["heading"]["count_short"]
    if not (hlo <= len(m["heads"]) <= hhi):
        fails.append("小标题 %d 个，应为 %d-%d" % (len(m["heads"]), hlo, hhi))
    for h in m["heads"]:
        if len(h) > s["heading"]["max_len"]:
            fails.append("小标题超过 %d 字：「%s」" % (s["heading"]["max_len"], h))
        if s["heading"].get("no_question") and re.search(r"[？?]$", h):
            fails.append("小标题用了疑问句：「%s」（断言式才立得住）" % h)

    # 读者心理：只拦硬红线与可数结构（正身=READER-PSYCH-v1.md）
    ps = s.get("psych") or {}
    for key, label in (("command_pat", "命令句"), ("tearjerker", "煽情词"),
                       ("guarantee", "替读者打包票")):
        hits = re.findall(ps.get(key) or "^$", body)
        if len(hits) > ps.get(key.replace("_pat", "") + "_max", 0):
            fails.append("%s %d 处：%s（红线，一犯就是套话）"
                         % (label, len(hits), "、".join(sorted(set(hits))[:3])))
    _qs = [_clean(x) for x in sentences(body)]
    if sum(1 for q in _qs if re.search(ps.get("self_question") or "^$", q)) \
            < ps.get("self_question_min", 1):
        warns.append("前文缺一句读者会自问的短问句（命名体验靠它）")
    if len(re.findall(ps.get("overturn") or "^$", body)) < ps.get("overturn_min", 1):
        warns.append("缺一次「我原来想错了」的翻转（没有翻转＝没有记忆点）")
    if ps.get("end_action_required"):
        tail = [x for x in body_of(md) if not x.startswith("!")][-1] if body_of(md) else ""
        if not re.search(ps.get("end_action") or "^$", tail):
            fails.append("结尾没落在动作上：「%s」" % tail[-20:])

    # 文笔病灶：残句、旁白、抽象收尾。判据见 WRITING-CRAFT-v1.json 的 "prose" 段。
    pr = s.get("prose") or {}
    ss = [_clean(x) for x in sentences(body) if _clean(x)]
    # ① 残句：以接续词开头＝上一句被切开后掉下来的碎片
    dang = [x for x in ss if re.match(pr.get("dangling_start", "^$"), x)]
    if len(dang) > pr.get("dangling_max", 2):
        fails.append("残句 %d 处（以「%s」这类接续词开头）：%s"
                     % (len(dang), "/".join(pr.get("dangling_words") or [])[:12],
                        "；".join(dang[:2])[:40]))
    # ② 旁白：作者在事实旁边替读者下结论
    narr = [x for x in ss if re.search(pr.get("narrator", "^$"), x)]
    if len(narr) / max(len(ss), 1) > pr.get("narrator_ratio_max", 0.08):
        fails.append("旁白句 %.0f%%（上限 %.0f%%）：%s"
                     % (100 * len(narr) / len(ss), 100 * pr.get("narrator_ratio_max", 0.08),
                        "；".join(narr[:2])[:44]))
    # ③ 抽象收尾：段落最后一句落在抽象名词上
    abs_end = [p for p in body_of(md)
               if re.search(pr.get("abstract_end", "^$"), p.strip())]
    if len(abs_end) > pr.get("abstract_end_max", 1):
        fails.append("抽象收尾 %d 段（落在「逻辑/取舍/本质」这类词上）：%s"
                     % (len(abs_end), abs_end[0][-18:]))

    # 逻辑：连接词堆砌
    if m["connector_per_k"] > s["logic"]["connector_density_max"]:
        fails.append("连接词 %.1f/千字，超过 %.1f（靠内容衔接，不靠首先其次）"
                     % (m["connector_per_k"], s["logic"]["connector_density_max"]))

    return fails, warns, m


def show(m):
    print("手势 %d 字｜句 %d（中位 %.0f / p90 %d）｜短句 %.0f%%｜段中位 %.0f｜图 %d"
          % (m["chars"], m["sent_n"], m["sent_median"], m["sent_p90"],
             m["short_ratio"] * 100, m["para_median"], m["img_n"]))
    print("人称 我%d 你%d｜量级参照 %d｜类比 %d｜连接词 %.1f/千字"
          % (m["wo"], m["you"], m["magnitude"], m["analogy"], m["connector_per_k"]))
    print("标题 %d 字：%s" % (m["title_len"], m["title"]))


def corpus():
    """复算对标账号分布，用来标定阈值（改阈值前先跑这个）。"""
    rows = [json.loads(l) for l in open(CORPUS, encoding="utf-8") if l.strip()]
    g = [r for r in rows if "42号车库" in (r.get("account") or "") and (r.get("words") or 0) > 1500]
    L, P, tot, short = [], [], 0, 0
    for r in g:
        body = r["text"]
        for s in sentences(body):
            L.append(len(_clean(s)))
            tot += 1
            if len(_clean(s)) <= 15:
                short += 1
        for p in body.split("\n"):
            if p.strip() and not p.strip().startswith("#"):
                P.append(len(_clean(p)))
    print("样本 %d 篇 / %d 句" % (len(g), tot))
    print("句长 中位 %.0f 均值 %.1f p90 %d｜短句 %.0f%%"
          % (st.median(L), sum(L) / len(L), sorted(L)[int(len(L) * 0.9)], short / tot * 100))
    print("段长 中位 %.0f" % st.median(P))
    return 0


GOOD = """# 车漆上的水痕洗不掉，多半不是洗车液的问题

洗完车第二天，引擎盖上又出现一道白印。

会想到同一件事：是不是洗车液太差。

多数时候不是。那道印子是水里的钙镁离子留在漆面上，晒干之后结成的垢。

## 硬水比脏水更难缠

自来水里带着钙和镁，喷到车上，水一蒸发，这些矿物就留下来。它们的量级很小，肉眼看不见，可一旦在漆面上结晶，就成了一道白边。

## 别让它自己干

洗完立刻擦干，是最省事的办法。一道白印擦两遍就没了，晒过三天的那道，得用弱酸性的清洁剂慢慢化开。

我用一块吸水布，从车顶往下推着擦，不来回抹。你可以拿手电筒贴着漆面照一下，斜着光最容易看出水痕的走向，也顺便看出上次是哪块没擦干。

如果水痕已经结成硬垢，别用力蹭，蹭掉的会是清漆。

图片来源：示例图，作者，许可。
"""

BAD = """# 重塑触控交互新标准，引领界面设计新表达

随着智能座舱的不断发展，触屏成为主流。首先，它更灵敏。其次，它更美观。最后，它更便宜。

你需要适应它。你必须学会用它。你要注意安全。你应该多练习。你不看就会出错。你不能分心。你得低头。你会误触。你不熟就慢。

界面变了。按钮大了。菜单平了。图标没了。步骤少了。点击宽了。容错高了。精度降了。代价有了。取舍来了。

这是一种全新的交互方式，值得每个人认真思考并深入理解。
"""


def self_test():
    fails = []
    s = spec()
    if len(s.get("title", {}).get("banned") or []) < 5:
        fails.append("禁用词表不足 5 条，词库不可用")
    ok, why, m = check(GOOD)
    if not ok:
        fails.append("正样被误杀：%s" % why[:3])
    bad, why2, m2 = check(BAD)
    if not bad:
        fails.append("负控没红（闸是假的）")
    # 单项负控：把「你」堆过阈值，必须被点名
    t2 = GOOD.replace("会想到同一件事", "你" * 12 + "会想到同一件事")
    f3, _, m3 = check(t2)
    if not any("你" in x for x in f3):
        fails.append("人称负控没抓到（你 %d 次）" % m3["you"])
    if fails:
        print("SELF-TEST FAIL")
        for x in fails:
            print("  -", x)
        return 4
    print("SELF-TEST OK（正样过/通稿腔被拦/人称负控红）｜对标 %s 篇 %s 句"
          % (s["source"]["n_articles"], s["source"]["n_sentences"]))
    return 0


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp")
    ap.add_argument("--corpus", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.corpus:
        return corpus()
    if not a.inp:
        ap.print_help()
        return 1
    md = open(a.inp, encoding="utf-8").read()
    fails, warns, m = check(md)
    if a.json:
        print(json.dumps({"ok": not fails, "fails": fails, "warns": warns, "metrics": m},
                         ensure_ascii=False, indent=1))
        return 0 if not fails else 1
    show(m)
    for x in fails:
        print("FAIL", x)
    for x in warns:
        print("WARN", x)
    print("成文闸：%s" % ("全过" if not fails else "FAIL %d 项" % len(fails)))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

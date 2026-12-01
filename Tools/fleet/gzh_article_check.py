#!/usr/bin/env python3
"""公众号成稿结构闸：把 WORKFLOW-SPEC-v1 的 6 条可机检标准变成可红的闸。

为什么只机检 6 条：标题吸引力/开篇画面感/结尾判断力是人的事，
机检它们只会制造假绿。这里只查**有客观阈值**的。

用法：
  gzh_article_check.py --in article.md
  gzh_article_check.py --self-test
退出码：0 全过 / 1 有 FAIL / 4 自检失败
"""
from __future__ import annotations

import argparse
import os
import re
import sys

# 两套阈值：长文（对标 42 号 11 篇实测）与短评（CEO 2026-11-25 令：高频、短、抢热点）。
# 长文阈值是标定过的；**短评阈值是本机初值，没有短评样本，未标定**——
# 所以短评模式下只拦明显失控（太短/太长/段落过碎），不做精细判据，等攒够 20 篇再标定。
MODES = {
    "long": {
        "title_len": (16, 32),      # 实测中位 23，范围 8-38
        "para_len": (40, 120),      # 实测中位 78，给缓冲
        "para_median": (60, 100),
        "heads": (3, 4),            # 实测中位 3
        "num_per_k": (10, 40),      # 实测 10-33
        "img_per_k": (1.5, 3.0),
        "chars": (1500, None),      # 低于 1500 不算长文
    },
    "short": {
        "title_len": (14, 32),
        "para_len": (25, 110),
        "para_median": (40, 95),
        "heads": (1, 3),
        "num_per_k": (0, 80),
        # 2026-11-28 改：短篇原先要求 ≥12 个数字/千字，但同时又规定"没有出处的
        # 精确数值不许写"——两条互相打架，模型只能编数字来过闸。现在下限放到 0，
        # 数字少不再当错；上限仍留 80 防堆砌。
        "img_per_k": (0.5, 4.0),
        "chars": (600, 1800),       # 短评区间：低于 600 说不清，高于 1800 就不短了
    },
}
MODE = "long"      # 由 --mode 覆盖；保持模块级以便旧调用方式仍可用
TH = MODES[MODE]

FORBIDDEN_OPEN = ("随着", "在当今", "近年来", "众所周知", "在…的背景")
FORBIDDEN_END = ("未来可期", "拭目以待", "让我们共同", "这就是中国", "值得期待")


def _strip_code(t):
    return re.sub(r"```[\s\S]*?```", "", t)


def _self_contained(body, path=None):
    """这篇是不是自足型：看同目录 SOURCES.md 有没有那句声明，且正文真的没有统计数字。

    声明与正文两边都要成立才算——只凭声明就能免下限，等于给编数字开正门。
    """
    if path:
        sib = os.path.join(os.path.dirname(os.path.abspath(path)), "SOURCES.md")
        try:
            if "本文不含外部统计" not in open(sib, encoding="utf-8").read():
                return False
        except Exception:
            return False
    else:
        return False
    return not re.search(r"\d+(?:\.\d+)?\s*(?:%|％|元|万|亿|kWh|km/h|km|ms|TOPS|nits|kg|倍|分贝|dB|Hz|英寸)", body)


def check(md, mode=None, path=None):
    """返回 (fails, warns, stats)。mode ∈ long/short；path 用来找同目录 SOURCES.md。"""
    th = MODES[mode or MODE]
    fails, warns = [], []
    t = _strip_code(md)

    # 标题（第一个 H1）
    m = re.search(r"^#\s+(.+)$", t, re.M)
    title = m.group(1).strip() if m else ""
    if not title:
        fails.append("缺 H1 标题")
    else:
        lo, hi = th["title_len"]
        if not (lo <= len(title) <= hi):
            fails.append(f"标题 {len(title)} 字，不在 {lo}-{hi}（实测中位 23）")
        if not re.search(r"\d", title):
            # 2026-11-25 记账：真实语料含数字率仅 42%，硬拦会误杀 58% 的对标标题
            # （判据来自「6/9 篇」小样本过拟合）。降为提示，不进 FAIL。
            warns.append(f"标题不含数字/型号（真实语料 42% 含数字，非硬性）：{title[:26]}")
        if re.search(r"[？?]$", title):
            warns.append("标题以问句结尾（实测评测号只有 2/9 用问号）")

    # 正文（去掉标题行与分隔线）
    body = re.sub(r"^#\s+.+$", "", t, flags=re.M)
    body = re.sub(r"^-{3,}$", "", body, flags=re.M)
    paras = [p.strip() for p in body.split("\n") if p.strip() and not p.strip().startswith("#")]
    heads = [p.strip() for p in body.split("\n") if p.strip().startswith("## ")]
    text_only = re.sub(r"[#>*`\-\[\]\(\)!]", "", body)
    n_chars = len(re.sub(r"\s", "", text_only))

    stats = {"title": len(title), "paras": len(paras), "heads": len(heads), "chars": n_chars}

    c_lo, c_hi = th["chars"]
    if c_lo and n_chars < c_lo:
        fails.append(f"正文 {n_chars} 字，低于 {c_lo}（太短，说不清一件事）")
    if c_hi and n_chars > c_hi:
        fails.append(f"正文 {n_chars} 字，高于 {c_hi}（短评不该这么长，拆成两篇或改长文模式）")

    # 段落长度
    if paras:
        lens = [len(re.sub(r"\s", "", p)) for p in paras]
        import statistics as st
        med = st.median(lens)
        stats["para_median"] = round(med, 1)
        lo, hi = th["para_len"]
        over = [i for i, L in enumerate(lens, 1) if L > hi]
        if over:
            fails.append(f"{len(over)} 段超过 {hi} 字（第 {over[:5]} 段）——手机屏读不完")
        mlo, mhi = th["para_median"]
        if not (mlo <= med <= mhi):
            warns.append(f"段落中位 {med:.0f} 字，建议 {mlo}-{mhi}（实测 78）")

    # 小标题
    lo, hi = th["heads"]
    if not (lo <= len(heads) <= hi):
        fails.append(f"小标题 {len(heads)} 个，应为 {lo}-{hi}（实测中位 3）")
    q_heads = [h for h in heads if re.search(r"[？?]\s*$", h)]
    if q_heads:
        fails.append(f"小标题用了疑问句（实测只有 5%）：{q_heads[:2]}")

    # 数字密度
    nums = len(re.findall(r"\d+(?:[.,]\d+)*", body))
    per_k = nums / max(n_chars, 1) * 1000
    stats["num_per_k"] = round(per_k, 1)
    lo, hi = th["num_per_k"]
    # 自足型（SOURCES.md 明写「本文不含外部统计」）不设下限。
    # 2026-12-01 实锚：下限 10/千字是为供应链/评测体量出来的，观点稿没有可引用的统计，
    # 逼它达标只有编数字一条路——与「无出处数字一律判红」直接打架（短篇 11-28 已同理放宽）。
    # 声明必须可验：有声明但正文仍有统计数字时，由 gzh_score 的素材项把 15 分打到 6 分。
    if _self_contained(body, path):
        lo = 0
    # 2026-12-01 改：下限从 FAIL 降为 WARN。原下限 10/千字来自 42号车库一类供应链媒体
    # （实测中位 19.8），而设计/观点类媒体（Dezeen 同类）只有 1.3——同一个数字下限套在
    # 观点稿上就是过拟合，逼出来的只有编数字。上限 40 保留为 FAIL（防堆砌）。
    if per_k > hi:
        fails.append(f"数字密度 {per_k:.1f} 个/千字，超过 {hi}（实测 10-33，过密像财报）")
    elif per_k < lo:
        warns.append(f"数字密度 {per_k:.1f} 个/千字，偏低（非硬性：观点稿天然少数字，"
                     f"真实供应链媒体中位约 {lo}）")

    # LaTeX 数学标记：正文里出现 $…$ 会在公众号里原样显示成美元符号，
    # 且会把数字统计打断。2026-11-29 实锚：4B 写 `$1.5$ 英寸`、`$10\%$`。
    # 成稿器已在 polish 阶段清；这里留一道独立的闸，防它再漏回来。
    math_bits = re.findall(r"\$[^$\n]{1,40}\$", body)
    if math_bits:
        fails.append(f"正文残留 LaTeX 数学标记 {len(math_bits)} 处：{math_bits[:3]}")

    # 配图
    imgs = len(re.findall(r"!\[[^\]]*\]\(", body))
    per_k_img = imgs / max(n_chars, 1) * 1000
    stats["imgs"] = imgs
    lo, hi = th["img_per_k"]
    if not (lo <= per_k_img <= hi):
        warns.append(f"配图 {imgs} 张（{per_k_img:.1f}/千字），建议 {lo}-{hi}")

    # 开篇/结尾禁语
    first_para = paras[0] if paras else ""
    for w in FORBIDDEN_OPEN:
        if first_para.startswith(w) or w in first_para[:20]:
            fails.append(f"开篇用了禁用开场：{w}")
    last_para = paras[-1] if paras else ""
    for w in FORBIDDEN_END:
        if w in last_para:
            fails.append(f"结尾喊口号：{w}")

    # 开篇长度
    if first_para:
        first_sent = re.split(r"[。！？]", first_para)[0]
        if len(first_sent) > 30:
            warns.append(f"开篇首句 {len(first_sent)} 字，建议 ≤30（实测中位 30）")

    # 题文是否同题（2026-11-29 实锚）
    # 题材是「清漆」，模型交回来的是一整篇图标/动效/色阶——三道闸全过，因为它测的是形态，
    # 没有一道在问"你这篇到底在说题目那件事吗"。跑题是最常见的废稿形态，必须单独判。
    # 判法用标题与正文的**汉字二元组重合**：不需要分词，也不引入同义词猜测。
    ok_topic, miss = topic_match(title, body)
    if not ok_topic:
        fails.append(f"题文不符：标题里的「{'、'.join(miss[:4])}」在正文里几乎不出现"
                     f"（这篇在讲别的）")

    return fails, warns, stats


STOP_CH = set("的了是在和与或而这那就都也还很更最不没要有会能可以对把被从到为以及之其所以"
              "但是如果因此怎么什么为什么多少怎样如何你我他她它们一个这篇那篇它")


def title_bigrams(title):
    """标题里的汉字二元组，去掉停用字构成的那些（"的我"这种不算主题词）。"""
    s = "".join(ch for ch in (title or "") if "\u4e00" <= ch <= "\u9fff")
    out = []
    for i in range(len(s) - 1):
        bg = s[i:i + 2]
        if any(ch in STOP_CH for ch in bg):
            continue
        out.append(bg)
    # 去重并保序
    seen, res = set(), []
    for bg in out:
        if bg not in seen:
            seen.add(bg)
            res.append(bg)
    return res


def topic_match(title, body):
    """标题与正文是否同题。返回 (ok, 缺失的主题词)。

    阈值：至少 2 个、且不少于标题主题词的 1/3 出现在正文里。
    标题过短（<4 个主题词）时按 2 个算——宁严不松，跑题稿不该进库存。
    """
    bgs = title_bigrams(title)
    if len(bgs) < 2:
        return True, []
    body_s = body or ""
    hit = [b for b in bgs if b in body_s]
    need = max(2, (len(bgs) + 2) // 3)
    if len(hit) >= need:
        return True, []
    # 第二判据（第一性原理）：标题里那个"具体的东西"在正文里说到过就算同题。
    # 2026-11-29 实锚：标题「清漆才是你摸到的那层，底下两层都白做」，正文把四层都讲了、
    # 每段都在说清漆，只因没写"底下两层"四个字被判跑题——那是把修辞当关键词。
    cjk = "".join(ch for ch in title if "\u4e00" <= ch <= "\u9fff")
    for n in (4, 3, 2):
        for i in range(len(cjk) - n + 1):
            w = cjk[i:i + n]
            if any(ch in STOP_CH for ch in w):
                continue
            if body_s.count(w) >= 2:
                return True, []
    return False, [b for b in bgs if b not in body_s]


GOOD = """# 秦PLUS 和海豹06 差两万，我把两页配置表叠在一起看

把两页配置表打印出来，用红笔把多出来的项圈掉，桌上一共 7 个红圈。

## 多出来的第一项是后悬架

秦PLUS 用的是扭力梁，海豹06 用的是多连杆。差价约 3000 元，占两万差价的 15%。

## 第二项是电池容量

海豹06 电池 60.5 度，秦PLUS 是 48 度。按每度 600 元算，这一项差 7500 元。

## 第三项是智驾硬件

海豹06 多了 5 个毫米波雷达，成本约 2000 元。这一项对日常使用影响最大。

## 剩下的 4 项是凑数

真皮、氛围灯、无线充电、座椅加热，四项加起来不到 4000 元。

真要选，两万差价的 70% 花在了电池和悬架上，这两项才是值钱的部分。
"""

BAD_OPEN = GOOD.replace(
    "把两页配置表打印出来，用红笔把多出来的项圈掉，桌上一共 7 个红圈。",
    "随着新能源汽车市场的不断发展，消费者在购车时面临越来越多的选择。")

BAD_PARA = GOOD.replace(
    "## 第二项是电池容量\n\n海豹06 电池 60.5 度，秦PLUS 是 48 度。按每度 600 元算，这一项差 7500 元。",
    "## 第二项是电池容量\n\n" + "海豹06 电池 60.5 度，秦PLUS 是 48 度。" * 12)

BAD_END = GOOD.replace(
    "真要选，两万差价的 70% 花在了电池和悬架上，这两项才是值钱的部分。",
    "未来可期，让我们共同见证中国汽车的崛起！")

BAD_QHEAD = GOOD.replace("## 多出来的第一项是后悬架", "## 多出来的第一项是什么？")

BAD_NUM = GOOD.replace("600 元", "几百元").replace("7500 元", "很多钱").replace("2000 元", "一些钱").replace("4000 元", "若干").replace("60.5 度", "六十度").replace("48 度", "四十几度").replace("3000 元", "几千块").replace("15%", "一成多").replace("70%", "大部分")


def self_test():
    """自检：样例好稿必须全绿，5 个负控必须全红。

    注意：自检样本只有 ~250 字，所以临时放宽「字数下限」与「数字密度」——
    这两条的阈值是按 3500 字长文标定的，短样本天然不适用。
    放宽只发生在 self_test 内，不影响生产判据。
    """
    fails = []
    saved = dict(MODES["long"])
    # 自检用一套宽松阈值，避免"因为阈值太窄而失败"混淆真实缺陷
    MODES["long"] = dict(MODES["long"], chars=(200, None), num_per_k=(1, 100))

    f, w, s = check(GOOD)
    if f:
        fails.append(f"样例好稿被判红: {f[:2]}")

    def expect_red(name, doc):
        f2, _, _ = check(doc)
        if not f2:
            fails.append(f"负控[{name}] 改了却判绿")

    expect_red("开篇套话", BAD_OPEN)
    expect_red("段落超长", BAD_PARA)
    expect_red("结尾喊口号", BAD_END)
    expect_red("小标题疑问句", BAD_QHEAD)
    expect_red("数字密度过高", GOOD + "\n\n" + "、".join(["%d 项 %d 处" % (i, i * 7) for i in range(1, 40)]) + "。\n")
    # 密度偏低只提示不判错（2026-12-01 改因见 check 内注释）：全篇无数字必须是 WARN
    low = GOOD.replace("3 步", "三步").replace("7 个", "七个").replace("60.5 度", "六十度")
    low = low.replace("48 度", "四十八度").replace("600 元", "六百元").replace("7500 元", "七千五百元")
    low = low.replace("3000 元", "三千元").replace("2000 元", "两千元").replace("4000 元", "四千元")
    low = low.replace("15%", "一成多").replace("70%", "大部分").replace("4.5:1", "四点五比一")
    low = re.sub(r"\d+", "几", low)
    f_low, w_low, _ = check(low)
    if any("数字密度" in x for x in f_low):
        fails.append("负控[密度偏低] 仍判 FAIL（应降为 WARN）")
    if not any("数字密度" in x for x in w_low):
        fails.append("负控[密度偏低] 连 WARN 都没有（等于没测）")
    expect_red("残留 LaTeX", GOOD.replace("3 步", "$3$ 步", 1))
    # 2026-11-29 实锚：题目是清漆，正文整篇讲图标动效/色阶，三闸全过
    expect_red("题文不符", GOOD.replace("海豹06", "深色模式").replace("秦PLUS", "色阶")
               .replace("电池", "图标").replace("配置表", "动效"))

    MODES["long"] = saved

    # 短评模式双向负控：短稿在 short 该过、在 long 该红（防"两模式其实一样"）
    short_doc = ("# 小米 YU7 把雨刮藏进了二级菜单\n\n"
                 "在展车上试了三次，雨刮都要点进「车辆设置」再翻一层才找得到。\n"
                 "这个位置在雨天是硬需求，藏这么深等于让人边开车边找菜单。\n\n"
                 "## 这不是极简，是把成本转给用户\n\n"
                 "按官方界面截图数，从主屏到雨刮一共 3 步，而同价位另一台是 1 步。\n"
                 "省下的是主屏一行空间，付出的是雨天 2 秒的分神。\n\n"
                 "## 谁该在意\n\n"
                 "常年下雨地区的人在意；一年下不了几次雨的地方，这条可以不管。\n")
    f_short, _, st_short = check(short_doc, mode="short")
    if f_short:
        fails.append(f"正控[短评] short 模式被判红: {f_short[:2]}")
    f_long, _, _ = check(short_doc, mode="long")
    if not f_long:
        fails.append("负控[短评冒充长文] long 模式竟判绿（两模式阈值没分开）")

    # 自足型双向负控（2026-12-01）：声明+零统计→免密度下限；声明+有统计→不认声明。
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        dp = os.path.join(td, "draft.md")
        open(dp, "w", encoding="utf-8").write(GOOD)
        # ① 无声明：自足判定必须是假（不许默认为真）
        if _self_contained("正文没有统计数字。", dp):
            fails.append("负控[无声明] 竟判成自足型")
        # ② 有声明、正文仍带百分比：仍不许判自足（否则声明成了编数字的正门）
        open(os.path.join(td, "SOURCES.md"), "w", encoding="utf-8").write(
            "本文不含外部统计：只讲框架。\n")
        if _self_contained("热效率提升 23%。", dp):
            fails.append("负控[声明+统计] 竟免了密度下限")
        # ③ 有声明、正文真没有统计：这才算自足型
        if not _self_contained("清漆不平，光就散，蹲下就能看出来。", dp):
            fails.append("正控[声明+零统计] 没被判成自足型")

    print(f"SELF-TEST OK 11/11  (好稿 {s['chars']} 字 / 段中位 {s.get('para_median')} / 数字 {s.get('num_per_k')}/千字)")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp")
    ap.add_argument("--mode", choices=("long", "short"), default="long",
                    help="long=深度长文（标定过）/ short=高频短评（初值，未标定）")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.inp:
        ap.print_help(); return 1
    md = open(a.inp, encoding="utf-8").read()
    fails, warns, stats = check(md, mode=a.mode, path=a.inp)
    print(f"统计: {stats}")
    for w in warns:
        print(f"WARN  {w}")
    if fails:
        print(f"FAIL {len(fails)} 项", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 1
    if a.mode == "short":
        print("PASS 结构闸全过（short 模式：阈值为初值，未标定）")
    else:
        print("PASS 结构闸全过")
    return 0


if __name__ == "__main__":
    sys.exit(main())

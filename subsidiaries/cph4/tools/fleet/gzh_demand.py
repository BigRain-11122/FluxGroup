#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用户调研件体检：每篇写之前必须有 DEMAND.md，且正文要真的回答首问。

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_demand.py --dir <稿件目录>
  python3 subsidiaries/cph4/tools/fleet/gzh_demand.py --in <DEMAND.md> [--draft <draft.md>]
  python3 subsidiaries/cph4/tools/fleet/gzh_demand.py --self-test

判据（正身=DEMAND-CRAFT-v1.md）：
  D1 六段齐全：用户原话／真正的问题／错认知／代价／答题范围／搜索词
  D2 用户原话 ≥3 条，且每条带 URL
  D3 原话是「话」不是「文章标题」：标题味的（含产业/行业/解析/揭秘/揭秘类词、无第一人称与问句）判红
  D4 错认知 ≥2 条
  D5 答题范围里「只回答」与计划 only_answer 同义（关键词重合 ≥2）
  D6 正文命中首问关键词 ≥2（给了 --draft 才判）

返回码：0 全过；1 有红项。
"""
import json
import os
import re
import sys

# 顺序有讲究：越具体的段名越靠前。2026-12-02 实锚——「## 关注点排序（按频率与代价排）」
# 因为标题里带「代价」，被「代价」段先匹配走，关注点段永远为空，D7 恒红。
SECTIONS = [
    ("原话", r"^#+\s*.*(用户原话|原话)"),
    ("关注点", r"^#+\s*.*(关注点)"),
    ("真问题", r"^#+\s*.*(真正的问题|真问题)"),
    ("错认知", r"^#+\s*.*(错认知|误解|反着的)"),
    ("代价", r"^#+\s*.*(代价|怕什么)"),
    ("范围", r"^#+\s*.*(答题范围|只回答)"),
    ("搜索词", r"^#+\s*.*(搜索词|怎么搜到)"),
]

TITLE_SMELL = ["行业", "潜力股", "解析", "解密", "揭秘", "全攻略", "白皮书",
               "趋势", "市场", "报告", "方案"]


def _blocks(md):
    """按标题切段：{段名: 正文}。用 SECTIONS 的第二个正则认段名。"""
    out, cur = {}, None
    for ln in md.splitlines():
        if ln.startswith("#"):
            cur = None
            for name, pat in SECTIONS:
                if re.search(pat, ln):
                    cur = name
                    out.setdefault(cur, "")
                    break
            continue
        if cur:
            out[cur] += ln + "\n"
    return out


def _quotes(block):
    """从原话段里取出 (句子, 是否带 URL)。按行判，一行一条最稳。"""
    rows = []
    for ln in block.splitlines():
        s = ln.strip(" -*\t")
        if len(s) < 8:
            continue
        url = re.search(r"https?://\S+", s)
        rows.append((s, bool(url), url.group(0) if url else ""))
    return rows


def _kws(text, n=12):
    """粗关键词：取中文双字片段，去纯虚词。

    2026-12-02 实锚：原来用一张上百字的停用字表，规则是「双字里含任一停用字就丢」。
    于是「前处理与磷化」「电泳」全被判成停用词——因为「化」「理」「泳」都在表里，
    关键词集合直接空掉，D5/D6 拿空集去比，永远算「重合 0」，闸红得莫名其妙。
    正法：只在**两个字都是虚词**时才丢，实词一律留下。
    """
    FN = set("的了在是和与为不也就都还又很最这那我你他她它们什么怎以于对从到过被把让使能会可要需"
             "一二三四五六七八九十上下有没个之其所以及但却而或如若此该每各")

    txt = re.sub(r"[^\u4e00-\u9fff]", " ", text)
    kws = {}
    for run in txt.split():
        for i in range(len(run) - 1):
            w = run[i:i + 2]
            if w[0] in FN and w[1] in FN:
                continue
            kws[w] = kws.get(w, 0) + 1
    return [w for w, _ in sorted(kws.items(), key=lambda x: -x[1])[:n]]


def check(md, draft=None, plan=None):
    reds, warns = [], []
    secs = _blocks(md)
    for name, _ in SECTIONS:
        if name not in secs:
            reds.append("D1 缺「%s」段" % name)

    q = _quotes(secs.get("原话", ""))
    if len(q) < 3:
        reds.append("D2 原话只有 %d 条（≥3）" % len(q))
    no_url = [s for s, ok, _ in q if not ok]
    if no_url:
        reds.append("D2 有 %d 条原话没有 URL" % len(no_url))
    for s, _, _ in q:
        if any(w in s for w in TITLE_SMELL) and "？" not in s and "?" not in s:
            reds.append("D3 像文章标题不是用户原话：%s" % s[:24])

    wrong = [ln for ln in secs.get("错认知", "").splitlines()
             if ln.strip(" -*\t") and len(ln.strip(" -*\t")) >= 8]
    if len(wrong) < 2:
        reds.append("D4 错认知只有 %d 条（≥2）" % len(wrong))

    rng = secs.get("范围", "")
    m = re.search(r"只回答[：:]\s*(.+)", rng)
    if not m:
        reds.append("D5 答题范围里没写「只回答：…」")
    elif plan:
        only = (plan.get("only_answer") or "")
        a, b = set(_kws(m.group(1))), set(_kws(only))
        if len(a & b) < 2:
            reds.append("D5 DEMAND 首问与计划 only_answer 不同义（重合 %d 个词）" % len(a & b))

    # D7 关注点清单：≥5 条并排序
    concern_block = secs.get("关注点", "")
    items = [ln for ln in concern_block.splitlines()
             if re.match(r"^\s*\d+[.、)]", ln.strip())]
    if len(items) < 5:
        reds.append("D7 关注点只有 %d 条（≥5，且要按频率与代价排序）" % len(items))

    if draft:
        first_q = m.group(1) if m else ""
        dk, qk = set(_kws(draft, 40)), _kws(first_q, 20)
        hit = [w for w in qk if w in dk]
        if len(hit) < 2:
            reds.append("D6 正文没回答首问：只命中 %d 个关键词（%s）"
                        % (len(hit), "、".join(qk[:4])))

        # D8 关注点前置：前 3 段要出现 top1 关注点的关键词
        top1 = ""
        for ln in items:
            if re.match(r"^\s*1[.、)]", ln.strip()):
                top1 = ln
                break
        if top1:
            paras = [x.strip() for x in re.split(r"\n\s*\n", draft) if x.strip()]
            head = "".join(paras[:3])
            tk = _kws(top1, 20)
            hh = [w for w in tk if w in head]
            if len(hh) < 2:
                reds.append("D8 前 3 段没有出现第一条关注点（命中 %d 个词：%s）"
                            % (len(hh), "、".join(tk[:4])))

    if not (secs.get("搜索词", "").strip()):
        warns.append("搜索词段为空，标题选词没有依据")
    return reds, warns


def _selftest():
    good = """# DEMAND：某篇

## 用户原话
- 不到一年车门焊点锈蚀、车漆鼓包，4S 只肯拆开喷漆｜https://example.com/a
- 补漆笔点一下能防住吗，我这是从里面鼓起来的｜https://example.com/b
- 空腔注蜡是不是只有德系才有｜https://example.com/c

## 真正的问题
从里往外锈和从外往里锈，代价差多少。

## 错认知
- 拆开喷漆就能解决内部锈。
- 补漆笔点一下就能止住鼓包。

## 代价
车主怕的是三年后出保，车门换新要自己掏钱。

## 关注点排序
1. 新车怎么也锈，提车那天怎么看出来。
2. 4S 说拆开喷漆，这能信吗。
3. 车门里存水会不会自己锈起来。
4. 换过门会不会更容易锈。
5. 出保以后修要花多少钱。

## 答题范围
只回答：车漆鼓包能不能靠补漆解决，为什么不能。

## 搜索词
车门鼓包 补漆 能解决吗；从里面生锈
"""
    draft_ok = ("新车怎么也锈，看提车那天车门下沿那一排焊点。\n\n"
                "4S 说拆开喷漆，这句话假在没说的那半句。\n\n"
                "车漆鼓包不是表面问题，补漆解决不了里面的锈，因为电泳层补不回来。")
    plan_ok = {"only_answer": "车漆鼓包能不能靠补漆解决，为什么不能"}

    reds, _ = check(good, draft_ok, plan_ok)
    if reds:
        print("负控失败：正样被判红", reds)
        return 1

    # 负控 1：原话不足
    bad1 = good.replace("- 空腔注蜡是不是只有德系才有｜https://example.com/c\n", "")
    r1, _ = check(bad1)
    if not any("D2 原话只有" in r for r in r1):
        print("负控失败：原话不足未抓")
        return 1

    # 负控 2：原话是行业标题
    bad2 = good.replace("- 空腔注蜡是不是只有德系才有｜https://example.com/c",
                        "- 电泳漆行业：涂装领域的潜力股｜https://example.com/c")
    r2, _ = check(bad2)
    if not any("D3" in r for r in r2):
        print("负控失败：标题味原话未抓")
        return 1

    # 负控 3：正文没答首问
    r3, _ = check(good, "今天说说磷化膜有多薄，跟头发丝比一比。", plan_ok)
    if not any("D6" in r for r in r3):
        print("负控失败：正文跑题未抓")
        return 1

    # 负控 4：题不对版
    r4, _ = check(good, draft_ok, {"only_answer": "三种漆面效果的物理成因分别是什么"})
    if not any("D5" in r for r in r4):
        print("负控失败：选题漂移未抓")
        return 1

    # 负控 5：关注点不足 5 条
    bad6 = good.replace("- 出保以后修要花多少钱。", "")
    bad6 = bad6.replace("5. 出保以后修要花多少钱。\n", "")
    r6, _ = check(bad6)
    if not any("D7" in r for r in r6):
        print("负控失败：关注点不足未抓", r6)
        return 1

    # 负控 6：前 3 段没有第一条关注点
    r7, _ = check(good, "今天讲讲电泳槽有多长，几百吨漆液。", plan_ok)
    if not any("D8" in r for r in r7):
        print("负控失败：关注点没前置未抓", r7)
        return 1

    # 负控 7：缺段
    bad5 = good.replace("## 错认知\n- 拆开喷漆就能解决内部锈。\n- 补漆笔点一下就能止住鼓包。\n", "")
    r5, _ = check(bad5)
    if not any("D1" in r or "D4" in r for r in r5):
        print("负控失败：缺错认知段未抓")
        return 1

    print("self-test 7/7（正样过，七类负控全红）")
    return 0


def _plan_for_dir(d):
    """从季刊计划里找这篇的 only_answer（按目录名里的 P1-xx / P2-xx 对上 id）。

    2026-12-02 实锚：原来只往上跳两级，落在 drafts/ 上，永远找不到计划，
    于是 D5（选题漂移）静默不判——闸看起来在跑，判据根本没执行。
    正法：一层层往上找，最多找四层，找到第一个 SEASON-*-PAINT-*.json 为止。
    """
    import glob
    m = re.search(r"(P\d-\d{2})", os.path.basename(d))
    if not m:
        return None
    cur = os.path.abspath(d)
    for _ in range(4):
        cur = os.path.dirname(cur)
        hits = sorted(glob.glob(os.path.join(cur, "SEASON-*-PAINT-*.json")))
        # 2026-12-02 实锚：v3 与 v5 都在库时，按文件名排序会把已标 SUPERSEDED 的
        # v3 排在前面，于是拿旧题的 only_answer 来比新稿，D5 红得莫名其妙。
        # 正法=按修改时间倒序，最新的执行版优先。
        hits.sort(key=lambda x: os.path.getmtime(x), reverse=True)
        if not hits:
            continue
        for p in hits:
            try:
                plan = json.load(open(p, encoding="utf-8"))
            except Exception:
                continue
            for a in plan.get("articles") or []:
                if a.get("id") == m.group(1):
                    return a
    return None


def main(argv):
    if "--self-test" in argv:
        return _selftest()
    d = None
    if "--dir" in argv:
        d = argv[argv.index("--dir") + 1]
    dm = None
    if "--in" in argv:
        dm = argv[argv.index("--in") + 1]
    if d:
        dm = os.path.join(d, "DEMAND.md")
        dr = os.path.join(d, "draft.md")
        draft = open(dr, encoding="utf-8").read() if os.path.exists(dr) else None
        plan = _plan_for_dir(d)
    else:
        draft = None
        if "--draft" in argv:
            draft = open(argv[argv.index("--draft") + 1], encoding="utf-8").read()
        plan = None
    if not dm or not os.path.exists(dm):
        print("FAIL 没有 DEMAND.md：这篇不许进写作（正身=DEMAND-CRAFT-v1.md）")
        return 1
    reds, warns = check(open(dm, encoding="utf-8").read(), draft, plan)
    for w in warns:
        print("  [WARN] %s" % w)
    for r in reds:
        print("  [RED ] %s" % r)
    if reds:
        print("FAIL 调研件 %d 项红" % len(reds))
        return 1
    print("PASS 调研件合格")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

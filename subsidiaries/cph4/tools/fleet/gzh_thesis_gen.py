#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_thesis_gen.py — 论点供给器：把"等论点"变成"批量出草稿论点"。

为什么需要它（2026-11-29 复盘）：
  产线瓶颈不是工具，是论点。每篇要有主张/机制/反例/代价/自验，这套东西只能人给，
  于是产能卡在我一个人身上。但论点不是凭空想的——它是**知识库里两条互相拉扯的条目**
  碰出来的：一条说"应该这样"，另一条说"但条件变了"。

做法（不许编事实）：
  1 只在同一领域内找"张力对"：一条 ok（可写）+ 一条 needs-confirm 或 另一条 ok；
  2 用两条原文生成论点卡草稿，**只用库里已有的话**，缺口写成待补占位；
  3 输出到 drafts/<日期>/<slug>/THESIS.draft.md，等人（我）改一遍才算论点卡。
  4 机器不自己签字：生成的草稿永远带 NEEDS-HUMAN-EDIT 标记。

用法（默认走 --from-tree：季论点 + 这一期要回答的问题；库里条目只作事实线索）：
  python3 subsidiaries/cph4/tools/fleet/gzh_thesis_gen.py --from-tree PAINT --limit 2
  python3 subsidiaries/cph4/tools/fleet/gzh_thesis_gen.py --from-bank --limit 5   # 仅试验：两条库条目只能并排，容易写成"拌"
  python3 subsidiaries/cph4/tools/fleet/gzh_thesis_gen.py --from-tree GONE
  python3 subsidiaries/cph4/tools/fleet/gzh_thesis_gen.py --self-test
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date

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
sys.path.insert(0, HERE)
GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
BANK = os.path.join(GZH, "RESEARCH", "KNOWLEDGE-BANK-v1.json")
TREES = os.path.join(GZH, "TOPIC-TREES-v1.json")
DRAFTS = os.path.join(GZH, "drafts")


def entries():
    try:
        return json.load(open(BANK, encoding="utf-8")).get("entries") or []
    except Exception:
        return []


def by_domain():
    out = {}
    for e in entries():
        out.setdefault(e.get("领域") or "其他", []).append(e)
    return out


def tension_pairs(min_size=2):
    """同一领域内两两配对，返回 (a, b, 张力说明)。"""
    out = []
    for dom, es in by_domain().items():
        if len(es) < min_size:
            continue
        for i in range(len(es)):
            for j in range(i + 1, len(es)):
                a, b = es[i], es[j]
                if a.get("id") == b.get("id"):
                    continue
                # 只配**真的有张力**的两种：
                #   ① 一条有硬来源、一条待确认（"有据"与"通行说法"对撞）
                #   ② 两条都能写，但一条带代价/反例词（说法本身就在讲取舍）
                # 同域两条平平的常识配对没有争论空间，配出来只是把两段话并排——那是拌。
                st = {a.get("状态"), b.get("状态")}
                if "ok" in st and "needs-confirm" in st:
                    out.append((a, b, "一条有硬来源，一条只是通行说法——正好拿来问「到底该信哪条」", dom))
                elif a.get("状态") == b.get("状态") == "ok" and \
                        any(w in (str(a.get("说法")) + str(b.get("说法"))) for w in ("代价", "反而", "但不", "却")):
                    out.append((a, b, "同一领域里两种取舍，读者需要被指明在什么条件下选哪条", dom))
    return out


def slugify(t):
    return re.sub(r"[^\w\u4e00-\u9fff]+", "-", t or "").strip("-")[:40]


def render(a, b, why, dom):
    """生成论点卡草稿：全部内容来自库里的原话，缺口留占位，不编。"""
    return f"""# 论点卡草稿（NEEDS-HUMAN-EDIT）｜{dom}

> 机器按知识库两条条目生成的草稿，**必须有人改一遍才能当论点卡用**。
> 缺的段落写着「待补」，不许直接交给模型出稿。

主张（待补，一句话、可被告倒）：
机制（来自库，只能用到这个程度）：{a.get('说法')}；同时，{b.get('说法')}
反例（待补：什么条件下上面这条不成立）：
代价（待补：这个取舍牺牲了什么）：
自验（待补：读者自己怎么看/摸/查）：

机器发现的两条为什么放一起：{why}
两条的来源：{(a.get('依据') or '')[:120]} ／ {(b.get('依据') or '')[:120]}
常见误区：{a.get('常见误区') or '（无）'} ／ {b.get('常见误区') or '（无）'}
"""


def gen_from_bank(limit=5, outdir=None):
    made = []
    for a, b, why, dom in tension_pairs()[:limit]:
        title = f"待定题｜{dom}：{str(a.get('说法'))[:12]}…与{str(b.get('说法'))[:12]}…"
        d = os.path.join(outdir or os.path.join(DRAFTS, date.today().isoformat()), slugify(title))
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, "THESIS.draft.md")
        open(p, "w", encoding="utf-8").write(render(a, b, why, dom))
        made.append(p)
    return made


def gen_from_tree(tree_id, limit=3, ep=None):
    """按季论点给每期生成骨架：季论点 + 这一期要回答的问题 + 待补四段。"""
    t = next((x for x in json.load(open(TREES, encoding="utf-8"))["trees"] if x["id"] == tree_id), None)
    if not t:
        return []
    made = []
    eps = t.get("episodes") or []
    if ep:
        eps = [x for x in eps if x.get("n") == ep]
    picked = []
    for e in eps:
        d0 = os.path.join(DRAFTS, date.today().isoformat(), slugify(e["title"]))
        if os.path.exists(os.path.join(d0, "THESIS.md")):
            continue      # 已有正式论点卡的不再生成
        picked.append(e)
        if len(picked) >= limit:
            break
    for e in picked:
        title = e["title"]
        d = os.path.join(DRAFTS, date.today().isoformat(), slugify(title))
        os.makedirs(d, exist_ok=True)
        body = f"""# 论点卡草稿（NEEDS-HUMAN-EDIT）｜{t['母题']} 第 {e['n']} 期

> 季论点：{t.get('季论点') or '（未立）'}
> 这一期要回答：{e.get('question')}
> 上一期留下的问题：{e.get('from_prev') or '（无）'}

主张（待补：这一期是季论点的一条证据，还是它的一个反例？）
机制（可用的事实线索）：{e.get('evidence')}
反例（待补）
代价（待补）
自验（待补）

写作风险：{e.get('risk') or '（无）'}
"""
        p = os.path.join(d, "THESIS.draft.md")
        open(p, "w", encoding="utf-8").write(body)
        made.append(p)
    return made


def self_test():
    fails = []
    es = entries()
    if len(es) < 10:
        fails.append("知识库太小（%d 条），供不出论点" % len(es))
    pairs = tension_pairs()
    if not pairs:
        fails.append("找不到任何张力对——说明库里没有可争论的东西")
    # 正样：生成的草稿必须带 HAVE-HUMAN 标记与五段占位，且不许出现"已确认"字样
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        made = gen_from_bank(2, outdir=td)
        if not made:
            fails.append("--from-bank 没生成草稿")
        for p in made:
            t = open(p, encoding="utf-8").read()
            for lab in ("主张", "机制", "反例", "代价", "自验"):
                if lab not in t:
                    fails.append("%s 缺段落 %s" % (os.path.basename(os.path.dirname(p)), lab))
            if "NEEDS-HUMAN-EDIT" not in t:
                fails.append("草稿没打机读标记")
            if "待补" not in t:
                fails.append("草稿没有待补占位（等于机器替人下结论）")
        # 负控：不许在草稿里写"已核实/已确认"
        for p in made:
            t = open(p, encoding="utf-8").read()
            if re.search(r"已核实|已确认|已签", t):
                fails.append("草稿里出现了已核实/已确认字样")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 4/4（库够大/能找到张力对/草稿五段齐且待补/不许自称已核实）")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-bank", action="store_true")
    ap.add_argument("--from-tree", default=None)
    ap.add_argument("--ep", type=int, default=None, help="指定第几期（不给就取前几期未写论点卡的）")
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    made = gen_from_bank(a.limit) if a.from_bank else []
    if a.from_tree:
        made += gen_from_tree(a.from_tree, a.limit, a.ep)
    if not made:
        ap.print_help()
        return 1
    print("生成论点卡草稿 %d 份（都标 NEEDS-HUMAN-EDIT，必须人改完才能出稿）：" % len(made))
    for p in made:
        print("  ", os.path.relpath(p, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())

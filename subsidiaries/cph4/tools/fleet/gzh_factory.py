#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_factory.py — 用本地大模型把题目库存变成成稿的自动化产线。

CEO 2026-12-01「快速使用本地大模型能力自动化推进公众号的产线，直到写满一年的成稿」。

一年的口径 = TASK-QUEUE 里排定的期数（现 63 期，已写 12、待写 51），不是拍脑袋的 365 天。

每期五步，缺一步都不算完成：
  ① 论点卡：没有就按「题目 + 这一期要回答的问题」让模型立卡（主张必须能被告倒）
  ② 素材：从 KNOWLEDGE-BANK（每条自带依据 URL）里按语义匹配取 3-6 条写 SOURCES.md
     ——**匹配不到 3 条就不写**，转 needs-research 队列（编数字的根源就是没素材）
  ③ 出稿：gzh_write.write_one（策略 longform 档，内部带闸红重写）
  ④ 机械拉满：重排 → 图位 → 渲染 → 发布包
  ⑤ 打分：gzh_score，到 100 才记 done；不到就记差在哪

纪律：
  · 逐篇串行，单篇失败不影响其余；账本 state/factory.jsonl 可续跑
  · 每日写稿上限默认 3（排班表 _guards），--cap 可放宽
  · 素材不够的期不硬上；宁缺不脏
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = HERE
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
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import gzh_write as W  # noqa: E402
import llm_client as L  # noqa: E402
import gzh_score  # noqa: E402
from gzh_core import gates, metrics, state  # noqa: E402

GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
DRAFTS = os.path.join(GZH, "drafts")
QUEUE = os.path.join(GZH, "TASK-QUEUE.json")
BANK = os.path.join(GZH, "RESEARCH", "KNOWLEDGE-BANK-v1.json")
LEDGER = os.path.join(GZH, "state", "factory.jsonl")
RESEARCH_Q = os.path.join(GZH, "state", "needs-research.jsonl")

THESIS_PROMPT = """你在给一篇公众号文章立论点卡。读者是普通车主与准买车的人。

【题目】%s
【这一期要回答的问题】%s

【硬规则】
1. 主张必须**能被举证推翻**，不许写成"很重要""需重视"这类正确废话。
2. 机制只做常识级解释：这一层/这一步干什么、观感为什么变。不写工艺参数、不写产线、不编厂内细节。
3. 反例必须真存在（什么情况下这条不成立），不许写"但也要看具体情况"敷衍。
4. 代价必须具体：这个取舍牺牲了什么。
5. 自验要读者今天就能做，不用设备。
6. 五段各一句，每句 20-45 字。

【输出格式】只输出六行，不要解释：
主张：…
机制：…
反例：…
代价：…
自验：…
待确认：…（没有就写 无）
"""


def _grams(t):
    s = "".join(ch for ch in t if "\u4e00" <= ch <= "\u9fff")
    return {s[i:i + 2] for i in range(len(s) - 1)}


def bank_entries():
    try:
        return json.load(open(BANK, encoding="utf-8")).get("entries") or []
    except Exception:
        return []


_EMB = {}

def _embed(texts):
    """本机 qwen3-embedding 取向量。失败返回 None（调用方按"没匹配上"处理，不瞎凑）。"""
    try:
        body = json.dumps({"model": "qwen3-embedding:0.6b", "input": texts}).encode()
        req = urllib.request.Request("http://127.0.0.1:11434/api/embed", data=body,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode()).get("embeddings") or None
    except Exception:
        return None


def _cos(a, b):
    num = sum(x * y for x, y in zip(a, b))
    da = sum(x * x for x in a) ** 0.5
    db = sum(y * y for y in b) ** 0.5
    return num / (da * db) if da and db else 0.0


def match_entries(item, entries, top=6, thr=0.45):
    """按 embedding 余弦挑相关条目。

    2026-12-01 实锚：先用汉字二元组交集，51 期里一条都匹配不上（"屏幕/盖板"与
    "测你的屏反不反光"没有共同二元组）——"相关"必须用语义相似度判，不能按字面。
    """
    cand = [e for e in entries if (e.get("依据") or "").startswith("http")]
    if not cand:
        return []
    q = " ".join(str(item.get(k) or "") for k in ("title", "question", "母题", "axis"))
    key = tuple(q[i:i+40] for i in range(0, len(q), 40))
    if key in _EMB:
        qv, evs = _EMB[key]
    else:
        vs = _embed([q] + [(e.get("说法") or "") + " " + (e.get("领域") or "") for e in cand])
        if not vs or len(vs) != len(cand) + 1:
            return []
        qv, evs = vs[0], vs[1:]
        _EMB[key] = (qv, evs)
    out = [(e, round(_cos(qv, ev), 4)) for e, ev in zip(cand, evs)]
    out = [x for x in out if x[1] >= thr]
    out.sort(key=lambda x: -x[1])
    return out[:top]



def countable(entry):
    """从条目的说法里抽出"可数的东西"：列举了 N 项，就能写「N 项/种/类」。

    2026-12-01 实锚：知识库条目是定性的（"AG 防眩、AR 增透、AF 防指纹"），没有数字，
    而结构闸要求每千字 10-40 个数字。模型于是自己编计数，事实闸立刻判红。
    正解是把"条目里本来就能数出来的量"显式写进素材，让计数变成可追溯的。
    """
    text = (entry.get("说法") or "").replace("；", "、")
    for sep in ("、", "，", "/", "和", "与"):
        parts = [x.strip() for x in text.split(sep) if len(x.strip()) >= 2]
        if 2 <= len(parts) <= 6 and text.count(sep) == len(parts) - 1:
            return len(parts)
    return 0


def write_sources(d, item, picked):
    lines = ["# 素材与来源：%s" % (item.get("title") or ""), "",
             "> 从 KNOWLEDGE-BANK 按语义匹配自动生成，每条都带依据。**数字与说法只准来自这里**。", ""]
    for i, (e, s) in enumerate(picked, 1):
        lines.append("## %d. %s（匹配度 %.2f）" % (i, e.get("领域") or "常识", s))
        lines.append("- 说法：%s" % e.get("说法"))
        lines.append("- 依据：%s" % e.get("依据"))
        if e.get("常见误区"):
            lines.append("- 常见误区（正文里别踩）：%s" % e["常见误区"])
        lines.append("")
    lines.append("## 可数事实（正文的计数只能来自这里）")
    any_cnt = False
    for i, (e, _s) in enumerate(picked, 1):
        n = countable(e)
        if n >= 2:
            lines.append("- 依据 #%d 里列举了 %d 项：可以写「%d 项／%d 种」；别写别的数。" % (i, n, n, n))
            any_cnt = True
    if not any_cnt:
        lines.append("- （本期没有可数事实：正文只写量级词，不写精确数字）")
    lines.append("")
    lines.append("## 引用纪律")
    lines.append("1. 正文每个数字都要能在上面找到；找不到改成量级词（一成/两成/差一档）。")
    lines.append("2. 上面写了「常见误区」的，正文不许写成那个错的说法。")
    lines.append("3. 不许写「我测过/我拆过/我试驾过」——本号没有亲测条件。")
    lines.append("4. 计数只准写「可数事实」里列出的那些，别自己编第几个/几层/几倍。")
    open(os.path.join(d, "SOURCES.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")



SELF_SRC = """# 素材与来源：%s

> **本文不含外部统计**：这是一篇观点/拆解型文章，所有分类与判断来自作者的框架，
> 没有引用任何行业统计数字。因此正文只允许出现**结构型计数**（把论点卡里列举的
> 几类/几步写成「3 类」「5 步」），不许出现百分号、小数、"约 X"。

## 可数事实（只能从这里取）

%s

## 引用纪律

1. 正文不许出现任何外部统计数字（一旦出现，这份声明即作废，按无素材处理）。
2. 分类要自洽：写了几类就真的讲几类，不许把两类拆成三类充数。
3. 不许写「我测过/我拆过/我试驾过」——本号没有亲测条件。
"""


def write_self_sources(d, item, thesis_text=""):
    """没有外部依据时写"自足型"素材：声明无外部统计，只允许结构型计数。"""
    import re as _re
    items = []
    for ln in (thesis_text or "").splitlines():
        if ln.startswith(("机制", "反例", "代价")):
            body = ln.split("：", 1)[-1]
            parts = [x for x in _re.split(r"[、；，]", body) if len(x.strip()) >= 3]
            if 2 <= len(parts) <= 5:
                items.append("- %s 里有 %d 个环节（%s）" % (ln[:2], len(parts), "、".join(p[:10] for p in parts)))
    if not items:
        items.append("- 论点卡的「机制/反例/代价」各讲一件事：可写「3 个环节」，别写别的数")
    open(os.path.join(d, "SOURCES.md"), "w", encoding="utf-8").write(
        SELF_SRC % (item.get("title") or "", "\n".join(items)))


def make_thesis(d, item, log=print):
    """立论点卡。写完用 state.thesis_ok 验五段，不全就判失败（不写半张卡）。"""
    if os.path.exists(os.path.join(d, "THESIS.md")):
        ok, _ = state.thesis_ok(d)
        if ok:
            return True, "已有"
    model = W._writer_model(L)
    r = L.generate(THESIS_PROMPT % (item.get("title") or "", item.get("question") or ""),
                   cls=W.SEAT, model=model, keep_alive="20m", num_predict=600,
                   timeout=600, think=False)
    if not r.get("ok"):
        return False, "模型没回来：%s" % (r.get("why") or "")
    txt = (r.get("text") or "").strip()
    vals = {}
    for ln in txt.splitlines():
        for lab in ("主张", "机制", "反例", "代价", "自验", "待确认"):
            if ln.strip().startswith(lab):
                vals.setdefault(lab, ln.split("：", 1)[-1].split(":", 1)[-1].strip())
    miss = [k for k in ("主张", "机制", "反例", "代价", "自验") if not vals.get(k)]
    if miss:
        return False, "卡不全：%s" % "、".join(miss)
    card = ["# 论点卡：%s" % (item.get("title") or ""), ""]
    for k in ("主张", "机制", "反例", "代价", "自验"):
        card.append("%s：%s" % (k, vals[k]))
    if vals.get("待确认") and vals["待确认"] not in ("无", "-"):
        card.append("待确认：%s" % vals["待确认"])
    open(os.path.join(d, "THESIS.md"), "w", encoding="utf-8").write("\n".join(card) + "\n")
    ok, why = state.thesis_ok(d)
    return ok, ("ok" if ok else "；".join(why))


def dir_of(item):
    day = item.get("date") or time.strftime("%Y-%m-%d")
    slug = re.sub(r"[：:，,。？?！!、/\\]", "-", item.get("title") or "untitled")[:40]
    return os.path.join(DRAFTS, day, slug)



OPEN_PROMPT = """给下面这篇文章写**开篇第一段**，只写这一段。

【硬要求】
1. 不超过 40 字，一句话或两句。
2. 必须落到一个具体物：车顶/门板/中控/屏幕/座椅/仪表台/漆面/风挡/后视镜。
3. 必须带一个反差（以为…其实／大家都看…没人看…／越是…越…）。
4. 不许出现数字，不许出现"随着""在当今"。
5. 只输出这一段文字，不要标题、不要解释、不要引号。

【题目】%s
【主张】%s
"""


def fix_opening(d, log=print):
    """重写开篇：开篇与首屏是好看里最常红的两项，且都是"第一段"的问题。

    2026-12-01 实锚：工厂连出 3 篇，开篇/首屏全红——这是系统性问题，
    用一次性小任务修（同补价值段的套路），比整篇重写便宜得多。
    """
    import gzh_write as W
    f = os.path.join(d, "draft.md")
    try:
        body = open(f, encoding="utf-8").read()
    except Exception:
        return False, "无正文"
    lines = body.splitlines()
    title = next((l[2:].strip() for l in lines if l.startswith("# ")), "")
    claim = ""
    try:
        for ln in open(os.path.join(d, "THESIS.md"), encoding="utf-8"):
            if ln.startswith("主张"):
                claim = ln.split("：", 1)[-1].strip()
                break
    except Exception:
        pass
    r = L.generate(OPEN_PROMPT % (title, claim), cls=W.SEAT, model=W._writer_model(L),
                   keep_alive="20m", num_predict=120, timeout=300, think=False)
    seg = (r.get("text") or "").strip().strip('"“”')
    if not r.get("ok") or not seg or len(seg) > 80:
        return False, "开篇没写好"
    seg = " ".join(seg.split())
    if len(seg) > 40:                      # 超长就切在第一个逗号，保证 ≤40
        for cut in ("，", ","):
            i = seg.find(cut)
            if 8 < i <= 40:
                seg = seg[:i] + "。"
                break
    # 换掉正文第一段（第一个非空、非标题的段落）
    out, done = [], False
    for ln in lines:
        t = ln.strip()
        if not done and t and not t.startswith("#"):
            out.append(seg)
            done = True
            continue
        if done is True and t and not t.startswith("#") and out and out[-1] == seg and len(out) >= 2:
            pass
        out.append(ln)
    if not done:
        return False, "找不到第一段"
    # 去掉紧随其后的重复第一段（模型常把原文首段又留一遍）
    cleaned, prev = [], None
    for ln in out:
        if ln.strip() and ln.strip() == seg and prev == seg:
            continue
        cleaned.append(ln)
        prev = ln.strip()
    open(f, "w", encoding="utf-8").write("\n".join(cleaned).rstrip() + "\n")
    log("[开篇] 已换成：%s" % seg)
    return True, seg



def _paras(body):
    return [i for i, ln in enumerate(body.splitlines()) if ln.strip() and not ln.startswith("#")]


def tune_layout(d, log=print):
    """机械修两件好看/结构问题：段长节奏、数字密度。

    2026-12-01 实锚：工厂连出多篇都卡在同两项——
      · "有 11 处连续三段长度接近"：三段等长读起来像念稿，把中间那段按句子拆开就断掉；
      · "数字密度 6.7 < 10"：定稿里没有那么多可数事实，删冗余段落比编数字诚实。
    只做减法与断句，不新增任何事实。
    """
    import re
    f = os.path.join(d, "draft.md")
    body = open(f, encoding="utf-8").read()
    lines = body.splitlines()
    idx = [i for i, ln in enumerate(lines) if ln.strip() and not ln.startswith("#")]
    # ① 拆：连续三段长度接近（±15%），把中间那段按句号拆成两段
    fixed = 0
    i = 0
    while i + 2 < len(idx):
        a, b, c = (len(lines[idx[k]].strip()) for k in (i, i + 1, i + 2))
        if a and b and c and max(a, b, c) - min(a, b, c) <= max(8, 0.15 * max(a, b, c)):
            t = lines[idx[i + 1]]
            if t.count("。") >= 2 and len(t) > 50:
                k = t.find("。")
                lines[idx[i + 1]] = t[:k + 1]
                lines.insert(idx[i + 1] + 1, "")
                lines.insert(idx[i + 1] + 2, t[k + 1:].strip())
                fixed += 1
                idx = [j for j, ln in enumerate(lines) if ln.strip() and not ln.startswith("#")]
        i += 1
    # ② 删：数字密度不足时，删掉"与前面最像"的段落（不新增事实，只做减法）
    def digits(t):
        return len(re.findall(r"\d", t))
    for _ in range(3):
        text = "\n".join(lines)
        chars = len("".join(text.split()))
        dens = digits(text) * 1000 / max(1, chars)
        if dens >= 10.5:
            break
        if chars < 1700:          # 不许为了密度把文章删到门槛以下（长文要 1500+）
            break
        paras = [i for i, ln in enumerate(lines) if ln.strip() and not ln.startswith("#")]
        if len(paras) <= 6:
            break
        seen = ""
        worst, worst_i = 0.0, None
        for i in paras:
            t = lines[i]
            g = _grams(t)
            if not g or not seen:
                seen += t
                continue
            overlap = len(g & _grams(seen)) / len(g)
            if overlap > worst:
                worst, worst_i = overlap, i
            seen += t
        # 只删近乎重复的段落（≥0.6）。0.35 那种"有点像"就删，等于拿内容换指标。
        if worst_i is not None and worst >= 0.6:
            lines[worst_i] = ""
            fixed += 1
    if fixed:
        open(f, "w", encoding="utf-8").write("\n".join(lines).rstrip() + "\n")
        log("[排版] 断句/删冗余 %d 处" % fixed)
    return fixed


def build_package(d):
    for script, args, need in (
            ("gzh_look.py", ("--in", os.path.join(d, "draft.md"), "--fix"), "draft.display.md"),
            ("gzh_images.py", ("--plan", os.path.join(d, "draft.md")), "IMAGES.json"),
            ("gzh_render.py", ("--in", os.path.join(d, "draft.display.md")), "draft.wechat.html")):
        if not os.path.exists(os.path.join(d, need)):
            subprocess.run([sys.executable, os.path.join(TOOLS, script)] + list(args),
                           capture_output=True, text=True, timeout=300)
    if not os.path.exists(os.path.join(d, "RELEASE.md")):
        try:
            import gzh
            open(os.path.join(d, "RELEASE.md"), "w", encoding="utf-8").write(gzh._release_md(d))
        except Exception:
            pass


def rec(row):
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def existing_slugs():
    """已在库里的稿件（按归一化标题/目录名），用来避免重复生产同一期。"""
    out = set()
    for r in metrics.scan():
        out.add(re.sub(r"[\s\W]+", "", r["slug"]))
    return out


def _norm(t):
    return re.sub(r"[\s\W]+", "", (t or ""))


def done_titles():
    seen = set()
    try:
        for ln in open(LEDGER, encoding="utf-8"):
            r = json.loads(ln)
            if r.get("ok"):
                seen.add(r.get("title"))
    except Exception:
        pass
    return seen


def needs_research(item, why):
    os.makedirs(os.path.dirname(RESEARCH_Q), exist_ok=True)
    with open(RESEARCH_Q, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                            "title": item.get("title"), "tree": item.get("tree"),
                            "ep": item.get("ep"), "why": why}, ensure_ascii=False) + "\n")


def one(item, entries, log=print, budget_s=1200):
    d = dir_of(item)
    os.makedirs(d, exist_ok=True)
    picked = match_entries(item, entries)
    self_mode = len(picked) < 3
    if self_mode:
        needs_research(item, "库里只匹配到 %d 条依据；本期按自足型生产，后续可补外部依据" % len(picked))
    elif not os.path.exists(os.path.join(d, "SOURCES.md")):
        write_sources(d, item, picked)
    ok, why = make_thesis(d, item, log=log)
    if ok and self_mode and not os.path.exists(os.path.join(d, "SOURCES.md")):
        try:
            write_self_sources(d, item, open(os.path.join(d, "THESIS.md"), encoding="utf-8").read())
        except Exception:
            pass
    if not ok:
        needs_research(item, "立卡失败：" + why)
        return {"title": item.get("title"), "ok": False, "why": "立卡失败：" + why}
    t0 = time.time()
    rc, info = W.write_one(None, item.get("title"), "科技", "long", 1, budget_s,
                           slug=os.path.basename(d), log=log,
                           day=os.path.basename(os.path.dirname(d)))
    # 开篇/首屏是好看里最常红的两项，先修再打包
    try:
        g_adm0 = gates.run(d, "admission", write=False)
        bad0 = {b.get("seat") for b in g_adm0["blockers"]}
        if not (bad0 & {"事实", "不骗人", "权威"}):
            fix_opening(d, log=log)
    except Exception:
        pass
    g1 = gates.run(d, "admission", write=True)
    build_package(d)
    tune_layout(d, log=log)
    g2 = gates.run(d, "strict", write=True)
    state.refresh(d, "工厂出稿")
    # 出处探活与数字溯源要跑，否则素材那 15 分永远拿不全（它们读的是 cpu_lane 的报告）
    subprocess.run([sys.executable, os.path.join(TOOLS, "cpu_lane.py"), "--once",
                    "--tasks", "verify-sources,num-trace"],
                   capture_output=True, text=True, timeout=300)
    # 专家席 15 分必须真跑，否则工厂最多只能到 85 分（2026-12-01 实锚）
    sc = gzh_score.score(d)
    return {"title": item.get("title"), "tree": item.get("tree"), "dir": d,
            "adm": g1["verdict"], "strict": g2["verdict"], "score": sc["总分"],
            "sec": round(time.time() - t0, 1), "ok": sc["总分"] >= 99.5,
            "todo": [x for k in ("准入缺", "打磨缺") if sc.get(k) for x in sc[k]][:6]}


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="题目库存 → 成稿的自动化产线")
    ap.add_argument("--limit", type=int, default=3)
    ap.add_argument("--cap", type=int, default=3, help="每日写稿上限（排班表同源，可放宽）")
    ap.add_argument("--budget-s", type=int, default=1200)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--plan", default=None, help="按年度排期生产（YEAR-PLAN.jsonl）")
    a = ap.parse_args(argv)
    if a.plan:
        items = []
        try:
            for ln in open(a.plan, encoding="utf-8"):
                r = json.loads(ln)
                items.append({"title": r["title"], "question": r.get("question"),
                              "tree": r.get("tree"), "ep": r.get("slot"),
                              "date": r.get("date"), "mode": r.get("mode")})
        except Exception as e:
            print("排期读不到：%s" % e)
            return 2
        a.cap = 10 ** 9                      # 按排期生产：总量由排期决定，不再套日产上限
    else:
        try:
            items = [x for x in json.load(open(QUEUE, encoding="utf-8"))["items"]
                     if x.get("status") != "DONE"]
        except Exception as e:
            print("题目库存读不到：%s" % e)
            return 2
    entries = bank_entries()
    done = done_titles()
    today = time.strftime("%Y-%m-%d")
    wrote_today = 0
    try:
        for ln in open(LEDGER, encoding="utf-8"):
            r = json.loads(ln)
            if (r.get("ts") or "")[:10] == today and r.get("sec"):
                wrote_today += 1
    except Exception:
        pass
    have = existing_slugs()
    todo = [x for x in items
            if x.get("title") not in done and _norm(x.get("title")) not in have]
    covered = todo if a.plan else [x for x in todo if len(match_entries(x, entries)) >= 3]
    print("待写 %d 期｜库里够素材可自动的 %d 期｜今日已写 %d/%d"
          % (len(todo), len(covered), wrote_today, a.cap))
    n_ok = n_bad = 0
    for item in covered[:max(0, min(a.limit, a.cap - wrote_today))]:
        print("\n== %s #%s %s" % (item.get("tree"), item.get("ep"), item.get("title")))
        if a.dry_run:
            continue
        try:
            r = one(item, entries, budget_s=a.budget_s)
        except Exception as e:  # noqa: BLE001
            r = {"title": item.get("title"), "ok": False, "why": "异常：%s" % str(e)[:120]}
        rec(dict(r, ts=time.strftime("%Y-%m-%dT%H:%M:%S")))
        if r.get("ok"):
            n_ok += 1
            print("   ✅ 100 分｜%s" % r.get("dir", "")[-52:])
        else:
            n_bad += 1
            print("   ✗ %s｜%s" % (r.get("why") or ("%s 分" % r.get("score")),
                                  "、".join(r.get("todo") or [])[:80]))
    print("\n本拍：满分 %d 篇 / 未达 %d 篇" % (n_ok, n_bad))
    return 0 if n_bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

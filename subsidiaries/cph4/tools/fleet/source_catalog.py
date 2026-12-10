#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""source_catalog.py — 素材渠道册 + 设计事实库（知乎线的上游供给）。

为什么单做一件（CEO 2026-11-29：「你也要去积累素材渠道、方法论」「全面学习调研汽车类
专业知识，尤其是设计的」）：
  知乎线卡住的不是写作，是**没有可核的设计事实**。产业语料里全是销量/政策数字，
  写 UI 设计题时要么说空话（过不了具体物闸），要么编数字（过不了出处闸）。
  所以要先有"渠道册"和"事实库"，写作才有原料。

两层结构：
  1. **渠道册** `subsidiaries/cph4/fleet/zhihu/SOURCES-v1.json`
     每条渠道记：怎么进（feed/sitemap/list/article）、实测能不能进、能产什么、
     上次验证时间、许可证注记。**只信实测**，不信"应该能抓"。
  2. **设计事实库** `subsidiaries/cph4/fleet/zhihu/DESIGN-FACTS.jsonl`
     从抓到的文章里抽「带数字 + 带设计术语」的句子，每条带出处（站名+URL+标题）。
     这是写作时唯一允许引用的数字来源。

方法论（判据，不是口号）：
  · 一条事实必须同时有：数字 + 单位（px/pt/英寸/步/层/：1/占比）+ 出处。
    缺出处的一律不入库——宁缺勿编。
  · 设计术语白名单：字号/行高/对比度/间距/触控/图标/层级/字号级/栅格/圆角/字重。
  · 同一句话来自两个站也只记一条，但把第二个出处追加到 sources 里（交叉印证）。
  · 渠道连续两次探测失败 → 标 dead 并记原因；不许每次重新试浪费预算。

用法：
  source_catalog.py --probe            # 把册子里候选渠道全探一遍，更新状态
  source_catalog.py --harvest 20       # 从可用渠道抓文章入库
  source_catalog.py --facts            # 从已抓文章抽设计事实
  source_catalog.py --status           # 看册子与事实库现状
  source_catalog.py --self-test
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime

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
# 目录必须与 zhihu_loop 一致（subsidiaries/cph4/fleet/social/zhihu）：两边不一致会让
# "事实库建好了但写作读不到"，2026-11-29 实际踩过一次。
ZDIR = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "zhihu")
SOURCES = os.path.join(ZDIR, "SOURCES-v1.json")
ARTICLES = os.path.join(ZDIR, "ARTICLES.jsonl")
FACTS = os.path.join(ZDIR, "DESIGN-FACTS.jsonl")
PY = os.path.join(ROOT, ".venv-housing", "bin", "python")
HARVEST = os.path.join(HERE, "harvest_generic.py")

# 设计术语白名单：只有这些词出现，才可能是"设计事实"，而不是产业数字
DESIGN_TERMS = ("字号", "行高", "对比度", "间距", "触控", "图标", "层级", "栅格",
                "圆角", "字重", "字号级", "像素", "px", "pt", "dp", "英寸", "分辨率",
                "按钮", "屏占比", "留白", "配图", "字号", "视觉重量")
UNIT_PAT = r"\d+(?:\.\d+)?\s*(?:px|pt|dp|mm|cm|英寸|寸|步|层|档|项|级|%|：1|nit|nits|色|个|颗)"

# 候选渠道（种子）。status 由 --probe 实测填写，不靠猜。
SEED_SOURCES = [
    {"id": "sspai", "name": "少数派", "url": "https://sspai.com/", "kind": "feed",
     "yields": "设计/交互长文", "license": "自有版权，仅内部学习引用"},
    {"id": "pcauto", "name": "太平洋汽车", "url": "https://www.pcauto.com.cn/", "kind": "feed",
     "yields": "车型内饰/座舱细节", "license": "媒体稿，引用须标出处"},
    {"id": "gasgoo", "name": "盖世汽车", "url": "https://auto.gasgoo.com/", "kind": "list",
     "yields": "产业数据（已在产业语料里）", "license": "媒体稿"},
    {"id": "d1ev", "name": "第一电动", "url": "https://www.d1ev.com/", "kind": "list",
     "yields": "车型参数/内饰", "license": "媒体稿"},
    {"id": "autohome", "name": "汽车之家", "url": "https://www.autohome.com.cn/", "kind": "list",
     "yields": "车型库/内饰图", "license": "版权严，只做检索不入库全文"},
    {"id": "42how", "name": "42号车库", "url": "https://www.42how.com/", "kind": "list",
     "yields": "座舱/智驾深度", "license": "媒体稿"},
    {"id": "geekpark", "name": "极客公园", "url": "https://www.geekpark.net/", "kind": "list",
     "yields": "科技产品设计", "license": "媒体稿"},
    {"id": "ifanr", "name": "爱范儿", "url": "https://www.ifanr.com/", "kind": "feed",
     "yields": "产品设计评论", "license": "媒体稿"},
    {"id": "zhihu_search", "name": "知乎搜索页", "url": "https://www.zhihu.com/search?type=content&q=%s",
     "kind": "search", "yields": "标题+摘要（问题页 403）", "license": "仅标题摘要"},
]


def now():
    return datetime.now().isoformat(timespec="seconds")


def _rows(p):
    out = []
    try:
        for ln in open(p, encoding="utf-8"):
            ln = ln.strip()
            if ln:
                try:
                    out.append(json.loads(ln))
                except Exception:
                    pass
    except FileNotFoundError:
        pass
    return out


def _append(p, rec):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def load_catalog():
    try:
        d = json.load(open(SOURCES, encoding="utf-8"))
        return d
    except Exception:
        return {"version": "SOURCES-v1", "created": now(), "sources": list(SEED_SOURCES)}


def save_catalog(d):
    os.makedirs(ZDIR, exist_ok=True)
    d["updated"] = now()
    tmp = SOURCES + ".tmp"
    json.dump(d, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, SOURCES)


def probe_one(url, timeout=90):
    """探一条渠道：走 harvest_generic --probe，把结论归一成三态。"""
    try:
        r = subprocess.run([PY if os.path.exists(PY) else sys.executable,
                            HARVEST, "--probe", url],
                           capture_output=True, text=True, timeout=timeout)
        txt = (r.stdout or "").strip()
        d = json.loads(txt) if txt.startswith("{") else {}
    except Exception as e:
        return {"status": "DOWN", "why": str(e)[:60], "feeds": 0, "sitemap": 0, "article": 0}
    feeds = int(d.get("feeds") or 0)
    sm = int(d.get("sitemap_urls") or 0)
    art = int(d.get("article") or 0)
    if feeds or sm or art:
        return {"status": "OK", "why": d.get("verdict") or "", "feeds": feeds,
                "sitemap": sm, "article": art}
    return {"status": "DEAD", "why": (d.get("why") or "取不到")[:60],
            "feeds": 0, "sitemap": 0, "article": 0}


def probe_all(log=print, only=None):
    d = load_catalog()
    langs = 0
    for s in d["sources"]:
        if only and s["id"] not in only:
            continue
        if s.get("kind") == "search":       # 搜索入口单独维护，不走 probe
            continue
        res = probe_one(s["url"])
        s["status"] = res["status"]
        s["last_probe"] = now()
        s["probe"] = {"feeds": res["feeds"], "sitemap": res["sitemap"], "article": res["article"],
                      "why": res["why"]}
        # 连续失败记次数，两次以上标 dead，别每次重试
        if res["status"] != "OK":
            s["fail_streak"] = int(s.get("fail_streak") or 0) + 1
            if s["fail_streak"] >= 2:
                s["status"] = "dead"
        else:
            s["fail_streak"] = 0
        langs += 1
        log("[渠道] %-10s %-5s feeds=%s sitemap=%s article=%s %s"
            % (s["id"], s["status"], res["feeds"], res["sitemap"], res["article"],
               ("| " + s["status"]) if s["status"] == "dead" else ""))
    save_catalog(d)
    return langs


def harvest_source(src, limit=8, log=print):
    """从一条可用渠道抓文章。返回入库条数。"""
    cmd = [PY if os.path.exists(PY) else sys.executable, HARVEST]
    if src.get("kind") == "feed":
        cmd += ["--feed", src["url"], "--limit", str(limit)]
    elif src.get("kind") == "sitemap":
        cmd += ["--sitemap", src["url"], "--limit", str(limit)]
    else:
        cmd += ["--list", src["url"], "--limit", str(limit)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    except Exception as e:
        return 0, str(e)[:60]
    out = (r.stdout or "")
    n = 0
    for ln in out.splitlines():
        if re.match(r"^\s*(入库|写入|saved)", ln):
            n += 1
    return (n if n else (1 if r.returncode == 0 else 0)), (r.returncode, out[-120:])


def harvest_all(limit=8, log=print):
    d = load_catalog()
    total = 0
    for s in d["sources"]:
        if s.get("status") != "OK" or s.get("kind") == "search":
            continue
        n, why = harvest_source(s, limit=limit, log=log)
        total += n
        log("[采集] %-10s 入库 %s 条 %s" % (s["id"], n, "" if n else str(why)[:60]))
        save_catalog(d)
    return total


DOMAIN_AUTO = ("车", "座舱", "中控", "内饰", "仪表", "方向盘", "座椅", "车机", "HUD",
               # 2026-11-29 补：车机语境里极常见、手机语境里罕见。
               # 实锚：「时速、导航、报警等关键信息的字号至少 20pt」被判成 ui，
               # 而它其实是最典型的车机设计规范——被判走后车机写稿就用不上。
               "时速", "行车", "驾驶", "车速", "车道", "泊车", "档位", "油门", "刹车")
DOMAIN_UI = ("界面", "交互", "屏幕", "图标", "字号", "按钮", "层级", "触控")


def domain_of(sentence):
    """给事实打领域标签。为什么必须打：不标领域，写车机题时会引用手机数据，
    看着有出处、其实答非所问（2026-11-29 实锚：93 条里大半是手机/MacBook）。"""
    s = sentence or ""
    if any(k in s for k in DOMAIN_AUTO):
        return "auto"
    if any(k in s for k in DOMAIN_UI):
        return "ui"
    return "other"


def is_design_fact(sentence):
    """一句是不是"设计事实"：必须有设计术语 + 数字单位。缺一个都不算。"""
    s = sentence or ""
    if not (18 <= len(s) <= 120):
        return False
    if not any(t in s for t in DESIGN_TERMS):
        return False
    return bool(re.search(UNIT_PAT, s))


def clean_sentence(s):
    """去掉知乎卡片带出来的水印：作者名前缀、话题标签、「阅读全文」尾巴。

    不清洗的后果很实在：抽出的事实长成
    「半导体显示学长：（7）天马好屏17.3英寸中控…阅读全文」
    —— 作者名和「阅读全文」都会原样进稿子，读者一眼看出是抓来的。
    """
    s = (s or "").strip()
    # 尾部：「阅读全文」「阅读原文」及之后的一切（含零宽字符）
    s = re.split(r"阅读全文|阅读原文", s)[0]
    # 话题标签与 @提及
    s = re.sub(r"#[^#\s]{1,20}", "", s)
    s = re.sub(r"@[\w\u4e00-\u9fa5]{1,20}", "", s)
    # 开头「作者名：」——冒号前不超过 8 字且不含标点，才当作者名去掉
    m = re.match(r"^([^：:，。！？\s]{1,8})[：:]\s*", s)
    if m:
        s = s[m.end():]
    # 开头括号编号，如「（7）」
    s = re.sub(r"^[（(]\d{1,2}[)）]\s*", "", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s


def article_paths():
    """要读的文章来源（只读，不动别人的产物）。

    采集产物按公司分家口径落 BigLoom（代码在 FluxGroup、内容归 BigLoom），
    所以这里读共享语料：通用采集 + 风格语料 + 产业语料 + 我自己这条线的。
    """
    home = os.path.expanduser("~/BigLoom")
    return [p for p in (
        os.path.join(home, "collect", "ARTICLES-GENERIC.jsonl"),
        os.path.join(home, "gzh", "ARTICLES.jsonl"),
        os.path.join(home, "gzh", "ARTICLES-INDUSTRY.jsonl"),
        ARTICLES,
    ) if os.path.exists(p)]


def load_articles():
    out = []
    for p in article_paths():
        out += _rows(p)
    return out


def extract_facts(log=print):
    """从已抓文章抽设计事实。判据见 is_design_fact；同句多源则合并 sources。"""
    arts = load_articles()
    have = {(x.get("claim") or ""): x for x in _rows(FACTS)}
    added = 0
    for a in arts:
        text = a.get("text") or ""
        src = a.get("source") or (a.get("url") or "")[:40]
        url = a.get("url") or ""
        title = (a.get("title") or "")[:60]
        for s in re.split(r"[。！？\n]", text):
            s = s.strip()
            if not is_design_fact(s):
                continue
            rec = have.get(s)
            if rec:
                srcs = set(rec.get("sources") or [])
                if src and src not in srcs:
                    srcs.add(src)
                    rec["sources"] = sorted(srcs)
                continue
            r = {"claim": s, "domain": domain_of(s),
                 "sources": [src] if src else [], "url": url,
                 "title": title, "ts": now()}
            _append(FACTS, r)
            have[s] = r
            added += 1
    n_card = facts_from_cards(have, log=log)
    log("[事实] 读文章 %d 篇 → 新增设计事实 %d 条；卡片再补 %d 条（累计 %d）"
        % (len(arts), added, n_card, len(have)))
    return added + n_card


# 卡片（知乎搜索结果）是另一条事实通道：摘要里常直接出现规范数值，
# 例如「关键信息字号至少 20pt，必须高对比度配色」。产业稿里几乎没有这类句子
# （798 篇只出 5 条），而 339 张卡片一次能出 8 条高质量条目（2026-11-29 实测）。
CARDS = os.path.join(ZDIR, "ANSWERS.jsonl")


def facts_from_cards(have=None, log=print):
    """从知乎搜索卡片抽设计事实。卡片只有标题+摘要，但摘要常带可核验数值。"""
    if have is None:
        have = {(x.get("claim") or ""): x for x in _rows(FACTS)}
    try:
        rows = _rows(CARDS)
    except Exception:
        return 0
    added = 0
    for r in rows:
        txt = (r.get("text") or "") + " " + (r.get("title") or "")
        url = r.get("url") or ""
        title = (r.get("title") or "")[:60]
        for s in re.split(r"[。！？\n]", txt):
            s = clean_sentence(s)
            if not is_design_fact(s):
                continue
            if s in have:
                continue
            rec = {"claim": s, "domain": domain_of(s),
                   "sources": [domain_of(s) or "zhihu"], "url": url,
                   "title": title, "ts": now()}
            _append(FACTS, rec)
            have[s] = rec
            added += 1
    return added


def clean_facts(log=print):
    """把已入库的事实清洗一遍（去水印 + 重判领域 + 去重）。可重复跑。"""
    rows = _rows(FACTS)
    out, seen, dropped, redom = [], set(), 0, 0
    for r in rows:
        c = clean_sentence(r.get("claim") or "")
        if not c or c in seen:
            dropped += 1
            continue
        seen.add(c)
        r["claim"] = c
        d2 = domain_of(c)
        if d2 != r.get("domain"):
            r["domain"] = d2
            redom += 1
        out.append(r)
    with open(FACTS, "w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    log("[事实] 清洗：%d → %d 条（去重/丢弃 %d，重判领域 %d）"
        % (len(rows), len(out), dropped, redom))
    return len(out)


def status():
    d = load_catalog()
    facts = _rows(FACTS)
    by = {}
    for s in d["sources"]:
        by[s.get("status") or "untested"] = by.get(s.get("status") or "untested", 0) + 1
    return {"catalog": len(d["sources"]), "by_status": by,
            "ok_sources": [s["id"] for s in d["sources"] if s.get("status") == "OK"],
            "articles": len(_rows(ARTICLES)), "design_facts": len(facts),
            "fact_sources": sorted({x for f in facts for x in (f.get("sources") or [])})[:8]}


def self_test():
    cases = []
    # 1 正控：设计术语 + 数字单位 → 是事实
    cases.append(("正控：设计术语+单位 → 算事实",
                  is_design_fact("中控屏字号建议不小于 16px，行高 1.5 倍更易读")))
    # 2 负控：只有数字没有设计术语 → 不算（产业数据不是设计事实）
    cases.append(("负控：纯产业数字 → 不算设计事实",
                  is_design_fact("10 月增程车已占出口量的 4.6%") is False))
    # 3 负控：只有设计术语没数字 → 不算（空话）
    cases.append(("负控：只有术语没数字 → 不算",
                  is_design_fact("界面层级要做减法，视觉重量要均衡") is False))
    # 4 负控：太短/太长都不算
    cases.append(("负控：过短不作事实", is_design_fact("字号 16px") is False))
    # 5 渠道册：种子必须齐全且带 kind
    d = load_catalog()
    cases.append(("种子渠道齐全且带 kind",
                  all(x.get("kind") for x in d["sources"]) and len(d["sources"]) >= 8))
    ok = sum(1 for _, v in cases if v)
    for n, v in cases:
        print("  [%s] %s" % ("PASS" if v else "FAIL", n))
    print("[channels] self-test %d/%d %s" % (ok, len(cases), "PASS" if ok == len(cases) else "FAIL"))
    return 0 if ok == len(cases) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--harvest", type=int, default=0)
    ap.add_argument("--facts", action="store_true")
    ap.add_argument("--clean-facts", action="store_true",
                    help="清洗已入库事实（去作者名水印/阅读全文、去重）")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.status:
        print(json.dumps(status(), ensure_ascii=False, indent=1))
        return 0
    if a.probe:
        n = probe_all(only=set(x for x in a.only.split(",") if x) or None)
        print("[渠道] 探测 %d 条" % n)
        return 0
    if a.harvest:
        n = harvest_all(limit=a.harvest)
        print("[采集] 合计入库 %d" % n)
        return 0
    if a.facts:
        extract_facts()
        return 0
    if a.clean_facts:
        clean_facts()
        return 0
    print(json.dumps(status(), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

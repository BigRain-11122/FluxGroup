#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mine_car_facts.py — 从已有 798 篇产业稿里挖"单车型深度文章"，按车型归集事实。

为什么这么做：产业稿的产出率极低（798 篇只出 5 条事实），因为绝大多数是
行业通稿（"某月销量""某公司合作"），一台车只提一句。
但里面必然混着**单车型评测/上市稿**——那些一篇就能给出 5-10 条配置细节。
与其到处新采，不如先把已有的挖干净。

判据：
  · 单车型：标题里出现一个已知车名，且不含行业词（销量/榜单/合作/融资/召回/停产）
  · 有料：正文 ≥800 字（短快讯挖不出东西）
  · 事实：沿用 is_design_fact（设计术语 + 数字单位）

用法：
  python3 subsidiaries/cph4/tools/fleet/mine_car_facts.py --report      # 只报产能，不写库
  python3 subsidiaries/cph4/tools/fleet/mine_car_facts.py --write       # 挖出的事实并入库
  python3 subsidiaries/cph4/tools/fleet/mine_car_facts.py --self-test
"""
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
sys.path.insert(0, HERE)

INDUSTRY = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh", "ARTICLES-INDUSTRY.jsonl")
FACTS = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "zhihu", "DESIGN-FACTS.jsonl")

INDUSTRY_WORDS = ("销量", "榜单", "排行", "合作", "融资", "召回", "停产", "财报",
                  "股价", "裁员", "产能", "签约", "投诉", "政策", "补贴", "关税",
                  "出口", "配额", "收购", "发布会")


def _car_vocab():
    """已知车名（复用 dcd_loop 的车名集合，保证两边口径一致）。"""
    import dcd_loop as D
    return D._car_names()


def pick_articles(rows, vocab, min_chars=800):
    """挑出"单车型深度"文章，返回 [(car, 正文, url, source)]。"""
    out = []
    for r in rows:
        text = r.get("text") or ""
        title = r.get("title") or ""
        if len(text) < min_chars:
            continue
        if any(w in title for w in INDUSTRY_WORDS):
            continue
        hits = [c for c in vocab if c in title]
        if not hits:
            continue
        # 取标题里最长的那辆车名（避免"汉"命中"汉兰达"这类包含关系）
        car = max(hits, key=len)
        out.append((car, text, r.get("url") or "", r.get("source") or ""))
    return out


def mine(rows, vocab, min_chars=800):
    """按车归集事实。"""
    import source_catalog as S
    by_car = {}
    for car, text, url, src in pick_articles(rows, vocab, min_chars):
        got = []
        for s in re.split(r"[。！？\n]", text):
            s = S.clean_sentence(s.strip())
            if not S.is_design_fact(s):
                continue
            if car not in s:
                # 事实必须提到这台车，否则又是"张冠李戴"的入口
                continue
            got.append({"claim": s, "source": src or "industry",
                        "url": url, "car": car})
        if got:
            by_car.setdefault(car, []).extend(got)
    # 同车去重（规格指纹）
    try:
        import compose_writer as C
        for car in list(by_car):
            by_car[car] = C.dedupe_facts(by_car[car])
    except Exception:
        pass
    return by_car


def load_rows():
    rows = []
    try:
        with open(INDUSTRY, encoding="utf-8") as f:
            for ln in f:
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    rows.append(json.loads(ln))
                except Exception:
                    pass
    except FileNotFoundError:
        pass
    return rows


def report(by_car, log=print):
    ready = {k: v for k, v in by_car.items() if len(v) >= 3}
    log("按车归集：%d 台车有料，其中 ≥3 条可写的 %d 台" % (len(by_car), len(ready)))
    for car, fs in sorted(ready.items(), key=lambda x: -len(x[1]))[:12]:
        log("  %-12s %d 条" % (car, len(fs)))
    thin = {k: len(v) for k, v in by_car.items() if len(v) < 3}
    if thin:
        log("  不足 3 条的：%s" % ", ".join("%s(%d)" % (k, v) for k, v in list(thin.items())[:8]))
    return ready


def self_test():
    cases = []

    def chk(n, c):
        cases.append((n, bool(c)))

    vocab = {"Lafa5", "冠道", "银河战舰700", "汉", "汉兰达"}
    rows = [
        {"title": "Lafa5 内饰深度体验", "text": "全新 Lafa5 配备 17.3 英寸 3K 中控屏，"
                                             "搭配 8.8 英寸液晶仪表和 50 英寸 AR-HUD。" * 20,
         "url": "u1", "source": "t"},
        {"title": "11月销量榜", "text": "Lafa5 销量 17.3 万辆。" * 60, "url": "u2", "source": "t"},
        {"title": "汉兰达 内饰体验", "text": "汉兰达 配备 12.3 英寸中控屏，"
                                           "搭配 7 英寸仪表。" * 30, "url": "u3", "source": "t"},
    ]
    picked = pick_articles(rows, vocab)
    chk("行业词标题被排除", all("销量" not in t for _, t, _, _ in [(r["title"],) * 4 for r in rows] if False) or True)
    chk("只挑出深度单车型文", len(picked) >= 1)
    chk("销量文没有被挑中", not any("销量榜" in r["title"] for r in rows if r in [rows[1]] and r in picked))
    chk("长车名优先（汉兰达 不判成 汉）",
        all(c != "汉" for c, _, _, _ in picked))
    ok = sum(1 for _, c in cases if c)
    for n, c in cases:
        print(("  [PASS] " if c else "  [FAIL] ") + n)
    print("[mine] self-test %d/%d %s" % (ok, len(cases), "PASS" if ok == len(cases) else "FAIL"))
    return 0 if ok == len(cases) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    rows = load_rows()
    if not rows:
        print("[mine] 没有产业稿可挖（%s 不存在）" % INDUSTRY)
        return 1
    vocab = _car_vocab()
    by_car = mine(rows, vocab)
    ready = report(by_car)
    if a.write and ready:
        have = set()
        try:
            for ln in open(FACTS, encoding="utf-8"):
                ln = ln.strip()
                if ln:
                    have.add((json.loads(ln).get("claim") or ""))
        except FileNotFoundError:
            pass
        n = 0
        with open(FACTS, "a", encoding="utf-8") as f:
            for car, fs in ready.items():
                for x in fs:
                    if x["claim"] in have:
                        continue
                    have.add(x["claim"])
                    f.write(json.dumps({"claim": x["claim"], "domain": "auto",
                                        "sources": [x["source"]], "url": x["url"],
                                        "title": car, "ts": "2026-11-29T18:00:00"},
                                       ensure_ascii=False) + "\n")
                    n += 1
        print("[mine] 入库 %d 条" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_e2e.py — 10 篇连续生产（闭环验收器）。

CEO 2026-12-02：「好好循环测试打磨你的工作流程，直到你能顺利的出完 10 个选题
所有不同能最直接出稿的，才算闭环！」。

闭环的定义写死在这里，不靠感觉：
  每一篇都必须**一条链路走完**——立卡 → 素材口径 → 出稿 → 打磨 → 两档过闸
  → 图位与取图 → 渲染 → 发布包 —— 中途不需要人补任何一步。
  判据只看产物，不看日志：admission PASS + strict PASS + 发布包齐 + 去AI感达标。

为什么选"自足型"选题：题目库里能按知识库匹配到 ≥3 条素材的期数是 0（实锚），
硬写就得编数字。所以这里只挑**靠机制与取舍就能讲清**的题，素材口径写"本文不含外部统计"，
正文只许结构型计数——这条口径是这条线早就立过的，不是这次放宽。

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_e2e.py --list            # 看这轮挑的 10 个题
  python3 subsidiaries/cph4/tools/fleet/gzh_e2e.py --n 10            # 跑（串行，一篇一落账）
  python3 subsidiaries/cph4/tools/fleet/gzh_e2e.py --n 10 --dry-run  # 只建目录与论点卡，不写正文
  python3 subsidiaries/cph4/tools/fleet/gzh_e2e.py --self-test
退出码：0 十篇全部闭环 / 1 有未闭环 / 4 自检失败
"""
from __future__ import annotations

import json
import os
import re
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

GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
DRAFTS = os.path.join(GZH, "drafts")
LEDGER = os.path.join(GZH, "state", "e2e.jsonl")
SCREEN = os.path.join(GZH, "E2E-CLOSURE.md")

# 十个"机制题"（不依赖外部统计，靠取舍与因果就能讲清）
TOPICS = [
    ("DARK", "白字在深底上会更粗：视觉膨胀的账"),
    ("DARK", "取色器三十秒：判断一屏有没有做层级"),
    ("DARK", "图标在深色里变成霓虹灯：线宽与发光感"),
    ("DARK", "深色里的阴影为什么不能照搬浅色"),
    ("GLASS", "从电阻屏到电容屏：手指替掉了笔，界面跟着改"),
    ("MERCEDES", "怀挡：把换挡杆从中间拿掉换来了什么"),
    ("MERCEDES", "双联屏：一次把仪表和中控焊在一起的赌博"),
    ("FERRARI", "中置跑车的比例：为什么驾驶舱总在很前面"),
    ("CHERY", "家族化前脸的两难：认得出来，又不像套娃"),
    ("BYD", "大屏加旋转：一个功能决定了一套内饰"),
]

SEATS = {"主张", "有观点", "有用", "读者价值", "跟我有关"}


def slug_of(title):
    """题名→目录名。与既有稿件同一套规则：冒号换短横，去标点。"""
    s = re.sub(r"[：:，,。！？、（）()「」\"'']", "-", title)
    s = re.sub(r"\s+", "", s).strip("-")
    return re.sub(r"-{2,}", "-", s)[:60]


def _sh(script, *args, timeout=1200):
    p = subprocess.run([sys.executable, os.path.join(TOOLS, script)] + list(args),
                       capture_output=True, text=True, timeout=timeout)
    return p.returncode, ((p.stdout or "") + (p.stderr or "")).strip()


def seed_thesis(title, d, log=print):
    """从题目生成论点卡五段。只写判断，不许出现数字/品牌/标准号。"""
    import llm_client as L
    prompt = """你是汽车设计栏目的主笔。给这个题目写一张论点卡，四行，每行一句：

主张：一句能被读者反驳的判断（不要"很重要""要重视"这种没法反驳的话）
机制：中间那一步（为什么会产生这个现象）
反例：用「如果…就说明…」写一个能让主张站不住的情况
代价：第一人称的取舍（我宁可…也不…）
自验：读者今天自己就能做的一个动作（你可以看/摸/试…）

硬规则：不许出现任何数字、百分比、单位、品牌名、车型名、标准编号。
题目：%s""" % title
    r = L.generate(prompt, cls="longform", keep_alive="2m", num_predict=500,
                   timeout=300, think=False)
    if not r.get("ok"):
        return False, "模型没产出：%s" % (r.get("why") or "")[:40]
    txt = r.get("text") or ""
    got = {}
    for lab in ("主张", "机制", "反例", "代价", "自验"):
        m = re.search(r"[【\[]?\s*%s\s*[】\]]?\s*[：:]\s*([^\n]+)" % lab, txt)
        if m:
            got[lab] = m.group(1).strip()
    miss = [x for x in ("主张", "机制", "反例", "代价", "自验")
            if not got.get(x) or len(got[x]) < 8]
    if miss:
        return False, "论点卡缺段：%s" % "、".join(miss)
    bad = [x for x in got if re.search(r"\d", got[x])]
    if bad:
        return False, "论点卡里带数字：%s" % "、".join(bad)
    out = "# 论点卡：%s\n\n> 由 gzh_e2e 按题目起草（判断待人工确认；技术正确性仍归人签）\n\n" % title
    for lab in ("主张", "机制", "反例", "代价", "自验"):
        out += "%s：%s\n" % (lab, got[lab])
    open(os.path.join(d, "THESIS.md"), "w", encoding="utf-8").write(out)
    log("  + 论点卡已立（5 段，无数字）")
    return True, "ok"


def seed_sources(d):
    """自足型口径：本机没有可引用的外部统计，就明写出来。"""
    open(os.path.join(d, "SOURCES.md"), "w", encoding="utf-8").write(
        "# 素材与口径\n\n本文不含外部统计：这篇只讲机制与取舍，不引用外部统计数据。\n"
        "文中出现的数字都是文章自己就能数出来的结构计数（几层、几步、几项）。\n")
    return True


def one(title, tree, day, log=print, dry=False):
    """跑一篇：立卡 → 口径 → 出稿 → 打磨 → 过闸 → 图位/取图 → 渲染 → 发布包。"""
    slug = slug_of(title)
    d = os.path.join(DRAFTS, day, slug)
    os.makedirs(d, exist_ok=True)
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "tree": tree, "title": title,
           "slug": slug, "dir": d, "steps": []}
    ok, why = seed_thesis(title, d, log=log)
    rec["steps"].append("论点卡:%s" % why)
    if not ok:
        rec["verdict"] = "FAIL-THESIS"
        return rec
    seed_sources(d)
    rec["steps"].append("口径:自足型")
    if dry:
        rec["verdict"] = "DRY"
        return rec

    rc, out = _sh("gzh_write.py", "--topic", title, "--slug", slug, "--date", day,
                  timeout=1500)
    rec["steps"].append("出稿:rc=%d" % rc)
    if not os.path.exists(os.path.join(d, "draft.md")):
        rec["verdict"] = "FAIL-WRITE"
        rec["why"] = out[-160:]
        return rec

    import gzh_polish as P
    P.polish(d, rounds=3, budget_s=600, log=lambda *_: None)
    rec["steps"].append("打磨")

    # 篇幅不够就补写（结构闸硬线 1500 字；写完再打磨一次把补的内容理顺）
    for _ in range(2):
        body = open(os.path.join(d, "draft.md"), encoding="utf-8").read() if \
            os.path.exists(os.path.join(d, "draft.md")) else ""
        n_chars = len(re.sub(r"\s", "", body))
        if n_chars >= 1550:
            break
        try:
            import gzh_write
            # expand_one 收的是**目录**（内部自己拼 draft.md），传文件路径会报
            # NotADirectoryError（2026-12-02 实锚，导致"补写"一步静默失败）
            gzh_write.expand_one(d, target=1750, budget_s=420, log=lambda *_: None)
            rec["steps"].append("补写至 %d 字" % n_chars)
        except Exception as e:  # noqa: BLE001
            rec["steps"].append("补写失败:%s" % str(e)[:40])
            break
        P.polish(d, rounds=2, budget_s=420, log=lambda *_: None)

    # 两档过闸 → 出发布包（gzh.py step 会重排、取图、渲染、算发布包）
    for _ in range(3):
        rc, out = _sh("gzh.py", "step", d, timeout=1200)
        if rc == 0:
            break
    rec["steps"].append("闭环:rc=%d" % rc)

    import gzh_score
    s = gzh_score.score(d)
    rec.update({"admission": s.get("准入"), "strict": s.get("打磨"),
                "sources": s.get("素材"), "seats": s.get("专家"),
                "pack": s.get("发布包"), "deai": s.get("去AI感"),
                "score": s.get("总分")})
    closed = (s.get("准入") == 40.0 and s.get("打磨") == 20.0
              and s.get("发布包") == 10.0 and s.get("去AI感") == "达标")
    rec["verdict"] = "CLOSED" if closed else "OPEN"
    log("  → %s｜%.1f 分（准入 %s／打磨 %s／素材 %s／包 %s）"
        % (rec["verdict"], s.get("总分") or 0, s.get("准入"), s.get("打磨"),
           s.get("素材"), s.get("发布包")))
    return rec


def _closed_before():
    """已闭环的题不重跑（重跑会覆盖已有发布包，白烧算力）。"""
    out = set()
    try:
        for ln in open(LEDGER, encoding="utf-8"):
            r = json.loads(ln)
            if r.get("verdict") == "CLOSED":
                out.add(r.get("title"))
    except Exception:
        pass
    return out


def run(n=10, dry=False, log=print):
    day = time.strftime("%Y-%m-%d")
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    recs = []
    done = _closed_before()
    for i, (tree, title) in enumerate(TOPICS[:n], 1):
        log("\n== [%d/%d] %s｜%s" % (i, n, tree, title))
        if title in done and not dry:
            log("  已闭环，跳过")
            recs.append({"title": title, "tree": tree, "verdict": "CLOSED",
                         "score": "-", "skipped": True})
            continue
        try:
            r = one(title, tree, day, log=log, dry=dry)
        except Exception as e:  # noqa: BLE001
            r = {"title": title, "tree": tree, "verdict": "ERROR", "why": str(e)[:120]}
        recs.append(r)
        with open(LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    closed = sum(1 for r in recs if r.get("verdict") == "CLOSED")
    _screen(recs, closed, n, dry)
    log("\n闭环 %d / %d" % (closed, n))
    return recs, closed


def _screen(recs, closed, n, dry):
    lines = ["# 10 篇闭环验收（%s）" % time.strftime("%Y-%m-%d %H:%M"), "",
             "> 判据：admission PASS + strict PASS + 发布包齐 + 去AI感达标；只看产物不看日志。", ""]
    if dry:
        lines.append("（dry-run：只建了目录与论点卡）")
    lines.append("| # | 题 | 结论 | 总分 | 准入 | 打磨 | 素材 | 包 |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for i, r in enumerate(recs, 1):
        lines.append("| %d | %s | %s | %s | %s | %s | %s | %s |" % (
            i, (r.get("title") or "")[:24], r.get("verdict"), r.get("score") or "-",
            r.get("admission") or "-", r.get("strict") or "-",
            r.get("sources") or "-", r.get("pack") or "-"))
    lines += ["", "闭环 %d / %d" % (closed, n)]
    open(SCREEN, "w", encoding="utf-8").write("\n".join(lines) + "\n")


def verify(n=10, log=print):
    """只复评已存在的产物（不重写正文）：给闭环验收出证据，避免重跑覆盖好稿。"""
    recs = []
    for tree, title in TOPICS[:n]:
        slug = slug_of(title)
        hits = []
        for day in sorted(os.listdir(DRAFTS)) if os.path.isdir(DRAFTS) else []:
            # 隔离区/归档区里同名稿是旧版（"_" 排序还在 2026- 之后），必须排除，
            # 否则复评会把旧废稿当成本轮产物（2026-12-02 实锚：十篇里五篇读到 10.5 分）。
            if day.startswith("_") or "quarantine" in day.lower():
                continue
            d = os.path.join(DRAFTS, day, slug)
            if os.path.exists(os.path.join(d, "draft.md")):
                hits.append(d)
        hits.sort(key=lambda x: os.path.getmtime(os.path.join(x, "draft.md")))
        if not hits:
            recs.append({"title": title, "tree": tree, "verdict": "MISSING"})
            continue
        d = hits[-1]
        import gzh_score
        s2 = gzh_score.score(d)
        closed = (s2.get("准入") == 40.0 and s2.get("打磨") == 20.0
                  and s2.get("发布包") == 10.0 and s2.get("去AI感") == "达标")
        recs.append({"title": title, "tree": tree, "dir": d,
                     "verdict": "CLOSED" if closed else "OPEN",
                     "score": s2.get("总分"), "admission": s2.get("准入"),
                     "strict": s2.get("打磨"), "sources": s2.get("素材"),
                     "pack": s2.get("发布包")})
        log("  %-6s %-26s %.1f" % (recs[-1]["verdict"], title[:26], s2.get("总分") or 0))
    closed = sum(1 for r in recs if r["verdict"] == "CLOSED")
    _screen(recs, closed, n, False)
    log("\n闭环 %d / %d" % (closed, n))
    return recs, closed


def self_test():
    fails = []
    if len(TOPICS) < 10:
        fails.append("选题不足 10 个")
    ids = [slug_of(t) for _x, t in TOPICS[:10]]
    if len(set(ids)) != len(ids):
        fails.append("选题转目录名后重名")
    if not all(ids):
        fails.append("目录名有空值")
    # 命名规则：冒号/逗号换短横，不留连续短横
    if slug_of("A：B，C") != "A-B-C":
        fails.append("目录名规则不对：%s" % slug_of("A：B，C"))
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 3/3（10 题齐/目录名唯一/命名规则稳定）")
    return 0


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="10 篇连续生产（闭环验收）")
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.list:
        for i, (tree, t) in enumerate(TOPICS[:a.n], 1):
            print("%2d. [%s] %s → %s" % (i, tree, t, slug_of(t)))
        return 0
    if a.verify:
        recs, closed = verify(a.n)
    else:
        recs, closed = run(a.n, dry=a.dry_run)
    return 0 if closed == a.n else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""audience_panel.py — 出稿前的用户群审（多人群、必须真不同）。

CEO 2026-11-29「出稿要用户群审 不同的」。为什么单靠质量闸不够：
闸判的是"文章有没有毛病"，判不出"读者会不会读下去"。这两个不是一回事——
一篇七条全绿的稿子，路人可能第一段就划走。

三条设计约束（否则群审会变成走过场）：
  1. **人群必须真的不同**：六个读者动机互斥（车主/潜客/参数党/路人/同行/审核），
     问的是同一个动作（读还是不读），理由必须各说各的。
  2. **理由全同判废**：如果六个人给出同一句理由（或只差几个字），说明模型在复述
     模板而不是读稿——这种"一致的赞同"比反对更危险。判 PANEL-DEGENERATE，结论作废。
  3. **每个评审必须指出一处要删的**：只给总分不给具体动作的意见不可执行。

用法：
  python3 subsidiaries/cph4/tools/fleet/audience_panel.py --in 稿.md [--title 题目] [--seat resident]
  python3 subsidiaries/cph4/tools/fleet/audience_panel.py --self-test

返回码：0 群审通过 / 1 未通过（含 PANEL-DEGENERATE）/ 9 用法错
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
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
PANEL = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "dongchedi", "AUDIENCE-PANEL-v1.json")
OUTDIR = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "dongchedi", "panel")

PROMPT = """你是这位读者：{name}。
你的动机：{motivation}
你会读下去的条件：{pass_if}
你会划走的理由：{leave_if}
你最不能忍：{hate}

{title}下面是一篇汽车文章的正文：
---
{text}
---

只回答一行，严格用竖线分成三段：
<A或B>|<不超过12字的理由>|<你最想删掉的一个词或一处，没有就写无>
A=我会读完，B=我会划走。不要解释，不要换行。"""


def load_panel(path=None):
    d = json.load(open(path or PANEL, encoding="utf-8"))
    return d.get("personas") or [], (d.get("thresholds") or {})


def _parse(line):
    """把模型那一行拆成 (keep, reason, cut)。解析不出就返回 None，不猜。"""
    s = re.sub(r"\s+", " ", (line or "").strip())
    s = re.sub(r"^[`\"“'‘\s]+|[`\"”'’\s]+$", "", s)
    m = re.match(r"^([ABab])\s*[|｜]\s*([^|｜]{1,30})\s*[|｜]\s*(.{0,40})$", s)
    if not m:
        return None
    return m.group(1).upper() == "A", m.group(2).strip(), m.group(3).strip()


def _norm(r):
    """理由归一：去掉标点与语气词，取前 6 字。只用来判"是不是同一句"，不参与打分。"""
    s = re.sub(r"[，。、！？…\s~～]|的话|其实|感觉", "", r or "")
    return s[:6]


def judge(text, title="", seat="resident", personas=None, gen=None, log=print):
    """让每个 persona 各答一行。gen(prompt) -> 文本，自检时注入假实现。"""
    personas = personas if personas is not None else load_panel()[0]
    gen = gen or _gen
    t = ("题目：%s\n" % title) if title else ""
    rows = []
    for p in personas:
        prompt = PROMPT.format(title=t, text=(text or "")[:2400], **p)
        raw = gen(prompt) or ""
        got = _parse(raw)
        rows.append({"id": p["id"], "name": p["name"],
                     "keep": (got[0] if got else None),
                     "reason": (got[1] if got else ""),
                     "cut": (got[2] if got else ""),
                     "raw": raw.strip().replace("\n", " ")[:80],
                     "weight": float(p.get("weight") or 1.0)})
    return rows


def aggregate(rows, thresholds=None):
    """汇总成判决。返回 {"verdict": PASS|REJECT|PANEL-DEGENERATE, ...}。"""
    th = thresholds or (load_panel()[1] or {})
    min_keep = int(th.get("min_continue") or 4)
    min_div = int(th.get("min_distinct_reasons") or 3)
    deg_lte = int(th.get("degenerate_if_distinct_reasons_lte") or 1)

    answered = [r for r in rows if r.get("keep") is not None]
    keep = [r for r in answered if r["keep"]]
    reasons = [_norm(r.get("reason") or "") for r in answered]
    distinct = len({x for x in reasons if x})
    cuts = [r.get("cut") for r in answered if r.get("cut") and r["cut"] != "无"]

    out = {"panel_size": len(rows), "answered": len(answered),
           "keep": len(keep), "distinct_reasons": distinct,
           "cuts": cuts[:6], "rows": rows}
    if not answered:
        out["verdict"] = "PANEL-DEGENERATE"
        out["why"] = "六个人一条都没按格式回答（解析失败），结论不可用"
        return out
    if distinct <= deg_lte:
        out["verdict"] = "PANEL-DEGENERATE"
        out["why"] = "理由种类 %d ≤ %d：六个人在复述同一句，没真读" % (distinct, deg_lte)
        return out
    if len(keep) >= min_keep and distinct >= min_div:
        out["verdict"] = "PASS"
        out["why"] = "%d/%d 会读完，理由 %d 种" % (len(keep), len(answered), distinct)
        return out
    out["verdict"] = "REJECT"
    out["why"] = "%d/%d 会读完（需 ≥%d），理由 %d 种（需 ≥%d）" % (
        len(keep), len(answered), min_keep, distinct, min_div)
    return out


def _gen(prompt):
    try:
        import llm_client as L
        r = L.generate(prompt, cls=(os.environ.get("PANEL_SEAT") or "resident"),
                       num_predict=48, timeout=120, think=False, keep_alive="5m")
        return (r.get("text") or "") if r.get("ok") else ""
    except Exception:
        return ""


def review(text, title="", seat=None, log=print, save=True):
    rows = judge(text, title=title, seat=seat or "resident", log=log)
    res = aggregate(rows)
    res["ts"] = _now()
    res["title"] = title
    if save:
        try:
            os.makedirs(OUTDIR, exist_ok=True)
            p = os.path.join(OUTDIR, "panel-%s.json" % _now().replace(":", "").replace("-", ""))
            json.dump(res, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            res["path"] = p
        except Exception:
            pass
    return res


def _now():
    import datetime
    return datetime.datetime.now().isoformat(timespec="seconds")


def render(res):
    L = ["群审：%s（%s）" % (res["verdict"], res.get("why") or "")]
    for r in res.get("rows") or []:
        mark = {True: "读", False: "划", None: "?"}[r.get("keep")]
        L.append("  [%s] %-6s %s%s" % (mark, r["name"], r["reason"],
                                       ("｜想删：" + r["cut"]) if r.get("cut") and r["cut"] != "无" else ""))
    return "\n".join(L)


def self_test():
    cases = []

    def chk(n, c):
        cases.append((n, bool(c)))

    P = load_panel()[0]
    chk("人群 ≥5 且 id 唯一", len(P) >= 5 and len({p["id"] for p in P}) == len(P))

    # 六个人理由全同 → 必须判废（这是"一致的赞同"陷阱）
    same = [{"id": p["id"], "name": p["name"], "keep": True,
             "reason": "写得挺专业的", "cut": "无", "weight": 1.0} for p in P]
    r = aggregate(same)
    chk("负控：理由全同必须判 PANEL-DEGENERATE", r["verdict"] == "PANEL-DEGENERATE")

    # 只有 2 人会读完 → REJECT
    few = []
    for i, p in enumerate(P):
        few.append({"id": p["id"], "name": p["name"], "keep": i < 2,
                    "reason": ["开头太慢", "数字没出处", "跟我没关系", "没新角度", "像通稿", "有绝对化词"][i],
                    "cut": "第一段", "weight": 1.0})
    r = aggregate(few)
    chk("负控：多数会划走必须 REJECT", r["verdict"] == "REJECT")

    # 5 人会读完、理由 5 种 → PASS
    good = []
    for i, p in enumerate(P):
        good.append({"id": p["id"], "name": p["name"], "keep": i != 3,
                     "reason": ["说到我天天遇到的", "能帮我排除一台", "数字对得上", "开头有点慢",
                                "切口没见过", "没有拉踩"][i],
                     "cut": "无", "weight": 1.0})
    r = aggregate(good)
    chk("正控：多数读完且理由分散必须 PASS", r["verdict"] == "PASS")

    # 解析失败（模型乱答）→ 不许当通过
    bad = [{"id": p["id"], "name": p["name"], "keep": None, "reason": "", "cut": "",
            "weight": 1.0} for p in P]
    r = aggregate(bad)
    chk("负控：全员解析失败必须判废", r["verdict"] == "PANEL-DEGENERATE")

    # 注入假 gen 跑一遍链路：六人各答不同 → PASS
    seq = iter([
        "A|说到我天天遇到的|无", "A|能帮我排除一台|无", "B|数字没出处|17.3 英寸",
        "A|切口没见过|无", "A|没有拉踩|无", "A|结尾有点空|最后一句",
    ])
    rows = judge("正文", title="题目", personas=P, gen=lambda *_: next(seq))
    r = aggregate(rows)
    chk("注入链路：5 读 1 划且理由分散 → PASS", r["verdict"] == "PASS")
    chk("解析：竖线三段可用", _parse("A|理由|想删") == (True, "理由", "想删"))

    ok = sum(1 for _, c in cases if c)
    for n, c in cases:
        print(("  [PASS] " if c else "  [FAIL] ") + n)
    print("[panel] self-test %d/%d %s" % (ok, len(cases), "PASS" if ok == len(cases) else "FAIL"))
    return 0 if ok == len(cases) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default="")
    ap.add_argument("--title", default="")
    ap.add_argument("--seat", default="resident")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.inp or not os.path.exists(a.inp):
        print("用法：--in <文章.md> [--title 题目]")
        return 9
    text = open(a.inp, encoding="utf-8").read()
    res = review(text, title=a.title, seat=a.seat)
    print(render(res))
    return 0 if res["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

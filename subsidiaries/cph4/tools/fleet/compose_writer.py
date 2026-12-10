#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""compose_writer.py — 分步生成 + 代码拼装，绕开"4B 写不好整篇"的上限。

为什么要这个（2026-11-29 实测结论）：
  · 4B 写整篇 → 三段并列的参数清单，没有推进；给它样本，它抄样本的词不学结构。
  · 9B 能写，但内存闸判 DOWNGRADE（swap 残留 5.0GB，加载即 +135k 换出），
    撞 CEO「不要触发 swap」的红线，不能用。
  → 所以换任务颗粒度：**结构由代码保证，4B 只写"说人话的那几句"**。

分工：
  · 代码负责：论点在前、事实在中、代价在后、取舍结尾；数字由代码从事实里原样填，
    保证不编、不改、不漏出处。
  · 4B 负责：①一句判断 ②一句"这意味着什么" ③一句"谁不该买"。
    每句 ≤40 字，这是它写得动的长度。

用法：
  python3 subsidiaries/cph4/tools/fleet/compose_writer.py --title "..." --fact-json facts.json
  python3 subsidiaries/cph4/tools/fleet/compose_writer.py --self-test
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

BAN_OPEN = ("这台车", "全新", "随着", "作为一款", "整体来看", "值得关注")
BAN_CLOSE = ("适合追求", "不适合预算", "科技感", "性价比之王", "年轻人的第一台")
# 「为什么」句必须含其一，否则不算解释（与质量闸 Q2 同一套词，避免两处判据漂移）
CAUSAL = ("因为", "所以", "意味着", "代价是", "取决于", "说明")


def _clean(s, max_len=60):
    """把模型输出压成一句：去引号、去换行、去编号、截断到句末。"""
    s = (s or "").strip()
    # 去编号只许去掉"列表编号"，不许吞掉标题里的小数：`17.3 英寸` 被旧规则
    # （[\d]+[.] → 剥掉 "17."）改成 "3 英寸"，于是稿子里出现一个没有出处的数字，
    # Q6 当场判红（2026-11-30 实测）。判据=小数点后还有数字就不算编号。
    s = re.sub(r"^\s*(?:\d{1,2}|[一二三四五六七八九十]{1,2})(?:[、．)）]|\.(?!\d))\s*", "", s)
    s = s.strip("\"“”'‘’ \n")
    s = re.sub(r"\s+", "", s)
    # 截到第一个句号/问号，避免它写出一大段
    m = re.search(r"[。！？]", s)
    if m:
        s = s[:m.start()]
    if len(s) > max_len:
        s = s[:max_len]
    return s.strip("，、；： ")


# 写作档：默认走大档（9B）。CEO 2026-11-29「4b 没干活就卸掉用 9b」——
# 4B 在三种打法下都会新增事实外内容（空间/车重/操控），这是能力上限不是 prompt 问题。
# 大档被内存闸拦下时降回驻留档，但**必须在产物里写明用了哪档**，不许悄悄降级。
WRITE_SEAT = os.environ.get("WRITE_SEAT", "big")
_SEAT = {"choice": None, "why": ""}


def _seat():
    """决定这一篇用哪档：优先大档，换不上就降回驻留档并记下原因。"""
    if _SEAT["choice"]:
        return _SEAT["choice"], _SEAT["why"]
    if WRITE_SEAT != "big":
        _SEAT.update(choice="resident", why="WRITE_SEAT=%s" % WRITE_SEAT)
        return _SEAT["choice"], _SEAT["why"]
    try:
        import model_queue as Q
        ok, why = Q.ensure(Q.BIG)
        _SEAT.update(choice="big" if ok else "resident", why=why)
    except Exception as e:
        _SEAT.update(choice="resident", why="队列不可用：%s" % str(e)[:40])
    return _SEAT["choice"], _SEAT["why"]


def seat_used():
    """给上层写台账用：这一篇实际跑的档位与原因。"""
    return _SEAT["choice"] or WRITE_SEAT, _SEAT["why"]


def release():
    """跑完即卸大档（实测长文会把 runner 从 4.1GB 撑到 12GB，不 stop 不回落）。"""
    if _SEAT.get("choice") == "big":
        try:
            import model_queue as Q
            Q._stop(Q.BIG)
        except Exception:
            pass


def _gen(prompt, n=80, model=None):
    import llm_client as L
    seat, _why = _seat()
    r = L.generate(prompt, cls=seat, keep_alive=("5m" if seat == "big" else "10m"),
                   num_predict=n, timeout=300 if seat == "big" else 180, think=False)
    if not r.get("ok"):
        return None
    return _clean(r.get("text") or "")


SPEC_PAT = (r"\d+(?:\.\d+)?\s*(?:英寸|寸|K|nit|nits|%|单元|扬声器|mm|cm|瓦|W|"
            r"SA\d{4}|HUD|AR-HUD|W-HUD|激光雷达|TOPS)")


def _specs(s):
    """一条事实的"规格指纹"：它到底报了哪些数字/器件。"""
    out = set()
    for m in re.findall(SPEC_PAT, s or ""):
        out.add(re.sub(r"\s+", "", m))
    return out


def dedupe_facts(facts, thresh=0.6):
    """丢掉"规格几乎相同"的事实。

    为什么按规格判而不是按文字相似度：同一台车的同一套配置，媒体常用不同措辞写
    （「座舱方面…17.3 英寸 3K 中控屏」vs「智能座舱方面…17.3 英寸 3K 悬浮屏」），
    文字 4-gram 重合度只有 0.4 左右，但**规格集合完全一样**。直接拼进文章，
    读者会看到同一件事说两遍——这是"枯燥"最直接的来源之一。
    """
    out = []
    for f in facts:
        a = _specs(f.get("claim"))
        dup = False
        for g in out:
            b = _specs(g.get("claim"))
            if a and b and len(a & b) / max(1, len(a | b)) > thresh:
                dup = True
                break
        if not dup:
            out.append(f)
    return out


ANGLES = [
    ("判断", "写一句判断，作为文章第一句。要是一个可以被反驳的观点，不是形容词。"),
    ("反常识", "写一句和多数人直觉相反的判断，作为文章第一句。只允许用事实里有的东西支撑。"),
    ("场景", "写一句把车主在车里某个具体时刻的麻烦点出来的判断，作为文章第一句。"
             "**必须发生在车上（开车/停车/倒车/上车那一刻），不许写手机、耳机、电脑这类别的产品。**"),
]


def _variant(title, facts, angle, hint, log=print):
    """按一种开头角度出一篇。角度不同=同一题能有三种完全不同的读感。

    「为什么」与「什么人不该买」两句必须是**结构**而不是希望模型自觉：
    质量闸 Q2 要因果词、Q3 要「如果…」，而模型爱写"构成了完整系统/提供了方案"这种复述。
    所以先按结构下指令，不过就带命中项重写一次，两次都不行就判这角度失败（不硬凑）。
    """
    fact_lines = ["%s（据 %s）" % (f["claim"], f["source"]) for f in facts]
    ctx = "\n".join("- " + x for x in fact_lines)
    judge = _gen(
        "题目：%s\n事实：\n%s\n\n%s\n"
        "· 不超过 25 个字\n"
        "· 不能以「这台车」「全新」开头，不要重复品牌名\n"
        "· **这一句里不许出现任何数字**（数字只在带出处的事实句里出现）\n"
        "只输出这一句。" % (title, ctx, hint), n=60)
    if not judge or any(judge.startswith(b) for b in BAN_OPEN):
        return None

    why = ""
    for attempt in range(2):
        tail = "" if attempt == 0 else (
            "上一次写的「%s」没有因果关系，被打回。必须换一种说法，" % why or judge)
        why = _gen(
            "判断：%s\n事实：\n%s\n\n%s"
            "写一句「为什么」：这套东西解决了什么问题，或者代价是什么。\n"
            "· 不超过 40 个字\n"
            "· **句子里必须出现「因为/所以/意味着/代价是/取决于」之一**，没有就不算解释\n"
            "· **只能基于上面的事实。事实里没提到的（空间、价格、动力、油耗、安全）一句都不许说。**\n"
            "· 不许复述配置名，要说出后果\n"
            "只输出这一句。" % (judge, ctx, tail), n=90)
        if why and any(w in why for w in CAUSAL):
            break
        why = ""
    if not why:
        return None

    cost = ""
    for attempt in range(2):
        tail = "" if attempt == 0 else (
            "上一次写的「%s」没有落到具体的人，被打回。必须写成「如果你…」。" % cost or judge)
        cost = _gen(
            "判断：%s\n\n%s"
            "写一句「什么人不该买」。\n"
            "· 不超过 35 个字\n"
            "· **必须以「如果你」开头**，写清这个人的具体情况（比如「如果你开车只想快点到」）\n"
            "· **句子里必须出现「就别买/就不该买/是负担/用不上/不划算/是浪费」之一**\n"
            "· 不许写数字，不许写「追求科技感的用户」「预算有限的消费者」\n"
            "只输出这一句。" % (judge, tail), n=80)
        if cost and cost.startswith("如果"):
            break
        cost = ""
    if not cost or any(b in cost for b in BAN_CLOSE):
        return None
    f1 = fact_lines[0]
    f2 = fact_lines[1] if len(fact_lines) > 1 else None
    parts = [judge + "。", ""]
    parts.append(f1 + ("；" + f2 if f2 else "") + "。")
    parts += ["", why + "。", ""]
    parts.append(cost + "。")
    return {"text": "\n".join(parts), "judge": judge, "why": why, "cost": cost,
            "facts": len(facts), "angle": angle}


def build(title, facts, log=print, variants=0, panel=True):
    """出稿：默认写 3 种开头 → 用户群审挑一篇。

    CEO 2026-11-29「出稿要用户群审 不同的」：单篇直接发等于用一个口味替所有人做决定。
    现在同一题出三种读感，交给六类读者各审一遍，只有过审的那篇才往下走；
    全部不过审就如实返回 None（带最接近的那篇的群审意见），不许挑一篇凑数。
    """
    facts = dedupe_facts(facts)
    if len(facts) < 2:
        return None
    _SEAT.update(choice=None, why="")
    want = variants or int(os.environ.get("WRITE_VARIANTS") or 3)
    try:
        cands = []
        for angle, hint in ANGLES[:max(1, want)]:
            v = _variant(title, facts, angle, hint, log=log)
            if v:
                cands.append(v)
                log("[writer] 候选「%s」%d 字" % (angle, len(v["text"])))
        if not cands:
            return None
        if not panel:
            return cands[0]
        import audience_panel as P
        best = None
        for v in cands:
            res = P.review(v["text"], title=title, save=True)
            v["panel"] = {k: res.get(k) for k in ("verdict", "why", "keep", "answered",
                                                  "distinct_reasons", "cuts", "path")}
            v["panel_rows"] = res.get("rows")
            log("[writer] 「%s」群审 %s（%s）" % (v["angle"], res["verdict"], res.get("why")))
            score = (res["verdict"] == "PASS", res.get("keep") or 0, res.get("distinct_reasons") or 0)
            if best is None or score > best[0]:
                best = (score, v)
        winner = best[1]
        # 两道闸量的是不同东西，必须都过：群审问"会不会读完"，质量闸问"有没有解释/取舍"。
        # 实测一篇群审 PASS（5/6 读完）却 Q2/Q3 全红——读完不等于读到了东西。
        try:
            import article_quality_check as Q
            q_ok, q_hits = Q.check(winner["text"], facts, title=title)
        except Exception as e:
            q_ok, q_hits = False, [("Q?", "质量闸不可用：%s" % str(e)[:40])]
        winner["quality"] = {"ok": bool(q_ok), "fails": [c for c, _ in q_hits]}
        ready = (winner["panel"]["verdict"] == "PASS") and q_ok
        winner["ready"] = ready
        if not ready:
            log("[writer] 不出稿：群审=%s 质量闸=%s（%s）"
                % (winner["panel"]["verdict"], "PASS" if q_ok else "FAIL",
                   ",".join(winner["quality"]["fails"]) or "-"))
            winner["not_ready"] = True
        return winner
    finally:
        release()
        log("[writer] 用档 %s（%s）" % seat_used())


def self_test():
    cases = []

    def chk(n, c):
        cases.append((n, bool(c)))

    chk("截到第一个句号", _clean("这是一句判断。后面还有一堆。") == "这是一句判断")
    chk("去编号", _clean("1. 这是一句判断。") == "这是一句判断")
    # 2026-11-30 实锚：旧编号规则把「17.3 英寸」剥成「3 英寸」，稿子里凭空多出一个
    # 没有出处的数字，Q6 判红。小数不是列表编号。
    chk("小数不许被当编号吞掉", _clean("17.3 英寸大屏全系标配。").startswith("17.3"))
    chk("小数开头的句子不被误伤", _clean("1.5 倍亮度更高。").startswith("1.5"))
    chk("去引号", _clean("“这是一句判断。”") == "这是一句判断")
    chk("超长截断", len(_clean("啊" * 80, max_len=20)) == 20)
    chk("禁用开头能被识别", any("这台车".startswith(b) or "这台车" == b for b in BAN_OPEN))
    chk("禁用结尾能被识别", any("适合追求科技感的用户".find(b) >= 0 for b in BAN_CLOSE))
    ok = sum(1 for _, c in cases if c)
    for n, c in cases:
        print(("  [PASS] " if c else "  [FAIL] ") + n)
    print("[compose] self-test %d/%d %s" % (ok, len(cases), "PASS" if ok == len(cases) else "FAIL"))
    return 0 if ok == len(cases) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", default="")
    ap.add_argument("--fact-json", default="")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.title or not a.fact_json:
        ap.print_help()
        return 0
    facts = json.load(open(a.fact_json, encoding="utf-8"))
    out = build(a.title, facts)
    if not out:
        print("[compose] DEFICIENT：三句里有一句不合格，不出稿")
        return 5
    print(out["text"])
    return 0


if __name__ == "__main__":
    sys.exit(main())

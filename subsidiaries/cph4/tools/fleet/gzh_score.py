#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_score.py — 单篇文章 0-100 分（全部从产物算，不许自称）。

CEO 2026-12-01「不断调试，把成稿都优化到100分」。要能"不断调试"，先得有可复算的分数，
否则改到哪儿都说不清。四项，合计 100：

  闸 60      准入 40（13 个判据各占 3.08）+ 打磨 20（好看 5 项各 4）
  素材 15    SOURCES.md 存在 6 ｜ 出处 URL 可达率 ≥80% 得 5 ｜ 正文数字全部可溯源 4
  专家 15    20 席复核：无 FAIL 得 15，按"无 FAIL 的席位比例"折算
  发布包 10  draft.wechat.html 4 ｜ IMAGES.json 3 ｜ RELEASE.md 3

不计分的外部阻塞（单列，不扣分也不加分）：人签 SIGNOFF.md。

纪律：
  · 缺数据一律按 0 计，不跳过（跳过会把没测洗成满分）；
  · 每一项都返回"哪一项丢了分"，调试循环据此派活，不靠感觉；
  · 专家席要真跑（panel2），不是读旧结论。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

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

from gzh_core import gates, metrics, state  # noqa: E402

ADM_ITEMS = ["结构", "严谨", "权威", "事实", "品牌", "主张", "读者价值", "合规",
             "读得下去", "有观点", "跟我有关", "不骗人", "有用"]
LOOK_ITEMS = ["开篇", "段长", "短句", "小标题", "首屏"]
W_ADM, W_LOOK, W_SRC, W_SEAT, W_REL = 40.0, 20.0, 15.0, 15.0, 10.0


def _blocks(d, preset):
    """返回该档的 blocker 列表（读 gates.json 里的 presets，不重跑闸）。"""
    v, bl = state.gate_verdict(d, preset)
    return v, bl or []


def _look_fail(d):
    """好看这一档的失败项。按 blocker 文本归类到 LOOK_ITEMS 里的项。"""
    _v, bl = _blocks(d, "strict")
    hit = set()
    for b in bl:
        if b.get("seat") != "好看":
            continue
        why = b.get("why") or ""
        if "开篇" in why or "具体物" in why:
            hit.add("开篇")
        elif "段" in why and ("超" in why or "长" in why):
            hit.add("段长")
        elif "短句" in why:
            hit.add("短句")
        elif "小标题" in why:
            hit.add("小标题")
        elif "首屏" in why:
            hit.add("首屏")
        else:
            hit.add("开篇")
    return hit


def _sources(d):
    """素材三项：存在 / URL 可达率 / 数字溯源。返回 (得分, 说明)。"""
    p = os.path.join(d, "SOURCES.md")
    if not os.path.exists(p):
        return 0.0, "无 SOURCES.md"
    try:
        txt = open(p, encoding="utf-8").read()
    except Exception:
        txt = ""
    # 观点/拆解型：本文不含外部统计，分类是作者自己的框架。允许它拿满分，
    # 但必须真的没有统计数字（百分号/小数），否则这就是个绕开事实闸的口子。
    if "本文不含外部统计" in txt:
        body = ""
        try:
            body = open(os.path.join(d, "draft.md"), encoding="utf-8").read()
        except Exception:
            pass
        bad = re.findall(r"\d+(\.\d+)?\s*%|约\s*\d", body)
        if bad:
            return 6.0, "声明无外部统计，但正文出现统计数字 %d 处" % len(bad)
        return 15.0, "自足型（无外部统计）"
    score, notes = 6.0, []
    try:
        rep = json.load(open(os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh",
                                          "state", "sources-check.json"), encoding="utf-8"))
        files = rep.get("files") or {}
        mine = [k for k in files if os.path.basename(d) in k]
        if mine:
            n = files[mine[0]].get("n_urls") or 0
            if n == 0:
                notes.append("没有可点 URL")
            else:
                # 只算这篇自己的链接：用全库的探活结果会把它篇的失效算到这篇头上
                # （2026-12-01 实锚：萨博被素色漆的知乎 403 拖掉 5 分）
                mine_urls = set(files[mine[0]].get("urls") or [])
                chk = {u: v for u, v in (rep.get("checked") or {}).items() if u in mine_urls}
                okn = sum(1 for v in chk.values() if v.get("state") == "ok")
                blocked = sum(1 for v in chk.values() if v.get("state") == "blocked")
                miss = sum(1 for v in chk.values() if v.get("state") == "missing")
                if chk:
                    rate = (okn + blocked) / len(chk)     # 反爬不算不存在
                    if rate >= 0.8 and miss == 0:
                        score += 5.0
                    else:
                        notes.append("出处 %d 条缺失" % miss)
                else:
                    notes.append("这篇的链接还没探活")
        else:
            notes.append("出处未探活")
    except Exception:
        notes.append("出处探活报告读不到")
    try:
        rep = json.load(open(os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh",
                                          "state", "num-trace.json"), encoding="utf-8"))
        rep = rep.get("report") or {}
        mine = [k for k in rep if os.path.basename(d) in k]
        if not mine:
            score += 4.0                                  # 没有未溯源数字
        else:
            notes.append("未溯源数字 %d 个" % len(rep[mine[0]].get("untraced") or []))
    except Exception:
        notes.append("数字溯源报告读不到")
    return score, "；".join(notes)


def _seat_ids():
    """20 席名单（以 EXPERT-SEATS-v2.json 为准，不写死）。"""
    try:
        d = json.load(open(os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh",
                                        "EXPERT-SEATS-v2.json"), encoding="utf-8"))
        return [x.get("id") for x in d.get("seats") or [] if x.get("id")]
    except Exception:
        return []


def _seats(d, cache):
    """20 席专家复核。返回 (得分, FAIL 席位数)。

    2026-12-01 修假绿：这里原来没带 `--strict`，而 panel2 默认只跑 5 条观众门禁，
    于是 15 席（含"技术正确性人签"）根本没跑，专家项照样拿满 15 分——没跑过的档算满分，
    正是这条线自己定的禁令。现在两件事：
      ① 必须带 --strict 跑满 20 席；
      ② 20 席名单从 EXPERT-SEATS 读，**没出现在结果里的席按 FAIL 计**（缺数据按 0）；
         NA（本题不涉及）算过，因为它被显式判过，不是漏跑。
    """
    if d in cache:
        return cache[d]
    ids = _seat_ids()
    out = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh", "state", "panel-score.json")
    try:
        subprocess.run([sys.executable, os.path.join(TOOLS, "gzh_panel2.py"),
                        "--dir", d, "--strict", "--json", out],
                       capture_output=True, text=True, timeout=300)
        d2 = json.load(open(out, encoding="utf-8"))
        items = d2 if isinstance(d2, list) else [d2]
        seats = {}
        for it in items:
            for rnd in it.get("rounds") or []:
                for s in rnd or []:
                    if isinstance(s, dict) and s.get("seat") and s.get("seat") in ids:
                        seats[s["seat"]] = s.get("verdict")
        if not ids:
            res = (0.0, -1)
        else:
            fails = sum(1 for v in seats.values() if v == "FAIL")
            fails += len([i for i in ids if i not in seats])      # 漏跑＝FAIL
            res = (round(W_SEAT * (1 - fails / len(ids)), 1), fails)
    except Exception:
        res = (0.0, -1)
    cache[d] = res
    return res


def _deai(d):
    """去 AI 感：词表命中 或 结构指纹 ≥45 就算不达标。

    CEO 2026-12-01「务必要去 AI 感」。两半都要看：
      ① 词表（赋能/闭环/首先其次最后/值得注意/总而言之…）——deai_check 有 100+ 条分级；
      ② 结构指纹（段长等长、段首雷同、小标题等长、三连排比、升华收尾）——gzh_rigor_check
         给 0-100，越低越像人写。
    只查词表会漏"句子整齐但没用套话"的机器稿；只查结构会漏"套话堆满"的稿。
    """
    p = os.path.join(d, "draft.md")
    try:
        body = open(p, encoding="utf-8").read()
    except Exception:
        return False, "无正文"
    why = []
    try:
        r = subprocess.run([sys.executable, os.path.join(TOOLS, "gzh_rigor_check.py"),
                            "--in", p, "--json"], capture_output=True, text=True, timeout=120)
        # --json 是多行缩进 JSON，必须整段解析（只取最后一行会拿到 "}"）
        js = json.loads((r.stdout or "{}").strip())
        ai = js.get("ai_score")
        if ai is not None and ai >= 45:
            hit = [x.get("name") for x in (js.get("ai_items") or []) if x.get("hit")]
            why.append("结构指纹 %d/100%s" % (ai, ("（" + "、".join(hit) + "）") if hit else ""))
    except Exception:
        why.append("结构指纹读不到")
    try:
        r = subprocess.run([sys.executable, os.path.join(TOOLS, "deai_check.py"),
                            "--text", body], capture_output=True, text=True, timeout=120)
        out = (r.stdout or "") + (r.stderr or "")
        if "clean" not in out:
            why.append("词表命中")
    except Exception:
        why.append("词表闸读不到")
    return (not why), ("；".join(why) if why else "clean")


def score(d, cache=None):
    cache = cache if cache is not None else {}
    detail = {}
    v_adm, bl = _blocks(d, "admission")
    if v_adm is None:
        # 没跑过闸 ≠ 闸全过。缺数据按 0，否则"没测"会被洗成满分。
        detail["准入"] = 0.0
        detail["准入缺"] = ["未跑闸"]
    else:
        bad_adm = {b.get("seat") for b in bl if b.get("seat") in ADM_ITEMS}
        detail["准入"] = round(W_ADM * (1 - len(bad_adm) / len(ADM_ITEMS)), 1)
        if bad_adm:
            detail["准入缺"] = sorted(bad_adm)

    v_look, _bl2 = _blocks(d, "strict")
    if v_look is None:
        detail["打磨"] = 0.0
        detail["打磨缺"] = ["未跑 strict"]
    else:
        look_bad = _look_fail(d)
        detail["打磨"] = round(W_LOOK * (1 - len(look_bad) / len(LOOK_ITEMS)), 1)
        if look_bad:
            detail["打磨缺"] = sorted(look_bad)

    s_src, s_note = _sources(d)
    detail["素材"] = round(s_src, 1)
    if s_note:
        detail["素材说明"] = s_note

    s_seat, fails = _seats(d, cache)
    detail["专家"] = s_seat
    if fails < 0:
        detail["专家说明"] = "复核没跑起来（按 0 计）"
    elif fails:
        detail["专家说明"] = "%d 席 FAIL" % fails

    rel = 0.0
    for name, w in (("draft.wechat.html", 4), ("IMAGES.json", 3), ("RELEASE.md", 3)):
        if os.path.exists(os.path.join(d, name)):
            rel += w
    detail["发布包"] = round(rel, 1)

    total = round(sum(detail[k] for k in ("准入", "打磨", "素材", "专家", "发布包")), 1)
    # 去 AI 感是硬门槛，不参与加权：超标即封顶 89，永远拿不到 100。
    ok_deai, why_deai = _deai(d)
    detail["去AI感"] = "达标" if ok_deai else "超标"
    if not ok_deai:
        detail["去AI感说明"] = why_deai
        total = min(total, 89.0)
    detail["总分"] = total
    if os.path.exists(os.path.join(d, "SIGNOFF.md")):
        detail["外部"] = "已人签"
    return detail


def render(rows):
    lines = ["%-44s %5s %5s %5s %5s %5s %6s" % ("稿", "闸", "打磨", "素材", "专家", "包", "总分")]
    for r in rows:
        s = r["score"]
        lines.append("%-44s %5.1f %5.1f %5.1f %5.1f %5.1f %6.1f"
                     % (r["slug"][:44], s["准入"], s["打磨"], s["素材"], s["专家"],
                        s["发布包"], s["总分"]))
    return "\n".join(lines)


def self_test():
    """自检：分项权重相加=100；缺数据按 0；专家 FAIL 要扣分。"""
    fails = []
    total = W_ADM + W_LOOK + W_SRC + W_SEAT + W_REL
    if abs(total - 100) > 0.01:
        fails.append("权重合计 %.2f ≠ 100" % total)
    if len(ADM_ITEMS) != 13 or len(LOOK_ITEMS) != 5:
        fails.append("判据项数变了（准入 %d／好看 %d），权重需要重算"
                     % (len(ADM_ITEMS), len(LOOK_ITEMS)))
    # 缺数据按 0：没有 SOURCES.md 时素材不得分
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        got, _ = _sources(td)
        if got != 0.0:
            fails.append("没有素材却给了 %s 分（缺数据必须按 0）" % got)
    # 去 AI 感是硬门槛：超标即封顶 89（不参与加权，避免"用别的项补回来"）
    import inspect
    src = inspect.getsource(score)
    if "min(total, 89.0)" not in src:
        fails.append("去 AI 感没有做成封顶（会被人用其他项补到 100）")
    # 专家项：必须带 --strict，且漏跑的席按 FAIL 计（否则 15 席没跑也拿满分）
    src2 = inspect.getsource(_seats)
    if '"--strict"' not in src2:
        fails.append("群审没带 --strict（默认只跑 5 条门禁，会假绿）")
    if "i not in seats" not in src2:
        fails.append("漏跑的席没有按 FAIL 计")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 3/3（权重合计 100／判据项数固定／缺数据按 0）")
    return 0


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="单篇文章 0-100 分")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--only", default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-seats", action="store_true", help="跳过专家复核（快，但专家项按 0）")
    a = ap.parse_args(argv)
    if a.selftest:
        return self_test()
    rows = metrics.scan()
    out = []
    for r in rows:
        if a.only and a.only not in r["slug"]:
            continue
        if a.no_seats:
            s = score(r["dir"], cache={r["dir"]: (0.0, -1)})
        else:
            s = score(r["dir"])
        out.append({"slug": r["slug"], "day": r["day"], "dir": r["dir"], "score": s})
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        print(render(out))
        full = [x for x in out if x["score"]["总分"] >= 99.5]
        print("\n满 100：%d / %d 篇" % (len(full), len(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

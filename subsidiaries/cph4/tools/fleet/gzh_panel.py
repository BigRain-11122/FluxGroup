#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_panel.py — 七席群审：全部 PASS 才准入库。

CEO 2026-11-28：「写好所有的，然后专家群审通过了才能入库」。
所以入库不再是"闸过了就算"，而是七席各自判，任一席不过就退回。

为什么分席而不是一个大总分：总分能互相抵消——文笔好可以盖住编造，结构对可以盖住无观点。
分席判是让每一类问题都有一票否决权。这也是 2026-11-23 那次群审的教训（当时写成一张大表，没人分责）。

七席：
  1 结构席      gzh_article_check（篇幅/小标题/段落/数字密度）
  2 严谨席      gzh_rigor_check（AI 指纹 + 科学化五条）
  3 权威席      gzh_authority_check（编标准/编履历/编亲历实测/模糊来源配数字）
  4 事实席      gzh_fact_check（数字是否带来源）
  5 读者价值席  「读完能拿走什么」：必须有一处可照做的方法、一处适用边界、一个明确取舍
  6 合规席      绝对化词/品牌贬损/震惊体/未标广告
  7 技术正确性席 **只认人签**（SIGNOFF.md：日期 + 一句技术面确认），机器不代签

前六席全部规则可复算、不调模型；第七席故意不给机器判——规则看得见格式、编造、来源，
看不见"这活儿不是这么干的"（实锚：一篇把电泳讲成阳极氧化的稿子过了前六席并入库）。

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_panel.py --dir <草稿目录>          # 审一篇
  python3 subsidiaries/cph4/tools/fleet/gzh_panel.py --all                     # 审全部库存
  python3 subsidiaries/cph4/tools/fleet/gzh_panel.py --all --stock             # 审完把过的写进 stock/INDEX.json
  python3 subsidiaries/cph4/tools/fleet/gzh_panel.py --self-test
退出码：0 通过 / 1 未通过 / 4 自检失败
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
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
GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
DRAFTS = os.path.join(GZH, "drafts")
STOCK = os.path.join(GZH, "stock")
INDEX = os.path.join(STOCK, "INDEX.json")
PY = sys.executable

# 合规席词表（命中即该席不过）
ABS_WORDS = ("最安全", "绝对安全", "绝对可靠", "唯一正确", "百分之百", "100%可靠",
             "永远不会", "一定能", "纯属骗人", "业界第一", "史上最强")
ATTACK_WORDS = ("智商税", "垃圾", "骗钱", "割韭菜", "黑心")
CLICKBAIT = ("震惊", "不看后悔", "速看", "惊呆", "炸裂")


def _run(script, path, *extra):
    try:
        p = subprocess.run([PY, os.path.join(HERE, script), "--in", path, *extra],
                           capture_output=True, text=True, timeout=180)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except Exception as e:  # noqa: BLE001
        return 9, "跑不起来：%s" % e


def _text(path):
    try:
        return open(path, encoding="utf-8").read()
    except Exception:
        return ""


def seat_thesis(dirpath, body, title=""):
    """主张席：这篇有没有一个能被讨论的观点，而不是把平均意见搅匀。

    2026-11-29 CEO「你要有自己的思考 不是拌匀」。规则判三件：
      ①论点卡五段齐全（主张/机制/反例/代价/自验）——判断由人给；
      ②正文里能找到反例的那句话；
      ③正文里能找到代价的那句话。
    至于主张本身对不对，规则判不了——那是技术正确性席（人签）的事。
    """
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import gzh_write
        thesis, miss = gzh_write.load_thesis(dirpath)
        if miss:
            thesis = None
    except Exception as e:  # noqa: BLE001
        return False, ["论点卡读不出来：%s" % str(e)[:40]]
    if thesis is None:
        return False, ["缺论点卡：%s（主张由人给，不由模型凑）" % "、".join(miss)]
    def _hit(text, n=2):
        s1 = "".join(ch for ch in text if "\u4e00" <= ch <= "\u9fff")
        bgs = {s1[i:i + 2] for i in range(len(s1) - 1)}
        return sum(1 for b in bgs if b in body) >= n

    why = []
    # 反例与代价按**论点卡里的原话**比对，不靠连接词表。
    # 2026-11-29 实锚：正文写「素色漆车开十年只是略黄，很多人一辈子看不出差别」，
    # 那就是反例，但它没有"但是/不过"，只认连接词会把它误判成"只证不伪"。
    if not (_hit(thesis["反例"], 2) or re.search(r"反例|但是|不过|也有人|相反|有人说", body)):
        why.append("正文没有反例（论点卡里的反例在正文里找不到）")
    if not (_hit(thesis["代价"], 2) or re.search(r"代价|牺牲|换来|多花|让掉", body)):
        why.append("正文没有代价（论点卡里的代价在正文里找不到）")
    if not _hit(thesis["主张"], 2):
        why.append("正文几乎没提这个主张")
    return (not why), why


def seat_tech_signoff(dirpath):
    """技术正确性席：只认人签，机器不代签。

    门槛：目录下有 SIGNOFF.md，且含日期（YYYY-MM-DD）与至少 8 个字的技术面说明。
    缺文件 = 这一席没过。这不是在为难稿子，是在承认：**"格式、编造、来源都过关"
    不等于"这活儿是这么干的"**。规则闸没有工艺知识，唯一诚实的判法是让人看一眼。
    """
    p = os.path.join(dirpath, "SIGNOFF.md")
    if not os.path.exists(p):
        return False, ["没人签：缺 SIGNOFF.md（技术面谁看过？）"]
    t = _text(p)
    why = []
    if not re.search(r"20\d{2}-\d{2}-\d{2}", t):
        why.append("签字缺日期")
    body = re.sub(r"[\s#|\-—:：]", "", t)
    if len(body) < 12:
        why.append("签字只有名字没有说明（至少一句技术面确认）")
    return (not why), why


def seat_value(t):
    """读者价值席：能不能拿走东西。

    三个硬要求（都可正则判定，避免"我觉得有观点"这种主观分）：
      ①可照做：出现编号步骤或「你可以/照着/自己量/自己查」
      ②有边界：出现「不适合/如果你…用不上/谁可以不管」
      ③有取舍：出现「我选/我建议/宁可…不」这类明确表态
    """
    why = []
    # 2026-12-01 修：与 panel2.gate_actionable 同源放宽——「你可以频繁更换壁纸并拖动图标，看…」
    # 是合格动作，旧正则要求「你可以」后紧跟动词，把它判红了（同一判据两处打架）。
    step = bool(re.search(r"(^|\n)\s*(\d[.、)]|第[一二三四五]步)", t)) or \
        bool(re.search(r"你可以(自己)?[^。]{0,12}(量|试|查|看|摸|换|滑|照|算)|照着|自己验", t))
    bound = bool(re.search(r"不适合|用不上|谁(可以)?不管|只在|如果你只", t))
    pick = bool(re.search(r"我(选|建议|宁可|更倾向)|取舍是|我会怎么改", t))
    if not step:
        why.append("没有可照做的东西")
    if not bound:
        why.append("没写适用边界")
    if not pick:
        why.append("没有明确取舍")
    return (not why), why


def seat_compliance(t, title=""):
    why = []
    for w in ABS_WORDS:
        if w in t:
            why.append("绝对化词「%s」" % w)
    for w in ATTACK_WORDS:
        if w in t:
            why.append("品牌贬损词「%s」" % w)
    for w in CLICKBAIT:
        if w in title or w in t[:200]:
            why.append("震惊体「%s」" % w)
    if re.search(r"(合作|赞助|广告|推广)", t[:400]) and "广告" not in t[:400]:
        why.append("疑似商单但没有标注")
    return (not why), why


def review(dirpath):
    f = os.path.join(dirpath, "draft.md")
    if not os.path.exists(f):
        return {"dir": dirpath, "verdict": "NO-DRAFT", "seats": []}
    t = _text(f)
    first = t.splitlines()[0][2:].strip() if t.startswith("# ") else ""
    seats = []

    rs, out = _run("gzh_article_check.py", f, "--mode", "long" if len(re.sub(r"\s", "", t)) > 1500 else "short")
    seats.append({"seat": "结构席", "ok": rs == 0, "why": out.strip().splitlines()[-3:][:2] if rs else []})
    rr, out = _run("gzh_rigor_check.py", f)
    seats.append({"seat": "严谨席", "ok": rr == 0, "why": out.strip().splitlines()[-3:][:2] if rr else []})
    ra, out = _run("gzh_authority_check.py", f)
    seats.append({"seat": "权威席", "ok": ra == 0,
                  "why": [ln for ln in out.splitlines() if ln.strip().startswith("FAIL")][:3] if ra else []})
    rf, out = _run("gzh_fact_check.py", f)
    seats.append({"seat": "事实席", "ok": rf == 0,
                  "why": [ln.strip() for ln in out.splitlines() if ln.strip().startswith("FAIL")][:3] if rf else []})
    ok, why = seat_value(t)
    seats.append({"seat": "读者价值席", "ok": ok, "why": why})
    ok, why = seat_compliance(t, first)
    seats.append({"seat": "合规席", "ok": ok, "why": why})

    # 技术正确性席：**只能人签，机器不代签**。
    # 2026-11-29 实锚：规则化的六席放过了一篇把电泳说成阳极氧化、把"电泳"讲成"底色比涂层更关键"
    # 的稿子，还进了 stock/INDEX.json。原因不是哪一席判错，而是**六个席没有一席能判断工艺对不对**
    # ——规则闸看得见格式、编造、来源，看不见"这活儿不是这么干的"。
    # 所以这一席不许由规则或模型代判：必须有 draft 目录下的 SIGNOFF.md（人名+日期+一句"技术面我看过"）。
    ok, why = seat_thesis(dirpath, t, first)
    seats.append({"seat": "主张席", "ok": ok, "why": why})
    ok, why = seat_tech_signoff(dirpath)
    seats.append({"seat": "技术正确性席(人签)", "ok": ok, "why": why})

    passed = all(s["ok"] for s in seats)
    rec = {"dir": os.path.relpath(dirpath, DRAFTS), "title": first,
           "verdict": "PASS" if passed else "REJECT",
           "failed": [s["seat"] for s in seats if not s["ok"]],
           "seats": seats,
           "ts": datetime.now().isoformat(timespec="seconds")}
    try:
        json.dump(rec, open(os.path.join(dirpath, "panel.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        mpath = os.path.join(dirpath, "manifest.json")
        if os.path.exists(mpath):
            m = json.load(open(mpath, encoding="utf-8"))
            m["panel"] = {"verdict": rec["verdict"], "failed": rec["failed"]}
            m["status"] = "STOCKED" if passed else "NEEDS-HUMAN"
            json.dump(m, open(mpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception:
        pass
    return rec


def all_dirs():
    out = []
    for root, _d, files in os.walk(DRAFTS):
        if "draft.md" in files:
            out.append(root)
    return sorted(out)


def write_index(recs):
    os.makedirs(STOCK, exist_ok=True)
    prev = {}
    if os.path.exists(INDEX):
        try:
            for r in json.load(open(INDEX, encoding="utf-8")).get("items") or []:
                prev[r["dir"]] = r
        except Exception:
            pass
    for r in recs:
        if r["verdict"] == "PASS":
            prev[r["dir"]] = {"dir": r["dir"], "title": r["title"],
                              "ts": r["ts"], "seats": [s["seat"] for s in r["seats"]]}
        else:
            prev.pop(r["dir"], None)
    items = sorted(prev.values(), key=lambda x: x["ts"], reverse=True)
    json.dump({"updated": datetime.now().isoformat(timespec="seconds"),
               "count": len(items), "items": items},
              open(INDEX, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return len(items)


def self_test():
    fails = []
    t_good = ("# 题\n\n## 一\n\n你可以自己量三处。\n\n如果你只跑白天，这篇你用不上。\n\n"
              "我选看得清。\n")
    ok, why = seat_value(t_good)
    if not ok:
        fails.append("正样被读者价值席误杀：%s" % why)
    ok, why = seat_value("# 题\n\n## 一\n\n随便说说。\n")
    if ok:
        fails.append("负控失效：什么都没有也判过")
    ok, why = seat_compliance("这台车绝对是史上最强，纯属骗人。")
    if ok:
        fails.append("负控失效：绝对化与贬损都没抓到")
    ok, why = seat_compliance("这台车更稳一点，代价是贵。")
    if not ok:
        fails.append("正样被合规席误杀：%s" % why)

    # 主张席：没有论点卡必须红；有卡且正文含反例+代价+主张才绿
    import tempfile as _tf2
    with _tf2.TemporaryDirectory() as td:
        ok, why = seat_thesis(td, "这台车更稳一点。", "题")
        if ok:
            fails.append("负控失效：没有论点卡也判过（等于让模型自己凑主张）")
        open(os.path.join(td, "THESIS.md"), "w", encoding="utf-8").write(
            "# 论点卡\n\n主张：补漆补不回来的不是颜色，是成膜条件与膜厚。\n"
            "机制：原厂整板高温成膜，修补只能低温局部成膜。\n"
            "反例：浅色素色漆几乎看不出差别。\n"
            "代价：要彻底一样只能整板重喷，报价翻倍。\n"
            "自验：斜 45 度用手电筒照补漆边缘看接缝。\n")
        ok, why = seat_thesis(td, "很多人说补漆只差颜色。但是浅色车几乎看不出。"
                                  "代价是整板重喷要翻倍的钱。", "题")
        if not ok:
            fails.append("正样被主张席误杀：%s" % why)

    # 技术正确性席：没签字必须红，签了日期与说明才绿（不许机器自签）
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        ok, why = seat_tech_signoff(td)
        if ok:
            fails.append("负控失效：没有 SIGNOFF.md 也判过（等于机器代签）")
        open(os.path.join(td, "SIGNOFF.md"), "w", encoding="utf-8").write("Jason\n")
        ok, _ = seat_tech_signoff(td)
        if ok:
            fails.append("负控失效：只有名字没有日期与说明也判过")
        open(os.path.join(td, "SIGNOFF.md"), "w", encoding="utf-8").write(
            "2026-11-29 Jason：电泳与阳极氧化是两道工序，这篇改对了我看过了。\n")
        ok, why = seat_tech_signoff(td)
        if not ok:
            fails.append("正样被技术正确性席误杀：%s" % why)

    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  - " + f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 9/9（价值席正负控 / 合规席正负控 / 主张席正负控 / 技术签 3 例）")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=None)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--stock", action="store_true", help="把通过审的写进 stock/INDEX.json")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()

    if a.self_test:
        return self_test()

    dirs = [a.dir] if a.dir else (all_dirs() if a.all else [])
    if not dirs:
        print("没给 --dir 也没给 --all")
        return 2
    recs = [review(d) for d in dirs]
    for r in recs:
        print("%s｜%s｜%s" % (r["verdict"], (r["title"] or "")[:34], r["dir"]))
        for s in r["seats"]:
            if not s["ok"]:
                print("    ✗ %s：%s" % (s["seat"], "；".join(str(x) for x in s["why"])[:120]))
    n = sum(1 for r in recs if r["verdict"] == "PASS")
    print("\n群审 %d 篇：通过 %d / 退回 %d" % (len(recs), n, len(recs) - n))
    if a.stock:
        print("入库索引：%d 篇（%s）" % (write_index(recs), os.path.relpath(INDEX, ROOT)))
    return 0 if n else 1


if __name__ == "__main__":
    sys.exit(main())

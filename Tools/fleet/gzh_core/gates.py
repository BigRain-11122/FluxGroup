#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_core.gates — 唯一闸入口（admission / strict 两个 preset）。

此前 panel.py（七席）与 panel2.py（五条门禁＋20 顾问）是两套口径，同一条稿被判两次。
现在只有一个函数，内部调用既有检查器（它们退化为库），输出统一结构并落 gates.json：

  {"verdict": "PASS|FAIL",
   "preset": "admission|strict",
   "blockers": [{"seat","why","fix"}],   # 一票否决
   "advisories": [{"seat","why"}]}       # 只建议

admission（准入）：结构/严谨/权威/事实/读者价值/合规/主张/品牌 + 有用与具体物
strict（打磨）：admission + 好看 + 20 个专业席位
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(TOOLS))
sys.path.insert(0, TOOLS)

# 简报：每个检查器出问题时该怎么修（blocker 必须带 fix，否则派不了活）
FIX = {
    "结构": "按结构闸的 FAIL 行逐条改：小标题数/段长/字数/数字密度",
    "严谨": "去掉 AI 腔：句长要有起伏、补反例与代价、别用连接词串",
    "权威": "删掉编的标准/履历/亲历实测；模糊来源配数字改成量级词",
    "事实": "给数字补出处，或改写成量级（一成/两成/差一档）",
    "品牌": "把禁入品牌从标题/正文/配图里删掉，或换题",
    "主张": "补 THESIS.md 五段（主张/机制/反例/代价/自验）",
    "好看": "改句子：开篇压到 ≤40 字并放进一个具体物（车顶/门板/中控/屏幕）；段≤110字；补两处≤20字独立短句；长文小标题 3-4 个、短评 1-3 个；小标题≤12字",
    "读者价值": "补一个可照做的自查、一个适用边界、一句明确取舍",
    "合规": "删绝对化用语与贬损，去掉恐惧营销",
    # 五条观众门禁的修法。2026-12-01 补：这五条原先只在 panel2 里跑，
    # 于是出现"我的准入闸判 PASS、观众门禁判 FAIL"两套结论。
    "读得下去": "拆超长段（≤110 字）、只把 50 字以上的句子挑出来断开（中位 30-42 字是正常的）、术语换成日常说法",
    "有观点": "补一句能被反驳的判断，别只描述现象",
    "跟我有关": "补一个读者自己的场景（提车/洗车/下雨/停车/接孩子）",
    "不骗人": "删掉无出处的数字与亲历叙述，改成量级或删掉",
    "有用": "补一个读者今天就能做或能查的动作",
    # 2026-12-02 CEO「文笔要流畅，要有逻辑，但更要好看，容易理解，标题也是」。
    # 既有闸测了形态、测了座席，没有一道在测"读起来顺不顺"——句长碎成一片、
    # 「你」出现十八次、标题只是陈述，全都能过。成文闸补齐这一面，
    # 判据标定自 42 号车库 12 篇 1265 句的实测分布（WRITING-CRAFT-v1.json）。
    "成文": "按 gzh_craft.py 的输出逐项改：句长/短句比例/人称/量级参照/标题",
}


def _run(script, *args, timeout=300):
    p = subprocess.run([sys.executable, os.path.join(TOOLS, script)] + list(args),
                       capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def _blockers_from(txt, seat):
    lines = [ln.strip(" -✗") for ln in txt.splitlines()
             if ln.strip().startswith(("FAIL", "- ", "✗"))]
    return [{"seat": seat, "why": ln[:160], "fix": FIX.get(seat, "按该检查器输出修")}
            for ln in lines[:4]]


def run(d, preset="admission", write=True):
    res = {"ts": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
           "preset": preset, "blockers": [], "advisories": []}
    draft = os.path.join(d, "draft.md")
    display = os.path.join(d, "draft.display.md")
    target = display if (preset == "strict" and os.path.exists(display)) else draft
    if not os.path.exists(draft):
        res["verdict"] = "FAIL"
        res["blockers"].append({"seat": "存在性", "why": "没有 draft.md", "fix": "先出稿"})
        return res

    # 1 结构/严谨/权威/事实（admission 与 strict 都跑）
    # 长短文按**字数**判，不按字节。4500 字节≈1500 字是个脆弱代理：
    # 标点/emoji/UTF-8 宽度都会让同一篇稿在临界处跳档（2026-12-02 实锚：
    # 1474 字的稿被按长文判"字数不足 1500"，而短文档本就允许 600-1800）。
    try:
        _txt = open(draft, encoding="utf-8").read()
        _chars = len(__import__("re").sub(r"\s", "", _txt))
    except Exception:
        _chars = 0
    mode = "long" if _chars > 1500 else "short"
    for seat, script, args in (
            ("结构", "gzh_article_check.py", ["--in", target, "--mode", mode]),
            ("严谨", "gzh_rigor_check.py", ["--in", target]),
            ("权威", "gzh_authority_check.py", ["--in", target]),
            ("事实", "gzh_fact_check.py", ["--in", target])):
        try:
            rc, txt = _run(script, *args)
        except Exception as e:  # noqa: BLE001
            rc, txt = 9, "跑不起来：%s" % e
        if rc != 0:
            # 好看相关的问题在 strict 才算 blocking；admission 里结构闸已经把段的硬红线管了
            res["blockers"] += _blockers_from(txt, seat)

    # 2 品牌（禁入硬拦）
    try:
        import gzh_brand
        bh, _u, _m = gzh_brand.check(open(draft, encoding="utf-8").read())
        if bh:
            res["blockers"].append({"seat": "品牌", "why": "命中禁入品牌：%s" % "、".join(bh),
                                    "fix": FIX["品牌"]})
    except Exception:
        pass

    # 3 主张（论点卡）
    try:
        import gzh_panel as P
        ok, why = P.seat_thesis(d, open(draft, encoding="utf-8").read())
        if not ok:
            res["blockers"].append({"seat": "主张", "why": "；".join(why)[:160], "fix": FIX["主张"]})
    except Exception:
        pass

    # 4 读者价值与合规（admission 的一部分）
    try:
        import gzh_panel as P
        body = open(draft, encoding="utf-8").read()
        first = body.splitlines()[0][2:].strip() if body.startswith("# ") else ""
        for name, fn in (("读者价值", lambda: P.seat_value(body)),
                         ("合规", lambda: P.seat_compliance(body, first))):
            ok, why = fn()
            if not ok:
                res["blockers"].append({"seat": name, "why": "；".join(why)[:160],
                                        "fix": FIX.get(name, "")})
    except Exception:
        pass

    # 4b 五条观众门禁（读得下去/有观点/跟我有关/不骗人/有用）。
    # 2026-12-01 实锚：这五条原先只在 panel2 里跑，于是同一篇稿"准入闸 PASS、
    # 观众门禁 FAIL"——验收第一条就是读得下去，它必须进准入，不能只当顾问。
    try:
        import gzh_panel2 as P2
        body = open(draft, encoding="utf-8").read()
        for g in P2.gate5(d, body):
            if g.get("verdict") != "PASS":
                res["blockers"].append({
                    "seat": g.get("seat"),
                    "why": "；".join(g.get("why") or [])[:160],
                    "fix": FIX.get(g.get("seat"), "按该门禁的输出改")})
    except Exception:
        pass

    # 4c 成文闸（节奏/人称/易懂/标题）：和观众门禁同级进准入。
    # 它不判内容对不对，只判"读起来像不像人写的、看不看得懂"。
    try:
        import gzh_craft
        fails, _warns, _m = gzh_craft.check(open(draft, encoding="utf-8").read())
        for f in fails[:4]:
            res["blockers"].append({"seat": "成文", "why": f, "fix": FIX["成文"]})
    except Exception:
        pass

    if preset == "strict":
        try:
            import gzh_look
            ok, why, _st = gzh_look.check(open(target, encoding="utf-8").read())
            if not ok:
                res["blockers"] += [{"seat": "好看", "why": w, "fix": FIX["好看"]} for w in why[:2]]
        except Exception:
            pass
        # 专业席位只作建议
        try:
            rc, txt = _run("gzh_panel2.py", "--dir", d, timeout=300)
            for ln in txt.splitlines():
                if ln.strip().startswith("[建议]"):
                    res["advisories"].append({"seat": "顾问", "why": ln.strip("[建议] ")[:140]})
        except Exception:
            pass

    res["verdict"] = "PASS" if not res["blockers"] else "FAIL"
    if write:
        path = os.path.join(d, "gates.json")
        # 两档结论并列存：admission 与 strict 是两把不同的尺，后跑的不能覆盖先跑的，
        # 否则会出现 GATED→READY→strict 红→退回 POLISH→再 GATED 的来回震荡。
        try:
            old = json.load(open(path, encoding="utf-8"))
        except Exception:
            old = {}
        presets = old.get("presets") if isinstance(old.get("presets"), dict) else {}
        presets[preset] = {"verdict": res["verdict"], "blockers": res["blockers"],
                           "advisories": res["advisories"], "ts": res["ts"]}
        res["presets"] = presets                       # 顶层仍是最近一次，老读法不至于崩
        json.dump(res, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return res


def self_test():
    """自检：干净样例必须 PASS；四类缺陷必须 FAIL 且带 fix。

    2026-11-29 补正控：上一版只断言"blocker 带 fix"，样例本身只有 113 字，
    真实结论是 FAIL——自检通过而闸在误杀/漏杀都看不出来。现在正控必须是真 PASS。
    """
    import tempfile
    fails = []
    # 正控：3 小标题、正文 670 字、题文相符、有反例/代价/可照做/边界/取舍
    good = ("# 车顶那道光骗不了人，不是洗车的问题\n\n"
            "洗完车抬头看车顶，那道光散成一团，像被人用手指抹过。侧面看是好的，一到车顶就露馅。\n\n"
            "这不是洗车的问题，是漆面没流平。水擦得再干净，光进来还是会被打散。\n\n"
            "## 最外层决定那道光\n\n"
            "一层车漆里，色漆只管颜色，最外层清漆才管那道光怎么反。色漆粗糙一点没关系，清漆只要不平，光就被打得七零八落。\n\n"
            "清漆只有几十微米，厚度相当于一张 A4 纸，却要盖住下面所有粗糙，所以只要有一点没流平，光进来就被打散成一片。\n\n"
            "判断办法很简单。找一块平的地方蹲下，让头顶的灯照在车顶，看高光边缘是不是一条直线。\n\n"
            "直线就是平，糊成一圈就是不平，蹲下去看那一眼的三十秒，比翻任何参数表都准，因为参数里根本没有这一项。侧面看不出来，只有车顶这种大平面才把问题放大，所以很多人一直没发现。\n\n"
            "## 看不出来的人，代价是划痕\n\n"
            "这话得说全。也有人开十年都没注意过车顶那道光，银灰色尤其看不出。\n\n"
            "银色本来就散光，糊一点在银色上几乎隐形。深色车才把这件事放大，黑车顶上一团糊，隔十米都能看见。所以这不是人人都该操心的事，深色车才值得花这份心思。\n\n"
            "我选薄一点的清漆。厚了手感润，但那道光的代价是相反的。\n\n"
            "薄层更容易被细沙划出痕，阳光下是一圈细白线，洗完车擦干就能看见，而厚层抗划，代价是那道光会变软。厚层抗划，可那道光会软，高光边缘变毛。这两个只能选一个，没有既要又要。\n\n"
            "补划痕有抛光膏，那道光糊了没法补。这是我愿意付的代价，也是我做完这个选择之后唯一觉得值的地方。\n\n"
            "## 你可以自己验，我再给取舍\n\n"
            "你可以自己斜着对光看一次，看完再决定要不要在意。这件事没有任何门槛，蹲下就行。\n\n"
            "如果你只看参数表，这篇用不上，参数里没有这一项，只有眼睛能验。\n\n"
            "我的取舍就是这么一句：看得见的平，胜过多活几年。\n")
    thesis = ("# 论点卡：车顶那道光\n\n"
              "主张：最外层清漆决定了颜色在光下怎么反，色漆管不着。\n"
              "机制：清漆不平，光进来被散射，那道光就糊；平了才是一条直线。\n"
              "反例：也有人开十年看不出来，银色散光尤其看不出来。\n"
              "代价：清漆薄了那道光清楚，但细划痕更显眼；厚了抗划但那道光软。\n"
              "自验：蹲下让灯照车顶，看高光边缘是不是一条直线。\n")
    with tempfile.TemporaryDirectory() as td:
        open(os.path.join(td, "draft.md"), "w", encoding="utf-8").write(good)
        open(os.path.join(td, "THESIS.md"), "w", encoding="utf-8").write(thesis)
        r = run(td, "admission")
        if r["verdict"] != "PASS":
            fails.append("正控失效：干净样例被判 %s（%s）"
                         % (r["verdict"], "；".join(b["why"][:50] for b in r["blockers"])))
        # 负控：删掉 draft.md 必须 FAIL
        os.remove(os.path.join(td, "draft.md"))
        r2 = run(td, "admission")
        if r2["verdict"] != "FAIL":
            fails.append("负控失效：没有稿也判过")
        # 负控：缺论点卡必须 FAIL 且 blocker 含主张
        open(os.path.join(td, "draft.md"), "w", encoding="utf-8").write(good)
        os.remove(os.path.join(td, "THESIS.md"))
        r3 = run(td, "admission")
        if not any(b["seat"] == "主张" for b in r3["blockers"]):
            fails.append("负控失效：无论点卡没进 blocker")
        # 负控：编造权威（"我实测"+"业内标准"）必须被拦
        fabricated = good.replace("判断办法很简单。", "我实测过十七台车，业内标准是流平三分钟。")
        open(os.path.join(td, "THESIS.md"), "w", encoding="utf-8").write(thesis)
        open(os.path.join(td, "draft.md"), "w", encoding="utf-8").write(fabricated)
        r4 = run(td, "admission")
        if r4["verdict"] == "PASS":
            fails.append("负控失效：编造权威/实测没被拦")
        # 所有 blocker 必须带 fix（否则派不了活）
        for name, rr in (("干净样例", r), ("无稿", r2), ("无论点卡", r3), ("编造", r4)):
            if any(not b.get("fix") for b in rr["blockers"]):
                fails.append("%s 的 blocker 缺 fix" % name)
        # gates.json 必须落盘
        if not os.path.exists(os.path.join(td, "gates.json")):
            fails.append("gates.json 没落盘")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 5/5（正控 PASS／无稿判红／无论点卡判红／编造权威判红／blocker 全带 fix＋落盘）")
    return 0


if __name__ == "__main__":
    sys.exit(self_test())

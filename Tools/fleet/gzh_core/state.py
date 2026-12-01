#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_core.state — 每篇稿的唯一状态机。

为什么要有它（2026-11-29 重构）：
  此前"这篇稿到哪一步了"散在 manifest.json / panel.json / gates.txt / 目录里有没有文件，
  四套驱动各按自己的理解判断，于是出现"27 篇在库里却判今天没初稿"。
  现在只有一个真相：目录里的 state.json。

阶段与产物契约：
  IDEA      （题目在册，未写）              产物：—
  THESIS    论点卡五段齐                    产物：THESIS.md
  DRAFT     正文 ≥400 字                    产物：draft.md
  POLISH    重排版存在                      产物：draft.display.md
  GATED     闸 verdict=PASS                 产物：gates.json
  READY     html + IMAGES + RELEASE 齐      产物：draft.wechat.html / IMAGES.json / RELEASE.md
  SIGNED    人签                            产物：SIGNOFF.md
  QUARANTINED 人工隔离                      产物：QUARANTINE.md
"""
from __future__ import annotations

import json
import os
import re
import sys

STAGES = ["IDEA", "THESIS", "DRAFT", "POLISH", "GATED", "READY", "SIGNED", "QUARANTINED"]
LABELS = ("主张", "机制", "反例", "代价", "自验")


def state_path(d):
    return os.path.join(d, "state.json")


def load(d, default_stage="IDEA"):
    p = state_path(d)
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return {"stage": default_stage, "history": [], "title": ""}


def save(d, st):
    p = state_path(d)
    tmp = p + ".tmp"
    json.dump(st, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, p)
    return st


def thesis_ok(d):
    p = os.path.join(d, "THESIS.md")
    if not os.path.exists(p):
        return False, ["缺 THESIS.md"]
    t = open(p, encoding="utf-8").read()
    miss = [lab for lab in LABELS
            if not re.search(r"(?m)^\s*[#*>\-\s]*%s[^\n：:]{0,40}[：:]\s*\S" % lab, t)]
    return (not miss), ["论点卡缺：%s" % "、".join(miss)] if miss else []


def artifacts(d):
    return {
        "thesis": os.path.exists(os.path.join(d, "THESIS.md")),
        "draft": os.path.exists(os.path.join(d, "draft.md")),
        "display": os.path.exists(os.path.join(d, "draft.display.md")),
        "gates": os.path.exists(os.path.join(d, "gates.json")),
        "html": os.path.exists(os.path.join(d, "draft.wechat.html")),
        "images": os.path.exists(os.path.join(d, "IMAGES.json")),
        "release": os.path.exists(os.path.join(d, "RELEASE.md")),
        "signoff": os.path.exists(os.path.join(d, "SIGNOFF.md")),
    }


def infer_stage(d):
    """按产物回推真实阶段（不信任 state.json 的自述）。"""
    a = artifacts(d)
    if os.path.exists(os.path.join(d, "QUARANTINE.md")):
        return "QUARANTINED", ["有 QUARANTINE.md"]
    if a["signoff"]:
        return "SIGNED", ["有 SIGNOFF.md"]
    if a["html"] and a["images"] and a["release"]:
        # 产物齐只是外形；可发必须两档都过（admission 准入 + strict 打磨）
        ok_strict, why = _gate(d, need_preset="strict")
        if ok_strict:
            return "READY", ["html+images+release+两档闸过"]
        ok_adm, _ = _gate(d)
        if ok_adm:
            return "GATED", ["产物齐但%s" % why]
        return "POLISH", ["产物齐但%s" % why]
    if a["gates"]:
        ok, _why = _gate(d)
        if ok:
            return "GATED", ["准入闸过"]
        return "POLISH", ["准入闸未过"]
    if a["display"]:
        return "POLISH", ["有重排版"]
    if a["draft"]:
        size = os.path.getsize(os.path.join(d, "draft.md"))
        if size >= 1200:
            return "DRAFT", ["draft.md %d 字节" % size]
        return "THESIS", ["draft.md 过短 %d 字节" % size]
    ok, _ = thesis_ok(d)
    if ok:
        return "THESIS", ["论点卡齐"]
    return "IDEA", ["无论点卡"]


def refresh(d, why="自动按产物回推"):
    """把 state.json 校准到真实阶段；发生回退时记原因（回退必须留痕）。"""
    st = load(d)
    real, ev = infer_stage(d)
    old = st.get("stage") or "IDEA"
    if real != old:
        if STAGES.index(real) < STAGES.index(old) if old in STAGES and real in STAGES else False:
            why = "产物缺失，阶段回退：%s → %s（%s）" % (old, real, "；".join(ev))
        st["history"] = (st.get("history") or [])[-20:] + [
            {"ts": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
             "from": old, "to": real, "why": why}]
        st["stage"] = real
    st.setdefault("title", _title(d))
    st["artifacts"] = artifacts(d)
    return save(d, st)


def _title(d):
    try:
        t = open(os.path.join(d, "draft.md"), encoding="utf-8").read()
        return t.splitlines()[0].lstrip("# ").strip() if t.startswith("# ") else ""
    except Exception:
        return os.path.basename(d)


def gate_verdict(d, preset):
    """读某一档 preset 的结论。返回 (verdict|None, blockers)。

    gates.json 两档并列存（presets），所以读 strict 不会被后跑的 admission 覆盖。
    老文件只有顶层 verdict/preset，此时按 preset 字段判断是不是同一档。
    """
    try:
        g = json.load(open(os.path.join(d, "gates.json"), encoding="utf-8"))
    except Exception:
        return None, []
    # 结论必须新鲜：闸结论比正文/论点卡/素材还旧，就当没跑过。
    # 2026-12-01 实锚：打磨把准入修绿后，gates.json 里还留着打磨前的 strict 红，
    # runner 因此一直派 EDIT、走不到 READY——旧结论比没有结论更坏。
    try:
        gj = os.path.getmtime(os.path.join(d, "gates.json"))
        for name in ("draft.md", "draft.display.md", "THESIS.md", "SOURCES.md"):
            fp = os.path.join(d, name)
            if os.path.exists(fp) and os.path.getmtime(fp) > gj + 0.5:
                return None, []
    except Exception:
        pass
    presets = g.get("presets")

    def _fresh(ts):
        """这一档的结论写于 ts；正文/论点卡/素材若比它新，结论就作废。"""
        import datetime as _dt
        if not ts:
            return True          # 老文件没写 ts：判不了新鲜度，按原样认（兼容旧结论）
        try:
            t = _dt.datetime.fromisoformat(ts).timestamp()
        except Exception:
            return True
        for name in ("draft.md", "draft.display.md", "THESIS.md", "SOURCES.md"):
            fp = os.path.join(d, name)
            if os.path.exists(fp) and os.path.getmtime(fp) > t + 1.0:
                return False
        return True

    if isinstance(presets, dict) and preset in presets:
        e = presets[preset] or {}
        if not _fresh(e.get("ts")):
            return None, []
        return e.get("verdict"), e.get("blockers") or []
    if g.get("preset") == preset:
        return g.get("verdict"), g.get("blockers") or []
    return None, []


def _gate(d, need_preset=None):
    """读 gates.json。need_preset=strict 时，只有最严那档的 PASS 才算数。

    2026-11-29 补洞：此前 READY 只认 verdict=PASS，不问 preset，
    于是"只过了准入"的稿也能被状态机判成可发——把最松的闸当成了发布判据。
    """
    if not os.path.exists(os.path.join(d, "gates.json")):
        return False, "缺 gates.json"
    preset = need_preset or "admission"
    verdict, blockers = gate_verdict(d, preset)
    if verdict is None:
        return False, "缺 %s 档结论" % preset
    if verdict != "PASS":
        return False, "%s 闸未过：%s" % (preset, blockers[:2])
    return True, ""


def can(d, target):
    """能不能进目标阶段（前置条件检查）。返回 (ok, 缺什么)。"""
    if target not in STAGES:
        return False, ["未知阶段 %s" % target]
    a = artifacts(d)
    quarantined = os.path.exists(os.path.join(d, "QUARANTINE.md"))
    if target == "QUARANTINED":
        return (quarantined, [] if quarantined else ["缺 QUARANTINE.md（隔离必须写明原因）"])
    if quarantined:
        # 隔离区留证不删；回归产线只能人工删 QUARANTINE.md 后重走
        return False, ["在隔离区，需人工放行（删除 QUARANTINE.md 后重走）"]
    if target == "THESIS":
        return thesis_ok(d)
    if target == "DRAFT":
        if not a["thesis"]:
            return False, ["缺论点卡"]
        if not a["draft"] or os.path.getsize(os.path.join(d, "draft.md")) < 1200:
            return False, ["draft.md 缺失或过短"]
        return True, []
    if target == "POLISH":
        return (a["display"], [] if a["display"] else ["缺 draft.display.md"])
    if target == "GATED":
        ok, why = _gate(d)
        return ok, [] if ok else [why]
    if target == "READY":
        for p in ("admission", "strict"):
            ok, why = _gate(d, need_preset=p)
            if not ok:
                return False, [why]
        miss = [k for k in ("html", "images", "release") if not a[k]]
        return (not miss), ["缺 %s" % "、".join(miss)] if miss else []
    if target == "SIGNED":
        for p in ("admission", "strict"):
            ok, why = _gate(d, need_preset=p)
            if not ok:
                return False, [why]
        return (a["signoff"], [] if a["signoff"] else ["缺 SIGNOFF.md（人签）"])
    return True, []


THESIS_TXT = ("# 论点卡：测试\n\n主张：这条主张能被举证推翻，不是正确废话。\n"
              "机制：中间那一步讲清楚为什么，因果不断链。\n"
              "反例：有一种情况下这条不成立。\n代价：这个取舍牺牲了什么。\n"
              "自验：读者可以自己看一遍。\n")
BODY_TXT = ("# 车顶那道光\n\n" + "洗完车抬头看车顶，高光散成一团。\n\n" * 40)


def self_test():
    """自检：八阶段逐个回推必须对上；回退必须留痕；前置条件必须拦。"""
    import tempfile
    fails = []

    def chk(td, want, tag):
        real, ev = infer_stage(td)
        if real != want:
            fails.append("%s：期望 %s 实得 %s（%s）" % (tag, want, real, "；".join(ev)))

    def put(td, name, txt):
        open(os.path.join(td, name), "w", encoding="utf-8").write(txt)

    with tempfile.TemporaryDirectory() as td:
        chk(td, "IDEA", "空目录")
        put(td, "THESIS.md", THESIS_TXT)
        chk(td, "THESIS", "论点卡齐")

    with tempfile.TemporaryDirectory() as td:
        put(td, "THESIS.md", "# 论点卡\n\n主张：只有一段，其余缺。\n")
        chk(td, "IDEA", "论点卡缺段")
        ok, why = thesis_ok(td)
        if ok or not any("机制" in w for w in why):
            fails.append("论点卡缺段没报出缺哪段：%s" % why)

    with tempfile.TemporaryDirectory() as td:
        put(td, "THESIS.md", THESIS_TXT)
        put(td, "draft.md", "短")
        chk(td, "THESIS", "稿过短不晋级")
        put(td, "draft.md", BODY_TXT)
        if len(BODY_TXT.encode()) < 1200:
            fails.append("样例稿本身不足 1200 字节，用例失效")
        chk(td, "DRAFT", "正文够长")
        put(td, "draft.display.md", BODY_TXT)
        chk(td, "POLISH", "有重排版")
        put(td, "gates.json", json.dumps({"verdict": "FAIL", "blockers": [{"seat": "结构"}]}))
        chk(td, "POLISH", "闸未过留在 POLISH")
        put(td, "gates.json", json.dumps(
            {"verdict": "PASS", "preset": "admission",
             "presets": {"admission": {"verdict": "PASS", "blockers": []}}}))
        chk(td, "GATED", "准入过")
        put(td, "draft.wechat.html", "<p>x</p>")
        put(td, "IMAGES.json", "[]")
        put(td, "RELEASE.md", "# 发布包\n")
        chk(td, "GATED", "只过准入不许判可发（发布要 strict）")
        ok, why = can(td, "READY")
        if ok:
            fails.append("漏洞回归：admission-PASS 被当成可发")
        # 震荡回归：strict 红、admission 过时，阶段必须停在 GATED 而不是退回 POLISH，
        # 否则 GATED→READY→红→POLISH→GATED 会一直来回跑
        g0 = {"verdict": "FAIL", "preset": "strict",
              "presets": {"admission": {"verdict": "PASS", "blockers": []},
                          "strict": {"verdict": "FAIL",
                                     "blockers": [{"seat": "好看", "why": "开篇太长"}]}}}
        put(td, "gates.json", json.dumps(g0, ensure_ascii=False))
        chk(td, "GATED", "strict 红不许退回 POLISH（会震荡）")
        put(td, "gates.json", json.dumps(
            {"presets": {"admission": {"verdict": "PASS", "blockers": []},
                         "strict": {"verdict": "PASS", "blockers": []}}}, ensure_ascii=False))
        chk(td, "READY", "两档都过且产物齐")
        put(td, "SIGNOFF.md", "# 人签\n")
        chk(td, "SIGNED", "有人签")

        # 回退必须留痕，且原因要写明是产物缺失
        st = refresh(td, "人签撤销")
        os.remove(os.path.join(td, "SIGNOFF.md"))
        st = refresh(td)
        if st["stage"] != "READY":
            fails.append("回退未生效：%s" % st["stage"])
        h = (st.get("history") or [])[-1] if st.get("history") else {}
        if h.get("from") != "SIGNED" or h.get("to") != "READY" or "回退" not in (h.get("why") or ""):
            fails.append("回退未留痕：%s" % h)

        # 前置条件：此时 html+images+release 齐、闸已过、无人签 → READY 应放行
        ok, why = can(td, "READY")
        if not ok:
            fails.append("前置条件误拦：产物齐了却不让进 READY（%s）" % why)
        ok, why = can(td, "SIGNED")
        if ok:
            fails.append("前置条件失效：没人签也放行 SIGNED")
        ok, why = can(td, "UNKNOWN")
        if ok:
            fails.append("未知阶段没被拦")

    with tempfile.TemporaryDirectory() as td:
        put(td, "QUARANTINE.md", "# 隔离\n原因：4B 批次硬错\n")
        put(td, "draft.md", BODY_TXT)
        chk(td, "QUARANTINED", "隔离优先于一切")
        ok, why = can(td, "DRAFT")
        if ok or "隔离区" not in (why[0] if why else ""):
            fails.append("隔离区守卫生效：不该允许回到产线（%s）" % why)
        ok, why = can(td, "QUARANTINED")
        if not ok:
            fails.append("进隔离区被自己拦住：%s" % why)

    # 阶段表自洽：顺序单调，无重名
    if len(set(STAGES)) != len(STAGES):
        fails.append("STAGES 有重名")
    if STAGES.index("QUARANTINED") != len(STAGES) - 1:
        fails.append("QUARANTINED 应在末位（终端态）")

    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 8/8（IDEA/THESIS/DRAFT/POLISH/GATED/READY/SIGNED/QUARANTINED"
          " + 准入≠可发 + 回退留痕 + 前置拦截 + 隔离守卫）")
    return 0


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="稿件状态机")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--refresh", metavar="DIR", help="按产物回推并写回 state.json")
    ap.add_argument("--stage", metavar="DIR", help="只打印当前阶段，不写盘")
    a = ap.parse_args(argv)
    if a.selftest:
        return self_test()
    if a.refresh:
        st = refresh(a.refresh)
        print(json.dumps({"dir": a.refresh, "stage": st["stage"],
                          "artifacts": st["artifacts"]}, ensure_ascii=False))
        return 0
    if a.stage:
        real, ev = infer_stage(a.stage)
        print(json.dumps({"dir": a.stage, "stage": real, "why": ev}, ensure_ascii=False))
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

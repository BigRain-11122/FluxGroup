#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_core.runner — 唯一调度：按 state × 排班回答"现在该干什么"。

为什么要有它（2026-11-29 重构）：
  此前 loop.decide / batch.pool / pipeline.run / queue_write.poll 四套驱动各写了一遍
  "该不该写、该写哪篇"，改一处漏三处；排班又散在三张表里。现在调度只有这一个函数，
  它**不做内容判断**——好不好归闸与人，它只回答两件事：
    ① 这一篇的下一步是什么动作（由阶段唯一决定）
    ② 此刻这个动作允不允许（由排班表的 mode 唯一决定）

动作表（阶段 → 动作，不许跳级）：
  IDEA → THESIS（补论点卡，纯 CPU）      THESIS → WRITE（出稿，吃 GPU）
  DRAFT → POLISH（重排，纯 CPU）          POLISH → GATED（过闸，CPU 为主）
  GATED → READY（渲染/图位/发布包，CPU）   READY/SIGNED → NONE（等人：人签/发布）
  QUARANTINED → NONE（留证，不许自动回产线）

排班口径：只有 mode=heavy 的时段能 WRITE（GPU 独占）；light 时段只放 CPU 动作。
这样写稿与训练永不撞车，白天的九小时也不会空转。
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(TOOLS))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

from gzh_core import metrics, state  # noqa: E402

ACTIONS = {
    "IDEA": "THESIS",
    "THESIS": "WRITE",
    "DRAFT": "POLISH",
    "POLISH": "GATED",
    "GATED": "READY",
    "READY": "NONE",
    "SIGNED": "NONE",
    "QUARANTINED": "NONE",
}
# 重排修不了的问题：编造来源/假履历要靠改内容，不是换行距。
# 2026-11-29 实测：23 篇存量稿上「事实」命中 68 次、「权威」44 次，
# 派给 POLISH 只是把编造排得更好看。
SOURCE_SEATS = {"事实", "权威"}
GPU_ACTIONS = {"WRITE"}          # 吃 GPU 的动作
DAILY_WRITE_CAP = 3              # 写稿日上限（排班表 _guards 同源）
GOV_STATE = os.path.join(ROOT, ".codely-cli", "state", "governor.json")
GOV_FRESH_S = 3600               # 资源判据的新鲜度：超过一小时就当没测过
PLAN = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh", "PLAN-24H-v1.json")


def resource_ok(path=None):
    """此刻资源允不允许上重活。返回 (ok, 依据)。

    读 fleet_governor 落盘的判据，而不是自己再算一遍——判据只能有一个来源。
    文件缺失或超过一小时没更新就当"没测过"：放行并说明，不拿旧结论卡活。
    """
    p = path or GOV_STATE
    try:
        import time
        rec = json.load(open(p, encoding="utf-8"))
        age = time.time() - os.path.getmtime(p)
    except Exception:
        return True, "没有资源判据（当放行）"
    if age > GOV_FRESH_S:
        return True, "资源判据已 %.0f 分钟未更新（当放行）" % (age / 60)
    v = rec.get("verdict")
    if v == "OK":
        return True, "资源 OK"
    return False, "资源判据 %s：%s" % (v, (rec.get("why") or "")[:60])


def plan(path=None):
    try:
        return json.load(open(path or PLAN, encoding="utf-8"))
    except Exception:
        return {"phases": []}


def shift(hour, path=None):
    """按小时取当前时段。取不到排班表时保守返回 light（不许写稿，但 CPU 活照做）。"""
    h = int(hour) % 24
    for p in plan(path).get("phases") or []:
        if p["from"] <= h <= p["to"]:
            return p
    return {"name": "未排班", "mode": "light", "gpu_min": 0}


def next_action(stage, blockers=None, has_gate=True, strict=None, has_sources=True):
    """阶段决定动作，但四处例外都由证据决定，不靠猜：

    TRIAGE  稿子在 DRAFT 却还没有 gates.json——先花一次 CPU 把它验一遍，
            再决定是重排还是补来源。直接派 POLISH 是拿改写成本赌"应该没大问题"。
    FIX     已验过、且红在事实/权威上——重排修不了编造，得改内容。
    EDIT    GATED 但 strict 已经判红——产物齐了还要改字（开篇/短句/标题都是句子的事），
            此时再派 READY 只会把同一个红重复跑一遍。
    RESEARCH 没素材就写——没有可引用的事实，模型只能编数字。2026-12-01 实测：
            4 篇重写里挂掉的 3 篇全是无 SOURCES.md 的稿；而结构闸要每千字 10-40 个
            数字、事实闸又禁无出处数字，两个要求只能靠同一份素材同时满足。
    """
    act = ACTIONS.get(stage, "NONE")
    if act in ("WRITE", "POLISH") and not has_sources:
        return "RESEARCH"
    if act == "POLISH":
        if not has_gate:
            return "TRIAGE"
        seats = {b.get("seat") for b in (blockers or [])}
        if seats & SOURCE_SEATS:
            return "FIX"
    # POLISH 阶段的默认动作是"去过闸"；可它已经验过且红了，再跑一遍闸只是空转。
    # 按红点分流：来源类→补素材/改内容；格式类→重排；其余→交人看一眼。
    if act == "GATED" and has_gate and blockers:
        seats = {b.get("seat") for b in (blockers or [])}
        if seats & SOURCE_SEATS:
            return "RESEARCH" if not has_sources else "FIX"
        return "POLISH"
    if act == "READY" and strict == "FAIL":
        return "EDIT"
    return act


def allowed(action, mode):
    """此刻能不能做这个动作。GPU 动作只在 heavy 时段。"""
    if action == "NONE":
        return False
    if action in GPU_ACTIONS:
        return mode == "heavy"
    return True


def plan_actions(rows, hour, written_today=0, path=None, gov_path=None):
    """把全库稿件排成一张动作清单。返回 {'phase','mode','do':[...],'wait':[...]}"""
    ph = shift(hour, path)
    mode = ph.get("mode") or "light"
    res_ok, res_why = resource_ok(gov_path)
    do, wait = [], []
    for r in rows:
        act = next_action(r["stage"], r.get("blockers"),
                          has_gate=r.get("verdict") is not None, strict=r.get("strict"),
                          has_sources=r.get("sources", True))
        if act == "NONE":
            continue
        why = ""
        ok = allowed(act, mode)
        if ok and act == "WRITE" and written_today >= DAILY_WRITE_CAP:
            ok, why = False, "今日已写 %d 篇，达上限 %d" % (written_today, DAILY_WRITE_CAP)
        if ok and act in GPU_ACTIONS and not res_ok:
            ok, why = False, res_why
        if not ok and not why:
            why = "%s 段不做 %s（需 heavy）" % (ph.get("name"), act)
        item = {"slug": r["slug"], "day": r["day"], "dir": r["dir"],
                "stage": r["stage"], "action": act, "why": why}
        (do if ok else wait).append(item)
    # WRITE 最贵，排序时把它放到最后，避免一上来就把 GPU 占满
    do.sort(key=lambda x: (x["action"] == "WRITE", x["day"], x["slug"]))
    return {"hour": int(hour) % 24, "phase": ph.get("name"), "mode": mode,
            "gpu_min": ph.get("gpu_min", 0), "do": do, "wait": wait}


def self_test():
    """自检：动作表完整、GPU 动作只在 heavy、日上限拦得住、未知阶段不瞎派。"""
    import tempfile
    fails = []

    # ① 每个阶段都必须有明确动作，不许漏（漏了就等于某类稿永远不动）
    for st in state.STAGES:
        if st not in ACTIONS:
            fails.append("阶段 %s 没有对应动作" % st)
    # ② 不许跳级：动作不能越过 stage 定义（THESIS 的下一步只能是 WRITE）
    if next_action("THESIS") != "WRITE":
        fails.append("动作表被改坏：THESIS 该走 WRITE")
    if next_action("DRAFT") != "POLISH":
        fails.append("动作表被改坏：DRAFT 该走 POLISH（不许跳级直接渲染）")
    if next_action("READY") != "NONE":
        fails.append("READY 不该自动往下派（等人签）")
    if next_action("QUARANTINED") != "NONE":
        fails.append("隔离区不该被自动派活")
    if next_action("NOPE") != "NONE":
        fails.append("未知阶段被派了活")
    # ②' 来源类闸红必须改派 FIX，不许当成排版问题
    if next_action("DRAFT", [{"seat": "事实"}]) != "FIX":
        fails.append("事实闸红的稿被派去重排（编造修不好）")
    if next_action("DRAFT", [{"seat": "好看"}]) != "POLISH":
        fails.append("好看闸红的稿没派重排（这类才该改排版）")
    if next_action("DRAFT", [], has_gate=False) != "TRIAGE":
        fails.append("没验过的稿没先派 TRIAGE，等于拿改写成本赌它没大问题")
    # ②'' strict 已红时不许再派 READY（同一个红重复跑，原地打转）
    if next_action("GATED", [], strict="FAIL") != "EDIT":
        fails.append("strict 已红的稿还在派 READY（会原地打转）")
    if next_action("GATED", [], strict="PASS") != "READY":
        fails.append("两档都过的稿没派 READY")
    # ②''' 没素材先补素材，不许直接写（会编数字）
    if next_action("THESIS", has_sources=False) != "RESEARCH":
        fails.append("没素材的稿被直接派去写（只能编数字）")
    if next_action("THESIS", has_sources=True) != "WRITE":
        fails.append("有素材的稿没派写")

    # ③ 排班口径：用临时排班表，验证 heavy/light 的差别真实存在
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "plan.json")
        json.dump({"phases": [{"name": "heavy 段", "from": 0, "to": 5, "mode": "heavy", "gpu_min": 45},
                              {"name": "light 段", "from": 6, "to": 23, "mode": "light", "gpu_min": 0}]},
                  open(p, "w", encoding="utf-8"))
        if shift(3, p)["mode"] != "heavy":
            fails.append("时段取错：3 点应为 heavy")
        if shift(15, p)["mode"] != "light":
            fails.append("时段取错：15 点应为 light")
        rows = [{"slug": "t", "day": "d", "dir": "/x", "stage": "THESIS"},
                {"slug": "d", "day": "d", "dir": "/y", "stage": "DRAFT",
                 "verdict": "FAIL", "blockers": [{"seat": "好看"}]}]
        heavy = plan_actions(rows, 3, path=p)
        light = plan_actions(rows, 15, path=p)
        if not any(x["action"] == "WRITE" for x in heavy["do"]):
            fails.append("heavy 段没放行写稿：%s" % heavy["do"])
        if any(x["action"] == "WRITE" for x in light["do"]):
            fails.append("light 段放行了写稿（会与训练抢 GPU）")
        if not any(x["action"] == "WRITE" for x in light["wait"]):
            fails.append("light 段把写稿直接丢掉了，应进 wait 而不是消失")
        if not any(x["action"] == "POLISH" for x in light["do"]):
            fails.append("light 段连 CPU 活都没派，白天会空转")
        # ④ 日上限
        capped = plan_actions(rows, 3, written_today=DAILY_WRITE_CAP, path=p)
        if any(x["action"] == "WRITE" for x in capped["do"]):
            fails.append("写稿日上限没拦住")
        if not any("上限" in (x["why"] or "") for x in capped["wait"]):
            fails.append("被上限拦住的稿没写原因")
        # ⑤ 缺排班表时保守：不许写稿
        miss = plan_actions(rows, 3, path=os.path.join(td, "none.json"),
                            gov_path=os.path.join(td, "no-gov.json"))
        if any(x["action"] == "WRITE" for x in miss["do"]):
            fails.append("排班表缺失时放行了写稿（应保守）")
        # ⑥ 资源越线时不许上写稿；判据过期当放行（不许拿旧结论卡活）
        bad = os.path.join(td, "gov-bad.json")
        json.dump({"verdict": "UNLOAD", "why": "swap 越线"}, open(bad, "w", encoding="utf-8"))
        blocked = plan_actions(rows, 3, path=p, gov_path=bad)
        if any(x["action"] == "WRITE" for x in blocked["do"]):
            fails.append("资源越线时仍放行写稿（会硬扛 swap）")
        if not any("swap" in (x["why"] or "") for x in blocked["wait"]):
            fails.append("资源卡住时没说原因")
        old = os.path.join(td, "gov-old.json")
        json.dump({"verdict": "UNLOAD", "why": "旧结论"}, open(old, "w", encoding="utf-8"))
        os.utime(old, (0, 0))
        if any(x["action"] == "WRITE" for x in
               plan_actions(rows, 3, path=p, gov_path=old)["wait"]):
            fails.append("过期判据把写稿永久卡死")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 10/10（动作表无漏/不跳级/READY 等人/隔离不派/TRIAGE 先验/"
          "FIX 补来源/EDIT 改句子/heavy 放行写稿且 light 不丢弃/日上限/资源越线拦住且过期不卡死）")
    return 0


def render(p):
    lines = ["# 公众号调度（%02d 点 · %s · %s）" % (p["hour"], p["phase"], p["mode"]), ""]
    lines.append("## 现在能做（%d）" % len(p["do"]))
    for x in p["do"][:12]:
        lines.append("- %-42s %s → %s" % (x["slug"][:42], x["stage"], x["action"]))
    if not p["do"]:
        lines.append("- 无")
    lines.append("")
    lines.append("## 现在不做（%d）" % len(p["wait"]))
    for x in p["wait"][:12]:
        lines.append("- %-42s %s → %s｜%s" % (x["slug"][:42], x["stage"], x["action"], x["why"]))
    if not p["wait"]:
        lines.append("- 无")
    return "\n".join(lines)


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="公众号唯一调度")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--hour", type=int, default=None)
    ap.add_argument("--gzh", default=None)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return self_test()
    hour = __import__("datetime").datetime.now().hour if a.hour is None else a.hour
    p = plan_actions(metrics.scan(a.gzh), hour)
    if a.json:
        print(json.dumps(p, ensure_ascii=False, indent=1))
    else:
        print(render(p))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_core.metrics — 唯一指标源：只读 state.json 与 gates.json。

为什么要有它（2026-11-29 重构）：
  之前的过闸率从日志里 grep，于是"日志里没写 PASS"就等于没过，过闸率永远是 0%；
  又把 27 篇 4B 老稿（没有论点卡、本来就是废稿）混进分母，把 3% 当归因，据此压产量——
  拿错样本来罚对流程。现在指标只从产物读，并且按 cohort 分开算：

    thesis cohort  有 THESIS.md 的稿（新流程，论点卡先立）——过闸率只算这一组
    legacy cohort  没有论点卡的存量稿——单列，只统计阶段，不参与过闸率

口径固定三条：
  ① 每篇稿的阶段由 state.infer_stage 按产物回推，不读任何自述字段；
  ② 过闸率 = thesis cohort 里 gates.json verdict=PASS 的篇数 / 该 cohort 总数；
  ③ blocker 频次直接取 gates.json 的 seat，并带上 fix 文本（能直接派活）。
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

from gzh_core import state  # noqa: E402

DEFAULT_GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")


def gzh_dir(path=None):
    return path or os.environ.get("GZH_DIR") or DEFAULT_GZH


def scan(path=None):
    """列出所有稿件目录及其真实阶段。跳过 _ 开头的批次目录与综合目录。"""
    base = os.path.join(gzh_dir(path), "drafts")
    out = []
    if not os.path.isdir(base):
        return out
    for day in sorted(os.listdir(base)):
        dd = os.path.join(base, day)
        if not os.path.isdir(dd) or day.startswith("_"):
            continue
        for slug in sorted(os.listdir(dd)):
            d = os.path.join(dd, slug)
            if not os.path.isdir(d):
                continue
            if not (os.path.exists(os.path.join(d, "draft.md"))
                    or os.path.exists(os.path.join(d, "THESIS.md"))):
                continue
            stage, ev = state.infer_stage(d)
            gates = _gates(d)
            adm, _b = state.gate_verdict(d, "admission")
            strict, _b2 = state.gate_verdict(d, "strict")
            # blocker 频次要取两档并集：顶层只留最近一次，strict 的红会被 admission 的 0 盖掉
            bl = []
            presets = gates.get("presets")
            if isinstance(presets, dict):
                for e in presets.values():
                    bl.extend((e or {}).get("blockers") or [])
            else:
                bl = gates.get("blockers") or []
            out.append({
                "day": day, "slug": slug, "dir": d, "stage": stage, "why": ev,
                "cohort": "thesis" if os.path.exists(os.path.join(d, "THESIS.md")) else "legacy",
                # verdict 用准入档：它是"能不能往下走"的判据；strict 单独留一栏给发布判据
                "verdict": adm if adm is not None else gates.get("verdict"),
                "adm": adm, "strict": strict, "preset": gates.get("preset"),
                "blockers": bl,
                # 有没有素材（SOURCES.md）。没素材等于没有可引用的事实，
                # 重写只会编数字——2026-12-01 实测：4 篇重写里挂掉的 3 篇全是无素材稿。
                "sources": os.path.exists(os.path.join(d, "SOURCES.md")),
            })
    return out


def _gates(d):
    try:
        return json.load(open(os.path.join(d, "gates.json"), encoding="utf-8"))
    except Exception:
        return {}


def summary(path=None):
    rows = scan(path)
    stages = {}
    for r in rows:
        stages[r["stage"]] = stages.get(r["stage"], 0) + 1
    thesis = [r for r in rows if r["cohort"] == "thesis"]
    legacy = [r for r in rows if r["cohort"] == "legacy"]
    gated = [r for r in thesis if r["adm"] == "PASS"]
    releasable = [r for r in thesis if r["adm"] == "PASS" and r["strict"] == "PASS"]
    freq = {}
    for r in rows:
        for b in r["blockers"]:
            seat = b.get("seat") or "?"
            e = freq.setdefault(seat, {"n": 0, "fix": b.get("fix") or "", "why": b.get("why") or ""})
            e["n"] += 1
    top = sorted(({"seat": k, **v} for k, v in freq.items()), key=lambda x: -x["n"])
    return {
        "ts": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "total": len(rows),
        "stages": stages,
        "cohort": {"thesis": len(thesis), "legacy": len(legacy)},
        "gated": len(gated),
        "releasable": len(releasable),
        # 没有任何 thesis 稿时给 None，不给 0%——0/0 不是"全不过"，是"还没有样本"
        "gate_rate": round(len(gated) / len(thesis), 3) if thesis else None,
        "release_rate": round(len(releasable) / len(thesis), 3) if thesis else None,
        "blockers_top": top[:8],
        "rows": rows,
    }


def render(s):
    lines = ["# 公众号指标（%s）" % s["ts"], ""]
    if s["gate_rate"] is None:
        lines.append("过闸率：无样本（还没有论点卡 cohort）")
    else:
        lines.append("准入过闸率：%.0f%%（%d/%d）｜可发布率：%.0f%%（%d/%d）"
                     % (s["gate_rate"] * 100, s["gated"], s["cohort"]["thesis"],
                        s["release_rate"] * 100, s["releasable"], s["cohort"]["thesis"]))
    lines.append("总稿 %d 篇（thesis %d / legacy %d）"
                 % (s["total"], s["cohort"]["thesis"], s["cohort"]["legacy"]))
    lines.append("")
    lines.append("## 阶段分布")
    for st in state.STAGES:
        if s["stages"].get(st):
            lines.append("- %-11s %d" % (st, s["stages"][st]))
    lines.append("")
    lines.append("## blocker 频次（带修法）")
    if not s["blockers_top"]:
        lines.append("- 无")
    for b in s["blockers_top"]:
        lines.append("- %-6s %3d｜%s" % (b["seat"], b["n"], b["fix"][:60]))
    return "\n".join(lines)


def self_test():
    """自检：cohort 分开算、0/0 不给 0%、指标只认产物。"""
    import tempfile
    fails = []
    with tempfile.TemporaryDirectory() as base:
        gzh = os.path.join(base, "gzh")
        day = os.path.join(gzh, "drafts", "2026-01-01")
        os.makedirs(day)

        def mk(slug, thesis=False, draft=True, gates=None):
            d = os.path.join(day, slug)
            os.makedirs(d)
            if draft:
                open(os.path.join(d, "draft.md"), "w", encoding="utf-8").write(
                    "# 题\n\n" + "正文一句话。\n\n" * 80)
            if thesis:
                open(os.path.join(d, "THESIS.md"), "w", encoding="utf-8").write(state.THESIS_TXT)
            if gates:
                json.dump(gates, open(os.path.join(d, "gates.json"), "w", encoding="utf-8"),
                          ensure_ascii=False)

        mk("a-thesis-pass", thesis=True,
           gates={"verdict": "PASS", "preset": "admission", "blockers": []})
        mk("b-thesis-fail", thesis=True,
           gates={"verdict": "FAIL", "preset": "admission",
                  "blockers": [{"seat": "事实", "why": "x", "fix": "补出处"}]})
        mk("c-legacy", thesis=False, gates={"verdict": "PASS", "preset": "admission", "blockers": []})
        # _ 开头的批次目录必须被跳过
        os.makedirs(os.path.join(gzh, "drafts", "_quarantine-x", "d"))
        open(os.path.join(gzh, "drafts", "_quarantine-x", "d", "draft.md"), "w").write("x")

        s = summary(gzh)
        if s["total"] != 3:
            fails.append("目录扫描错：应为 3 篇，实得 %d" % s["total"])
        if s["cohort"] != {"thesis": 2, "legacy": 1}:
            fails.append("cohort 分组错：%s" % s["cohort"])
        # legacy 那篇 gates=PASS 不能算进过闸率
        if s["gated"] != 1 or s["gate_rate"] != 0.5:
            fails.append("过闸率口径错：gated=%s rate=%s（legacy 的 PASS 不许计入）"
                         % (s["gated"], s["gate_rate"]))
        if not s["blockers_top"] or s["blockers_top"][0]["seat"] != "事实":
            fails.append("blocker 频次没取到：%s" % s["blockers_top"])
        if not s["blockers_top"][0]["fix"]:
            fails.append("blocker 没带 fix，派不了活")
        # 只跑过准入不算可发
        if s["releasable"] != 0:
            fails.append("只过 admission 被算成可发：releasable=%d" % s["releasable"])
        if "b-thesis-fail" not in [r["slug"] for r in s["rows"]]:
            fails.append("rows 里看不到失败篇")

        # 0/0 必须是 None 而不是 0.0
        empty = os.path.join(base, "empty")
        os.makedirs(os.path.join(empty, "drafts"))
        s2 = summary(empty)
        if s2["gate_rate"] is not None:
            fails.append("0/0 被算成 %s，会被误读成'全不过'" % s2["gate_rate"])
        if "无样本" not in render(s2):
            fails.append("空库渲染没说'无样本'")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 6/6（扫目录/分 cohort/legacy 不计入/blocker 带 fix/0÷0 不给 0%/空库渲染）")
    return 0


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="公众号唯一指标源")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--gzh", default=None)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return self_test()
    s = summary(a.gzh)
    if a.json:
        print(json.dumps({k: v for k, v in s.items() if k != "rows"}, ensure_ascii=False, indent=1))
    else:
        print(render(s))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

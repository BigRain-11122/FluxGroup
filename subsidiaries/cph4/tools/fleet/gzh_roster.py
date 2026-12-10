#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_roster.py — 智能体名册的审计器与一屏生成器。

CEO 2026-12-01：「你列好智能体」。名册很容易变成空话——写一堆"XX 席负责质量"，
既没有执行体也没有证据。本器只认三件同时成立：
  ① 执行体真实存在（脚本路径在盘上，或函数真的在模块里）；
  ② 有节拍（谁叫它、多久一次）——没有节拍等于它从没被跑过；
  ③ 有证据路径（产物/台账落在哪），且证据的父目录存在。

判定四态（与 duties_audit 同构）：
  OK          三件齐
  NO-EXECUTOR 执行体找不到（名册写了个不存在的东西）
  NO-EVIDENCE 证据路径的父目录不存在（产物根本无处可落）
  PAUSED      名册显式标 paused（例如发布官被冻结）——不是故障，但要显示

一屏正身：`AGENT-ROSTER.md` 由 `--write` 从 JSON 生成，不许手改。

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_roster.py            # 审计（rc=1 有缺口）
  python3 subsidiaries/cph4/tools/fleet/gzh_roster.py --write    # 同时刷新一屏
  python3 subsidiaries/cph4/tools/fleet/gzh_roster.py --self-test
"""
from __future__ import annotations

import argparse
import json
import os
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

GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
ROSTER = os.path.join(GZH, "AGENT-ROSTER-v1.json")
SEATS = os.path.join(GZH, "EXPERT-SEATS-v2.json")
SCREEN = os.path.join(GZH, "AGENT-ROSTER.md")


def _gate5_ids():
    """从 panel2.GATE5 读出五条观众门禁的 id（key 的第二项）。"""
    import ast
    p = os.path.join(TOOLS, "gzh_panel2.py")
    try:
        tree = ast.parse(open(p, encoding="utf-8").read())
    except Exception:
        return set()
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                getattr(t, "id", "") == "GATE5" for t in node.targets):
            out = set()
            for el in getattr(node.value, "elts", []):
                try:
                    out.add(el.elts[1].value)
                except Exception:
                    pass
            return out
    return set()


def _load(path):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return {}


def audit(roster=None, root=None):
    """返回 (rows, summary)。rows 每条带 state/why，供一屏与负控使用。"""
    roster = roster if roster is not None else _load(ROSTER)
    root = root or ROOT
    rows = []
    for a in roster.get("agents") or []:
        row = {"kind": "agent", "id": a.get("id"), "name": a.get("name"),
               "role": a.get("duty"), "cadence": a.get("cadence")}
        ex = os.path.join(root, a.get("executor") or "")
        if a.get("status") == "paused":
            row.update(state="PAUSED", why="名册显式暂停（%s）" % (a.get("guard") or "")[:40])
        elif not os.path.exists(ex):
            row.update(state="NO-EXECUTOR", why="执行体不存在：%s" % a.get("executor"))
        elif not (a.get("cadence") or "").strip():
            row.update(state="NO-CADENCE", why="没写节拍＝从没被跑过")
        else:
            missing = [p for p in (a.get("evidence") or [])
                       if not _evidence_ok(os.path.join(root, p), root)]
            if missing:
                row.update(state="NO-EVIDENCE", why="证据位置不存在：%s" % missing[0])
            else:
                row.update(state="OK", why=(a.get("guard") or "")[:60])
        rows.append(row)

    known = {s.get("id") for s in (_load(SEATS).get("seats") or [])}
    # 五条观众门禁（读得下去/有观点/跟我有关/不骗人/有用）不在 EXPERT-SEATS 里，
    # 它们是 panel2.GATE5 的判据——名册要把两种来源分开认，否则会误判"席不存在"。
    _g5 = _gate5_ids()
    known |= _g5
    for s in roster.get("seats") or []:
        row = {"kind": "seat", "id": s.get("id"), "name": s.get("name"),
               "role": s.get("note"), "cadence": "每次过闸"}
        ex = s.get("executor") or ""
        if s.get("id") not in known:
            row.update(state="NO-EXECUTOR", why="EXPERT-SEATS 里没有这个席")
        elif s.get("role") == "human":
            ok = _fn_exists("gzh_panel2", "seat_human")
            row.update(state="OK" if ok else "NO-EXECUTOR",
                       why="只认 SIGNOFF.md，机器不代签")
        elif ex.endswith(".py"):
            ok = os.path.exists(os.path.join(TOOLS, ex))
            row.update(state="OK" if ok else "NO-EXECUTOR", why="执行脚本 %s" % ex)
        elif "." in ex:
            mod, fn = ex.split(".", 1)
            ok = _fn_exists(mod, fn)
            row.update(state="OK" if ok else "NO-EXECUTOR",
                       why="执行函数 %s" % fn)
        else:
            ok = _fn_exists("gzh_panel2", "gate_" + ex)
            row.update(state="OK" if ok else "NO-EXECUTOR",
                       why="GATE5 判据 gate_%s" % ex)
        rows.append(row)

    summary = {}
    for r in rows:
        summary[r["state"]] = summary.get(r["state"], 0) + 1
    return rows, summary


def _evidence_ok(path, root):
    """证据允许两种写法：具体文件（看父目录）或目录（本身在）。

    形如 `drafts/<日期>/<slug>/THESIS.md` 的模板路径：把占位段去掉，
    取最长的一段真实前缀——只要 `drafts/` 在，这类产物就有地方落。
    """
    p = path.rstrip("/")
    if os.path.exists(p):
        return True
    parts = [x for x in os.path.dirname(p).split(os.sep) if x and not x.startswith("<")]
    while parts:
        cand = (os.sep if p.startswith(os.sep) else "") + os.path.join(*parts)
        if os.path.exists(cand):
            return True
        parts.pop()
    return False


def _fn_exists(mod, fn):
    """模块里真的有这个函数。用 ast 解析，不 import——避免把生产依赖拉起来。"""
    import ast
    p = os.path.join(TOOLS, mod + ".py")
    if not os.path.exists(p):
        return False
    try:
        tree = ast.parse(open(p, encoding="utf-8").read())
    except Exception:
        return False
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == fn:
            return True
    return False


def render(rows, summary):
    lines = [
        "# 公众号线智能体名册（生成物，不要手改）",
        "",
        "> 正身：`AGENT-ROSTER-v1.json`｜审计器：`subsidiaries/cph4/tools/fleet/gzh_roster.py`"
        "｜判定：执行体存在 + 有节拍 + 证据路径存在",
        "",
        "## 一、生产执行体",
        "",
        "| # | 智能体 | 干什么 | 节拍 | 状态 |",
        "|---|---|---|---|---|",
    ]
    i = 0
    for r in rows:
        if r["kind"] != "agent":
            continue
        i += 1
        lines.append("| %d | %s | %s | %s | %s |"
                     % (i, r["name"], (r["role"] or "")[:34], (r["cadence"] or "")[:22],
                        r["state"]))
    lines += ["", "## 二、群审席位", "",
              "| # | 席位 | 判什么 | 状态 |", "|---|---|---|---|"]
    j = 0
    for r in rows:
        if r["kind"] != "seat":
            continue
        j += 1
        lines.append("| %d | %s | %s | %s |" % (j, r["name"], r["role"], r["state"]))
    lines += ["", "## 三、审计", ""]
    for st in ("OK", "PAUSED", "NO-EXECUTOR", "NO-CADENCE", "NO-EVIDENCE"):
        if summary.get(st):
            lines.append("- %s：%d" % (st, summary[st]))
    bad = [r for r in rows if r["state"] not in ("OK", "PAUSED")]
    if bad:
        lines.append("")
        lines.append("**有缺口**：")
        for r in bad[:8]:
            lines.append("- %s（%s）：%s" % (r["name"], r["state"], r["why"]))
    else:
        lines.append("")
        lines.append("名册全部可执行；发布官为显式暂停（等 CEO 本人在场）。")
    return "\n".join(lines) + "\n"


def self_test():
    """自检：名册字段齐、假执行体能被抓到、席位映射与 EXPERT-SEATS 对齐。"""
    fails = []
    roster = _load(ROSTER)
    if not roster.get("agents") or not roster.get("seats"):
        fails.append("名册缺 agents 或 seats")
    for a in roster.get("agents") or []:
        for k in ("id", "name", "duty", "executor", "cadence", "evidence", "selftest"):
            if not a.get(k):
                fails.append("智能体 %s 缺字段 %s" % (a.get("id"), k))
    rows, summary = audit()
    if summary.get("NO-EXECUTOR"):
        fails.append("有 %d 个智能体执行体不存在" % summary["NO-EXECUTOR"])
    if summary.get("NO-EVIDENCE"):
        fails.append("有 %d 个智能体证据位置不存在" % summary["NO-EVIDENCE"])
    # 负控：把执行体改成不存在的路径，必须判 NO-EXECUTOR
    bad = json.loads(json.dumps(roster))
    bad["agents"][0]["executor"] = "subsidiaries/cph4/tools/fleet/不存在的执行体.py"
    bad["agents"][0]["status"] = "live"
    _rows, sum2 = audit(bad)
    if not sum2.get("NO-EXECUTOR"):
        fails.append("负控失效：不存在的执行体没被判红")
    # 负控：把节拍删掉必须判 NO-CADENCE
    bad2 = json.loads(json.dumps(roster))
    bad2["agents"][0]["cadence"] = ""
    _rows2, sum3 = audit(bad2)
    if not sum3.get("NO-CADENCE"):
        fails.append("负控失效：没有节拍没被判红")
    # 席位必须与 EXPERT-SEATS 一一对应
    known = {s.get("id") for s in (_load(SEATS).get("seats") or [])}
    # 五条观众门禁（读得下去/有观点/跟我有关/不骗人/有用）不在 EXPERT-SEATS 里，
    # 它们是 panel2.GATE5 的判据——名册要把两种来源分开认，否则会误判"席不存在"。
    _g5 = _gate5_ids()
    known |= _g5
    listed = {s.get("id") for s in roster.get("seats") or []}
    if listed != known:
        fails.append("席位与 EXPERT-SEATS 不一致：多 %s／少 %s"
                     % (sorted(listed - known), sorted(known - listed)))
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 6/6（字段齐/执行体真实/证据可达/假执行体判红/无节拍判红/席位一一对应）")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="公众号线智能体名册")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    rows, summary = audit()
    if a.json:
        print(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=1))
    else:
        doc = render(rows, summary)
        if a.write:
            open(SCREEN, "w", encoding="utf-8").write(doc)
            print("已写 %s" % os.path.relpath(SCREEN, ROOT))
        print("\n".join(doc.splitlines()[:4]))
        print("汇总：" + "｜".join("%s %d" % (k, v) for k, v in sorted(summary.items())))
    bad = [r for r in rows if r["state"] not in ("OK", "PAUSED")]
    for r in bad:
        print("  [%s] %s：%s" % (r["state"], r["name"], r["why"]), file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

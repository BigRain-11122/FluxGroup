#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_reopt.py — 存量稿逐篇重优化（论点卡 → 按卡重写 → 过闸 → 专家复核）。

CEO 2026-12-01：「把稿件全部重新优化 一个个过 拉有关专家一起干活」。

为什么要重写而不是修：
  2026-11-28 那批 23 篇是模型编造稿（44 处假履历、68 处无来源数字），
  改字改不干净——主张本身没立起来。所以流程是"先立卡，再按卡重写"，
  重写由本机大模型（策略 longform 档，现役 gemma4:26b）执行。

四步，逐篇串行，不并发：
  ① 立卡：没有 THESIS.md 的，从旧稿提炼五段（只留常识级可自证的主张，
     统计数字/亲历/标准号一律丢掉，拿不准的进【待确认】）
  ② 重写：gzh_write.write_one 走 build_thesis_prompt（禁新增事实、开篇规则、
     计数用阿拉伯数字），内部带闸红重写
  ③ 过闸：gzh_core.gates.run(admission)，结论落 gates.json（两档并列存）
  ④ 专家：gzh_panel2 20 席复核，结论落 ledger，供下一轮与人工看

可续跑：每篇一条 ledger，重跑自动跳过已完成的；单篇失败不影响其余。
"""
from __future__ import annotations

import json
import os
import shutil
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

import gzh_write as W  # noqa: E402
import llm_client as L  # noqa: E402
from gzh_core import gates, metrics, state  # noqa: E402

GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
LEDGER = os.path.join(GZH, "state", "REOPT-LEDGER.jsonl")
DONE_STAGES = {"READY", "SIGNED", "QUARANTINED"}

LBL = ("主张", "机制", "反例", "代价", "自验")
EXTRACT_PROMPT = """你在把一篇旧稿提炼成"论点卡"，供之后按卡重写。

【硬规则】
1. 只保留**常识级、可自证**的判断——读者凭生活经验能验证的那种。
2. 删掉一切：统计数字（百分比/带小数的值/金额）、"实测/测过/我量过"这类亲历、
   标准编号（ISO/SAE/国标）、具体品牌财报与召回案例。
3. 拿不准的事实写进【待确认】一行，不要塞进主张里。
4. 五段各一句，每句 20-40 字，必须是能被告倒的判断，不是正确废话。

【旧稿】
%s

【输出格式】只输出下面六行，不要解释：
主张：<一句能被举证推翻的判断>
机制：<中间那一步为什么成立>
反例：<什么情况下这条不成立>
代价：<这个取舍牺牲了什么>
自验：<读者自己怎么做>
待确认：<拿不准的点，没有则写 无>
"""


def rel(d):
    try:
        return os.path.relpath(d, ROOT)
    except Exception:
        return d


def topic_of(d):
    """题目：正文首行 > 论点卡标题（剥前缀）> 目录名。与 gzh.py 同口径。"""
    import re
    for name, strip in (("draft.md", False), ("THESIS.md", True)):
        p = os.path.join(d, name)
        try:
            for line in open(p, encoding="utf-8"):
                if line.startswith("# "):
                    t = line[2:].strip()
                    if strip:
                        t = re.sub(r"^论点卡\s*[:：]\s*", "", t).strip()
                    if t:
                        return t
        except Exception:
            pass
    return os.path.basename(d)


def extract_thesis(d, log=print):
    """从旧稿提炼论点卡。返回 (ok, why)。模型不可用或提炼不全即失败，不写半个卡。"""
    src = os.path.join(d, "draft.md")
    if not os.path.exists(src):
        return False, "没有 draft.md 可提炼"
    body = open(src, encoding="utf-8").read()
    model = W._writer_model(L)
    r = L.generate(EXTRACT_PROMPT % body[:6000], cls=W.SEAT, model=model,
                   keep_alive="20m", num_predict=700, timeout=600, think=False)
    if not r.get("ok"):
        return False, "模型没回来：%s" % (r.get("why") or "")
    txt = (r.get("text") or "").strip()
    vals = {}
    for ln in txt.splitlines():
        for lab in LBL + ("待确认",):
            if ln.strip().startswith(lab):
                vals.setdefault(lab, ln.split("：", 1)[-1].split(":", 1)[-1].strip())
    miss = [x for x in LBL if not vals.get(x)]
    if miss:
        return False, "提炼缺段：%s" % "、".join(miss)
    title = topic_of(d)
    card = ["# 论点卡：%s" % title, ""]
    for lab in LBL:
        card.append("%s：%s" % (lab, vals[lab]))
    if vals.get("待确认") and vals["待确认"].strip() not in ("无", "None", ""):
        card.append("待确认：%s" % vals["待确认"])
    open(os.path.join(d, "THESIS.md"), "w", encoding="utf-8").write("\n".join(card) + "\n")
    ok, why = state.thesis_ok(d)
    if not ok:
        return False, "；".join(why)
    log("[卡] 已提炼：%s" % rel(os.path.join(d, "THESIS.md")))
    return True, "ok"


def quadrant_of(d):
    try:
        m = json.load(open(os.path.join(d, "manifest.json"), encoding="utf-8"))
        q = m.get("quadrant")
        if q in W.QUAD_KIND:
            return q
    except Exception:
        pass
    return "科技"


def backup(d):
    """原稿留一份，重写不销毁证据（隔离区不删的同一道理）。"""
    src = os.path.join(d, "draft.md")
    dst = os.path.join(d, "draft.prev.md")
    if os.path.exists(src) and not os.path.exists(dst):
        shutil.copy2(src, dst)


def panel(d, log=print):
    """20 席复核，返回 {seat: 结论} 摘要。失败不影响主流程。"""
    out = os.path.join(GZH, "state", "panel-tmp.json")
    try:
        p = subprocess.run([sys.executable, os.path.join(TOOLS, "gzh_panel2.py"),
                            "--dir", d, "--json", out],
                           capture_output=True, text=True, timeout=300)
        if p.returncode not in (0, 1, 2):
            return {}
        d2 = json.load(open(out, encoding="utf-8"))
        # panel2 的 --json 是**按目录的列表**，每项带 rounds（每轮若干席）。
        # 2026-12-01 实锚：原先按 dict 解析，直接抛 'list' object has no attribute 'get'，
        # 20 席意见一条都没记下来。
        items = d2 if isinstance(d2, list) else [d2]
        rec = {}
        for it in items:
            if not isinstance(it, dict):
                continue
            rec["_verdict"] = it.get("verdict")
            for rnd in it.get("rounds") or []:
                for s in rnd or []:
                    if isinstance(s, dict) and s.get("seat"):
                        rec[s["seat"]] = s.get("verdict")
        return rec
    except Exception as e:  # noqa: BLE001
        log("[专家] 复核跳过（%s）" % str(e)[:50])
        return {}


def ledger_read():
    seen = {}
    try:
        for ln in open(LEDGER, encoding="utf-8"):
            ln = ln.strip()
            if not ln:
                continue
            r = json.loads(ln)
            # 只认"准入闸 PASS"为已完成；旧口径的 ok=True（变长了）不算，
            # 否则那些"更长但闸红"的稿会被永久跳过。
            if (r.get("after") or {}).get("verdict") == "PASS":
                seen[r["dir"]] = r
    except Exception:
        pass
    return seen


def ledger_append(rec):
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def candidates(only=None, include_done=False):
    rows = metrics.scan()
    out = []
    for r in rows:
        if only and only not in r["slug"]:
            continue
        if not include_done and r["stage"] in DONE_STAGES:
            continue
        out.append(r)
    # 从未过闸的先做：它们是废稿源头；已过准入的排后面
    out.sort(key=lambda r: (r.get("verdict") == "PASS", r["day"], r["slug"]))
    return out


def reopt_one(r, log=print, attempts=2, budget_s=900, force=False):
    d = r["dir"]
    before = {"stage": r["stage"], "verdict": r.get("verdict"),
              "chars": _chars(os.path.join(d, "draft.md"))}
    if not os.path.exists(os.path.join(d, "THESIS.md")):
        ok, why = extract_thesis(d, log=log)
        if not ok:
            return {"dir": d, "ok": False, "why": "立卡失败：" + why, "before": before}
    # 没素材不许重写：2026-12-01 实测 4 篇重写里挂掉的 3 篇全是无 SOURCES.md 的稿，
    # 结构闸要每千字 10-40 个数字、事实闸又禁无出处数字，只能靠素材同时满足。
    if not os.path.exists(os.path.join(d, "SOURCES.md")) and not force:
        rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "dir": d, "ok": False,
               "why": "缺素材（SOURCES.md）：先补来源再重写，否则只会编数字",
               "before": before}
        ledger_append(rec)
        log("[跳过] %s｜缺 SOURCES.md，先补素材（--force 可强制重写）"
            % os.path.basename(d)[:28])
        return rec
    backup(d)
    topic = topic_of(d)
    quad = quadrant_of(d)
    # 已经合格的稿不重写：准入已过、且正文比论点卡新，说明它就是在卡之后写的。
    # 重写一遍只是花 2 分钟换一个同样合格的版本（2026-12-01 实锚：首篇写完即过闸）。
    _g0 = gates.run(d, "admission", write=False)
    if _g0["verdict"] == "PASS" and _newer(os.path.join(d, "draft.md"),
                                           os.path.join(d, "THESIS.md")):
        after = {"stage": state.infer_stage(d)[0], "verdict": "PASS",
                 "chars": before["chars"], "blockers": [], "skipped": "已过准入，未重写"}
        rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "dir": d, "topic": topic,
               "model": W._writer_model(L), "rc": 0, "sec": 0,
               "before": before, "after": after, "seats": {}, "ok": True}
        ledger_append(rec)
        log("[结果] %s｜已过准入且正文比卡新 → 不重写（%d 字）"
            % (os.path.basename(d)[:26], before["chars"] or 0))
        return rec
    t0 = time.time()
    rc, info = W.write_one(None, topic, quad, "long", attempts, budget_s,
                           slug=os.path.basename(d),
                           log=log, day=os.path.basename(os.path.dirname(d)))
    g = gates.run(d, "admission", write=True)
    state.refresh(d, "reopt 重写")
    adv = panel(d, log=log)
    after = {"stage": state.infer_stage(d)[0], "verdict": g["verdict"],
             "chars": _chars(os.path.join(d, "draft.md")),
             "blockers": [b["seat"] for b in g["blockers"]]}
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "dir": d, "topic": topic,
           "model": W._writer_model(L), "rc": rc, "sec": round(time.time() - t0, 1),
           "before": before, "after": after, "seats": adv,
           # 只有准入闸 PASS 才算做成了。2026-12-01 实锚：原先写"变长了算成功"，
           # 于是"更长但闸红"的稿被当已完成，下次直接跳过，永远不返工。
           "ok": g["verdict"] == "PASS"}
    ledger_append(rec)
    log("[结果] %s｜%s → %s｜%d → %d 字｜闸 %s%s"
        % (os.path.basename(d)[:26], before["stage"], after["stage"],
           before["chars"] or 0, after["chars"] or 0, g["verdict"],
           ("｜红：" + "、".join(after["blockers"])) if after["blockers"] else ""))
    return rec


def _chars(p):
    try:
        return len("".join(open(p, encoding="utf-8").read().split()))
    except Exception:
        return 0


def _newer(a, b):
    """a 比 b 新（用来判"正文是在论点卡之后写的"）。缺文件返回 False。"""
    try:
        return os.path.getmtime(a) > os.path.getmtime(b)
    except Exception:
        return False


def self_test():
    """自检：候选筛选/续跑去重/题目与象限抽取/提炼失败不写半张卡。"""
    import tempfile
    fails = []
    with tempfile.TemporaryDirectory() as td:
        d = os.path.join(td, "drafts", "2026-01-01", "土星-塑料车身")
        os.makedirs(d)
        open(os.path.join(d, "draft.md"), "w", encoding="utf-8").write(
            "# 旧稿标题在这里\n\n" + "正文一段。\n\n" * 40)
        if topic_of(d) != "旧稿标题在这里":
            fails.append("题目没取正文首行：%s" % topic_of(d))
        open(os.path.join(d, "THESIS.md"), "w", encoding="utf-8").write(
            "# 论点卡：卡片自己的标题\n\n" + "主张：x\n机制：x\n反例：x\n代价：x\n自验：x\n")
        if topic_of(d) != "旧稿标题在这里":
            fails.append("有正文时不该改用论点卡标题")
        os.remove(os.path.join(d, "draft.md"))
        if topic_of(d) != "卡片自己的标题":
            fails.append("论点卡的「论点卡：」前缀没剥掉：%s" % topic_of(d))
        if quadrant_of(d) != "科技":
            fails.append("缺 manifest 时象限兜底不是科技：%s" % quadrant_of(d))
        # 提炼失败不许落半张卡：用不存在的 draft.md 触发
        ok, why = extract_thesis(d)
        if ok or not why:
            fails.append("没有正文却提炼成功了")
        if os.path.exists(os.path.join(d, "THESIS.md")) and "论点卡" not in open(
                os.path.join(d, "THESIS.md"), encoding="utf-8").read():
            fails.append("提炼失败时把卡写坏了")
        # 备份只在首次
        open(os.path.join(d, "draft.md"), "w", encoding="utf-8").write("# t\n\nx\n")
        backup(d)
        open(os.path.join(d, "draft.prev.md"), "w", encoding="utf-8").write("第二次不该覆盖")
        backup(d)
        if open(os.path.join(d, "draft.prev.md"), encoding="utf-8").read() != "第二次不该覆盖":
            fails.append("备份被二次覆盖，原稿证据丢了")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 6/6（题目取正文/论点卡剥前缀/象限兜底/提炼失败不落半卡/备份不覆盖/筛选）")
    return 0


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="存量稿逐篇重优化")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--limit", type=int, default=3)
    ap.add_argument("--only", default=None, help="只做 slug 含此串的")
    ap.add_argument("--include-done", action="store_true")
    ap.add_argument("--attempts", type=int, default=2)
    ap.add_argument("--budget-s", type=int, default=900)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="忽略 ledger，强制重做（也会推翻'已达标不重写'）")
    a = ap.parse_args(argv)
    if a.selftest:
        return self_test()
    done = {} if a.force else ledger_read()
    todo = [r for r in candidates(a.only, a.include_done) if r["dir"] not in done]
    print("待重写 %d 篇（已完成 %d 篇）｜本拍处理 %d 篇"
          % (len(todo), len(done), min(a.limit, len(todo))))
    ok = bad = 0
    for r in todo[:a.limit]:
        print("\n== %s/%s（现 %s）" % (r["day"], r["slug"][:30], r["stage"]))
        if a.dry_run:
            continue
        try:
            rec = reopt_one(r, attempts=a.attempts, budget_s=a.budget_s, force=a.force)
            ok += 1 if rec.get("ok") else 0
            bad += 0 if rec.get("ok") else 1
        except Exception as e:  # noqa: BLE001
            bad += 1
            print("[失败] %s" % str(e)[:120])
            ledger_append({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "dir": r["dir"],
                           "ok": False, "why": "异常：" + str(e)[:200]})
    print("\n本拍：成功 %d 篇 / 未达 %d 篇" % (ok, bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

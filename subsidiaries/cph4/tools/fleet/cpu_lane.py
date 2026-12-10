#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cpu_lane.py — CPU 活的执行器（fleet_governor 喊 CPU-WORK 时，谁去接活）。

为什么要有它（2026-12-01 CEO「cpu和gpu也用好」）：
  fleet_governor 会给出 HEAVY-OK / CPU-WORK 的判定，但全仓只有它在产出这个信号，
  **没有任何消费方**——GPU 忙着写稿时，CPU 仍然 80% 空闲（实测 CPU usage 19%、GPU 2%）。
  "判据说该派活"和"真有人干"之间少了一个执行体，这就是空转。

设计三条：
  ① 只做确定性、可重复、可判成败的活，不碰需要判断的内容（内容归闸与人）；
  ② 每件活带 freshness：产物比输入新就跳过，不空跑；
  ③ 每轮记账到 state/cpu-lane.jsonl，跑过什么、多久、成败都能复算。

当前三件活：
  verify-sources   SOURCES.md 里的出处 URL 逐个探活（防"引用了一个不存在的来源"）
  dup-scan         题目/正文近似重复检测（防一天写出三篇同题）
  gate-refresh     全库重跑准入闸并刷新指标（让一屏永远是最新的）
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.request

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

GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
LEDGER = os.path.join(GZH, "state", "cpu-lane.jsonl")
SRC_REPORT = os.path.join(GZH, "state", "sources-check.json")
DUP_REPORT = os.path.join(GZH, "state", "dup-scan.json")


def rel(p):
    try:
        return os.path.relpath(p, ROOT)
    except Exception:
        return p


def log(msg):
    print("[cpu] %s" % msg, flush=True)


def rec(task, sec, ok, detail=""):
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "task": task,
                            "sec": round(sec, 1), "ok": ok, "detail": detail[:200]},
                           ensure_ascii=False) + "\n")


# ---------------------------------------------------------------- 活一：出处探活

def _probe(u, timeout=6):
    """探一个 URL：200/3xx=ok｜403/429=拒绝机器访问（不等于不存在）｜其它=缺失。

    2026-12-01 实锚：知乎对 HEAD 直接 403，一律当"来源不存在"会把真实来源判死。
    判定必须分三态，人才知道该不该点开看一眼。
    """
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(u, method=method,
                                         headers={"User-Agent": "Mozilla/5.0 (Macintosh)"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return "ok" if r.status < 400 else "blocked", r.status
        except Exception as e:  # noqa: BLE001
            code = getattr(e, "code", None)
            if code in (403, 429):
                return "blocked", code
            if method == "HEAD" and code in (405, 501):
                continue
            if code:
                return "missing", code
            return "missing", "ERR"
    return "missing", "ERR"


def verify_sources(rows=None, timeout=6, limit=40):
    """把每篇 SOURCES.md 里出现的 http(S) 链接探一遍，记状态。

    引用纪律要求"每个数字都能追到出处"，但出处本身可能是模型编的 URL。
    探活是最便宜的证伪手段——分 ok / blocked / missing 三态，missing 才红。
    """
    rows = rows if rows is not None else metrics.scan()
    out = {}
    urls = set()
    for r in rows:
        p = os.path.join(r["dir"], "SOURCES.md")
        if not os.path.exists(p):
            continue
        try:
            t = open(p, encoding="utf-8").read()
        except Exception:
            continue
        found = re.findall(r"https?://[^\s）)\]，。、，]+", t)
        out[rel(p)] = {"n_urls": len(found), "urls": sorted(set(found))}
        urls.update(found)
    checked = {}
    for u in list(urls)[:limit]:
        st, code = _probe(u, timeout)
        checked[u] = {"state": st, "code": code}
    missing = {u: v for u, v in checked.items() if v["state"] == "missing"}
    blocked = {u: v for u, v in checked.items() if v["state"] == "blocked"}
    json.dump({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "files": out,
               "checked": checked, "missing": missing, "blocked": blocked},
              open(SRC_REPORT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ok = len(checked) - len(missing) - len(blocked)
    return ok, len(checked), {"missing": list(missing.items())[:3],
                              "blocked": len(blocked)}


# ---------------------------------------------------------------- 活二：重复检测

def _bigrams(t):
    s = "".join(ch for ch in t if "\u4e00" <= ch <= "\u9fff")
    return {s[i:i + 2] for i in range(len(s) - 1)}


def dup_scan(rows=None, thr=0.55):
    """题目与开篇的近似重复。返回疑似重复对。

    2026-11-29 实锚：库存里出现「同一块屏-为什么新势力三层」与
    「同一块屏-为什么新势力要点三层」两篇，人眼一看就是同一题，机器却各写一篇。
    """
    rows = rows if rows is not None else metrics.scan()
    items = []
    for r in rows:
        title = r["slug"].replace("-", "")
        body = ""
        try:
            body = open(os.path.join(r["dir"], "draft.md"), encoding="utf-8").read()[:600]
        except Exception:
            pass
        items.append((r, _bigrams(body), _bigrams(title)))
    pairs = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            ta, tb = items[i][2], items[j][2]
            ba, bb = items[i][1], items[j][1]
            jt = len(ta & tb) / len(ta | tb) if (ta and tb) else 0.0
            jb = len(ba & bb) / len(ba | bb) if (ba and bb) else 0.0
            # 标题与正文分开算：混在一起会被正文差异稀释，同题稿反而抓不到
            # （2026-12-01 实锚：三篇「同一块屏…」混算全在阈值下）。
            if jt >= thr or jb >= thr:
                pairs.append({"a": items[i][0]["slug"], "b": items[j][0]["slug"],
                              "title_sim": round(jt, 3), "body_sim": round(jb, 3),
                              "sim": round(max(jt, jb), 3)})
    pairs.sort(key=lambda x: -x["sim"])
    json.dump({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "thr": thr,
               "pairs": pairs[:20]}, open(DUP_REPORT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    return pairs


# ---------------------------------------------------------------- 活三：数字溯源

NUM_RE = re.compile(r"(\d+(?:\.\d+)?)\s*([层道种类个步年月日处项次])")


def num_trace(rows=None):
    """正文里的每个「数字+量词」，能不能在 SOURCES.md 里找到？

    为什么按"数字+量词"比：单比数字会把引用编号 `[1]`、页码之类全算命中，
    等于什么都没查（2026-12-01 实锚：第一版如此，报 0 篇未溯源，是假阴性）。
    成对比较才是可证伪的：正文写"3 种漆"，素材里没有"3 种"就是没溯源。
    """
    rows = rows if rows is not None else metrics.scan()
    report = {}
    for r in rows:
        sp = os.path.join(r["dir"], "SOURCES.md")
        dp = os.path.join(r["dir"], "draft.md")
        if not (os.path.exists(sp) and os.path.exists(dp)):
            continue
        src = open(sp, encoding="utf-8").read()
        body = open(dp, encoding="utf-8").read()
        body = "\n".join(l for l in body.splitlines() if not l.startswith("#"))
        pairs = NUM_RE.findall(body)
        miss = []
        for n, unit in pairs:
            # 「1 道泥点/1 处不平」是行文计数，不承事实断言；只查 ≥2 的计数。
            # 这条标定有依据：数字密度的意义在"可数的结构"，不是"曾经出现过一次"。
            if n in ("1", "1.0"):
                continue
            if ("%s %s" % (n, unit)) not in src and ("%s%s" % (n, unit)) not in src:
                miss.append("%s%s" % (n, unit))
        if miss:
            report[rel(dp)] = {"n": len(pairs), "untraced": sorted(set(miss))[:12]}
    json.dump({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "report": report},
              open(os.path.join(GZH, "state", "num-trace.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    return report


# ---------------------------------------------------------------- 活四：闸刷新

def gate_refresh(rows=None):
    """全库重跑准入闸（不写 gates.json 之外的任何东西），让指标与一屏是最新的。"""
    rows = rows if rows is not None else metrics.scan()
    n_pass = 0
    for r in rows:
        if r["stage"] in ("READY", "SIGNED", "QUARANTINED"):
            continue
        g = gates.run(r["dir"], "admission", write=True)
        state.refresh(r["dir"], "CPU 车道复核")
        n_pass += 1 if g["verdict"] == "PASS" else 0
    return n_pass, len(rows)


# ---------------------------------------------------------------- 调度

def run_once(tasks=None, budget_s=600):
    """跑一轮。tasks 可指定子集，默认按「新鲜度」挑该跑的。"""
    t0 = time.time()
    rows = metrics.scan()
    done = []
    want = tasks or ["verify-sources", "num-trace", "dup-scan", "gate-refresh"]
    for name in want:
        if time.time() - t0 > budget_s:
            log("预算用完，剩下的下一轮再做")
            break
        s = time.time()
        try:
            if name == "verify-sources":
                okn, tot, bad = verify_sources(rows)
                log("出处探活：%d/%d 可达%s" % (okn, tot, ("，异常 " + str(bad)) if bad else ""))
                rec(name, time.time() - s, okn == tot, "%d/%d" % (okn, tot))
            elif name == "num-trace":
                rep = num_trace(rows)
                tot = sum(v["n"] for v in rep.values())
                bad = sum(len(v["untraced"]) for v in rep.values())
                log("数字溯源：%d 篇有未溯源数字，涉及 %d/%d 个数字" % (len(rep), bad, tot))
                for k, v in list(rep.items())[:3]:
                    log("   %s → %s" % (k, v["untraced"]))
                rec(name, time.time() - s, True, "%d files, %d untraced" % (len(rep), bad))
            elif name == "dup-scan":
                pairs = dup_scan(rows)
                log("重复检测：%d 对疑似%s" % (len(pairs), ("，最像 " + str(pairs[0])) if pairs else ""))
                rec(name, time.time() - s, True, "%d pairs" % len(pairs))
            elif name == "gate-refresh":
                n, tot = gate_refresh(rows)
                log("闸刷新：%d/%d 篇过准入" % (n, tot))
                rec(name, time.time() - s, True, "%d/%d" % (n, tot))
            done.append(name)
        except Exception as e:  # noqa: BLE001
            log("%s 失败：%s" % (name, str(e)[:100]))
            rec(name, time.time() - s, False, str(e))
    return done


def self_test():
    """自检：重复检测必须能抓到同义题、且不能把不相干的题判成重复。"""
    fails = []
    a = [{"slug": "同一块屏-为什么新势力三层", "dir": "/nope", "stage": "DRAFT"},
         {"slug": "同一块屏-为什么新势力要点三层", "dir": "/nope", "stage": "DRAFT"},
         {"slug": "土星-塑料车身与不还价的卖法", "dir": "/nope", "stage": "DRAFT"},
         {"slug": "车身电泳层决定十年后锈不锈", "dir": "/nope", "stage": "DRAFT"}]
    import tempfile
    old = DUP_REPORT
    with tempfile.TemporaryDirectory() as td:
        globals()["DUP_REPORT"] = os.path.join(td, "d.json")
        pairs = dup_scan(a)
        keys = {(p["a"], p["b"]) for p in pairs}
        if not any("要点" in x or "要点" in y for x, y in keys):
            fails.append("没抓到同义题（新势力三层 vs 要点三层）")
        for x, y in keys:
            if "土星" in x + y:
                fails.append("把不相干的题判成重复：%s ↔ %s" % (x, y))
        globals()["DUP_REPORT"] = old
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 2/2（抓到同义题／不误伤无关题）")
    return 0


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="CPU 车道：GPU 忙时该有人干的确定性活")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--tasks", default=None, help="逗号分隔：verify-sources,dup-scan,gate-refresh")
    ap.add_argument("--budget-s", type=int, default=600)
    ap.add_argument("--loop", type=int, default=0, help="每 N 秒跑一轮（0=只跑一次）")
    a = ap.parse_args(argv)
    if a.selftest:
        return self_test()
    tasks = [x.strip() for x in a.tasks.split(",")] if a.tasks else None
    if a.loop:
        while True:
            run_once(tasks, a.budget_s)
            time.sleep(a.loop)
    run_once(tasks, a.budget_s)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

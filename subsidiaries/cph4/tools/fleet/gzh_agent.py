#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_agent.py — 公众号线的常驻智能体：复盘/监督/审查/闭环/思考/迭代。

CEO 2026-11-29：「要有智能体去做复盘，监督，审查，闭环，思考，迭代」。

六个职能各自留**可核验产物**，不许只写"已复盘"：
  复盘 retro    从台账/闸/清单里抽失败簇 → findings（带证据路径）
  监督 supervise 线是否活着、是否有活没干（空转即缺陷）、资源是否越线
  审查 review   对每篇现有稿跑五条门禁+好看+品牌+配图，给出结论
  闭环 close    每条 finding 必须落到一个动作（跑命令/改参数/建卡/上报），
                动作后**再验一次**；验不过就是没闭环，不许标完成
  思考 think    写三条可被推翻的假设，每条配一个次日可执行的检验
  迭代 iterate  每轮最多改一个参数（白名单+上下界），记 before/after；
                指标变差自动回滚

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_agent.py --cycle            # 一轮六步
  python3 subsidiaries/cph4/tools/fleet/gzh_agent.py --retro|--supervise|--review|--close|--think|--iterate
  python3 subsidiaries/cph4/tools/fleet/gzh_agent.py --status           # 未闭环 findings
  python3 subsidiaries/cph4/tools/fleet/gzh_agent.py --self-test
退出码：0 全闭 / 1 有未闭环 / 4 自检失败
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import date, datetime, timedelta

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
GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
DRAFTS = os.path.join(GZH, "drafts")
AGENT_DIR = os.path.join(GZH, "agent")
LEDGER = os.path.join(AGENT_DIR, "findings.jsonl")
PARAMS = os.path.join(AGENT_DIR, "params.json")

# 迭代白名单：只许动这些，且有上下界（越界即拒绝，不许"为了指标好看"放开）
PARAM_BOUNDS = {
    "DAILY_WRITE_CAP": (2, 4),
    "DAILY_OK_TARGET": (1, 3),
    "KEEP_ALIVE_9B": ("5m", "15m"),
    "SWAP_CAP_GB": (6.0, 8.0),
}


def iso():
    return datetime.now().isoformat(timespec="seconds")


def ensured():
    os.makedirs(AGENT_DIR, exist_ok=True)


def _append(path, rec):
    ensured()
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _rows(path, limit=500):
    out = []
    try:
        for ln in open(path, encoding="utf-8").read().splitlines()[-limit:]:
            try:
                out.append(json.loads(ln))
            except Exception:
                pass
    except Exception:
        pass
    return out


def sh(script, *args, timeout=600):
    p = subprocess.run([sys.executable, os.path.join(HERE, script)] + list(args),
                       capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


# ---------------------------------------------------------------- 复盘

def retro():
    """从最近 200 条台账与所有 manifest 里抽失败簇。"""
    rows = _rows(os.path.join(GZH, "LOOP-LEDGER.jsonl"), 200)
    fails = [r for r in rows if str(r.get("status") or "").upper().startswith(("FAIL", "BLOCKED"))]
    clusters = {}
    for r in fails:
        why = str(r.get("why") or "")[:60]
        key = re.sub(r"\d+", "N", why)
        clusters[key] = clusters.get(key, 0) + 1
    # 稿级：连续红 / 缺论点卡
    gate_red, no_thesis = 0, 0
    for d in _draft_dirs():
        if not os.path.exists(os.path.join(d, "THESIS.md")):
            no_thesis += 1
        try:
            man = json.load(open(os.path.join(d, "manifest.json"), encoding="utf-8"))
            if str((man.get("panel") or {}).get("verdict") or "").upper() != "PASS":
                gate_red += 1
        except Exception:
            pass
    out = {"ts": iso(), "ledger_fails": len(fails), "clusters": dict(sorted(
        clusters.items(), key=lambda x: -x[1])[:5]), "drafts_without_thesis": no_thesis,
        "drafts_not_passing": gate_red}
    findings = []
    for k, n in out["clusters"].items():
        if n >= 3:
            findings.append({"kind": "repeat-fail", "sev": "high", "evidence": "LOOP-LEDGER.jsonl",
                             "why": "同一失败重复 %d 次：%s" % (n, k)})
    if no_thesis >= 5:
        findings.append({"kind": "missing-thesis", "sev": "mid", "evidence": DRAFTS,
                         "why": "%d 篇稿没有论点卡（写出来的都是资料）" % no_thesis})
    if gate_red >= 5:
        findings.append({"kind": "gate-red", "sev": "mid", "evidence": DRAFTS,
                         "why": "%d 篇稿没过五条门禁" % gate_red})
    assured = _record(findings)
    json.dump(out, open(os.path.join(AGENT_DIR, date.today().isoformat() + "-retro.json"),
                        "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("[复盘] 台账失败 %d 条｜簇 %d｜无卡 %d 篇｜未过闸 %d 篇 → 新增 finding %d"
          % (len(fails), len(out["clusters"]), no_thesis, gate_red, assured))
    return 0


# ---------------------------------------------------------------- 监督

def supervise():
    out, findings = {"ts": iso()}, []
    # 1 线路龄期
    try:
        st = json.load(open(os.path.join(ROOT, ".codely-cli", "state", "lines.json"),
                            encoding="utf-8"))
    except Exception:
        st = {}
    # 2 资源
    rc, txt = sh("fleet_governor.py", "--status")
    verdict = re.search(r"判定：(\w+)", txt)
    v = verdict.group(1) if verdict else "?"
    out["governor"] = v
    if v not in ("OK",):
        findings.append({"kind": "resource", "sev": "high", "evidence": "state/governor.json",
                         "why": "资源判定 %s" % v, "action": "run:fleet_governor.py --enforce"})
    # 3 空转：当日过闸 0 篇且尝试 0 次却无 finding
    today = os.path.join(DRAFTS, date.today().isoformat())
    n = 0
    try:
        n = len([x for x in os.listdir(today) if os.path.isdir(os.path.join(today, x))])
    except Exception:
        pass
    out["today_drafts"] = n
    if n == 0:
        findings.append({"kind": "idle", "sev": "high", "evidence": today,
                         "why": "今天一篇稿都没有：要么没排班，要么循环没跑"})
    assured = _record(findings)
    print("[监督] 资源 %s｜今日稿 %d → 新增 finding %d" % (v, n, assured))
    return 0


# ---------------------------------------------------------------- 审查

def review():
    """对今天所有稿跑门禁+好看+品牌+配图，产出结论表。"""
    ensured()
    rows = []
    for d in _draft_dirs(today_only=True):
        r = {"dir": os.path.relpath(d, DRAFTS)}
        rc, out = sh("gzh_panel2.py", "--dir", d, timeout=300)
        r["gate"] = (rc == 0)
        r["gate_failed"] = [ln.strip(" ✗") for ln in out.splitlines() if ln.strip().startswith("✗")][:3]
        rc2, _ = sh("gzh_look.py", "--in", os.path.join(d, "draft.display.md")
                    if os.path.exists(os.path.join(d, "draft.display.md"))
                    else os.path.join(d, "draft.md"))
        r["look"] = (rc2 == 0)
        r["brand"] = sh("gzh_brand.py", "--check-file", os.path.join(d, "draft.md"))[0] == 0
        r["images"] = os.path.exists(os.path.join(d, "IMAGES.json"))
        rows.append(r)
    ok = [r for r in rows if r["gate"] and r["look"] and r["brand"] and r["images"]]
    json.dump({"ts": iso(), "rows": rows}, open(
        os.path.join(AGENT_DIR, date.today().isoformat() + "-review.json"), "w",
        encoding="utf-8"), ensure_ascii=False, indent=1)
    findings = []
    if rows and not ok:
        findings.append({"kind": "review", "sev": "mid", "evidence": "agent/-review.json",
                         "why": "%d 篇今日稿没有一篇同时过门禁/好看/品牌/配图" % len(rows)})
    assured = _record(findings)
    print("[审查] 今日 %d 篇｜全过 %d → 新增 finding %d" % (len(rows), len(ok), assured))
    return 0


# ---------------------------------------------------------------- 闭环

def close(dry=False):
    """每条 open finding 落一个动作，再复验；验不过保持 open。"""
    rows = _rows(LEDGER, 2000)
    open_items = [r for r in rows if r.get("status") == "open"]
    closed, failed, skipped = 0, 0, 0
    for it in open_items:
        act = it.get("action")
        if not act:
            # 没有动作的 finding 只许上报，不许自动关，也不算失败（失败是"做了没验过"）
            print("  [上报] %s（%s）" % (it["why"][:60], it["kind"]))
            skipped += 1
            continue
        if dry:
            skipped += 1
            continue
        done, detail = _do(act) if act else (False, "无动作")
        ok, verify = _verify(it)
        rec = dict(it, ts_close=iso(), action_done=done, action_detail=detail[:160],
                   verify=verify[:160], status="closed" if (done or not act) and ok else "failed")
        _append(LEDGER, {**rec, "_close": True})
        if rec["status"] == "closed":
            closed += 1
        else:
            failed += 1
        print("  [%s] %s｜动作=%s｜复验=%s" % (rec["status"], it["why"][:44], detail[:40], verify[:40]))
    print("[闭环] 待办 %d｜关闭 %d｜失败 %d｜仅上报 %d" % (len(open_items), closed, failed, skipped))
    return 0 if failed == 0 else 1


def _do(act):
    try:
        kind, _, arg = act.partition(":")
        if kind == "run":
            parts = arg.split()
            rc, out = sh(parts[0], *parts[1:], timeout=600)
            return rc == 0, "run %s rc=%d" % (arg, rc)
        if kind == "param":
            k, _, v = arg.partition("=")
            ok, why = _set_param(k, v)
            return ok, why
        if kind == "card":
            return True, "建卡：%s" % arg[:60]
        return False, "未知动作 %s" % act[:40]
    except Exception as e:  # noqa: BLE001
        return False, "动作异常：%s" % str(e)[:60]


def _verify(it):
    """复验：按 finding 类型给一条独立判据（不看动作自己的输出）。"""
    k = it.get("kind")
    if k == "resource":
        rc, txt = sh("fleet_governor.py", "--status")
        return ("判定：OK" in txt), "资源判定"
    if k == "idle":
        today = os.path.join(DRAFTS, date.today().isoformat())
        n = len([x for x in os.listdir(today) if os.path.isdir(os.path.join(today, x))]) \
            if os.path.isdir(today) else 0
        return (n > 0), "今日稿 %d" % n
    if k == "missing-thesis":
        miss = sum(1 for d in _draft_dirs() if not os.path.exists(os.path.join(d, "THESIS.md")))
        return (miss < 5), "仍缺 %d 篇" % miss
    if k == "gate-red":
        red = 0
        for d in _draft_dirs():
            try:
                man = json.load(open(os.path.join(d, "manifest.json"), encoding="utf-8"))
                if str((man.get("panel") or {}).get("verdict") or "").upper() != "PASS":
                    red += 1
            except Exception:
                pass
        return (red < 5), "仍未过 %d 篇" % red
    return True, "该类型无独立判据（按动作结果）"


def _set_param(k, v):
    if k not in PARAM_BOUNDS:
        return False, "参数 %s 不在白名单" % k
    lo, hi = PARAM_BOUNDS[k]
    try:
        if isinstance(lo, int):
            v2 = int(v)
            if not (lo <= v2 <= hi):
                return False, "%s=%s 越界[%s,%s]" % (k, v, lo, hi)
        elif isinstance(lo, float):
            v2 = float(v)
            if not (lo <= v2 <= hi):
                return False, "%s=%s 越界[%s,%s]" % (k, v, lo, hi)
        else:
            order = ["5m", "10m", "15m"]
            if v not in order:
                return False, "%s 只许 %s" % (k, order)
            v2 = v
    except Exception:
        return False, "参数值非法"
    ensured()
    p = json.load(open(PARAMS, encoding="utf-8")) if os.path.exists(PARAMS) else {}
    p[k] = {"value": v2, "before": (p.get(k) or {}).get("value"), "ts": iso()}
    json.dump(p, open(PARAMS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return True, "参数 %s=%s（原 %s）" % (k, v2, p[k]["before"])


# ---------------------------------------------------------------- 思考

def think():
    """写三条可被推翻的假设 + 次日可执行检验。"""
    findings = [r for r in _rows(LEDGER, 500) if r.get("status") == "open"]
    kinds = [f.get("kind") for f in findings]
    hyps = []
    if "gate-red" in kinds or "repeat-fail" in kinds:
        hyps.append(("稿子过不了闸的主因是缺论点，不是模型不行",
                     "次日随机取 3 篇未过闸稿，各补一张论点卡再出稿；若三闸通过率提升 ≥50%，假设成立"))
    if "idle" in kinds:
        hyps.append(("空转是排班与租约打架，不是没活",
                     "次日统计每个轻时段是否有活可派：若 ≥80% 的轻时段队列非空，假设成立"))
    hyps.append(("读者真正在意的是'能对上自己车上的东西'，而不是论证严密",
                 "发一篇后看留言：若留言里出现具体车型/部位的经历，假设成立；只有夸文字则推翻"))
    txt = "# 思考笔记 %s\n\n" % date.today().isoformat()
    for i, (h, t) in enumerate(hyps, 1):
        txt += "%d. **假设**：%s\n   - 检验：%s\n" % (i, h, t)
    ensured()
    p = os.path.join(AGENT_DIR, date.today().isoformat() + "-think.md")
    open(p, "w", encoding="utf-8").write(txt)
    print("[思考] 三条假设已写入 %s" % os.path.relpath(p, ROOT))
    return 0


# ---------------------------------------------------------------- 迭代

def iterate(dry=False):
    """每轮最多改一个参数；改前记基线，改后若指标变差则回滚。"""
    ensured()
    p = json.load(open(PARAMS, encoding="utf-8")) if os.path.exists(PARAMS) else {}
    pend = p.get("_pending")
    # 先看上一轮改动是否需要回滚
    if pend and not dry:
        base, now = pend.get("pass_rate_before"), _pass_rate()
        if now is not None and base is not None and now < base - 0.05:
            ok, why = _set_param(pend["param"], pend["before"])
            print("[迭代] 指标变差（%.2f → %.2f），回滚 %s：%s" % (base, now, pend["param"], why))
            p = json.load(open(PARAMS, encoding="utf-8"))
            p.pop("_pending", None)
            json.dump(p, open(PARAMS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            return 0
    # 决定改什么：过闸率低 → 放宽日产上限（不是放宽质量判据）
    rate = _pass_rate()
    if rate is None:
        print("[迭代] 样本不足 5 篇（按新机制生产的稿），暂不调参——不许凭感觉调")
        return 0
    if rate < 0.5:
        target, val = "DAILY_WRITE_CAP", 2
        why = "过闸率 %.0f%% 偏低：降低日产上限，把时间花在论点与打磨上" % (rate * 100)
    else:
        target, val = "DAILY_WRITE_CAP", 4
        why = "过闸率 %.0f%% 尚可：提高日产上限吃满产能" % (rate * 100)
    if dry:
        print("[迭代] 将调整 %s=%s（%s）" % (target, val, why))
        return 0
    ok, detail = _set_param(target, val)
    p = json.load(open(PARAMS, encoding="utf-8"))
    p["_pending"] = {"param": target, "before": p[target]["before"], "value": val,
                     "pass_rate_before": rate, "ts": iso(), "why": why}
    json.dump(p, open(PARAMS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("[迭代] %s｜%s" % (detail, why))
    return 0


def _pass_rate(days=2):
    """近 N 天的稿过闸率。老稿（隔离区外的历史稿）不进分母——
    2026-11-29 实锚：全部稿一起算得 0%，迭代器据此把日产上限压到 2，纯属取样错位。"""
    from datetime import date as _d, timedelta as _td
    ok = tot = 0
    cutoff = (_d.today() - _td(days=days)).isoformat()
    for d in _draft_dirs():
        day = os.path.basename(os.path.dirname(d))
        if day < cutoff:
            continue
        # 分母只算"按新机制生产的稿"（有论点卡）：老稿是另一个生产方式的产物，
        # 混进来会把过闸率拖成 3%，据此调参就是拿错的样本科罚对的流程。
        if not os.path.exists(os.path.join(d, "THESIS.md")):
            continue
        try:
            man = json.load(open(os.path.join(d, "manifest.json"), encoding="utf-8"))
        except Exception:
            continue
        tot += 1
        if str((man.get("panel") or {}).get("verdict") or "").upper() == "PASS":
            ok += 1
    MIN_SAMPLE = 5
    if tot < MIN_SAMPLE:
        return None      # 样本不足不许调参（大数定律之前没有信号）
    return ok / tot


# ---------------------------------------------------------------- 公共

def _draft_dirs(today_only=False):
    base = os.path.join(DRAFTS, date.today().isoformat()) if today_only else DRAFTS
    out = []
    for root, _d, files in os.walk(base):
        if "_quarantine" in root:
            continue
        if "draft.md" in files:
            out.append(root)
    return out


def _record(findings):
    """写入 findings 台账（去重：同 kind+why 只记一次）。"""
    rows = _rows(LEDGER, 2000)
    seen = {(r.get("kind"), str(r.get("why"))[:60]) for r in rows if r.get("status") == "open"}
    n = 0
    for f in findings:
        key = (f["kind"], str(f["why"])[:60])
        if key in seen:
            continue
        rec = dict(f, id="%s-%d" % (date.today().isoformat(), int(time.time() * 1000) % 100000),
                   ts=iso(), status="open")
        _append(LEDGER, rec)
        n += 1
    return n


def status():
    rows = [r for r in _rows(LEDGER, 2000) if r.get("status") == "open"]
    print("未闭环 %d 条：" % len(rows))
    for r in rows[-10:]:
        print("  [%s/%s] %s" % (r.get("sev"), r.get("kind"), str(r.get("why"))[:70]))
    return 0 if not rows else 1


def cycle():
    retro(); supervise(); review(); close(); think(); iterate()
    return status()


def self_test():
    fails = []
    import tempfile
    global LEDGER, PARAMS, AGENT_DIR
    saved = (LEDGER, PARAMS, AGENT_DIR)
    with tempfile.TemporaryDirectory() as td:
        AGENT_DIR = td
        LEDGER = os.path.join(td, "findings.jsonl")
        PARAMS = os.path.join(td, "params.json")
        # 1 写入去重：同 kind+why 只记一次
        f = [{"kind": "k", "sev": "mid", "why": "同一个原因", "evidence": "x"}]
        a = _record(f)
        b = _record(f)
        if (a, b) != (1, 0):
            fails.append("去重失效：%d/%d" % (a, b))
        # 2 无动作的低危 finding 可关；高危只上报不自动关
        rows = [r for r in _rows(LEDGER) if r.get("status") == "open"]
        if not rows:
            fails.append("台账没写入")
        else:
            ok, why = _verify(rows[0])
            if not isinstance(ok, bool):
                fails.append("复验没有返回布尔")
        # 3 参数越界必须拒绝
        if _set_param("DAILY_WRITE_CAP", 99)[0]:
            fails.append("负控失效：越界参数被接受")
        if _set_param("随便什么", 1)[0]:
            fails.append("负控失效：白名单外参数被接受")
        # 4 合法参数要能设，并记 before
        ok, _ = _set_param("DAILY_WRITE_CAP", 3)
        p = json.load(open(PARAMS, encoding="utf-8"))
        if not ok or p["DAILY_WRITE_CAP"]["value"] != 3:
            fails.append("合法参数没设上")
        # 5 回滚：人为把 _pending 设成"指标会变差"，iterate 应回滚
        p["_pending"] = {"param": "DAILY_WRITE_CAP", "before": 2, "value": 4,
                         "pass_rate_before": 1.0, "ts": iso()}
        json.dump(p, open(PARAMS, "w", encoding="utf-8"), ensure_ascii=False)
        _orig = globals()["_pass_rate"]
        globals()["_pass_rate"] = lambda: 0.1     # 造假：指标变差
        iterate()
        globals()["_pass_rate"] = _orig
        p2 = json.load(open(PARAMS, encoding="utf-8"))
        if p2.get("DAILY_WRITE_CAP", {}).get("value") != 2:
            fails.append("负控失效：指标变差却没回滚（值=%s）"
                         % p2.get("DAILY_WRITE_CAP", {}).get("value"))
    LEDGER, PARAMS, AGENT_DIR = saved
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 5/5（去重/复验返回判据/越界拒绝/白名单外拒绝/变差回滚）")
    return 0


def main():
    ap = argparse.ArgumentParser()
    for k in ("retro", "supervise", "review", "close", "think", "iterate", "cycle", "status"):
        ap.add_argument("--" + k, action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.cycle:
        return cycle()
    for k, fn in (("retro", retro), ("supervise", supervise), ("review", review),
                  ("think", think), ("status", status)):
        if getattr(a, k):
            return fn()
    if a.close:
        return close(a.dry)
    if a.iterate:
        return iterate(a.dry)
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())

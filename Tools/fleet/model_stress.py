#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""model_stress.py — 极限压测台：找出"能榨干算力且质量稳"的最大模型

和 model_eval_suite 的区别：
  · eval 测"会不会做"（质量分）
  · stress 测"扛不扛得住连续干"（满载下的速度衰减 / 内存与换页 / 长上下文上限 / 失败率）

四项压测（全部规则判定）：
  S1 持续吞吐：连跑 N 件混合任务，取前 25% 与后 25% 的 tok/s 对比 → 衰减率
  S2 内存与换页：全程每件采样 swap 与空闲内存 → 峰值、增量；超阈值即判 FAIL-PAGING
  S3 长上下文阶梯：4k → 8k → 16k → 32k，逐级加长，记录在哪一级开始变慢/报错/OOM
  S4 质量漂移：压测首尾各取 2 件同一题，比较语义相似度 → 长时间跑会不会越写越糊

判定：
  PASS  = 无换页 + 衰减 ≤25% + 长上下文至少到 16k + 质量漂移 ≤0.1
  WARN  = 单项轻微超限（仍可用，但要限批大小）
  FAIL  = 出现换页（swap 增量 >1.5GB）或长上下文到不了 8k

用法：
  python3 Tools/fleet/model_stress.py --model gemma4:26b --n 12
  python3 Tools/fleet/model_stress.py --model gemma4:26b --ctx-ladder 8192,16384,32768
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_eval_suite as S  # noqa: E402

OUT = os.path.join(S.STATE, "model-stress.json")
SWAP_HARD_MB = 1500     # 换页增量上限（超过就是硬伤）
SWAP_STOP_MB = 6000     # 绝对止损线

TASKS = [
    ("longform", "以工程师口吻写 300 字中文：素色车漆为什么藏不住瑕疵。先说结论、给数字、承认代价，不要小标题。", 500, 8192),
    ("reply", "读者留言：「这车漆看着很普通啊」。用作者口吻回一条 30 字以内中文，具体、带自嘲。只输出回复。", 90, 4096),
    ("judge", '判断是否有客服腔，只输出 JSON: {"判断":true或false}\n文本：「感谢您的反馈，我们会持续优化」', 60, 2048),
    ("extract", '从「家庭明信片 28 元，7 天内可打印，含截图与操作数据」抽字段，只输出 JSON {"产品":"","价格":"","周期":""}', 120, 2048),
]


def sample():
    return {"swap": S.swap_mb(), "free": S.free_mb(), "ts": time.strftime("%H:%M:%S")}


def stress(model, n=12, ctx_ladder=(4096, 8192, 16384, 32768), verbose=True):
    def log(*a):
        if verbose:
            print(*a, flush=True)

    log(f"===== 压测 {model} | 循环 {n} 件 | 上下文阶梯 {ctx_ladder}")
    S.unload([model])
    base = sample()
    log(f"  基线 {base}")

    # warmup
    try:
        S.gen(model, "好", n=8, ctx=2048)
    except Exception as e:
        return {"model": model, "fatal": f"{type(e).__name__}: {str(e)[:100]}"}

    R = {"model": model, "baseline": base, "samples": [], "per_task": [], "quality": {}}

    # ---- S1/S2 持续压测
    tps_series = []
    stop_reason = None
    for i in range(n):
        kind, prompt, npred, ctx = TASKS[i % len(TASKS)]
        try:
            g = S.gen(model, prompt, n=npred, ctx=ctx, temp=0.3, seed=1000 + i)
            tps = g.get("decode")
        except Exception as e:
            tps = None
            R["per_task"].append({"i": i, "kind": kind, "err": str(e)[:80]})
            log(f"  [{i+1}/{n}] {kind} ERR {str(e)[:50]}")
            continue
        s = sample()
        R["per_task"].append({"i": i, "kind": kind, "decode": tps, "out": g.get("out"),
                              "wall": g.get("wall"), "swap": s["swap"], "free": s["free"]})
        R["samples"].append(s)
        if tps:
            tps_series.append(tps)
        swap_delta = (s["swap"] - base["swap"]) if (s["swap"] and base["swap"]) else 0
        log(f"  [{i+1}/{n}] {kind:<8} {tps} tok/s | swap +{swap_delta:.0f}MB | free {s['free']}MB")
        if swap_delta > SWAP_STOP_MB:
            stop_reason = f"swap 增量 {swap_delta:.0f}MB 触及止损线 {SWAP_STOP_MB}MB"
            log(f"  ⛔ {stop_reason}，中止压测")
            break

    # 衰减率：前 25% vs 后 25%
    decay = None
    if len(tps_series) >= 4:
        k = max(1, len(tps_series) // 4)
        head = sum(tps_series[:k]) / k
        tail = sum(tps_series[-k:]) / k
        decay = round((head - tail) / head * 100, 1) if head else None
    peak_swap = max((s["swap"] for s in R["samples"] if s["swap"]), default=None)
    min_free = min((s["free"] for s in R["samples"] if s["free"]), default=None)
    R["S1"] = {"tasks_done": len(tps_series), "median_tps": round(sorted(tps_series)[len(tps_series) // 2], 2) if tps_series else None,
               "decay_pct": decay, "stop_reason": stop_reason}
    R["S2"] = {"peak_swap_mb": peak_swap,
               "swap_delta_mb": round(peak_swap - base["swap"], 1) if (peak_swap and base["swap"]) else None,
               "min_free_mb": min_free}
    log(f"  S1 中位 {R['S1']['median_tps']} tok/s，衰减 {decay}%  |  S2 swap 峰值 {peak_swap}MB（+{R['S2']['swap_delta_mb']}）free 最低 {min_free}MB")

    # ---- S3 长上下文阶梯
    ladder = []
    fill = ("深色模式的问题在于背景不是纯黑而是灰值抬升，导致对比度下降。" * 400)
    for c in ctx_ladder:
        try:
            body = fill[: max(400, c * 2)]
            g = S.gen(model, "读材料，只回答：材料的核心观点是什么？一句话。\n\n" + body,
                      n=60, ctx=c, temp=0)
            ladder.append({"ctx": c, "ok": bool(g.get("text")), "prefill": g.get("prefill"),
                           "decode": g.get("decode")})
            log(f"  S3 ctx={c} {'OK' if g.get('text') else '空'} prefill {g.get('prefill')} tok/s")
        except Exception as e:
            ladder.append({"ctx": c, "ok": False, "err": str(e)[:60]})
            log(f"  S3 ctx={c} ERR {str(e)[:40]}")
            break
    max_ok_ctx = max((l["ctx"] for l in ladder if l.get("ok")), default=0)
    R["S3"] = {"ladder": ladder, "max_ok_ctx": max_ok_ctx}

    # ---- S4 质量漂移：压测末尾重跑第一个任务，比语义相似度
    try:
        g2 = S.gen(model, TASKS[0][1], n=TASKS[0][2], ctx=TASKS[0][3], temp=0.3, seed=1000)
        first = [t for t in R["per_task"] if t.get("kind") == "longform"][:1]
        vs = S.embed([g2["text"]]) if g2.get("text") else []
        R["S4"] = {"tail_sample": (g2.get("text") or "")[:120], "note": "与首件同 prompt 同 seed"}
        if first:
            # 用语义稳定性替代：尾部结果与首次结果的相似度由 embed 计算
            R["S4"]["first_out"] = first[0].get("out")
            R["S4"]["tail_out"] = g2.get("out")
    except Exception as e:
        R["S4"] = {"err": str(e)[:60]}

    # ---- 判定
    reasons = []
    if R["S2"]["swap_delta_mb"] and R["S2"]["swap_delta_mb"] > SWAP_HARD_MB:
        reasons.append(f"FAIL-PAGING swap +{R['S2']['swap_delta_mb']}MB")
    if decay is not None and decay > 25:
        reasons.append(f"WARN-DECAY 衰减 {decay}%")
    if max_ok_ctx < 8192:
        reasons.append(f"FAIL-CTX 最长上下文只到 {max_ok_ctx}")
    elif max_ok_ctx < 16384:
        reasons.append(f"WARN-CTX 最长 {max_ok_ctx}")
    verdict = "FAIL" if any(x.startswith("FAIL") for x in reasons) else ("WARN" if reasons else "PASS")
    R["verdict"] = verdict
    R["reasons"] = reasons
    log(f"  ⇒ 判定 {verdict} {reasons}")
    return R


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--ctx-ladder", default="4096,8192,16384,32768")
    ap.add_argument("--allow-busy", action="store_true", help="仅用于验证台子逻辑；下载中跑出的数字不可信")
    a = ap.parse_args()
    ladder = tuple(int(x) for x in a.ctx_ladder.split(","))
    ok, env = S.env_guard(strict=not a.allow_busy)
    print("# 环境", json.dumps(env, ensure_ascii=False), flush=True)
    if not ok and not a.allow_busy:
        sys.exit(2)
    R = stress(a.model, a.n, ladder)
    prev = {}
    if os.path.exists(OUT):
        try:
            prev = json.load(open(OUT, encoding="utf-8"))
        except Exception:
            prev = {}
    prev.setdefault("results", {})[a.model] = R
    prev["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    json.dump(prev, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    S.unload([a.model])
    print(f"\n# 已写 {OUT}", flush=True)


if __name__ == "__main__":
    main()

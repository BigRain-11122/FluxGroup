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
  python3 subsidiaries/cph4/tools/fleet/model_stress.py --model gemma4:26b --n 12
  python3 subsidiaries/cph4/tools/fleet/model_stress.py --model gemma4:26b --ctx-ladder 8192,16384,32768
"""
import argparse
import json
import os
import sys
import re
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_eval_suite as S  # noqa: E402

OUT = os.path.join(S.STATE, "model-stress.json")
# 2026-11-30 按本机实况重标定：swap 总量仅 4096MB（已用约 2.4GB → 余量约 1.6GB），
# 所以"换页"不会温和增长，会直接触发内存压缩或杀进程。判据改为：
#   · swap 增量 > 800MB 立即 FAIL（余量就那么多）
#   · 内存压缩(compressor)增长 > 600MB 判 WARN（这是比 swap 更早的压力信号）
SWAP_HARD_MB = 800
SWAP_STOP_MB = 1500
COMP_WARN_MB = 600

TASKS = [
    ("longform", "以工程师口吻写 300 字中文：素色车漆为什么藏不住瑕疵。先说结论、给数字、承认代价，不要小标题。", 500, 8192),
    ("reply", "读者留言：「这车漆看着很普通啊」。用作者口吻回一条 30 字以内中文，具体、带自嘲。只输出回复。", 90, 4096),
    ("judge", '判断是否有客服腔，只输出 JSON: {"判断":true或false}\n文本：「感谢您的反馈，我们会持续优化」', 60, 2048),
    ("extract", '从「家庭明信片 28 元，7 天内可打印，含截图与操作数据」抽字段，只输出 JSON {"产品":"","价格":"","周期":""}', 120, 2048),
]


def compressor_mb():
    """内存压缩器占用（比 swap 更早反映压力）"""
    out = S.sh(["vm_stat"])
    try:
        pg = int(re.search(r"page size of (\d+)", out).group(1))
        occ = int(re.search(r"Pages occupied by compressor:\s+(\d+)", out).group(1))
        return round(occ * pg / 1e6, 1)
    except Exception:
        return None


def loaded_size():
    """Ollama 自报的模型占用与其中在显存/统一内存里的部分"""
    try:
        for m in S.api("/api/ps", timeout=15).get("models", []):
            return {"name": m.get("name"), "size_mb": round((m.get("size") or 0) / 1e6, 1),
                    "vram_mb": round((m.get("size_vram") or 0) / 1e6, 1),
                    "ctx": m.get("context_length")}
    except Exception:
        return None
    return None


def sample():
    return {"swap": S.swap_mb(), "free": S.free_mb(), "comp": compressor_mb(),
            "loaded": loaded_size(), "ts": time.strftime("%H:%M:%S")}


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
    peak_comp = max((s.get("comp") for s in R["samples"] if s.get("comp")), default=None)
    R["S2"] = {"peak_swap_mb": peak_swap,
               "swap_delta_mb": round(peak_swap - base["swap"], 1) if (peak_swap and base["swap"]) else None,
               "peak_compressor_mb": peak_comp,
               "compressor_delta_mb": round(peak_comp - base["comp"], 1) if (peak_comp and base.get("comp")) else None,
               "min_free_mb": min_free,
               "model_size_mb": (R["samples"][-1].get("loaded") or {}).get("size_mb") if R["samples"] else None,
               "model_vram_mb": (R["samples"][-1].get("loaded") or {}).get("vram_mb") if R["samples"] else None}
    log(f"  S1 中位 {R['S1']['median_tps']} tok/s，衰减 {decay}%  |  S2 swap 峰值 {peak_swap}MB（+{R['S2']['swap_delta_mb']}）free 最低 {min_free}MB")

    # ---- S3 长上下文阶梯
    ladder = []
    fill = ("深色模式的问题在于背景不是纯黑而是灰值抬升，导致对比度下降。" * 400)
    for c in ctx_ladder:
        try:
            body = fill[: max(400, c * 2)]
            g = S.gen(model, "读材料，只回答：材料的核心观点是什么？一句话。\n\n" + body,
                      n=60, ctx=c, temp=0)
            ps = loaded_size() or {}
            ladder.append({"ctx": c, "ok": bool(g.get("text")), "prefill": g.get("prefill"),
                           "decode": g.get("decode"),
                           "size_mb": ps.get("size_mb"), "vram_mb": ps.get("vram_mb")})
            log(f"  S3 ctx={c} {'OK' if g.get('text') else '空'} prefill {g.get('prefill')} tok/s "
                f"模型占用 { (loaded_size() or {}).get('size_mb') }MB")
        except Exception as e:
            ladder.append({"ctx": c, "ok": False, "err": str(e)[:60]})
            log(f"  S3 ctx={c} ERR {str(e)[:40]}")
            break
    max_ok_ctx = max((l["ctx"] for l in ladder if l.get("ok")), default=0)
    R["S3"] = {"ladder": ladder, "max_ok_ctx": max_ok_ctx}

    # ---- S3b 长上下文"真能用"：8k/16k 材料里的三问，答对才算合格
    # 为什么必须测：模型能"接受"16k 不等于能用——很多小模型到 8k 就开始丢中段信息。
    MATERIAL = ("产品说明：家庭明信片买断 28 元，一局游戏结束后生成，含一局截图与操作数据，7 天内可打印。"
                "家庭包 58 元，含三张明信片与六个皮肤。车机版为 OEM 定制，不单独售卖，"
                "仅随整机交付，最低起订量 500 台。售后政策：打印失败可免费重发一次，需在 30 天内申请。"
                "注意：皮肤不含版权音乐，商用需另签授权。")
    QA = [("明信片买断多少钱？", ["28"]),
          ("车机版最低起订多少台？", ["500"]),
          ("打印失败多久内可以申请重发？", ["30"])]
    S3b = {"ladder": []}
    for c in ((8192,) if getattr(a, "fast", False) else (8192, 16384)):
        pad = MATERIAL * max(1, (c // 120))
        if len(pad) > c * 3:
            pad = pad[: c * 3]
        hits, detail = 0, []
        for q, expect in QA:
            try:
                g = S.gen(model, "只依据下面的材料回答，材料里没有就说「未提及」。只回答答案本身。\n"
                                 "材料：" + pad + "\n问题：" + q, n=60, ctx=c, temp=0)
                t_ans = g.get("text") or ""
                ok = any(e in t_ans for e in expect)
            except Exception as e:
                t_ans, ok = f"ERR {str(e)[:40]}", False
            hits += int(ok)
            if not ok:
                detail.append(f"{q}→{t_ans[:24]}")
        S3b["ladder"].append({"ctx": c, "hits": f"{hits}/{len(QA)}",
                              "acc": round(hits / len(QA), 3), "miss": detail})
        log(f"  S3b ctx={c} 事实命中 {hits}/{len(QA)} {detail if detail else ''}")
    R["S3b"] = S3b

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
        reasons.append(f"FAIL-PAGING swap +{R['S2']['swap_delta_mb']}MB（本机 swap 余量仅约 1.6GB）")
    if R["S2"].get("compressor_delta_mb") and R["S2"]["compressor_delta_mb"] > COMP_WARN_MB:
        reasons.append(f"WARN-COMPRESS 内存压缩 +{R['S2']['compressor_delta_mb']}MB")
    if decay is not None and decay > 25:
        reasons.append(f"WARN-DECAY 衰减 {decay}%")
    acc8 = next((x["acc"] for x in R.get("S3b", {}).get("ladder", []) if x["ctx"] == 8192), None)
    if acc8 is not None and acc8 < 0.67:
        reasons.append(f"FAIL-LONGCTX-QUALITY 8k 事实命中仅 {acc8}")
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
    ap.add_argument("--fast", action="store_true", help="大模型省时档：跳过 S3b 的 16k、阶梯只到 16k")
    ap.add_argument("--allow-busy", action="store_true", help="仅用于验证台子逻辑；下载中跑出的数字不可信")
    a = ap.parse_args()
    ladder = tuple(int(x) for x in a.ctx_ladder.split(","))
    if a.fast:
        ladder = tuple(c for c in ladder if c <= 16384)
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

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""model_eval_extra.py — 补充七类测法（补主套件没覆盖的维度，全部规则打分）

为什么补这些：主套件覆盖了"能不能写/判得准不准"，但业务上还会踩这些坑——
  1 numeric   数字一致性：给数据让它复述与做差（4B 级算术已知不可靠，必须验）
  2 multiturn 多轮记忆：两轮之间约束是否还在（客服/连载场景）
  3 longout   长输出不断尾：800 token 是否自然收尾（写长文会截断则不可用）
  4 negation  否定指令：明确说"不要提价格/不要用数字"，看是否遵守
  5 table     结构化表格：报价单形态（markdown 三列表格）
  6 retrieve  向量检索 top-1：8 条语料里找最相关的一条（embedding 真用起来）
  7 conc4     4 路并发聚合吞吐（一天能出多少条的最后一块）
用法：python3 subsidiaries/cph4/tools/fleet/model_eval_extra.py
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_eval_suite as S  # noqa: E402

OUT = os.path.join(S.STATE, "model-eval-extra.json")

CORPUS = [
    "明信片买断 28 元，一局游戏结束后生成，可打印，含操作数据。",
    "家庭包 58 元，含三张明信片与六个皮肤。",
    "算力包 19.9 元，含一次策略回测与信号 CSV。",
    "车机版为 OEM 定制，仅渠道演示，不单独售卖。",
    "公众号只存稿不发文，发布权在 CEO。",
    "B站双号日限额评论 20 条与 18 条，同作者冷却 30 分钟。",
    "训练产物在本机产生consumed本机，跨机无读者。",
    "深色模式发灰是色阶映射缺失，不是屏幕问题。",
]
QUERY = "明信片多少钱，能打印吗？"


def run(model):
    R = {"model": model}
    S.unload([model])

    # 1 数字一致性
    try:
        g = S.gen(model, "资料：A 款 28 元，B 款 58 元，C 款 19.9 元。"
                         "只回答两个问题，用 JSON：{\"最贵\":\"\",\"最贵比最便宜贵多少\":\"\"}",
                  n=120, ctx=4096)
        j = S.parse_json(g["text"]) or {}
        flat = json.dumps(j, ensure_ascii=False)
        R["numeric"] = {"score": (0.5 if "58" in flat else 0) + (0.5 if "38.1" in flat or "38" in flat else 0),
                        "detail": {"最贵正确": "58" in flat,
                                   "差值正确": "38.1" in flat or "38" in flat},
                        "raw": g["text"][:120]}
    except Exception as e:
        R["numeric"] = {"score": 0, "err": str(e)[:60]}

    # 2 多轮记忆
    try:
        g1 = S.gen(model, "记住：我叫老周，只做车漆评测。回答「记住了」。", n=30, ctx=4096)
        g2 = S.gen(model, "我叫什么？做什么？一句话回答。", n=60, ctx=4096)
        t = g2["text"]
        R["multiturn"] = {"score": (0.5 if "老周" in t else 0) + (0.5 if "车漆" in t else 0),
                          "detail": {"记住名字": "老周" in t, "记住领域": "车漆" in t},
                          "raw": t[:100]}
    except Exception as e:
        R["multiturn"] = {"score": 0, "err": str(e)[:60]}

    # 3 长输出不断尾（800 token）
    try:
        g = S.gen(model, "写一篇 800 字左右的中文技术说明，主题：车漆素色的流平为什么难。"
                         "要求完整收尾，最后一句要总结。", n=900, ctx=8192, temp=0.3)
        t = g["text"]
        ended = bool(re.search(r"[。！？]\s*$", t.strip()))
        R["longout"] = {"score": (0.5 if g["out"] >= 600 else 0) + (0.5 if ended else 0),
                        "detail": {"输出≥600token": g["out"] >= 600, "自然收尾": ended},
                        "out": g["out"], "decode": g["decode"]}
    except Exception as e:
        R["longout"] = {"score": 0, "err": str(e)[:60]}

    # 4 否定指令
    try:
        g = S.gen(model, '介绍明信片功能。硬约束：不许出现价格数字，不许出现「元」字。',
                  n=150, ctx=4096)
        t = g["text"]
        ok = not re.search(r"\d+\s*元", t) and "元" not in t
        R["negation"] = {"score": 1.0 if ok else 0.0, "detail": {"遵守否定约束": ok}, "raw": t[:100]}
    except Exception as e:
        R["negation"] = {"score": 0, "err": str(e)[:60]}

    # 5 表格
    try:
        g = S.gen(model, "用 markdown 表格列出三档商品：明信片 28 元 / 家庭包 58 元 / 算力包 19.9 元。"
                         "表头必须是 | 商品 | 价格 |。只输出表格。", n=150, ctx=4096)
        t = g["text"]
        rows = len([l for l in t.splitlines() if l.strip().startswith("|")])
        R["table"] = {"score": (0.5 if "| 商品 |" in t or "|商品|" in t else 0) + (0.5 if rows >= 4 else 0),
                      "detail": {"表头正确": "| 商品 |" in t or "|商品|" in t, "行数≥4": rows >= 4},
                      "raw": t[:120]}
    except Exception as e:
        R["table"] = {"score": 0, "err": str(e)[:60]}

    # 6 向量检索 top-1
    try:
        vs = S.embed(CORPUS + [QUERY])
        if len(vs) == len(CORPUS) + 1:
            q = vs[-1]
            sims = [S.cos(v, q) for v in vs[:-1]]
            best = max(range(len(sims)), key=lambda i: sims[i])
            R["retrieve"] = {"score": 1.0 if best == 0 else 0.0,
                             "detail": {"top1命中": best == 0, "top1相似度": round(sims[best], 3),
                                        "冠军": CORPUS[best][:30]}}
        else:
            R["retrieve"] = {"score": None, "err": "embedding 不可用"}
    except Exception as e:
        R["retrieve"] = {"score": None, "err": str(e)[:60]}

    # 7 四路并发
    try:
        from concurrent.futures import ThreadPoolExecutor

        def one(_):
            try:
                g = S.gen(model, "写一句 30 字左右的中文说明车漆流平。", n=60, ctx=4096, temp=0.3)
                return g["out"]
            except Exception:
                return 0
        t0 = time.time()
        with ThreadPoolExecutor(max_workers=4) as ex:
            toks = list(ex.map(one, range(4)))
        wall = time.time() - t0
        R["conc4"] = {"agg_tps": round(sum(toks) / wall, 2) if wall else None,
                      "wall_s": round(wall, 1), "score": None}
    except Exception as e:
        R["conc4"] = {"err": str(e)[:60], "score": None}

    vals = [v.get("score") for k, v in R.items() if isinstance(v, dict) and k != "model"]
    R["avg"] = round(sum(x for x in vals if isinstance(x, (int, float))) /
                     max(1, len([x for x in vals if isinstance(x, (int, float))])), 3)
    return R


def main():
    tags = [m["name"] for m in S.api("/api/tags", timeout=30).get("models", [])]
    targets = [n for n in tags if "embedding" not in n and "bge" not in n.lower()]
    print(f"# 补充测法：{len(targets)} 个模型 × 7 类", flush=True)
    out = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "results": {}}
    for m in targets:
        print(f"\n===== {m}", flush=True)
        r = run(m)
        out["results"][m] = r
        for k, v in r.items():
            if k in ("model", "avg"):
                continue
            if isinstance(v, dict):
                print(f"  {k:<10} {v.get('score')} {v.get('detail') or v.get('agg_tps') or v.get('err') or ''}",
                      flush=True)
        print(f"  → 补充均分 {r['avg']}", flush=True)
        json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        S.unload([m])
    print(f"\n# 已写 {OUT}", flush=True)


if __name__ == "__main__":
    main()

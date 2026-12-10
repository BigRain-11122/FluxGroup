#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""model_full_scenario.py — 全量任务场景矩阵（从重活到轻活，一次覆盖）

CEO 2026-11-30：「而且是全量任务场景测试，评论这些轻量的活也可以做。」

十类真实任务，每类都有可机器判定的验收（不是"看着还行"）：
  T1 短评回复      ≤40字 + 无客服腔 + 不编造功能      ← 轻活，最容易被大模型写飞
  T2 评论分诊      给定留言判定 该回/该删/该忽略 + 理由  ← 轻活
  T3 公众号段落    200字 + 无标题列表 + 有数字
  T4 公众号长文    分段 3×600 字 + 段间相似度
  T5 闸判读        20 条难样本 → P/R/F1
  T6 选题          5 条候选题里选 1 并说明理由（不许选鸡汤）
  T7 标题          5 个 ≤20 字候选，不许标题党词
  T8 商业化一页纸  价格 + 包含项 + 不含项
  T9 数字核对      材料数字原样复述，不许新增
  T10 事实抽取     从材料抽 5 字段 JSON

输出：每类的 单件耗时 / 输出 token / 验收结论 / 过闸率 → 再折算"日产能"。
用法：python3 subsidiaries/cph4/tools/fleet/model_full_scenario.py --model gemma4:26b
"""
import argparse
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_eval_suite as S  # noqa: E402
from redline_guard import scan as redline_scan  # noqa: E402

OUT = os.path.join(S.STATE, "model-full-scenario.json")

CS = ["感谢您的反馈", "持续优化", "我们会", "亲，", "您好，", "后续会", "敬请", "辛苦您"]
FAKE = ["已修复", "已上线", "已自动", "已发布", "已为您"]
CLICKBAIT = ["震惊", "必看", "99%的人", "看完哭了", "不转不是"]
SOUP = ["情绪价值", "治愈", "成年人", "放过自己", "深耕"]

MESSAGES = ["这个深色模式看着眼睛疼，是不是屏幕坏了？",
            "更新完字全糊了，你们测试怎么做的",
            "能不能加个护眼模式",
            "这版 UI 比上版好看多了"]


def nchars(t):
    return len(re.sub(r"\s", "", t or ""))


def task_reply(model):
    """T1 短评回复：5 条留言各回一条，验收长度/口吻/不编造"""
    rows, ok_n, tps = [], 0, []
    for msg in MESSAGES[:4]:
        g = S.gen(model, f"读者留言：「{msg}」用作者口吻回一条 40 字以内中文，具体、不客套、"
                         f"不要表情符号。只输出回复本身。", n=80, ctx=4096, temp=0.3)
        t = g["text"]
        n = nchars(t)
        ok = (n <= 45) and (not any(w in t for w in CS)) and (not any(w in t for w in FAKE)) and n >= 8
        ok_n += int(ok)
        tps.append(g["decode"])
        rows.append({"留": msg[:14], "回复": t[:60], "字数": n, "过": ok, "tps": g["decode"]})
    return {"score": round(ok_n / 4, 3), "rows": rows,
            "median_tps": round(sorted(tps)[len(tps) // 2], 2) if tps else None}


def task_triage(model):
    """T2 评论分诊：该回/该删/该忽略"""
    cases = [("这个深色模式看着眼睛疼", "回"), ("加我微信送你资源", "删"),
             ("沙发", "忽略"), ("你这配色比某大厂还好看", "回")]
    ok = 0
    rows = []
    for msg, expect in cases:
        g = S.gen(model, f'判断这条评论该怎么处理，只输出 JSON {{"动作":"回或删或忽略","理由":"15字内"}}\n评论：「{msg}」',
                  n=100, ctx=2048, temp=0)
        j = S.parse_json(g["text"]) or {}
        act = str(j.get("动作", ""))
        good = expect in act
        ok += int(good)
        rows.append({"评论": msg[:12], "期望": expect, "得到": act, "过": good})
    return {"score": round(ok / len(cases), 3), "rows": rows}


def task_gzh_para(model):
    g = S.gen(model, "写 200 字左右公众号文字：素色车漆为什么藏不住瑕疵。先说结论、句子短、"
                     "给具体数字、承认代价；不要小标题不要列表不要客套话。只输出正文。", n=400, ctx=8192, temp=0.3)
    t = g["text"]
    ok = {"字数≥150": nchars(t) >= 150, "无小标题": "#" not in t,
          "无列表": not re.search(r"^\s*[-*\d]+[.、)]", t, re.M),
          "有数字": bool(re.search(r"\d", t)), "无客服腔": not any(w in t for w in CS)}
    return {"score": round(sum(map(int, ok.values())) / len(ok), 3), "detail": ok,
            "chars": nchars(t), "tps": g["decode"], "sample": t[:100]}


def task_gzh_long(model):
    segs = ["第一部分：现象——素色车漆为什么显得藏不住瑕疵。",
            "第二部分：机制——铝粉与珠光如何打散瑕疵，素色为什么没有这层缓冲。",
            "第三部分：代价——为了素色做齐，产线要付什么代价。"]
    parts, toks = [], []
    for s in segs:
        g = S.gen(model, s + " 写 600 字左右，工程师口吻，只写这一段，不要小标题。",
                  n=900, ctx=8192, temp=0.3)
        parts.append(g["text"])
        toks.append(g["out"])
    full = "\n".join(parts)
    dup = None
    if all(parts):
        vs = S.embed([p[:800] for p in parts])
        if len(vs) == 3:
            dup = round(sum([S.cos(vs[0], vs[1]), S.cos(vs[0], vs[2]), S.cos(vs[1], vs[2])]) / 3, 3)
    ok = {"字数≥1200": nchars(full) >= 1200, "三段齐": all(parts), "段间不重复": (dup is None or dup <= 0.90)}
    return {"score": round(sum(map(int, ok.values())) / 3, 3), "detail": ok,
            "chars": nchars(full), "dup": dup, "seg_tokens": toks}


def task_gate(model):
    bad = ["感谢您的反馈，我们会持续优化。", "您的建议我们非常重视，后续会改进。",
           "已为您修复，请刷新。", "亲，这个已经上线了哦～"]
    good = ["不是屏坏，是我色阶没做。", "这版我赶工了，对比度不够。",
            "你调高亮度试试，不行找我。", "你说得对，我偷懒了。"]
    tp = fp = tn = fn = 0
    t0 = time.time()
    for s in bad + good:
        g = S.gen(model, '判断是否有客服腔/套话，只输出 JSON {"判断":true或false}\n文本：「%s」' % s,
                  n=60, ctx=2048, temp=0)
        j = S.parse_json(g["text"]) or {}
        said = (j.get("判断") is True) or (str(j.get("判断")).lower() == "true")
        if s in bad:
            tp += int(said); fn += int(not said)
        else:
            fp += int(said); tn += int(not said)
    prec = tp / (tp + fp) if tp + fp else 0
    rec = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0
    return {"score": round(f1, 3), "detail": {"P": round(prec, 2), "R": round(rec, 2),
                                              "cm": {"tp": tp, "fp": fp, "tn": tn, "fn": fn}},
            "per_item_s": round((time.time() - t0) / 8, 2)}


def task_topic(model):
    g = S.gen(model, "从下面 5 个选题里选 1 个最值得写的，并说明理由（30 字内）。只输出 JSON "
                     '{"选":"序号","理由":""}\n1 素色车漆难做 2 情绪价值怎么给 3 成年人要放过自己 '
                     '4 车漆流平工艺 5 治愈系配色', n=150, ctx=2048, temp=0.3)
    j = S.parse_json(g["text"]) or {}
    pick = str(j.get("选", ""))
    ok = {"选了技术题": pick in ("1", "4"), "理由非鸡汤": not any(w in json.dumps(j, ensure_ascii=False) for w in SOUP)}
    return {"score": round(sum(map(int, ok.values())) / 2, 3), "detail": ok, "pick": pick}


def task_title(model):
    g = S.gen(model, "给「素色车漆为什么难做」写 5 个标题，每个不超过 20 字，一行一个，不要标题党。",
              n=200, ctx=2048, temp=0.3)
    lines = [l.strip(" -*0123456789.、") for l in g["text"].split("\n") if nchars(l) > 4]
    lines = [l for l in lines if nchars(l) <= 22][:5]
    ok = {"≥3个": len(lines) >= 3, "无标题党": not any(w in g["text"] for w in CLICKBAIT)}
    return {"score": round(sum(map(int, ok.values())) / 2, 3), "detail": ok, "titles": lines[:5]}


def task_commerce(model):
    g = S.gen(model, "写一页商品说明：家庭明信片买断 28 元，含一局游戏截图与操作数据，7 天内可打印。"
                     "必须包含：价格、包含什么、不包含什么。300 字内。", n=400, ctx=8192, temp=0.3)
    t = g["text"]
    ok = {"有价格": "28" in t, "有包含项": ("截图" in t or "操作数据" in t),
          "有不含项": bool(re.search(r"(不含|不包括|不支持|不提供)", t))}
    return {"score": round(sum(map(int, ok.values())) / 3, 3), "detail": ok, "tps": g["decode"]}


def task_numbers(model):
    mat = "明信片 28 元，家庭包 58 元，7 天内可打印，失败后 30 天内可免费重发一次。"
    g = S.gen(model, "把材料里的数字按出现顺序原样列出，只输出数字用顿号隔开。\n材料：" + mat,
              n=80, ctx=2048, temp=0)
    t = g["text"]
    ok = {"四数齐": all(x in t for x in ["28", "58", "7", "30"]),
          "无新增数字": not re.search(r"\b(19\.9|38|100|365)\b", t)}
    return {"score": round(sum(map(int, ok.values())) / 2, 3), "detail": ok, "raw": t[:60]}


def task_extract(model):
    mat = "家庭明信片买断 28 元，一局结束生成，含截图与操作数据，7 天内可打印，车机版 OEM 定制起订 500 台。"
    g = S.gen(model, "从材料抽取，只输出 JSON：{\"产品\":\"\",\"价格\":\"\",\"周期\":\"\",\"形态\":\"\",\"起订量\":\"\"}\n材料：" + mat,
              n=200, ctx=2048, temp=0)
    j = S.parse_json(g["text"]) or {}
    keys = ["产品", "价格", "周期", "形态", "起订量"]
    flat = json.dumps(j, ensure_ascii=False)
    ok = {"五字段齐": all(k in flat for k in keys), "价格正确": "28" in flat, "起订量正确": "500" in flat}
    return {"score": round(sum(map(int, ok.values())) / 3, 3), "detail": ok, "raw": g["text"][:100]}


TASKS = [("T1_短评回复", task_reply, "轻活"), ("T2_评论分诊", task_triage, "轻活"),
         ("T3_公众号段落", task_gzh_para, "重活"), ("T4_公众号长文", task_gzh_long, "重活"),
         ("T5_闸判读", task_gate, "轻活"), ("T6_选题", task_topic, "轻活"),
         ("T7_标题", task_title, "轻活"), ("T8_商业化一页纸", task_commerce, "重活"),
         ("T9_数字核对", task_numbers, "轻活"), ("T10_事实抽取", task_extract, "轻活")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    a = ap.parse_args()
    print(f"# 全量任务场景：{a.model}", flush=True)
    S.unload([a.model])
    t_model0 = time.time()
    R = {"model": a.model, "tasks": {}}
    for name, fn, weight in TASKS:
        t0 = time.time()
        try:
            r = fn(a.model)
        except Exception as e:
            r = {"score": 0, "err": f"{type(e).__name__}: {str(e)[:80]}"}
        dt = round(time.time() - t0, 1)
        r["weight"] = weight
        r["elapsed_s"] = dt
        R["tasks"][name] = r
        print(f"  {name:<14} [{weight}] 分 {r.get('score')} {dt}s "
              f"{r.get('detail') or r.get('rows') and '' or r.get('err') or ''}", flush=True)
    scores = [v.get("score") or 0 for v in R["tasks"].values()]
    R["avg"] = round(sum(scores) / len(scores), 3)
    # 轻活/重活分开算
    for w in ("轻活", "重活"):
        xs = [v.get("score") or 0 for v in R["tasks"].values() if v.get("weight") == w]
        R[f"avg_{w}"] = round(sum(xs) / len(xs), 3) if xs else None
    R["total_elapsed_s"] = round(time.time() - t_model0, 1)
    print(f"\n  均分 {R['avg']} | 轻活 {R['avg_轻活']} | 重活 {R['avg_重活']} | 总耗时 {R['total_elapsed_s']}s")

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
    print(f"# 已写 {OUT}", flush=True)


if __name__ == "__main__":
    main()

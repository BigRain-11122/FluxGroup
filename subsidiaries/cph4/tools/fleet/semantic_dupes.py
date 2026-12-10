#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""semantic_dupes.py - 用向量相似度找"同一件事被派了两张卡"。

为什么不用大模型（2026-11-03 本机实测，同一批 20 对真卡）：
    qwen3:4b-instruct   召回 2/10 · 特异 10/10 · 0.45s/对
    qwen3.5:4b          召回 4/10 · 特异 10/10 · 0.70s/对
    nomic-embed-text    召回 9/10 · 特异 10/10 · 0.08s/对
小模型在这类"是不是同一件事"的判断上倾向一律答"不同"，召回崩掉；
向量法又快又准，所以语义去重交给 embedding，不交给生成模型。

用法：
    python3 subsidiaries/cph4/tools/fleet/semantic_dupes.py            # 扫队列，打印相似组
    python3 subsidiaries/cph4/tools/fleet/semantic_dupes.py --th 0.70  # 提高阈值（更保守）
退出码：0 = 扫完（有无重复都算成功），1 = 连不上 embedding 服务
"""
import argparse
import re
import json
import os
import sys
import urllib.request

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
QUEUE = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "PRODUCTION-QUEUE.jsonl")
URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("EMBED_MODEL") or "qwen3-embedding:0.6b"
# 2026-11-03 换模型实测（80 对同活复派 / 80 对随机，同一队列标题）：
#   nomic-embed-text  正例均值 .964 负例 .584 间隔 .380｜假阳性<=2% 时阈值 .85
#   qwen3-embedding   正例均值 .977 负例 .391 间隔 .586｜假阳性<=2% 时阈值 .72
# 间隔大 54%，且真实队列上的假聚（MV 交付闸 vs 音色数据集）不再发生，真重复三例仍全中
# （.953/.939/.830）。所以默认换成 qwen3-embedding:0.6b。
DEFAULT_TH = 0.72
# 挡活用的阈值必须比"报告用"更保守：误杀丢真活，漏判只是多跑一张卡。
# 该模型负例均值 .391、正例均值 .977，取 .80 时误杀概率极低而真重复仍全抓。
DEFAULT_BLOCK_TH = float(os.environ.get("DUP_SEMANTIC_TH", "0.80"))


_EMBED_DOWN = False


def embed(text):
    """取嵌入向量。超时 5 秒 + 熔断：一次失败后本进程不再尝试。

    2026-11-05 实测：派单曾卡 2 分钟以上——原因是这里 timeout=60，而 Ollama 正在
    跑生成（GPU 占用 90%），每张候选卡都等满 60 秒，8 张就是 8 分钟。
    判重是"锦上添花"，绝不能拖住派单：失败即放行（返回 None 视为不重复）。
    """
    global _EMBED_DOWN
    if _EMBED_DOWN:
        raise RuntimeError("embedding-down (circuit open)")
    # 2026-11-05 优先级：派单判重属主控职责，必须走 local_model 正门——
    # 它会打"本机让路"信号，让机队借模型的请求排队，主控不被自己机队挡住。
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import local_model as _lm
        return _lm.embed(text, cls="master", model=MODEL, timeout=5, why="dispatch-dedupe")
    except Exception:
        _EMBED_DOWN = True
        raise


def cos(a, b):
    s = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    return s / (na * nb) if na and nb else 0.0


def duplicate_of(title, live, th=None):
    """判断 title 是否与某个在办卡语义重复；返回 (id, score) 或 None。

    供 backlog_fill 在把卡提成 OPEN 之前调用。三条硬约束：
      1) 失败即放行——嵌入服务不可用、超时、返回畸形一律返回 None，
         绝不因为"判重工具坏了"把真活挡在门外；
      2) 阈值偏保守（默认 0.75），误杀会丢真活，漏判只是多跑一张卡；
      3) 在办卡只比前 60 张，避免一轮几百次嵌入把主控脉拖慢。
    """
    th = DEFAULT_BLOCK_TH if th is None else th
    if not title or not live:
        return None
    try:
        v = embed(re.sub(r"^\s*\[[^\]]*\]\s*", "", title))
    except Exception:
        return None
    best = None
    for cid, ctitle in list(live)[:60]:
        if not ctitle:
            continue
        try:
            cv = embed(re.sub(r"^\s*\[[^\]]*\]\s*", "", ctitle))
        except Exception:
            continue
        s = cos(v, cv)
        if s >= th and (best is None or s > best[1]):
            best = (cid, round(s, 3))
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--th", type=float, default=DEFAULT_TH)
    ap.add_argument("--json", default="")
    a = ap.parse_args()

    rows = []
    if os.path.exists(QUEUE):
        for ln in open(QUEUE, encoding="utf-8"):
            ln = ln.strip()
            if not ln:
                continue
            try:
                r = json.loads(ln)
            except Exception:
                continue
            if r.get("title"):
                rows.append(r)
    if len(rows) < 2:
        print("SEMANTIC-DUPES rows=%d groups=0" % len(rows))
        return 0

    try:
        vecs, meta = [], []
        for r in rows:
            try:
                # 工序化标题带 "[线名（工序链）] " 前缀，模板化文本会把不同线的卡拉到
                # 同一个相似簇（实测 0.64 阈值下把配音质检和回测并成一堆）。先剥前缀。
                t = re.sub(r"^\s*\[[^\]]*\]\s*", "", r["title"])
                vecs.append(embed(t))
                meta.append(r)
            except Exception as e:
                print("skip %s (%s)" % (r.get("id"), str(e)[:60]))
    except Exception as e:
        print("FAIL embedding service: %s" % e)
        return 1

    # 只比较状态未了结的卡，避免把"历史重复"当成本轮问题
    live = [i for i, r in enumerate(meta) if r.get("state") in ("OPEN", "RUNNING", "READY")]
    groups, seen = [], set()
    for i in live:
        g = [i]
        for j in live:
            if j <= i or j in seen:
                continue
            if cos(vecs[i], vecs[j]) >= a.th:
                g.append(j)
        if len(g) > 1:
            for k in g:
                seen.add(k)
            groups.append(g)

    print("SEMANTIC-DUPES rows=%d live=%d groups=%d th=%.2f"
          % (len(rows), len(live), len(groups), a.th))
    out = []
    for g in groups:
        print("- 可能同一件事（%d 张）：" % len(g))
        for k in g:
            r = meta[k]
            print("    %-34s %-9s %s" % (r.get("id"), r.get("state"), (r.get("title") or "")[:52]))
            out.append({"id": r.get("id"), "title": r.get("title"), "state": r.get("state")})
    if a.json:
        json.dump({"groups": [[meta[k]["id"] for k in g] for g in groups]},
                  open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())

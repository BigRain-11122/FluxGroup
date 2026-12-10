#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""digest_agent.py - the aggregator the fleet was missing.

Every seat already drops receipts, but nobody merged them: the CEO had to read six files to
learn one thing. This reads the day's facts (queue counts, receipts, supervisor verdict,
deadline lines) and asks the local 4B for a five-line synthesis - facts only, no invention,
no new work.

Cached by content hash, so an unchanged fleet costs zero model time.
"""
import hashlib, json, os, sys
from datetime import datetime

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
F = os.path.join(ROOT, "subsidiaries", "cph4", "fleet")
OUT = os.path.join(F, "dispatcher", "DIGEST.md")
CACHE = os.path.join(F, "dispatcher", "digest-cache.json")
try:
    from model_policy import resident as _resident
    MODEL = _resident()
except Exception:
    MODEL = "qwen3:4b-instruct"


def jl(p):
    out = []
    if os.path.exists(p):
        for ln in open(p, encoding="utf-8"):
            ln = ln.strip()
            if ln:
                try:
                    out.append(json.loads(ln))
                except Exception:
                    pass
    return out


def facts():
    q = jl(os.path.join(F, "PRODUCTION-QUEUE.jsonl"))
    by = {}
    for r in q:
        _st = r.get("state") or "UNKNOWN"     # 坏行(null)显式记 UNKNOWN，不静默丢弃
        by[_st] = by.get(_st, 0) + 1
    rec = os.path.join(F, "queue-receipts")
    today = datetime.now().strftime("%Y%m%d")
    new = sorted(f for f in os.listdir(rec) if f.endswith((".md", ".json"))
                 and datetime.fromtimestamp(os.path.getmtime(os.path.join(rec, f))).strftime("%Y%m%d") == today)
    sup = ""
    p = os.path.join(F, "dispatcher", "SUPERVISOR.md")
    if os.path.exists(p):
        sup = "\n".join(open(p, encoding="utf-8").read().splitlines()[:8])
    dl = ""
    p = os.path.join(F, "dispatcher", "DEADLINES.md")
    if os.path.exists(p):
        dl = "\n".join(open(p, encoding="utf-8").read().splitlines()[:8])
    return by, new, sup, dl


def main():
    by, new, sup, dl = facts()
    blob = json.dumps([by, new[:40], sup, dl], ensure_ascii=False)
    h = hashlib.sha256(blob.encode()).hexdigest()[:16]
    cache = {}
    if os.path.exists(CACHE):
        try:
            cache = json.load(open(CACHE, encoding="utf-8"))
        except Exception:
            cache = {}
    if cache.get("hash") == h and cache.get("text"):
        text = cache["text"]
    else:
        prompt = ("你是机队汇总席。只依据下面的事实写 5 行中文结论，每行<=40字："
                  "①今天产出了什么 ②哪里卡住 ③下一步谁该动 ④方向是否对齐 ⑤风险一句。"
                  "不得编造事实、命令、文件名。\n\n事实：\n" + blob[:3000])
        # 一屏汇总是主控职责：走 local_model 正门，机队借模型的请求要为它让路。
        import sys as _sys
        _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        try:
            import local_model as _lm
            text = _lm.generate(prompt, cls="master", model=MODEL, timeout=180,
                                keep_alive="5m", why="master-digest")
        except Exception as e:
            print("[digest] model unavailable:", str(e)[:120])
            text = ""
        if text:
            json.dump({"hash": h, "text": text}, open(CACHE, "w", encoding="utf-8"),
                      ensure_ascii=False)
    body = ["# 一屏汇总 %s" % datetime.now().strftime("%Y-%m-%d %H:%M"), "",
            # 队列里有 state=null 的坏行（实测 3 条）：直接 sorted() 会拿 None 与 str 比较
            # 抛 TypeError，本阶段就每轮 rc=1 白跑。这里把 None 归一成 UNKNOWN 再按字符串排，
            # 坏行要显式可见（UNKNOWN=3 是真账），不许悄悄丢掉。
            "队列 " + " ".join("%s=%d" % (k, v) for k, v in
                              sorted(by.items(), key=lambda kv: str(kv[0]))),
            "今日新回执 %d 份" % len(new), "", text or "- 本次未生成（模型不可用）",
            "", "---", "*汇总席 bm-m · 4B · 只读事实*"]
    open(OUT, "w", encoding="utf-8").write("\n".join(body) + "\n")
    print("[digest] receipts=%d cached=%s" % (len(new), cache.get("hash") == h))
    return 0


if __name__ == "__main__":
    sys.exit(main())

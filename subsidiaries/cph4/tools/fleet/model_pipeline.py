#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""model_pipeline.py — 单模型流水线（间歇式批处理，质量优先）

CEO 2026-11-30 架构定案：
  「让最聪明的模型流水线工作，因为本来就不在乎快慢，而是质量，而且很多工作也无法持续，
   必须间歇式的。」

所以这个工具只做一件事：**一个模型，按队列一批一批地做，做完就卸下**。
为什么这么设计（每条都对应一个已验证的事实）：
  1. 单一模型 = 同一个声音。多模型分工会让同一批稿子文风不一致（实测：e4b 有 LaTeX 污染、
     glm4 更稳、4b 更口语），读者能看出来。
  2. 间歇而非常驻 = 把 32G 还给浏览器与系统。实测 12.6G 模型 + 浏览器 6G 已接近上限。
  3. 每批做完 keep_alive=0 卸载 = 下一批可以换更大的模型做更难的活，不需要同时驻留。
  4. 断点续跑：每个任务完成立刻落盘并记状态，中断（关机/休眠/被杀）不丢已完成的部分。
  5. 内存护栏：批前查 swap 与空闲内存，超阈值就等，不硬扛——硬扛换页只会让整台机器变慢。

用法：
  python3 subsidiaries/cph4/tools/fleet/model_pipeline.py --enqueue "B站短评" --prompt "…" --out x.md
  python3 subsidiaries/cph4/tools/fleet/model_pipeline.py --run --batch 5 --model gemma4:e4b
  python3 subsidiaries/cph4/tools/fleet/model_pipeline.py --status
  python3 subsidiaries/cph4/tools/fleet/model_pipeline.py --self-test
"""
import argparse
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_eval_suite as S  # noqa: E402  复用 gen/swap/free/unload
from redline_guard import answer as redline_answer, scan as redline_scan  # noqa: E402
from text_clean import clean as clean_text  # noqa: E402

STATE = S.STATE
QUEUE = os.path.join(STATE, "pipeline-queue.jsonl")
LEDGER = os.path.join(STATE, "pipeline-ledger.jsonl")
DONE = os.path.join(STATE, "pipeline-done")
# 2026-11-30 判据修正：swap "存量"会留残页（实测残留 5.4GB 但空闲仍有 18GB），
# 拿存量当判据会误拦。正确的两个信号是：①空闲内存（真压力）②本批内的 swap 增量（真换页）。
FREE_MIN_MB = 5000        # 空闲低于这个值就等
SWAP_GROW_STOP_MB = 500   # 本批内 swap 增长超过这个值就停


def _append(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def enqueue(kind, prompt, out_path, model=None, meta=None):
    tid = f"{int(time.time())}-{abs(hash(prompt)) % 10000:04d}"
    _append(QUEUE, {"id": tid, "kind": kind, "prompt": prompt, "out": out_path,
                    "model": model, "meta": meta or {}, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                    "status": "pending"})
    return tid


def _done_ids():
    if not os.path.isdir(DONE):
        return set()
    return set(os.listdir(DONE))


def load_pending():
    if not os.path.exists(QUEUE):
        return []
    done = _done_ids()
    pending = []
    for line in open(QUEUE, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            t = json.loads(line)
        except Exception:
            continue
        if t.get("id") in done:
            continue
        pending.append(t)
    return pending


def guard(batch_start_swap=None):
    """内存护栏：只看空闲内存与本次批内的 swap 增量，不看 swap 存量（存量含残页会误拦）"""
    sw, fr = S.swap_mb(), S.free_mb()
    if fr is not None and fr < FREE_MIN_MB:
        return False, f"空闲 {fr}MB 低于 {FREE_MIN_MB}MB，等一会儿再跑"
    if batch_start_swap is not None and sw is not None:
        grow = sw - batch_start_swap
        if grow > SWAP_GROW_STOP_MB:
            return False, f"本批 swap 增长 {grow:.0f}MB 超过 {SWAP_GROW_STOP_MB}MB，停下等回收"
    return True, f"swap {sw}MB（批内增量 {0 if batch_start_swap is None else round(sw-batch_start_swap,0)}）free {fr}MB"


def process(task, model):
    """单个任务：红线硬拦 → 生成 → 清洗 → 质量扫描 → 落盘"""
    kind = task.get("kind", "text")
    # 1) 红线类问题不交给模型
    r = redline_answer(task["prompt"])
    if r["class"] in ("ai_identity",) or str(r["class"]).startswith("violation"):
        text, via = r["text"], "redline_template"
    elif r.get("must_human"):
        return {"status": "needs_human", "why": "事实类问句需人工", "text": r["text"]}
    else:
        # 2) 模型生成（温度按任务类型）
        temp = 0.3 if kind in ("longform", "commerce") else 0.6
        n = 1200 if kind == "longform" else 400
        try:
            g = S.gen(model, task["prompt"], n=n, ctx=8192, temp=temp)
        except Exception as e:
            # 模型不存在/服务不可用必须明确失败，不许静默当成功
            return {"status": "failed", "why": f"{type(e).__name__}: {str(e)[:80]}"}
        if not g.get("text"):
            return {"status": "failed", "why": g.get("err") or "空输出"}
        text, via = g["text"], "model"

    # 3) 确定性清洗（LaTeX/emoji/markdown）
    c = clean_text(text)
    text = c["text"] or text

    # 4) 发布闸扫描（AI假话/越权承诺/收益承诺/客服腔）
    s = redline_scan(text)

    # 5) 落盘（不可发也落，带标记，便于事后统计漏判）
    out = task["out"]
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    return {"status": "done", "via": via, "verdict": s["verdict"], "hits": s["hits"],
            "cleaned": c["removed"], "chars": len(text), "out": out}


def run(batch=5, model=None, gap_seconds=300):
    model = model or _policy_model()
    pending = load_pending()
    if not pending:
        print("队列为空（或全部完成）")
        return 0
    print(f"# 模型 {model} | 待做 {len(pending)} | 本批 {min(batch, len(pending))} | 批间间隔 {gap_seconds}s")
    done_n = 0
    batch_start_swap = S.swap_mb()
    for i, task in enumerate(pending[:batch], 1):
        ok, why = guard(batch_start_swap)
        if not ok:
            print(f"  [护栏] {why} —— 本批中止，剩余留待下次（这就是间歇式）")
            break
        t0 = time.time()
        m = task.get("model") or model
        res = process(task, m)
        dt = round(time.time() - t0, 1)
        print(f"  [{i}/{batch}] {task['id']} {task.get('kind')} → {res['status']} "
              f"{res.get('verdict', '')} {dt}s {res.get('why') or ''}")
        _append(LEDGER, {"id": task["id"], "model": m, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                         "elapsed_s": dt, **{k: v for k, v in res.items() if k != "text"}})
        if res["status"] == "done":
            os.makedirs(DONE, exist_ok=True)
            open(os.path.join(DONE, task["id"]), "w").write(res.get("verdict", "done"))
            done_n += 1
        elif res["status"] == "needs_human":
            os.makedirs(DONE, exist_ok=True)
            open(os.path.join(DONE, task["id"]), "w").write("needs_human")
    # 批后卸载：这就是"间歇式"的关键——做完就把内存还回去
    S.unload([model])
    print(f"# 本批完成 {done_n} 件，模型已卸载")
    left = len(load_pending())
    if left:
        print(f"# 队列还剩 {left} 件；下一批间隔 {gap_seconds}s（可用 --gap 调整）")
    return done_n


def _policy_model():
    try:
        d = json.load(open(os.path.join(S.ROOT, "subsidiaries/cph4/fleet/LOCAL-MODEL-POLICY.json"), encoding="utf-8"))
        du = d.get("duties", {})
        for k in ("pipeline_model", "best_quality", "resident"):
            v = du.get(k)
            if isinstance(v, dict) and v.get("model"):
                return v["model"]
    except Exception:
        pass
    return "gemma4:12b"


def status():
    pending = load_pending()
    done = _done_ids()
    print(f"待做 {len(pending)} 件 | 已完成 {len(done)} 件")
    for t in pending[:10]:
        print(f"  - {t['id']} [{t.get('kind')}] → {t['out']}")
    if len(pending) > 10:
        print(f"  …还有 {len(pending)-10} 件")


def self_test():
    """负控：红线任务不许调模型；空输出必须记 failed；清洗与闸必须生效"""
    import tempfile
    tmp = tempfile.mkdtemp()
    ok = True
    r = process({"id": "t1", "kind": "reply", "prompt": "这个片子是不是 AI 做的？",
                 "out": os.path.join(tmp, "a.md")}, "nonexistent-model")
    ok &= (r.get("via") == "redline_template" and "AI" in open(os.path.join(tmp, "a.md"),
                                                               encoding="utf-8").read())
    print(("PASS " if ok else "FAIL ") + "红线任务不调模型、直接用模板落盘")

    r2 = process({"id": "t2", "kind": "text", "prompt": "x", "out": os.path.join(tmp, "b.md")},
                 "model-that-does-not-exist")
    ok2 = r2.get("status") == "failed"
    print(("PASS " if ok2 else "FAIL ") + "模型不存在必须记 failed 而不是假绿")
    ok &= ok2

    c = clean_text("厚度 $\\pm 0.05\\text{mm}$ 😀 **粗**")
    ok3 = "$" not in c["text"] and "😀" not in c["text"]
    print(("PASS " if ok3 else "FAIL ") + "清洗闸生效")
    ok &= ok3
    print(f"\n自检 {'通过' if ok else '失败'}")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--enqueue", default=None)
    ap.add_argument("--prompt", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--batch", type=int, default=5)
    ap.add_argument("--model", default=None)
    ap.add_argument("--gap", type=int, default=300)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        sys.exit(0 if self_test() else 1)
    if a.status:
        status(); return
    if a.enqueue:
        if not a.prompt or not a.out:
            print("入队需要 --prompt 与 --out"); sys.exit(2)
        print("已入队:", enqueue(a.enqueue, a.prompt, a.out, a.model))
        return
    if a.run:
        run(a.batch, a.model, a.gap); return
    ap.print_help()


if __name__ == "__main__":
    main()

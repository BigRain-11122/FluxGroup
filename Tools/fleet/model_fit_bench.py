#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本机模型适配实测器（MacBook M1 Pro 32G / Ollama）

用途：回答"这台机器到底能跑哪个模型、跑哪个业务"。
判据（硬）：
  1. 只认 Ollama /api/generate 返回的 eval_count / eval_duration（解码真速），不认参数表
  2. think=false（qwen3.5 系列默认会思考，会污染速度）
  3. 每次取 3 次取中位；模型间必须卸载，避免共用内存
  4. 同时记 swap 增量（sysctl vm.swapusage）——swap 涨了就说明这模型不该常驻
用法：
  python3 Tools/fleet/model_fit_bench.py            # 全量跑
  python3 Tools/fleet/model_fit_bench.py --only qwen3.5:4b-mlx
  python3 Tools/fleet/model_fit_bench.py --fast     # 每种任务 2 次（快速档）
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

BASE = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")

# 业务代表题：对应本机真实用途（长文出稿 / 短评 / 结构化判读 / 长上下文）
TASKS = [
    {
        "id": "longform",
        "why": "公众号长文段落（账号运营主力）",
        "prompt": "以工程师口吻写一段 500 字左右的中文短文，说明「深色模式发灰不是屏幕问题，是色阶没做」。"
                  "结构：现象→机制→三条可执行改法。不要小标题，不要列表，写成连续段落。",
        "num_predict": 700,
        "ctx": 8192,
    },
    {
        "id": "reply",
        "why": "评论回复（养号主力，一天要出上千条候选）",
        "prompt": "读者留言：「这个深色模式看着眼睛疼，是不是我屏幕坏了？」用作者口吻回一条 60 字以内的中文回复，"
                  "要具体、不要客套话、不要表情符号。",
        "num_predict": 120,
        "ctx": 4096,
    },
    {
        "id": "judge",
        "why": "五道闸里的判读（语感/事实/模板）",
        "prompt": '判断下面这段中文是否有"客服腔"（如"感谢您的反馈""我们会持续优化"），只输出 JSON：'
                  '{"客服腔":true或false,"理由":"20字内"}\n文本：「感谢您的反馈，我们已记录，后续会持续优化体验！」',
        "num_predict": 120,
        "ctx": 4096,
    },
    {
        "id": "longctx",
        "why": "长上下文（喂语料/整篇稿件再判）",
        "prompt": None,  # 运行时拼
        "num_predict": 80,
        "ctx": 16384,
    },
]
FILLER = "深色模式的色阶问题在于背景不是纯黑而是灰值抬升，导致对比度下降、文字发虚。" * 90


def api(path, payload=None, timeout=600):
    url = BASE + path
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def swap_mb():
    try:
        out = subprocess.run(["sysctl", "-n", "vm.swapusage"], capture_output=True, text=True).stdout
        m = re.search(r"used = ([\d.]+)M", out)
        return float(m.group(1)) if m else None
    except Exception:
        return None


def free_mb():
    try:
        out = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
        pg = int(re.search(r"page size of (\d+)", out).group(1))
        free = int(re.search(r"Pages free:\s+(\d+)", out).group(1))
        inactive = int(re.search(r"Pages inactive:\s+(\d+)", out).group(1))
        return round((free + inactive) * pg / 1e6, 1)
    except Exception:
        return None


def unload_all(models):
    for m in models:
        try:
            api("/api/generate", {"model": m, "keep_alive": 0, "prompt": ""}, timeout=120)
        except Exception:
            pass
    time.sleep(2)


def run_one(model, prompt, num_predict, ctx, think=False):
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "think": think,
        "keep_alive": "5m",
        "options": {"num_predict": num_predict, "num_ctx": ctx, "temperature": 0},
    }
    t0 = time.time()
    r = api("/api/generate", payload, timeout=900)
    wall = time.time() - t0
    ec = r.get("eval_count") or 0
    ed = (r.get("eval_duration") or 0) / 1e9
    pc = r.get("prompt_eval_count") or 0
    pd = (r.get("prompt_eval_duration") or 0) / 1e9
    ld = (r.get("load_duration") or 0) / 1e9
    return {
        "decode_tok_s": round(ec / ed, 2) if ed else None,
        "prefill_tok_s": round(pc / pd, 1) if pd else None,
        "load_s": round(ld, 1),
        "out_tokens": ec,
        "wall_s": round(wall, 1),
        "text_head": (r.get("response") or "").strip().replace("\n", " ")[:80],
        "error": r.get("error"),
    }


def median(xs):
    xs = [x for x in xs if isinstance(x, (int, float))]
    if not xs:
        return None
    xs = sorted(xs)
    return xs[len(xs) // 2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None)
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--out", default="cph4/fleet/state/model-fit-mac.json")
    args = ap.parse_args()

    tags = api("/api/tags", timeout=30)
    all_models = [m["name"] for m in tags.get("models", [])]
    targets = [args.only] if args.only else all_models
    reps = 2 if args.fast else 3

    print(f"# 目标 {len(targets)} 个模型 × {len(TASKS)} 类任务 × {reps} 次", flush=True)
    results = {}
    for model in targets:
        print(f"\n===== {model}", flush=True)
        unload_all(all_models)
        s0, f0 = swap_mb(), free_mb()
        print(f"  基线 swap={s0}MB free={f0}MB", flush=True)
        per_task = {}
        for t in TASKS:
            prompt = t["prompt"] if t["prompt"] else (
                "阅读下面的材料，然后用一句话概括它讲了什么（不超过 30 字）：\n\n" + FILLER)
            runs = []
            for i in range(reps):
                try:
                    r = run_one(model, prompt, t["num_predict"], t["ctx"])
                except urllib.error.URLError as e:
                    r = {"error": f"URLError {e}", "decode_tok_s": None}
                except Exception as e:
                    r = {"error": f"{type(e).__name__} {e}", "decode_tok_s": None}
                runs.append(r)
                print(f"  {t['id']:<9} #{i+1} 解码 {r.get('decode_tok_s')} tok/s | "
                      f"预填 {r.get('prefill_tok_s')} | 出 {r.get('out_tokens')} tok | "
                      f"{r.get('wall_s')}s {('ERR:' + str(r.get('error'))[:40]) if r.get('error') else ''}",
                      flush=True)
                if r.get("error"):
                    break
            per_task[t["id"]] = {
                "why": t["why"],
                "decode_median": median([x.get("decode_tok_s") for x in runs]),
                "prefill_median": median([x.get("prefill_tok_s") for x in runs]),
                "load_median": median([x.get("load_s") for x in runs]),
                "out_tokens": median([x.get("out_tokens") for x in runs]),
                "sample": runs[0].get("text_head") if runs else None,
                "errors": [x.get("error") for x in runs if x.get("error")],
            }
        s1, f1 = swap_mb(), free_mb()
        results[model] = {
            "tasks": per_task,
            "swap_before_mb": s0, "swap_after_mb": s1,
            "swap_delta_mb": round((s1 - s0), 1) if (s0 is not None and s1 is not None) else None,
            "free_before_mb": f0, "free_after_mb": f1,
        }
        d = per_task.get("longform", {}).get("decode_median")
        print(f"  → 长文中位 {d} tok/s | swap {s0}→{s1}MB (Δ{results[model]['swap_delta_mb']})", flush=True)
        unload_all(all_models)

    out = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "host": "MacBook M1Pro 32G", "results": results}
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"\n# 已写 {args.out}", flush=True)


if __name__ == "__main__":
    main()

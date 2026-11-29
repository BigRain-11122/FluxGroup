#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""eval_write_lora.py — 用质量闸量 LoRA 的"文章通过率"。

为什么必须单独评测：训练 loss 下降 ≠ 文章合格。4B 可能把样例背得滚瓜烂熟
但一换题目就散架。所以判据只有一条：**生成的稿子过不过 article_quality_check 的七条**。

用法（必须用装了 mlx_lm 的解释器）：
  /Users/junsheng.sun/.pyenv/versions/3.13.18/bin/python3 \
      Tools/fleet/eval_write_lora.py --adapter <adapter目录> [--set valid]
  ... --baseline        # 不加载 adapter，量基线通过率

输出：逐条 PASS/FAIL + 通过率。返回码 0=100% / 1=未到 100%。
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

MODEL = os.path.expanduser("~/.fluxgroup/models/qwen3.5-4b-4bit")
DATA = os.path.join(ROOT, "cph4", "fleet", "social", "train-write")


def _facts_from_prompt(prompt):
    """从训练数据的 prompt 里把事实清单还原出来，供 Q7 判"事实外推断"。"""
    out = []
    for ln in prompt.splitlines():
        m = re.match(r"^-\s*(.+?)（出处：(.+?)）\s*$", ln.strip())
        if m:
            out.append({"claim": m.group(1), "source": m.group(2)})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--adapter", default="")
    ap.add_argument("--set", default="valid", choices=["valid", "train"])
    ap.add_argument("--max-tokens", type=int, default=600)
    ap.add_argument("--baseline", action="store_true")
    a = ap.parse_args()

    from mlx_lm import load, generate
    import article_quality_check as Q

    path = os.path.join(DATA, a.set + ".jsonl")
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    if not rows:
        print("[eval] 没有评测样本：%s" % path)
        return 1

    kw = {}
    if a.adapter and not a.baseline:
        kw["adapter_path"] = a.adapter
    print("[eval] 加载模型（%s）%s" % ("基线" if not kw else "adapter=" + a.adapter,
                                   "" if kw else "，不加载 LoRA"))
    model, tok = load(MODEL, **kw)

    ok_n = 0
    for i, r in enumerate(rows, 1):
        prompt = r["messages"][0]["content"]
        msgs = [{"role": "user", "content": prompt}]
        if hasattr(tok, "apply_chat_template"):
            p = tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)
        else:
            p = prompt
        out = generate(model, tok, prompt=p, max_tokens=a.max_tokens, verbose=False)
        facts = _facts_from_prompt(prompt)
        ok, hits = Q.check(out, facts)
        if ok:
            ok_n += 1
        head = (r["messages"][0]["content"].split("\n")[0])[:34]
        print("  %-2d %-4s %s" % (i, "PASS" if ok else "FAIL", head))
        if not ok:
            for c, why in hits[:3]:
                print("       %s %s" % (c, why[:60]))
        else:
            print("       %s" % out.strip().replace("\n", " / ")[:90])

    rate = ok_n / len(rows) * 100
    print("\n[eval] 通过率 %d/%d = %.0f%%" % (ok_n, len(rows), rate))
    return 0 if ok_n == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())

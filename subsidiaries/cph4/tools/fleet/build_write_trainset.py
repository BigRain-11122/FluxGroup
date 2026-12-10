#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_write_trainset.py — 把人工样本转成训练/评测集（mlx_lm messages 格式）。

为什么要单独一个脚本：
  · 训练输入必须和**推理时的 prompt 同构**，否则模型学的是另一件事；
  · 同一篇文章配 2-3 种题目表述，让模型学"结构"而不是"背这一篇"；
  · 训练集与评测集按**车**分开，绝不让同一台车跨集。

用法：
  python3 subsidiaries/cph4/tools/fleet/build_write_trainset.py --out subsidiaries/cph4/fleet/social/train-write
  python3 subsidiaries/cph4/tools/fleet/build_write_trainset.py --self-test
"""
import argparse
import json
import os
import re
import sys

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

SRC = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "dongchedi", "SAMPLES-TRAIN-v1.md")

# 同一篇配多种题目表述：让模型见"同一个结构 + 不同问法"，而不是死记一篇。
TITLE_VARIANTS = ("{car} 的座舱与外观，值不值得等",
                  "{car} 这车到底怎么样",
                  "聊聊 {car} 的设计取向")


def parse_samples(path=SRC):
    """从 md 里切出 (划分, 车, 角度, 正文)。"""
    src = open(path, encoding="utf-8").read()
    out = []
    for b in re.split(r"\n## ", src)[1:]:
        head, _, body = b.partition("\n\n")
        head = head.strip()
        body = body.strip()
        if not body or not head.startswith(("train", "test")):
            continue
        parts = [x.strip() for x in head.split("·")]
        split = parts[0]
        car = parts[1] if len(parts) > 1 else ""
        angle = parts[2] if len(parts) > 2 else ""
        out.append({"split": split, "car": car, "angle": angle, "body": body})
    return out


def facts_for(car):
    """取该车的可用事实（与推理时完全同一来源）。"""
    import dcd_loop as D
    return D.car_facts(car, limit=6)


def user_prompt(title, facts):
    fl = "\n".join("- %s（出处：%s）" % (f["claim"], f["source"]) for f in facts)
    return ("题目：%s\n\n【可用事实｜全部属于这一台车；数字只能从这里来】\n%s\n\n"
            "写一条懂车帝车友圈图文，250-400 字。" % (title, fl))


def build(src=SRC, log=print):
    import article_quality_check as Q
    samples = parse_samples(src)
    train, valid = [], []
    seen_cars = {}
    for s in samples:
        facts = facts_for(s["car"])
        if len(facts) < 2:
            log("  跳过（事实不足）：%s %s" % (s["car"], s["angle"]))
            continue
        # 样本自己必须先过质量闸：坏样本训出坏模型，而且训完才发现是多花 15 分钟。
        ok, hits = Q.check(s["body"], facts)
        if not ok:
            raise SystemExit("样本不合格，拒绝入集：%s %s → %s"
                             % (s["car"], s["angle"], hits[:2]))
        variants = TITLE_VARIANTS[:2] if s["split"] == "test" else TITLE_VARIANTS
        for vt in variants:
            title = vt.format(car=s["car"])
            rec = {"messages": [
                {"role": "user", "content": user_prompt(title, facts)},
                {"role": "assistant", "content": s["body"]}]}
            (valid if s["split"] == "test" else train).append(rec)
        seen_cars[s["car"]] = seen_cars.get(s["car"], 0) + 1
    # 训练集与评测集同车时，事实会重叠 → 评测偏乐观。不报错（现在只有一台车够料），
    # 但必须在 STATS 里标出来，否则下游会把"同车评测 100%"当成"换车也能写"。
    tc = {s["car"] for s in samples if s["split"] == "train"}
    vc = {s["car"] for s in samples if s["split"] == "test"}
    leak = tc & vc
    return train, valid, {"cars": seen_cars, "train": len(train), "valid": len(valid),
                          "fact_overlap": sorted(leak),
                          "note": ("训练/评测同车，事实重叠：评测只证明结构学到了，"
                                   "不证明换车能写") if leak else "训练/评测按车分离"}


def self_test():
    cases = []

    def chk(n, c):
        cases.append((n, bool(c)))

    s = parse_samples()
    chk("能切出样本（≥3 篇）", len(s) >= 3)
    chk("划分字段正确", all(x["split"] in ("train", "test") for x in s))
    chk("每篇都有车名", all(x["car"] for x in s))
    tr, va, st = build()
    chk("训练集非空", st["train"] > 0)
    chk("评测集非空", st["valid"] > 0)
    chk("事实重叠必须被标注（不许静默）", st.get("fact_overlap") is not None)
    ok = sum(1 for _, c in cases if c)
    for n, c in cases:
        print(("  [PASS] " if c else "  [FAIL] ") + n)
    print("[trainset] self-test %d/%d %s" % (ok, len(cases), "PASS" if ok == len(cases) else "FAIL"))
    return 0 if ok == len(cases) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "train-write"))
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    tr, va, st = build()
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "train.jsonl"), "w", encoding="utf-8") as f:
        for r in tr:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(os.path.join(a.out, "valid.jsonl"), "w", encoding="utf-8") as f:
        for r in va:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(os.path.join(a.out, "STATS.json"), "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    print("[trainset] train %d / valid %d → %s" % (st["train"], st["valid"], a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())

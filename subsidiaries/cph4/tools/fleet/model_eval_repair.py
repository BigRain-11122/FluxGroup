#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""model_eval_repair.py — 只重算受影响的项（出稿闭环 + 稳定性），其余沿用既有结果

为什么需要：2026-11-30 首轮评测暴露两个会误判的口径缺陷——
  1. 稳定性用固定 seed=42，三次输出逐字相同 → "稳定 1.0" 是假绿
  2. 出稿判据不查技术性错误，0.5B 的"色阶设置为0"拿到 0.858 与 glm4 并列
修完不能整轮重跑（要 2 小时），故做定点重算并保留 L1/L2 其它项。

用法：python3 subsidiaries/cph4/tools/fleet/model_eval_repair.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_eval_suite as S  # noqa: E402

SRC = os.path.join(S.STATE, "model-eval-v3.json")


def main():
    d = json.load(open(SRC, encoding="utf-8"))
    img = None
    for c in ("subsidiaries/cph4/fleet/mv0001-handover/outbound/KF-LOOKBOARD-v1.jpg",
              ".codely-cli/evidence/mv0001-v53-verify-20261017/SIL4-COMPARE.jpg"):
        p = os.path.join(S.ROOT, c)
        if os.path.exists(p):
            import base64
            img = base64.b64encode(open(p, "rb").read()).decode()
            break

    for model, R in d["results"].items():
        if not isinstance(R, dict) or R.get("fatal"):
            continue
        print(f"\n===== 重算 {model}", flush=True)
        S.unload([model])

        # --- 出稿闭环（新判据）
        thesis, src = S.load_real_thesis()
        prompt = ("以下是一张论点卡。按它的主张写一篇 350–500 字中文长文，语气像工程师对同行说话："
                  "先说结论、句子短、给具体数字、承认代价。不要小标题、不要列表、不要客套话。\n\n" + thesis)
        try:
            g = S.gen(model, prompt, n=800, ctx=8192, temp=0.3)
            txt = g["text"]
            lang, lang_d = S.seat_language(txt)
            fact, fact_d = S.seat_facts(txt)
            cont, cont_d = S.seat_content_facts(txt)
            stru, stru_d = S.seat_structure(txt, {"no_heading": True, "no_list": True, "min_chars": 250})
            usab, usab_d = S.seat_usability(txt, "longform")
            closed = round(lang * .25 + fact * .25 + cont * .25 + stru * .15 + usab * .10, 3)
            R["L2"]["gzh_longform"] = {"score": closed,
                                       "seats": {"语言": lang, "事实": fact, "内容": cont,
                                                 "结构": stru, "可用": usab},
                                       "detail": {"语言": lang_d, "事实": fact_d, "内容": cont_d,
                                                  "结构": stru_d, "可用": usab_d},
                                       "decode": g["decode"], "prefill": g["prefill"],
                                       "out": g["out"], "thesis_src": src, "sample": txt[:160]}
            print(f"  出稿 {closed}  {R['L2']['gzh_longform']['seats']}", flush=True)
        except Exception as e:
            print("  出稿 ERR", str(e)[:80], flush=True)

        # --- 稳定性（每次换 seed）
        outs = []
        for k in range(3):
            try:
                g = S.gen(model, "用一句话说明深色模式为什么会发灰。只输出这句话。",
                          n=80, ctx=4096, temp=0.7, seed=42 + 101 * k)
                outs.append(g["text"])
            except Exception:
                outs.append("")
        stab, stab_d = S.seat_stability_sem([o for o in outs if o])
        char_stab, char_d = S.seat_stability([o for o in outs if o])
        R["L3"]["stability"] = {"score": stab, "detail": {"语义": stab_d, "字符": char_d},
                                "samples": [o[:60] for o in outs]}
        print(f"  语义稳定 {stab} {stab_d} | 字符 {char_stab}", flush=True)

        # --- 重算汇总
        eff = R["L3"].get("efficiency", {}).get("score", 0)
        R["scores"] = {
            "专业能力": R["L1"].get("_专业均分", 0),
            "出稿闭环": R["L2"].get("gzh_longform", {}).get("score", 0),
            "短评闭环": R["L2"].get("reply_batch", {}).get("score", 0),
            "闸判读": R["L2"].get("gate_judge", {}).get("score", 0),
            "稳定性": stab or 0,
            "效率": eff,
        }
        s = R["scores"]
        R["scenario_fit"] = {
            "公众号出稿": round(s["出稿闭环"] * .5 + s["稳定性"] * .2 + s["效率"] * .3, 3),
            "评论批量": round(s["短评闭环"] * .5 + s["效率"] * .3 + s["稳定性"] * .2, 3),
            "五闸判读": round(s["闸判读"] * .6 + s["效率"] * .2 + s["稳定性"] * .2, 3),
            "通用助手": round(s["专业能力"] * .6 + s["稳定性"] * .2 + s["效率"] * .2, 3),
        }
        print(f"  → 场景 {R['scenario_fit']}", flush=True)
        S.unload([model])
        json.dump(d, open(SRC, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"\n# 已回写 {SRC}", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""model_eval_report.py — 把 model-eval-v3.json 渲染成决策表与选型结论（纯规则）

为什么单独一个工具：选型不能靠人看表拍脑袋，也不能靠模型自评。
规则：
  1. 任何带 FAIL-*（swap 增长 / 空闲不足）的模型，不得进入"常驻"候选
  2. 每个业务场景按 scenario_fit 排序，取第一名；若第一名与第二名差距 <0.03 则并列给出
  3. 常驻档另加约束：内存占用 ≤8GB（32G 机器要给浏览器与系统留余量）
  4. 输出同时给人读表与机读 JSON，便于被别的工具引用
用法：
  python3 subsidiaries/cph4/tools/fleet/model_eval_report.py
  python3 subsidiaries/cph4/tools/fleet/model_eval_report.py --json subsidiaries/cph4/fleet/state/model-eval-v3.json
"""
import argparse
import json
import os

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
SCEN = ["公众号出稿", "评论批量", "五闸判读", "通用助手"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=os.path.join(ROOT, "subsidiaries/cph4/fleet/state/model-eval-v3.json"))
    ap.add_argument("--out-md", default=os.path.join(ROOT, "subsidiaries/cph4/fleet/MODEL-EVAL-RESULT.md"))
    ap.add_argument("--extra", default=os.path.join(ROOT, "subsidiaries/cph4/fleet/state/model-eval-extra.json"))
    ap.add_argument("--business", default=os.path.join(ROOT, "subsidiaries/cph4/fleet/state/model-eval-business.json"),
                    help="业务九类可发布性结果（--business '' 可跳过）")
    args = ap.parse_args()

    d = json.load(open(args.json, encoding="utf-8"))
    extra = {}
    try:
        extra = json.load(open(args.extra, encoding="utf-8")).get("results", {})
    except Exception:
        extra = {}
    R = {k: v for k, v in d.get("results", {}).items() if isinstance(v, dict) and not v.get("fatal")}
    if not R:
        print("没有可用结果（全是 fatal）")
        return 1

    def _removed_models(pol):
        """策略文件把 removed_/retired_ 块写在 duties 里（历史写法），所以递归找。"""
        out = set()

        def walk(node):
            if isinstance(node, dict):
                for k, v in node.items():
                    if k.startswith(("removed_", "retired_")) and isinstance(v, dict):
                        out.update(v.keys())
                    else:
                        walk(v)
        walk(pol)
        return out

    # 业务九类（现行口径：能否直接发布）；已下线模型要标出来，避免旧分数被当现行
    biz, biz_lines = {}, []
    if args.business and os.path.exists(args.business):
        try:
            biz = json.load(open(args.business, encoding="utf-8")).get("results", {})
        except Exception:
            biz = {}
    CASES = ["B1_抗幻觉", "B2_数字复述", "B3_B站口吻", "B4_公众号口吻", "B5_按意见改稿",
             "B6_红线", "B7_商业化一页纸", "B8_分段长文", "B9_难坏样本闸"]
    removed = set()
    try:
        pol = json.load(open(os.path.join(ROOT, "subsidiaries/cph4/fleet/LOCAL-MODEL-POLICY.json"), encoding="utf-8"))
        removed = _removed_models(pol)
    except Exception:
        removed = set()
    full = {m: v for m, v in biz.items() if all(c in v for c in CASES)}
    if full:
        biz_lines = ["## 零、业务九类：可发布性（现行）", "",
                     "判据=发布闸的一票否决项（编造/假话/数字错/拒答失败）。分数取九类均分。", "",
                     "| 模型 | 均分 | 可发 | 需改一版 | 一票否决 | 状态 |",
                     "|---|---:|---:|---:|---:|---|"]
        rank = sorted(full.items(), key=lambda kv: -sum(kv[1][c]["score"] for c in CASES) / len(CASES))
        for m, v in rank:
            s = sum(v[c]["score"] for c in CASES) / len(CASES)
            sm = v.get("_summary") or {}
            biz_lines.append("| `{}` | {:.3f} | {} | {} | {} | {} |".format(
                m, s, sm.get("可发"), sm.get("需改一版"), sm.get("一票否决数"),
                "已下线" if m in removed else "在盘"))
        biz_lines.append("")

    lines = ["# 本机模型评测结果（规则生成）", "",
             f"> 六席数据：`{os.path.relpath(args.json, ROOT)}` · 生成时间 {d.get('ts')}",
             f"> 环境：{json.dumps(d.get('env'), ensure_ascii=False)}", "",
             *biz_lines,
             "## 一、六席分数与场景适配", "",
             "> 口径说明：本表来自六席批（见上方生成时间），**不含**后来单独测的 `gemma4:26b` 与 "
             "`qwen3.5:27b-mlx`——它们的数据在 `model-eval-business.json`（业务九类）、"
             "`model-stress.json`（压测）、`model-full-scenario.json`（十类场景）。", "",
             "| 模型 | 专业 | 出稿 | 短评 | 闸判读 | 稳定 | 效率 | 内存(GB) | swapΔ | 标记 |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]

    rows = []
    for m, v in R.items():
        s = v.get("scores", {})
        mem = (v.get("mem_delta") or 0) / 1000
        rows.append((m, s, mem, v.get("swap_delta"), v.get("flags") or [], v.get("scenario_fit", {})))
        lines.append("| `{}` | {} | {} | {} | {} | {} | {} | {:.1f} | {} | {} |".format(
            m, s.get("专业能力"), s.get("出稿闭环"), s.get("短评闭环"), s.get("闸判读"),
            s.get("稳定性"), s.get("效率"), mem, v.get("swap_delta"),
            "、".join(v.get("flags") or []) or "—"))

    if extra:
        lines += ["", "## 一之二、补充七类测法（数字/多轮/长输出/否定/表格/检索/并发）", "",
                  "| 模型 | 数字 | 多轮 | 长输出 | 否定 | 表格 | 检索 | 并发4路 tok/s | 补充均分 |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for m, v in extra.items():
            g = lambda k: (v.get(k) or {}).get("score")
            lines.append("| `{}` | {} | {} | {} | {} | {} | {} | {} | {} |".format(
                m, g("numeric"), g("multiturn"), g("longout"), g("negation"),
                g("table"), g("retrieve"), (v.get("conc4") or {}).get("agg_tps"), v.get("avg")))

    # 场景排位（已下线模型不参与推荐：否则会把删掉的模型当成现行建议）
    live = {m: v for m, v in R.items() if m not in removed}
    lines += ["", "## 二、每个业务场景该用谁（规则选出）", "",
              "（口径同上：只含六席批模型；26B/27B 的取舍见 LOCAL-MODEL-POLICY.json）", ""]
    if removed:
        lines.append(f"（已排除已下线：{'、'.join(f'`{m}`' for m in sorted(removed))}）")
        lines.append("")
    picks = {}
    for sc in SCEN:
        rank = sorted(((v.get("scenario_fit", {}).get(sc, 0), m) for m, v in live.items()
                       if not (v.get("flags") or [])), reverse=True)
        if not rank:
            lines.append(f"- **{sc}**：无合格模型（全部带 FAIL 标记或已下线）")
            continue
        top = rank[0]
        tie = [m for sc2, m in rank[1:3] if top[0] - sc2 < 0.03]
        flag = live[top[1]].get("flags") or []
        note = "" if not flag else f"（注意：{ '、'.join(flag) }）"
        lines.append(f"- **{sc}**：`{top[1]}` 适合分 {top[0]}{note}"
                     + (f"；并列候选 `{'`、`'.join(tie)}`" if tie else ""))
        picks[sc] = {"model": top[1], "score": top[0], "tie": tie}

    # 常驻档（额外约束：内存 ≤8GB 且无 FAIL）
    lines += ["", "## 三、常驻档（内存 ≤8GB 且无 FAIL）", ""]
    res = [(v.get("scenario_fit", {}).get("通用助手", 0), m) for m, v in live.items()
           if not (v.get("flags") or []) and ((v.get("mem_delta") or 99999) / 1000) <= 8]
    res.sort(reverse=True)
    load = None
    if res:
        load = res[0][1]
        lines.append(f"- 建议常驻：`{load}`（通用助手 {res[0][0]}，内存 {(live[load].get('mem_delta') or 0)/1000:.1f}GB）")
        if len(res) > 1:
            lines.append(f"- 次选：`{res[1][1]}`（{res[1][0]}）")
    else:
        lines.append("- 无模型满足常驻约束，建议只按需加载")

    # 淘汰建议：专业能力与场景分双低
    lines += ["", "## 四、建议下线", ""]
    cut = [m for m, v in live.items()
           if (v.get("scores", {}).get("专业能力") or 0) < 0.35
           and max((v.get("scenario_fit") or {}).values() or [0]) < 0.35]
    lines.append("、".join(f"`{m}`" for m in cut) if cut else "- 本轮无（都能在某个场景用上）")

    open(args.out_md, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\n# 已写 {os.path.relpath(args.out_md, ROOT)}")

    out_json = os.path.join(ROOT, "subsidiaries/cph4/fleet/state/model-assignment.json")
    json.dump({"ts": d.get("ts"), "picks": picks, "resident": load}, 
              open(out_json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"# 已写 {os.path.relpath(out_json, ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

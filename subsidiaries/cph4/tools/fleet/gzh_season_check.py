#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""季刊计划体检：篇数/章数/去重/难度阶梯/字段完整性。

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_season_check.py <plan.json>
  python3 subsidiaries/cph4/tools/fleet/gzh_season_check.py --self-test

判据（与 SEASON-1-PAINT-v5.json 的 dedupe_rule 一一对应）：
  R1 每篇有 id 且唯一
  R2 每篇有 only_answer（一问题一篇）
  R3 每篇有 not_about（边界显式）
  R4 同一 selftest 不得重复（按动作词元比较，不是按整句）
  R5 同一 only_answer 不得重复
  R6 acts[].n 之和 == 篇数，且每章 n 与实到篇数一致
  R7 难度阶梯：同章内不得出现连续三个 lvl==3
  R8 hook 链：每篇 hook 非空（末篇除外允许回指）
  R9 深度标准存在（chars/images/mechanism_points/selftest）

返回码：0 全过；1 有红项。
"""
import json
import os
import re
import sys

REQUIRED = ["id", "act", "lvl", "title_dir", "only_answer", "not_about",
            "thesis", "selftest", "hook"]

# 自验动作的动作词元：判「是不是同一个动作」，看动词+对象，不看措辞
ACTION_VERBS = ["看", "摸", "数", "读", "问", "算", "查", "照", "照一下", "泼",
                "浇", "蹲", "斜", "拿", "带", "比", "对", "听", "闻"]


def _action_tokens(text, n=4):
    """把 selftest 压成 (动词, 对象前 n 字) 集合，用于跨篇查重。

    n 的取值是标定出来的：取 6 时「看车门下沿的锈」与「看车门下沿的划痕」
    因为差异字落在窗口内，判不出是同一个动作（负控当场没红）；取 4 能抓到，
    又不会把「看车门下沿」和「看车门内侧」合并成一件。改动 n 必须重跑 --self-test。
    """
    toks = set()
    for seg in re.split(r"[，。；、,;]", text):
        seg = seg.strip()
        if not seg:
            continue
        for v in ACTION_VERBS:
            if seg.startswith(v) or v in seg[:6]:
                # 取动词后 n 个字作为对象标识
                i = seg.find(v)
                obj = re.sub(r"[^\u4e00-\u9fa5A-Za-z0-9]", "", seg[i + len(v): i + len(v) + n])
                if obj:
                    toks.add((v, obj))
                break
    return toks


def check(plan):
    reds, warns = [], []
    arts = plan.get("articles") or []
    acts = plan.get("acts") or []

    if len(arts) < 10:
        reds.append(f"R0 篇数过少：{len(arts)}（一季至少 10 篇才有追更价值）")

    ids = {}
    for a in arts:
        for f in REQUIRED:
            if not str(a.get(f, "")).strip():
                reds.append(f"R9 缺字段 {f}：{a.get('id', '(无id)')}")
        i = a.get("id")
        if not i:
            continue
        if i in ids:
            reds.append(f"R1 id 重复：{i}")
        ids[i] = a

    # R2 / R5
    seen_q = {}
    for a in arts:
        q = (a.get("only_answer") or "").strip()
        if not q:
            reds.append(f"R2 缺 only_answer：{a.get('id')}")
            continue
        key = re.sub(r"[^\u4e00-\u9fa5A-Za-z0-9]", "", q)[:18]
        if key in seen_q:
            reds.append(f"R5 同一问题两篇：{a.get('id')} 与 {seen_q[key]}")
        else:
            seen_q[key] = a.get("id")

    # R3
    for a in arts:
        if not (a.get("not_about") or "").strip():
            reds.append(f"R3 缺 not_about：{a.get('id')}")

    # R4 同一自验动作
    seen_act = {}
    for a in arts:
        st = a.get("selftest") or ""
        for tok in _action_tokens(st):
            if tok in seen_act:
                reds.append(f"R4 同一自验动作：{a.get('id')} 与 {seen_act[tok]}（{tok[0]}{tok[1]}）")
            else:
                seen_act[tok] = a.get("id")

    # R6 章数
    if acts:
        total_declared = sum(int(x.get("n") or 0) for x in acts)
        if total_declared != len(arts):
            reds.append(f"R6 acts.n 合计 {total_declared} ≠ 实到 {len(arts)}")
        by_act = {}
        for a in arts:
            by_act.setdefault(a.get("act"), 0)
            by_act[a.get("act")] += 1
        for x in acts:
            no = x.get("no")
            real = by_act.get(no, 0)
            if int(x.get("n") or 0) != real:
                reds.append(f"R6 第 {no} 章声明 {x.get('n')} 篇，实到 {real} 篇")

    # R7 难度阶梯（章内，按 id 排序）
    for x in acts:
        no = x.get("no")
        seq = [a.get("lvl") for a in sorted(arts, key=lambda y: y.get("id", "")) if a.get("act") == no]
        for i in range(len(seq) - 2):
            if seq[i] == seq[i + 1] == seq[i + 2] == 3:
                reds.append(f"R7 第 {no} 章连续三个 lvl3：位置 {i + 1}-{i + 3}")
        if not seq:
            warns.append(f"第 {no} 章无稿件")

    # R8 hook 链
    for a in arts:
        if not (a.get("hook") or "").strip():
            reds.append(f"R8 缺 hook：{a.get('id')}")

    # R9 深度标准
    d = plan.get("depth_standard") or {}
    for k in ("chars", "images", "mechanism_points", "selftest"):
        if not d.get(k):
            reds.append(f"R9 depth_standard 缺 {k}")

    return reds, warns


def _base_plan(n=10):
    """正样：n 篇、同章、lvl 交替、问题与动作互不重复。"""
    actions = ["看车门下沿的锈", "摸轮拱边缘的砂", "问烤房温度多少", "算三年保费差额",
               "查行驶证照片颜色", "照斜光找砂痕", "读膜厚单的数字", "泼水看水珠",
               "数磕伤处有几层颜色", "蹲下看前杠过渡带"]
    arts = []
    for i in range(1, n + 1):
        arts.append({
            "id": f"A-{i:02d}", "act": 1, "lvl": 1 if i % 2 else 2,
            "title_dir": "t", "only_answer": f"第{i}个问题是什么",
            "not_about": "边界", "thesis": "s",
            "selftest": actions[(i - 1) % len(actions)], "hook": "h",
        })
    return {
        "acts": [{"no": 1, "n": n}],
        "depth_standard": {"chars": "2000-2600", "images": "2-3",
                           "mechanism_points": "≥2", "selftest": "1"},
        "articles": arts,
    }


def _selftest():
    base = _base_plan(10)
    ok_reds, _ = check(base)
    if ok_reds:
        print("负控失败：正样被判红", ok_reds)
        return 1

    # 负控一：同一自验动作
    bad = json.loads(json.dumps(base))
    bad["articles"][1]["selftest"] = "看车门下沿的划痕"
    reds, _ = check(bad)
    if not any("R4" in r for r in reds):
        print("负控失败：重复自验动作未被抓")
        return 1

    # 负控二：同一问题两篇
    bad2 = json.loads(json.dumps(base))
    bad2["articles"][1]["only_answer"] = bad2["articles"][0]["only_answer"]
    reds2, _ = check(bad2)
    if not any("R5" in r for r in reds2):
        print("负控失败：同一问题未被抓")
        return 1

    # 负控三：章数不符
    bad3 = json.loads(json.dumps(base))
    bad3["acts"][0]["n"] = 3
    reds3, _ = check(bad3)
    if not any("R6" in r for r in reds3):
        print("负控失败：章数不符未被抓")
        return 1

    # 负控四：连续三个 lvl3
    bad4 = json.loads(json.dumps(base))
    bad4["acts"] = [{"no": 1, "n": 3}]
    for a in bad4["articles"]:
        a["lvl"] = 3
    bad4["articles"].append({"id": "A-03", "act": 1, "lvl": 3, "title_dir": "t",
                             "only_answer": "问题三是什么", "not_about": "x",
                             "thesis": "s", "selftest": "问烤房温度多少", "hook": "h"})
    reds4, _ = check(bad4)
    if not any("R7" in r for r in reds4):
        print("负控失败：连续三个 lvl3 未被抓")
        return 1

    print("self-test 4/4（正样过、四类负控全红）")
    return 0


def main(argv):
    if "--self-test" in argv:
        return _selftest()
    target = None
    for a in argv[1:]:
        if not a.startswith("-"):
            target = a
            break
    if not target:
        print(__doc__)
        return 0
    if not os.path.exists(target):
        print(f"找不到 {target}")
        return 1
    plan = json.load(open(target, encoding="utf-8"))
    reds, warns = check(plan)
    arts = plan.get("articles") or []
    acts = plan.get("acts") or []
    print(f"计划 {os.path.basename(target)}  version={plan.get('version')}  "
          f"{len(arts)} 篇 / {len(acts)} 章")
    for w in warns:
        print(f"  [WARN] {w}")
    for r in reds:
        print(f"  [RED ] {r}")
    if reds:
        print(f"\n{len(reds)} 项红，计划不放行。")
        return 1
    print("\n全绿。")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

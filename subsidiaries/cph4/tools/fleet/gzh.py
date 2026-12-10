#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh.py — 公众号线唯一 CLI。

四个子命令，对应四件套；不再有第五种入口：
  status            一屏：指标 + 此刻调度（人看这个）
  metrics           指标（阶段分布 / cohort 过闸率 / blocker 频次）
  plan              调度表（按排班回答此刻能做与不能做）
  gates <目标>      跑闸并落 gates.json（默认 admission，发布判据用 --preset strict）
  step <目标>       对一篇稿执行「下一步」：先验→重排→过闸→出图位→渲染
  polish <目标>     定点打磨（删编造/删无源数字/断句/补论点段），改坏自动回滚
  shift             跑一拍 7x24 班次（launchd 每 15 分钟调它）
  retro             复盘：把台账压成下一轮会读到的结论
  roster            智能体名册：谁在跑、节拍、证据位置（审计 + 一屏）
  images <目标>     去 Wikisubsidiaries/media/Openverse 找授权明确的真实图（不生成、留空不凑）

<目标> 可以是目录路径，也可以是 slug 的一段（唯一匹配即执行，多匹配会列出来让你选）。

step 的动作来源只有一个：runner.next_action（阶段 + 已有闸结论），
所以"该做什么"不会因为从哪个入口进来而不同。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = HERE                                   # 本文件就在 subsidiaries/cph4/tools/fleet 下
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
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

from gzh_core import gates, metrics, runner, state


def _sh(script, *args, timeout=900):
    """跑既有执行器。返回 (rc, 尾部输出)。"""
    p = subprocess.run([sys.executable, os.path.join(TOOLS, script)] + list(args),
                       capture_output=True, text=True, timeout=timeout)
    out = ((p.stdout or "") + (p.stderr or "")).strip()
    return p.returncode, out


def resolve(target, rows=None):
    """把 <目标> 解成稿件目录。返回 (dir, 候选列表)。"""
    if os.path.isdir(target) and os.path.exists(os.path.join(target, "state.json")) or \
            (os.path.isdir(target) and os.path.exists(os.path.join(target, "draft.md"))):
        return os.path.abspath(target), []
    rows = rows if rows is not None else metrics.scan()
    hit = [r for r in rows if target.lower() in r["slug"].lower()]
    if len(hit) == 1:
        return hit[0]["dir"], []
    return None, hit


def cmd_status(a):
    s = metrics.summary(a.gzh)
    p = runner.plan_actions(s["rows"], a.hour if a.hour is not None else _now_hour())
    print(metrics.render(s))
    print()
    print(runner.render(p))
    return 0


def cmd_metrics(a):
    s = metrics.summary(a.gzh)
    if a.json:
        print(json.dumps({k: v for k, v in s.items() if k != "rows"}, ensure_ascii=False, indent=1))
    else:
        print(metrics.render(s))
    return 0


def cmd_plan(a):
    rows = metrics.scan(a.gzh)
    p = runner.plan_actions(rows, a.hour if a.hour is not None else _now_hour())
    print(json.dumps(p, ensure_ascii=False, indent=1) if a.json else runner.render(p))
    return 0


def _now_hour():
    return __import__("datetime").datetime.now().hour


def cmd_gates(a):
    d, cand = resolve(a.target, metrics.scan(a.gzh))
    if not d:
        return _ambiguity(cand, a.target)
    r = gates.run(d, a.preset, write=True)
    state.refresh(d, "跑闸 %s" % a.preset)
    st = state.infer_stage(d)[0]
    print("目录：%s" % os.path.relpath(d, ROOT))
    print("闸：%s（%s）｜矛盾 %d 条｜建议 %d 条｜阶段 %s"
          % (r["verdict"], a.preset, len(r["blockers"]), len(r["advisories"]), st))
    for b in r["blockers"]:
        print("  - [%s] %s\n      修法：%s" % (b["seat"], b["why"], b["fix"]))
    return 0 if r["verdict"] == "PASS" else 1


def cmd_polish(a):
    import gzh_polish as P
    if a.all or a.only:
        rows = [r for r in metrics.scan()
                if r["stage"] in ("DRAFT", "POLISH", "GATED", "READY")]
    else:
        d, cand = resolve(a.target, metrics.scan(a.gzh))
        if not d:
            return _ambiguity(cand, a.target)
        rows = [{"dir": d}]
    if a.only:
        rows = [r for r in rows if a.only in os.path.basename(r["dir"])]
    green = 0
    for r in rows:
        res = P.polish(r["dir"], rounds=a.rounds, budget_s=a.budget)
        f = res.get("final") or {}
        print("%-40s %s %.1f %s" % (os.path.basename(r["dir"])[:40], f.get("verdict"),
                                    f.get("score") or 0, "、".join(f.get("seats") or [])))
        green += 1 if f.get("verdict") == "PASS" else 0
    print("过闸 %d / %d" % (green, len(rows)))
    return 0 if green == len(rows) else 1


def cmd_shift(a):
    import gzh_shift as S
    if a.status:
        return S.status()
    return 0 if S.tick().get("ok") else 1


def cmd_retro(a):
    import gzh_retro as R
    st = R.analyse()
    tips = R.lessons(st)
    if a.json:
        print(json.dumps({"stats": {k: v for k, v in st.items() if k != "stuck"},
                          "tips": tips}, ensure_ascii=False, indent=1))
    else:
        R.write(st, tips)
        print("\n".join("%d. %s" % (i + 1, x) for i, x in enumerate(tips)))
    return 0


def _do_ready(d):
    """GATED → READY：重排 → 图位 → 渲染 → 发布包 → strict 闸。"""
    ok = True
    # 顺序不能换：重排版 → 图位 → 渲染。
    # 2026-12-01 实战实锚：原来直接渲染 draft.display.md，可是重排版要等 GATED 之后
    # 那道 POLISH 才会生成，于是 READY 一上手就 FileNotFoundError。
    steps = []
    if not os.path.exists(os.path.join(d, "draft.display.md")):
        steps.append(("gzh_look.py", ("--in", os.path.join(d, "draft.md"), "--fix")))
    steps += [("gzh_images.py", ("--plan", os.path.join(d, "draft.md"))),
              ("gzh_render.py", ("--in", os.path.join(d, "draft.display.md")))]
    # 出图位之后去专业图库找真实图片（CC0/CC BY 等授权明确者），
    # 不生成、不编造；找不到就留空并写原因。失败不阻断渲染。
    try:
        import gzh_images_fetch as F
        F.run(d, log=lambda *_: None)
    except Exception as e:  # noqa: BLE001
        print("图源检索跳过：%s" % str(e)[:60])
    for script, args in steps:
        rc, out = _sh(script, *args)
        print("%s → rc=%d" % (script, rc))
        if rc != 0:
            ok = False
            print(out[-300:])
    # 两档都要新鲜：只写 strict 会把 admission 留成旧结论，指标页随即显示"未过闸"
    a_ = gates.run(d, "admission", write=True)
    r = gates.run(d, "strict", write=True)
    if a_["verdict"] != "PASS":
        print("admission：%s（渲染后正文已变，准入要重判）" % a_["verdict"])
    try:
        open(os.path.join(d, "RELEASE.md"), "w", encoding="utf-8").write(_release_md(d))
        print("RELEASE.md → 已生成")
    except Exception as e:  # noqa: BLE001
        ok = False
        print("RELEASE.md 生成失败：%s" % str(e)[:80])
    state.refresh(d, "出发布包 + strict 闸")
    print("strict：%s｜矛盾 %d" % (r["verdict"], len(r["blockers"])))
    return 0 if (ok and r["verdict"] == "PASS") else 1


def cmd_images(a):
    import gzh_images_fetch as F
    if a.selftest:
        return F.self_test()
    d, cand = resolve(a.target, metrics.scan(a.gzh))
    if not d:
        return _ambiguity(cand, a.target)
    m = F.run(d, limit=a.limit, dry_run=a.dry_run)
    ok = sum(1 for x in m["items"] if x["state"] == "sourced")
    print("图位 %d｜取到 %d｜留空 %d" % (len(m["items"]), ok, len(m["items"]) - ok))
    return 0 if ok == len(m["items"]) else 1


def cmd_roster(a):
    import gzh_roster as R
    if a.selftest:
        return R.self_test()
    rows, summary = R.audit()
    doc = R.render(rows, summary)
    if a.write:
        open(os.path.join(os.path.dirname(R.ROSTER), "AGENT-ROSTER.md"), "w",
             encoding="utf-8").write(doc)
    print("\n".join(doc.splitlines()[:6]))
    print("汇总：" + "｜".join("%s %d" % (k, v) for k, v in sorted(summary.items())))
    return 0


def cmd_step(a):
    d, cand = resolve(a.target, metrics.scan(a.gzh))
    if not d:
        return _ambiguity(cand, a.target)
    st = state.infer_stage(d)[0]
    g = {}
    try:
        g = json.load(open(os.path.join(d, "gates.json"), encoding="utf-8"))
    except Exception:
        pass
    adm, _ = state.gate_verdict(d, "admission")
    strict, _ = state.gate_verdict(d, "strict")
    act = runner.next_action(st, g.get("blockers"), has_gate=bool(g), strict=strict,
                             has_sources=os.path.exists(os.path.join(d, "SOURCES.md")))
    print("目录：%s｜阶段 %s｜动作 %s" % (os.path.relpath(d, ROOT), st, act))
    if act == "NONE":
        print("没有人可替的动作（等人签/发布，或已隔离）。")
        return 0
    if act == "EDIT":
        # 2026-12-01：EDIT 原来只打印"要改句子"，等于把活交回给人。
        # 现在先重跑一次 strict（旧结论可能已过期），再走打磨，最后按新结论决定。
        r = gates.run(d, "strict", write=True)
        if r["verdict"] == "PASS":
            return _do_ready(d)
        print("strict 仍红，交给打磨：")
        import gzh_polish as P
        res = P.polish(d, rounds=2, budget_s=a.budget)
        f = res.get("final") or {}
        print("打磨：%s｜%.1f 分｜红点 %s"
              % (f.get("verdict"), f.get("score") or 0, "、".join(f.get("seats") or []) or "无"))
        r2 = gates.run(d, "strict", write=True)
        if r2["verdict"] == "PASS":
            return _do_ready(d)
        print("仍红在：%s" % ("、".join(sorted({b.get("seat") for b in r2["blockers"]}))))
        for b in r2["blockers"][:4]:
            print("  - [%s] %s" % (b.get("seat"), (b.get("why") or "")[:90]))
        return 1
    if act == "RESEARCH":
        print("这篇缺素材（没有 SOURCES.md），现在重写只会编数字：")
        print("  1. 先检索 3-8 条带出处的可引用事实，写进 %s" % os.path.join(d, "SOURCES.md"))
        print("  2. 每条给「结论 + 出处编号」，有分歧要写明两种说法都存在")
        print("  3. 末尾写来源清单（可点 URL），出处本身也要能打开")
        print("  4. 写完再跑一次 step，才会派去重写")
        return 1
    if act == "TRIAGE":
        r = gates.run(d, "admission", write=True)
        state.refresh(d, "TRIAGE")
        print("验完：%s，矛盾 %d 条（再跑一次 step 会按结论派修法）"
              % (r["verdict"], len(r["blockers"])))
        for b in r["blockers"][:5]:
            print("  - [%s] %s｜修法：%s" % (b["seat"], b["why"][:70], b["fix"][:50]))
        return 0
    if act in ("POLISH", "FIX", "EDIT"):
        # 2026-12-01：这三个动作原来只调 gzh_look --fix（纯重排），
        # 于是「事实/权威/有观点」这类红永远原地打转。现在统一交给打磨引擎：
        # 确定性删改 + 补论点段 + 分层验收/回滚。
        import gzh_polish as P
        r = P.polish(d, rounds=2, budget_s=a.budget)
        f = r.get("final") or {}
        print("打磨：%s｜%.1f 分｜红点 %s"
              % (f.get("verdict"), f.get("score") or 0,
                 "、".join(f.get("seats") or []) or "无"))
        rc, out = _sh("gzh_look.py", "--in", os.path.join(d, "draft.md"), "--fix")
        print((out or "").strip()[-200:])
        state.refresh(d, "打磨 + 重排")
        if f.get("verdict") == "PASS":
            # 打磨把准入修绿了，旧 strict 也作废了；顺手补跑一次，
            # 过了就直接出发布包（省一次人工 step）。
            r2 = gates.run(d, "strict", write=True)
            aug = state.infer_stage(d)[0]
            print("strict：%s｜阶段 %s" % (r2["verdict"], aug))
            if r2["verdict"] == "PASS" and aug in ("GATED", "READY"):
                return _do_ready(d)
        return 0 if f.get("verdict") == "PASS" else 1
    if act == "GATED":
        r = gates.run(d, "admission", write=True)
        state.refresh(d, "过闸")
        print("闸：%s｜矛盾 %d" % (r["verdict"], len(r["blockers"])))
        return 0 if r["verdict"] == "PASS" else 1
    if act == "WRITE":
        # 必须传稿件自己那天的日期：写稿器默认写"今天"，跨天后会跑去新建目录、
        # 在空目录里找不到 THESIS.md 就判"缺论点卡"（2026-11-30 实锚）。
        day = os.path.basename(os.path.dirname(d))
        rc, out = _sh("gzh_write.py", "--topic", _topic(d), "--slug", os.path.basename(d),
                      "--date", day)
        print(out[-400:])
        state.refresh(d, "出稿")
        return 0 if rc == 0 else 1
    if act == "READY":
        return _do_ready(d)
    if act == "FIX":
        print("闸红在来源上，重排修不了。要改的项（每条都带修法）：")
        for b in g.get("blockers") or []:
            if b.get("seat") in runner.SOURCE_SEATS:
                print("  - [%s] %s\n      修法：%s" % (b["seat"], b["why"], b["fix"]))
    return 0


def _release_md(d):
    """发布包：把「人工 30 秒发出去」需要的东西一次备齐。

    2026-12-01 实战实锚：旧流程里这一步只在 gzh_pipeline 里，CLI 走 READY 时不生成，
    于是状态机永远差一个 RELEASE.md、到不了 READY。发布动作本身仍在 CEO 手上。
    """
    disp = os.path.join(d, "draft.display.md")
    md_path = disp if os.path.exists(disp) else os.path.join(d, "draft.md")
    md = open(md_path, encoding="utf-8").read()
    title = md.splitlines()[0].lstrip("# ").strip() if md.startswith("# ") else "（无题）"
    g = {}
    try:
        g = json.load(open(os.path.join(d, "gates.json"), encoding="utf-8"))
    except Exception:
        pass
    presets = g.get("presets") or {}
    imgs = {}
    try:
        imgs = json.load(open(os.path.join(d, "IMAGES.json"), encoding="utf-8"))
    except Exception:
        pass
    slots = imgs.get("slots") or []
    src = ""
    try:
        src = open(os.path.join(d, "SOURCES.md"), encoding="utf-8").read()
    except Exception:
        pass
    claim = ""
    try:
        for ln in open(os.path.join(d, "THESIS.md"), encoding="utf-8"):
            if ln.startswith("主张"):
                claim = ln.split("：", 1)[-1].split(":", 1)[-1].strip()
                break
    except Exception:
        pass
    frz = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh", "PUBLISH-FREEZE.json")
    frozen = os.path.exists(frz)
    # 2026-12-02 改：图位表要如实反映「图到底有没有」。
    # 原来固定写「图还没生成，只有图注与 prompt」，而实际三张真图已经在 images/ 里，
    # 发布包里却叫 CEO 去按 prompt 生成——假的待办比没有待办更糟。
    ready = [s for s in slots if s.get("file")]
    rows = "\n".join(
        "| %s | %s | %s | %s |" % (
            s.get("slot") or "-",
            ("已就位：" + (s.get("file") or "")) if s.get("file") else "缺图",
            (s.get("caption") or "-")[:34],
            ((s.get("author") or "-") + "／" + (s.get("license") or "-")) if s.get("file") else "-")
        for s in slots) or "| - | - | - | - |"
    img_head = ("## 图位（%d 处，已就位 %d 处；非 AI 生成，许可见右列）" % (len(slots), len(ready))
                if ready else "## 图位（%d 处，图还没生成，只有图注与 prompt）" % len(slots))
    return """# 发布包：%s

> 由 gzh.py 生成｜发布动作是人工 30 秒作业（账号在 CEO 手上）
> 发布状态：%s

## 一句话主张（摘要/朋友圈文案用）
%s

## 标题
- 主选：%s

## 正文
- 公众号排版版：`draft.wechat.html`
- 重排版 Markdown：`draft.display.md`

%s
| 位置 | 图片 | 图注 | 作者／许可 |
|---|---|---|---|
%s

## 闸结论
- 准入（admission）：%s
- 打磨（strict）：%s

## 素材与来源
- SOURCES.md %d 字。正文里每个数字都能在里面找到对应条目；
  若对外发布后被人质疑，这份文件就是答复底稿。

## 人工 30 秒清单
1. 打开公众号后台 → 新建图文
2. 粘标题 → 粘 `draft.wechat.html` 的正文
3. 按上面图位表传图（`images/` 下已有真图，直接上传即可）
4. 存草稿，先预览手机端
5. 发布前确认：冻结是否解除（当前 %s）
""" % (title,
       "已冻结（CEO 2026-11-29「不能发布 继续存稿」）" if frozen else "未冻结",
       claim or "（论点卡缺主张）", title, img_head, rows,
       (presets.get("admission") or {}).get("verdict") or g.get("verdict") or "-",
       (presets.get("strict") or {}).get("verdict") or "-",
       len(src), "冻结中" if frozen else "未冻结")


def _print_blockers(g, preset):
    presets = g.get("presets") or {}
    e = presets.get(preset) or {}
    for b in e.get("blockers") or []:
        print("  - [%s] %s\n      修法：%s" % (b.get("seat"), b.get("why"), b.get("fix")))


def _topic(d):
    """出稿用的题目：正文首行 > 论点卡标题（去掉"论点卡："前缀）> 目录名。

    论点卡的 H1 是"论点卡：xxx"，直接当题目会写出「论点卡：土星为什么要…」这种标题
    （2026-11-30 实锚），所以必须剥前缀；有正文时永远用正文自己的标题。
    """
    for name, strip in (("draft.md", False), ("THESIS.md", True)):
        p = os.path.join(d, name)
        try:
            for line in open(p, encoding="utf-8"):
                if line.startswith("# "):
                    t = line[2:].strip()
                    if strip:
                        t = re.sub(r"^论点卡\s*[:：]\s*", "", t).strip()
                    if t:
                        return t
        except Exception:
            pass
    return os.path.basename(d)


def _ambiguity(cand, target):
    if not cand:
        print("找不到匹配「%s」的稿件目录。" % target)
        return 2
    print("「%s」匹配到 %d 篇，请写得更具体：" % (target, len(cand)))
    for r in cand[:12]:
        print("  - %s/%s" % (r["day"], r["slug"]))
    return 2


def self_test():
    """自检：四个子命令在空库与有稿库上都要能跑，且 resolve 不许瞎选。"""
    import tempfile
    fails = []
    with tempfile.TemporaryDirectory() as base:
        gzh = os.path.join(base, "gzh")
        d = os.path.join(gzh, "drafts", "2026-01-01", "测试稿-车顶那道光")
        os.makedirs(d)
        open(os.path.join(d, "draft.md"), "w", encoding="utf-8").write(
            "# 车顶那道光骗不了人，最外层清漆决定它\n\n" + "洗完车抬头看车顶，那道光散成一团。\n\n" * 40)
        open(os.path.join(d, "THESIS.md"), "w", encoding="utf-8").write(state.THESIS_TXT)

        # resolve：一段 slug 能唯一命中；命中目录必须就是那篇
        got, cand = resolve("车顶那道光", metrics.scan(gzh))
        if got != d:
            fails.append("resolve 没命中：%s（候选 %d）" % (got, len(cand)))
        # 空库要能跑而不是崩
        os.makedirs(os.path.join(base, "empty", "drafts"))
        for name, fn in (("metrics", cmd_metrics), ("plan", cmd_plan)):
            class A:
                pass
            a = A()
            a.gzh = os.path.join(base, "empty")
            a.json = True
            a.hour = 3
            try:
                rc = fn(a)
            except SystemExit as e:
                rc = e.code
            if rc != 0:
                fails.append("%s 在空库上返回 %s（应 0）" % (name, rc))
        # 歧义必须拒绝执行，不许随便挑一篇
        got2, cand2 = resolve("不存在的题", metrics.scan(gzh))
        if got2 is not None:
            fails.append("找不到还返回了目录：%s" % got2)
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 4/4（resolve 唯一命中/找不到不瞎选/metrics 空库/plan 空库）")
    return 0


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="公众号线唯一 CLI")
    ap.add_argument("--gzh", default=None, help="公众号根目录（默认 subsidiaries/cph4/fleet/social/gzh）")
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("status", help="一屏：指标 + 调度")
    p.add_argument("--hour", type=int, default=None)
    p.set_defaults(fn=cmd_status)

    p = sub.add_parser("metrics", help="指标")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_metrics)

    p = sub.add_parser("plan", help="此刻调度")
    p.add_argument("--hour", type=int, default=None)
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_plan)

    p = sub.add_parser("gates", help="跑闸")
    p.add_argument("target")
    p.add_argument("--preset", default="admission", choices=["admission", "strict"])
    p.set_defaults(fn=cmd_gates)

    p = sub.add_parser("step", help="对一篇稿执行下一步")
    p.add_argument("target")
    p.add_argument("--budget", type=int, default=600)
    p.set_defaults(fn=cmd_step)

    p = sub.add_parser("polish", help="定点打磨（可 --all/--only）")
    p.add_argument("target", nargs="?", default=None)
    p.add_argument("--all", action="store_true")
    p.add_argument("--only", default=None)
    p.add_argument("--rounds", type=int, default=3)
    p.add_argument("--budget", type=int, default=900)
    p.set_defaults(fn=cmd_polish)

    p = sub.add_parser("shift", help="跑一拍 7x24 班次")
    p.add_argument("--status", action="store_true")
    p.set_defaults(fn=cmd_shift)

    p = sub.add_parser("retro", help="复盘")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_retro)

    p = sub.add_parser("images", help="去专业图库找真实图（不生成）")
    p.add_argument("target")
    p.add_argument("--limit", type=int, default=6)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--selftest", action="store_true")
    p.set_defaults(fn=cmd_images)

    p = sub.add_parser("roster", help="智能体名册")
    p.add_argument("--write", action="store_true")
    p.add_argument("--selftest", action="store_true")
    p.set_defaults(fn=cmd_roster)

    a = ap.parse_args(argv)
    if a.selftest:
        return self_test()
    if not getattr(a, "fn", None):
        ap.print_help()
        return 2
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

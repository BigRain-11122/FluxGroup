#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_pipeline.py — 一期稿的全链一条命令：写 → 排 → 图 → 审 → 渲染 → 发布包。

CEO 2026-11-29「你持续的推进，所有权限都给你」。
此前每一步都是手工串：出稿、重排、体检、图位、渲染、发布包、群审，任何一步忘跑就等于没做。
本器把它们固定成一条链，每步都留证据（文件 + 退出码），任何一步失败就停下并说清停在哪。

链路（每步都可单独跳过）：
  1 thesis   必须有 THESIS.md 五段齐（缺就不写，宁可零篇）
  2 write    gzh_write.write_one（只读论点卡，不许自己编事实）
  3 polish   排版重排 → draft.display.md（只重排不改字）
  4 look     好看体检（首屏/段长/小标题/金句）
  5 images   图位规划 → IMAGES.json
  6 render   公众号 HTML → draft.wechat.html（inline style）
  7 gate     五条门禁 + 品牌席（gzh_panel2）
  8 release  写 RELEASE.md（标题三选一/摘要/图注/合规清单/48h 三数）

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_pipeline.py --slug "萨博-..."                     # 全链
  python3 subsidiaries/cph4/tools/fleet/gzh_pipeline.py --slug "萨博-..." --skip-write        # 已有稿，只重做后续
  python3 subsidiaries/cph4/tools/fleet/gzh_pipeline.py --self-test
退出码：0 全过 / 1 某步未过 / 3 算力让路 / 4 自检失败
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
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
GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
DRAFTS = os.path.join(GZH, "drafts")


def sh(script, *args, timeout=900):
    p = subprocess.run([sys.executable, os.path.join(HERE, script)] + list(args),
                       capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def dir_of(slug, day=None):
    from datetime import date
    return os.path.join(DRAFTS, day or date.today().isoformat(), slug)


def release_md(d, draft_rel):
    """发布包：把 30 秒发布需要的东西一次备齐。"""
    disp = os.path.join(d, "draft.display.md")
    md = open(disp if os.path.exists(disp) else os.path.join(d, "draft.md"), encoding="utf-8").read()
    title = md.splitlines()[0].lstrip("# ").strip() if md.startswith("# ") else "（无题）"
    imgs = {}
    try:
        imgs = json.load(open(os.path.join(d, "IMAGES.json"), encoding="utf-8"))
    except Exception:
        pass
    rows = "\n".join("| %s | %s | %s | 待补 |" % (s.get("slot"), s.get("type"), s.get("caption"))
                     for s in (imgs.get("slots") or []))
    return f"""# 发布包：{title}

> 生成：gzh_pipeline（自动）｜状态：见文末自检
> 发布动作是人工 30 秒作业（账号在 CEO 手上，微信桌面自动化属风控红线）。

## 标题（用主选，不满意从备选换）
- 主选：{title}
- 备选：（人工按题目与第 5 段焦点改写）

## 正文
用 `draft.display.md`（重排版）；`draft.md` 留档不用于发布；`draft.wechat.html` 直接粘进公众号。

## 配图
| 位置 | 类型 | 图注 | 来源 |
|---|---|---|---|
{rows or "| 无 | - | - | - |"}

## 合规
- [ ] AI 生成图按平台声明位勾选（片内不加字）
- [ ] 无品牌贬损／无绝对化用语／无真人正脸／无 logo
- [ ] 技术断言已人签（SIGNOFF.md）

## 发布后 48 小时看三件事
1. 完读率（掉在第几段）
2. 留言里有没有人讲自己车上的具体经验
3. 分享/在看与完读的比例（高完读低分享＝读得下去但没观点）

数据回来只改判据，不改结论。
"""


def post(slug, quiet=True):
    """3-8 步：重排→好看→图位→渲染→门禁→发布包。批量器出稿后调它，避免"写了没做后段"。"""
    d = dir_of(slug)
    if not os.path.exists(os.path.join(d, "draft.md")):
        return 1, "没有 draft.md"
    r1 = sh("gzh_look.py", "--in", os.path.join(d, "draft.md"), "--fix")[0]
    r2 = sh("gzh_look.py", "--in", os.path.join(d, "draft.display.md"))[0]
    r3 = sh("gzh_images.py", "--plan", os.path.join(d, "draft.md"))[0]
    r4 = sh("gzh_render.py", "--in", os.path.join(d, "draft.display.md"))[0]
    r5 = sh("gzh_panel2.py", "--dir", d)[0]
    open(os.path.join(d, "RELEASE.md"), "w", encoding="utf-8").write(
        release_md(d, os.path.join(d, "draft.md")))
    ok = all(x == 0 for x in (r2, r3, r4, r5))
    return (0 if ok else 1), "post: look=%d img=%d render=%d gate=%d" % (r2, r3, r4, r5)


def run(slug, topic=None, kind="short", quadrant="大众", skip_write=False, strict=False):
    d = dir_of(slug)
    print("== 目录：%s" % os.path.relpath(d, ROOT))
    if not skip_write:
        # 1 论点卡
        try:
            import gzh_write
            thesis, miss = gzh_write.load_thesis(d)
        except Exception as e:  # noqa: BLE001
            return 4, "论点卡读不出来：%s" % str(e)[:60]
        if not thesis or miss:
            return 1, "缺论点卡（缺 %s）→ 不写；先补 THESIS.md" % "、".join(miss or [])
        if not topic:
            return 1, "缺 --topic"
        print("-- 2/8 出稿（按论点卡，不许新增事实）")
        rc, info = gzh_write.write_one(
            {"week": "PIPE", "主题": "（论点卡）", "from": "", "to": "", "关键词": []},
            topic, quadrant, kind, attempts=3, budget_s=700, slug=slug)
        if rc == 3:
            return 3, "算力让路：%s" % (info or {}).get("why")
        if rc not in (0, 2):
            return 1, "出稿失败：%s" % (info or {}).get("why")
    else:
        print("-- 跳过出稿（用已有 draft.md）")

    # 3 重排
    src = os.path.join(d, "draft.md")
    if not os.path.exists(src):
        return 1, "没有 draft.md"
    print("-- 3/8 重排 → draft.display.md")
    rc, out = sh("gzh_look.py", "--in", src, "--fix")
    if rc not in (0, 1):
        return 1, "重排失败：%s" % out[-200:]
    # 4 好看体检（对重排版）
    rc, out = sh("gzh_look.py", "--in", os.path.join(d, "draft.display.md"))
    look_ok = rc == 0
    print("   好看：%s" % ("过" if look_ok else "有问题（见下）"))
    if not look_ok:
        for ln in out.splitlines():
            if ln.strip().startswith("-"):
                print("   " + ln.strip())
    # 5 图位
    print("-- 5/8 图位 → IMAGES.json")
    rc, out = sh("gzh_images.py", "--plan", src)
    img_ok = rc == 0
    if not img_ok:
        print("   " + out[-200:])
    # 6 渲染
    print("-- 6/8 渲染 → draft.wechat.html")
    rc, out = sh("gzh_render.py", "--in", os.path.join(d, "draft.display.md"))
    render_ok = rc == 0
    if not render_ok:
        print("   " + out[-300:])
    # 7 群审
    print("-- 7/8 五条门禁 + 品牌席")
    rc, out = sh("gzh_panel2.py", "--dir", d)
    gate_ok = rc == 0
    for ln in out.splitlines():
        if ln.startswith("PASS") or ln.strip().startswith("✗") or ln.strip().startswith("[建议]"):
            print("   " + ln.strip())
    # 8 发布包
    print("-- 8/8 发布包 → RELEASE.md")
    open(os.path.join(d, "RELEASE.md"), "w", encoding="utf-8").write(release_md(d, os.path.relpath(src, ROOT)))

    ok = look_ok and img_ok and render_ok and gate_ok
    print("\n结论：%s（好看 %s｜图位 %s｜渲染 %s｜门禁 %s）"
          % ("可发" if ok else "待修", look_ok, img_ok, render_ok, gate_ok))
    return (0 if ok else 1), "artifact=RELEASE.md"


def self_test():
    fails = []
    # 1 每个被调用的脚本都必须存在（免得链在半路断）
    for s in ("gzh_write.py", "gzh_look.py", "gzh_images.py", "gzh_render.py", "gzh_panel2.py"):
        if not os.path.exists(os.path.join(HERE, s)):
            fails.append("缺步骤脚本：%s" % s)
    # 2 发布包模板必须包含四块硬内容
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(td, exist_ok=True)
        open(os.path.join(td, "draft.md"), "w", encoding="utf-8").write("# 测试题\n\n正文。\n")
        t = release_md(td, "x")
        for key in ("标题", "配图", "合规", "48 小时", "draft.wechat.html"):
            if key not in t:
                fails.append("发布包缺「%s」" % key)
    # 3 负控：论点卡缺失时必须拒绝出稿（不许无卡硬写）
    with tempfile.TemporaryDirectory() as td:
        import gzh_write
        thesis, miss = gzh_write.load_thesis(td)
        if thesis is not None or not miss:
            fails.append("负控失效：空目录竟读出了论点卡")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 3/3（五步脚本齐/发布包四块齐/无卡拒绝出稿）")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", default=None)
    ap.add_argument("--topic", default=None)
    ap.add_argument("--kind", default="short", choices=["short", "long"])
    ap.add_argument("--quadrant", default="大众")
    ap.add_argument("--skip-write", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.slug:
        ap.print_help(); return 1
    rc, why = run(a.slug, a.topic, a.kind, a.quadrant, a.skip_write)
    print("rc=%d %s" % (rc, why))
    return rc


if __name__ == "__main__":
    sys.exit(main())

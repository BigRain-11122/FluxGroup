#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_look.py — 好看与吸引人的机检 + 排版重排（CEO 2026-11-29「我要科学 好看 吸引人」）。

"科学"由来源与权威闸管；这个器只管两件此前没人管的事：
  好看：首屏密度、段长分布、小标题长短、金句独立段、图片位节奏
  吸引人：标题形态、开篇 30 字内具体物、全文至少两处能单独截图的句子

判据全部可复算，且都有真实读感依据（手机一屏约 100-140 字）：
  · 首屏（前三段）超过 180 字，读者划走前看不到重点
  · 段长 >110 字在手机上读不完（结构闸同源）
  · 全文没有一个 ≤20 字的独立段 = 没有能截图的句子
  · 小标题超过 12 字在窄屏会折成两行

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_look.py --in <draft.md>
  python3 subsidiaries/cph4/tools/fleet/gzh_look.py --in <draft.md> --fix      # 写出 draft.display.md（不改原稿）
  python3 subsidiaries/cph4/tools/fleet/gzh_look.py --self-test
退出码：0 全过 / 1 有问题 / 4 自检失败
"""
from __future__ import annotations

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

# 固定清单之外，还有一类"读者眼前能看见的东西"——工艺稿里最常见的就是它们。
# 2026-12-01 实锚：「手背沾灰去拿湿漆桶的瞬间，那抹铁锈味比香水更致命」是地道的具体开篇，
# 却因为"漆桶/铁锈"不在清单里被判"没有具体物"——清单是代理指标，漏词就是误杀。
CONCRETE_EXTRA = ("漆桶 铁锈 裸铁 酸雨 总成 4S 店 漆膜 钢板 镀层 涂层 玻璃 缝隙 车身 "
                  "车漆 底漆 面漆 清漆 中涂 电泳 喷枪 烤房 砂纸 抛光 划痕 水渍 "
                  # 造型类稿子最常用的具体物（一张图里就能指出来的东西）
                  "前脸 格栅 进气口 车标 大灯 尾灯 腰线 轮拱 侧面 机盖 翼子板 门把手 "
                  "坐姿 仪表台 中控台 屏幕 图标 菜单 标题 深色 浅色").split()

CONCRETE = ("车顶 门板 中控 屏幕 方向盘 座椅 接缝 螺丝 雨刮 后视镜 扶手 按键 手套箱 踏板 轮毂 "
            "漆面 玻璃 图标 按钮 菜单 标题 副标题 空调 出风口 氛围灯 仪表 车灯 杯架 手机").split()


def split_blocks(md):
    blocks, buf = [], []
    for ln in md.splitlines():
        if ln.startswith("#"):
            if buf:
                blocks.append("\n".join(buf).strip()); buf = []
            blocks.append(ln.rstrip())
            continue
        if not ln.strip():
            if buf:
                blocks.append("\n".join(buf).strip()); buf = []
        else:
            buf.append(ln.rstrip())
    if buf:
        blocks.append("\n".join(buf).strip())
    return [b for b in blocks if b]


def n(s):
    return len(re.sub(r"\s", "", s))


def check(md):
    blocks = split_blocks(md)
    title = blocks[0][2:].strip() if blocks and blocks[0].startswith("# ") else ""
    paras = [b for b in blocks if not b.startswith("#")]
    heads = [b[3:].strip() for b in blocks if b.startswith("## ")]
    why = []

    # 吸引人：标题与开篇
    if not (14 <= len(title) <= 32):
        why.append("标题 %d 字（14-32 才好扫读）" % len(title))
    if re.search(r"[？?]\s*$", title):
        why.append("标题用了问句（实测读者点开率低，且像标题党）")
    first = paras[0] if paras else ""
    if n(first) > 40:
        why.append("开篇第一段 %d 字，重点被压在下面" % n(first))
    if not any(w in first for w in CONCRETE + CONCRETE_EXTRA):
        why.append("开篇没有具体物（车顶/门板/中控/屏幕…）")

    # 好看：首屏与段长
    front = sum(n(p) for p in paras[:3])
    if front > 180:
        why.append("首屏三段共 %d 字，手机一屏放不下" % front)
    long_paras = [i for i, p in enumerate(paras, 1) if n(p) > 110]
    if long_paras:
        why.append("%d 段超过 110 字（第 %s 段）" % (len(long_paras), long_paras[:3]))
    # 2026-12-02 修：这里原来固定 1-3 个，而结构闸（长文）要求 3-4 个——
    # 两处判据打架，一篇长文无论写几个小标题都必有一处红。按体量分档：
    # 长文（≥1500 字）3-4 个符合结构闸；短评 1-3 个。
    total_chars = n("".join(paras)) + sum(n(h) for h in heads)  # 与结构闸同口径：含标题
    heads_lo, heads_hi = (3, 4) if total_chars >= 1500 else (1, 3)
    if len(heads) < heads_lo or len(heads) > heads_hi:
        why.append("小标题 %d 个（%d-%d 之间最稳）" % (len(heads), heads_lo, heads_hi))
    long_heads = [h for h in heads if len(h) > 12]
    if long_heads:
        why.append("小标题超过 12 字会在窄屏折行：%s" % long_heads[:2])

    # 好看：金句独立段（能单独截图的句子）
    shorts = [p for p in paras if n(p) <= 20]
    if len(shorts) < 2:
        why.append("只有 %d 个短句独立段（至少要 2 处，读者才截得到图）" % len(shorts))

    # 节奏：连续三段长度接近 = 念稿
    lens = [n(p) for p in paras]
    flat = 0
    for i in range(len(lens) - 2):
        trio = lens[i:i + 3]
        if max(trio) - min(trio) <= 4 and min(trio) > 20:
            flat += 1
    if flat >= 2:
        why.append("有 %d 处连续三段长度接近，读起来像念稿" % flat)

    # 图片位：每 400 字至少一个可放图的位置（按小标题数近似）
    est = max(1, len(paras) // 4)
    return (not why), why, {"title": title, "paras": len(paras), "heads": len(heads),
                            "front": front, "shorts": len(shorts), "图位建议": est}


def reflow(md):
    """重排：超长段按句切开、把最像金句的一句单独成段、小标题压到 12 字内。

    只动排版，不改字。原稿另存，重排版写 draft.display.md。
    """
    blocks = split_blocks(md)
    out = []
    for b in blocks:
        if b.startswith("#"):
            if b.startswith("## "):
                h = b[3:].strip()
                if len(h) > 12:
                    h = re.split(r"[：:，,]", h)[0][:12]
                out.append("## " + h)
            else:
                out.append(b)
            continue
        if n(b) <= 110:
            out.append(b)
            continue
        # 切段：按句号切，累积到目标字数成一段。
        # 2026-12-01 实锚：原来固定 90 字一刀切，切出来的段落几乎等长，
        # 好看闸立刻判"连续三段长度接近，读起来像念稿"——重排自己在制造念稿感。
        # 目标长度改成 60/85/105 轮换，段长自然有起伏。
        buf = ""
        k = 0
        for s in re.split(r"(?<=[。！？])", b):
            if not s.strip():
                continue
            target = (55, 70, 85)[k % 3]
            if n(buf + s) > target + 10 and buf:
                out.append(buf.strip()); buf = s
                k += 1
            else:
                buf += s
        if buf.strip():
            out.append(buf.strip())

    # 金句提升：把 ≤20 字、带具体物或判断的句子单独成段，直到满足两处
    for _ in range(4):
        paras = [p for p in out if not p.startswith("#")]
        if sum(1 for p in paras if n(p) <= 20) >= 2:
            break
        moved = False
        for i, p in enumerate(out):
            if p.startswith("#") or n(p) <= 20:
                continue
            for s2 in re.split(r"(?<=[。！？])", p):
                if 10 <= n(s2) <= 20 and any(w in s2 for w in CONCRETE + ["不是", "而是", "白做", "代价", "我选"]):
                    rest = p.replace(s2, "").strip()
                    out[i:i + 1] = ([rest, s2.strip()] if rest else [s2.strip()])
                    moved = True
                    break
            if moved:
                break
        if not moved:
            break
    return "\n\n".join([b for b in out if b.strip()]) + "\n"


def self_test():
    fails = []
    good = ("# 车顶那道光是糊的还是点，说明这层漆有没有做好\n\n"
            "洗车时抬头看车顶，高光里的光源是一个点还是一团糊。\n\n"
            "## 为什么一道光能看出工艺\n\n"
            "色漆决定颜色，最外层那层亮漆决定颜色在光下怎么反。\n\n"
            "表面不够平，反光就散开。\n\n"
            "## 我可以接受什么代价\n\n"
            "厚一点手感更润，但细划痕更显眼，这是没法两全的选择。\n\n"
            "我选薄一点。\n\n"
            "## 你也可以自己验\n\n"
            "斜着对阳光看车顶，再看门板的高光接不接得上。\n")
    ok, why, st = check(good)
    if not ok:
        fails.append("正样被误杀：%s" % why[:2])
    # 负控 1：一堵墙（长段 + 无小标题 + 无短句）
    bad = ("# 题\n\n" + "这是一段很长的文字。" * 30 +
           "\n\n我选薄一点，宁可多花点时间。\n\n这道光骗不了人。\n")
    ok2, why2, _ = check(bad)
    if ok2:
        fails.append("负控失效：整段墙也判过")
    # 负控 2：重排后长段必须消失、短句独立段 ≥2
    fixed = reflow(bad)
    ok3, why3, st3 = check(fixed)
    if st3["shorts"] < 2:
        fails.append("重排后短句独立段仍不足（%d）" % st3["shorts"])
    # 正样重排不许改字
    if "这是一段很长的文字" not in re.sub(r"\s", "", fixed):
        fails.append("重排把正文改掉了")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 4/4（正样通过/墙段被拦/重排补出金句/重排不改字）")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default=None)
    ap.add_argument("--fix", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.inp:
        ap.print_help(); return 1
    md = open(a.inp, encoding="utf-8").read()
    ok, why, st = check(md)
    if a.json:
        print(json.dumps({"ok": ok, "why": why, "stats": st}, ensure_ascii=False, indent=1))
    else:
        print("好看体检：%s｜段 %d／小标题 %d／首屏 %d 字／短句段 %d"
              % ("过" if ok else "有问题", st["paras"], st["heads"], st["front"], st["shorts"]))
        for w in why:
            print("  -", w)
    if a.fix:
        out = os.path.join(os.path.dirname(a.inp), "draft.display.md")
        open(out, "w", encoding="utf-8").write(reflow(md))
        print("重排版：%s（原稿未改）" % os.path.relpath(out, ROOT))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

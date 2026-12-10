#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_render.py — 把重排稿渲染成可直接粘进公众号的 HTML（inline style 写死排版）。

CEO 2026-11-29：「所有的行文，行距，字号，配图，文笔，风格等都要高要求」。
公众号编辑器默认排版按"能看"设计，不是按"读得舒服"设计：行高偏紧、段间没呼吸、
图注和正文同字号。这些必须在渲染时写死——所以本器只输出 inline style，不依赖任何 CSS 类。

规格正身：RESEARCH/TYPO-v1.json（16px/1.8/0.5px、段间 1.6em、左右 18px、小标题 18px
上距 2.2em、金句居中加粗、图注 13px #9a9a9a）。

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_render.py --in draft.display.md            # 出 draft.wechat.html
  python3 subsidiaries/cph4/tools/fleet/gzh_render.py --in draft.display.md --check    # 只体检不渲染
  python3 subsidiaries/cph4/tools/fleet/gzh_render.py --self-test
"""
from __future__ import annotations

import argparse
import html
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
SPEC = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh", "RESEARCH", "TYPO-v1.json")


def spec():
    return json.load(open(SPEC, encoding="utf-8"))


def px(v, d="16px"):
    return v or d


def styles():
    s = spec()
    t = s["typo"]
    body = ("font-size:%s;line-height:%s;letter-spacing:%s;color:%s;font-weight:%s;"
            "margin:0 0 %s 0;padding:0 %s;text-indent:0;text-align:left;"
            % (px(t["正文"]["字号"]), t["正文"]["行高"], t["正文"]["字间距"],
               t["正文"]["颜色"], t["正文"]["字重"], t["段距"]["段间"], t["页边距"]["左右"]))
    head = ("font-size:%s;font-weight:%s;color:%s;margin:%s 0 %s 0;line-height:1.5;"
            "letter-spacing:0.5px;" % (px(t["小标题"]["字号"]), t["小标题"]["字重"],
                                       t["小标题"]["颜色"], t["小标题"]["上距"],
                                       t["小标题"]["下距"]))
    quote = ("font-size:%s;font-weight:%s;color:%s;margin:%s 0;text-align:center;"
             "line-height:1.6;" % (t["金句段"]["字号"], t["金句段"]["字重"],
                                   t["金句段"]["颜色"], t["金句段"]["上下距"]))
    cap = ("font-size:%s;color:%s;text-align:center;margin:%s 0 0 0;line-height:1.5;"
           "letter-spacing:0.3px;" % (t["图注"]["字号"], t["图注"]["颜色"], t["图注"]["上距"]))
    return {"body": body, "head": head, "quote": quote, "caption": cap,
            "img": "width:100%%;border-radius:%s;display:block;margin:%s auto 0 auto;"
                   % (t["配图"]["圆角"], t["配图"]["上下距"])}


def n(s):
    return len(re.sub(r"\s", "", s))


QUOTE_MARKS = ("不是", "而是", "我选", "我建议", "宁可", "白做", "代价", "才是", "只剩", "刚需", "骗不了")


def looks_quote(p):
    """金句：≤20 字 + 带判断标记。

    2026-11-29 自检实锚：原来只判"≤20 字"，于是「第一段。」这种短段也走金句样式，
    正文样式一条都渲染不出来——短不等于金句，金句必须有判断。
    """
    if n(p) > 20 or re.match(r"^\s*\d[.、)]", p):
        return False
    return any(k in p for k in QUOTE_MARKS)


def render(md, images=None):
    st = styles()
    out = []
    blocks, buf = [], []
    for ln in md.splitlines():
        if ln.startswith("#"):
            if buf:
                blocks.append("\n".join(buf).strip()); buf = []
            blocks.append(ln.rstrip())
        elif not ln.strip():
            if buf:
                blocks.append("\n".join(buf).strip()); buf = []
        else:
            buf.append(ln.rstrip())
    if buf:
        blocks.append("\n".join(buf).strip())

    title_done = False
    img_slots = list((images or {}).get("slots") or [])
    # 2026-12-02 修：正文里自带 ![](path) 时，按它自己的位置出真图；
    # IMAGES.json 的 slot 只用于「正文没写图」的旧路径。
    # 原来的行为是每段都 pop 一个 slot、src 写占位符 [首图]，于是
    # ①真图 Markdown 被 html.escape 成一行字，②前四段各插一张 src="[首图]" 的空图。
    # 闸是绿的（它只查 inline style），产物却不能用——这类假绿必须堵在渲染器里。
    has_md_img = any(re.match(r"^!\[[^\]]*\]\([^)]+\)$", b.strip()) for b in blocks)
    if has_md_img:
        img_slots = []
    for b in blocks:
        if b.startswith("# "):
            out.append('<h1 style="%s">%s</h1>' % (st["head"], html.escape(b[2:].strip())))
            title_done = True
            continue
        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", b.strip())
        if m_img:
            cap, src = m_img.group(1).strip(), m_img.group(2).strip()
            out.append('<figure style="margin:0;padding:0;">'
                       '<img src="%s" alt="%s" style="%s"/>'
                       '<figcaption style="%s">%s</figcaption></figure>'
                       % (html.escape(src), html.escape(cap),
                          st["img"], st["caption"], html.escape(cap)))
            continue
        if b.startswith("## "):
            out.append('<h2 style="%s">%s</h2>' % (st["head"], html.escape(b[3:].strip())))
            continue
        body = re.sub(r"\s+", " ", b).strip()
        if looks_quote(body):
            out.append('<p style="%s">%s</p>' % (st["quote"], html.escape(body)))
        else:
            out.append('<p style="%s">%s</p>' % (st["body"], html.escape(body)))
        # 图位：首图放标题后，其余跟在小标题段落后。
        # 2026-12-02 修：没有真文件就**不插图**。
        # 原来无条件输出 <img src="[首图]">，粘进公众号是一串破图，
        # 而闸只查 inline style，照样判绿——产物不能用而闸是绿的，属假绿。
        # 宁缺不脏：这一篇没有图，就让它没有图，图注与 prompt 留在 IMAGES.json 里等人补。
        if img_slots:
            slot = img_slots.pop(0)
            src = (slot.get("file") or "").strip()
            if not src or src.startswith("["):
                continue
            out.append('<figure style="margin:0;padding:0;">'
                       '<img src="%s" alt="%s" style="%s"/>'
                       '<figcaption style="%s">%s</figcaption></figure>'
                       % (html.escape(src), html.escape(slot.get("caption") or ""),
                          st["img"], st["caption"], html.escape(slot.get("caption") or "")))
    if not title_done:
        out.insert(0, '<h1 style="%s">未命名</h1>' % st["head"])
    return "\n".join(out) + "\n"


def check(html_text, md=""):
    """渲染结果自查：排版必须写在 inline style 里，且禁项不许出现。"""
    s = spec()
    t = s["typo"]
    why = []
    need = [
        ("行高", 'line-height:%s' % t["正文"]["行高"]),
        ("字号", 'font-size:%s' % t["正文"]["字号"]),
        ("字间距", 'letter-spacing:%s' % t["正文"]["字间距"]),
        ("左右边距", 'padding:0 %s' % t["页边距"]["左右"]),
        ("段间", 'margin:0 0 %s 0' % t["段距"]["段间"]),
    ]
    for name, frag in need:
        if frag not in html_text:
            why.append("缺%s：%s" % (name, frag))
    if "<style" in html_text or "class=" in html_text:
        why.append("用了 style 标签或 class（公众号会丢样式，必须 inline）")
    if re.search(r"<i>|<em>|font-style:italic", html_text):
        why.append("出现斜体（移动端中文斜体最丑）")
    if re.search(r"text-decoration:underline", html_text):
        why.append("出现下划线")
    if "<figure" in html_text and "<figcaption" not in html_text:
        why.append("有图无图注")
    if md:
        # 套话开篇单独判：正文第一段以"随着/近年来/在当前"起手就是通稿腔
        first = next((ln.strip() for ln in md.splitlines()
                      if ln.strip() and not ln.startswith("#")), "")
        if re.match(r"^(随着|近年来|在当前|众所周知)", first):
            why.append("开篇是套话（随着/近年来/在当前）")
        if re.search(r"总而言之|综上所述", md):
            why.append("出现总结腔（总而言之/综上所述）")
        for bad in s["style"]["禁项"]:
            kw = bad.split("/")[0].split("（")[0].strip()
            if kw and kw in md and kw not in ("随着…近年来…",):
                why.append("正文出现禁项：%s" % kw)
    return (not why), why


def self_test():
    fails = []
    md = ("# 车顶那道光，决定这层漆做没做好\n\n"
          "洗车时抬头看车顶，高光散成一团。\n\n"
          "这不是工艺问题，是没流平。\n\n"
          "## 四层里最上面那层管反光\n\n"
          "色漆定颜色，最外层决定颜色在光下怎么反。\n\n"
          "## 我选薄一点\n\n"
          "厚了手感润，但细划痕更显眼。\n\n"
          "我选薄一点。\n")
    imgs = {"slots": [{"slot": "首图", "caption": "中控台上没有杯架——看层的顺序"}]}
    out = render(md, imgs)
    ok, why = check(out, md)
    if not ok:
        fails.append("正样被判红：%s" % why[:3])
    # 金句应当居中加粗
    if "text-align:center" not in out:
        fails.append("金句没有居中处理")
    # 2026-12-02 改：没有真文件的 slot 不许渲染成 <img src="[首图]">
    # （粘进公众号是一串破图，而闸只查 inline style，会判绿）
    if '<img src="[' in out:
        fails.append("没有真文件却渲染了占位图")
    if "figcaption" in out:
        fails.append("没有真文件却输出了图注")
    # 正控：给出真文件时，图与图注都要渲染
    out2 = render(md, {"slots": [{"slot": "首图", "file": "images/demo.jpg",
                                  "caption": "中控台上没有杯架——看层的顺序"}]})
    if "<img" not in out2 or "figcaption" not in out2:
        fails.append("有真文件却没渲染图与图注")
    # 负控 1：把行高改掉，check 必须红
    bad = out.replace("line-height:1.8", "line-height:1.4")
    if check(bad, md)[0]:
        fails.append("负控失效：行高被改也判过")
    # 负控 2：加了斜体，必须红
    if check(out.replace("<p ", "<p style=\"font-style:italic\" "), md)[0]:
        fails.append("负控失效：斜体也判过")
    # 负控 3：正文出现套话，必须红
    if check(render("# 题\n\n随着新能源汽车市场的发展，情况变了。\n"), "# 题\n\n随着新能源汽车市场的发展，情况变了。\n")[0]:
        fails.append("负控失效：套话开篇也判过")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 5/5（inline 规格齐/金句居中/图注在/行高负控/斜体负控+套话负控）")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=False)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.inp:
        ap.print_help(); return 1
    md = open(a.inp, encoding="utf-8").read()
    ipath = os.path.join(os.path.dirname(a.inp), "IMAGES.json")
    images = json.load(open(ipath, encoding="utf-8")) if os.path.exists(ipath) else None
    out = render(md, images)
    ok, why = check(out, md)
    print("渲染体检：%s" % ("过" if ok else "有问题"))
    for w in why:
        print("  -", w)
    dest = os.path.join(os.path.dirname(a.inp), "draft.wechat.html")
    open(dest, "w", encoding="utf-8").write(out)
    print("公众号 HTML：%s（全 inline style，可直接粘贴）" % os.path.relpath(dest, ROOT))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

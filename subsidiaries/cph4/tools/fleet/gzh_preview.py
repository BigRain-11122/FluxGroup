#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_preview.py — 生成"手机预览页"：在不动账号的前提下看真实观感。

为什么需要它：公众号后台要登录态与浏览器驱动（playwright/browserd），这两样随时可能不在；
但"这篇发出去长什么样"必须能立刻看到。所以把同一份 `draft.wechat.html` 包进手机框，
配上标题、正文、真图与署名，用浏览器打开就是接近真机的效果——粘贴进后台也是同一份 HTML。

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_preview.py --dir <稿件目录>      # 生成 preview.html
  python3 subsidiaries/cph4/tools/fleet/gzh_preview.py --dir <稿件目录> --open
  python3 subsidiaries/cph4/tools/fleet/gzh_preview.py --self-test
"""
from __future__ import annotations

import argparse
import glob
import html
import json
import os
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


def _read(p, default=""):
    try:
        return open(p, encoding="utf-8").read()
    except Exception:
        return default


def images_of(d):
    """按图位顺序取真图；manifest 里的 slot 顺序为准，没图就跳过。"""
    man = {}
    try:
        man = json.load(open(os.path.join(d, "IMAGES-SOURCED.json"), encoding="utf-8"))
    except Exception:
        pass
    out = []
    for it in man.get("items") or []:
        if it.get("state") != "sourced" or not it.get("file"):
            continue
        p = os.path.join(d, "images", it["file"])
        if os.path.exists(p):
            out.append({"path": p, "license": it.get("license") or "",
                        "author": it.get("author") or "",
                        "page": it.get("page_url") or ""})
    if not out:
        for p in sorted(glob.glob(os.path.join(d, "images", "*"))):
            if os.path.isfile(p):
                out.append({"path": p, "license": "", "author": "", "page": ""})
    return out


def build(d, max_w=414):
    body = _read(os.path.join(d, "draft.wechat.html"))
    if body:
        # 正文 HTML 自带一个 h1（标题），预览壳里已经有标题，去掉重复的那个
        import re as _re
        body = _re.sub(r"^\s*<h1[^>]*>.*?</h1>\s*", "", body, count=1, flags=_re.S)
    if not body:
        body_md = _read(os.path.join(d, "draft.display.md")) or _read(os.path.join(d, "draft.md"))
        import re
        body = ""
        for para in [x.strip() for x in body_md.split("\n\n") if x.strip()]:
            if para.startswith("# "):
                continue
            if para.startswith("## "):
                body += '<h2 style="font-size:17px;font-weight:600;margin:1.8em 0 .8em">%s</h2>' % html.escape(para[3:])
            else:
                body += '<p style="font-size:16px;line-height:1.85;margin:0 0 1.1em;color:#333">%s</p>' % html.escape(para)
    title = ""
    for src in (os.path.join(d, "draft.md"), os.path.join(d, "draft.display.md")):
        for ln in _read(src).splitlines():
            if ln.startswith("# "):
                title = ln[2:].strip()
                break
        if title:
            break
    imgs = images_of(d)
    rel = os.path.relpath(d, os.path.dirname(__file__))
    img_html = ""
    # 2026-12-02 修：正文 HTML 里已经有 <figure>（图在正文该在的位置）时，
    # 不许再在顶部叠一组「图 1/图 2…」的图库。
    # 实锚：这篇正文三张真图位置正确，预览顶部却又多出 slot01/slot02 两张，
    # 同一张中控屏出现两次，读者第一眼看到的是重复配图。
    if "<figure" in body:
        imgs = []
    for i, im in enumerate(imgs, 1):
        src = os.path.relpath(im["path"], d)
        cap = "图 %d" % i
        credit = " ｜ ".join(x for x in (im["author"], im["license"]) if x)
        # preview.html 就生成在稿件目录里，图片用相对路径 images/xxx
        img_html += ('<figure style="margin:1.4em 0"><img src="%s" style="width:100%%;border-radius:6px;display:block">'
                     '<figcaption style="font-size:12px;color:#999;margin-top:6px;line-height:1.6">%s%s</figcaption></figure>'
                     % (os.path.join("images", os.path.basename(im["path"])),
                        cap, ("｜" + credit) if credit else ""))
    credits = _read(os.path.join(d, "CREDITS.md"))
    credit_block = ""
    if credits:
        credit_block = ('<details style="margin-top:2em"><summary style="font-size:12px;color:#888">'
                        '图片来源与署名</summary><pre style="font-size:11px;color:#888;white-space:pre-wrap">'
                        '%s</pre></details>' % html.escape(credits[:1200]))
    return """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s · 公众号预览</title></head>
<body style="margin:0;background:#f2f2f2;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC',sans-serif">
<div style="max-width:%dpx;margin:0 auto;background:#fff;min-height:100vh;box-shadow:0 0 24px rgba(0,0,0,.06)">
<div style="padding:22px 20px 8px">
<h1 style="font-size:21px;line-height:1.45;color:#111;margin:0 0 10px;font-weight:700">%s</h1>
<div style="font-size:13px;color:#9a9a9a;margin-bottom:18px">公众号预览 ｜ 本地生成，未发布</div>
%s
%s
<div style="height:1px;background:#eee;margin:26px 0 14px"></div>
%s
<div style="padding:18px 0 40px;font-size:12px;color:#bbb">— 底 —</div>
</div></div></body></html>""" % (html.escape(title or "未命名"), max_w, html.escape(title or "未命名"),
                                 img_html, body, credit_block)


def main(argv=None):
    ap = argparse.ArgumentParser(description="公众号手机预览")
    ap.add_argument("--dir", default=None)
    ap.add_argument("--open", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            open(os.path.join(td, "draft.md"), "w", encoding="utf-8").write(
                "# 测试标题\n\n第一段。\n\n## 小标题\n\n第二段。\n")
            os.makedirs(os.path.join(td, "images"), exist_ok=True)
            open(os.path.join(td, "images", "a.jpg"), "wb").write(b"\xff\xd8\xff\xd9")
            doc = build(td)
            ok = ("测试标题" in doc and "第一段" in doc and "img" in doc
                  and "公众号预览" in doc)
            print("SELF-TEST " + ("OK 4/4（标题/正文/图片/壳）" if ok else "FAIL"))
            return 0 if ok else 4
    if not a.dir:
        ap.error("--dir 必填")
    doc = build(a.dir)
    out = os.path.join(a.dir, "preview.html")
    open(out, "w", encoding="utf-8").write(doc)
    print("已生成：%s（%d 字节）" % (out, len(doc.encode())))
    if a.open:
        import subprocess
        subprocess.Popen(["open", out])
        print("已在浏览器打开")
    return 0


if __name__ == "__main__":
    sys.exit(main())

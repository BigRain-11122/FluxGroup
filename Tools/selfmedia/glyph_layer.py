# -*- coding: utf-8 -*-
"""glyph_layer.py - 真实楔文字形层：用本机 Segoe UI Historic（seguihis.ttf，2687 个楔文码位）出字，压印到板/关键帧上。

为什么要有它：图像模型写不出楔形文字——整墙只会是清一色的重复符号（2026-12-03 目检 loc-cuneiform-wall v2/v2b、
prop-tablet-clay v2 实锚），而总档把「AI 生成楔形字形」列为判负项。字是这首歌的主角，必须用真字。

  出字层（透明 RGBA，白字）：
    python glyph_layer.py signs --out layer.png [--rows 12 --cols 18 --cell 74x64] [--count 911] [--divider 3 --rule]
                                   [--text "𒀭𒈗"] [--size WxH] [--seed 7]
  压印（阴刻：字口下凹，光从 --light 方向来）：
    python glyph_layer.py apply --base plate.png --layer layer.png --out out.png
                                   [--quad x0,y0,x1,y1,x2,y2,x3,y3] [--depth 0.55 --rim 0.30 --light ul]
  描金（阳字：字符自己发光，金色字符墙 / 片尾字存）：
    python glyph_layer.py apply --base black.png --layer layer.png --out gold.png --ink "#E3B65A" [--glow 0.6]
  透明金字条（装配站叠在成片上）：
    python glyph_layer.py strip --out strip.png --rows 1 --cols 14 [--cell 90x90]
规矩：只取已赋值码位（基本区 0x12000–0x1236E），逐个渲染并与 .notdef 比对剔除缺字；排布=识字表式（横向成行、
竖楔分词），不是某篇法典原文——卡上如实标注。
"""
import argparse, io, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "seguihis.ttf")
ASSIGNED = [(0x12000, 0x1236E)]
NOTDEF_PROBE = 0x12400   # 未赋值码位 = 字体的 .notdef
DIVIDER = 0x12079        # 竖楔 DIŠ，行内分词
LIGHTS = {"ul": (-1.0, -1.0), "ur": (1.0, -1.0), "ll": (-1.0, 1.0), "lr": (1.0, 1.0), "l": (-1.0, 0.0), "r": (1.0, 0.0)}


def _font(px):
    return ImageFont.truetype(FONT, px)


def _glyph_mask(ch, px, font):
    im = Image.new("L", (px * 3, px * 3), 0)
    ImageDraw.Draw(im).text((px, px), ch, font=font, fill=255)
    return np.asarray(im, dtype=np.float32) / 255.0


def good_codepoints(count=None):
    """能渲染且不是 .notdef 的码位列表（结果缓存到层目录旁，省得每次重算）。"""
    font = _font(48)
    nd = _glyph_mask(chr(NOTDEF_PROBE), 48, font)
    nd_sum = float(nd.sum())
    out = []
    for lo, hi in ASSIGNED:
        for cp in range(lo, hi + 1):
            g = _glyph_mask(chr(cp), 48, font)
            s = float(g.sum())
            if s < 8:
                continue
            if nd_sum > 0 and abs(s - nd_sum) / nd_sum < 0.02 and float(np.abs(g - nd).sum()) / max(s, 1) < 0.15:
                continue
            out.append(cp)
    return out if count is None else out[:count]


def cmd_signs(a):
    W, H = (int(x) for x in a.size.lower().split("x"))
    cw, chh = (int(x) for x in a.cell.lower().split("x"))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    px = int(min(cw, chh) * 0.84)
    font = _font(px)
    rnd = random.Random(a.seed)
    if a.text:
        chars = [c for c in a.text if c.strip()]
    else:
        cps = good_codepoints()
        rnd.shuffle(cps)
        chars = [chr(c) for c in cps]
    k = 0
    x0, y0 = (W - a.cols * cw) // 2 + cw // 2, (H - a.rows * chh) // 2 + chh // 2
    for r in range(a.rows):
        for c in range(a.cols):
            if a.text:
                ch = chars[k % len(chars)]
            else:
                ch = chars[(k * 7 + r * 13) % len(chars)]
            k += 1
            d.text((x0 + c * cw, y0 + r * chh), ch, font=font, fill=(255, 255, 255, 255), anchor="mm")
            if a.divider and (c % a.divider == a.divider - 1) and c < a.cols - 1:
                d.text((x0 + c * cw + cw // 2, y0 + r * chh), chr(DIVIDER), font=_font(int(px * 0.7)),
                       fill=(255, 255, 255, 255), anchor="mm")
        if a.rule and r < a.rows - 1:
            y = y0 + r * chh + chh // 2
            d.line([(x0 - cw // 2, y), (x0 + (a.cols - 1) * cw + cw // 2, y)], fill=(255, 255, 255, 90), width=max(1, px // 40))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    layer.save(a.out)
    print("signs: %s %dx%d rows=%d cols=%d px=%d distinct=%d" % (a.out, W, H, a.rows, a.cols, px, len(set(chars))))
    return 0


def _persp_coeffs(dst, src):
    """把 src 四角(层) 映到 dst 四角(底图) 的透视系数（PIL 文档配方）。角序：左上、左下、右下、右上。"""
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    return np.linalg.lstsq(np.array(A, dtype=float), np.array(B, dtype=float), rcond=None)[0]


def _shift(m, dx, dy):
    """out[y, x] = m[y - dy, x - dx]（越界补 0）。"""
    dx, dy = int(round(dx)), int(round(dy))
    h, w = m.shape
    out = np.zeros_like(m)
    ys0, ys1 = max(0, dy), min(h, h + dy)
    xs0, xs1 = max(0, dx), min(w, w + dx)
    if ys1 > ys0 and xs1 > xs0:
        out[ys0:ys1, xs0:xs1] = m[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
    return out


def cmd_apply(a):
    base = Image.open(a.base).convert("RGB")
    layer = Image.open(a.layer)
    if layer.mode != "RGBA":
        layer = layer.convert("RGBA")
    alpha = layer.getchannel("A")
    if a.quad:
        q = [float(x) for x in a.quad.split(",")]
        dst = [(q[0], q[1]), (q[2], q[3]), (q[4], q[5]), (q[6], q[7])]
        w, h = layer.size
        src = [(0, 0), (0, h), (w, h), (w, 0)]
        alpha = alpha.transform(base.size, Image.PERSPECTIVE, list(_persp_coeffs(dst, src)), Image.BICUBIC)
    else:
        if alpha.size != base.size:
            alpha = alpha.resize(base.size, Image.LANCZOS)
    m = np.asarray(alpha, dtype=np.float32) / 255.0
    b = np.asarray(base, dtype=np.float32) / 255.0
    s = float(a.strength)
    if a.ink:
        ink = np.array([int(a.ink[i:i + 2], 16) / 255.0 for i in (1, 3, 5)], dtype=np.float32)
        mm = (m * s)[..., None]
        out = b * (1 - mm) + ink * mm
        if a.glow > 0:
            g = np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(2, base.size[0] // 300))), dtype=np.float32) / 255.0
            out = out + (ink[None, None, :] * (a.glow * 0.55 * s)) * g[..., None]
        out = np.clip(out, 0, 1)
    else:
        lx, ly = LIGHTS[a.light]
        # 整个字形先压暗（实心凹槽），再叠两条窄边带：受光侧内壁提亮、背光侧内壁再压暗。
        # 边带先放大 4 倍求再缩回，亚像素宽的边才不断成锯齿；边带取 0.8px——细笔画（≈4px）才不会被边带吃成"描边字"。
        k = 4
        band = 0.8 * k
        big = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((m.shape[1] * k, m.shape[0] * k), Image.BILINEAR), dtype=np.float32) / 255.0
        hi = np.clip(big - _shift(big, lx * band, ly * band), 0, 1)
        sh = np.clip(big - _shift(big, -lx * band, -ly * band), 0, 1)
        sz = (m.shape[1], m.shape[0])
        hi = np.asarray(Image.fromarray((hi * 255).astype(np.uint8)).resize(sz, Image.BILINEAR), dtype=np.float32) / 255.0
        sh = np.asarray(Image.fromarray((sh * 255).astype(np.uint8)).resize(sz, Image.BILINEAR), dtype=np.float32) / 255.0
        out = b * (1 - a.depth * s * m[..., None]) * (1 - 0.45 * s * sh[..., None]) + (a.rim * s * hi)[..., None]
        out = np.clip(out, 0, 1)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(a.out)
    print("apply: %s base=%s quad=%s ink=%s" % (a.out, os.path.basename(a.base), "yes" if a.quad else "no", a.ink or "-"))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("signs"); p.add_argument("--out", required=True); p.add_argument("--rows", type=int, default=12)
    p.add_argument("--cols", type=int, default=18); p.add_argument("--cell", default="74x64"); p.add_argument("--count", type=int, default=None)
    p.add_argument("--divider", type=int, default=3); p.add_argument("--rule", action="store_true"); p.add_argument("--text", default="")
    p.add_argument("--size", default="1344x768"); p.add_argument("--seed", type=int, default=7)
    p = sub.add_parser("apply"); p.add_argument("--base", required=True); p.add_argument("--layer", required=True); p.add_argument("--out", required=True)
    p.add_argument("--quad", default=""); p.add_argument("--depth", type=float, default=0.55); p.add_argument("--rim", type=float, default=0.30)
    p.add_argument("--light", default="ul"); p.add_argument("--ink", default=""); p.add_argument("--glow", type=float, default=0.0)
    p.add_argument("--strength", type=float, default=1.0)
    p = sub.add_parser("strip"); p.add_argument("--out", required=True); p.add_argument("--rows", type=int, default=1)
    p.add_argument("--cols", type=int, default=14); p.add_argument("--cell", default="90x90"); p.add_argument("--text", default="")
    p.add_argument("--size", default="1344x768"); p.add_argument("--seed", type=int, default=11)
    a = ap.parse_args()
    return {"signs": cmd_signs, "apply": cmd_apply, "strip": cmd_signs}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())

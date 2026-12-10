#!/usr/bin/env python3
"""make_tile.py - 生成第一块 12m 2D 体素块（固定俯视角）。

规格见 ../SPEC.md。输出：
  data/tile-12m-001.png        成品（384x384，32px/m）
  data/tile-12m-001-grid.png   同图叠 1m/4m 网格，用于核对 12m 网格
  data/tile-12m-001@2x.png     2 倍放大（768x768），最近邻，供肉眼检查

确定性：自写线性同余取噪声，不用 random，同一输入必得同一字节。
"""
import os
from PIL import Image, ImageDraw, ImageFilter

M = 32
N = 12
S = subsidiaries/cph4/tools/asset_index.py * N
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, '..', 'data'))

# 低饱和城市色板
ASPHALT = (56, 59, 64)
LANE = (196, 183, 146)
SIDEWALK = (174, 166, 150)
SIDEWALK_D = (154, 147, 133)
CURB = (126, 120, 108)
LOT = (146, 139, 123)
LOT_D = (132, 125, 110)
WALL = (122, 110, 94)
WALL_D = (100, 90, 76)
ROOF = (152, 140, 121)
ROOF_D = (128, 118, 102)
METAL = (110, 118, 124)
METAL_D = (86, 93, 98)
POLE = (58, 60, 64)
TREE_A = (92, 116, 78)
TREE_B = (76, 98, 64)
TREE_C = (108, 132, 92)
BENCH = (146, 108, 72)
BENCH_D = (112, 82, 54)
HYDRANT = (170, 80, 68)
PLANTER = (120, 112, 98)


def px(m):
    return int(round(m * subsidiaries/cph4/tools/asset_index.py))


def mix(base, tint, t):
    """按比例把 tint 混进 base，得到不透明色（避免 alpha 在 RGB 图上失效）。"""
    return tuple(int(round(base[i] * (1 - t) + tint[i] * t)) for i in range(3))


class LCG:
    def __init__(self, seed=20261202):
        self.s = seed

    def r(self, n):
        self.s = (1103515245 * self.s + 12345) & 0x7FFFFFFF
        return self.s % n


def soft_shadow(size, shapes, blur=4, alpha=64, off=0.18):
    """在独立图层上画阴影再模糊，避免硬黑块。"""
    lay = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, 'RGBA')
    o = px(off)
    for kind, box, *rest in shapes:
        b = [box[0] + o, box[1] + o, box[2] + o, box[3] + o]
        if kind == 'rect':
            d.rectangle(b, fill=(0, 0, 0, alpha))
        else:
            d.ellipse(b, fill=(0, 0, 0, alpha))
    return lay.filter(ImageFilter.GaussianBlur(blur))


def block(d, x, y, w, h, color, dark=None, hi=True, bevel=3):
    x0, y0, x1, y1 = px(x), px(y), px(x + w), px(y + h)
    d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=color)
    if hi:
        d.rectangle([x0, y0, x1 - 1, y0 + 1], fill=mix(color, (255, 255, 255), 0.16))
        d.rectangle([x0, y0, x0 + 1, y1 - 1], fill=mix(color, (255, 255, 255), 0.10))
    if dark and bevel > 0:
        d.rectangle([x0, y1 - bevel, x1 - 1, y1 - 1], fill=dark)
        d.rectangle([x1 - bevel, y0, x1 - 1, y1 - 1], fill=dark)


def speckle(d, x, y, w, h, count, base, ink, t, rng):
    c = mix(base, ink, t)
    for _ in range(count):
        sx = px(x + rng.r(1000) / 1000.0 * w)
        sy = px(y + rng.r(1000) / 1000.0 * h)
        d.point((sx, sy), fill=c)


def lamp_pool(size, cx, cy, r_m):
    """径向光池：多层递减椭圆，避免一块死白。"""
    lay = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, 'RGBA')
    steps = 9
    for i in range(steps):
        r = px(r_m) * (1 - i / steps)
        a = int(10 + 7 * i)
        d.ellipse([px(cx) - r, px(cy) - r, px(cx) + r, px(cy) + r],
                  fill=(255, 231, 170, a))
    return lay.filter(ImageFilter.GaussianBlur(6))


def main():
    rng = LCG()
    img = Image.new('RGBA', (S, S), ASPHALT + (255,))

    # ---------- 地面 ----------
    d = ImageDraw.Draw(img, 'RGBA')
    d.rectangle([0, px(6), S - 1, S - 1], fill=ASPHALT)
    d.rectangle([0, 0, S - 1, px(5) - 1], fill=LOT)
    # 沥青颗粒
    speckle(d, 0, 6, N, 6, 700, ASPHALT, (255, 255, 255), 0.045, rng)
    speckle(d, 0, 6, N, 6, 500, ASPHALT, (0, 0, 0), 0.07, rng)
    # 地块颗粒
    speckle(d, 0, 0, N, 5, 420, LOT, (0, 0, 0), 0.05, rng)

    # 车道虚线：3m 周期，12 整除 -> 拼接无缝
    for i in range(4):
        x = i * 3 + 0.55
        d.rectangle([px(x), px(8.9), px(x + 1.9), px(9.1)], fill=LANE)

    # 井盖 + 排水口，破单调
    d.ellipse([px(3.2), px(10.2), px(4.2), px(11.2)], fill=(72, 75, 80))
    d.ellipse([px(3.35), px(10.35), px(4.05), px(11.05)], outline=(92, 95, 100), width=2)
    d.rectangle([px(8.6), px(5.86), px(9.4), px(6.14)], fill=(70, 72, 77))

    # ---------- 人行道 ----------
    block(d, 0, 5, N, 1, SIDEWALK, CURB, bevel=4)
    for i in range(6):
        d.line([px(i * 2), px(5.05), px(i * 2), px(5.95)], fill=SIDEWALK_D, width=1)

    # ---------- 影子层（建筑 / 树 / 家具）----------
    bx, by, bw, bh = 1.5, 0.55, 5.2, 3.3
    sh = soft_shadow(S, [
        ('rect', [px(bx), px(by), px(bx + bw), px(by + bh)]),
        ('ellipse', [px(9.1), px(1.2), px(11.2), px(3.2)]),
        ('rect', [px(2.0), px(5.2), px(3.6), px(5.9)]),
    ], blur=5, alpha=70, off=0.2)
    img = Image.alpha_composite(img, sh)
    d = ImageDraw.Draw(img, 'RGBA')

    # ---------- 建筑 ----------
    block(d, bx, by, bw, bh, WALL, WALL_D, hi=False, bevel=6)
    block(d, bx + 0.16, by + 0.16, bw - 0.32, bh - 0.32, ROOF, ROOF_D, hi=False, bevel=5)
    # 屋面分仓缝
    d.line([px(bx + 0.16), px(by + 1.85), px(bx + bw - 0.16), px(by + 1.85)],
           fill=ROOF_D, width=1)
    # 空调外机
    block(d, bx + 0.55, by + 0.55, 0.95, 0.75, METAL, METAL_D, bevel=3)
    block(d, bx + 1.75, by + 0.55, 0.95, 0.75, METAL, METAL_D, bevel=3)
    d.line([px(bx + 0.6), px(by + 0.72), px(bx + 1.45), px(by + 0.72)], fill=METAL_D, width=1)
    d.line([px(bx + 1.8), px(by + 0.72), px(bx + 2.65), px(by + 0.72)], fill=METAL_D, width=1)
    # 楼梯间
    block(d, bx + 3.35, by + 1.9, 1.25, 1.0, METAL, METAL_D, bevel=3)
    d.rectangle([px(bx + 3.5), px(by + 2.05), px(bx + 4.45), px(by + 2.75)],
                outline=METAL_D, width=1)
    # 女儿墙内影（用不透明混色，alpha 在 RGBA 底上会变透明洞）
    d.rectangle([px(bx + 0.16), px(by + 0.16), px(bx + bw - 0.17), px(by + bh - 0.17)],
                outline=mix(ROOF_D, (0, 0, 0), 0.28), width=1)

    # ---------- 树：三团叠出不规则冠幅（离右边界留 ≥0.5m） ----------
    tx, ty = 10.05, 2.2
    d.ellipse([px(tx - 0.95), px(ty - 0.82), px(tx + 0.75), px(ty + 0.88)], fill=TREE_B)
    d.ellipse([px(tx - 0.82), px(ty - 0.92), px(tx + 0.82), px(ty + 0.75)], fill=TREE_A)
    d.ellipse([px(tx - 0.48), px(ty - 0.54), px(tx + 0.40), px(ty + 0.34)], fill=TREE_C)
    d.ellipse([px(tx + 0.30), px(ty - 0.13), px(tx + 0.82), px(ty + 0.48)], fill=TREE_B)
    d.ellipse([px(tx - 0.10), px(ty - 0.10), px(tx + 0.10), px(ty + 0.10)], fill=(72, 60, 46))

    # ---------- 街道家具 ----------
    # 长椅
    for i in range(3):
        block(d, 2.05, 5.30 + i * 0.21, 1.55, 0.13, BENCH, BENCH_D, hi=False, bevel=2)
    block(d, 2.05, 5.24, 0.1, 0.72, (86, 84, 80), hi=False, bevel=0)
    block(d, 3.5, 5.24, 0.1, 0.72, (86, 84, 80), hi=False, bevel=0)
    # 消防栓
    block(d, 7.05, 5.42, 0.3, 0.3, HYDRANT, (126, 56, 46), hi=False, bevel=2)
    d.ellipse([px(7.12), px(5.49), px(7.28), px(5.65)], fill=(198, 108, 96))
    # 花箱
    block(d, 8.05, 5.34, 0.62, 0.4, PLANTER, (98, 92, 80), bevel=2)
    d.rectangle([px(8.12), px(5.4), px(8.6), px(5.68)], fill=(84, 104, 74))
    # 建筑前两处方形绿植（体素块感）
    block(d, 1.7, 4.35, 0.7, 0.45, (104, 96, 82), (88, 80, 68), bevel=2)
    d.rectangle([px(1.78), px(4.42), px(2.32), px(4.72)], fill=(78, 98, 70))
    block(d, 5.6, 4.35, 0.7, 0.45, (104, 96, 82), (88, 80, 68), bevel=2)
    d.rectangle([px(5.68), px(4.42), px(6.22), px(4.72)], fill=(78, 98, 70))
    # 路缘阴影：人行道压到路面，给出层次（色值留在沥青容差内，避免破坏边界判据）
    d.rectangle([0, px(6.0), S - 1, px(6.0) + 2], fill=mix(ASPHALT, (0, 0, 0), 0.2))

    # ---------- 路灯（最后画，压在光池上）----------
    lx, ly = 9.15, 5.55
    img = Image.alpha_composite(img, lamp_pool(S, lx, ly, 1.9))
    d = ImageDraw.Draw(img, 'RGBA')
    d.ellipse([px(lx - 0.17), px(ly - 0.17), px(lx + 0.17), px(ly + 0.17)], fill=POLE)
    d.ellipse([px(lx - 0.09), px(ly - 0.09), px(lx + 0.09), px(ly + 0.09)], fill=(236, 214, 160))

    os.makedirs(OUT, exist_ok=True)
    base = os.path.join(OUT, 'tile-12m-001.png')
    img.convert('RGB').save(base)

    g = img.convert('RGBA').copy()
    gd = ImageDraw.Draw(g, 'RGBA')
    for i in range(N + 1):
        w = 2 if i % 4 == 0 else 1
        c = (255, 255, 255, 120) if i % 4 == 0 else (255, 255, 255, 50)
        gd.line([px(i), 0, px(i), S], fill=c, width=w)
        gd.line([0, px(i), S, px(i)], fill=c, width=w)
    for cx, cy in [(0, 0), (N, 0), (0, N), (N, N)]:
        gd.rectangle([max(0, px(cx) - 5), max(0, px(cy) - 5),
                      min(S - 1, px(cx) + 5), min(S - 1, px(cy) + 5)], fill=(255, 90, 90, 220))
    g.convert('RGB').save(os.path.join(OUT, 'tile-12m-001-grid.png'))

    img.resize((S * 2, S * 2), Image.NEAREST).save(os.path.join(OUT, 'tile-12m-001@2x.png'))

    print('ok: %s' % base)


if __name__ == '__main__':
    main()

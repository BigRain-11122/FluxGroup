# -*- coding: utf-8 -*-
"""test_glyph_layer.py - 字形层自测：出字层 → 灰底阴刻 → 黑底金字 → 四点透视；并核验"不是豆腐块、字符有变化"。"""
import os, subprocess, sys
import numpy as np
from PIL import Image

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
TOOL = os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "glyph_layer.py")
OUT = os.path.join(os.environ.get("TEMP", "."), "glyph-selftest")
os.makedirs(OUT, exist_ok=True)
PY = sys.executable


def run(*args):
    r = subprocess.run([PY, "-X", "utf8", TOOL] + list(args), capture_output=True, text=True, encoding="utf-8")
    print((r.stdout or "").strip())
    if r.returncode != 0:
        print(r.stderr[-1500:]); raise SystemExit("tool failed")
    return r.stdout


# 1) 出字层
lay = os.path.join(OUT, "layer-wall.png")
run("signs", "--out", lay, "--rows", "12", "--cols", "18", "--cell", "74x64", "--divider", "3", "--rule")
a = np.asarray(Image.open(lay).getchannel("A"), dtype=np.uint8)
ink = a > 40
print("layer ink coverage %.3f; ink px %d" % (ink.mean(), ink.sum()))
assert ink.sum() > 20000, "layer is nearly empty"
# 逐格看字符是否多样：每格的墨量分布应很宽（全同字=方差很小）；并与 .notdef 外观（空心方框）区分
cw, chh = 74, 64
cells = []
for r in range(12):
    for c in range(18):
        x, y = (1344 - 18 * cw) // 2 + c * cw, (768 - 12 * chh) // 2 + r * chh
        cells.append(int(ink[y + 6:y + chh - 6, x + 6:x + cw - 6].sum()))
cs = np.array(cells, dtype=float)
print("per-cell ink: min %d max %d mean %.0f std %.0f" % (cs.min(), cs.max(), cs.mean(), cs.std()))
assert cs.std() / max(cs.mean(), 1) > 0.25, "cells look uniform (same glyph everywhere?)"
# 豆腐块检测：空心矩形=边缘有墨、中心无墨。统计"中心 40% 区域墨量 < 5% 且外框墨量高"的格数
hollow = 0
for r in range(12):
    for c in range(18):
        x, y = (1344 - 18 * cw) // 2 + c * cw, (768 - 12 * chh) // 2 + r * chh
        cell = ink[y:y + chh, x:x + cw]
        if cell.sum() < 50:
            continue
        core = cell[int(chh * 0.3):int(chh * 0.7), int(cw * 0.3):int(cw * 0.7)]
        ring = cell.copy(); ring[int(chh * 0.18):int(chh * 0.82), int(cw * 0.18):int(cw * 0.82)] = False
        if core.mean() < 0.05 and ring.sum() > 0.25 * cell.sum():
            hollow += 1
print("hollow-box (tofu-like) cells: %d" % hollow)
assert hollow <= 2, "too many tofu boxes"

# 2) 灰底阴刻
grey = os.path.join(OUT, "grey.png")
g = np.ascontiguousarray(np.broadcast_to(np.linspace(170, 90, 768, dtype=np.float32)[:, None, None], (768, 1344, 3)))
assert g.shape == (768, 1344, 3), g.shape
Image.fromarray(g.astype(np.uint8)).save(grey)
run("apply", "--base", grey, "--layer", lay, "--out", os.path.join(OUT, "emboss.png"), "--depth", "0.5", "--rim", "0.35")
# 3) 黑底金字
black = os.path.join(OUT, "black.png")
Image.new("RGB", (1344, 768), (6, 5, 4)).save(black)
run("signs", "--out", os.path.join(OUT, "layer-strip.png"), "--rows", "1", "--cols", "12", "--cell", "90x90", "--divider", "0")
run("apply", "--base", black, "--layer", os.path.join(OUT, "layer-strip.png"), "--out", os.path.join(OUT, "gold.png"), "--ink", "#E3B65A", "--glow", "0.7")
# 4) 四点透视（把 12x18 的层贴到一个梯形上）
run("apply", "--base", grey, "--layer", lay, "--out", os.path.join(OUT, "quad.png"), "--quad", "300,150,180,650,1120,700,1180,120")
# 5) 效果核验：阴刻后墨区的亮度应低于底图（凹下去变暗），高光带局部变亮
b = np.asarray(Image.open(grey), dtype=np.float32); e = np.asarray(Image.open(os.path.join(OUT, "emboss.png")), dtype=np.float32)
m = np.asarray(Image.open(lay).getchannel("A"), dtype=np.float32) / 255.0
core = m > 0.9
d = (e - b).mean(axis=2)
print("emboss: mean delta in glyph core %.2f (should be < 0); max brightening %.1f (rim highlight)" % (d[core].mean(), d.max()))
assert d[core].mean() < 0 and d.max() > 8
gd = np.asarray(Image.open(os.path.join(OUT, "gold.png")), dtype=np.float32)
print("gold: max channel %.0f, mean %.1f" % (gd.max(), gd.mean()))
assert gd.max() > 180
print("GLYPH LAYER SELF-TEST PASS ->", OUT)

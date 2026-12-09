"""
活的世界·本地打样（不依赖引擎，只用 PIL + numpy）
  把「同一件资产 + 它的底图」做成一张九宫格：原始平铺 / 清晨 / 正午 / 黄昏 / 夜晚 / 雨 / 雪 / 沙尘 / 雪后黄昏。
  python lookdev.py --albedo <上皮肤的贴片(与底图同画幅)>.png --gb <前缀，如 shop-01-p60-x48>
                   --ground <地面纹理.png> --out <对照板.png>

手法全部来自 RESEARCH-FIXED-VIEW-ART-v1.md，这里负责在本机证明它们有效：
  1 去自带光影：按低频亮度把贴片拉平（否则引擎再打一次光就是双重光照）
  2 重打光：朝向图 × 太阳方向（包裹漫反射 + 轮廓光），地面同样受光
  3 投影：按每个像素的真实高度沿太阳方向投到地面，高处影更软（三档模糊）
  4 接触阴影：物体落地处的暗斑
  5 空气透视 / 雾：按深度推向天光色
  6 描线：深度与朝向的突变处画线
  7 积雪：朝上的面盖雪；湿地：地面变暗带天色
  8 雨丝 / 雪点 / 沙尘（整体偏黄 + 浓雾 + 横向风沙）
  9 夜景：暖亮窗户当自发光加光晕（启发式，正式版用自发光通道）
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ap = argparse.ArgumentParser(description='活的世界·本地打样')
ap.add_argument('--albedo', required=True)
ap.add_argument('--gb', required=True, help='G-buffer 文件前缀（不含 .depth.png 等后缀）')
ap.add_argument('--ground', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--width', type=int, default=720)
ap.add_argument('--height', type=int, default=480)
ap.add_argument('--cx', type=int, default=330, help='资产原点落在画布的 x')
ap.add_argument('--cy', type=int, default=360, help='资产原点落在画布的 y')
ap.add_argument('--only', default='', help='只出某几格，逗号分隔：raw,dawn,noon,dusk,night,rain,snow,sand,snowdusk')
a = ap.parse_args()

meta = json.load(open(a.gb + '.gb.json', encoding='utf-8'))
TH = np.deg2rad(meta['pitchDeg'])
S = meta['pxPerMeter']
CT, ST = np.cos(TH), np.sin(TH)
OX, OY = meta['originPx']
NEAR, FAR = meta['depthNearM'], meta['depthFarM']

albedo = np.asarray(Image.open(a.albedo).convert('RGB').resize((meta['width'], meta['height'])), dtype=np.float32) / 255
try:   # AI 图的真实轮廓：草模轮廓往往比 AI 实际画出来的大一圈，两者取交集才不会贴出一圈背景色
    from rembg import new_session, remove
    ai_mask = np.asarray(remove(Image.open(a.albedo).convert('RGB'), session=new_session('isnet-general-use'),
                                only_mask=True).resize((meta['width'], meta['height'])), dtype=np.uint8) > 127
except Exception as e:
    print('[lookdev] 分割模型不可用，退回只用草模遮罩：' + str(e), file=sys.stderr)
    ai_mask = np.ones((meta['height'], meta['width']), bool)
dep8 = np.asarray(Image.open(a.gb + '.depth.png').convert('RGBA'), dtype=np.float32)
normal = np.asarray(Image.open(a.gb + '.normal.png').convert('RGBA'), dtype=np.float32) / 255
cover = dep8[..., 3] > 0.4
dep_m = FAR - dep8[..., 0] / 255 * (FAR - NEAR)
N_spr = normal[..., :3] * 2 - 1
N_spr /= np.maximum(np.linalg.norm(N_spr, axis=2, keepdims=True), 1e-6)

# ── 画布与地面 ───────────────────────────────────────────────
W, H, CX, CY = a.width, a.height, a.cx, a.cy
g = Image.open(a.ground).convert('RGB')
tw = int(round(6 * S))                                                 # 地面纹理 6 米一循环
g = g.resize((tw, max(1, int(round(tw * ST)))), Image.LANCZOS)      # 正交 60°：地面进深方向压缩 sinθ
gt = np.asarray(g, dtype=np.float32) / 255
tile = np.tile(gt, (H // gt.shape[0] + 2, W // gt.shape[1] + 2, 1))[40:40 + H, 24:24 + W]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
Xg = (xx - CX) / S
Zg = (CY - yy) / (S * ST)
Dg = np.clip(Zg, 0, None) * CT
Yg = np.zeros((H, W), np.float32)
Ng = np.zeros((H, W, 3), np.float32)
Ng[..., 1] = 1

# ── 把资产贴进画布（像素级对齐：贴片原点 ↔ 画布原点）─────────
u = xx - CX + OX
v = yy - CY + OY
inspr = (u >= 0) & (u < meta['width']) & (v >= 0) & (v < meta['height'])
ui = np.clip(u.astype(int), 0, meta['width'] - 1)
vi = np.clip(v.astype(int), 0, meta['height'] - 1)
aa = -(v - OY) / S
Ys = np.clip(aa * CT - dep_m[vi, ui] * ST, 0, None)
is_obj = inspr & cover[vi, ui] & (Ys > 0.12) & ai_mask[vi, ui]   # 草模自带贴地底板：不算物体，留给地面纹理
A = np.where(is_obj[..., None], albedo[vi, ui], tile)
N = np.where(is_obj[..., None], N_spr[vi, ui], Ng)
D = np.where(is_obj, dep_m[vi, ui], Dg)
Y = np.where(is_obj, Ys, 0.0)
Z = np.where(is_obj, aa * ST + dep_m[vi, ui] * CT, Zg)
X = np.where(is_obj, u / S - (OX / S - CX / S) + 0 * Xg, Xg)   # 资产横向：贴片 x 即世界 X
X = np.where(is_obj, (u - OX) / S, Xg)

# ── 1 去自带光影（只对资产）──────────────────────────────────
lum = 0.299 * A[..., 0] + 0.587 * A[..., 1] + 0.114 * A[..., 2]
low = np.asarray(Image.fromarray((lum * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)), dtype=np.float32) / 255
base = low[is_obj].mean() if is_obj.any() else 0.5
ratio = np.clip(low / max(base, 1e-3), 0.55, 1.8)
Aflat = np.clip(A / np.power(ratio, 0.5)[..., None], 0, 1)
lum_g = 0.299 * tile[..., 0] + 0.587 * tile[..., 1] + 0.114 * tile[..., 2]

V = np.array([0.0, ST, -CT])                        # 指向相机的方向
win = is_obj & (A[..., 0] > 0.72) & (A[..., 1] > 0.5) & (A[..., 2] < 0.62)   # 启发式：暖亮像素当窗户

TIMES = {   # 太阳方位（从北顺时针：90 东、180 南、270 西）、高度角、太阳色、环境光、天光色、太阳强度
    'dawn':  (100, 12, (1.00, 0.70, 0.48), (0.13, 0.16, 0.30), (0.58, 0.66, 0.82), 1.5),
    'noon':  (180, 75, (0.95, 0.93, 0.88), (0.30, 0.34, 0.42), (0.75, 0.82, 0.92), 1.0),
    'dusk':  (200, 9, (1.00, 0.46, 0.22), (0.11, 0.12, 0.28), (0.90, 0.60, 0.46), 1.6),
    'night': (0, -30, (0, 0, 0), (0.12, 0.15, 0.28), (0.08, 0.12, 0.24), 0.0),
}
WEATHER = ('clear', 'rain', 'snow', 'sand')


def render(time_key, weather):
    az, el, sun, amb, sky, ksun = TIMES[time_key]
    azr, elr = np.deg2rad(az), np.deg2rad(el)
    L = np.array([np.sin(azr) * np.cos(elr), np.sin(elr), np.cos(azr) * np.cos(elr)])
    sunv = np.array(sun) * (ksun if el > 0 else 0.0)
    ndl = np.clip((N @ L + 0.35) / 1.35, 0, 1) if el > 0 else np.zeros((H, W))
    lit = Aflat * (np.array(amb) + sunv * ndl[..., None])
    rim = (1 - np.clip(N @ V, 0, 1)) ** 3 * (0.22 if el > 0 else 0.06)
    lit = lit + rim[..., None] * sunv
    if weather == 'snow':
        sn = np.clip((N[..., 1] - 0.75) / 0.15, 0, 1)[..., None]        # 只盖朝上的面（屋顶）
        lit = lit * (1 - sn) + (0.92, 0.94, 0.99) * (np.array(amb) + sunv * ndl[..., None] * 0.9) * sn
        ground = ~is_obj                                                  # 地面积雪：留一点纹理细节
        tex = (0.6 + 0.4 * lum_g)[..., None]
        lit[ground] = lit[ground] * 0.15 + (0.93, 0.95, 1.0) * (np.array(amb) + sunv * ndl[ground][..., None] * 0.9) * tex[ground] * 0.85
    if weather == 'rain':
        wet = ~is_obj
        lit[wet] *= 0.5
        lit[wet] += np.array(sky) * 0.12
    if el <= 0:   # 夜景：窗户自发光 + 光晕
        em = np.zeros((H, W), np.float32)
        em[win] = 1
        glow = np.asarray(Image.fromarray((em * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), dtype=np.float32) / 255
        lit = lit + (glow * 0.75)[..., None] * np.array([1.0, 0.78, 0.45]) + em[..., None] * np.array([0.9, 0.7, 0.4])
    if el > 0:   # 投影：按真实高度沿太阳方向投到地面
        cast = np.zeros((H, W), np.float32)
        Ly = max(L[1], 0.05)
        m = is_obj & (Y > 0.02)
        tx = np.clip((CX + (X[m] + Y[m] * L[0] / Ly) * S).astype(int), 0, W - 1)
        ty = np.clip((CY - (Z[m] + Y[m] * L[2] / Ly) * ST * S).astype(int), 0, H - 1)
        acc = np.zeros((H, W), np.float32)
        np.add.at(acc, (ty, tx), 0.5 / (1 + 0.12 * Y[m]))
        for rad, k in ((3, 0.55), (8, 0.3), (16, 0.15)):
            cast += k * np.asarray(Image.fromarray((np.clip(acc, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(rad)), dtype=np.float32) / 255
        lit *= (1 - np.clip(cast, 0, 0.8)[..., None] * 0.8)
    foot = np.zeros((H, W), np.float32)
    m = is_obj
    fx = np.clip((CX + X[m] * S).astype(int), 0, W - 1)
    fy = np.clip((CY - Z[m] * ST * S).astype(int), 0, H - 1)
    np.add.at(foot, (fy, fx), 1.0)
    contact = np.asarray(Image.fromarray((np.clip(foot, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7)), dtype=np.float32) / 255
    lit *= (1 - contact * 0.35)[..., None]
    # 空气透视 / 雾
    dens = {'clear': 0.12, 'rain': 0.30, 'snow': 0.25, 'sand': 0.7}[weather]
    haze = np.array((0.78, 0.64, 0.36)) if weather == 'sand' else np.array(sky)
    fog = np.clip((D - 3.0) / 16.0, 0, 1) * dens
    lit = lit * (1 - fog[..., None]) + haze * fog[..., None]
    lit = lit / (1 + 0.35 * lit) * 1.15                                   # 柔和压曝光，避免高光死白
    # 描线：深度突变 + 朝向突变
    d8 = Image.fromarray(np.clip(D / max(FAR, 1) * 255, 0, 255).astype(np.uint8))
    e = np.abs(np.gradient(np.asarray(d8, dtype=np.float32))[0]) + np.abs(np.gradient(np.asarray(d8, dtype=np.float32))[1])
    edge = (e > 28) & (D > 0)
    edge = np.asarray(Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0
    lit[edge] *= 0.45
    img = np.clip(lit, 0, 1)
    pil = Image.fromarray((img * 255).astype(np.uint8))
    dr = ImageDraw.Draw(pil)
    rng = np.random.default_rng(7)
    if weather == 'rain':
        for _ in range(260):
            x0, y0 = rng.integers(0, W), rng.integers(0, H)
            dr.line([(x0, y0), (x0 - 4, y0 + 20)], fill=(200, 215, 235), width=1)
    if weather == 'snow':
        for _ in range(520):
            x0, y0 = rng.integers(0, W), rng.integers(0, H)
            r = rng.integers(1, 3)
            dr.ellipse([x0 - r, y0 - r, x0 + r, y0 + r], fill=(245, 248, 255))
    if weather == 'sand':
        arr = np.asarray(pil, dtype=np.float32) / 255
        streak = rng.random((H // 6 + 1, W // 24 + 1)).repeat(6, 0).repeat(24, 1)[:H, :W]
        streak = np.asarray(Image.fromarray((streak * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4)), dtype=np.float32) / 255
        arr = arr * np.array([1.0, 0.86, 0.62]) + streak[..., None] * 0.12
        pil = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
        dr = ImageDraw.Draw(pil)
    return pil


raw = Image.fromarray((np.clip(A * 0.95, 0, 1) * 255).astype(np.uint8))
cells = [('RAW', raw), ('DAWN', render('dawn', 'clear')), ('NOON', render('noon', 'clear')), ('DUSK', render('dusk', 'clear')),
         ('NIGHT', render('night', 'clear')), ('RAIN', render('dusk', 'rain')), ('SNOW', render('noon', 'snow')),
         ('SANDSTORM', render('noon', 'sand')), ('SNOW DUSK', render('dusk', 'snow'))]
only = {s for s in a.only.split(',') if s}
cols = 3
board = Image.new('RGB', (W * cols, H * ((len(cells) + cols - 1) // cols)), (30, 30, 30))
for i, (name, im) in enumerate(cells):
    d2 = ImageDraw.Draw(im)
    d2.rectangle([0, 0, 150, 22], fill=(0, 0, 0))
    d2.text((6, 5), name, fill=(255, 255, 255))
    board.paste(im, ((i % cols) * W, (i // cols) * H))
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
board.save(a.out)
print(f'[lookdev] {len(cells)} 格 -> {a.out}  资产 {os.path.basename(a.albedo)} · 底图 {os.path.basename(a.gb)}')

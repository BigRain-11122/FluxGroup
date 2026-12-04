"""
抠底：把「浅色纯色/渐变背景上的单件资产」转成透明底 RGBA（零额外依赖，只用 PIL + numpy）

  python cutout.py --dir ../../tmp/sd/r1                 # 输出到 ../../tmp/sd/r1-cut/
  python cutout.py a.png b.png --out-dir ../../tmp/sd/x  # 指定文件
  可选：--t0 14 / --t1 44（判定透明与不透明的差异阈值）--feather 1（边缘羽化像素）--keep-shadow（保留投影）
        --no-crop（不裁到物体外框）

做法：
  1. 背景底板：只拿图像最外圈 4 像素当「已知背景」，用推拉（push-pull）法把它平滑外推到整张图，
     得到一张「假如没有物体会是什么样」的底板——背景有渐变也不怕
  2. alpha = 图像与底板的颜色差异（差异 ≤ t0 全透明，≥ t1 全不透明，中间线性过渡）
  3. 物体 = 最大的连通不透明块；物体外侧一圈里「与底板同色相、只是更暗」的像素判为投影并去掉
     （规格：只烘接触 AO，不烘方向性投影——昼夜循环由引擎自己投影）
  4. 边缘羽化，并按 alpha 用底板色反解混色（去掉镶在轮廓上的一圈背景色）
"""
import argparse
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass

import numpy as np
from PIL import Image, ImageFilter

ap = argparse.ArgumentParser(description='浅色背景抠底')
ap.add_argument('files', nargs='*')
ap.add_argument('--dir', help='目录内全部 png（按文件名排序）')
ap.add_argument('--out-dir')
ap.add_argument('--t0', type=float, default=14.0, help='与底板差异 ≤ t0 判全透明（RGB 欧氏距离）')
ap.add_argument('--t1', type=float, default=44.0, help='与底板差异 ≥ t1 判全不透明')
ap.add_argument('--feather', type=float, default=1.0, help='边缘羽化半径（像素）')
ap.add_argument('--keep-shadow', action='store_true', help='保留物体外侧的投影')
ap.add_argument('--no-crop', action='store_true', help='不裁到物体外框')
a = ap.parse_args()

files = list(a.files)
if a.dir:
    files += [os.path.join(a.dir, f) for f in sorted(os.listdir(a.dir)) if f.lower().endswith('.png')]
if not files:
    print('[cutout] 没有输入图', file=sys.stderr)
    sys.exit(2)
first_dir = os.path.dirname(os.path.abspath(files[0]))
out_dir = a.out_dir or first_dir + '-cut'
os.makedirs(out_dir, exist_ok=True)


def resize_f(arr, w, h):
    """单通道 float32 数组双线性缩放（PIL 的 F 模式）。"""
    return np.asarray(Image.fromarray(np.ascontiguousarray(arr, dtype=np.float32), 'F').resize((w, h), Image.BILINEAR),
                      dtype=np.float32)


def background_plate(rgb, mask):
    """推拉法：已知背景（mask=1）的颜色逐级下采样求和，再逐级上采样补洞，得到整张图的背景底板。
    最粗一层的洞（图心区域没有任何已知背景）用雅可比迭代做调和填补——边界值固定、洞内取四邻均值，
    线性渐变可以被精确还原。"""
    levels = []
    c, m = rgb * mask[..., None], np.repeat(mask[..., None], 3, axis=2)
    levels.append((c, m))
    while min(c.shape[:2]) > 16:
        h, w = c.shape[0] // 2, c.shape[1] // 2
        c = (c[:h * 2, :w * 2].reshape(h, 2, w, 2, 3)).sum(axis=(1, 3))
        m = (m[:h * 2, :w * 2].reshape(h, 2, w, 2, 3)).sum(axis=(1, 3))
        levels.append((c, m))
    plate = None
    for c, m in reversed(levels):
        valid = m > 1e-3
        cur = np.where(valid, c / np.maximum(m, 1e-6), 0.0)
        if plate is None:
            plate = cur
            known = valid[..., 0]
            if not known.all():  # 最粗一层：调和填补
                fill = np.where(known[..., None], cur, cur[known].mean(axis=0))
                for _ in range(600):
                    p = np.pad(fill, ((1, 1), (1, 1), (0, 0)), mode='edge')
                    nb = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4
                    fill = np.where(known[..., None], cur, nb)
                plate = fill
            continue
        up = np.dstack([resize_f(plate[..., k], cur.shape[1], cur.shape[0]) for k in range(3)])
        plate = np.where(valid, cur, up)
    return plate


def dilate(m):
    p = np.pad(m, 1)
    out = m.copy()
    for dy in (0, 1, 2):
        for dx in (0, 1, 2):
            out |= p[dy:dy + m.shape[0], dx:dx + m.shape[1]]
    return out


def erode(m):
    return ~dilate(~m)


def largest_component(m):
    """取包含像素最多的 4 连通块（逐圈膨胀法，纯 numpy）。"""
    left = m.copy()
    best = np.zeros_like(m)
    while left.any():
        ys, xs = np.nonzero(left)
        comp = np.zeros_like(m)
        comp[ys[0], xs[0]] = True
        while True:
            nxt = dilate(comp) & left
            if np.array_equal(nxt, comp):
                break
            comp = nxt
        if comp.sum() > best.sum():
            best = comp
        left &= ~comp
    return best


def cutout(path):
    rgb = np.asarray(Image.open(path).convert('RGB'), dtype=np.float32)
    h, w, _ = rgb.shape
    seed = np.zeros((h, w), dtype=np.float32)
    seed[:4, :] = seed[-4:, :] = 1.0
    seed[:, :4] = seed[:, -4:] = 1.0
    plate = background_plate(rgb, seed)

    dist = np.sqrt(((rgb - plate) ** 2).sum(axis=2))
    alpha = np.clip((dist - a.t0) / max(a.t1 - a.t0, 1e-3), 0.0, 1.0)

    core = largest_component(alpha > 0.5)
    if not core.any():
        return None, plate, 0.0
    keep_region = dilate(dilate(dilate(core)))  # 物体加三圈：容下羽化边和紧贴的小件，再远的零散小块不要
    if not a.keep_shadow:
        inner = erode(erode(core))
        ring = keep_region & ~inner  # 只看物体核之外的像素，墙面的浅灰不受影响
        norm = np.sqrt((rgb ** 2).sum(axis=2)) * np.sqrt((plate ** 2).sum(axis=2)) + 1e-6
        same_hue = (rgb * plate).sum(axis=2) / norm > 0.985
        darker = rgb.sum(axis=2) < plate.sum(axis=2) * 0.995
        alpha[ring & same_hue & darker & (dist < 160)] = 0.0
    alpha[~keep_region] = 0.0
    coverage = float((alpha > 0.5).mean())

    alpha_img = Image.fromarray((alpha * 255).astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(a.feather))
    alpha = np.asarray(alpha_img, dtype=np.float32) / 255.0
    alpha[alpha < 0.04] = 0.0

    # 反解混色：C = a·物体 + (1-a)·背景  →  物体 = (C - (1-a)·背景) / a
    color = rgb.copy()
    keep = (alpha > 0.02) & (alpha < 0.98)
    aa = alpha[keep][:, None]
    color[keep] = np.clip((rgb[keep] - (1 - aa) * plate[keep]) / np.maximum(aa, 1e-3), 0, 255)

    out = Image.fromarray(np.dstack([color, alpha * 255]).astype(np.uint8), 'RGBA')
    box = out.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    if box and not a.no_crop:
        pad = 2
        out = out.crop((max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, w), min(box[3] + pad, h)))
    return out, plate, coverage


bad = 0
for f in files:
    if not os.path.isfile(f):
        print('[cutout] 找不到 ' + f, file=sys.stderr)
        bad += 1
        continue
    out, plate, coverage = cutout(f)
    name = os.path.basename(f)
    if out is None:
        print(f'[cutout] {name}  ⚠ 没有找到物体（整张都像背景）')
        bad += 1
        continue
    dst = os.path.join(out_dir, name)
    out.save(dst)
    flag = ''
    if coverage < 0.05:
        flag = '  ⚠ 物体占比过小'
        bad += 1
    elif coverage > 0.9:
        flag = '  ⚠ 透明区域过少，可能不是浅色背景'
        bad += 1
    print(f"[cutout] {name} -> {dst}  {out.width}x{out.height}  物体占比 {coverage:.0%}  "
          f"背景色 rgb({plate[2, 2][0]:.0f},{plate[2, 2][1]:.0f},{plate[2, 2][2]:.0f}){flag}")
print(f'[cutout] 完成 {len(files)} 张 · 异常 {bad} 张 · 输出目录 {out_dir}')
sys.exit(1 if bad else 0)

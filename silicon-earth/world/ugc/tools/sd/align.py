"""
对齐关（框架 v1 的 G3）：AI 轮廓与体素草模底图对齐 + 去掉颜色图自带的光影

  单件：python align.py --image <贴片>.png --gb <底图前缀，如 shop-01-p55-x96> --out <输出前缀>
  整批：python align.py --dir tmp/sd/lab/E8-all-d090 --gb-dir tmp/sd/gb/ctl-all --out-dir tmp/sd/lab/E8-aligned

  机位默认值取自 style.json 的 D18 定版（pitch 55 / pxm 96），与 voxel-render2.mjs 一致。

做法：
  1 AI 轮廓 = 分割模型给出的 alpha（外观以它为准）；与草模遮罩算贴合度 IoU
  2 「底图跟随轮廓」：AI 轮廓内、草模没有的像素，从最近的草模像素逐步复制深度与朝向
  3 去光：按低频亮度把颜色拉平；并报告 bakedLightContrast = 颜色亮度与「朝向·假定太阳」的相关系数
输出：<out>.albedo.png（RGBA，alpha=AI 轮廓）、<out>.normal.png、<out>.depth.png、<out>.qc.json
合格线（框架 v1）：IoU ≥ 0.90；|bakedLightContrast| ≤ 0.30
"""
import argparse
import json
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass

import numpy as np
from PIL import Image, ImageFilter

ap = argparse.ArgumentParser(description='对齐关：轮廓对齐 + 去光')
ap.add_argument('--image')
ap.add_argument('--gb')
ap.add_argument('--out')
ap.add_argument('--dir')
ap.add_argument('--gb-dir')
ap.add_argument('--out-dir')
ap.add_argument('--prompts', default='asset.prompts.json', help='整批模式：按资产的 voxel 字段找底图')
ap.add_argument('--pitch', type=float, default=55)   # D18：style.json camera.eulerDeg.x
ap.add_argument('--pxm', type=float, default=96)    # D18：style.json raster.pxPerM
ap.add_argument('--min-iou', type=float, default=0.90)
ap.add_argument('--max-baked', type=float, default=0.30)
a = ap.parse_args()


def load_gb(prefix):
    meta = json.load(open(prefix + '.gb.json', encoding='utf-8'))
    dep = np.asarray(Image.open(prefix + '.depth.png').convert('RGBA'), dtype=np.float32)
    nrm = np.asarray(Image.open(prefix + '.normal.png').convert('RGBA'), dtype=np.float32)
    near, far = meta['depthNearM'], meta['depthFarM']
    return dict(meta=meta, proxy=dep[..., 3] > 127, dep_m=far - dep[..., 0] / 255 * (far - near),
                N=nrm[..., :3] / 255 * 2 - 1)


def align_one(img_path, gb, session):
    from rembg import remove
    img = Image.open(img_path).convert('RGB').resize((gb['meta']['width'], gb['meta']['height']))
    ai = np.asarray(remove(img, session=session, only_mask=True), dtype=np.uint8) > 127
    proxy = gb['proxy']
    inter = float((ai & proxy).sum())
    union = float((ai | proxy).sum())
    iou = inter / union if union else 0.0

    # 底图跟随轮廓：从草模像素向外逐步复制深度与朝向
    H, W = ai.shape
    filled = proxy.copy()
    dep = np.where(proxy, gb['dep_m'], 0).astype(np.float32)
    N = np.where(proxy[..., None], gb['N'], 0).astype(np.float32)
    for _ in range(48):
        todo = ai & ~filled
        if not todo.any():
            break
        acc_d = np.zeros((H, W), np.float32)
        acc_n = np.zeros((H, W, 3), np.float32)
        cnt = np.zeros((H, W), np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            src = np.roll(filled, (dy, dx), axis=(0, 1))
            acc_d += np.where(src, np.roll(dep, (dy, dx), axis=(0, 1)), 0)
            acc_n += np.where(src[..., None], np.roll(N, (dy, dx), axis=(0, 1)), 0)
            cnt += src
        take = todo & (cnt > 0)
        dep[take] = acc_d[take] / cnt[take]
        N[take] = acc_n[take] / cnt[take][:, None]
        filled |= take

    # 去光 + 自带光影度量
    A = np.asarray(img, dtype=np.float32) / 255
    lum = 0.299 * A[..., 0] + 0.587 * A[..., 1] + 0.114 * A[..., 2]
    low = np.asarray(Image.fromarray((lum * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)), dtype=np.float32) / 255
    base = low[ai].mean() if ai.any() else 0.5
    ratio = np.clip(low / max(base, 1e-3), 0.55, 1.8)
    flat = np.clip(A / np.power(ratio, 0.5)[..., None], 0, 1)
    L = np.array([0.0, 0.5, -0.866])   # 假定太阳：从上方偏南照来（贴片通常自带的打光方向）
    ndl = np.clip(N @ L, 0, 1)
    m = ai & proxy
    if m.sum() > 50 and np.std(lum[m]) > 1e-4 and np.std(ndl[m]) > 1e-4:
        baked = float(np.corrcoef(lum[m], ndl[m])[0, 1])
    else:
        baked = 0.0
    return dict(iou=iou, baked=baked, coverage=float(ai.mean()), albedo=flat, N=N, dep=dep, ai=ai)


def save(out_prefix, r):
    a8 = (r['ai'] * 255).astype(np.uint8)
    Image.fromarray(np.dstack([(r['albedo'] * 255).astype(np.uint8), a8])).save(out_prefix + '.albedo.png')
    Image.fromarray(np.dstack([((r['N'] * 0.5 + 0.5) * 255).astype(np.uint8), a8])).save(out_prefix + '.normal.png')
    meta_d = r['dep']
    v = (255 * (meta_d.max() - meta_d) / max(meta_d.max() - meta_d.min(), 1e-6)).astype(np.uint8)
    Image.fromarray(np.dstack([v, v, v, a8])).save(out_prefix + '.depth.png')


from rembg import new_session
session = new_session('isnet-general-use')

jobs = []
if a.dir:
    prompts = json.load(open(a.prompts, encoding='utf-8'))
    voxel_of = {x['id']: x.get('voxel') for x in prompts['assets']}
    for f in sorted(os.listdir(a.dir)):
        if not f.endswith('.png'):
            continue
        aid = f.split('-s')[0]
        if voxel_of.get(aid):
            jobs.append((os.path.join(a.dir, f), os.path.join(a.gb_dir, f"{voxel_of[aid]}-p{a.pitch:g}-x{a.pxm:g}"),
                         os.path.join(a.out_dir, os.path.splitext(f)[0])))
elif a.image and a.gb and a.out:
    jobs.append((a.image, a.gb, a.out))
else:
    print('要么 --image/--gb/--out，要么 --dir/--gb-dir/--out-dir', file=sys.stderr)
    sys.exit(2)

rows, bad = [], 0
for img_path, gb_prefix, out_prefix in jobs:
    if not os.path.isfile(gb_prefix + '.gb.json'):
        print(f'[align] 跳过 {os.path.basename(img_path)}：没有底图 {gb_prefix}', file=sys.stderr)
        continue
    r = align_one(img_path, load_gb(gb_prefix), session)
    os.makedirs(os.path.dirname(os.path.abspath(out_prefix)), exist_ok=True)
    save(out_prefix, r)
    ok = r['iou'] >= a.min_iou and abs(r['baked']) <= a.max_baked
    bad += 0 if ok else 1
    rows.append(dict(image=os.path.basename(img_path), iou=round(r['iou'], 4), bakedLightContrast=round(r['baked'], 4), coverage=round(r['coverage'], 4), gate='PASS' if ok else 'FAIL'))
    print(f"[align] {os.path.basename(img_path)}  IoU {r['iou']:.3f}  自带光影相关 {r['baked']:+.3f}  {'PASS' if ok else 'FAIL'}")
if rows:
    out_dir = a.out_dir or os.path.dirname(os.path.abspath(jobs[0][2]))
    ious = [x['iou'] for x in rows]
    summary = dict(schema='flux.align-qc/1', images=rows, iouMean=round(float(np.mean(ious)), 4), iouMin=round(float(np.min(ious)), 4),
                   passCount=len(rows) - bad, total=len(rows))
    os.makedirs(out_dir, exist_ok=True)
    json.dump(summary, open(os.path.join(out_dir, 'align.qc.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"[align] 完成 {len(rows)} 件 · IoU 均值 {summary['iouMean']:.3f} 最低 {summary['iouMin']:.3f} · 过关 {summary['passCount']}/{len(rows)}")
sys.exit(1 if bad else 0)

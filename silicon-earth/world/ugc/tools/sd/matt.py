"""
干净底：分割模型抠底 + 质检指标（ISNet，经 rembg 调用）

  python matt.py --dir ../../tmp/sd/r1                       # 输出到 r1-cut 目录 + qc.json
  python matt.py a.png b.png --out-dir ../../tmp/sd/x
  可选：--keep-shadow（保留投影）--min-ratio 0.01（小于最大块 1% 的碎块丢弃）--no-crop

为什么不再用颜色差抠底（cutout.py）：径向渐变和发光背景会留白晕或光圈；
分割模型只看「物体是什么」，背景是什么颜色都不影响。cutout.py 保留给纯平色背景的快速路径。

qc.json 逐张指标（寻优闭环的客观分，越高越好除非注明）：
  border_clean   四边 2px 内的前景占比（越低越干净；> 0 说明物体贴边或背景没抠净）
  coverage       物体占画面比例
  components     连通块数量（目标 1 = 单个物体）
  largest_ratio  最大连通块占前景比例（目标 ≈ 1）
  iou_ref        与体素草模遮罩的交并比（给了参考才计算；越高越贴合草模）
"""
import argparse
import json
import os
import sys
import time

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass

import numpy as np
from PIL import Image, ImageFilter

ap = argparse.ArgumentParser(description='分割抠底 + 质检')
ap.add_argument('files', nargs='*')
ap.add_argument('--dir')
ap.add_argument('--out-dir')
ap.add_argument('--manifest', help='生图批目录（读 manifest.json 取每张图的深度图，用于算 iou_ref）')
ap.add_argument('--ref-dir', help='草模遮罩目录：<id>*.mask.png；没给 manifest 时按文件名里的资产 id 找')
ap.add_argument('--min-ratio', type=float, default=0.01)
ap.add_argument('--keep-shadow', action='store_true')
ap.add_argument('--no-crop', action='store_true')
ap.add_argument('--model', default='isnet-general-use')
a = ap.parse_args()

files = list(a.files)
if a.dir:
    files += [os.path.join(a.dir, f) for f in sorted(os.listdir(a.dir)) if f.lower().endswith('.png')]
if not files:
    print('[matt] 没有输入图', file=sys.stderr)
    sys.exit(2)
out_dir = a.out_dir or (os.path.dirname(os.path.abspath(files[0])) + '-cut')
os.makedirs(out_dir, exist_ok=True)

from scipy import ndimage
from rembg import new_session, remove

t0 = time.time()
session = new_session(a.model)
print(f'[matt] 模型 {a.model} 就绪 {time.time() - t0:.1f}s')

control_of = {}
if a.manifest and os.path.isfile(a.manifest):
    for name, tries in (json.load(open(a.manifest, encoding='utf-8')).get('files') or {}).items():
        last = tries[-1] if tries else {}
        if last.get('control'):
            control_of[name] = last['control']


def ref_mask_for(name, size):
    """找这张图对应的草模遮罩：优先 manifest 记录的深度图同名 .mask.png，其次按资产 id 在 ref-dir 里找。"""
    cands = []
    if name in control_of:
        cands.append(control_of[name].replace('.depth.png', '.mask.png'))
    if a.ref_dir:
        stem = name.split('-s')[0]
        cands += [os.path.join(a.ref_dir, f) for f in sorted(os.listdir(a.ref_dir)) if f.startswith(stem) and f.endswith('.mask.png')]
    for c in cands:
        if os.path.isfile(c):
            return np.asarray(Image.open(c).convert('RGBA').getchannel('A').resize(size, Image.NEAREST)) > 127
    return None


qc, bad = {}, 0
for f in files:
    name = os.path.basename(f)
    img = Image.open(f).convert('RGB')
    w, h = img.size
    alpha = np.asarray(remove(img, session=session, only_mask=True), dtype=np.uint8)
    fg = alpha > 127
    lab, n = ndimage.label(fg)
    if n == 0:
        print(f'[matt] {name}  ⚠ 没有分割出物体')
        bad += 1
        continue
    sizes = ndimage.sum(np.ones_like(fg), lab, index=np.arange(1, n + 1))
    keep = np.zeros(n + 1, bool)
    keep[1:] = sizes >= sizes.max() * a.min_ratio
    solid = keep[lab]
    a8 = np.where(solid, alpha, 0).astype(np.uint8)
    a_img = Image.fromarray(a8, 'L').filter(ImageFilter.GaussianBlur(0.6))
    out = img.convert('RGBA')
    out.putalpha(a_img)
    box = a_img.point(lambda v: 255 if v > 8 else 0).getbbox()
    coverage = float(solid.mean())
    edge = np.zeros_like(fg)
    edge[:2, :] = edge[-2:, :] = edge[:, :2] = edge[:, -2:] = True
    rec = {'border_clean': 1.0 - float((solid & edge).sum()) / float(edge.sum()),
           'coverage': round(coverage, 4), 'components': int(keep.sum()),
           'largest_ratio': round(float(sizes.max()) / float(sizes[keep[1:]].sum()), 4)}
    ref = ref_mask_for(name, (w, h))
    if ref is not None:
        rec['iou_ref'] = round(float((solid & ref).sum()) / max(float((solid | ref).sum()), 1.0), 4)
    if box and not a.no_crop:
        out = out.crop((max(box[0] - 2, 0), max(box[1] - 2, 0), min(box[2] + 2, w), min(box[3] + 2, h)))
    out.save(os.path.join(out_dir, name))
    qc[name] = rec
    flag = ''
    if rec['border_clean'] < 0.995:
        flag = '  ⚠ 贴边/背景未净'
    if rec['components'] != 1:
        flag += '  ⚠ 非单物体'
    print(f"[matt] {name} -> {out.width}x{out.height}  边界洁净 {rec['border_clean']:.3f}  占比 {rec['coverage']:.0%}  "
          f"块数 {rec['components']}  最大块 {rec['largest_ratio']:.2f}" + (f"  IoU {rec['iou_ref']:.2f}" if 'iou_ref' in rec else '') + flag)

with open(os.path.join(out_dir, 'qc.json'), 'w', encoding='utf-8') as fp:
    json.dump({'schema': 'flux.matt-qc/1', 'model': a.model, 'images': qc}, fp, ensure_ascii=False, indent=1)
ok_border = sum(1 for r in qc.values() if r['border_clean'] >= 0.995)
single = sum(1 for r in qc.values() if r['components'] == 1)
print(f'[matt] 完成 {len(qc)} 张（异常 {bad}）· 背景洁净 {ok_border}/{len(qc)} · 单物体 {single}/{len(qc)} · {time.time() - t0:.1f}s · {out_dir}')
sys.exit(1 if bad else 0)

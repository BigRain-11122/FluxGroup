#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""compare_cloud_local.py — 云端 Seedream Pro vs 本地 Qwen2512 同 prompt 对比。
输出：并排接触表 + 各图机械指标（色板/饱和/暗部/细节/边缘/背景纯度）。
不替人眼判艺术性，只提供可指认的数字与并排图。

用法：
  python compare_cloud_local.py --cloud <png> --local <png> --out <dir>
"""
import argparse, os, json
from PIL import Image, ImageDraw, ImageFont
import numpy as np


def metrics(path):
    im = Image.open(path).convert('RGBA')
    rgb = np.asarray(im, dtype=np.float32)[..., :3]
    alpha = np.asarray(im, dtype=np.float32)[..., 3] if im.mode == 'RGBA' else np.full(rgb.shape[:2], 255)
    h, w = rgb.shape[:2]
    lum = rgb[..., 0]*.299 + rgb[..., 1]*.587 + rgb[..., 2]*.114
    sat = (rgb.max(2) - rgb.min(2)).mean()
    # 主体（alpha>128 或非白）
    fg = alpha > 128
    fg_lum = lum[fg] if fg.any() else lum.ravel()
    colors = len({tuple(px) for px in rgb.reshape(-1, 3)[::101]})
    # 色相占比：暖橙(r>g>b 且 r-b>25) / 青绿(g>=r 且 b>=r*0.9) / 奶油(r>200,g>190,b>170)
    flat = rgb.reshape(-1, 3)
    warm = float(((flat[:,0] > flat[:,1]+15) & (flat[:,1] > flat[:,2]+10) & (flat[:,0] > 140)).mean())
    teal = float(((flat[:,1] >= flat[:,0]) & (flat[:,2] >= flat[:,0]*.85) & (flat[:,1] > 80)).mean())
    cream = float(((flat[:,0] > 190) & (flat[:,1] > 175) & (flat[:,2] > 150)).mean())
    dark = float((fg_lum < 40).mean())
    # 中心边缘密度（细节代理）
    c = lum[int(h*.25):int(h*.75), int(w*.25):int(w*.75)]
    edge = float(np.abs(np.diff(c, axis=1)).mean()) if c.size else 0.0
    return {
        'file': path, 'size': [w, h],
        'mean_sat': round(float(sat), 2),
        'sampled_colors': colors,
        'warm_orange_ratio': round(warm, 3),
        'teal_green_ratio': round(teal, 3),
        'cream_ratio': round(cream, 3),
        'dark_ratio': round(dark, 4),
        'center_edge': round(edge, 2),
        'transparent_ratio': round(float((alpha < 10).mean()), 3),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cloud', required=True)
    ap.add_argument('--local', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    mc, ml = metrics(a.cloud), metrics(a.local)
    print('CLOUD', json.dumps(mc, ensure_ascii=False))
    print('LOCAL', json.dumps(ml, ensure_ascii=False))
    with open(os.path.join(a.out, 'compare.json'), 'w', encoding='utf-8') as f:
        json.dump({'cloud': mc, 'local': ml}, f, ensure_ascii=False, indent=1)
    # 并排接触表（统一 900px 高）
    TH = 900
    ims = []
    for p in (a.cloud, a.local):
        im = Image.open(p).convert('RGB')
        r = TH / im.height
        im = im.resize((int(im.width*r), TH), Image.Resampling.LANCZOS)
        ims.append(im)
    W = sum(i.width for i in ims) + 20
    board = Image.new('RGB', (W, TH+40), (30, 30, 32))
    x = 0
    for im in ims:
        board.paste(im, (x, 0)); x += im.width + 20
    d = ImageDraw.Draw(board)
    try:
        fnt = ImageFont.truetype(r'C:\Windows\Fonts\consola.ttf', 18)
    except Exception:
        fnt = ImageFont.load_default()
    d.text((10, TH+10), 'CLOUD seedream_pro', fill=(255, 220, 150), font=fnt)
    d.text((ims[0].width+30, TH+10), 'LOCAL qwen2512', fill=(150, 220, 255), font=fnt)
    out = os.path.join(a.out, 'SIDE-BY-SIDE.jpg')
    board.save(out, format='JPEG', quality=90)
    print('BOARD', out)


if __name__ == '__main__':
    main()

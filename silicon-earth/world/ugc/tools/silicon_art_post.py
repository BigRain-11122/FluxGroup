#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""silicon_art_post.py — 本地批产生图的后处理与候选闸。

ComfyUI 直出 PNG 是 RGB、色数约 2.5 万，不能当资产。本脚本：
  1) 调 subsidiaries/cph4/tools/fleet/rmbg_matte.py 生成真 alpha；
  2) 量化到 style.json 锁定的 48–64 色（默认 56）；
  3) 机器验收 1152² / RGBA / alpha / 色数 / 体积；
  4) 追加 post 记录到 manifest.jsonl。

产物仍是 candidate-albedo，不是 Work，也不代表过 G3/G4。
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
import time
from PIL import Image
from silicon_camera_check import measure as measure_camera

HERE = os.path.dirname(os.path.abspath(__file__))
UGC = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(UGC))
RMBG_PY = r'D:\ComfyUI\python_embeded\python.exe'
RMBG_SCRIPT = os.path.join(REPO, 'Tools', 'fleet', 'rmbg_matte.py')


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', default=os.path.join(UGC, 'media', 'silicon-art', 'r1'))
    ap.add_argument('--style', default=os.path.join(UGC, 'style.json'))
    ap.add_argument('--limit', type=int, default=0)
    args = ap.parse_args()

    style = load_json(args.style)
    target_colors = int(style['raster']['pixelColors']['target'])
    cmin = int(style['raster']['pixelColors']['perAssetMin'])
    cmax = int(style['raster']['pixelColors']['perAssetMax'])
    max_bytes = int(style['gates']['maxAssetBytes'])
    px = int(style['raster']['pxPerBlock'])

    if not os.path.exists(RMBG_PY) or not os.path.exists(RMBG_SCRIPT):
        raise SystemExit(f'[post] 缺抠图环境: {RMBG_PY} / {RMBG_SCRIPT}')

    files = sorted(glob.glob(os.path.join(args.dir, '*-p55-x96-s*.png')))
    # 只认 <id>-p55-x96-s<seed>.png；通道/后处理产物带额外后缀，不能当源再跑一遍。
    files = [f for f in files
             if re.search(r'-p55-x96-s\d+\.png$', os.path.basename(f))]
    if args.limit:
        files = files[:args.limit]
    if not files:
        raise SystemExit('[post] 没有待后处理的 PNG')

    manifest = os.path.join(args.dir, 'manifest.jsonl')
    for src in files:
        base = os.path.basename(src)[:-4]
        alpha_path = os.path.join(args.dir, base + '-alpha.png')
        if not os.path.exists(alpha_path):
            t0 = time.time()
            p = subprocess.run([RMBG_PY, RMBG_SCRIPT, src, '--out-dir', args.dir],
                               capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)
            print(f'[rmbg] {base} rc={p.returncode} {time.time()-t0:.1f}s', flush=True)
            if p.returncode != 0 or not os.path.exists(alpha_path):
                print('  stderr:', (p.stderr or '')[-500:], flush=True)
                continue
        im = Image.open(alpha_path).convert('RGBA')
        if im.size != (px, px):
            im = im.resize((px, px), Image.Resampling.LANCZOS)
        q = im.quantize(colors=target_colors, method=Image.Quantize.FASTOCTREE,
                        dither=Image.Dither.NONE).convert('RGBA')
        out = os.path.join(args.dir, base + '-q192.png')
        q.save(out, format='PNG', optimize=True)
        # 色数按 RGB 角色数计；alpha 羽化会产生多个透明度档，不能算新颜色。
        # 注意：不能在 convert 之后再 resize，LANCZOS 插值是造新颜色的元凶。
        colors = len({px[:3] for px in q.getdata()})
        a = q.getchannel('A').getextrema()
        size = os.path.getsize(out)
        cam = measure_camera(src)
        checks = {
            'size': im.size == (px, px),
            'mode': q.mode == 'RGBA',
            'alpha': a[0] == 0 and a[1] == 255,
            'colorCount': cmin <= colors <= cmax,
            'bytes': size <= max_bytes,
            'camera': cam['pass'],
        }
        verdict = 'PASS' if all(checks.values()) else 'FAIL'
        qc = {
            'schema': 'flux.silicon-art-qc/1', 'file': os.path.basename(out),
            'size': list(im.size), 'mode': q.mode, 'alphaRange': list(a),
            'colors': colors, 'bytes': size,
            'camera': {'pitchDeg': cam['pitchDeg'], 'yawDeg': cam['yawDeg'], 'pass': cam['pass']},
            'checks': checks, 'verdict': verdict,
            'stage': 'candidate-albedo', 'adopted': False,
            'note': '不表示过 G3/G4；仅证明尺寸/alpha/色数/体积自洽。',
        }
        with open(os.path.join(args.dir, base + '.qc.json'), 'w', encoding='utf-8') as f:
            json.dump(qc, f, ensure_ascii=False, indent=2)
        with open(manifest, 'a', encoding='utf-8') as f:
            f.write(json.dumps({'schema': 'flux.silicon-art-post/1', 'file': os.path.basename(out),
                                'verdict': verdict, 'colors': colors, 'bytes': size,
                                'createdAt': time.strftime('%Y-%m-%dT%H:%M:%S%z')}, ensure_ascii=False) + '\n')
        print(f'[post] {base} {verdict} colors={colors} bytes={size}', flush=True)


if __name__ == '__main__':
    main()

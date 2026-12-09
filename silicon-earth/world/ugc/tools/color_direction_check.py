#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""color_direction_check.py — 呈图前的色脚本审计。

判据来自 DESIGN/COLOR-DIRECTION-v2.md：
- s>0.35 的高饱和像素 ≤5%，且只应落在小面积点缀区
- 明度三档：亮 180–200、中 95–145、暗 35–70；暗部非纯黑
- 70% 主导低饱和灰/炭/板岩
"""
import argparse
import json
import colorsys
import sys

import numpy as np
from PIL import Image


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--image', required=True)
    ap.add_argument('--out', default='')
    ap.add_argument('--max-high-sat', type=float, default=0.05)
    args = ap.parse_args()

    im = Image.open(args.image).convert('RGBA')
    a = np.asarray(im)
    opaque = a[a[:, :, 3] >= 128][:, :3]
    if len(opaque) == 0:
        raise SystemExit('no opaque pixels')

    rgb = opaque.astype(np.float32) / 255.0
    mx = rgb.max(axis=1)
    mn = rgb.min(axis=1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    lum = 0.299 * rgb[:, 0] + 0.587 * rgb[:, 1] + 0.114 * rgb[:, 2]

    high_sat = float((sat > 0.35).mean())
    low_sat = float((sat <= 0.22).mean())
    bright = float(((lum >= 0.70) & (lum <= 0.82)).mean())
    mid = float(((lum >= 0.37) & (lum <= 0.57)).mean())
    dark = float(((lum >= 0.14) & (lum <= 0.28)).mean())
    near_black = float((lum < 0.10).mean())

    gates = {
        'highSatLe5': {'value': round(high_sat, 4), 'max': args.max_high_sat, 'pass': high_sat <= args.max_high_sat},
        'lowSatGe70': {'value': round(low_sat, 4), 'min': 0.70, 'pass': low_sat >= 0.70},
        'valueThreeBands': {
            'bright': round(bright, 4), 'mid': round(mid, 4), 'dark': round(dark, 4),
            'pass': bright >= 0.05 and mid >= 0.20 and dark >= 0.05,
        },
        'noPureBlack': {'value': round(near_black, 4), 'max': 0.02, 'pass': near_black <= 0.02},
    }
    verdict = 'PASS' if all((g.get('pass') if isinstance(g.get('pass'), bool) else g['pass']) for g in gates.values()) else 'BLOCK'
    report = {'schema': 'flux.color-direction-check/1', 'image': args.image, 'gates': gates, 'verdict': verdict}
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as f:
            f.write(text + '\n')
    print(text)
    return 0 if verdict == 'PASS' else 2


if __name__ == '__main__':
    sys.exit(main())

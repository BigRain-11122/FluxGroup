#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""concept_quality_check.py — 概念候选图的低清三档与硬闸预检。

只做呈图前拦截，不改资产、不改契约：
- 100% / 50% / 256px 三档拼板
- alpha IoU（对定版体素 mask）
- 不透明像素颜色数
- 边缘能量保留率（50% vs 100%，缩放到同尺寸比较）

用法：
  python tools/concept_quality_check.py --candidate <png> --mask <png> --out <dir>
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw


def load_rgba(path):
    im = Image.open(path).convert('RGBA')
    return im, np.asarray(im)


def alpha_iou(cand_a, mask_a, thr=128):
    a = cand_a >= thr
    b = mask_a >= thr
    inter = np.logical_and(a, b).sum()
    union = np.logical_or(a, b).sum()
    return float(inter / union) if union else 0.0


def edge_energy(arr):
    # 用 alpha 边缘近似剪影可读性，避免把 AI 笔触噪声当结构。
    a = (arr[:, :, 3].astype(np.float32) / 255.0)
    gx = np.abs(np.diff(a, axis=1)).mean()
    gy = np.abs(np.diff(a, axis=0)).mean()
    return float(gx + gy)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--candidate', required=True)
    ap.add_argument('--mask', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--min-iou', type=float, default=0.90)
    ap.add_argument('--max-colors', type=int, default=96)
    ap.add_argument('--min-edge-retention', type=float, default=0.70)
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    cand_im, cand = load_rgba(args.candidate)
    mask_im, mask = load_rgba(args.mask)
    w, h = cand_im.size
    mask_im = mask_im.resize((w, h), Image.Resampling.NEAREST)
    mask = np.asarray(mask_im)

    iou = alpha_iou(cand[:, :, 3], mask[:, :, 3])
    opaque = cand[cand[:, :, 3] >= 128]
    colors = int(len(np.unique(opaque[:, :3], axis=0))) if len(opaque) else 0

    half = cand_im.resize((w // 2, h // 2), Image.Resampling.LANCZOS)
    quarter = cand_im.resize((256, 256), Image.Resampling.LANCZOS)
    half_np = np.asarray(half)
    half_up = np.asarray(half.resize((w, h), Image.Resampling.NEAREST))
    e100 = edge_energy(cand)
    e50 = edge_energy(half_up)
    retention = float(e50 / e100) if e100 else 0.0

    full_path = os.path.join(args.out, 'candidate-100.png')
    half_path = os.path.join(args.out, 'candidate-50.png')
    quarter_path = os.path.join(args.out, 'candidate-256.png')
    board_path = os.path.join(args.out, 'candidate-3scale-board.png')
    cand_im.save(full_path)
    half.save(half_path)
    quarter.save(quarter_path)

    checker = Image.new('RGBA', (w, h), (30, 34, 36, 255))
    d = ImageDraw.Draw(checker)
    cell = 32
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            if (x // cell + y // cell) % 2 == 0:
                d.rectangle([x, y, x + cell, y + cell], fill=(42, 46, 48, 255))

    board = Image.new('RGB', (w * 3 + 40, h + 40), (18, 20, 22))
    for i, (path, label) in enumerate([
        (full_path, '100%'), (half_path, '50%'), (quarter_path, '256px')
    ]):
        im = Image.open(path).convert('RGBA')
        bg = checker.copy().resize(im.size, Image.Resampling.NEAREST)
        bg.alpha_composite(im)
        board.paste(bg.convert('RGB'), (20 + i * (w + 10), 20))
        ImageDraw.Draw(board).text((24 + i * (w + 10), 4), label, fill=(240, 240, 240))
    board.save(board_path)

    gates = {
        'alphaIoU': {'value': round(iou, 4), 'min': args.min_iou, 'pass': iou >= args.min_iou},
        'opaqueColors': {'value': colors, 'max': args.max_colors, 'pass': colors <= args.max_colors},
        'edgeRetention50': {'value': round(retention, 4), 'min': args.min_edge_retention,
                            'pass': retention >= args.min_edge_retention},
    }
    verdict = 'PASS' if all(g['pass'] for g in gates.values()) else 'BLOCK'
    report = {
        'schema': 'flux.concept-quality-check/1',
        'candidate': os.path.abspath(args.candidate),
        'mask': os.path.abspath(args.mask),
        'size': [w, h],
        'gates': gates,
        'verdict': verdict,
        'board': os.path.abspath(board_path),
    }
    rp = os.path.join(args.out, 'quality-report.json')
    with open(rp, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False))
    return 0 if verdict == 'PASS' else 2


if __name__ == '__main__':
    sys.exit(main())

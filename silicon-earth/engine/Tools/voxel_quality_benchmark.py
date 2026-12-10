#!/usr/bin/env python3
"""体素图质量基准尺（VOXEL-HIGHPREC-SURFACE S12）。

对任意体素渲染图算可复算的「精度指标」，用于：
  1) 给标杆图（MagicaVoxel 示例）建立量化锚点；
  2) 给自家样件打分，输出与标杆的客观差距。

指标（全部来自 subsidiaries/cph4/research/R-20261207 两份正本）：
  - luma_p10/p50/p90, spread     明度结构与跨度（标杆 152-162，门槛 60）
  - dark_frac / bright_frac      暗部/亮部占比（避免死黑、避免全灰）
  - center_vs_side               中心比两侧亮多少（标杆 ≥40 灰阶）
  - palette_slots_quant          量化后的主色板槽数（44 上限，6-8 最佳）
  - edge_density                 边缘密度代理细节密度（Sobel 梯度 > 阈值的占比）
  - flat_frac                    纯色平面占比（细节节奏：过高=空，过低=噪点）

用法:
  python voxel_quality_benchmark.py <image> [--label NAME] [--out json]
  python voxel_quality_benchmark.py --batch a.png b.png c.png

依赖: Pillow, numpy（本机已装）。
"""
import argparse
import json
import sys

import numpy as np
from PIL import Image


def analyze(path: str, size: int = 512) -> dict:
    im = Image.open(path).convert("RGB")
    im.thumbnail((size, size), Image.LANCZOS)
    arr = np.asarray(im).astype(np.float32) / 255.0
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    luma = (0.2126 * r + 0.7152 * g + 0.0722 * b) * 255.0

    p10, p50, p90 = np.percentile(luma, [10, 50, 90])
    spread = float(p90 - p10)
    dark = float((luma < 40).mean())
    bright = float((luma > 200).mean())

    # 中心 vs 两侧：取中间 1/3 与左右各 1/3 的均值差
    h, w = luma.shape
    c1, c2 = w // 3, 2 * w // 3
    center = float(luma[:, c1:c2].mean())
    sides = float((luma[:, :c1].mean() + luma[:, c2:].mean()) / 2.0)

    # 量化色板：分成 16 级/通道，统计非空桶（近似色板槽数）
    q = (arr * 15).astype(np.uint8)
    codes = (q[:, :, 0] << 8) | (q[:, :, 1] << 4) | q[:, :, 2]
    counts = np.bincount(codes.ravel(), minlength=4096)
    slots = int((counts > counts.max() * 0.001).sum())

    # Sobel 梯度 -> 边缘密度（细节密度代理）
    gx = np.zeros_like(luma)
    gy = np.zeros_like(luma)
    gx[:, 1:-1] = luma[:, 2:] - luma[:, :-2]
    gy[1:-1, :] = luma[2:, :] - luma[:-2, :]
    grad = np.hypot(gx, gy)
    edge = float((grad > 18).mean())

    # 纯色平面：3x3 邻域内梯度都极小
    flat = float((grad < 3).mean())

    return {
        "label": path.split("\\")[-1].split("/")[-1],
        "path": path,
        "size_px": [int(im.width), int(im.height)],
        "luma_p10": round(float(p10), 1),
        "luma_p50": round(float(p50), 1),
        "luma_p90": round(float(p90), 1),
        "luma_spread": round(spread, 1),
        "dark_frac": round(dark, 4),
        "bright_frac": round(bright, 4),
        "center_vs_side": round(center - sides, 1),
        "palette_slots_quant": slots,
        "edge_density": round(edge, 4),
        "flat_frac": round(flat, 4),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("images", nargs="+")
    ap.add_argument("--out", help="可选：写 JSON")
    args = ap.parse_args()

    rows = [analyze(p) for p in args.images]
    out = json.dumps(rows, ensure_ascii=False, indent=2)
    print(out)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(out + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

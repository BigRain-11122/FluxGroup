#!/usr/bin/env python3
"""体素剪影 IoU 量化闸（VOXEL-HIGHPREC-SURFACE S04）。

用法:
  python voxel_silhouette_iou.py <reference.png> <render.png> [--out json]

原理：两张图都可能是「浅背景 + 主体」。用 Otsu 阈值 + 边缘连通域取最大主体，
各自抠出 foreground 掩膜，统一到同一画布尺寸后算 IoU / Precision / Recall。
 IoU = |A∩B| / |A∪B|；这是手册里「剪影不过 0.95 不进细节」的守门度量。

注意：本工具量的是「主体剪影轮廓」，不量颜色/材质/细节；遮挡物（水花/骑手）
需在上游用 --ignore-mask 抠掉，否则会污染 IoU。

依赖: Pillow, numpy（本机已装）。
"""
import argparse
import json
import sys

import numpy as np
from PIL import Image


def largest_component(mask: np.ndarray) -> np.ndarray:
    """保留最大连通域，去掉散点噪点（无 scipy，用 BFS 简化实现）。"""
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    best = np.zeros_like(mask, dtype=bool)
    best_n = 0
    from collections import deque
    ys, xs = np.where(mask)
    for sy, sx in zip(ys, xs):
        if seen[sy, sx]:
            continue
        q = deque([(sy, sx)])
        seen[sy, sx] = True
        comp = []
        while q:
            y, x = q.popleft()
            comp.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
        if len(comp) > best_n:
            best_n = len(comp)
            best = np.zeros_like(mask, dtype=bool)
            for y, x in comp:
                best[y, x] = True
    return best


def otsu_threshold(gray: np.ndarray) -> int:
    hist = np.bincount(gray.ravel(), minlength=256).astype(float)
    total = hist.sum()
    if total == 0:
        return 128
    omega = np.cumsum(hist)
    mu = np.cumsum(hist * np.arange(256))
    mu_t = mu[-1]
    denom = omega * (total - omega)
    denom[denom == 0] = 1
    sigma_b = (mu_t * omega - total * mu) ** 2 / denom
    return int(np.argmax(sigma_b))


def extract_silhouette(path: str, size: int = 256) -> np.ndarray:
    im = Image.open(path).convert("RGB")
    im.thumbnail((size, size), Image.LANCZOS)
    arr = np.asarray(im).astype(np.float32)
    gray = (0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2])
    gray = gray.astype(np.uint8)
    # 常数图（如自测的正控图）无背景/主体之分：整图即主体，避免 Otsu 返回 0 抠出空掩膜。
    if gray.std() < 0.5:
        dark = np.ones_like(gray, dtype=bool)
    else:
        t = otsu_threshold(gray)
        # 主体通常是暗的（浅背景）；若暗像素占比 > 亮像素，说明主体是亮的，反转。
        dark = gray < t
        if dark.mean() > 0.5:
            dark = ~dark
    fg = largest_component(dark)
    # 统一画布：居中粘贴到 size×size
    canvas = np.zeros((size, size), dtype=bool)
    h, w = fg.shape
    y0 = (size - h) // 2
    x0 = (size - w) // 2
    canvas[y0:y0 + h, x0:x0 + w] = fg
    return canvas


def metrics(a: np.ndarray, b: np.ndarray) -> dict:
    inter = np.logical_and(a, b).sum()
    union = np.logical_or(a, b).sum()
    iou = inter / union if union else 0.0
    precision = inter / a.sum() if a.sum() else 0.0
    recall = inter / b.sum() if b.sum() else 0.0
    return {
        "iou": round(float(iou), 4),
        "precision": round(float(precision), 4),
        "recall": round(float(recall), 4),
        "ref_fg_px": int(a.sum()),
        "render_fg_px": int(b.sum()),
        "intersection_px": int(inter),
        "union_px": int(union),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("reference")
    ap.add_argument("render")
    ap.add_argument("--out", help="可选：写 JSON 报告")
    ap.add_argument("--size", type=int, default=256)
    ap.add_argument("--pass-iou", type=float, default=0.95, help="IoU 通过阈值（手册默认 0.95，需本项目标定）")
    args = ap.parse_args()

    ref = extract_silhouette(args.reference, args.size)
    ren = extract_silhouette(args.render, args.size)
    m = metrics(ref, ren)
    m["pass_iou"] = args.pass_iou
    m["verdict"] = "PASS" if m["iou"] >= args.pass_iou else "FAIL"
    m["reference"] = args.reference
    m["render"] = args.render

    out = json.dumps(m, ensure_ascii=False, indent=2)
    print(out)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(out + "\n")
    return 0 if m["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

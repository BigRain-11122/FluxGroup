#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""silicon_camera_check.py — 图片机位闸。

用 Canny+Hough 量地面两个轴族的角度（图像坐标 y 向下），与 D18 定版
Euler(55°,25°,0°) 的理论轴角 20.91° / 119.65° 比对。参考图机位错就判负。
"""
import argparse
import json
import math
import os
import sys
import cv2
import numpy as np

EXPECTED = (20.91, 119.65)  # y-down，来自 render.js 的正交公式：pitch55/yaw25
TARGET_PITCH, TARGET_YAW = 55.0, 25.0
TOL = argparse.Namespace(deg=4.0)


def axes_for(pitch, yaw):
    p = math.radians(pitch); y = math.radians(yaw)
    ax = math.degrees(math.atan2(math.sin(p) * math.sin(y), math.cos(y))) % 180
    az = math.degrees(math.atan2(math.sin(p) * math.cos(y), -math.sin(y))) % 180
    return ax, az


def invert(measured_ax, measured_az):
    best = None
    for p in range(20, 71):
        for y in range(0, 61):
            ax, az = axes_for(p, y)
            err = (ax - measured_ax) ** 2 + (az - measured_az) ** 2
            if best is None or err < best[0]:
                best = (err, p, y)
    return best[1], best[2], math.sqrt(best[0])


def measure(path, max_side=900):
    im = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if im is None:
        raise RuntimeError('cannot read ' + path)
    h, w = im.shape
    s = max_side / max(h, w)
    im = cv2.resize(im, (int(w * s), int(h * s)))
    edges = cv2.Canny(im, 80, 180)
    lines = cv2.HoughLinesP(edges, 1, math.pi / 720, threshold=28,
                            minLineLength=38, maxLineGap=9)
    samples = []
    if lines is not None:
        for l in lines[:, 0]:
            x1, y1, x2, y2 = map(float, l)
            length = math.hypot(x2 - x1, y2 - y1)
            if length < 40:
                continue
            a = math.degrees(math.atan2(y2 - y1, x2 - x1)) % 180
            samples.append((a, length))
    clusters = []
    for target in EXPECTED:
        picked = [(a, ln) for a, ln in samples
                  if min(abs(a - target), 180 - abs(a - target)) <= TOL.deg]
        if not picked:
            clusters.append({'target': target, 'n': 0, 'mean': None, 'delta': None})
            continue
        # 圆周均值（mod 180）
        z = sum(ln * complex(math.cos(math.radians(a * 2)),
                             math.sin(math.radians(a * 2))) for a, ln in picked)
        mean = (math.degrees(math.atan2(z.imag, z.real)) / 2) % 180
        clusters.append({'target': target, 'n': len(picked), 'mean': round(mean, 2),
                         'delta': round(min(abs(mean - target), 180 - abs(mean - target)), 2)})
    if any(c['mean'] is None for c in clusters):
        pitch = yaw = err = None
    else:
        pitch, yaw, err = invert(clusters[0]['mean'], clusters[1]['mean'])
    ok = (pitch is not None and abs(pitch - TARGET_PITCH) <= TOL.deg
          and abs(yaw - TARGET_YAW) <= TOL.deg
          and all(c['n'] >= 8 for c in clusters))
    return {'size': [w, h], 'lines': len(samples), 'axes': clusters,
            'pitchDeg': pitch, 'yawDeg': yaw, 'fitError': round(err, 2) if err is not None else None,
            'pass': ok}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('images', nargs='+')
    ap.add_argument('--tol', type=float, default=6.0)
    ap.add_argument('--json', default='')
    args = ap.parse_args()
    TOL.deg = args.tol
    out = {}
    for p in args.images:
        r = measure(p)
        out[os.path.basename(p)] = r
        verdict = 'PASS' if r['pass'] else 'FAIL'
        axes = ', '.join(f"target={c['target']} mean={c['mean']} n={c['n']} d={c['delta']}"
                         for c in r['axes'])
        print(f"{verdict} {os.path.basename(p)} | pitch={r['pitchDeg']} yaw={r['yawDeg']} fit={r['fitError']} | {axes}")
    if args.json:
        with open(args.json, 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=2)


if __name__ == '__main__':
    main()

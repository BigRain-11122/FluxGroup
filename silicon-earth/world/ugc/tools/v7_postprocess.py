#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7_postprocess.py — Qwen/Krea 概念出图的后处理工艺链（不量化、不抠底）。

与 silicon_art_post.py 的区别：那个是体素通道图→56 色量化→RGBA 资产链；
本件是 v7 厚笔触概念图→成品插画质感的工艺链，保留全部色阶与笔触。

工艺（全部可调、可关）：
  1) upscale    LANCZOS 放大（真超分另走 ComfyUI 4x 节点）
  2) unsharp    局部对比度/锐化（USM），补 Qwen 直出的软边
  3) split     分色：暖高光 + 天青阴影（v7 配色锚 #E8DCC4 / sky-teal）
  4) grain      细颗粒（去 AI 塑料感，模拟 2000s 胶片底）
  5) halation   高光晕染（发光边缘轻微外溢，欧美 3A 工作室厚涂的光感）
  6) vignette   极轻暗角（把注意力收回主体，不破坏 high-key）

每档独立出图并写 params.json，方便盲评对比。产物=G-DESIGN 概念候选，非资产。

用法：
  python v7_postprocess.py --src <png> --out <dir>
  python v7_postprocess.py --src <png> --out <dir> --preset A --no-grain
"""
from __future__ import annotations

import argparse
import json
import os
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance

# v7 色锚
WARM_HI = np.array([232, 220, 196], dtype=np.float32)   # #E8DCC4 warm cream
TEAL_LO = np.array([104, 138, 142], dtype=np.float32)   # sky-teal shadow

PRESETS = {
    # 保守：只补软边和一点颗粒，最接近原图
    'A': dict(upscale=1.0, unsharp=(1.15, 15, 2), split=0.05, grain=0.010, halation=0.0, vignette=0.0),
    # 标准：v7 完整工艺，分色+颗粒+微晕染
    'B': dict(upscale=1.5, unsharp=(1.35, 35, 3), split=0.12, grain=0.018, halation=0.10, vignette=0.06),
    # 强：更厚涂更电影感，用于盲评上限
    'C': dict(upscale=2.0, unsharp=(1.6, 60, 3), split=0.20, grain=0.026, halation=0.18, vignette=0.10),
}


def _unsharp(im, radius, percent, threshold):
    # Pillow 13 要求 radius/threshold 为 int（浮点会 TypeError）
    return im.filter(ImageFilter.UnsharpMask(radius=max(1, int(round(radius))),
                                             percent=int(percent),
                                             threshold=max(0, int(threshold))))


def _split_tone(arr, amount):
    """轻微分色：高光往暖色偏、阴影往天青偏，只改色相不改亮度。
    之前版本把 (WARM_HI-128) 直接加到像素会推高亮度导致过曝——改为
    在 Lab 式思路下只做通道间相对偏移，保持每个像素的亮度(V)不变。"""
    if amount <= 0:
        return arr
    lum = (arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114)[..., None]
    hi = np.clip((lum - 140) / 115.0, 0, 1)     # 高光权重
    lo = np.clip((120 - lum) / 120.0, 0, 1)     # 阴影权重
    # 目标色相偏移向量（相对中性灰，幅度小）
    warm_shift = (WARM_HI - WARM_HI.mean()) * 0.15   # 暖：R+、B-
    teal_shift = (TEAL_LO - TEAL_LO.mean()) * 0.15   # 青：R-、G+/B+
    shift = hi * warm_shift[None, None, :] + lo * teal_shift[None, None, :]
    out = arr + shift * amount * 10
    # 关键：把亮度拉回原值，只留色相变化 -> 绝不过曝
    out_lum = (out[..., 0] * 0.299 + out[..., 1] * 0.587 + out[..., 2] * 0.114)[..., None]
    out = out + (lum - out_lum)
    return np.clip(out, 0, 255)


def _grain(arr, amount, seed):
    if amount <= 0:
        return arr
    rng = np.random.default_rng(seed)
    # 亮度域颗粒：中间调最明显，高光/死黑收敛（模拟胶片特性）
    lum = arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114
    mid = np.clip(1.0 - np.abs(lum - 128) / 128.0, 0.15, 1.0)
    # 每个通道独立同分布噪声，shape 与 arr 完全一致，避免广播歧义
    noise = rng.normal(0, amount * 255, size=arr.shape) * mid[..., None]
    return np.clip(arr + noise, 0, 255)


def _halation(arr, amount):
    if amount <= 0:
        return arr
    lum = arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114
    bright = np.clip((lum - 190) / 65.0, 0, 1)
    # 用 PIL 高斯模糊做外溢（大半径）
    glow = Image.fromarray((bright * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(18))
    glow = np.asarray(glow, dtype=np.float32) / 255.0
    warm = np.array([255, 226, 178], dtype=np.float32)
    out = arr + glow[..., None] * warm[None, None, :] * (amount * 18)
    return np.clip(out, 0, 255)


def _vignette(arr, amount):
    if amount <= 0:
        return arr
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w / 2, h / 2
    r = np.sqrt(((xx - cx) / cx) ** 2 + ((yy - cy) / cy) ** 2) / np.sqrt(2)
    mask = np.clip(r - 0.55, 0, 1) / 0.45
    return np.clip(arr * (1 - amount * mask[..., None]), 0, 255)


def process(src, out_dir, preset, seed, overrides=None):
    p = dict(PRESETS[preset])
    if overrides:
        p.update(overrides)
    im = Image.open(src).convert('RGB')
    if p['upscale'] != 1.0:
        nw, nh = int(im.width * p['upscale']), int(im.height * p['upscale'])
        im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    rad, pct, thr = p['unsharp']
    im = _unsharp(im, rad, pct, thr)
    arr = np.asarray(im, dtype=np.float32)
    arr = _split_tone(arr, p['split'])
    arr = _grain(arr, p['grain'], seed)
    arr = _halation(arr, p['halation'])
    arr = _vignette(arr, p['vignette'])
    out_im = Image.fromarray(arr.astype(np.uint8), mode='RGB')

    base = os.path.splitext(os.path.basename(src))[0]
    name = "%s-PP-%s.png" % (base, preset)
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, name)
    out_im.save(dst, format='PNG', optimize=True)
    params = {'src': src, 'preset': preset, 'params': p, 'seed': seed,
              'size': list(out_im.size), 'out': dst}
    with open(os.path.join(out_dir, name.replace('.png', '.json')), 'w', encoding='utf-8') as f:
        json.dump(params, f, ensure_ascii=False, indent=1)
    print("PP", preset, dst, out_im.size, os.path.getsize(dst), flush=True)
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--preset', default='B', choices=list(PRESETS))
    ap.add_argument('--all', action='store_true', help='出 A/B/C 三档')
    ap.add_argument('--seed', type=int, default=20261206)
    ap.add_argument('--no-grain', action='store_true')
    ap.add_argument('--no-halation', action='store_true')
    a = ap.parse_args()
    ov = {}
    if a.no_grain:
        ov['grain'] = 0.0
    if a.no_halation:
        ov['halation'] = 0.0
    presets = list(PRESETS) if a.all else [a.preset]
    for p in presets:
        process(a.src, a.out, p, a.seed + ord(p), ov)


if __name__ == '__main__':
    main()

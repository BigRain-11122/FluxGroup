#!/usr/bin/env python3
"""高精度体素验收闸（VOXEL-HIGHPREC-SURFACE S04+S12 合并入口）。

把剪影 IoU 与质量基准尺串成一道闸门，供建模流程第 4/9 步调用。
- 剪影闸：render 对 reference 的 IoU ≥ --iou-threshold。
- 质感闸：flat_frac ≤ --max-flat、edge_density ≥ --min-edge（对标 MagicaVoxel sample0）。
- 自测：--self-test 跑三态负控（自比满分/噪声垫底/常数图无细节），任一不红则拒判。

用法:
  python voxel_highprec_gate.py <reference.png> <render.png> [--out json]
  python voxel_highprec_gate.py --self-test

设计依据: subsidiaries/cph4/research/R-20261207-voxel-highprec-modeling-sop.md v2 §3/§4.4
"""
import argparse
import json
import sys

import numpy as np
from PIL import Image

from voxel_silhouette_iou import extract_silhouette, metrics
from voxel_quality_benchmark import analyze


def gate(reference: str, render: str, iou_threshold: float, max_flat: float, min_edge: float) -> dict:
    ref_mask = extract_silhouette(reference)
    ren_mask = extract_silhouette(render)
    sil = metrics(ref_mask, ren_mask)
    bench = analyze(render)

    checks = [
        {"name": "silhouette_iou", "value": sil["iou"], "op": ">=", "threshold": iou_threshold,
         "pass": sil["iou"] >= iou_threshold},
        {"name": "flat_frac", "value": bench["flat_frac"], "op": "<=", "threshold": max_flat,
         "pass": bench["flat_frac"] <= max_flat},
        {"name": "edge_density", "value": bench["edge_density"], "op": ">=", "threshold": min_edge,
         "pass": bench["edge_density"] >= min_edge},
    ]
    verdict = "PASS" if all(c["pass"] for c in checks) else "FAIL"
    return {
        "verdict": verdict,
        "reference": reference,
        "render": render,
        "checks": checks,
        "benchmark": bench,
    }


def self_test() -> bool:
    """三态负控：闸门必须能区分好图与坏图，否则拒绝工作。"""
    import tempfile
    import os
    ok = True
    with tempfile.TemporaryDirectory() as d:
        good = os.path.join(d, "good.png")
        noise = os.path.join(d, "noise.png")
        flat = os.path.join(d, "flat.png")
        Image.fromarray(np.full((128, 128, 3), 100, dtype=np.uint8)).save(good)
        Image.fromarray(np.random.default_rng(1).integers(0, 255, (128, 128, 3), dtype=np.uint8)).save(noise)
        Image.fromarray(np.full((128, 128, 3), 200, dtype=np.uint8)).save(flat)

        # 正控：自己比自己，IoU 必满分。
        pos = gate(good, good, 0.95, 1.0, 0.0)
        pos_ok = pos["checks"][0]["pass"]
        print(f"[selftest] positive_iou={pos_ok} value={pos['checks'][0]['value']}")
        ok &= pos_ok

        # 负控1：噪声图，IoU 必须判红。
        neg_iou = gate(good, noise, 0.95, 1.0, 0.0)
        neg_iou_ok = not neg_iou["checks"][0]["pass"]
        print(f"[selftest] negative_iou={neg_iou_ok} value={neg_iou['checks'][0]['value']}")
        ok &= neg_iou_ok

        # 负控2：全亮常数图，质感闸的 flat_frac 必须判红（细节密度=0）。
        neg_flat = gate(good, flat, 0.0, 0.5, 0.0)
        flat_check = next(c for c in neg_flat["checks"] if c["name"] == "flat_frac")
        neg_flat_ok = not flat_check["pass"]
        print(f"[selftest] negative_flat={neg_flat_ok} value={flat_check['value']}")
        ok &= neg_flat_ok

    print(f"[selftest] verdict={'PASS' if ok else 'FAIL'}")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("reference", nargs="?")
    ap.add_argument("render", nargs="?")
    ap.add_argument("--iou-threshold", type=float, default=0.95)
    ap.add_argument("--max-flat", type=float, default=0.5)
    ap.add_argument("--min-edge", type=float, default=0.10)
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        return 0 if self_test() else 1
    if not args.reference or not args.render:
        ap.error("需要 reference 与 render 两张图，或用 --self-test")

    result = gate(args.reference, args.render, args.iou_threshold, args.max_flat, args.min_edge)
    out = json.dumps(result, ensure_ascii=False, indent=2)
    print(out)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(out + "\n")
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

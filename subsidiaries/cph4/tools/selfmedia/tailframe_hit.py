# -*- coding: utf-8 -*-
"""tailframe_hit.py — 尾帧命中率：生成片段最后一帧 vs 目标尾帧的 SSIM。

用于 fl2va 验收（S5 试烧 ≥0.60 / S6 正烧 ≥0.70）。
用法：
  python subsidiaries/cph4/tools/selfsubsidiaries/media/tailframe_hit.py --clip <mp4> --target <png> [--json out.json]
退出码 0 = 命中；1 = 未命中
"""
import argparse, io, json, os, subprocess, sys
import numpy as np

W, H = 256, 144


def last_frame(clip):
    r = subprocess.run(["ffmpeg", "-v", "error", "-sseof", "-0.2", "-i", clip, "-update", "1",
                        "-vf", "scale=%d:%d" % (W, H), "-q:v", "2", "-f", "image2pipe", "-vcodec", "png", "-"],
                       capture_output=True)
    if len(r.stdout) < 1000:
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", clip, "-vf", "scale=%d:%d" % (W, H),
                            "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    return r.stdout


def load_gray(data):
    from PIL import Image
    im = Image.open(io.BytesIO(data)).convert("L").resize((W, H))
    return np.asarray(im, dtype=np.float32) / 255.0


def ssim(a, b):
    C1, C2 = 0.01 ** 2, 0.03 ** 2
    mu_a, mu_b = a.mean(), b.mean()
    va, vb = a.var(), b.var()
    cov = ((a - mu_a) * (b - mu_b)).mean()
    return float(((2 * mu_a * mu_b + C1) * (2 * cov + C2)) /
                 ((mu_a ** 2 + mu_b ** 2 + C1) * (va + vb + C2)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clip", required=True)
    ap.add_argument("--target", required=True)
    ap.add_argument("--min", type=float, default=0.60)
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    if not (os.path.exists(a.clip) and os.path.exists(a.target)):
        print("MISSING input"); return 2
    lf = last_frame(a.clip)
    if len(lf) < 1000:
        print("NO LAST FRAME"); return 2
    g1 = load_gray(lf)
    g2 = load_gray(io.open(a.target, "rb").read())
    s = ssim(g1, g2)
    # 也报一个"结构"参考：边缘密度差（构图是否落到目标）
    e1 = float(np.abs(np.diff(g1, axis=1)).mean())
    e2 = float(np.abs(np.diff(g2, axis=1)).mean())
    out = {"clip": os.path.basename(a.clip), "target": os.path.basename(a.target),
           "ssim": round(s, 4), "min": a.min, "edge_gen": round(e1, 4), "edge_target": round(e2, 4),
           "verdict": "HIT" if s >= a.min else "MISS"}
    print(json.dumps(out, ensure_ascii=False))
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        io.open(a.json, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if s >= a.min else 1


if __name__ == "__main__":
    sys.exit(main())

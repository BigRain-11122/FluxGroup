# -*- coding: utf-8 -*-
"""calibrate_kf_gate.py — 用"已通过的成片镜头"当正控，标定关键帧闸的阈值。

方法：取 v8 成片的 59 段（已过群审）逐段测 6 项指标 → 分位数 → 以 P95 作为放行线，
再留 5% 余量。这样闸不会拦已证明可用的画面（正控），也不会放到明显废片。
"""
import io, json, os, subprocess, sys
import numpy as np

import argparse
_ap = argparse.ArgumentParser(description="用正控样本标定 KF 闸阈值")
_ap.add_argument("--dir", default=r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\v3-burn\kf")
_a = _ap.parse_args()
SEG = _a.dir
OUT = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv-album-001-original\kf-gate-thresholds.json"
W, H = 96, 54


def metrics(p):
    pre = ["-ss", "0.4"] if p.lower().endswith((".mp4", ".mov")) else []
    r = subprocess.run(["ffmpeg", "-v", "error"] + pre + ["-i", p, "-frames:v", "1",
                        "-vf", "scale=%d:%d" % (W, H), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True)
    if len(r.stdout) < W * H * 3:
        return None
    img = np.frombuffer(r.stdout[:W * H * 3], dtype=np.uint8).reshape(H, W, 3).astype(np.float32) / 255.0
    lum = img[:, :, 0] * 0.299 + img[:, :, 1] * 0.587 + img[:, :, 2] * 0.114
    hot = (lum > 0.82)
    small = hot[::2, ::2]
    from collections import deque
    seen = np.zeros_like(small, bool); blobs = 0
    for y in range(small.shape[0]):
        for x in range(small.shape[1]):
            if small[y, x] and not seen[y, x]:
                blobs += 1; q = deque([(y, x)]); seen[y, x] = True
                while q:
                    cy, cx = q.popleft()
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < small.shape[0] and 0 <= nx < small.shape[1] and small[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True; q.append((ny, nx))
    return {"luma": float(lum.mean()), "contrast": float(lum.std()),
            "hot": float(hot.mean()), "warmth": float((img[:, :, 0] - img[:, :, 2]).mean()),
            "blobs": int(blobs)}


rows = []
for f in sorted(os.listdir(SEG)):
    if f.lower().endswith((".png", ".jpg")):
        m = metrics(os.path.join(SEG, f))
        if m:
            rows.append(m)
if not rows:
    print("no reference segments"); sys.exit(2)

def q(key, pct):
    return float(np.percentile([r[key] for r in rows], pct))

cfg = {
    "calibrated_from": SEG + " (产出过成片的关键帧·正控)",
    "n": len(rows),
    "luma":  {"min": max(0.05, round(q("luma", 5) - 0.02, 3)), "max": round(q("luma", 95) + 0.03, 3)},
    "contrast_min": round(max(0.04, q("contrast", 5) - 0.01), 3),
    "warmth_min": round(min(-0.02, q("warmth", 5) - 0.01), 3),
    "hot_max_by_type": {
        "light": round(max(0.03, q("hot", 90) + 0.01), 3),
        "text":  round(max(0.06, q("hot", 98) + 0.02), 3),
        "face":  round(max(0.02, q("hot", 90) + 0.01), 3),
        "place": round(max(0.04, q("hot", 95) + 0.01), 3),
    },
    "blobs_max_by_type": {
        "light": int(max(3, np.percentile([r["blobs"] for r in rows], 95) + 1)),
        "text": 99,
        "face": int(max(3, np.percentile([r["blobs"] for r in rows], 95) + 1)),
        "place": int(max(4, np.percentile([r["blobs"] for r in rows], 95) + 2)),
    },
}
io.open(OUT, "w", encoding="utf-8").write(json.dumps(cfg, ensure_ascii=False, indent=1))
print(json.dumps(cfg, ensure_ascii=False, indent=1))
print("\n实测分布: luma P5-P95 = %.3f-%.3f | contrast P5 = %.3f | hot P90/P98 = %.3f/%.3f | blobs P95 = %d | warmth P5 = %+.3f" % (
    q("luma", 5), q("luma", 95), q("contrast", 5), q("hot", 90), q("hot", 98),
    int(np.percentile([r["blobs"] for r in rows], 95)), q("warmth", 5)))

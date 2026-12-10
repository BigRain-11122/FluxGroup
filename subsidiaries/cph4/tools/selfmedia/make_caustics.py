# -*- coding: utf-8 -*-
"""make_caustics.py — procedural slow water-shadow pattern (grayscale loop) for the '暗水影' pass."""
import os, subprocess, sys
import numpy as np

OUT = r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\finishing\caustics-10s.mp4"
W, H, FPS, SECS = 672, 384, 24, 10
os.makedirs(os.path.dirname(OUT), exist_ok=True)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
frames = []
rng = np.random.default_rng(20261128)
for i in range(FPS * SECS):
    t = i / FPS
    # three slow interfering wave trains + one drifting ripple centre
    a = np.sin((xx * 0.055 + yy * 0.021) + t * 0.55)
    b = np.sin((xx * -0.031 + yy * 0.047) + t * 0.41 + 1.7)
    c = np.sin(np.sqrt((xx - W * 0.5) ** 2 + (yy - H * 0.45) ** 2) * 0.075 - t * 1.1)
    s = (a * 0.9 + b * 0.8 + c * 0.5)
    # caustics = thin bright filaments along interference nodes (zero crossings)
    v = np.exp(-(s * s) / 0.020)
    v = v / (v.max() + 1e-6)
    v = np.power(v, 1.6)
    img = (v * 255).astype(np.uint8)
    frames.append(img)

raw = b"".join(f.tobytes() for f in frames)
p = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray",
                    "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-an", OUT], input=raw, capture_output=True)
print("rc", p.returncode, p.stderr.decode("utf-8", "replace")[-300:])
print("out", OUT, os.path.getsize(OUT) if os.path.exists(OUT) else 0)

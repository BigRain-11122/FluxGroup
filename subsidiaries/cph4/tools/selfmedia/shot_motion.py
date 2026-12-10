# -*- coding: utf-8 -*-
"""shot_motion.py — per-shot motion score (mean abs frame diff) to find dead/stiff shots."""
import io, json, os, subprocess, sys
import numpy as np

SEG = r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\final-v4\seg768"
OUT = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\out\mv\shot-motion-v4.json"
W, H = 96, 54

rows = []
files = sorted(f for f in os.listdir(SEG) if f.endswith(".mp4"))
print("segments", len(files), flush=True)
for i, f in enumerate(files):
    p = os.path.join(SEG, f)
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", "scale=%d:%d,format=gray" % (W, H),
                        "-f", "rawvideo", "-"], capture_output=True)
    buf = r.stdout
    n = len(buf) // (W * H)
    if n < 2:
        continue
    fr = np.frombuffer(buf[:n * W * H], dtype=np.uint8).reshape(n, H, W).astype(np.float32)
    d = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    rows.append({"shot": f[:-4], "frames": int(n), "motion_mean": round(float(d.mean()), 3),
                 "motion_p10": round(float(np.percentile(d, 10)), 3),
                 "still_ratio": round(float((d < 0.35).mean()), 3)})
    if i % 20 == 0:
        print("..%d" % i, flush=True)

rows.sort(key=lambda r: r["motion_mean"])
io.open(OUT, "w", encoding="utf-8").write(json.dumps(rows, ensure_ascii=False, indent=1))
print("\n== 最呆的 14 镜（motion_mean 最低）==")
for r in rows[:14]:
    print("  %-26s motion=%5.2f p10=%5.2f still=%.2f frames=%d" %
          (r["shot"], r["motion_mean"], r["motion_p10"], r["still_ratio"], r["frames"]))
print("\nmedian motion=%.2f" % float(np.median([r["motion_mean"] for r in rows])))

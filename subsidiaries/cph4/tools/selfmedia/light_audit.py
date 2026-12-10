# -*- coding: utf-8 -*-
"""light_audit.py — per-shot lighting metrics: hot-spot count, contrast, colour cast, key direction.

'Deliberate multi-point lighting' shows up as several small hot blobs of similar size plus a
flat mid-tone fill. Beautiful single-source light shows one dominant direction, soft falloff
and a warm/neutral cast that is consistent across the film.
"""
import io, json, os, subprocess, sys
import numpy as np

SEG = r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\final-v5\seg768"
PLAN = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv-album-001-original\.assembly-plan-v5.json"
OUT = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\out\mv\light-audit-v5.json"
W, H = 192, 108

plan = {p["id"]: p for p in json.load(io.open(PLAN, encoding="utf-8"))}
rows = []
files = sorted(f for f in os.listdir(SEG) if f.endswith(".mp4"))


def blobs(mask):
    """cheap connected-component count on a coarse grid (4-neighbour flood fill)."""
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    n = 0
    from collections import deque
    for y in range(h):
        for x in range(w):
            if mask[y, x] and not seen[y, x]:
                n += 1
                q = deque([(y, x)])
                seen[y, x] = True
                while q:
                    cy, cx = q.popleft()
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            q.append((ny, nx))
    return n


for i, f in enumerate(files):
    p = os.path.join(SEG, f)
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "0.4", "-i", p, "-frames:v", "1",
                        "-vf", "scale=%d:%d" % (W, H), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True)
    if len(r.stdout) < W * H * 3:
        continue
    img = np.frombuffer(r.stdout[:W * H * 3], dtype=np.uint8).reshape(H, W, 3).astype(np.float32) / 255.0
    lum = img[:, :, 0] * 0.299 + img[:, :, 1] * 0.587 + img[:, :, 2] * 0.114
    hot = lum > 0.82
    hot_ratio = float(hot.mean())
    nb = blobs(hot) if hot_ratio > 0.0005 else 0
    # left/right key imbalance (which side the light comes from)
    left = lum[:, : W // 2].mean(); right = lum[:, W // 2:].mean()
    top = lum[: H // 2].mean(); bot = lum[H // 2:].mean()
    warm = float((img[:, :, 0] - img[:, :, 2]).mean())     # >0 = warm cast
    rows.append({
        "shot": f[:-4], "code": plan.get(f[:-4], {}).get("code", ""),
        "section": plan.get(f[:-4], {}).get("section", ""),
        "luma": round(float(lum.mean()), 3),
        "contrast": round(float(lum.std()), 3),
        "hot_ratio": round(hot_ratio, 4),
        "hot_blobs": nb,
        "key_lr": round(float(left - right), 3),
        "key_tb": round(float(top - bot), 3),
        "warmth": round(warm, 3),
    })
    if i % 20 == 0:
        print("..%d/%d" % (i, len(files)), flush=True)

io.open(OUT, "w", encoding="utf-8").write(json.dumps(rows, ensure_ascii=False, indent=1))

multi = [r for r in rows if r["hot_blobs"] >= 3]
flat = [r for r in rows if r["contrast"] < 0.10]
cold = [r for r in rows if r["warmth"] < -0.01]
hot = [r for r in rows if r["hot_ratio"] > 0.02]

print("\nshots=%d" % len(rows))
print("多点光源嫌疑（hot_blobs>=3）: %d" % len(multi))
for r in sorted(multi, key=lambda r: -r["hot_blobs"])[:12]:
    print("   %-6s %-32s blobs=%d hot=%.3f contrast=%.3f luma=%.2f" %
          (r["shot"], r["code"][:32], r["hot_blobs"], r["hot_ratio"], r["contrast"], r["luma"]))
print("\n高光爆点过多（hot_ratio>2%%）: %d" % len(hot))
for r in sorted(hot, key=lambda r: -r["hot_ratio"])[:8]:
    print("   %-6s %-32s hot=%.3f blobs=%d" % (r["shot"], r["code"][:32], r["hot_ratio"], r["hot_blobs"]))
print("\n平淡/无光比（contrast<0.10）: %d" % len(flat))
print("偏冷（warmth<-0.01）: %d" % len(cold))
print("wrote", OUT)

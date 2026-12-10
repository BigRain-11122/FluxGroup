# -*- coding: utf-8 -*-
"""Measure grade against mv-colorist hard gates: black p1, highlight p99, clip, banded R-B."""
import os, sys, json
import cv2, numpy as np

p = sys.argv[1] if len(sys.argv) > 1 else (
    r'K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\v12\STONE-v12-SELECT-REEL.mp4')
cap = cv2.VideoCapture(p)
fps = cap.get(cv2.CAP_PROP_FPS) or 24
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
samples = []
for i in np.linspace(0, max(0, n - 1), 24).astype(int):
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
    ok, bgr = cap.read()
    if not ok:
        continue
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32)
    y = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    rb = rgb[:, :, 0] - rgb[:, :, 2]
    p1, p99 = np.percentile(y, [1, 99])
    clip = float(((rgb >= 254).any(axis=2)).mean())
    bands = {}
    for name, lo, hi in (('shadow', 0, 60), ('mid', 60, 180), ('high', 180, 256)):
        m = (y >= lo) & (y < hi)
        bands[name] = round(float(np.median(rb[m])), 1) if m.any() else None
    samples.append({'t': round(i / fps, 2), 'p1': round(float(p1), 1),
                    'p99': round(float(p99), 1), 'clip_pct': round(clip * 100, 3),
                    'rb': bands})
cap.release()
agg = {
    'black_p1_median': round(float(np.median([s['p1'] for s in samples])), 1),
    'highlight_p99_median': round(float(np.median([s['p99'] for s in samples])), 1),
    'clip_pct_max': max(s['clip_pct'] for s in samples),
    'rb_median': {b: round(float(np.median([s['rb'][b] for s in samples if s['rb'][b] is not None])), 1)
                  for b in ('shadow', 'mid', 'high')},
    'gate': {'black_p1': '10-14', 'highlight_p99': '247-251', 'clip_pct': '0',
             'rb_shadow': '+24~32', 'rb_mid': '+110~130', 'rb_high': '+20~35'},
}
print(json.dumps({'file': p, 'aggregate': agg, 'samples': samples}, ensure_ascii=False, indent=2))

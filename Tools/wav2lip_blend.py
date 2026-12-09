# -*- coding: utf-8 -*-
"""Feather-blend Wav2Lip face patch back into original frames to remove the seam.

Usage: python wav2lip_blend.py <original> <wav2lip_silent> <out>
"""
import os, sys, cv2, numpy as np
from insightface.app import FaceAnalysis

orig_p, w2l_p, out_p = sys.argv[1:4]
w2l_weight = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
app = FaceAnalysis(name='antelopev2', root=r'D:\ComfyUI\ComfyUI\models\insightface',
                   providers=['CPUExecutionProvider'])
app.prepare(ctx_id=-1, det_size=(640, 640))

cap_o = cv2.VideoCapture(orig_p)
cap_w = cv2.VideoCapture(w2l_p)
fps = cap_o.get(cv2.CAP_PROP_FPS) or 24
w = int(cap_o.get(cv2.CAP_PROP_FRAME_WIDTH))
h = int(cap_o.get(cv2.CAP_PROP_FRAME_HEIGHT))
writer = cv2.VideoWriter(out_p, cv2.VideoWriter_fourcc(*'mp4v'), fps, (w, h))
n = 0
while True:
    ok_o, fo = cap_o.read()
    ok_w, fw = cap_w.read()
    if not (ok_o and ok_w):
        break
    fw = cv2.resize(fw, (w, h), interpolation=cv2.INTER_LINEAR)
    faces = [f for f in (app.get(fo) or []) if getattr(f, 'bbox', None) is not None]
    if not faces:
        writer.write(fo)
        n += 1
        continue
    f = max(faces, key=lambda x: (x.bbox[2]-x.bbox[0])*(x.bbox[3]-x.bbox[1]))
    x1, y1, x2, y2 = [int(v) for v in f.bbox[:4]]
    # Wav2Lip pads default [0,10,0,0]: only bottom expanded.
    y2 = min(h, y2 + 10)
    mask = np.zeros((h, w), dtype=np.float32)
    mask[max(0, y1):y2, max(0, x1):min(w, x2)] = 1.0
    k = max(21, int(min(w, h) * 0.025) | 1)
    mask = cv2.GaussianBlur(mask, (k, k), 0)[:, :, None] * w2l_weight
    blended = fo.astype(np.float32) * (1 - mask) + fw.astype(np.float32) * mask
    writer.write(np.clip(blended, 0, 255).astype(np.uint8))
    n += 1
cap_o.release(); cap_w.release(); writer.release()
print('BLENDED', n, 'frames ->', out_p)

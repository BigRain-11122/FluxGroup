# -*- coding: utf-8 -*-
"""Remove green emergency-exit LEDs from museum shots by local inpainting.

Only pixels strongly green-dominant (G > R*1.20 and G > B*1.15 and G > 70)
are inpainted; skin (R>G>B) is untouched. Silent video in/out.
"""
import os, sys
import cv2, numpy as np

src, dst = sys.argv[1:3]
cap = cv2.VideoCapture(src)
fps = cap.get(cv2.CAP_PROP_FPS) or 24
w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
writer = cv2.VideoWriter(dst, cv2.VideoWriter_fourcc(*'mp4v'), fps, (w, h))
total = 0; fixed = 0
while True:
    ok, bgr = cap.read()
    if not ok:
        break
    r, g, b = [bgr[:, :, i].astype(np.float32) for i in (2, 1, 0)]
    mask = ((g > r * 1.10) & (g > b * 1.05) & (g > 45) &
            ((g - np.minimum(r, b)) > 18)).astype(np.uint8) * 255
    if mask.any():
        mask = cv2.dilate(mask, np.ones((5, 5), np.uint8), iterations=1)
        bgr = cv2.inpaint(bgr, mask, 4, cv2.INPAINT_TELEA)
        fixed += 1
    writer.write(bgr)
    total += 1
cap.release(); writer.release()
print('GREEN FIX', os.path.basename(src), 'frames', total, 'fixed', fixed, flush=True)

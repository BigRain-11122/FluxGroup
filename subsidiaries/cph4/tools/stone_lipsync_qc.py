# -*- coding: utf-8 -*-
"""Mechanical lip-sync QC: mouth aperture peaks vs word onsets from faster-whisper.

Usage: python stone_lipsync_qc.py <video> <song_start_s> [words_json]
Output JSON includes alignment ratio and peak count. Higher is better.
"""
import os, sys, json
import cv2, numpy as np
from insightface.app import FaceAnalysis

def _fg_root():
    """仓库根：向上找 .git（2026-12-09 两条线重排后不再数点点）。"""
    import subprocess as _s
    try:
        o = _s.run(["git", "rev-parse", "--show-toplevel"],
                   cwd=os.path.dirname(os.path.abspath(__file__)),
                   capture_output=True, text=True)
        if o.returncode == 0 and o.stdout.strip():
            return o.stdout.strip().replace("/", os.sep)
    except Exception:
        pass
    return os.path.dirname(os.path.abspath(__file__))
ROOT = _fg_root()
WORDS = os.path.join(ROOT, 'media', 'mv-album-001-jay', 'v12', 'lyric-words.json')
video = sys.argv[1]
start = float(sys.argv[2]) if len(sys.argv) > 2 else 77.0
words_path = sys.argv[3] if len(sys.argv) > 3 else WORDS

app = FaceAnalysis(name='antelopev2', root=r'D:\ComfyUI\ComfyUI\models\insightface',
                   providers=['CPUExecutionProvider'])
app.prepare(ctx_id=-1, det_size=(640, 640))

cap = cv2.VideoCapture(video)
fps = cap.get(cv2.CAP_PROP_FPS) or 24
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
dur = n / fps
ap = []
for i in range(n):
    ok, fr = cap.read()
    if not ok:
        break
    faces = [f for f in (app.get(fr) or []) if getattr(f, 'bbox', None) is not None]
    if not faces:
        ap.append(np.nan)
        continue
    f = max(faces, key=lambda x: (x.bbox[2]-x.bbox[0])*(x.bbox[3]-x.bbox[1]))
    lm = getattr(f, 'landmark_2d_106', None)
    if lm is None:
        ap.append(np.nan)
        continue
    mouth = np.asarray(lm[60:73], dtype=np.float32)
    eye = np.asarray(lm[33:53], dtype=np.float32)
    scale = max(1.0, float(np.ptp(eye[:, 0])))
    ap.append(float(np.ptp(mouth[:, 1]) / scale))
cap.release()

sig = np.asarray(ap, dtype=np.float32)
good = np.isfinite(sig)
if good.sum() < 10:
    raise SystemExit('NO FACE LANDMARKS')
sig[~good] = float(np.nanmedian(sig[good]))
k = max(3, int(round(fps * 0.08)) | 1)
sm = np.convolve(sig, np.ones(k) / k, mode='same')
# local maxima with prominence relative to local noise
prom = float(np.nanstd(sm) * 0.35)
peaks = [i for i in range(2, len(sm) - 2)
         if sm[i] >= sm[i-1] and sm[i] > sm[i+1] and sm[i] - np.min(sm[max(0,i-6):i+7]) > prom]
peak_times = [i / fps for i in peaks]

words = json.load(open(WORDS, encoding='utf-8'))['words']
onsets = [float(w['start']) - start for w in words
          if start <= float(w['start']) < start + dur and float(w.get('probability', 0)) >= 0.20]
tol = 0.15
hits = sum(1 for o in onsets if any(abs(o - p) <= tol for p in peak_times))
ratio = round(hits / max(1, len(onsets)), 4)
out = {'video': video, 'song_start': start, 'duration': round(dur, 3),
       'fps': round(fps, 2), 'mouth_peak_count': len(peak_times),
       'word_onsets': len(onsets), 'hits': hits, 'tolerance_s': tol,
       'alignment_ratio': ratio,
       'peak_times': [round(t, 3) for t in peak_times[:80]],
       'onsets': [round(o, 3) for o in onsets[:80]]}
print(json.dumps(out, ensure_ascii=False))

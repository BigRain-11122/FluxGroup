# -*- coding: utf-8 -*-
"""face_audit.py — 用 insightface 给镜头池里的「人脸」聚类，量化男主/女主一致性。

为什么（CEO 2026-11-25：「男主角的一致性崩了，尤其是古代」）：
  是否同一个人不该靠眼看——取每个镜头中间帧的人脸 embedding，
  按余弦距离聚类，输出「几个不同的人」「每人几镜」「哪些镜是哪张脸」。
"""
import json
import os
import subprocess
import sys

import numpy as np

if sys.stdout:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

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
POOL = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "mv0001-handover", "pool", "SHOT-POOL.json")
OUT = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "mv0001-handover", "pool", "FACE-AUDIT.json")
TMP = r"K:\Fluxgroup\.codely-cli\tmp\faces"
FF = r"C:\Program Files\ffmpeg\bin\ffmpeg.exe"
os.makedirs(TMP, exist_ok=True)

from insightface.app import FaceAnalysis  # noqa: E402

app = FaceAnalysis(name="antelopev2", root=r"D:\ComfyUI\ComfyUI\models\insightface",
                   providers=["CPUExecutionProvider"])
app.prepare(ctx_id=-1, det_size=(640, 640), det_thresh=0.35)

shots = json.load(open(POOL, encoding="utf-8"))["shots"]
rows = []
for s in shots:
    src = os.path.join(ROOT, "subsidiaries", "media", "MV", "mv0001", s["path"])
    fr = os.path.join(TMP, s["id"].replace(os.sep, "_") + ".png")
    for frac in (0.5, 0.35, 0.65):
        subprocess.run([FF, "-y", "-ss", "%.2f" % (s["dur"] * frac), "-i", src,
                        "-frames:v", "1", "-update", "1", fr], capture_output=True)
        if not os.path.exists(fr):
            continue
        import cv2
        img = cv2.imread(fr)
        if img is None:
            continue
        faces = app.get(img)
        if faces:
            f = max(faces, key=lambda x: (x.bbox[2] - x.bbox[0]) * (x.bbox[3] - x.bbox[1]))
            rows.append({"id": s["id"], "emb": f.normed_embedding.tolist(),
                         "bbox_w": float(f.bbox[2] - f.bbox[0])})
            break

# 贪心聚类（余弦距离阈值）
CL_THR = 0.42
clusters = []
for r in rows:
    e = np.array(r["emb"])
    best, bi = -1, -1
    for i, c in enumerate(clusters):
        sim = float(np.dot(e, np.array(c["center"])))
        if sim > best:
            best, bi = sim, i
    if best >= 1 - CL_THR:
        c = clusters[bi]
        c["ids"].append(r["id"])
        c["center"] = ((np.array(c["center"]) * len(c["ids"]) + e) / (len(c["ids"]) + 1)).tolist()
    else:
        clusters.append({"center": e.tolist(), "ids": [r["id"]]})

clusters.sort(key=lambda c: -len(c["ids"]))
res = {"faces_found": len(rows), "clusters": [{"n": len(c["ids"]), "ids": c["ids"]} for c in clusters]}
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("检测到人脸镜头 %d 个 → 聚成 %d 张不同的脸" % (len(rows), len(clusters)))
for i, c in enumerate(clusters):
    print("  脸#%d  %2d 镜：%s" % (i + 1, len(c["ids"]), ", ".join(sorted(c["ids"]))))

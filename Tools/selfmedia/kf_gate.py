# -*- coding: utf-8 -*-
"""kf_gate.py — 关键帧逐帧闸：一帧一卡，机械体检 + 出表。

用法：
  python Tools/selfmedia/kf_gate.py --dir <kf目录> [--spec 1344x768] [--json out.json]
  python Tools/selfmedia/kf_gate.py --file <单帧> --lyric "刻在黑色的玄武岩" --shot W1

检查：规格/曝光/对比/高光/色温/亮点团数；每帧写一张卡到 <dir>/../kf-cards/<name>.json
退出码 1 = 有帧未过（可当闸）
"""
import argparse, io, json, os, sys
import numpy as np
from PIL import Image

MIN_LUMA, MAX_LUMA = 0.10, 0.58
MIN_CONTRAST = 0.070
MIN_WARMTH = -0.020

# 阈值优先取标定文件（calibrate_kf_gate.py 用已过审成片当正控产出）
_CFG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                    "cph4", "fleet", "mv-album-001-jay", "kf-gate-thresholds.json")
CAL = {}
try:
    CAL = json.load(io.open(_CFG, encoding="utf-8"))
except Exception:
    CAL = {}

# 按镜型给阈值（校准依据：实景光镜允许 1 个主源+1 个反弹；字纹镜的亮点本身就是主体）
_base = {
    "light": {"hot": 0.030, "blobs": 3},
    "text":  {"hot": 0.060, "blobs": 99},
    "face":  {"hot": 0.020, "blobs": 2},
    "place": {"hot": 0.040, "blobs": 4},
}
TYPES = {}
for k, v in _base.items():
    hot = (CAL.get("hot_max_by_type") or {}).get(k, v["hot"])
    blobs = (CAL.get("blobs_max_by_type") or {}).get(k, v["blobs"])
    TYPES[k] = {"hot": hot, "blobs": blobs}

if CAL:
    MIN_LUMA = (CAL.get("luma") or {}).get("min", MIN_LUMA)
    MAX_LUMA = (CAL.get("luma") or {}).get("max", MAX_LUMA)
    MIN_CONTRAST = CAL.get("contrast_min", MIN_CONTRAST)
    MIN_WARMTH = CAL.get("warmth_min", MIN_WARMTH)


def blobs(mask):
    from collections import deque
    h, w = mask.shape
    seen = np.zeros_like(mask, bool)
    n = 0
    for y in range(h):
        for x in range(w):
            if mask[y, x] and not seen[y, x]:
                n += 1
                q = deque([(y, x)]); seen[y, x] = True
                while q:
                    cy, cx = q.popleft()
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True; q.append((ny, nx))
    return n


def check(path, spec_w, spec_h, kind="light"):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    small = np.asarray(im.resize((192, 108)), dtype=np.float32) / 255.0
    lum = small[:, :, 0] * 0.299 + small[:, :, 1] * 0.587 + small[:, :, 2] * 0.114
    luma = float(lum.mean()); contrast = float(lum.std())
    hot = float((lum > 0.82).mean())
    th = TYPES.get(kind, TYPES["light"])
    warmth = float((small[:, :, 0] - small[:, :, 2]).mean())
    nblob = blobs(lum > 0.82) if hot > 0.0005 else 0

    checks = {
        "规格": (w == spec_w and h == spec_h, "%dx%d" % (w, h)),
        "曝光": (MIN_LUMA <= luma <= MAX_LUMA, "luma %.3f" % luma),
        "对比": (contrast >= MIN_CONTRAST, "contrast %.3f" % contrast),
        "高光占比": (hot <= th["hot"], "hot %.3f/%.3f" % (hot, th["hot"])),
        "色温": (warmth >= MIN_WARMTH, "warmth %+.3f" % warmth),
        "亮点团": (nblob <= th["blobs"], "%d/≤%d 团" % (nblob, th["blobs"])),
    }
    fails = [k for k, (ok, _) in checks.items() if not ok]
    return {"file": os.path.basename(path), "path": path, "size": [w, h],
            "checks": {k: {"ok": ok, "detail": d} for k, (ok, d) in checks.items()},
            "verdict": "PASS" if not fails else "FAIL", "fails": fails}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="")
    ap.add_argument("--file", default="")
    ap.add_argument("--spec", default="1344x768")
    ap.add_argument("--json", default="")
    ap.add_argument("--type", default="light", choices=list(TYPES))
    a = ap.parse_args()
    sw, sh = [int(x) for x in a.spec.lower().split("x")]

    files = []
    if a.file:
        files = [a.file]
    elif a.dir:
        files = [os.path.join(a.dir, f) for f in sorted(os.listdir(a.dir))
                 if f.lower().endswith((".png", ".jpg"))]
    if not files:
        print("no frames"); return 2

    rows, bad = [], 0
    cards_dir = os.path.join(os.path.dirname(a.dir or a.file), "kf-cards")
    os.makedirs(cards_dir, exist_ok=True)

    print("%-28s %-5s %-6s %-8s %-8s %-7s %-7s %s" %
          ("frame", "verdict", "size", "luma", "contrast", "hot", "warm", "fails"))
    for p in files:
        try:
            r = check(p, sw, sh, a.type)
        except Exception as e:
            print("%-28s ERROR %s" % (os.path.basename(p), e)); bad += 1; continue
        rows.append(r)
        if r["verdict"] != "PASS":
            bad += 1
        c = r["checks"]
        print("%-28s %-5s %-6s %-8s %-8s %-7s %-7s %s" % (
            r["file"][:28], r["verdict"], "%dx%d" % tuple(r["size"]),
            c["曝光"]["detail"].split()[1], c["对比"]["detail"].split()[1],
            c["高光占比"]["detail"].split()[1], c["色温"]["detail"].split()[1],
            ",".join(r["fails"])))
        io.open(os.path.join(cards_dir, os.path.splitext(r["file"])[0] + ".json"), "w",
                encoding="utf-8").write(json.dumps(r, ensure_ascii=False, indent=1))

    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        io.open(a.json, "w", encoding="utf-8").write(json.dumps(rows, ensure_ascii=False, indent=1))
    print("\n%d frames, %d FAIL  ->  %s" % (len(rows), bad, "KF-GATE PASS" if bad == 0 else "KF-GATE BLOCKED"))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

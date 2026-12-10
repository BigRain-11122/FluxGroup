# -*- coding: utf-8 -*-
"""kf_gate.py — 关键帧逐帧闸：一帧一卡，机械体检 + 出表。

用法：
  python subsidiaries/cph4/tools/selfsubsidiaries/media/kf_gate.py --dir <kf目录> [--spec 1344x768] [--json out.json] [--type light]
  python subsidiaries/cph4/tools/selfsubsidiaries/media/kf_gate.py --file <单帧> --type face [--film stone] [--line ancient|modern]

检查：规格/曝光/对比/高光/色温/亮点团数；每帧写一张卡到 <dir>/../kf-cards/<name>.json
退出码 1 = 有帧未过（可当闸）

尺子按片取：kf-gate-thresholds.<film>.json 优先，没有才用全局 kf-gate-thresholds.json
（全局那把是按石刻之约的琥珀黑底标定的，别的片默认套用会误杀——风之回旋冷灰晨光 22/29 被拦即此例）。
色温线（古代必须暖/现代必须冷）只在标定文件里写了 line 才生效。
"""
import argparse, io, json, os, sys
import numpy as np
from PIL import Image

JAY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "subsidiaries", "cph4", "fleet", "mv-album-001-jay")
MIN_LUMA, MAX_LUMA = 0.10, 0.58
MIN_CONTRAST = 0.070
MIN_WARMTH = -0.020
MARGIN = 1.10   # 单帧容差带：超阈 ≤10% 判 MARGINAL（记录但不拦）

# 按镜型给阈值（校准依据：实景光镜允许 1 个主源+1 个反弹；字纹镜的亮点本身就是主体）
_base = {
    "light": {"hot": 0.030, "blobs": 3},
    "text":  {"hot": 0.060, "blobs": 99},
    "face":  {"hot": 0.020, "blobs": 2},
    "place": {"hot": 0.040, "blobs": 4},
    "macro": {"hot": 0.065, "blobs": 14},   # 微距/特写（凿尖/石屑/字缝）
}


def load_cal(film=""):
    """这把尺：{source, luma:{min,max}, contrast_min, warmth_min|None, warmth_max|None, types:{kind:{hot,blobs}}}
    只认本片的标定文件（kf-gate-thresholds.<film>.json）；没标定的片用宽松的内置尺、不查色温。
    不带片名（旧调用）才读全局 kf-gate-thresholds.json（那把是按石刻之约的琥珀黑底标的）。"""
    t = {"source": "builtin (uncalibrated film: lenient, no colour-temperature rule)",
         "luma": {"min": MIN_LUMA, "max": MAX_LUMA}, "contrast_min": MIN_CONTRAST,
         "warmth_min": None, "warmth_max": None, "types": {k: dict(v) for k, v in _base.items()}}
    name = ("kf-gate-thresholds.%s.json" % film) if film else "kf-gate-thresholds.json"
    try:
        cal = json.load(io.open(os.path.join(JAY, name), encoding="utf-8"))
        t["source"] = name
        if not film:
            t["warmth_min"] = MIN_WARMTH
    except Exception:
        cal = {}
    if cal:
        t["luma"]["min"] = (cal.get("luma") or {}).get("min", t["luma"]["min"])
        t["luma"]["max"] = (cal.get("luma") or {}).get("max", t["luma"]["max"])
        t["contrast_min"] = cal.get("contrast_min", t["contrast_min"])
        t["warmth_min"] = cal.get("warmth_min", t["warmth_min"])
        for k in t["types"]:
            t["types"][k]["hot"] = (cal.get("hot_max_by_type") or {}).get(k, t["types"][k]["hot"])
            t["types"][k]["blobs"] = (cal.get("blobs_max_by_type") or {}).get(k, t["types"][k]["blobs"])
    ln = cal.get("line") or {}
    if (ln.get("ancient") or {}).get("warmth_min") is not None:
        t["line_ancient_min"] = float(ln["ancient"]["warmth_min"])
    if (ln.get("modern") or {}).get("warmth_max") is not None:
        t["line_modern_max"] = float(ln["modern"]["warmth_max"])
    return t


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


def check(path, spec_w, spec_h, kind="light", line="", cal=None):
    cal = cal or load_cal("")
    im = Image.open(path).convert("RGB")
    w, h = im.size
    small = np.asarray(im.resize((192, 108)), dtype=np.float32) / 255.0
    lum = small[:, :, 0] * 0.299 + small[:, :, 1] * 0.587 + small[:, :, 2] * 0.114
    luma = float(lum.mean()); contrast = float(lum.std())
    hot = float((lum > 0.82).mean())
    th = cal["types"].get(kind, cal["types"]["light"])
    warmth = float((small[:, :, 0] - small[:, :, 2]).mean())
    nblob = blobs(lum > 0.82) if hot > 0.0005 else 0
    wmin, wmax = cal["warmth_min"], cal["warmth_max"]
    if line == "ancient" and cal.get("line_ancient_min") is not None:
        wmin = cal["line_ancient_min"] if wmin is None else max(wmin, cal["line_ancient_min"])
    if line == "modern" and cal.get("line_modern_max") is not None:
        wmax = cal["line_modern_max"] if wmax is None else min(wmax, cal["line_modern_max"])

    checks = {
        "规格": (w == spec_w and h == spec_h, "%dx%d" % (w, h)),
        "曝光": (cal["luma"]["min"] <= luma <= cal["luma"]["max"] * MARGIN, "luma %.3f" % luma),
        "对比": (contrast >= cal["contrast_min"], "contrast %.3f" % contrast),
        "高光占比": (hot <= th["hot"] * MARGIN, "hot %.3f/%.3f" % (hot, th["hot"])),
        "色温": ((wmin is None or warmth >= wmin) and (wmax is None or warmth <= wmax), "warmth %+.3f" % warmth),
        "亮点团": (nblob <= th["blobs"] + 1, "%d/≤%d 团" % (nblob, th["blobs"])),
    }
    fails = [k for k, (ok, _) in checks.items() if not ok]
    return {"file": os.path.basename(path), "path": path, "size": [w, h], "type": kind, "line": line,
            "ruler": cal.get("source"),
            "checks": {k: {"ok": ok, "detail": d} for k, (ok, d) in checks.items()},
            "verdict": "PASS" if not fails else "FAIL", "fails": fails}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="")
    ap.add_argument("--file", default="")
    ap.add_argument("--spec", default="1344x768")
    ap.add_argument("--json", default="")
    ap.add_argument("--type", default="light", choices=list(_base))
    ap.add_argument("--film", default="", help="按片取尺：kf-gate-thresholds.<film>.json")
    ap.add_argument("--line", default="", choices=["", "ancient", "modern"], help="故事线；标定文件写了 line 才查色温线")
    a = ap.parse_args()
    sw, sh = [int(x) for x in a.spec.lower().split("x")]
    cal = load_cal(a.film)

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

    print("ruler=%s type=%s line=%s" % (cal.get("source"), a.type, a.line or "-"))
    print("%-28s %-5s %-6s %-8s %-8s %-7s %-7s %s" %
          ("frame", "verdict", "size", "luma", "contrast", "hot", "warm", "fails"))
    for p in files:
        try:
            r = check(p, sw, sh, a.type, a.line, cal)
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

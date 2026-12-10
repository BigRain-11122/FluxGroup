# -*- coding: utf-8 -*-
"""delivery_gate.py — the D8 gate from DIRECTOR-RETRO v1: one command, PASS/FAIL per line.

Checks
  1) 素材唯一率 : plan unique paths == shot count
  2) 像素复读   : framemd5 duplicate frames == 0
  3) 呆镜       : per-shot motion_mean >= 0.45 ratio (warn only if > 15%)
  4) 灯光       : per-shot hot_blobs>=3 AND hot_ratio>2% count (warn if > 15%)
  5) 时长       : |duration - target| <= 0.15
  6) 响度       : integrated -14 +/- 1.5 LUFS

Usage: python subsidiaries/cph4/tools/selfsubsidiaries/media/delivery_gate.py --film <mp4> --plan <json> --seg <dir> [--target 234.25]
"""
import argparse, io, json, os, re, subprocess, sys
import numpy as np

W, H = 192, 108


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace", **kw)


def probe(path):
    r = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-show_entries", "stream=width,height", "-of", "json", path])
    try:
        d = json.loads(r.stdout)
        return float(d["format"]["duration"]), d["streams"][0].get("width"), d["streams"][0].get("height")
    except Exception:
        return 0.0, 0, 0


def dup_frames(film):
    r = sh(["ffmpeg", "-v", "error", "-i", film, "-an", "-f", "framemd5", "-"])
    hashes, seen, dup = [], {}, 0
    for line in r.stdout.splitlines():
        if line.startswith("#") or not line.strip():
            continue
        p = line.split(",")
        if len(p) < 6:
            continue
        h = p[-1].strip()
        if h in seen:
            dup += 1
        else:
            seen[h] = 1
        hashes.append(h)
    return dup, len(hashes)


def shot_metrics(segdir):
    rows = []
    if not os.path.isdir(segdir):
        return rows
    for f in sorted(os.listdir(segdir)):
        if not f.endswith(".mp4"):
            continue
        p = os.path.join(segdir, f)
        r = sh(["ffmpeg", "-v", "error", "-i", p, "-vf", "scale=%d:%d,format=gray" % (W, H),
                "-f", "rawvideo", "-"])
        buf = r.stdout.encode("latin-1", "ignore") if isinstance(r.stdout, str) else r.stdout
        n = len(buf) // (W * H)
        if n < 2:
            rows.append({"shot": f[:-4], "motion": 0.0, "blobs": 0, "hot": 1.0})
            continue
        fr = np.frombuffer(buf[:n * W * H], dtype=np.uint8).reshape(n, H, W).astype(np.float32)
        d = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
        lum = fr[0] / 255.0
        hot = float((lum > 0.82).mean())
        # crude blob count on a 48x27 downsample
        small = (lum > 0.82)[::4, ::4]
        seen = np.zeros_like(small, dtype=bool)
        from collections import deque
        blobs = 0
        hs, ws = small.shape
        for y in range(hs):
            for x in range(ws):
                if small[y, x] and not seen[y, x]:
                    blobs += 1
                    q = deque([(y, x)]); seen[y, x] = True
                    while q:
                        cy, cx = q.popleft()
                        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < hs and 0 <= nx < ws and small[ny, nx] and not seen[ny, nx]:
                                seen[ny, nx] = True; q.append((ny, nx))
        rows.append({"shot": f[:-4], "motion": float(d.mean()), "blobs": blobs, "hot": hot})
    return rows


def lufs(film):
    r = sh(["ffmpeg", "-hide_banner", "-i", film, "-af", "ebur128", "-f", "null", "-"])
    m = re.findall(r"I:\s*(-?\d+\.\d+)\s*LUFS", r.stderr)
    return float(m[-1]) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--film", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--seg", required=True)
    ap.add_argument("--target", type=float, default=234.25)
    ap.add_argument("--json", default="")
    a = ap.parse_args()

    res = []
    def add(name, ok, detail):
        res.append({"check": name, "pass": bool(ok), "detail": detail})
        print("%-14s %s  %s" % (name, "PASS" if ok else "FAIL", detail), flush=True)

    plan = json.load(io.open(a.plan, encoding="utf-8"))
    paths = {os.path.normcase(p["path"]) for p in plan if p.get("path")}
    add("素材唯一率", len(paths) == len(plan), "%d 镜 / %d 段素材" % (len(plan), len(paths)))

    dup, total = dup_frames(a.film)
    add("像素复读", dup == 0, "重复帧 %d / %d" % (dup, total))

    dur, w, h = probe(a.film)
    add("时长", abs(dur - a.target) <= 0.15, "%.2fs (target %.2f)" % (dur, a.target))
    add("分辨率", (w, h) == (1344, 768), "%dx%d" % (w, h))

    lu = lufs(a.film)
    add("响度", lu is not None and abs(lu + 14) <= 1.5, "%.1f LUFS" % (lu if lu else 0))

    rows = shot_metrics(a.seg)
    if rows:
        dead = [r for r in rows if r["motion"] < 0.45]
        multi = [r for r in rows if r["blobs"] >= 3 and r["hot"] > 0.02]
        add("呆镜率", len(dead) <= len(rows) * 0.15,
            "%d/%d (%.0f%%) %s" % (len(dead), len(rows), 100 * len(dead) / len(rows),
                                   ",".join(r["shot"] for r in dead[:6])))
        add("多点光率", len(multi) <= len(rows) * 0.15,
            "%d/%d (%.0f%%) %s" % (len(multi), len(rows), 100 * len(multi) / len(rows),
                                   ",".join(r["shot"] for r in multi[:6])))

    verdict = "PASS" if all(r["pass"] for r in res) else "FAIL"
    print("\n== VERDICT:", verdict, "==")
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        io.open(a.json, "w", encoding="utf-8").write(json.dumps({"verdict": verdict, "checks": res},
                                                                 ensure_ascii=False, indent=1))
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

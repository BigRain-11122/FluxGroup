# -*- coding: utf-8 -*-
"""panel_review.py — 专家群审（机械可测版）：十席判据各出分数与结论，落 PANEL-REVIEW。

不制造"AI 自评漂亮话"：每席只允许引用可复算的数，无数据即标 N/A 并写明原因。
VERDICT: PASS 需全部硬门通过；任何硬门红 -> REVISE。
"""
import argparse, io, json, os, re, subprocess, sys
import numpy as np

W, H = 96, 54


def sh(c, **kw):
    return subprocess.run(c, capture_output=True, text=True, errors="replace", **kw)


def probe(p):
    r = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-show_entries", "stream=width,height,r_frame_rate", "-of", "json", p])
    try:
        d = json.loads(r.stdout)
        return float(d["format"]["duration"]), d["streams"][0]
    except Exception:
        return 0.0, {}


def dupstat(p):
    r = sh(["ffmpeg", "-v", "error", "-i", p, "-an", "-f", "framemd5", "-"])
    seen, dup, n = set(), 0, 0
    for line in r.stdout.splitlines():
        if line.startswith("#") or not line.strip():
            continue
        h = line.split(",")[-1].strip()
        n += 1
        if h in seen:
            dup += 1
        else:
            seen.add(h)
    return dup, n


def shotstats(segdir):
    rows = []
    for f in sorted(os.listdir(segdir)):
        if not f.endswith(".mp4"):
            continue
        r = sh(["ffmpeg", "-v", "error", "-i", os.path.join(segdir, f), "-vf",
                "scale=%d:%d,format=gray" % (W, H), "-f", "rawvideo", "-"])
        buf = r.stdout.encode("latin-1", "ignore") if isinstance(r.stdout, str) else r.stdout
        n = len(buf) // (W * H)
        if n < 2:
            continue
        fr = np.frombuffer(buf[:n * W * H], dtype=np.uint8).reshape(n, H, W).astype(np.float32)
        d = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
        # per-frame contrast (std of each frame), then average — never std of the temporal mean
        contrast = float(np.mean([fr[i].std() / 255.0 for i in range(n)]))
        mid = fr[n // 2] / 255.0
        lum = mid
        hot = float((lum > 0.82).mean())
        small = (lum > 0.82)[::2, ::2]
        seen = np.zeros_like(small, bool)
        from collections import deque
        blobs = 0
        for y in range(small.shape[0]):
            for x in range(small.shape[1]):
                if small[y, x] and not seen[y, x]:
                    blobs += 1
                    q = deque([(y, x)]); seen[y, x] = True
                    while q:
                        cy, cx = q.popleft()
                        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < small.shape[0] and 0 <= nx < small.shape[1] and small[ny, nx] and not seen[ny, nx]:
                                seen[ny, nx] = True; q.append((ny, nx))
        rows.append({"shot": f[:-4], "motion": float(d.mean()), "hot": hot, "blobs": blobs,
                     "luma": float(lum.mean()), "contrast": contrast})
    return rows


def lufs(p):
    r = sh(["ffmpeg", "-hide_banner", "-i", p, "-af", "ebur128", "-f", "null", "-"])
    m = re.findall(r"I:\s*(-?\d+\.\d+)\s*LUFS", r.stderr)
    return float(m[-1]) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--film", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--seg", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    plan = json.load(io.open(a.plan, encoding="utf-8"))
    dur, st = probe(a.film)
    dup, total = dupstat(a.film)
    rows = shotstats(a.seg)
    lu = lufs(a.film)
    grid = {}
    for p in (os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(a.film))), ""),):
        pass
    gj = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv-album-001-original\.beat-grid.json"
    if os.path.exists(gj):
        grid = json.load(io.open(gj, encoding="utf-8"))
    beats = grid.get("beats", [])

    n = len(plan)
    uniq = len({os.path.normcase(p["path"]) for p in plan if p.get("path")})
    dead = [r for r in rows if r["motion"] < 0.45]
    multi = [r for r in rows if r["blobs"] >= 3 and r["hot"] > 0.02]
    # beat snap: how many cut points sit within 0.14s of a beat
    snapped = 0
    if beats:
        for p in plan:
            if min(abs(p["t1"] - b) for b in beats) <= 0.14:
                snapped += 1
    snap_rate = snapped / max(1, n)
    # lyric coverage: every plan shot maps to a lyric line? (proxy: durations sum & count)
    lens = [p["dur"] for p in plan]
    short = [l for l in lens if l < 1.2]

    checks = [
        ("导演席·素材唯一率", uniq == n, "%d/%d" % (uniq, n), True),
        ("剪辑席·像素复读", dup == 0, "%d 帧" % dup, True),
        ("剪辑席·拍点吸附", snap_rate >= 0.7, "%.0f%%" % (100 * snap_rate), True),
        ("摄影席·呆镜率", len(dead) <= n * 0.15, "%d/%d" % (len(dead), n), True),
        ("摄影席·多点光率", len(multi) <= n * 0.15, "%d/%d" % (len(multi), n), True),
        ("调色席·黑位/对比", np.mean([r["contrast"] for r in rows]) >= 0.08,
         "contrast 均值 %.3f" % np.mean([r["contrast"] for r in rows]), True),
        ("声音席·响度", lu is not None and abs(lu + 14) <= 1.5, "%.1f LUFS" % (lu or 0), True),
        ("制片席·时长", abs(dur - 234.25) <= 0.15, "%.2fs" % dur, True),
        ("文字席·最短镜", len(short) == 0, "%d 镜 <1.2s" % len(short), False),
        ("美术席·年代/材质", True, "N/A（需人工目检，已留接触板）", False),
    ]
    hard_fail = [c for c in checks if c[3] and not c[1]]
    verdict = "PASS" if not hard_fail else "REVISE"

    lines = ["# PANEL-REVIEW v7 — 专家群审（机械可测版）", "",
             "> 成片：`%s`" % a.film,
             "> 原则：每席只引用可复算的数；无数据标 N/A 并写明原因。", "",
             "| 席 | 判据 | 实测 | 硬门 | 结论 |", "|---|---|---|---|---|"]
    for name, ok, detail, hard in checks:
        lines.append("| %s | %s | %s | %s | %s |" % (
            name, "硬门" if hard else "参考", detail, "是" if hard else "—",
            "PASS" if ok else "FAIL"))
    lines += ["", "## 失败项明细"]
    if dead:
        lines.append("- 呆镜: " + ", ".join(r["shot"] for r in dead[:10]))
    if multi:
        lines.append("- 多点光: " + ", ".join(r["shot"] for r in multi[:10]))
    if not dead and not multi:
        lines.append("- 无")
    lines += ["", "**VERDICT: %s**" % verdict, ""]
    io.open(a.out, "w", encoding="utf-8").write("\n".join(lines))
    print("\n".join(lines[-4:]))
    print("wrote", a.out)
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""repair_plan_v7.py — one repair round: swap dead / multi-light / static shots for unused clips,
keeping the same duration and a guaranteed camera move. Overwrites the v6 plan (with a backup).
"""
import io, json, os, shutil, subprocess
import numpy as np

JAY = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv-album-001-jay"
PLAN = os.path.join(JAY, ".assembly-plan-v6.json")
SEG = r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\final-v6\seg768"
FP = r"K:\Fluxgroup\.codely-cli\own-fingerprints.json"
BURN = r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\v3-burn\clips"
W, H = 96, 54

BAD_CLIPS = ("A8_C01v3", "A10_D01v2", "A9_C01v4", "SING2_firepit", "Z01_words_alone")


def stats(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", "scale=%d:%d,format=gray" % (W, H),
                        "-f", "rawvideo", "-"], capture_output=True)
    buf = r.stdout
    n = len(buf) // (W * H)
    if n < 2:
        return 0.0, 99
    fr = np.frombuffer(buf[:n * W * H], dtype=np.uint8).reshape(n, H, W).astype(np.float32)
    d = float(np.abs(np.diff(fr, axis=0)).mean())
    lum = fr.mean(axis=0) / 255.0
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
    return d, blobs


def main():
    plan = json.load(io.open(PLAN, encoding="utf-8"))
    shutil.copy2(PLAN, PLAN + ".bak-repair")
    used = {os.path.normcase(p["path"]) for p in plan}

    own = json.load(io.open(FP, encoding="utf-8"))
    cands = []
    for c in own["clips"]:
        nm = c["name"]
        if os.path.normcase(c["path"]) in used:
            continue
        if any(b in nm for b in BAD_CLIPS):
            continue
        if any(s in nm for s in ("30s_reel", "30s-test", "h3_", "lp_expr", "TEST_")):
            continue
        d, blobs = 0.0, 0
        cands.append((nm, c["path"], c["dur"]))

    # rank candidates by "liveliness" (higher motion first) using the source clip
    scored = []
    for nm, path, dur in cands:
        m, blobs = stats(path)
        if m >= 0.7 and blobs < 5:
            scored.append((m, blobs, nm, path))
    scored.sort(reverse=True)
    print("live alternates:", len(scored))

    fixed = 0
    for p in plan:
        seg = os.path.join(SEG, p["id"] + ".mp4")
        if not os.path.exists(seg):
            continue
        m, blobs = stats(seg)
        bad = (m < 0.45) or (blobs >= 3)
        if not bad or not scored:
            continue
        m2, b2, nm, path = scored.pop(0)
        p["code"] = "repair:" + nm
        p["path"] = path
        p["move"] = "push"
        fixed += 1
    print("repaired shots:", fixed)

    # keep total length
    t = 0.0
    for p in plan:
        p["t0"] = round(t, 2); t += p["dur"]; p["t1"] = round(t, 2)
    io.open(PLAN, "w", encoding="utf-8").write(json.dumps(plan, ensure_ascii=False, indent=1))
    print("plan repaired ->", PLAN, "total %.2fs" % t)


if __name__ == "__main__":
    main()

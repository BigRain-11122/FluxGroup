# -*- coding: utf-8 -*-
"""cpu_pool.py — MV 产线的 CPU 并行工池（把 32 核用满，且只做本地活）。

任务类型（全部本地、无需 GPU）：
  proxy        540p 代理档（给审片/剪辑快速预览）
  motion_qc    镜内运动量（呆镜/冻帧判据）
  ssim_qc      尾帧命中（生成末帧 vs 目标尾帧）
  framemd5     逐帧哈希（复读查重）
  sheet        接触表（每 12 镜一张抽帧板）
  loudness     响度扫描

用法：
  python subsidiaries/cph4/tools/selfsubsidiaries/media/cpu_pool.py enqueue --auto     # 扫描新产物，自动补单
  python subsidiaries/cph4/tools/selfsubsidiaries/media/cpu_pool.py run --workers 20   # 排干队列（并行）
  python subsidiaries/cph4/tools/selfsubsidiaries/media/cpu_pool.py status
"""
import argparse, io, json, os, queue, subprocess, sys, threading, time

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
JAY = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "mv-album-001-jay")
LOOP = os.path.join(ROOT, "subsidiaries", "media", "mv-album-001-jay")
CLIPS = os.path.join(LOOP, "clips-loop")
KF = os.path.join(LOOP, "kf-loop")
QCOUT = os.path.join(JAY, "cpu-qc")
QUEUE = os.path.join(JAY, "cpu-queue.jsonl")
LOG = os.path.join(JAY, "cpu-pool.log")
for d in (QCOUT,):
    os.makedirs(d, exist_ok=True)


def log(m):
    line = time.strftime("[%H:%M:%S] ") + m
    print(line, flush=True)
    with io.open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_q():
    return [json.loads(x) for x in io.open(QUEUE, encoding="utf-8")] if os.path.exists(QUEUE) else []


def save_q(rows):
    io.open(QUEUE, "w", encoding="utf-8").write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


# ---------- 任务实现 ----------
def job_proxy(j):
    src = j["path"]; dst = os.path.join(QCOUT, os.path.basename(src).replace(".mp4", "_540p.mp4"))
    if os.path.exists(dst) and os.path.getsize(dst) > 20000:
        return "skip"
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-threads", "2", "-i", src,
                        "-vf", "scale=960:-2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                        "-an", dst], capture_output=True)
    return "ok" if os.path.exists(dst) else "fail"


def job_motion(j):
    import numpy as np
    src = j["path"]
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", "scale=96:54,format=gray",
                        "-f", "rawvideo", "-"], capture_output=True)
    b = r.stdout; n = len(b) // (96 * 54)
    if n < 2:
        return "fail"
    fr = np.frombuffer(b[:n * 96 * 54], dtype=np.uint8).reshape(n, 54, 96).astype(np.float32)
    d = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    out = {"clip": os.path.basename(src), "frames": int(n), "motion_mean": round(float(d.mean()), 3),
           "still_ratio": round(float((d < 0.35).mean()), 3),
           "verdict": "DEAD" if d.mean() < 0.45 else "OK"}
    io.open(os.path.join(QCOUT, os.path.basename(src) + ".motion.json"), "w", encoding="utf-8").write(
        json.dumps(out, ensure_ascii=False, indent=1))
    return "ok"


def job_ssim(j):
    tgt = j["target"]; clip = j["path"]
    if not os.path.exists(tgt):
        return "skip"
    r = subprocess.run([sys.executable, "-u", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "tailframe_hit.py"),
                        "--clip", clip, "--target", tgt, "--min", "0.70"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    io.open(os.path.join(QCOUT, os.path.basename(clip) + ".ssim.txt"), "w", encoding="utf-8").write(r.stdout or "")
    return "ok"


def job_framemd5(j):
    src = j["path"]
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-an", "-f", "framemd5", "-"],
                       capture_output=True, text=True, errors="replace")
    seen, dup, n = set(), 0, 0
    for line in r.stdout.splitlines():
        if line.startswith("#") or not line.strip():
            continue
        h = line.split(",")[-1].strip(); n += 1
        if h in seen:
            dup += 1
        else:
            seen.add(h)
    out = {"clip": os.path.basename(src), "frames": n, "dup": dup}
    io.open(os.path.join(QCOUT, os.path.basename(src) + ".dup.json"), "w", encoding="utf-8").write(
        json.dumps(out, ensure_ascii=False, indent=1))
    return "ok"


def job_loudness(j):
    src = j["path"]
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace")
    import re
    m = re.findall(r"I:\s*(-?\d+\.\d+)\s*LUFS", r.stderr)
    out = {"clip": os.path.basename(src), "lufs": float(m[-1]) if m else None}
    io.open(os.path.join(QCOUT, os.path.basename(src) + ".loud.json"), "w", encoding="utf-8").write(
        json.dumps(out, ensure_ascii=False, indent=1))
    return "ok"


def job_sheet(j):
    """把一组帧拼一张板（每 12 帧），供人眼快速过。"""
    from PIL import Image, ImageDraw, ImageFont
    files = j["frames"][:12]
    if not files:
        return "skip"
    COLS, ROWS, CW, CH = 4, 3, 340, 220
    sheet = Image.new("RGB", (COLS * CW, ROWS * CH), (12, 12, 14))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 14)
    except Exception:
        font = ImageFont.load_default()
    for i, p in enumerate(files):
        tmp = os.path.join(QCOUT, "_t%d.jpg" % i)
        subprocess.run(["ffmpeg", "-v", "error", "-ss", "0.4", "-i", p, "-frames:v", "1",
                        "-vf", "scale=340:-2", "-y", tmp], capture_output=True)
        x, y = (i % COLS) * CW, (i // COLS) * CH
        try:
            im = Image.open(tmp).convert("RGB"); im.thumbnail((CW - 8, CH - 26)); sheet.paste(im, (x + 4, y + 22))
        except Exception:
            pass
        d.text((x + 4, y + 3), os.path.basename(p)[:30], fill=(240, 225, 110), font=font)
        try: os.remove(tmp)
        except Exception: pass
    out = os.path.join(QCOUT, "SHEET-%s.jpg" % j["id"])
    sheet.save(out, quality=88)
    return "ok"


def job_preview(j):
    """把 clips-loop 里已完成的片段按 qc 顺序拼成 1080p 预览（每次重编，CPU 重活）。"""
    import glob
    clips = sorted(glob.glob(os.path.join(CLIPS, "*_768.mp4")))
    if not clips:
        return "skip"
    lst = os.path.join(QCOUT, "_preview_list.txt")
    io.open(lst, "w", encoding="utf-8").write("".join("file '%s'\n" % c.replace("\\", "/") for c in clips))
    out = os.path.join(QCOUT, "PREVIEW-loop.mp4")
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-threads", "6", "-f", "concat", "-safe", "0",
                        "-i", lst, "-vf", "scale=1920:-2", "-c:v", "libx264", "-preset", "medium", "-crf", "22",
                        "-an", out], capture_output=True)
    return "ok" if os.path.exists(out) else "fail"


def job_preview4k(j):
    """把已完成片段重拼 4K 预览（重活：3840x2160 编码，几分钟/次，供大屏审片）。"""
    import glob
    clips = sorted(glob.glob(os.path.join(CLIPS, "*_768.mp4")))
    if not clips:
        return "skip"
    lst = os.path.join(QCOUT, "_p4k_list.txt")
    io.open(lst, "w", encoding="utf-8").write("".join("file '%s'\n" % c.replace("\\", "/") for c in clips))
    out = os.path.join(QCOUT, "PREVIEW-loop-2160p.mp4")
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-threads", "8", "-f", "concat", "-safe", "0",
                        "-i", lst, "-vf", "scale=3840:2160:flags=lanczos,unsharp=5:5:0.5:5:5:0.0",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-an", out], capture_output=True)
    return "ok" if os.path.exists(out) else "fail"


def job_interp60(j):
    """逐镜 24->60fps 补帧（CPU 重活，产物可直接用于 60fps 版）。"""
    src=j["path"]; dst=os.path.join(QCOUT, os.path.basename(src).replace(".mp4","_60p.mp4"))
    if os.path.exists(dst) and os.path.getsize(dst)>20000: return "skip"
    r=subprocess.run(["ffmpeg","-y","-v","error","-threads","3","-i",src,
                      "-vf","minterpolate=fps=60:mi_mode=blend","-an",
                      "-c:v","libx264","-preset","veryfast","-crf","22",dst],capture_output=True)
    return "ok" if os.path.exists(dst) else "fail"


JOBS = {"proxy": job_proxy, "motion_qc": job_motion, "ssim_qc": job_ssim,
        "framemd5": job_framemd5, "loudness": job_loudness, "sheet": job_sheet, "preview": job_preview, "preview4k": job_preview4k, "interp60": job_interp60}


def enqueue_auto():
    rows = load_q(); have = {r["id"] for r in rows}
    added = 0
    clips = [os.path.join(CLIPS, f) for f in sorted(os.listdir(CLIPS)) if f.endswith(".mp4")] if os.path.isdir(CLIPS) else []
    for p in clips:
        base = os.path.basename(p)
        stem = os.path.splitext(base)[0]
        plan = [("motion_qc", {"id": "motion:" + stem, "path": p}),
                ("framemd5", {"id": "dup:" + stem, "path": p}),
                ("proxy", {"id": "proxy:" + stem, "path": p}),
                ("loudness", {"id": "loud:" + stem, "path": p})]
        if stem.endswith("_768"):
            shot = stem[:-4]
            tgt = os.path.join(KF, shot + "_B.png")
            if os.path.exists(tgt):
                plan.append(("ssim_qc", {"id": "ssim:" + stem, "path": p, "target": tgt}))
        for typ, args in plan:
            if args["id"] in have:
                continue
            rows.append(dict(args, type=typ, state="OPEN", tries=0)); added += 1
    # 每 12 个镜出一张接触板
    if len(clips) >= 12:
        jid = "sheet:%d" % (len(clips) // 12)
        if jid not in have:
            rows.append({"id": jid, "type": "sheet", "frames": clips[-12:], "state": "OPEN", "tries": 0}); added += 1
    save_q(rows)
    log("enqueue auto: +%d (queue=%d, clips=%d)" % (added, len(rows), len(clips)))
    return added


LIB_DIRS = [
    r"K:\\Fluxgroup\\FluxGroup\\subsidiaries\media\\mv-album-001-jay\\v3-burn\\clips",
    r"K:\\Fluxgroup\\FluxGroup\\subsidiaries\media\\mv-album-001-jay\\clips-local-768",
    r"K:\\Fluxgroup\\FluxGroup\\subsidiaries\media\\mv-album-001-jay\\clips-packA-768",
    r"K:\\Fluxgroup\\FluxGroup\\subsidiaries\media\\mv-album-001-jay\\clips-packB-768",
    r"K:\\Fluxgroup\\FluxGroup\\subsidiaries\cph4\\fleet\\mv0001-handover\\outbound\\krea2\\kf-demo-20261012\\bmc\\i2v",
]


def enqueue_library():
    """把整个素材库排进 CPU 池：运动量 + 复读 + 代理档（大负荷，用满核）。"""
    rows = load_q(); have = {r["id"] for r in rows}
    added = 0; total = 0
    for d in LIB_DIRS:
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if not f.lower().endswith(".mp4"):
                continue
            total += 1
            p = os.path.join(d, f); stem = os.path.splitext(f)[0]
            for typ, jid in (("motion_qc", "motion:" + stem), ("framemd5", "dup:" + stem), ("proxy", "proxy:" + stem)):
                if jid in have:
                    continue
                rows.append({"id": jid, "type": typ, "path": p, "state": "OPEN", "tries": 0}); added += 1
    save_q(rows)
    log("enqueue library: +%d (lib clips=%d, queue=%d)" % (added, total, len(rows)))
    return added


def run(workers):
    rows = load_q()
    todo = [r for r in rows if r.get("state") == "OPEN" and r["type"] in JOBS]
    if not todo:
        log("nothing to run"); return
    q = queue.Queue()
    for r in todo:
        q.put(r)
    done = {"ok": 0, "fail": 0, "skip": 0}
    lock = threading.Lock()

    def worker():
        while True:
            try:
                j = q.get_nowait()
            except queue.Empty:
                return
            t0 = time.time()
            try:
                st = JOBS[j["type"]](j)
            except Exception as e:
                st = "fail"; log("ERR %s %s: %r" % (j["type"], j["id"], e))
            with lock:
                done[st] = done.get(st, 0) + 1
                j["state"] = "DONE" if st in ("ok", "skip") else "FAIL"
                if st == "fail":
                    j["tries"] = j.get("tries", 0) + 1
                    if j["tries"] < 3:
                        j["state"] = "OPEN"
                j["secs"] = round(time.time() - t0, 1)
            q.task_done()

    ths = [threading.Thread(target=worker, daemon=True) for _ in range(max(1, workers))]
    t0 = time.time()
    for t in ths: t.start()
    for t in ths: t.join()
    save_q(rows)
    log("run done in %.0fs: %s (jobs=%d, workers=%d)" % (time.time() - t0, done, len(todo), workers))


def status():
    rows = load_q()
    c = {}
    for r in rows:
        c[(r["type"], r["state"])] = c.get((r["type"], r["state"]), 0) + 1
    print("cpu-queue: %d jobs" % len(rows))
    for k in sorted(c):
        print("  %-12s %-6s %d" % (k[0], k[1], c[k]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["enqueue", "library", "run", "status"])
    ap.add_argument("--auto", action="store_true")
    ap.add_argument("--workers", type=int, default=20)
    a = ap.parse_args()
    if a.cmd == "enqueue":
        enqueue_auto()
    elif a.cmd == "library":
        enqueue_library()
    elif a.cmd == "run":
        run(a.workers)
    else:
        status()


if __name__ == "__main__":
    main()

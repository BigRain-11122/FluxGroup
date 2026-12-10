# -*- coding: utf-8 -*-
"""stone_delivery_gate.py — 《石刻之约》成片交付闸（参数化、可机读）。

判据（40-GATES §五）：
  - 时长 234.25 ± 0.1s（30s 版 30.000s，用 --expect 覆盖）
  - 帧率 24fps（工作版）/ 60fps（母版），用 --fps 指定，0=不检
  - 音轨必须存在
  - framemd5 相邻同哈希帧对 = 0（像素级复读）
  - freezedetect(n=0.001:d=0.3) = 0 段

用法：
  python subsidiaries/cph4/tools/stone_delivery_gate.py --video <mp4> --json <out.json>
         [--expect 234.25] [--tol 0.1] [--fps 24]
退出码：0 PASS；1 FAIL（JSON 里写 reason）
"""
import argparse
import json
import os
import re
import subprocess
import sys

if sys.stdout:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

FF = r"C:\Program Files\ffmpeg\bin\ffmpeg.exe"
FP = r"C:\Program Files\ffmpeg\bin\ffprobe.exe"


def probe(path):
    out = subprocess.run(
        [FP, "-v", "error", "-show_entries",
         "format=duration:stream=codec_type,width,height,r_frame_rate",
         "-of", "json", path],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    d = json.loads(out.stdout or "{}")
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
    fps = v.get("r_frame_rate", "0/1")
    try:
        num, den = fps.split("/")
        fps_val = float(num) / float(den) if float(den) else 0.0
    except Exception:
        fps_val = 0.0
    return {
        "duration": float(d.get("format", {}).get("duration", 0) or 0),
        "width": v.get("width"), "height": v.get("height"),
        "fps": round(fps_val, 3), "audio": a is not None,
    }


def frame_hashes(path):
    """逐帧 MD5（只取视频），返回列表。"""
    p = subprocess.run(
        [FF, "-v", "error", "-i", path, "-an", "-f", "framemd5", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    hashes = []
    for line in p.stdout.splitlines():
        if line.startswith("#") or not line.strip():
            continue
        parts = line.split(",")
        if len(parts) >= 6:
            hashes.append(parts[-1].strip())
    return hashes


def repeat_pairs(hashes):
    n = 0
    for i in range(1, len(hashes)):
        if hashes[i] == hashes[i - 1]:
            n += 1
    return n


def freeze_segments(path):
    p = subprocess.run(
        [FF, "-hide_banner", "-i", path,
         "-vf", "freezedetect=n=0.001:d=0.3", "-an", "-f", "null", "NUL"],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    starts = []
    for line in (p.stderr or "").splitlines():
        m = re.search(r"freeze_start:\s*([\d.]+)", line)
        if m:
            starts.append(float(m.group(1)))
    return starts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--json", default="")
    ap.add_argument("--expect", type=float, default=234.25)
    ap.add_argument("--tol", type=float, default=0.1)
    ap.add_argument("--fps", type=float, default=24.0, help="0=不检帧率")
    ap.add_argument("--allow-tail-freeze", type=float, default=2.0,
                    help="片尾 N 秒内的刻意定格不计缺陷（0=关闭白名单）")
    args = ap.parse_args()

    meta = probe(args.video)
    hashes = frame_hashes(args.video)
    dup = repeat_pairs(hashes)
    starts = freeze_segments(args.video)

    tail = [s for s in starts if args.allow_tail_freeze > 0
            and s >= meta["duration"] - args.allow_tail_freeze]
    fz = [s for s in starts if s not in tail]

    reasons = []
    if abs(meta["duration"] - args.expect) > args.tol:
        reasons.append("DURATION %.3f != %.2f±%.2f" % (meta["duration"], args.expect, args.tol))
    if args.fps and abs(meta["fps"] - args.fps) > 0.05:
        reasons.append("FPS %.3f != %.2f" % (meta["fps"], args.fps))
    if not meta["audio"]:
        reasons.append("NO_AUDIO")
    if dup > 0:
        reasons.append("REPEAT_FRAME_PAIRS %d" % dup)
    if fz:
        reasons.append("FREEZE_SEGMENTS %d at %s" % (len(fz), [round(x, 2) for x in fz]))
    if not hashes:
        reasons.append("NO_VIDEO_FRAMES")

    verdict = "PASS" if not reasons else "FAIL"
    res = {
        "video": args.video,
        "verdict": verdict,
        "reasons": reasons,
        "meta": meta,
        "frames": len(hashes),
        "repeat_pairs": dup,
        "freeze_segments": len(fz),
        "tail_freeze_ignored": [round(x, 3) for x in tail],
        "gates": {"duration": args.expect, "tol": args.tol, "fps": args.fps,
                  "allow_tail_freeze": args.allow_tail_freeze},
    }
    if args.json:
        os.makedirs(os.path.dirname(os.path.abspath(args.json)), exist_ok=True)
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False))
    sys.exit(0 if verdict == "PASS" else 1)


if __name__ == "__main__":
    main()

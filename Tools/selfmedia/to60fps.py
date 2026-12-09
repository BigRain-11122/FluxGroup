# -*- coding: utf-8 -*-
"""to60fps.py — 60fps master with a speed guard.

Tries motion-compensated interpolation (minterpolate mci) on a 6s sample at the target resolution;
if throughput is too low it falls back to blend interpolation (cheaper, slightly soft) and records
which path was used next to the output.
"""
import argparse, io, os, subprocess, sys, time

def fps_of(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=r_frame_rate,width,height", "-of", "json", path],
                       capture_output=True, text=True)
    import json as J
    try:
        s = J.loads(r.stdout)["streams"][0]
        return s.get("width"), s.get("height"), s.get("r_frame_rate")
    except Exception:
        return None, None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--min-fps-progress", type=float, default=1.2)
    a = ap.parse_args()

    w, h, fr = fps_of(a.video)
    print("in: %sx%s %s" % (w, h, fr), flush=True)

    # sample 6s with mci to measure
    t0 = time.time()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "60", "-t", "6", "-i", a.video, "-an",
                    "-vf", "minterpolate=fps=60:mi_mode=mci:mc_mode=obmc:me_mode=bidir:vsbmc=1",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-f", "null", "-"],
                   capture_output=True)
    per_s = (time.time() - t0) / 6.0
    print("mci sample: %.2fs of CPU per 1s of video (=> %.1f min total)" % (per_s, per_s * 234 / 60), flush=True)

    if per_s > 2.2:
        mode = "blend"
        vf = "minterpolate=fps=60:mi_mode=blend"
    else:
        mode = "mci"
        vf = "minterpolate=fps=60:mi_mode=mci:mc_mode=obmc:me_mode=bidir:vsbmc=1"
    print("mode:", mode, flush=True)

    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.video,
                    "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                    "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", a.out],
                   capture_output=True)
    io.open(a.out + ".mode", "w", encoding="utf-8").write(mode)
    print("done:", a.out, os.path.getsize(a.out) if os.path.exists(a.out) else 0, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

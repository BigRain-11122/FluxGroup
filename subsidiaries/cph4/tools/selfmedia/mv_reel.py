# -*- coding: utf-8 -*-
"""mv_reel.py - 出"已完成镜头"粗剪（按分镜顺序取每镜前 dur 秒，720p，可选配歌）。

  python subsidiaries/cph4/tools/selfsubsidiaries/media/mv_reel.py --film stone --out subsidiaries/media/mv-album-001-jay/reels/DONE-reel.mp4
      [--audio <wav|mp3>] [--from 0] [--sheet subsidiaries/media/.../DONE-sheet.jpg]
只取队列里 state=DONE 且片段在盘的镜头；顺序=分镜顺序（EDL）。
"""
import argparse
import io
import json
import os
import subprocess
import sys
import tempfile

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
MED = os.path.join(ROOT, "subsidiaries", "media", "mv-album-001-jay")
JAY = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "mv-album-001-jay")
CLIPS = os.path.join(MED, "clips-loop")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--film", default="stone")
    ap.add_argument("--out", required=True)
    ap.add_argument("--audio", default="")
    ap.add_argument("--audio-from", type=float, default=0.0)
    ap.add_argument("--sheet", default="")
    ap.add_argument("--w", type=int, default=1280)
    ap.add_argument("--h", type=int, default=720)
    a = ap.parse_args()

    sl = json.load(io.open(os.path.join(JAY, "SHOTLIST-%s-v4.json" % a.film), encoding="utf-8"))
    rows = {}
    for line in io.open(os.path.join(JAY, "shotqueue.jsonl"), encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            rows[r["id"]] = r
    picked = []
    for s in sl["shots"]:
        rid = "%s-%s" % (a.film, s["id"])
        r = rows.get(rid) or {}
        p = os.path.join(CLIPS, "%s_768.mp4" % rid)
        if r.get("state") == "DONE" and os.path.exists(p):
            picked.append((s["id"], float(s["dur"]), p, s.get("lyric", "")))
    if not picked:
        print("nothing DONE yet"); return 1

    tmp = tempfile.mkdtemp(prefix="mvreel-")
    segs = []
    for i, (sid, dur, p, _) in enumerate(picked):
        out = os.path.join(tmp, "%02d.mp4" % i)
        vf = ("scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2,fps=24,format=yuv420p"
              % (a.w, a.h, a.w, a.h))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "0", "-t", "%.3f" % dur, "-i", p,
                        "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-an", out], check=True)
        segs.append(out)
    lst = os.path.join(tmp, "list.txt")
    io.open(lst, "w", encoding="utf-8").write("".join("file '%s'\n" % s.replace("\\", "/") for s in segs))
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst]
    if a.audio:
        cmd += ["-ss", "%.3f" % a.audio_from, "-i", a.audio]
    cmd += ["-c:v", "copy"]
    if a.audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += [a.out]
    subprocess.run(cmd, check=True)
    total = sum(x[1] for x in picked)
    print("reel %s  %d shots  %.1fs" % (a.out, len(picked), total))

    if a.sheet:
        from PIL import Image, ImageDraw, ImageFont
        cols, TW, TH, PAD, LAB = 6, 320, 183, 6, 20
        rowsn = (len(picked) + cols - 1) // cols
        sh = Image.new("RGB", (PAD + cols * (TW + PAD), PAD + rowsn * (TH + LAB + PAD)), (14, 12, 10))
        d = ImageDraw.Draw(sh)
        f = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 14)
        for k, (sid, dur, p, lyric) in enumerate(picked):
            t = os.path.join(tmp, "th%02d.png" % k)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "%.2f" % (dur * 0.35), "-i", p, "-frames:v", "1",
                            "-vf", "scale=%d:%d" % (TW, TH), t], check=True)
            x = PAD + (k % cols) * (TW + PAD)
            y = PAD + (k // cols) * (TH + LAB + PAD)
            sh.paste(Image.open(t).convert("RGB"), (x, y))
            d.text((x + 2, y + TH + 2), "%s %.1fs" % (sid, dur), font=f, fill=(230, 210, 170))
        os.makedirs(os.path.dirname(a.sheet), exist_ok=True)
        sh.save(a.sheet, quality=88)
        print("sheet", a.sheet)
    return 0


if __name__ == "__main__":
    sys.exit(main())

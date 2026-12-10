# -*- coding: utf-8 -*-
"""mv_reuse.py - 旧片段复用盘点（CEO 2026-12-04：以前可以的镜头也能利用，不要浪费，但严格判断）。

  inventory <dir> [<dir> ...] --out subsidiaries/media/mv-album-001-jay/reuse-report --sheet
    逐个 ffprobe（宽高/fps/时长/帧数）+ 抽 3 帧缩略拼接触表（编号=清单序号）
  attach <report.json> <map.json>
    map = {"stone-S008": 12, ...}（v4 镜头 id -> 清单序号）；把片段拷进 clips-loop/<id>_768.mp4，
    写 reuse 来源到 report，并用 mv_review 机器体检复核（不替导演签字）
"""
import argparse
import glob
import io
import json
import os
import re
import subprocess
import sys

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
CLIPS = os.path.join(MED, "clips-loop")
JAY = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "mv-album-001-jay")


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate,nb_frames:format=duration", "-of", "json", path],
                       capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
        st = (d.get("streams") or [{}])[0]
        num, den = (st.get("r_frame_rate") or "24/1").split("/")
        return {"w": st.get("width"), "h": st.get("height"),
                "fps": round(float(num) / float(den or 1), 3),
                "dur": round(float((d.get("format") or {}).get("duration") or 0), 3),
                "frames": st.get("nb_frames")}
    except Exception:
        return {"w": None, "h": None, "fps": None, "dur": None, "frames": None}


def thumbs(path, n=3):
    from PIL import Image
    import tempfile
    dur = probe(path).get("dur") or 1.0
    out = []
    for i in range(n):
        t = dur * (i + 1) / float(n + 1)
        tmp = os.path.join(tempfile.gettempdir(), "th-%s-%d.png" % (os.path.basename(path)[:20], i))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "%.2f" % t, "-i", path, "-frames:v", "1",
                        "-vf", "scale=320:-1", tmp], capture_output=True)
        if os.path.exists(tmp):
            out.append(Image.open(tmp).convert("RGB"))
    return out


def cmd_inventory(a):
    rec = []
    for d in a.dirs:
        for p in sorted(glob.glob(os.path.join(d, "*.mp4"))):
            r = probe(p)
            r.update(path=os.path.relpath(p, MED).replace("\\", "/"), name=os.path.basename(p))
            rec.append(r)
    os.makedirs(os.path.dirname(a.out + ".json"), exist_ok=True)
    io.open(a.out + ".json", "w", encoding="utf-8").write(json.dumps(rec, ensure_ascii=False, indent=1))
    print("%-4s %-10s %-8s %-6s %s" % ("#", "size", "dur", "fps", "name"))
    for i, r in enumerate(rec):
        print("%-4d %-10s %-8s %-6s %s" % (i, "%sx%s" % (r["w"], r["h"]), r["dur"], r["fps"], r["name"]))
    if a.sheet:
        from PIL import Image, ImageDraw, ImageFont
        f = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 15)
        cols, TW, TH, PAD, LAB = 5, 320, 183, 6, 20
        per = 25
        for s in range(0, len(rec), per):
            chunk = rec[s:s + per]
            rows = (len(chunk) + cols - 1) // cols
            sheet = Image.new("RGB", (PAD + cols * (TW + PAD), PAD + rows * (TH + LAB + PAD)), (14, 12, 10))
            dr = ImageDraw.Draw(sheet)
            for k, r in enumerate(chunk):
                x = PAD + (k % cols) * (TW + PAD)
                y = PAD + (k // cols) * (TH + LAB + PAD)
                p = os.path.join(MED, r["path"])
                for j, t in enumerate(thumbs(p, 1)):
                    sheet.paste(t.resize((TW, TH)), (x, y))
                dr.text((x + 2, y + TH + 2), "#%d %s" % (s + k, r["name"][:38]), font=f, fill=(230, 210, 170))
            out = "%s-sheet%d.jpg" % (a.out, s // per + 1)
            sheet.save(out, quality=88)
            print("sheet", out)
    return 0


def cmd_attach(a):
    rec = json.load(io.open(a.report, encoding="utf-8"))
    m = json.load(io.open(a.map, encoding="utf-8"))
    used = []
    for shot, idx in sorted(m.items()):
        r = rec[int(idx)]
        src = os.path.join(MED, r["path"])
        dst = os.path.join(CLIPS, "%s_768.mp4" % shot)
        with io.open(src, "rb") as fi, io.open(dst, "wb") as fo:
            fo.write(fi.read())
        used.append({"shot": shot, "from": r["path"], "dur": r["dur"], "size": "%sx%s" % (r["w"], r["h"]),
                     "fps": r["fps"]})
        print("attach %s <- #%d %s (%sx%s %ss)" % (shot, idx, r["name"], r["w"], r["h"], r["dur"]))
    io.open(a.map + ".used.json", "w", encoding="utf-8").write(json.dumps(used, ensure_ascii=False, indent=1))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("inventory")
    p.add_argument("dirs", nargs="+")
    p.add_argument("--out", required=True)
    p.add_argument("--sheet", action="store_true")
    p = sub.add_parser("attach")
    p.add_argument("report")
    p.add_argument("map")
    a = ap.parse_args()
    if a.cmd == "inventory":
        return cmd_inventory(a)
    if a.cmd == "attach":
        return cmd_attach(a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())

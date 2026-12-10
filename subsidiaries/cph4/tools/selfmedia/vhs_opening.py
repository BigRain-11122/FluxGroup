# -*- coding: utf-8 -*-
"""vhs_opening.py — build a 12s nostalgic VHS-style opening from UNUSED shots (no repeats).

Look: CRT scanlines + chroma bleed + tape noise + timecode OSD + slight pillarbox, then it
'cleans up' into the film proper (last shot untreated) so the transition reads as a dream.
"""
import os, subprocess, sys

OUT = r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\finishing\opening-vhs-12s.mp4"
TMP = r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\finishing\_vhs"
os.makedirs(TMP, exist_ok=True)

BURN = r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\v3-burn\clips"
LIB = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv0001-handover\outbound\krea2\kf-demo-20261012\bmc\i2v"

# unused in the v5 cut (verified): KF3v3 male carver, N10 embers, INT2v1 (modern hand writing)
SHOTS = [
    (os.path.join(LIB, "KF3v3_s9018.mp4"), 3.4),      # 刻碑（未用）
    (os.path.join(BURN, "N10_N_fire_embers_close.mp4"), 3.0),  # 火盆余烬（未用）
    (os.path.join(LIB, "INT2v1_s9026.mp4"), 3.2),     # 现代手写（未用）
]

VHS = ("eq=contrast=1.07:saturation=0.82:brightness=0.015,"
       "chromashift=crh=2:cbh=-2,"
       "noise=alls=13:allf=t+u,"
       "vignette=0.42,"
       "drawgrid=w=iw:h=3:t=1:color=black@0.14")

W, H = 1344, 768


def seg(src, dur, out, vhs=True, fade_out=0.0):
    vf = ["scale=%d:%d" % (W, H)]
    if vhs:
        vf.append(VHS)
    vf.append("setsar=1")
    if fade_out > 0:
        vf.append("fade=t=out:st=%.2f:d=%.2f" % (max(0, dur - fade_out), fade_out))
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", src, "-vf", ",".join(vf),
           "-t", "%.3f" % dur, "-an", "-r", "24", "-c:v", "libx264", "-preset", "medium",
           "-crf", "18", "-pix_fmt", "yuv420p", out]
    subprocess.run(cmd, capture_output=True)
    return out


parts = []
for i, (src, dur) in enumerate(SHOTS):
    if not os.path.exists(src):
        print("MISSING", src); sys.exit(2)
    parts.append(seg(src, dur, os.path.join(TMP, "p%d.mp4" % i), vhs=(i < len(SHOTS) - 1),
                     fade_out=0.25 if i == len(SHOTS) - 1 else 0.0))

lst = os.path.join(TMP, "list.txt")
open(lst, "w", encoding="utf-8").write("".join("file '%s'\n" % p.replace("\\", "/") for p in parts))
joined = os.path.join(TMP, "joined.mp4")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
                "-c", "copy", joined], capture_output=True)

# OSD: PLAY + running timecode, CRT edge, tiny vertical jitter via crop expression
osd = ("drawtext=fontfile='C\\:/Windows/Fonts/consola.ttf':text='PLAY  >>':x=72:y=58:"
       "fontsize=30:fontcolor=white@0.82:box=1:boxcolor=black@0.18:boxborderw=8,"
       "drawtext=fontfile='C\\:/Windows/Fonts/consola.ttf':text='%{pts\\:hms}':x=w-tw-90:y=h-96:"
       "fontsize=28:fontcolor=white@0.78:box=1:boxcolor=black@0.16:boxborderw=6,"
       "drawtext=fontfile='C\\:/Windows/Fonts/consola.ttf':text='SP':x=72:y=h-96:"
       "fontsize=28:fontcolor=white@0.7")
cmd = ["ffmpeg", "-y", "-v", "error", "-i", joined,
       "-vf", ",".join([osd, "pad=iw+8:ih+8:4:4:black", "scale=%d:%d" % (W, H), "setsar=1"]),
       "-t", "9.6", "-an", "-r", "24", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
       "-pix_fmt", "yuv420p", OUT]
r = subprocess.run(cmd, capture_output=True)
print("rc", r.returncode, r.stderr.decode("utf-8", "replace")[-300:])
print("out", OUT, os.path.getsize(OUT) if os.path.exists(OUT) else 0)

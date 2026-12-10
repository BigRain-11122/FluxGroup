# -*- coding: utf-8 -*-
"""harvest_faces.py — pull candidate face frames for him/her from the film's own clip library.

Multi-angle + multi-costume by design: it samples every N frames from every clip whose
code belongs to that character's shot list (ancient tunic, modern jacket, sweater, dress...).
"""
import os, subprocess

CLIPS = [
    r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\v3-burn\clips",
    r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\clips-local-768",
    r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv0001-handover\outbound\krea2\kf-demo-20261012\bmc\i2v",
]
OUT = r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\cast-raw-hi"

HIM = ("A1_", "A2_", "A3_", "A8_", "A10_", "A11_", "B01", "B02", "C01", "D01",
       "INT", "KF1", "KF2", "KF4", "E01c", "SING3b")
HER = ("A5_", "A6_", "A7_", "A9_", "B4_", "D02", "D03", "D04", "E03", "E04",
       "N9_", "R02", "R06", "S8_case", "S9_profile", "S10_walk", "SIL3", "SIL2")


def pick(name):
    u = name.upper()
    for k in HIM:
        if u.startswith(k.upper()):
            return "him"
    for k in HER:
        if u.startswith(k.upper()):
            return "her"
    return None


def main():
    counts = {"him": 0, "her": 0}
    for root in CLIPS:
        if not os.path.isdir(root):
            continue
        for f in sorted(os.listdir(root)):
            if not f.lower().endswith(".mp4"):
                continue
            who = pick(f)
            if not who:
                continue
            outd = os.path.join(OUT, who)
            os.makedirs(outd, exist_ok=True)
            stem = f[:-4].replace(".video-only", "")
            # one frame every 1.0s at 768 wide
            pat = os.path.join(outd, "%s_f%%02d.jpg" % stem)
            if any(x.startswith(stem + "_f") for x in os.listdir(outd)):
                continue
            subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(root, f),
                            "-vf", "fps=2", "-q:v", "2", pat], capture_output=True)
            counts[who] += 1
    print("clips harvested:", counts)
    for w in ("him", "her"):
        d = os.path.join(OUT, w)
        if os.path.isdir(d):
            print(" %s frames: %d" % (w, len([f for f in os.listdir(d) if f.endswith(".jpg")])))


if __name__ == "__main__":
    main()

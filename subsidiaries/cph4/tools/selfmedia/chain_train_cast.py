# -*- coding: utf-8 -*-
"""chain_train_cast.py — train jman_v4 then ljher_v1 (sequential, single GPU), log to disk."""
import os, subprocess, sys, time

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
BASE = r"K:\Fluxgroup\.tools\sd-scripts-train-models\sd_xl_base_1.0.safetensors"
LORA_DIR = r"D:\ComfyUI\ComfyUI\models\loras"
DS = os.path.join(ROOT, "subsidiaries", "media", "mv-album-001-jay", "cast-ds-20261128")

JOBS = [
    ("jman_v4", os.path.join(DS, "8_jman", "10_jman"), "jman", 800, 32, "8e-5"),
    ("ljher_v1", os.path.join(DS, "8_ljher", "10_ljher"), "ljher", 800, 32, "8e-5"),
]

def log(m):
    print(time.strftime("[%H:%M:%S] ") + m, flush=True)

for name, ds, trig, steps, rank, lr in JOBS:
    log("train %s start (ds=%s)" % (name, os.path.basename(ds)))
    cmd = [sys.executable, "-u", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "face_lora_train.py"), "run",
           "--dataset", ds, "--trigger", trig, "--base", BASE,
           "--steps", str(steps), "--rank", str(rank), "--lr", lr, "--resolution", "1024",
           "--name", name, "--out-dir", LORA_DIR,
           "--log", r"K:\Fluxgroup\.codely-cli\train-%s.log" % name,
           "--skip-if-exists"]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log("%s rc=%d tail=%s" % (name, r.returncode, ((r.stdout or "") + (r.stderr or ""))[-260:].replace("\n", " ")))
log("cast training chain done")

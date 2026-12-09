# -*- coding: utf-8 -*-
import os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\ComfyUI\ComfyUI\models"
lines = []
for sub in ["checkpoints", "unet", "clip", "vae", "loras", "model_patch", "controlnet", "diffusion_models"]:
    p = os.path.join(ROOT, sub)
    if not os.path.isdir(p):
        lines.append("### %s : MISSING" % sub); continue
    files = []
    for dp, dn, fn in os.walk(p):
        for f in fn:
            if f.lower().endswith((".safetensors", ".pth", ".ckpt", ".gguf", ".bin")):
                files.append(os.path.relpath(os.path.join(dp, f), p))
    lines.append("### %s (%d)" % (sub, len(files)))
    lines.extend("   " + f for f in files[:200])
    lines.append("")
with open(os.path.join(HERE, "assets.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("wrote assets.txt")

# grep krea2 custom nodes for VAE hints
import re
out = []
kroot = r"D:\ComfyUI\ComfyUI\custom_nodes\ComfyUI-Krea2T-Enhancer"
for dp, dn, fn in os.walk(kroot):
    for f in fn:
        if not f.endswith(".py"): continue
        p = os.path.join(dp, f)
        txt = open(p, encoding="utf-8", errors="ignore").read()
        for i, line in enumerate(txt.splitlines()):
            if re.search(r"vae|checkpoint|qwen_image|shift", line, re.I):
                out.append("%s:%d %s" % (os.path.relpath(p, kroot), i+1, line[:200]))
with open(os.path.join(HERE, "krea_vae_hints.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out[:250]))
print("vae hints=%d" % len(out))

# -*- coding: utf-8 -*-
import os, json
HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "object_info.json"), encoding="utf-8") as f:
    data = json.load(f)
names = [k for k in data if any(w in k.lower() for w in ["tiled", "tile_", "vaeencode", "vaedecode", "imageupscale", "upscalemodel", "splitimage", "image_composite"])]
print("### VAE/upscale/tile nodes")
print("\n".join("  " + n for n in sorted(names)))

ROOT = r"D:\ComfyUI\ComfyUI"
needles = ["ScheduledCFGGuidance", "class CFGOverride", "VAEEncodeTiled", "VAEDecodeTiled"]
found = []
for dp, dn, fn in os.walk(ROOT):
    dn[:] = [d for d in dn if d.lower() not in ("node_modules", ".git", "__pycache__", "venv", ".venv", "site-packages")]
    rel = os.path.relpath(dp, ROOT).lower()
    if rel.startswith("input") or rel.startswith("output") or rel.startswith("temp"):
        dn[:] = []; continue
    for f in fn:
        if not f.endswith(".py"): continue
        p = os.path.join(dp, f)
        try:
            txt = open(p, encoding="utf-8", errors="ignore").read()
        except Exception:
            continue
        for nd in needles:
            if nd in txt:
                found.append((nd, p))
print("### source hits")
for nd, p in sorted(set(found)):
    print(" ", nd, "->", p)

# grep Krea2 in core for VAE model family
hits = []
for dp, dn, fn in os.walk(os.path.join(ROOT, "comfy")):
    for f in fn:
        if f.endswith(".py"):
            p = os.path.join(dp, f)
            txt = open(p, encoding="utf-8", errors="ignore").read()
            if "krea2" in txt.lower() and ("vae" in txt.lower()):
                for i, line in enumerate(txt.splitlines()):
                    if "krea2" in line.lower() and "vae" in line.lower():
                        hits.append("%s:%d %s" % (os.path.relpath(p, ROOT), i+1, line.strip()[:180]))
print("### core krea2+vae lines")
print("\n".join(hits[:60]))

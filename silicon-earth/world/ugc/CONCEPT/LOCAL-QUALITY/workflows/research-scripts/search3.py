# -*- coding: utf-8 -*-
import os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\ComfyUI\ComfyUI"
NEEDLES = [
    "ICLightConditioning", "LoadAndApplyICLightUnet", "QwenImageDiffsynthControlnet",
    "Krea2StyleReferenceNode", "Krea2PromptWeight", "ComfyUI-Krea2T-Enhancer",
    "Krea2T-Enhancer-Advanced", "Krea2AttentionWeightedPhraseEncoder",
    "Krea2TurboReferenceSigmaSchedulerFromLatent", "ModelPatchLoader",
]
hits = {n: [] for n in NEEDLES}
scanned = 0
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d.lower() not in ("node_modules", ".git", "__pycache__", "venv", ".venv", "site-packages")]
    # skip output/temp/input to save time
    rel = os.path.relpath(dirpath, ROOT).lower()
    if rel.startswith("input") or rel.startswith("output") or rel.startswith("temp"):
        dirnames[:] = []
        continue
    for fn in filenames:
        if not fn.endswith(".py"):
            continue
        p = os.path.join(dirpath, fn)
        try:
            with open(p, "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
        except Exception:
            continue
        scanned += 1
        for n in NEEDLES:
            if n in txt:
                hits[n].append(p)

lines = ["scanned py files: %d" % scanned, ""]
for n, ps in hits.items():
    lines.append("### %s" % n)
    for p in ps:
        lines.append("   " + p)
    if not ps:
        lines.append("   (none)")
    lines.append("")
with open(os.path.join(HERE, "source_by_class.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("done, scanned=%d" % scanned)

# list plausible model patch / iclight / controlnet file folders
wanted_ext = (".safetensors", ".pth", ".bin", ".ckpt")
folders = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d.lower() not in ("node_modules", ".git", "__pycache__", "venv", ".venv", "site-packages")]
    low = dirpath.lower()
    if any(w in low for w in ["patch", "iclight", "ic-light", "controlnet", "upscale_models", "model_patch"]):
        files = [fn for fn in filenames if fn.lower().endswith(wanted_ext)]
        if files:
            folders.append((dirpath, files[:60]))
with open(os.path.join(HERE, "patch_files.txt"), "w", encoding="utf-8") as f:
    for d, files in folders:
        f.write("### %s\n%s\n\n" % (d, "\n".join("   " + x for x in files)))
print("patch folders=%d" % len(folders))

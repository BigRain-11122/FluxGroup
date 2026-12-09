# -*- coding: utf-8 -*-
import os, json
HERE = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(os.path.join(HERE, "object_info.json"), encoding="utf-8"))
print("### KSamplerSelect")
print(json.dumps(data.get("KSamplerSelect", {}), ensure_ascii=False, indent=1)[:2500])
print("### sizes (GiB)")
base = r"D:\ComfyUI\ComfyUI\models"
groups = ["diffusion_models", "clip", "text_encoders", "vae", "checkpoints", "upscale_models"]
for g in groups:
    p = os.path.join(base, g)
    if not os.path.isdir(p):
        print(g, "MISSING")
        continue
    for f in sorted(os.listdir(p)):
        fp = os.path.join(p, f)
        if os.path.isfile(fp) and f.lower().endswith((".safetensors", ".pth", ".ckpt", ".gguf")):
            print("  %s/%s : %.2f GiB" % (g, f, os.path.getsize(fp) / (1024**3)))

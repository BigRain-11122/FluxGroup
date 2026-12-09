# -*- coding: utf-8 -*-
import os, json, re
HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "object_info.json"), "r", encoding="utf-8") as f:
    data = json.load(f)

out = []
# 1. name groups
for label, kws in [
    ("sampling_shift", ["sampling", "shift", "auraflow"]),
    ("model_patch", ["patch", "diffsynth", "controlnetmodel"]),
    ("noise", ["noise", "split", "batch"]),
    ("guidance", ["guid", "cfg", "guidance"]),
    ("latent_tools", ["latent"]),
]:
    names = sorted(k for k in data if any(w in k.lower() for w in kws))
    out.append("### %s (%d)\n%s\n" % (label, len(names), "\n".join("  " + n for n in names)))

# 2. nodes whose input types mention KREA_STYLE_REF or MODEL_PATCH
for typ in ["KREA_STYLE_REF", "MODEL_PATCH"]:
    hits = []
    for name, node in data.items():
        blob = json.dumps(node.get("input", {}), ensure_ascii=False, default=str)
        if typ in blob:
            hits.append(name)
    out.append("### consumers of %s (%d)\n%s\n" % (typ, len(hits), "\n".join("  " + h for h in sorted(hits))))

# 3. full Krea2ImageNode schema
out.append("### Krea2ImageNode FULL\n" + json.dumps(data.get("Krea2ImageNode", {}), ensure_ascii=False, indent=1))

# 4. all ModelSampling-ish and shift-related node full schemas
targets = [k for k in data if ("sampling" in k.lower() or "shift" in k.lower()) and "model" in json.dumps(data[k]).lower()]
for t in sorted(targets)[:40]:
    out.append("### FULL %s\n%s" % (t, json.dumps(data[t], ensure_ascii=False, indent=1)))

txt = "\n".join(out)
with open(os.path.join(HERE, "search2.txt"), "w", encoding="utf-8") as f:
    f.write(txt)
print("wrote search2.txt chars=%d" % len(txt))

# 5. locate source files
roots = [r"D:\ComfyUI\ComfyUI\custom_nodes", r"D:\ComfyUI\custom_nodes"]
found = []
for root in roots:
    if not os.path.isdir(root):
        continue
    for dirpath, dirnames, filenames in os.walk(root):
        # prune heavy dirs
        dirnames[:] = [d for d in dirnames if d.lower() not in ("node_modules", ".git", "__pycache__", "venv", ".venv")]
        for fn in filenames:
            if fn.endswith(".py"):
                low = fn.lower()
                if any(w in low for w in ["detail", "krea", "iclight", "ic_light", "diffsynth", "model_patch"]):
                    found.append(os.path.join(dirpath, fn))
with open(os.path.join(HERE, "source_files.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(found))
print("source files found=%d" % len(found))

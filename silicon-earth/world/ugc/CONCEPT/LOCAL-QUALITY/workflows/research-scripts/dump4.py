# -*- coding: utf-8 -*-
import os, json
HERE = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(os.path.join(HERE, "object_info.json"), encoding="utf-8"))
T = ["VAEEncodeTiled", "VAEDecodeTiled", "VAEDecodeLoopKJ", "SamplerSelect", "ModelSamplingAuraFlow",
     "UpscaleModelLoader", "ImageUpscaleWithModel", "Krea2ImageNode"]
lines = []
for n in T:
    if n not in data:
        lines.append("### %s NOT FOUND" % n); continue
    d = data[n]
    lines.append("### %s" % n)
    for sec in ("required", "optional"):
        for k, v in d.get("input", {}).get(sec, {}).items():
            spec = v[0] if isinstance(v, tuple) else v
            if isinstance(spec, list) and len(spec) > 30:
                spec = ["{%d}" % len(spec), spec[:10]]
            lines.append("  %s %s : %s" % (sec[:3], k, json.dumps([spec, v[1] if isinstance(v, tuple) else {}], ensure_ascii=False, default=str)))
    lines.append("  OUT %s" % list(zip(d.get("output_name", []), d.get("output", []))))
    lines.append("")
open(os.path.join(HERE, "node_schemas4.txt"), "w", encoding="utf-8").write("\n".join(lines))
print("ok")

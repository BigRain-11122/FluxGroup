# -*- coding: utf-8 -*-
"""Read-only probe of local ComfyUI /object_info and /system_stats.
Writes raw JSON to disk and prints a compact inventory of relevant nodes.
"""
import urllib.request
import json
import os
import sys

BASE = "http://127.0.0.1:8188"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(OUT_DIR, exist_ok=True)


def fetch(path):
    url = BASE + path
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.read()


def main():
    logs = []
    # system stats
    try:
        raw_stats = fetch("/system_stats")
        with open(os.path.join(OUT_DIR, "system_stats.json"), "wb") as f:
            f.write(raw_stats)
        logs.append("== SYSTEM STATS ==")
        logs.append(raw_stats.decode("utf-8", "replace")[:4000])
    except Exception as e:
        logs.append("system_stats error: %r" % e)

    # full object_info
    raw = fetch("/object_info")
    with open(os.path.join(OUT_DIR, "object_info.json"), "wb") as f:
        f.write(raw)
    data = json.loads(raw.decode("utf-8", "replace"))
    logs.append("object_info node count: %d" % len(data))

    keys = sorted(data.keys())
    # groups of interest (fuzzy)
    groups = {
        "detaildaemon": ["detail", "daemon"],
        "krea": ["krea"],
        "iclight": ["iclight", "ic-light", "ic_light"],
        "controlnet": ["controlnet"],
        "qwen": ["qwen"],
        "sampler": ["sampler", "scheduler", "ksampler"],
        "upscale": ["upscale", "esrgan", "ultrasharp", "latentupscale", "imageupscale"],
        "aux_preproc": ["aux", "canny", "depthanything", "preprocessor"],
        "style_prompt": ["style", "promptweight", "enhancer", "weight"],
        "edit": ["edit", "plus"],
    }
    with open(os.path.join(OUT_DIR, "inventory.txt"), "w", encoding="utf-8") as out:
        out.write("TOTAL NODES: %d\n\n" % len(keys))
        for g, kws in groups.items():
            matched = [k for k in keys if any(w in k.lower() for w in kws)]
            out.write("### GROUP %s (%d)\n" % (g, len(matched)))
            for k in matched:
                out.write("  %s\n" % k)
            out.write("\n")
        # all node names for reference
        out.write("### ALL NODE NAMES\n")
        for k in keys:
            out.write(k + "\n")

    logs.append("inventory written.")
    txt = "\n".join(logs)
    print(txt)
    with open(os.path.join(OUT_DIR, "probe.log"), "w", encoding="utf-8") as f:
        f.write(txt)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        print(tb)
        with open(os.path.join(OUT_DIR, "probe_error.log"), "w", encoding="utf-8") as f:
            f.write(tb)
        sys.exit(1)

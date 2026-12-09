# -*- coding: utf-8 -*-
import os, json
HERE = os.path.dirname(os.path.abspath(__file__))
INFO = json.load(open(os.path.join(HERE, "object_info.json"), encoding="utf-8"))
WF = json.load(open(os.path.join(HERE, "workflows.json"), encoding="utf-8"))

def input_spec(node, key):
    d = INFO[node["class_type"]]["input"]
    return d.get("required", {}).get(key) or d.get("optional", {}).get(key)

errs = []
for name, wf in WF.items():
    for nid, node in wf.items():
        ct = node["class_type"]
        spec = INFO[ct]
        for k, v in node.get("inputs", {}).items():
            s = input_spec(node, k)
            if s is None:
                continue
            typ = s[0] if isinstance(s, (tuple, list)) else s
            meta = s[1] if isinstance(s, (tuple, list)) and len(s) > 1 else {}
            # link check
            if isinstance(v, list) and len(v) == 2 and isinstance(v[0], str) and v[0] in wf:
                src = wf[v[0]]
                outs = INFO[src["class_type"]].get("output", [])
                if not (0 <= v[1] < len(outs)):
                    continue
                out_t = outs[v[1]]
                if typ not in (out_t, "*") and not (isinstance(typ, str) and typ.startswith("COMFY_")):
                    errs.append("[%s] %s.%s expects %s, got %s from %s" % (name, nid, k, typ, out_t, v[0]))
            # enum / numeric literal check
            elif isinstance(typ, list) and not isinstance(v, list):
                options = typ
                if options and isinstance(options[0], str) and v not in options:
                    errs.append("[%s] %s.%s value %r not in enum %s" % (name, nid, k, v, options[:8]))
            elif isinstance(meta, dict) and "options" in meta and isinstance(v, str) and v not in meta["options"]:
                errs.append("[%s] %s.%s value %r not in combo options (%d)" % (name, nid, k, v, len(meta["options"])))
            if isinstance(meta, dict) and ("min" in meta or "max" in meta):
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    if "min" in meta and v < meta["min"]:
                        errs.append("[%s] %s.%s below min %s" % (name, nid, k, meta["min"]))
                    if "max" in meta and v > meta["max"]:
                        errs.append("[%s] %s.%s above max %s" % (name, nid, k, meta["max"]))
print("\n".join(errs) if errs else "ALL TYPE/ENUM CHECKS OK")
open(os.path.join(HERE, "validation_types.txt"), "w", encoding="utf-8").write("\n".join(errs) if errs else "ALL TYPE/ENUM CHECKS OK")

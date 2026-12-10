# -*- coding: utf-8 -*-
"""asset_build.py — 资产定稿器：按 spec 生成 / 过闸 / 写资产卡（ASSET-CANON）。

用法：python subsidiaries/cph4/tools/selfsubsidiaries/media/asset_build.py [--only id1,id2] [--force]
spec 文件：subsidiaries/cph4/fleet/mv-album-001-original/ASSET-SPECS.json
"""
import argparse, io, json, os, subprocess, sys, time, urllib.parse, urllib.request, uuid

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
JAY = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "mv-album-001-jay")
CANON = os.path.join(JAY, "ASSET-CANON")
PLATES = os.path.join(CANON, "plates")
SPECS = os.path.join(JAY, "ASSET-SPECS.json")
COMFY = "http://127.0.0.1:8188"


def http(url, payload=None, timeout=90):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def gen(spec, dest):
    engine = spec.get("engine", "qwen")
    if engine == "qwen":
        wf = json.load(io.open(os.path.join(JAY, "kf-workflows", "wf_qwen_image_2512_2steps.json"), encoding="utf-8"))
        for k, v in wf.items():
            ct = v.get("class_type")
            if ct == "CLIPTextEncode":
                v["inputs"]["text"] = spec["prompt"]
            elif ct == "KSampler":
                v["inputs"]["seed"] = int(spec.get("seed", 91001))
            elif ct == "EmptySD3LatentImage":
                v["inputs"]["width"] = spec.get("w", 1344); v["inputs"]["height"] = spec.get("h", 768)
            elif ct == "SaveImage":
                v["inputs"]["filename_prefix"] = "asset_" + spec["id"]
    else:  # sdxl + LoRA（角色）
        wf = json.load(io.open(os.path.join(JAY, "kf-workflows", "wf_dreamshaper_xl_lightning_8steps.json"), encoding="utf-8"))
        wf["4"]["inputs"]["ckpt_name"] = "DreamShaperXL_Lightning-SFW.safetensors"
        wf["6"]["inputs"]["text"] = spec["prompt"]
        wf["7"]["inputs"]["text"] = "lowres, blurry, extra fingers, deformed face, text, watermark, cartoon, illustration"
        wf["3"]["inputs"]["seed"] = int(spec.get("seed", 91001))
        wf["5"]["inputs"]["width"] = spec.get("w", 1344)
        wf["5"]["inputs"]["height"] = spec.get("h", 768)
        wf["3"]["inputs"]["steps"] = 8
        wf["3"]["inputs"]["cfg"] = 2.0
        lora = spec.get("lora", "jman_v4.safetensors")
        wf["90"] = {"class_type": "LoraLoaderModelOnly",
                    "inputs": {"model": ["4", 0], "lora_name": lora, "strength_model": spec.get("lora_strength", 0.85)}}
        wf["3"]["inputs"]["model"] = ["90", 0]
        wf["9"]["inputs"]["filename_prefix"] = "asset_" + spec["id"]

    r = http(COMFY + "/prompt", {"prompt": wf, "client_id": uuid.uuid4().hex})
    if r.get("node_errors"):
        raise RuntimeError(json.dumps(r["node_errors"])[:300])
    pid = r["prompt_id"]
    t0 = time.time()
    while time.time() - t0 < 1500:
        time.sleep(3)
        try:
            h = http(COMFY + "/history/" + pid, timeout=20)
        except Exception:
            continue
        if pid in h:
            imgs = []
            for node in h[pid].get("outputs", {}).values():
                imgs += node.get("images", [])
            if not imgs:
                raise RuntimeError("no image")
            im = imgs[0]
            q = urllib.parse.urlencode({"filename": im["filename"], "subfolder": im.get("subfolder", ""),
                                        "type": im.get("type", "output")})
            data = urllib.request.urlopen(COMFY + "/view?" + q, timeout=120).read()
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            io.open(dest, "wb").write(data)
            return len(data)
    raise RuntimeError("timeout")


def gate(spec, plate):
    kind = {"location": "place", "prop": "macro", "character": "face"}.get(spec["type"], "light")
    r = subprocess.run([sys.executable, "-u", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "kf_gate.py"),
                        "--file", plate, "--type", kind], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode == 0, (r.stdout or "").strip().splitlines()[-1:] or [""]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    lock = os.path.join(JAY, "ASSET-LOCK")
    io.open(lock, "w", encoding="utf-8").write(time.strftime("%F %T"))
    print("ASSET-LOCK held", flush=True)
    specs = json.load(io.open(SPECS, encoding="utf-8"))["assets"]
    only = {x.strip() for x in a.only.split(",") if x.strip()}

    for spec in specs:
        if only and spec["id"] not in only:
            continue
        card_path = os.path.join(CANON, spec["type"] + "s", spec["id"] + ".json")
        plate = os.path.join(PLATES, "%s-v%d.png" % (spec["id"], spec.get("version", 1)))
        if os.path.exists(card_path) and not a.force:
            print("SKIP (card exists) %s" % spec["id"], flush=True)
            continue
        try:
            n = gen(spec, plate)
        except Exception as e:
            print("GEN FAIL %s: %r" % (spec["id"], e), flush=True)
            continue
        ok, tail = gate(spec, plate)
        card = {
            "id": spec["id"], "type": spec["type"], "version": spec.get("version", 1),
            "plate": os.path.relpath(plate, CANON).replace("\\", "/"),
            "light": spec.get("light", ""), "palette": spec.get("palette", ""),
            "props": spec.get("props", []),
            "gen": {"engine": spec.get("engine", "qwen"), "seed": spec.get("seed"), "prompt": spec["prompt"]},
            "look": spec.get("look", ""),
            "gate": {"kf_gate": "PASS" if ok else "FAIL", "detail": tail[0][:120] if tail else ""},
            # 曝光闸只是机器体检，不是签名。签名必须是有人看过之后的显式动作（asset_lock.py sign）。
            "signed_by": None,
            "signed_at": None,
        }
        os.makedirs(os.path.dirname(card_path), exist_ok=True)
        io.open(card_path, "w", encoding="utf-8").write(json.dumps(card, ensure_ascii=False, indent=1))
        print("%-24s %s  %.0fKB  gate=%s  unsigned" % (spec["id"], spec["type"], n / 1024, "PASS" if ok else "FAIL"), flush=True)
    try:
        os.remove(lock)
        print("ASSET-LOCK released", flush=True)
    except Exception:
        pass


if __name__ == "__main__":
    main()

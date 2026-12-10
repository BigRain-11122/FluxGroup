# -*- coding: utf-8 -*-
"""kf_sdxl_lora.py — KF stills with SDXL + a cast LoRA (for the museum meeting shots)."""
import argparse, io, json, os, time, urllib.parse, urllib.request, uuid

WF = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv-album-001-original\kf-workflows\wf_dreamshaper_xl_lightning_8steps.json"
COMFY = "http://127.0.0.1:8188"
CKPT = "DreamShaperXL_Lightning-SFW.safetensors"


def http(url, payload=None, timeout=60):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", required=True)
    a = ap.parse_args()
    jobs = json.load(io.open(a.jobs, encoding="utf-8"))
    base = json.load(io.open(WF, encoding="utf-8"))
    print("sdxl-lora kf jobs:", len(jobs), flush=True)

    for i, job in enumerate(jobs, 1):
        out = job["out"]
        if os.path.exists(out) and os.path.getsize(out) > 20000:
            print("[%d/%d] SKIP %s" % (i, len(jobs), job["id"]), flush=True)
            continue
        wf = json.loads(json.dumps(base))
        lora = "jman_v4.safetensors" if job.get("char") in ("jman", "him", "both") else "ljher_v1.safetensors"
        wf["4"]["inputs"]["ckpt_name"] = CKPT
        wf["6"]["inputs"]["text"] = job["prompt"]
        wf["7"]["inputs"]["text"] = ("lowres, blurry, extra fingers, deformed face, text, watermark, "
                                     "oversaturated, cartoon, illustration")
        wf["3"]["inputs"]["seed"] = int(job.get("seed", 1234))
        wf["5"]["inputs"]["width"] = 1216
        wf["5"]["inputs"]["height"] = 688
        wf["3"]["inputs"]["steps"] = 8
        wf["3"]["inputs"]["cfg"] = 2.0
        # insert LoRA between checkpoint and sampler
        wf["90"] = {"class_type": "LoraLoaderModelOnly",
                    "inputs": {"model": ["4", 0], "lora_name": lora, "strength_model": 0.85}}
        wf["3"]["inputs"]["model"] = ["90", 0]
        wf["9"]["inputs"]["filename_prefix"] = "kf5_" + job["id"]
        cid = uuid.uuid4().hex
        t0 = time.time()
        try:
            r = http(COMFY + "/prompt", {"prompt": wf, "client_id": cid}, timeout=60)
        except Exception as e:
            print("[%d/%d] SUBMIT FAIL %s %s" % (i, len(jobs), job["id"], e), flush=True)
            continue
        if r.get("node_errors"):
            print("NODE ERRORS", json.dumps(r["node_errors"])[:400], flush=True)
            continue
        pid = r["prompt_id"]
        img = None
        for _ in range(200):
            time.sleep(2)
            try:
                h = http(COMFY + "/history/" + pid, timeout=20)
            except Exception:
                continue
            if pid in h:
                for node in h[pid].get("outputs", {}).values():
                    for im in node.get("images", []):
                        img = im
                break
        if not img:
            print("[%d/%d] TIMEOUT %s" % (i, len(jobs), job["id"]), flush=True)
            continue
        q = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img.get("subfolder", ""),
                                    "type": img.get("type", "output")})
        data = urllib.request.urlopen(COMFY + "/view?" + q, timeout=120).read()
        os.makedirs(os.path.dirname(out), exist_ok=True)
        io.open(out, "wb").write(data)
        print("[%d/%d] OK %s %dKB %.0fs" % (i, len(jobs), job["id"], len(data) // 1024, time.time() - t0), flush=True)
    print("sdxl-lora kf done", flush=True)


if __name__ == "__main__":
    main()

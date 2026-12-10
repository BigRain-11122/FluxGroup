# -*- coding: utf-8 -*-
"""ref_shot.py — 参考图驱动的镜头关键帧（资产先行工作流的执行端）。

以"已定稿资产板"为 init，用低 denoise 生成同地点/同道具/同人物的新镜头，
从而把"世界"钉死，只让机位/动作/光位变化。

用法：
  python subsidiaries/cph4/tools/selfsubsidiaries/media/ref_shot.py --ref <plate.png> --prompt "<镜头描述>" \
      --out <shot_A.png> [--denoise 0.45] [--lora jman_v4.safetensors] [--lora-strength 0.85] [--seed 123]
"""
import argparse, io, json, os, sys, time, urllib.parse, urllib.request, uuid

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
COMFY = "http://127.0.0.1:8188"


def http(url, payload=None, timeout=90):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def upload(path):
    with open(path, "rb") as fh:
        data = fh.read()
    b = "----rs" + uuid.uuid4().hex
    body = (("--%s\r\nContent-Disposition: form-data; name=\"image\"; filename=\"%s\"\r\n"
             "Content-Type: image/png\r\n\r\n") % (b, os.path.basename(path))).encode() + data + \
           ("\r\n--%s--\r\n" % b).encode()
    req = urllib.request.Request(COMFY + "/upload/image?overwrite=true", data=body,
                                 headers={"Content-Type": "multipart/form-data; boundary=" + b})
    return json.loads(urllib.request.urlopen(req, timeout=180).read()).get("name")


def build_wf(prompt, init_name, seed, denoise, w, h, lora=None, lora_strength=0.85):
    wf = {
        "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "DreamShaperXL_Lightning-SFW.safetensors"}},
        "10": {"class_type": "LoadImage", "inputs": {"image": init_name}},
        "12": {"class_type": "VAEEncode", "inputs": {"pixels": ["10", 0], "vae": ["4", 2]}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["4", 1]}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {"text": "lowres, blurry, text, watermark, extra fingers, deformed", "clip": ["4", 1]}},
        "3": {"class_type": "KSampler", "inputs": {"seed": seed, "steps": 12, "cfg": 2.0,
                                                   "sampler_name": "euler", "scheduler": "normal", "denoise": denoise,
                                                   "model": ["4", 0], "positive": ["6", 0], "negative": ["7", 0],
                                                   "latent_image": ["12", 0]}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
        "9": {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": "refshot"}},
    }
    if lora:
        wf["90"] = {"class_type": "LoraLoaderModelOnly",
                    "inputs": {"model": ["4", 0], "lora_name": lora, "strength_model": lora_strength}}
        wf["3"]["inputs"]["model"] = ["90", 0]
    return wf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--denoise", type=float, default=0.45)
    ap.add_argument("--seed", type=int, default=12345)
    ap.add_argument("--lora", default="")
    ap.add_argument("--lora-strength", type=float, default=0.85)
    a = ap.parse_args()
    if not os.path.exists(a.ref):
        print("REF MISSING", a.ref); return 2
    name = upload(a.ref)
    wf = build_wf(a.prompt, name, a.seed, a.denoise, 1344, 768, a.lora or None, a.lora_strength)
    r = http(COMFY + "/prompt", {"prompt": wf, "client_id": uuid.uuid4().hex})
    if r.get("node_errors"):
        print("NODE ERRORS", json.dumps(r["node_errors"])[:300]); return 1
    pid = r["prompt_id"]
    t0 = time.time()
    while time.time() - t0 < 900:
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
                print("NO IMAGE"); return 1
            im = imgs[0]
            q = urllib.parse.urlencode({"filename": im["filename"], "subfolder": im.get("subfolder", ""),
                                        "type": im.get("type", "output")})
            data = urllib.request.urlopen(COMFY + "/view?" + q, timeout=120).read()
            os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
            io.open(a.out, "wb").write(data)
            print("OK %s %.0fKB %.0fs" % (a.out, len(data) / 1024, time.time() - t0))
            return 0
    print("TIMEOUT"); return 1


if __name__ == "__main__":
    sys.exit(main())

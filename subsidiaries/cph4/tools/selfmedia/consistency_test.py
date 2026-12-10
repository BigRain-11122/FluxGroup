# -*- coding: utf-8 -*-
"""consistency_test.py — 证明"参考图生成"优于"纯文字重述"。

实验：同一地点（巴比伦石室）
  subsidiaries/cph4/tools/asset_index.py  主视觉板（text2img, seed 91001）
  A  纯文字变体（同提示词, seed 91007）      <- 旧做法
  B  参考图变体（以 subsidiaries/cph4/tools/asset_index.py 为 init, img2img denoise 0.45） <- 新做法
指标：SSIM(subsidiaries/cph4/tools/asset_index.py,A) vs SSIM(subsidiaries/cph4/tools/asset_index.py,B)（全图 + 背景区右半）
"""
import io, json, math, os, subprocess, sys, time, urllib.parse, urllib.request, uuid
import numpy as np
from PIL import Image

COMFY = "http://127.0.0.1:8188"
OUT = r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\asset-canon-test"
os.makedirs(OUT, exist_ok=True)

PROMPT = ("A narrow mud-brick chamber lit by a single clay oil lamp on the floor at the left, "
          "a tall black basalt stele with carved cuneiform standing against the far wall, "
          "ochre brick courses, a low stone bench on the right, dust in the air, two thirds of the frame in shadow, "
          "cinematic film still, 16:9, 35mm film grain, warm amber light")


def http(url, payload=None, timeout=90):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def upload(path):
    with open(path, "rb") as fh:
        data = fh.read()
    b = "----ct" + uuid.uuid4().hex
    body = (("--%s\r\nContent-Disposition: form-data; name=\"image\"; filename=\"%s\"\r\n"
             "Content-Type: image/png\r\n\r\n") % (b, os.path.basename(path))).encode() + data + \
           ("\r\n--%s--\r\n" % b).encode()
    req = urllib.request.Request(COMFY + "/upload/image?overwrite=true", data=body,
                                 headers={"Content-Type": "multipart/form-data; boundary=" + b})
    return json.loads(urllib.request.urlopen(req, timeout=180).read()).get("name")


def run_wf(wf, dest):
    r = http(COMFY + "/prompt", {"prompt": wf, "client_id": uuid.uuid4().hex})
    if r.get("node_errors"):
        raise RuntimeError(json.dumps(r["node_errors"])[:400])
    pid = r["prompt_id"]
    t0 = time.time()
    while time.time() - t0 < 600:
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
            io.open(dest, "wb").write(data)
            return dest
    raise RuntimeError("timeout")


def t2i_wf(prompt, seed):
    wf = json.load(io.open(r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv-album-001-original\kf-workflows\wf_qwen_image_2512_2steps.json", encoding="utf-8"))
    for k, v in wf.items():
        ct = v.get("class_type")
        if ct == "CLIPTextEncode":
            v["inputs"]["text"] = prompt
        elif ct == "KSampler":
            v["inputs"]["seed"] = seed
        elif ct == "EmptySD3LatentImage":
            v["inputs"]["width"] = 1344; v["inputs"]["height"] = 768
        elif ct == "SaveImage":
            v["inputs"]["filename_prefix"] = "ct_t2i"
    return wf


def i2i_wf(prompt, seed, init_name, denoise=0.45):
    """SDXL img2img（同一张 init 图，低 denoise -> 背景尽量不动）"""
    return {
        "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "DreamShaperXL_Lightning-SFW.safetensors"}},
        "10": {"class_type": "LoadImage", "inputs": {"image": init_name}},
        "11": {"class_type": "VAELoader", "inputs": {"vae_name": "sdxl_vae.safetensors"}},
        "12": {"class_type": "VAEEncode", "inputs": {"pixels": ["10", 0], "vae": ["4", 2]}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["4", 1]}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {"text": "lowres, blurry, text, watermark", "clip": ["4", 1]}},
        "3": {"class_type": "KSampler", "inputs": {"seed": seed, "steps": 12, "cfg": 2.0,
                                                   "sampler_name": "euler", "scheduler": "normal", "denoise": denoise,
                                                   "model": ["4", 0], "positive": ["6", 0], "negative": ["7", 0],
                                                   "latent_image": ["12", 0]}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
        "9": {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": "ct_i2i"}},
    }


def ssim(a, b, crop=None):
    A = np.asarray(Image.open(a).convert("L").resize((256, 144)), dtype=np.float32) / 255.0
    B = np.asarray(Image.open(b).convert("L").resize((256, 144)), dtype=np.float32) / 255.0
    if crop:
        x0, x1 = crop
        A, B = A[:, x0:x1], B[:, x0:x1]
    C1, C2 = 0.01 ** 2, 0.03 ** 2
    ma, mb = A.mean(), B.mean()
    va, vb = A.var(), B.var()
    cov = ((A - ma) * (B - mb)).mean()
    return float(((2 * ma * mb + C1) * (2 * cov + C2)) / ((ma ** 2 + mb ** 2 + C1) * (va + vb + C2)))


M = os.path.join(OUT, "M_location.png")
A = os.path.join(OUT, "A_textonly.png")
B = os.path.join(OUT, "B_reference.png")

print("[1/3] 主视觉板 ...", flush=True)
run_wf(t2i_wf(PROMPT, 91001), subsidiaries/cph4/tools/asset_index.py)

print("[2/3] 纯文字变体 ...", flush=True)
run_wf(t2i_wf(PROMPT, 91007), A)

print("[3/3] 参考图变体（init=M, denoise 0.45）...", flush=True)
name = upload(subsidiaries/cph4/tools/asset_index.py)
run_wf(i2i_wf(PROMPT, 91007, name, 0.45), B)

res = {
    "ssim_full_textonly": round(ssim(subsidiaries/cph4/tools/asset_index.py, A), 4),
    "ssim_full_reference": round(ssim(subsidiaries/cph4/tools/asset_index.py, B), 4),
    "ssim_right_textonly": round(ssim(subsidiaries/cph4/tools/asset_index.py, A, (128, 256)), 4),
    "ssim_right_reference": round(ssim(subsidiaries/cph4/tools/asset_index.py, B, (128, 256)), 4),
}
io.open(os.path.join(OUT, "result.json"), "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=1))
print(json.dumps(res, ensure_ascii=False, indent=1))
print("OUT:", OUT)

# -*- coding: utf-8 -*-
"""mv_kf_batch.py - batch Krea2 keyframe generation with the preflight gate in the loop.

Reads a prompts JSON produced by mv_emit_prompts.py:
  [{"id": "...", "prompt": "...", "scene": "...", "light": "...", "shot": "...",
    "angle": "...", "grade": "...", "texture": "..."}]

Every shot must pass subsidiaries/cph4/tools/preflight_gate.guard() before it is submitted. Gate ① (source-frame
sign-off) does not apply to text-to-image KFs, so it is passed explicitly with a note; the
token / negative-word / scene-anchor checks are enforced as written.

Usage:
  py mv_kf_batch.py --prompts prompts.json --out D:\\FluxGroup\\subsidiaries\media\\mv-test\\xingqing
                     [--only KN01,KN02] [--limit 5] [--unet ...] [--clip ...] [--steps 8]

Step A/B (2026-11-03: 8 步是否为必要，此前只能凭感觉):
  1) 同一张卡跑两遍，只有 --steps 与 --out 不同
     py mv_kf_batch.py ... --only KN01 --limit 1 --steps 8 --perf-tag 8s --out <dir8>
     py mv_kf_batch.py ... --only KN01 --limit 1 --steps 6 --perf-tag 6s --out <dir6>
  2) 判据：同 seed 同 prompt，6 步图与 8 步图的平均像素差 < 4/255 且无结构丢失（人脸/文字不糊）
     → 6 步可做默认，省 25% 时间；只要肉眼能看出差就维持 8 步。
  3) 每次渲染的耗时/步数/出图字节都写进 <out>/_perf.jsonl（不可省，否则结论无法复算）。
"""
import argparse
import json
import os
import sys
import time
import urllib.request
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preflight_gate as G  # noqa: E402


def graph(prompt, seed, unet, clip, w, h, steps=8):
    return {
        "10": {"class_type": "UNETLoader", "inputs": {"unet_name": unet, "weight_dtype": "default"}},
        "11": {"class_type": "CLIPLoader", "inputs": {"clip_name": clip, "type": "krea2"}},
        "12": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["11", 0]}},
        "5": {"class_type": "EmptyLatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "3": {"class_type": "KSampler", "inputs": {
            "seed": seed, "steps": steps, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple",
            "denoise": 1.0, "model": ["10", 0], "positive": ["6", 0], "negative": ["6", 0],
            "latent_image": ["5", 0]}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["12", 0]}},
        "29": {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": "mv_kf"}},
    }


def _models_dir():
    for p in (os.environ.get("COMFY_MODELS"),
              r"D:\ComfyUI\ComfyUI\models", r"D:\AI\comfyui-krea\ComfyUI\models"):
        if p and os.path.isdir(p):
            return p
    return ""


def _resolve_model(subs, name):
    """默认名可能是别的机器的量化档（bm-c 没有 krea2_turbo_int8_convrot）。

    同一个逻辑目录在 ComfyUI 里有多种落位（UNETLoader 同时扫 unet/ 与 diffusion_models/），
    所以按目录列表找；同前缀存在就换成本机实存的那份，并打印替换结果——静默换模型会让
    出图口径不可复算，所以只在名字确实不在盘上时才替换。
    """
    if isinstance(subs, str):
        subs = (subs,)
    base = _models_dir()
    if not base:
        return name
    dirs = [os.path.join(base, s) for s in subs]
    dirs = [d for d in dirs if os.path.isdir(d)]
    if any(os.path.isfile(os.path.join(d, name)) for d in dirs):
        return name
    stem = name.split(".")[0].rstrip("0123456789")[:12]
    for d in dirs:
        cands = [x for x in sorted(os.listdir(d))
                 if x.endswith(".safetensors") and x.startswith(stem)]
        if cands:
            print("MODEL-SUBSTITUTE %s: %s -> %s" % (subs, name, cands[0]), flush=True)
            return cands[0]
    return name


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default="http://127.0.0.1:8188")
    ap.add_argument("--prompts", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--seed", type=int, default=20260101)
    ap.add_argument("--unet", default="krea2_turbo_int8_convrot.safetensors")
    ap.add_argument("--clip", default="qwen3vl_4b_fp8_scaled.safetensors")
    ap.add_argument("--width", type=int, default=1344)
    ap.add_argument("--height", type=int, default=768)
    # 2026-11-03: 步数必须可调，否则"8 步是否必要"永远只能用感觉回答。
    # 同一 prompt 跑 8/6 步各一张、比对后再定默认，判据在 README 里。
    ap.add_argument("--steps", type=int, default=8)
    ap.add_argument("--perf-tag", default="", help="写进 _perf.jsonl 的标签（A/B 用 8s/6s 之类）")
    a = ap.parse_args()

    a.unet = _resolve_model(("unet", "diffusion_models"), a.unet) or a.unet
    a.clip = _resolve_model(("text_encoders", "clip"), a.clip) or a.clip
    os.makedirs(a.out, exist_ok=True)
    gate_log = os.path.join(a.out, "_preflight.jsonl")
    rows = json.load(open(a.prompts, encoding="utf-8"))
    only = set(x.strip() for x in a.only.split(",") if x.strip())

    def post(path, payload):
        req = urllib.request.Request(a.server + path, data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
        return json.loads(urllib.request.urlopen(req, timeout=120).read())

    def get(path):
        return json.loads(urllib.request.urlopen(a.server + path, timeout=30).read())

    get("/system_stats")

    done = skipped = failed = 0
    for i, r in enumerate(rows):
        sid = r["id"]
        if only and sid not in only:
            continue
        if a.limit and done >= a.limit:
            break
        dst = os.path.join(a.out, sid + ".png")
        if os.path.isfile(dst) and os.path.getsize(dst) > 50000:
            skipped += 1
            print("SKIP %s (exists)" % sid, flush=True)
            continue

        tokens = {k: r.get(k, "") for k in
                  ("shot", "angle", "move", "grade", "texture", "scene", "light")}
        fails = G.guard(shot_id=sid, prompt_text=r["prompt"], tokens=tokens,
                        kf_verified=True,
                        kf_note="T2I KF: no source frame, gate(1) N/A",
                        kinds=r.get("kinds") or [])
        with open(gate_log, "a", encoding="utf-8") as f:
            f.write(json.dumps({"id": sid, "fails": fails}, ensure_ascii=False) + "\n")
        if fails:
            failed += 1
            print("GATE-FAIL %s :: %s" % (sid, " ; ".join(fails)), flush=True)
            continue

        pid = post("/prompt", {"prompt": graph(r["prompt"], a.seed + i, a.unet, a.clip,
                                               a.width, a.height, a.steps),
                               "client_id": str(uuid.uuid4())})["prompt_id"]
        t0 = time.time()
        ok = False
        while time.time() - t0 < 600:
            time.sleep(2)
            h = get("/history/" + pid)
            if pid in h:
                st = h[pid].get("status", {})
                if st.get("status_str") == "error":
                    print("ERROR %s :: %s" % (sid, json.dumps(st)[:400]), flush=True)
                    break
                for out in h[pid]["outputs"].values():
                    for img in out.get("images", []):
                        url = "%s/view?filename=%s&subfolder=%s&type=%s" % (
                            a.server, img["filename"], img.get("subfolder", ""),
                            img.get("type", "output"))
                        data = urllib.request.urlopen(url, timeout=120).read()
                        with open(dst, "wb") as f:
                            f.write(data)
                        sec = time.time() - t0
                        print("OK %s (%.1fs)" % (sid, sec), flush=True)
                        # 性能记账：没有这行，任何"加速后更快"的说法都无法复算
                        perf = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "id": sid,
                                "tag": a.perf_tag, "steps": a.steps, "sec": round(sec, 1),
                                "w": a.width, "h": a.height,
                                "bytes": os.path.getsize(dst) if os.path.isfile(dst) else 0,
                                "unet": a.unet, "seed": a.seed + i}
                        with open(os.path.join(a.out, "_perf.jsonl"), "a", encoding="utf-8") as f:
                            f.write(json.dumps(perf, ensure_ascii=False) + "\n")
                        ok = True
                        G.note_burn(sid)
                break
        if ok:
            done += 1
        else:
            failed += 1

    print("SUMMARY done=%d skipped=%d failed=%d out=%s" % (done, skipped, failed, a.out))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
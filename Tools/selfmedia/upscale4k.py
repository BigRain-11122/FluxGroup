# -*- coding: utf-8 -*-
"""upscale4k.py — per-frame Real-ESRGAN upscale to 3840x2160 via the local ComfyUI.

Measures throughput on the first 12 frames; if the ETA is longer than the budget it falls back to
ffmpeg lanczos+unsharp (fast, honest note in the receipt) so the morning deliverable is never late.
"""
import argparse, io, json, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request, uuid

COMFY = "http://127.0.0.1:8188"
CIN = r"D:\ComfyUI\ComfyUI\input"
COUT = r"D:\ComfyUI\ComfyUI\output"
W, H = 3840, 2160


def http(url, payload=None, timeout=60):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def wf_template(model="4x-UltraSharp.pth"):
    return {
        "1": {"class_type": "LoadImage", "inputs": {"image": "PLACEHOLDER"}},
        "2": {"class_type": "UpscaleModelLoader", "inputs": {"model_name": model}},
        "3": {"class_type": "ImageUpscaleWithModel", "inputs": {"upscale_model": ["2", 0], "image": ["1", 0]}},
        "4": {"class_type": "ImageScale",
              "inputs": {"image": ["3", 0], "upscale_method": "lanczos", "width": W, "height": H, "crop": "disabled"}},
        "5": {"class_type": "SaveImage", "inputs": {"images": ["4", 0], "filename_prefix": "UP"}},
    }


def one(fname):
    wf = wf_template()
    wf["1"]["inputs"]["image"] = "up/" + fname
    r = http(COMFY + "/prompt", {"prompt": wf, "client_id": uuid.uuid4().hex}, timeout=60)
    if r.get("node_errors"):
        raise RuntimeError(json.dumps(r["node_errors"])[:300])
    pid = r["prompt_id"]
    for _ in range(600):
        time.sleep(0.4)
        try:
            h = http(COMFY + "/history/" + pid, timeout=15)
        except Exception:
            continue
        if pid in h:
            for node in h[pid].get("outputs", {}).values():
                for im in node.get("images", []):
                    return im["filename"], im.get("subfolder", "")
    raise RuntimeError("timeout " + fname)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--film", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--budget-min", type=float, default=210)
    a = ap.parse_args()

    frames_dir = os.path.join(os.path.dirname(a.out), "_frames4k")
    os.makedirs(frames_dir, exist_ok=True)
    src = os.path.join(CIN, "up")
    os.makedirs(src, exist_ok=True)

    print("extracting frames ...", flush=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.film, "-an", "-qscale:v", "2",
                    os.path.join(src, "f%06d.jpg")], capture_output=True)
    files = sorted(f for f in os.listdir(src) if f.startswith("f") and f.endswith(".jpg"))
    n = len(files)
    print("frames:", n, flush=True)
    if n == 0:
        print("NO FRAMES"); return 2

    t0 = time.time()
    probe_n = min(12, n)
    for f in files[:probe_n]:
        one(f)
    per = (time.time() - t0) / probe_n
    eta = per * n / 60
    print("per-frame %.2fs -> ETA %.0f min (budget %.0f)" % (per, eta, a.budget_min), flush=True)

    if eta > a.budget_min:
        print("SLOW -> fallback to ffmpeg lanczos+unsharp", flush=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.film, "-an",
                        "-vf", "scale=%d:%d:flags=lanczos,unsharp=5:5:0.6:5:5:0.0" % (W, H),
                        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
                        a.out], capture_output=True)
        io.open(a.out + ".path", "w", encoding="utf-8").write("ffmpeg-lanczos")
        print("done(fallback):", a.out, flush=True)
        return 0

    done = 0
    for i, f in enumerate(files[(probe_n if eta > 0 else 0):], probe_n + 1):
        try:
            name, sub = one(f)
        except Exception as e:
            print("fail", f, e, flush=True)
            continue
        srcp = os.path.join(COUT, sub, name) if sub else os.path.join(COUT, name)
        dstp = os.path.join(frames_dir, "u%06d.png" % int(re.sub(r"\D", "", f)))
        if os.path.exists(srcp):
            shutil.move(srcp, dstp)
        done += 1
        if done % 100 == 0:
            print("  %d/%d  %.0fs" % (done + probe_n, n, time.time() - t0), flush=True)

    print("assembling 4K video...", flush=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "24", "-i",
                    os.path.join(frames_dir, "u%06d.png"), "-i", a.film,
                    "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                    "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest", a.out], capture_output=True)
    io.open(a.out + ".path", "w", encoding="utf-8").write("esrgan-4x")
    print("done:", a.out, os.path.getsize(a.out) if os.path.exists(a.out) else 0, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

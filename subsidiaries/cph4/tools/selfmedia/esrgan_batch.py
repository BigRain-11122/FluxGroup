# -*- coding: utf-8 -*-
"""esrgan_batch.py — Real-ESRGAN x4 in ONE process (no per-image model reload).

Minimal RRDBNet (num_feat=64, num_block=23, num_grow_ch=32, scale=4) matching
RealESRGAN_x4plus.pth. Batch frames on GPU, resize to the target with lanczos, write PNG.

Usage:
  python subsidiaries/cph4/tools/selfsubsidiaries/media/esrgan_batch.py --film <mp4> --out <mp4> [--target-w 3840] [--batch 6]
"""
import argparse, io, os, subprocess, sys, time
import numpy as np

VENV_PY = r"K:\Fluxgroup\.tools\sd-scripts-venv\Scripts\python.exe"
WEIGHTS = r"D:\ComfyUI\ComfyUI\models\upscale_models\RealESRGAN_x4plus.pth"


def rrdb():
    import torch
    import torch.nn as nn
    import torch.nn.functional as F

    class ResidualDenseBlock(nn.Module):
        def __init__(self, nf=64, gc=32):
            super().__init__()
            self.conv1 = nn.Conv2d(nf, gc, 3, 1, 1)
            self.conv2 = nn.Conv2d(nf + gc, gc, 3, 1, 1)
            self.conv3 = nn.Conv2d(nf + 2 * gc, gc, 3, 1, 1)
            self.conv4 = nn.Conv2d(nf + 3 * gc, gc, 3, 1, 1)
            self.conv5 = nn.Conv2d(nf + 4 * gc, nf, 3, 1, 1)
            self.lrelu = nn.LeakyReLU(0.2, True)

        def forward(self, x):
            x1 = self.lrelu(self.conv1(x))
            x2 = self.lrelu(self.conv2(torch.cat((x, x1), 1)))
            x3 = self.lrelu(self.conv3(torch.cat((x, x1, x2), 1)))
            x4 = self.lrelu(self.conv4(torch.cat((x, x1, x2, x3), 1)))
            x5 = self.conv5(torch.cat((x, x1, x2, x3, x4), 1))
            return x5 * 0.2 + x

    class RRDB(nn.Module):
        def __init__(self, nf=64, gc=32):
            super().__init__()
            self.rdb1 = ResidualDenseBlock(nf, gc)
            self.rdb2 = ResidualDenseBlock(nf, gc)
            self.rdb3 = ResidualDenseBlock(nf, gc)

        def forward(self, x):
            out = self.rdb1(x)
            out = self.rdb2(out)
            out = self.rdb3(out)
            return out * 0.2 + x

    class RRDBNet(nn.Module):
        def __init__(self, nf=64, nb=23, gc=32, scale=4):
            super().__init__()
            self.conv_first = nn.Conv2d(3, nf, 3, 1, 1)
            self.body = nn.Sequential(*[RRDB(nf, gc) for _ in range(nb)])
            self.conv_body = nn.Conv2d(nf, nf, 3, 1, 1)
            self.conv_up1 = nn.Conv2d(nf, nf, 3, 1, 1)
            self.conv_up2 = nn.Conv2d(nf, nf, 3, 1, 1)
            self.conv_hr = nn.Conv2d(nf, nf, 3, 1, 1)
            self.conv_last = nn.Conv2d(nf, 3, 3, 1, 1)
            self.lrelu = nn.LeakyReLU(0.2, True)
            self.scale = scale

        def forward(self, x):
            import torch.nn.functional as F
            feat = self.conv_first(x)
            body = self.conv_body(self.body(feat))
            feat = feat + body
            feat = self.lrelu(self.conv_up1(F.interpolate(feat, scale_factor=2, mode="nearest")))
            feat = self.lrelu(self.conv_up2(F.interpolate(feat, scale_factor=2, mode="nearest")))
            return self.conv_last(self.lrelu(self.conv_hr(feat)))

    return RRDBNet



def tiled(net, img_np, dev, tile=384, overlap=16):
    """Run the net tile-by-tile and stitch — keeps VRAM flat on a 16GB card."""
    import torch
    import numpy as np
    h, w, _ = img_np.shape
    scale = 4
    out = np.zeros((h * scale, w * scale, 3), dtype=np.float32)
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            y0, x0 = max(0, y - overlap), max(0, x - overlap)
            y1, x1 = min(h, y + tile + overlap), min(w, x + tile + overlap)
            patch = img_np[y0:y1, x0:x1]
            xin = torch.from_numpy(patch).to(dev).permute(2, 0, 1).unsqueeze(0).float() / 255.0
            if next(net.parameters()).dtype == torch.float16:
                xin = xin.half()
            with torch.no_grad():
                yt = net(xin).clamp(0, 1)
            yt = (yt.squeeze(0).permute(1, 2, 0).cpu().numpy() * 255).round().astype(np.uint8)
            # paste the valid centre back
            oy0, ox0 = (y - y0) * scale, (x - x0) * scale
            ph, pw = yt.shape[0], yt.shape[1]
            cy0, cx0 = oy0, ox0
            chh = min(scale * tile, h * scale - y * scale)
            cww = min(scale * tile, w * scale - x * scale)
            out[y * scale:y * scale + chh, x * scale:x * scale + cww] = \
                yt[cy0:cy0 + chh, cx0:cx0 + cww].astype(np.float32)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--film", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--target-w", type=int, default=3840)
    ap.add_argument("--batch", type=int, default=1)
    ap.add_argument("--tile", type=int, default=384)
    ap.add_argument("--half", action="store_true")
    ap.add_argument("--overlap", type=int, default=16)
    ap.add_argument("--probe", type=int, default=0, help="only process N frames as a test")
    a = ap.parse_args()

    work = os.path.join(os.path.dirname(a.out), "_esrgan")
    src = os.path.join(work, "src")
    dst = os.path.join(work, "dst")
    os.makedirs(src, exist_ok=True)
    os.makedirs(dst, exist_ok=True)

    if not any(f.startswith("f") for f in os.listdir(src)):
        print("extracting...", flush=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.film, "-an", "-qscale:v", "1",
                        os.path.join(src, "f%06d.png")], capture_output=True)
    frames = sorted(f for f in os.listdir(src) if f.endswith(".png"))
    if a.probe:
        frames = frames[:a.probe]
    print("frames:", len(frames), flush=True)
    if not frames:
        return 2

    import torch
    from PIL import Image
    torch.backends.cudnn.benchmark = True
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    Net = rrdb()
    net = Net().to(dev).eval()
    if a.half:
        net = net.half()
    sd = torch.load(WEIGHTS, map_location="cpu")
    key = "params_ema" if "params_ema" in sd else ("params" if "params" in sd else None)
    if key:
        sd = sd[key]
    missing, unexpected = net.load_state_dict(sd, strict=False)
    print("loaded weights (missing=%d unexpected=%d) dev=%s" % (len(missing), len(unexpected), dev), flush=True)

    t0 = time.time()
    done = 0
    with torch.no_grad():
        for i in range(0, len(frames), a.batch):
            batch = frames[i:i + a.batch]
            imgs, sizes = [], []
            for f in batch:
                im = Image.open(os.path.join(src, f)).convert("RGB")
                sizes.append(im.size)
                imgs.append(np.asarray(im).astype(np.float32) / 255.0)
            for j, f in enumerate(batch):
                arr = tiled(net, imgs[j], dev, a.tile, a.overlap).astype(np.uint8)
                out = Image.fromarray(arr)
                tw = a.target_w
                th = int(round(out.height * (tw / out.width)))
                out = out.resize((tw, th), Image.LANCZOS)
                out.save(os.path.join(dst, f))
                done += 1
            if done % 50 == 0 or i == 0:
                el = time.time() - t0
                eta = el / done * (len(frames) - done) / 60
                print("  %d/%d  %.2fs/帧  ETA %.0f min" % (done, len(frames), el / done, eta), flush=True)

    print("upscaled %d frames in %.0f min" % (done, (time.time() - t0) / 60), flush=True)
    if a.probe:
        return 0

    print("encoding...", flush=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "24", "-i",
                    os.path.join(dst, "f%06d.png"), "-i", a.film,
                    "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-shortest",
                    "-movflags", "+faststart", a.out], capture_output=True)
    io.open(a.out + ".path", "w", encoding="utf-8").write("rrdbnet-4x-local")
    print("done:", a.out, os.path.getsize(a.out) if os.path.exists(a.out) else 0, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

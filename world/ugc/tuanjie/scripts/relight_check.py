# relight_check.py — 三张时间预设截图的数值自检（招牌发光 / 路灯光池 / 暖光 / 影子）
# 用法：python relight_check.py <shots_dir> <tmp_dir>
import os, sys
from PIL import Image
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8")
    except Exception: pass
import numpy as np

shots, tmp = sys.argv[1], sys.argv[2]
SX = 1920 / 14.8  # 正交 size 7.4 → 1 世界单位(屏幕 x) = 129.73 px
def S(x, y):  # 世界(x,y,z=0) → 屏幕 px
    return int(960 + (x - 2.5) * SX), int(540 - (0.5 * (y - 21.52) + 8.66) * SX)
def lum(a): return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
def reg(a, cx, cy, w, h):
    y0, y1 = max(0, cy - h // 2), min(a.shape[0], cy + h // 2)
    x0, x1 = max(0, cx - w // 2), min(a.shape[1], cx + w // 2)
    return a[y0:y1, x0:x1]
def rgb(r): return "RGB(%3.0f,%3.0f,%3.0f)" % tuple(r.reshape(-1, 3).mean(0))

imgs = {}
for p in ("dawn", "dusk", "night"):
    f = os.path.join(shots, "RELIGHT-%s.png" % p)
    imgs[p] = np.asarray(Image.open(f).convert("RGB"), dtype=np.float32)
signS, lampS, shopBaseS, shopTopS = S(1.5, 4.0), S(5.18, -1.49), S(0, 0), S(1.75, 9.38)
print("px map: sign=%s lampBase=%s shopBase(y0)=%s shopTop=%s" % (signS, lampS, shopBaseS, shopTopS))

print("\n== 1) 招牌发光（招牌条 ±100×40 px 区域；bloom 晕：其外围环带）==")
for p, a in imgs.items():
    core = reg(a, signS[0], signS[1], 200, 80); L = lum(core)
    ring = reg(a, signS[0], signS[1], 420, 260).copy()
    ring[90:170, 110:310] = -1  # 挖掉核心
    ring = ring[ring[..., 0] >= 0].reshape(-1, 3)
    print("  %-5s core %s  maxL=%5.1f  frac(L>200)=%.3f   halo ring %s" % (p, rgb(core), L.max(), (L > 200).mean(), rgb(ring)))

print("\n== 2) 路灯光池（灯底为中心：近核 / 外环 / 远处地面；沿 y=1000 行的亮度剖面）==")
for p, a in imgs.items():
    L = lum(a)
    lx, ly = lampS
    near = np.concatenate([reg(a, lx - 170, ly + 40, 200, 100).reshape(-1, 3), reg(a, lx + 170, ly + 40, 200, 100).reshape(-1, 3)])
    ringp = reg(a, lx, ly + 20, 1100, 800).copy(); ringp[300:500, 380:720] = -1; ringp = ringp[ringp[..., 0] >= 0]
    far = reg(a, 200, 1000, 300, 150)  # 左下角远处地面
    print("  %-5s near %s L=%5.1f | outer %s L=%5.1f | far %s L=%5.1f | ground row y=1000 lum every 160px: %s" % (
        p, rgb(near), lum(near).mean(), rgb(ringp), lum(ringp).mean(), rgb(far), lum(far).mean(),
        " ".join("%3.0f" % L[1000, x:x + 80].mean() for x in range(0, 1920, 160))))

print("\n== 3) 黄昏正面暖光（店铺包围盒内像素 R/B 比 + 店门附近小区域）==")
for p, a in imgs.items():
    shop = reg(a, 863, 508, 1290, 600)
    m = shop.reshape(-1, 3); m = m[m.sum(1) > 60]  # 去掉近黑像素
    print("  %-5s shop bbox %s  R/B=%.2f  R/G=%.2f | door-ish %s" % (p, rgb(shop), (m[:, 0] / np.maximum(m[:, 2], 1)).mean(), (m[:, 0] / np.maximum(m[:, 1], 1)).mean(), rgb(reg(a, *S(-1.0, 1.2), 160, 160))))

print("\n== 4) 影子（与无影对照图差分 → 影子像素的位置）==")
for p in ("dawn", "dusk", "night"):
    f = os.path.join(shots, "_noshadow-%s.png" % p)
    if not os.path.exists(f):
        print("  %-5s (无对照图，跳过)" % p); continue
    ref = np.asarray(Image.open(f).convert("RGB"), dtype=np.float32)
    d = lum(ref) - lum(imgs[p])  # 有影图比无影图暗 → 正值
    mask = d > 8
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        print("  %-5s 无可见差分像素！" % p); continue
    print("  %-5s shadow px=%d (%.2f%% of frame)  x∈[%d,%d] mean=%d | y∈[%d,%d] mean=%d | centroid x 相对店中心(863): %+.0f px | 平均变暗 %.1f/255 (最大 %.1f) | 暗像素在店右侧占比=%.2f" % (
        p, len(xs), 100.0 * mask.mean(), xs.min(), xs.max(), xs.mean(), ys.min(), ys.max(), ys.mean(), xs.mean() - 863, d[mask].mean(), d.max(), (xs > 1319).mean()))
    # 可视化差分掩膜（小图）
    vis = np.zeros(imgs[p].shape, dtype=np.uint8)
    vis[..., 0] = np.clip(d * 4, 0, 255); vis[..., 1] = (lum(imgs[p]) * 0.25).astype(np.uint8)
    vis[..., 2] = vis[..., 1]
    Image.fromarray(vis).resize((640, 360), Image.LANCZOS).save(os.path.join(tmp, "_diffmask-%s.png" % p))

print("\n== 小裁切图（原生分辩率裁切 → 320 宽）==")
crops = {"sign": (signS[0], signS[1], 640, 360), "lamp": (lampS[0], lampS[1] - 120, 640, 360), "groundR": (1560, 740, 640, 360), "groundL": (330, 740, 640, 360)}
for p, a in imgs.items():
    im = Image.open(os.path.join(shots, "RELIGHT-%s.png" % p)).convert("RGB")
    for name, (cx, cy, w, h) in crops.items():
        im.crop((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2)).resize((320, 180), Image.LANCZOS).save(os.path.join(tmp, "_crop-%s-%s.jpg" % (name, p)), quality=85)
    im.resize((320, 180), Image.LANCZOS).save(os.path.join(tmp, "_full-%s.jpg" % p), quality=85)
print("done")

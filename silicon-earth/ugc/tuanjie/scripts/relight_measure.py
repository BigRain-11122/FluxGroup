# relight_measure.py — 对比截图差异 + 地面剖面 + ASCII 差分图（无图可看时的"眼睛"）
# 用法：python relight_measure.py <base.png> <other1.png> [other2.png ...]
import os, sys
from PIL import Image
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8")
    except Exception: pass
import numpy as np
def lum(a): return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
base = np.asarray(Image.open(sys.argv[1]).convert("RGB"), dtype=np.float32); Lb = lum(base)
print("base:", os.path.basename(sys.argv[1]), "meanL=%.1f" % Lb.mean())
COLS, ROWS = 64, 18
for f in sys.argv[2:]:
    a = np.asarray(Image.open(f).convert("RGB"), dtype=np.float32); L = lum(a)
    d = L - Lb; m = np.abs(d) > 6
    ys, xs = np.nonzero(m)
    name = os.path.basename(f)
    if len(xs) == 0:
        print("  %-28s 与基准无差异" % name); continue
    print("  %-28s diffpx=%d (%.2f%%) 变亮px=%d 变暗px=%d 平均|Δ|=%.1f 最大|Δ|=%.0f  x∈[%d,%d] y∈[%d,%d]  质心=(%d,%d)" % (
        name, len(xs), 100 * m.mean(), (d > 6).sum(), (d < -6).sum(), np.abs(d[m]).mean(), np.abs(d).max(), xs.min(), xs.max(), ys.min(), ys.max(), xs.mean(), ys.mean()))
    brighter = (d > 6); darker = (d < -6)
    print("     本图比基准亮的像素=%d 平均+%.1f；比基准暗的像素=%d 平均-%.1f" % (brighter.sum(), d[brighter].mean() if brighter.sum() else 0, darker.sum(), -d[darker].mean() if darker.sum() else 0))
    # 灯底(1156,748)周围：上方带(y<748) / 下方带(y>748) 的平均|Δ|（看光池是否被截断）
    top = np.abs(d[300:740, 816:1496]); bot = np.abs(d[760:1100, 816:1496])
    print("     灯底带状统计: 上方带(300-740) 变化占比=%.2f 平均|Δ|=%.1f | 下方带(760-1100) 变化占比=%.2f 平均|Δ|=%.1f" % ((top > 6).mean(), top[top > 6].mean() if (top > 6).any() else 0, (bot > 6).mean(), bot[bot > 6].mean() if (bot > 6).any() else 0))
    if os.environ.get("ASCII"):
        print("     ASCII 差分图（列 x 0..1919，每格30px；行 y 每60px；数字=变化像素占比×10，#=>90%）：")
        for r in range(ROWS):
            y0 = r * 60
            row = ""
            for c in range(COLS):
                x0 = c * 30
                frac = m[y0:y0 + 60, x0:x0 + 30].mean()
                row += "#" if frac > 0.9 else str(min(9, int(frac * 10)))
            print("     y=%4d |%s|" % (y0, row))
print("base 行y=1000 每80px亮度: " + " ".join("%3.0f" % Lb[1000, x:x + 80].mean() for x in range(0, 1920, 80)))
print("base 行y=900  每80px亮度: " + " ".join("%3.0f" % Lb[900, x:x + 80].mean() for x in range(0, 1920, 80)))
print("base 列x=1307 y 每60px: " + " ".join("%3.0f" % Lb[y:y + 60, 1307].mean() for y in range(0, 1080, 60)))

"""
拼对照板：把一批图拼成带文件名标签的网格，一次看多张（人眼审图用）

  python sheet.py --out board.png --dir ../../tmp/sd/r1 [--cols 4] [--cell 384]
  python sheet.py --out board.png a.png b.png c.png [--cols 3] [--cell 256]

背景用深灰，透明底的精灵能看清边缘；每格按比例缩进 cell×cell，只缩不放。
"""
import argparse
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass

ap = argparse.ArgumentParser(description='拼对照板')
ap.add_argument('files', nargs='*')
ap.add_argument('--dir', help='目录内全部 png（按文件名排序）')
ap.add_argument('--out', required=True)
ap.add_argument('--cols', type=int, default=4)
ap.add_argument('--cell', type=int, default=384, help='每格边长（像素）')
ap.add_argument('--label', type=int, default=18, help='标签条高度，0 = 不标')
a = ap.parse_args()

files = list(a.files)
if a.dir:
    files += [os.path.join(a.dir, f) for f in sorted(os.listdir(a.dir)) if f.lower().endswith('.png')]
files = [f for f in files if os.path.basename(f) != os.path.basename(a.out)]
if not files:
    print('[sheet] 没有输入图', file=sys.stderr)
    sys.exit(2)
for f in files:
    if not os.path.isfile(f):
        print('[sheet] 找不到 ' + f, file=sys.stderr)
        sys.exit(2)

from PIL import Image, ImageDraw, ImageFont

try:
    font = ImageFont.load_default(size=max(10, a.label - 5))
except TypeError:  # 旧版 Pillow 的 load_default 不带 size
    font = ImageFont.load_default()

cols = max(1, min(a.cols, len(files)))
rows = (len(files) + cols - 1) // cols
W, H = cols * a.cell, rows * (a.cell + a.label)
board = Image.new('RGB', (W, H), (96, 96, 96))
draw = ImageDraw.Draw(board)

for i, f in enumerate(files):
    x0, y0 = (i % cols) * a.cell, (i // cols) * (a.cell + a.label)
    draw.rectangle([x0, y0, x0 + a.cell - 1, y0 + a.cell + a.label - 1], outline=(140, 140, 140))
    if a.label:
        draw.text((x0 + 6, y0 + 2), os.path.splitext(os.path.basename(f))[0], fill=(255, 255, 255), font=font)
    im = Image.open(f).convert('RGBA')
    im.thumbnail((a.cell, a.cell), Image.LANCZOS)
    board.paste(im, (x0 + (a.cell - im.width) // 2, y0 + a.label + (a.cell - im.height) // 2), im)

os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
board.save(a.out)
print(f'[sheet] {len(files)} 张 · {cols}×{rows} · {W}x{H} -> {a.out}')

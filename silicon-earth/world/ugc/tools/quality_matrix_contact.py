#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""quality_matrix_contact.py — 把 quality-matrix 收割的图排成分组对比接触表。
按 matrix.jsonl 的 group 分组，每组一张接触表，图上标注 id / 关键参数。
不修改任何产物，只读 results/ 生成 CONTACT-*.jpg。"""
import json, os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
BASE = os.path.join(REPO, 'world', 'ugc', 'media', 'silicon-art', 'quality-matrix')
MATRIX = os.path.join(BASE, 'matrix.jsonl')
RESULTS = os.path.join(BASE, 'results')
CONTACT = os.path.join(BASE, 'contact')
THUMB = 300
COLS = 4
LABEL_H = 34


def font():
    for p in [r'C:\Windows\Fonts\consola.ttf', r'C:\Windows\Fonts\arial.ttf']:
        if os.path.isfile(p):
            try:
                return ImageFont.truetype(p, 13)
            except Exception:
                pass
    return ImageFont.load_default()


def main():
    os.makedirs(CONTACT, exist_ok=True)
    rows = [json.loads(l) for l in open(MATRIX, encoding='utf-8-sig') if l.strip()]
    groups = {}
    for r in rows:
        f = r.get('file')
        if f and os.path.isfile(f):
            groups.setdefault(r['group'], []).append(r)
    fnt = font()
    for g, items in groups.items():
        items.sort(key=lambda x: x['id'])
        n = len(items)
        rcount = (n + COLS - 1) // COLS
        W = COLS * THUMB
        H = rcount * (THUMB + LABEL_H)
        board = Image.new('RGB', (W, H), (24, 26, 28))
        d = ImageDraw.Draw(board)
        for i, r in enumerate(items):
            cx = (i % COLS) * THUMB
            cy = (i // COLS) * (THUMB + LABEL_H)
            im = Image.open(r['file']).convert('RGB')
            im.thumbnail((THUMB - 6, THUMB - 6), Image.Resampling.LANCZOS)
            board.paste(im, (cx + 3, cy + 3))
            label = "%s %s s%s cfg%s %s" % (r['id'], r['model'][:8], r['steps'], r['cfg'], r['sampler'][:6])
            if r.get('plain'):
                label += " PLAIN"
            if r.get('upscale') and r['upscale'] != 'None':
                label += " " + str(r['upscale'])[:8]
            d.text((cx + 4, cy + THUMB + 2), label[:44], fill=(235, 235, 235), font=fnt)
        out = os.path.join(CONTACT, 'CONTACT-%s.jpg' % g)
        board.save(out, format='JPEG', quality=88)
        print('CONTACT', g, n, out)
    print('TOTAL groups', len(groups))


if __name__ == '__main__':
    main()

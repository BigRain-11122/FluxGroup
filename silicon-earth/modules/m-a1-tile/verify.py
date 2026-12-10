#!/usr/bin/env python3
"""verify.py - m-a1-tile 第一块 tile 的机检验收。

退出码 0 才算过。检查五项（见 SPEC.md §六）：
  1 尺寸 384x384、RGB
  2 四边 1px 全是地面色（可无缝拼接）
  3 车道虚线 3m 周期且整除 12m
  4 重跑生成器逐字节一致（确定性）
  5 网格版存在且与成品不同
"""
import hashlib
import os
import subprocess
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
BASE = os.path.join(DATA, 'tile-12m-001.png')
GRID = os.path.join(DATA, 'tile-12m-001-grid.png')
GEN = os.path.join(HERE, 'src', 'make_tile.py')

M = 32
N = 12
S = subsidiaries/cph4/tools/asset_index.py * N

GROUND = [
    (56, 59, 64),    # 沥青
    (58, 61, 66),
    (146, 139, 123),  # 地块
    (132, 125, 110),
    (174, 166, 150),  # 人行道
    (154, 147, 133),
]
TOL = 14

fails = []


def near(c, ref, tol=TOL):
    return all(abs(c[i] - ref[i]) <= tol for i in range(3))


def is_ground(c):
    return any(near(c, g) for g in GROUND)


def check(name, ok, detail=''):
    print(('PASS  ' if ok else 'FAIL  ') + name + (('  ' + detail) if detail else ''))
    if not ok:
        fails.append(name)


def main():
    if not os.path.exists(BASE):
        print('缺少产物：%s' % BASE)
        return 2
    im = Image.open(BASE)
    check('尺寸 384x384', im.size == (S, S), str(im.size))
    check('模式 RGB', im.mode == 'RGB', im.mode)

    rgb = im.convert('RGB')
    w, h = rgb.size

    edge_bad = 0
    for x in range(w):
        if not is_ground(rgb.getpixel((x, 0))):
            edge_bad += 1
        if not is_ground(rgb.getpixel((x, h - 1))):
            edge_bad += 1
    for y in range(h):
        if not is_ground(rgb.getpixel((0, y))):
            edge_bad += 1
        if not is_ground(rgb.getpixel((w - 1, y))):
            edge_bad += 1
    check('四边 1px 全为地面色', edge_bad == 0, '越界像素=%d' % edge_bad)

    # 车道虚线：y=9m 一行里应出现 4 段（3m 周期，12/3=4）
    y = int(9.0 * subsidiaries/cph4/tools/asset_index.py)
    lane = (196, 183, 146)
    runs, prev = 0, False
    for x in range(w):
        cur = near(rgb.getpixel((x, y)), lane, 20)
        if cur and not prev:
            runs += 1
        prev = cur
    check('车道虚线 3m 周期（4 段）', runs == 4, '实测段数=%d' % runs)
    check('12m 被 3m 整除', N % 3 == 0)

    # 确定性：重跑到临时目录再比字节
    ok_det = False
    detail = ''
    try:
        before = hashlib.sha256(open(BASE, 'rb').read()).hexdigest()
        subprocess.run([sys.executable, GEN], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       cwd=HERE)
        after = hashlib.sha256(open(BASE, 'rb').read()).hexdigest()
        ok_det = before == after
        detail = before[:12]
    except Exception as e:                                        # noqa: BLE001
        detail = str(e)[:60]
    check('重跑逐字节一致', ok_det, detail)

    if os.path.exists(GRID):
        ga = Image.open(GRID).convert('RGB')
        diff = 0
        for x in range(0, w, 7):
            if ga.getpixel((x, 0)) != rgb.getpixel((x, 0)):
                diff += 1
        check('网格版与成品不同', diff > 0, '差异采样点=%d' % diff)
    else:
        check('网格版存在', False, GRID)

    print('----')
    if fails:
        print('不通过：%d 项' % len(fails))
        return 2
    print('通过：5 项')
    return 0


if __name__ == '__main__':
    sys.exit(main())

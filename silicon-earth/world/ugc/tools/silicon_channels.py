#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""silicon_channels.py — 把本地 AI 图转成引擎通道候选（mask/depth/normal/material）。

v2 起默认走**本地确定性候选**（--mode local，只依赖 PIL+numpy，不排队、不占显存）：
  - mask     = 源 RGBA 的原生 alpha（覆盖率）
  - depth    = 正交机位投影 + 明度高度代理，近白远黑（ControlNet/体素 gbuffer 约定）
  - normal   = 明度高度的 Sobel 梯度伪法线，平顶面≈(128,255,128)，RGB=N*0.5+0.5
  - material = style.json 色板角色最近色，0=遮罩外未分配

**全部是 CANDIDATE，不是体素 gbuffer 的几何真值**：明度里含烘焙光和笔触，
单张 RGBA 无法反解真实 Z/Y；不得当作 G3/G4 的几何证据。真值仍须走
`tools/voxel-gbuffer.mjs`（`flux.gbuffer/1`）。

--mode comfy 保留原 ComfyUI 单目预处理路径，但修正了旧版“轮询 6 分钟超时后
静默写出空通道 QC”的缺陷：超时/节点报错直接非零退出，且队列忙时默认拒绝提交。

用法：
  python tools/silicon_channels.py --image <png> --out-dir <dir>
  python tools/silicon_channels.py --image <png> --out-dir <dir> --mode comfy --timeout 2700
"""
import argparse
import datetime
import hashlib
import json
import math
import os
import subprocess
import time
import urllib.parse
import urllib.request
import uuid

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
UGC = os.path.dirname(HERE)
TOOL_VERSION = '2.0.0'
SCHEMA = 'flux.silicon-channels/1'


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def http_json(url, payload=None, timeout=60):
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def u8_stats(arr):
    a = np.asarray(arr)
    f = a.astype(np.float32)
    return {
        'min': int(f.min()), 'max': int(f.max()),
        'mean': round(float(f.mean()), 2),
        'p50': int(np.percentile(f, 50)), 'p95': int(np.percentile(f, 95)),
        'nonzeroFrac': round(float((a != 0).mean()), 5),
    }


def prepare_image(src, style):
    px = int(style['raster']['pxPerBlock'])
    im = Image.open(src).convert('RGBA')
    native = im.size
    if im.size != (px, px):
        im = im.resize((px, px), Image.Resampling.LANCZOS)
    return im, native


def mask_candidate(im):
    return im.getchannel('A')


def material_candidate(im, style):
    """色板角色最近色；输出 L8，0=遮罩外。id = (role 序号+1)*9，与旧版一致。"""
    roles = list(style['paletteRoles'].items())
    palette = np.array([
        [int(hexv[j:j + 2], 16) for j in (1, 3, 5)] for _, hexv in roles
    ], dtype=np.float32)
    ids = np.array([(i + 1) * 9 for i in range(len(roles))], dtype=np.uint8)
    small = np.asarray(im.convert('RGB').resize((288, 288), Image.Resampling.LANCZOS), dtype=np.float32)
    d2 = ((small[:, :, None, :] - palette[None, None, :, :]) ** 2).sum(axis=-1)
    mat = Image.fromarray(ids[d2.argmin(axis=-1)].astype(np.uint8), 'L')
    mat = mat.resize(im.size, Image.Resampling.NEAREST)
    arr = np.asarray(mat).copy()
    arr[np.asarray(im.getchannel('A')) < 128] = 0
    return Image.fromarray(arr, 'L'), {name: int((i + 1) * 9) for i, (name, _) in enumerate(roles)}


def local_depth_normal(im, style, blur_px, strength):
    """确定性高度代理：亮度→高度，正交俯角→相机深度，亮度梯度→伪法线。

    这不是单目深度网络，也不是几何真值；只保证同输入同输出、零显存、可批产。
    """
    rgba = np.asarray(im, dtype=np.float32) / 255.0
    alpha = np.asarray(im.getchannel('A'), dtype=np.uint8)
    valid = alpha > 8
    rgb = rgba[:, :, :3]
    luma = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]

    # 背景填中值后再模糊，避免透明区颜色污染边缘
    med = float(np.percentile(luma[valid], 50)) if valid.any() else 0.0
    filled = luma.copy()
    filled[~valid] = med
    blurred = np.asarray(
        Image.fromarray(np.clip(filled * 255, 0, 255).astype(np.uint8), 'L')
        .filter(ImageFilter.GaussianBlur(radius=blur_px)), dtype=np.float32
    ) / 255.0
    lo, hi = np.percentile(blurred[valid], [2, 98]) if valid.any() else (0.0, 1.0)
    h = np.clip((blurred - lo) / max(hi - lo, 1e-6), 0.0, 1.0)

    # 正交相机：屏幕上=远(Z 大)，亮度高=顶面高(Y 大)；d = Z*cos(p) - Y*sin(p)
    pitch = math.radians(float(style['camera']['eulerDeg']['x']))
    sy = np.linspace(0.0, 1.0, im.height, dtype=np.float32)[:, None]
    d = math.cos(pitch) * (1.0 - sy) - math.sin(pitch) * h
    dlo, dhi = np.percentile(d[valid], [1, 99]) if valid.any() else (0.0, 1.0)
    dn = np.clip((d - dlo) / max(dhi - dlo, 1e-6), 0.0, 1.0)
    depth_arr = np.where(valid, np.rint((1.0 - dn) * 255), 0).astype(np.uint8)  # 近白远黑
    depth = Image.fromarray(depth_arr, 'L')

    # Sobel 近似（中心差分），平顶面 N=(0,1,0) → RGB=(128,255,128)
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    nx, ny, nz = -gx * float(strength), np.ones_like(h), gy * float(strength)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    n = np.stack([nx * inv, ny * inv, nz * inv], axis=-1)
    nrgba = np.clip(np.rint((n * 0.5 + 0.5) * 255), 0, 255).astype(np.uint8)
    nrgba[~valid] = (128, 128, 128)  # 遮罩外法线未定义，显式标记为中性
    normal = Image.fromarray(nrgba, 'RGB')

    extra = {
        'alphaCoverage': round(float((alpha > 0).mean()), 5),
        'alphaHard': round(float((alpha == 255).mean()), 5),
        'alphaPartial': round(float(((alpha > 0) & (alpha < 255)).mean()), 5),
        'pitchDeg': float(style['camera']['eulerDeg']['x']),
        'blurPx': float(blur_px), 'normalStrength': float(strength),
    }
    return depth, normal, extra


def comfy_depth_normal(src, server, out_dir, base, timeout, poll):
    """原 ComfyUI 路径：超时/报错直接失败，绝不写出空通道。"""
    up = subprocess.run([
        'curl.exe', '-sS', '-F', 'image=@' + src + ';type=image/png', '-F', 'overwrite=true',
        server + '/upload/image'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120)
    if up.returncode != 0:
        raise SystemExit('[upload] ' + (up.stderr or '')[-500:])
    name = json.loads(up.stdout).get('name')
    if not name:
        raise SystemExit('[upload] 未返回 image name')
    print('[upload]', name, flush=True)

    wf = {
        '1': {'class_type': 'LoadImage', 'inputs': {'image': name}},
        '2': {'class_type': 'DepthAnythingV2Preprocessor', 'inputs': {'image': ['1', 0]}},
        '3': {'class_type': 'SaveImage', 'inputs': {'images': ['2', 0], 'filename_prefix': 'silicon_depth_' + base}},
        '4': {'class_type': 'DSINE-NormalMapPreprocessor', 'inputs': {'image': ['1', 0]}},
        '5': {'class_type': 'SaveImage', 'inputs': {'images': ['4', 0], 'filename_prefix': 'silicon_normal_' + base}},
    }
    r = http_json(server + '/prompt', {'prompt': wf, 'client_id': uuid.uuid4().hex}, timeout=60)
    if 'prompt_id' not in r:
        raise SystemExit('[prompt] ' + json.dumps(r, ensure_ascii=False)[:600])
    pid = r['prompt_id']
    print('[prompt]', pid, 'timeout', timeout, 's', flush=True)

    deadline = time.time() + float(timeout)
    while time.time() < deadline:
        time.sleep(float(poll))
        h = http_json(server + '/history/' + pid, timeout=20)
        if pid not in h:
            continue
        entry = h[pid]
        st = entry.get('status') or {}
        if st.get('status_str') == 'error' or not st.get('completed', True):
            raise SystemExit('[comfy] 节点失败: ' + json.dumps(st.get('messages', []), ensure_ascii=False)[:1200])
        found = []
        for node in (entry.get('outputs') or {}).values():
            found.extend(node.get('images', []))
        if not found:
            raise SystemExit('[comfy] 完成但无图片输出: ' + json.dumps(entry, ensure_ascii=False)[:600])
        out = {}
        for imeta in found:
            fn = imeta['filename']
            kind = 'depth' if 'depth' in fn else ('normal' if 'normal' in fn else 'other')
            if kind not in ('depth', 'normal') or kind in out:
                continue
            q = urllib.parse.urlencode({'filename': fn, 'subfolder': imeta.get('subfolder', ''),
                                        'type': imeta.get('type', 'output')})
            data = urllib.request.urlopen(server + '/view?' + q, timeout=120).read()
            path = os.path.join(out_dir, base + '.' + kind + '.png')
            open(path, 'wb').write(data)
            out[kind] = Image.open(path).convert('RGB' if kind == 'normal' else 'L')
            print('[save]', path, len(data), flush=True)
        if set(out) >= {'depth', 'normal'}:
            return out, {'promptId': pid, 'seconds': round(time.time() - (deadline - float(timeout)), 1),
                         'workflow': 'DepthAnythingV2Preprocessor + DSINE-NormalMapPreprocessor'}
    raise SystemExit('[comfy] 超时 %ss，prompt_id=%s 未完成；不生成空通道 QC' % (timeout, pid))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--image', required=True)
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--style', default=os.path.join(UGC, 'style.json'))
    ap.add_argument('--server', default='http://127.0.0.1:8188')
    ap.add_argument('--mode', choices=['local', 'comfy'], default='local')
    ap.add_argument('--timeout', type=int, default=2700, help='comfy 模式轮询上限秒，默认 2700（旧版仅 360）')
    ap.add_argument('--poll', type=int, default=5)
    ap.add_argument('--blur', type=float, default=2.0, help='local 高度代理高斯半径')
    ap.add_argument('--normal-strength', type=float, default=6.0, help='local 伪法线梯度增益')
    ap.add_argument('--allow-busy-queue', action='store_true', help='comfy 队列忙时仍强制提交')
    args = ap.parse_args()

    style = json.load(open(args.style, encoding='utf-8'))
    os.makedirs(args.out_dir, exist_ok=True)
    src = os.path.abspath(args.image)
    base = os.path.splitext(os.path.basename(src))[0]
    im, native = prepare_image(src, style)

    mask = mask_candidate(im)
    material, role_ids = material_candidate(im, style)
    if args.mode == 'local':
        depth, normal, extra = local_depth_normal(im, style, args.blur, args.normal_strength)
        provenance = {
            'used': False, 'reason': 'local deterministic candidate; no queue / no VRAM',
            'depth': 'luma-height + orthographic projection from style.camera.eulerDeg.x',
            'normal': 'Sobel gradient of luma-height proxy; screen-space-like, NOT world gbuffer',
            'toolVersion': TOOL_VERSION,
        }
    else:
        q = http_json(args.server + '/queue', timeout=20)
        busy = len(q.get('queue_running') or []) + len(q.get('queue_pending') or [])
        if busy and not args.allow_busy_queue:
            raise SystemExit('[comfy] 队列忙（running/pending=%d），拒绝排队；'
                             '改用 --mode local 或显式 --allow-busy-queue' % busy)
        got, comfy_meta = comfy_depth_normal(src, args.server, args.out_dir, base, args.timeout, args.poll)
        depth, normal = got['depth'], got['normal']
        extra = {'comfy': comfy_meta}
        provenance = {
            'used': True, 'reason': 'single-image monocular estimators',
            'depth': 'ComfyUI DepthAnythingV2Preprocessor (vitl)',
            'normal': 'ComfyUI DSINE-NormalMapPreprocessor',
        }

    outputs = {
        'mask': os.path.join(args.out_dir, base + '.mask.png'),
        'depth': os.path.join(args.out_dir, base + '.depth.png'),
        'normal': os.path.join(args.out_dir, base + '.normal.png'),
        'material': os.path.join(args.out_dir, base + '.material.png'),
    }
    for key, img in [('mask', mask), ('depth', depth), ('normal', normal), ('material', material)]:
        img.save(outputs[key])

    qc = {
        'schema': SCHEMA,
        'tool': 'silicon_channels.py', 'toolVersion': TOOL_VERSION,
        'generatedAt': datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(timespec='seconds'),
        'source': {
            'file': os.path.basename(src), 'path': src,
            'sha256': sha256_file(src), 'sizeBytes': os.path.getsize(src),
            'nativeSize': list(native),
        },
        'channels': {k: os.path.basename(v) for k, v in outputs.items()},
        'channelModes': {'mask': 'L', 'depth': depth.mode, 'normal': normal.mode, 'material': 'L'},
        'size': [im.width, im.height],
        'cameraDigest': style['camera']['digest'],
        'provenance': provenance,
        'materialRoleIds': role_ids,
        'stats': {
            'mask': u8_stats(np.asarray(mask)),
            'depth': u8_stats(np.asarray(depth.convert('L'))),
            'normal': {'R': u8_stats(np.asarray(normal)[:, :, 0]),
                       'G': u8_stats(np.asarray(normal)[:, :, 1]),
                       'B': u8_stats(np.asarray(normal)[:, :, 2])},
            'material': u8_stats(np.asarray(material)),
            **extra,
        },
        'verdict': 'CANDIDATE',
        'gbufferTruth': False,
        'gates': {'G3': 'NOT ASSESSED（非 gbuffer 真值）', 'G4': 'NOT ASSESSED'},
        'note': 'depth/normal 为单张 RGBA 的确定性近似或单目估计，material 为色板角色最近色候选；'
                '不得作为 G3/G4 的几何真值。真值须走 tools/voxel-gbuffer.mjs (flux.gbuffer/1)。',
        'unverified': [
            '未与 voxel-gbuffer 真值逐像素比对（无对应草模/机位参数）',
            '未验证 IoU>=0.90 / bakedLightContrast<=0.30（需 align.py 另行执行）',
            '法线未验证正交 55/25 世界坐标系朝向；深度无真实米制标定',
        ],
    }
    qc_path = os.path.join(args.out_dir, base + '.channels.qc.json')
    with open(qc_path, 'w', encoding='utf-8') as f:
        json.dump(qc, f, ensure_ascii=False, indent=2)
    print('[qc]', qc_path, flush=True)
    print('[done] mode=%s channels=%s' % (args.mode, ','.join(sorted(outputs))), flush=True)


if __name__ == '__main__':
    main()

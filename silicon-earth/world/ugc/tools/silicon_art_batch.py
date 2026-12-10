#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""silicon_art_batch.py — 硅基世界 UGC 本地批产入口。

spec(style.json + art-jobs-v1.json) -> 锁定机位/色板/负面词 -> ComfyUI -> manifest。
不覆盖机位、PPU、色板；不生成 World/Adoption；产物只是候选 albedo，必须再过 G3/G4/G5。

用法：
  python tools/silicon_art_batch.py --dry-run
  python tools/silicon_art_batch.py --only bld-repair-01 --limit 1
  python tools/silicon_art_batch.py --jobs art-jobs-v1.json --out subsidiaries/media/silicon-art/r1
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # world/ugc
ID_RE = re.compile(r'^[a-z][a-z0-9-]{2,47}$')


def load_json(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def sha256_text(s):
    return 'sha256:' + hashlib.sha256(s.encode('utf-8')).hexdigest()


def http_json(url, payload=None, timeout=60):
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def build_workflow(style, positive, negative, seed, prefix):
    lb = style['localBatch']
    nodes = {
        '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': lb['checkpoint']}},
        '2': {'class_type': 'CLIPTextEncode', 'inputs': {'text': positive, 'clip': ['1', 1]}},
        '3': {'class_type': 'CLIPTextEncode', 'inputs': {'text': negative, 'clip': ['1', 1]}},
        '4': {'class_type': 'EmptyLatentImage', 'inputs': {
            'width': style['raster']['pxPerBlock'], 'height': style['raster']['pxPerBlock'], 'batch_size': 1}},
        '5': {'class_type': 'KSampler', 'inputs': {
            'seed': int(seed), 'steps': int(lb['steps']), 'cfg': float(lb['cfg']),
            'sampler_name': lb['sampler'], 'scheduler': lb['scheduler'],
            'model': ['1', 0], 'positive': ['2', 0], 'negative': ['3', 0],
            'latent_image': ['4', 0], 'denoise': 1.0}},
        '6': {'class_type': 'VAEDecode', 'inputs': {'samples': ['5', 0], 'vae': ['1', 2]}},
        '7': {'class_type': 'SaveImage', 'inputs': {'images': ['6', 0], 'filename_prefix': prefix}},
    }
    return nodes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jobs', default=os.path.join(ROOT, 'art-jobs-v1.json'))
    ap.add_argument('--style', default=os.path.join(ROOT, 'style.json'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'media', 'silicon-art', 'r1'))
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--only', default='')
    ap.add_argument('--seeds', default='')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--server', default='')
    ap.add_argument('--min-free-mb', type=int, default=-1)  # -1 = 用 style 默认值
    args = ap.parse_args()

    style = load_json(args.style)
    jobs_doc = load_json(args.jobs)
    server = args.server or style['localBatch']['server']
    min_free = args.min_free_mb if args.min_free_mb >= 0 else int(style['localBatch']['minFreeVramMb'])
    skip_bytes = int(style['localBatch']['skipMinBytes'])

    # 1) 权威契约核对：机位/像素不得被 style 悄悄改掉
    authority = os.path.join(ROOT, '..', '..', 'silicon-earth', 'CONTRACTS', 'art-world-v1.json')
    canon = load_json(authority)
    for key, val in [
        ('camera.eulerDeg.x', canon['camera']['eulerDeg']['x']),
        ('camera.eulerDeg.y', canon['camera']['eulerDeg']['y']),
        ('camera.orthographicSize', canon['camera']['orthographicSize']),
        ('camera.distanceM', canon['camera']['distanceM']),
        ('raster.pxPerM', canon['raster']['pxPerM']),
        ('raster.ppu', canon['raster']['ppu']),
    ]:
        cur = style
        for part in key.split('.'):
            cur = cur[part] if part in cur else None
            if cur is None:
                break
        if cur != val:
            raise SystemExit(f'[style] {key}={cur!r} 与权威契约 {val!r} 冲突，拒绝批量生成')
    if style['camera']['digest'] != 'sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a':
        raise SystemExit('[style] cameraDigest 与已过闸样板不一致，拒绝批量生成')

    jobs = list(jobs_doc.get('jobs', []))
    if args.only:
        jobs = [j for j in jobs if j['id'] == args.only]
    if args.seeds:
        only = {int(x) for x in args.seeds.split(',') if x.strip()}
        for j in jobs:
            j['seeds'] = [s for s in j.get('seeds', []) if int(s) in only]
        jobs = [j for j in jobs if j.get('seeds')]
    if args.limit:
        jobs = jobs[:args.limit]
    if not jobs:
        raise SystemExit('[jobs] 没有匹配作业')

    # 2) 作业校验 + 提示词组装
    prepared = []
    for j in jobs:
        jid = j.get('id', '')
        if not ID_RE.match(jid):
            raise SystemExit(f'[jobs] 非法 id: {jid!r}')
        if not j.get('subject', '').strip():
            raise SystemExit(f'[jobs] {jid} 缺 subject')
        for locked in ('pitchDeg', 'yawDeg', 'pxm', 'ppu', 'orthoSizeM', 'cameraDigest'):
            if locked in j:
                raise SystemExit(f'[jobs] {jid} 不得覆盖锁定字段 {locked}')
        footprint = j.get('footprintM') or [1, 1]
        scale_phrase = ('single modular asset, footprint %.2f m by %.2f m at %d px per metre, '
                        'no ground plane, no scenery') % (
                            float(footprint[0]), float(footprint[1]), style['raster']['pxPerM'])
        positive = '. '.join([
            style['prompt']['stylePrefix'].rstrip('.'),
            j['subject'].strip().rstrip('.'),
            style['camera']['phrase'].rstrip('.'),
            scale_phrase.rstrip('.'),
            ('visual memory hook: ' + j['memoryHook']).rstrip('.'),
            style['prompt']['styleSuffix'].rstrip('.'),
        ]) + '.'
        negative = style['prompt']['negative']
        for seed in j.get('seeds', [42]):
            name = f'{jid}-p55-x96-s{int(seed)}.png'
            out = os.path.join(args.out, name)
            prepared.append({
                'id': jid, 'kind': j.get('kind', ''), 'seed': int(seed),
                'positive': positive, 'negative': negative, 'out': out,
                'digest': sha256_text(positive + '\n' + negative),
            })

    print(f'[style] {os.path.basename(args.style)} | {os.path.basename(args.jobs)} | jobs={len(jobs)} renders={len(prepared)}', flush=True)
    if args.dry_run:
        for p in prepared:
            print('\n---', p['id'], 'seed', p['seed'], '---')
            print('OUT:', p['out'])
            print('POSITIVE:', p['positive'])
            print('NEGATIVE:', p['negative'])
            print('PROMPT_DIGEST:', p['digest'])
        print('\n[dry-run] 未调用 GPU，未写文件。')
        return

    os.makedirs(args.out, exist_ok=True)
    lock = os.path.join(args.out, '.silicon-art-batch.lock')
    if os.path.exists(lock) and not args.force:
        raise SystemExit(f'[lock] 已有批在跑：{lock}（确认无进程后加 --force）')
    with open(lock, 'w', encoding='utf-8') as f:
        f.write(str(os.getpid()))

    manifest = os.path.join(args.out, 'manifest.jsonl')
    style_hash = sha256_text(open(args.style, encoding='utf-8').read())
    try:
        stats = http_json(server + '/system_stats', timeout=10)
        dev = (stats.get('devices') or [{}])[0]
        free_mb = round(dev.get('vram_free', 0) / 1048576)
        print(f'[gpu] free={free_mb}MB / total={round(dev.get("vram_total",0)/1048576)}MB', flush=True)
        if min_free > 0 and free_mb < min_free:
            raise SystemExit(f'[gpu] 空闲显存 {free_mb}MB < {min_free}MB，拒绝开批')
        for i, p in enumerate(prepared, 1):
            if os.path.exists(p['out']) and os.path.getsize(p['out']) >= skip_bytes:
                print(f'[{i}/{len(prepared)}] SKIP {p["id"]} s{p["seed"]}', flush=True)
                continue
            wf = build_workflow(style, p['positive'], p['negative'], p['seed'],
                                f'silicon_{p["id"]}_s{p["seed"]}')
            t0 = time.time()
            cid = uuid.uuid4().hex
            r = http_json(server + '/prompt', {'prompt': wf, 'client_id': cid}, timeout=60)
            pid = r.get('prompt_id')
            if not pid:
                print(f'[{i}/{len(prepared)}] SUBMIT-FAIL {p["id"]} {r}', flush=True)
                continue
            img = None
            for tick in range(360):
                time.sleep(2)
                try:
                    h = http_json(server + '/history/' + pid, timeout=20)
                except Exception:
                    continue
                if pid in h:
                    for node in (h[pid].get('outputs') or {}).values():
                        for im in node.get('images', []):
                            img = im
                    break
                if tick % 15 == 0:
                    print(f'  ... {p["id"]} s{p["seed"]} running {tick*2}s', flush=True)
            if not img:
                print(f'[{i}/{len(prepared)}] TIMEOUT {p["id"]}', flush=True)
                continue
            q = urllib.parse.urlencode({'filename': img['filename'],
                                        'subfolder': img.get('subfolder', ''),
                                        'type': img.get('type', 'output')})
            data = urllib.request.urlopen(server + '/view?' + q, timeout=120).read()
            with open(p['out'], 'wb') as f:
                f.write(data)
            rec = {
                'schema': 'flux.silicon-art-render/1', 'assetId': p['id'], 'kind': p['kind'],
                'seed': p['seed'], 'promptDigest': p['digest'], 'styleDigest': style_hash,
                'cameraDigest': style['camera']['digest'], 'checkpoint': style['localBatch']['checkpoint'],
                'bytes': len(data), 'seconds': round(time.time() - t0, 1),
                'taskId': pid, 'createdAt': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
                'file': os.path.basename(p['out']),
                'stage': 'candidate-albedo', 'adopted': False,
            }
            with open(manifest, 'a', encoding='utf-8') as f:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
            print(f'[{i}/{len(prepared)}] OK {p["id"]} s{p["seed"]} {len(data)//1024}KB {rec["seconds"]}s', flush=True)
    finally:
        try:
            os.remove(lock)
        except OSError:
            pass
    print('[batch] done', flush=True)


if __name__ == '__main__':
    main()

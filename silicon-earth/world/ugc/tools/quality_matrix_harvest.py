#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""quality_matrix_harvest.py — 矩阵产物收割：把 ComfyUI output 里 QM-* 图收回 results/，
按 matrix.jsonl 的 prefix 匹配，更新 status。同时按 EVALUATION-Rubric 做机械预检（尺寸/色数/近黑比）
写进 harvest.jsonl 供后续盲评。长驻循环，每 20s 一跳。"""
import json, os, shutil, time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
BASE = os.path.join(REPO, 'world', 'ugc', 'media', 'silicon-art', 'quality-matrix')
RESULTS = os.path.join(BASE, 'results')
MATRIX = os.path.join(BASE, 'matrix.jsonl')
HARVEST = os.path.join(BASE, 'harvest.jsonl')
COMFY_OUT = r'D:\ComfyUI\ComfyUI\output'


def read_jsonl(p):
    if not os.path.exists(p):
        return []
    return [json.loads(l) for l in open(p, encoding='utf-8-sig') if l.strip()]


def write_jsonl(p, rows):
    with open(p, 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


def mechanical_check(path):
    """机械预检：返回 dict（不判 PASS，只给盲评提供数字）。"""
    try:
        from PIL import Image
        import numpy as np
        im = Image.open(path).convert('RGB')
        a = np.asarray(im, dtype=np.float32)
        lum = a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114
        dark = float((lum < 32).mean())
        colors = len({tuple(px) for px in a.reshape(-1, 3)[::97]})  # 抽样色数
        sat = float((a.max(2) - a.min(2)).mean())
        return {'size': list(im.size), 'dark_ratio': round(dark, 4),
                'sampled_colors': colors, 'mean_sat': round(sat, 1)}
    except Exception as e:
        return {'err': str(e)[:120]}


def reap_once():
    rows = read_jsonl(MATRIX)
    pref_map = {r['prefix']: r for r in rows}
    harvested = {h.get('prefix') for h in read_jsonl(HARVEST)}
    os.makedirs(RESULTS, exist_ok=True)
    new = []
    if not os.path.isdir(COMFY_OUT):
        return 0
    for n in os.listdir(COMFY_OUT):
        if not n.lower().endswith('.png'):
            continue
        for pref, r in pref_map.items():
            if n.startswith(pref) and r['id'] not in harvested:
                src = os.path.join(COMFY_OUT, n)
                dst = os.path.join(RESULTS, n)
                if not os.path.exists(dst):
                    shutil.copyfile(src, dst)
                chk = mechanical_check(dst)
                rec = {'prefix': pref, 'id': r['id'], 'group': r['group'],
                       'model': r['model'], 'steps': r['steps'], 'cfg': r['cfg'],
                       'sampler': r['sampler'], 'shift': r['shift'], 'res': r['res'],
                       'seed': r['seed'], 'plain': r['plain'], 'upscale': r['upscale'],
                       'file': n, 'bytes': os.stat(dst).st_size, 'check': chk,
                       'ts': time.strftime('%Y-%m-%dT%H:%M:%S')}
                new.append(rec)
                # 更新 matrix 状态
                r['status'] = 'harvested'
                r['file'] = os.path.join(RESULTS, n)
                break
    if new:
        hs = read_jsonl(HARVEST) + new
        write_jsonl(HARVEST, hs)
        write_jsonl(MATRIX, rows)
        for rec in new:
            print('HARVEST', rec['id'], rec['file'], rec['check'], flush=True)
    return len(new)


def main():
    print('MATRIX-HARVEST start', time.strftime('%Y-%m-%d %H:%M:%S'), flush=True)
    while True:
        try:
            reap_once()
        except Exception as e:
            print('ERR', str(e)[:200], flush=True)
        time.sleep(20)


if __name__ == '__main__':
    main()

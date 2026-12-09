#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""quality_matrix.py — 穷举本地出图质量测试矩阵生成器（用户全权授权 2026-12-06）。

把每个测试变体生成为独立 wf json + 一条 matrix.jsonl 记录（含参数与假设），
再逐条 --enqueue 进 comfy_arbiter 串行执行；仲裁器保证不抢卡、空缺自动补位。

测试轴（基于 2026-12-06 实测资产盘点）：
  A 采样参数：steps(2/4/8) x cfg(1.0/2.0) x sampler(euler/dpmpp_2m) x shift(2/3/5)
  B 模型对比：qwen2512 / qwen2.1turbo / krea2
  C 分辨率：1024 / 1280 / 1536
  D 去地面投影：带地面 vs neutral 纯底
  E 真实超分：4x-UltraSharp / RealESRGAN（出图后处理节点链）
  F 多 seed 稳定性

用法：
  python quality_matrix.py --build     # 生成所有 wf 与 matrix.jsonl
  python quality_matrix.py --enqueue   # 把 matrix 里 status=pending 的入队
  python quality_matrix.py --report    # 打印矩阵概览
"""
from __future__ import annotations

import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
# tools 在 world/ugc/tools 下，仓库根需向上三层
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(REPO, 'world', 'ugc', 'media', 'silicon-art', 'quality-matrix')
WF_DIR = os.path.join(OUT, 'wf')
MATRIX = os.path.join(OUT, 'matrix.jsonl')

# 用户定稿的手绘卡通写实提示词（与 QWEN-HANDPAINTED-PROMPT-v1.md 同步）
POS = (
    "hand-painted cartoon-realistic game concept art, one isolated modular repair garage exterior, "
    "single standalone building, whole structure visible, three-quarter aerial view, centered, "
    "grounded on a short heavy base, simple grounded volumes, right-angle blocks with large chamfered corners, "
    "eave cap lips, corner armour pieces, panel seams, exposed rivets, short sturdy masses with a weighted base, "
    "parts connected by overlap and anchor logic, no floating or intersecting pieces, "
    "limited low-saturation palette: desaturated grey-green wall panels dominant, warm orange used only as small accent, "
    "warm concrete grey as structural trim, deep brown and dark rust for metal and shadow areas; muted colours, "
    "form built from large flat colour blocks, three clear value zones per mass: light face, mid face, dark face; "
    "transitions by stacked colour blocks, never soft gradient or airbrush blur; shadows are structural self-shadow "
    "and contact AO in seams only, NO external cast sun shadow on the ground, no baked daylight, "
    "thick hand-painted game illustration, layered impasto and flat fill combined; large faces laid with soft-edge flat brush, "
    "visible brush marks and slight paint overlap, paint never smoothed flat, each face keeps 2-3 value blocks following the form; "
    "outer silhouette and chamfer edges closed with confident hard brush strokes, inner structure lines obey the light and dark zones; "
    "flat brush dry-texture for concrete grain, smooth metal with strokes along structure direction, "
    "fabric with wrinkle-following weave strokes, plants as simple point clusters, "
    "distinct clean material zones of painted wall panel and bare concrete trim and dark metal fittings, "
    "wear rust and moss only in bottom edges corners seams friction points, broad flat patches, bright and clean overall"
)
NEG = (
    "smooth 3D gradient, plastic specular highlight, even noise grain, scattered white dots, photo texture, "
    "photorealistic micro-detail, hard-outlined thin lines everywhere, digital smudge, soft gradient blur, "
    "airbrushed, waxy, neon, cyberpunk saturation, pure cyan band, cool grey cast, text, letters, logo, "
    "watermark, IP characters, wooden stalls, pottery, bread, gable roof, near-black, gloomy, clutter, "
    "grime fog, flat vector, cartoon chibi, multiple buildings, interior cutaway, "
    "long external sun shadow, cast shadow on ground"
)
POS_PLAIN = POS.replace(
    "grounded on a short heavy base",
    "presented on a clean neutral flat studio background, no ground plane, no shadow catcher"
)

# 三个模型配方（实测资产）
MODELS = {
    'qwen2512': dict(
        unet='qwen_image_2512_fp8_e4m3fn.safetensors',
        lora='Wuli-Qwen-Image-2512-Turbo-LoRA-2steps-V1.0-bf16.safetensors',
        clip='qwen_2.5_vl_7b_fp8_scaled.safetensors', clip_type='qwen_image',
        vae='qwen_image_vae.safetensors', latent='EmptySD3LatentImage',
        lora_node=True, shift=3.0),
    'qwen21t': dict(
        unet='qwen_image_2.1_turbo_int8_convrot.safetensors',
        lora='qwen_image_2.1_turbo_lora_avg_rank_178_bf16.safetensors',
        clip='qwen_2.5_vl_7b_fp8_scaled.safetensors', clip_type='qwen_image',
        vae='qwen_image_2.1_vae_bf16.safetensors', latent='EmptySD3LatentImage',
        lora_node=True, shift=3.0),
    'krea2': dict(
        unet='krea2_turbo_fp8_scaled.safetensors',
        lora=None, clip='qwen_2.5_vl_7b_fp8_scaled.safetensors', clip_type='qwen_image',
        vae='qwen_image_vae.safetensors', latent='EmptySD3LatentImage',
        lora_node=False, shift=3.0),
}


def build_wf(model_key, steps=2, cfg=1.0, sampler='euler', shift=3.0,
             res=1024, seed=42, plain=False, upscale=None, prompt=None):
    m = MODELS[model_key]
    # 固定分段编号，避免 LoRA 有无导致的撞号（1-3 loader / 20 latent / 21-22 text /
    # 30-32 model chain / 40 sampler / 50 decode / 60-61 upscale / 90 save）
    wf = {
        '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': m['unet'], 'weight_dtype': 'default'}},
        '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': m['clip'], 'type': m['clip_type'], 'device': 'default'}},
        '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': m['vae']}},
        '20': {'class_type': m['latent'], 'inputs': {'width': res, 'height': res, 'batch_size': 1}},
        '21': {'class_type': 'CLIPTextEncode', 'inputs': {'text': (prompt or (POS_PLAIN if plain else POS)), 'clip': ['2', 0]}},
        '22': {'class_type': 'CLIPTextEncode', 'inputs': {'text': NEG, 'clip': ['2', 0]}},
    }
    # 模型链：UNET -> (可选 LoRA) -> AuraFlow
    prev = ['1', 0]
    if m['lora_node'] and m['lora']:
        wf['30'] = {'class_type': 'LoraLoaderModelOnly',
                    'inputs': {'lora_name': m['lora'], 'strength_model': 1.0, 'model': prev}}
        prev = ['30', 0]
    wf['31'] = {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'shift': shift, 'model': prev}}
    wf['40'] = {'class_type': 'KSampler', 'inputs': {
        'model': ['31', 0], 'seed': int(seed), 'steps': int(steps), 'cfg': float(cfg),
        'sampler_name': sampler, 'scheduler': 'simple', 'denoise': 1.0,
        'positive': ['21', 0], 'negative': ['22', 0], 'latent_image': ['20', 0]}}
    wf['50'] = {'class_type': 'VAEDecode', 'inputs': {'samples': ['40', 0], 'vae': ['3', 0]}}
    img_ref = ['50', 0]
    # 真实超分节点链（可选）
    if upscale:
        wf['60'] = {'class_type': 'UpscaleModelLoader', 'inputs': {'model_name': upscale}}
        wf['61'] = {'class_type': 'ImageUpscaleWithModel',
                    'inputs': {'upscale_model': ['60', 0], 'image': ['50', 0]}}
        img_ref = ['61', 0]
    wf['90'] = {'class_type': 'SaveImage', 'inputs': {'images': img_ref, 'filename_prefix': 'QM-TMP'}}
    return wf


def all_variants():
    v = []
    # A组：Qwen2512 参数扫描（固定 seed/prompt，隔离单变量）
    for steps, cfg in [(2, 1.0), (4, 1.0), (4, 2.0), (8, 1.0), (8, 3.5)]:
        for sampler in ['euler', 'dpmpp_2m']:
            v.append(dict(group='A-sampling', model='qwen2512', steps=steps, cfg=cfg,
                          sampler=sampler, shift=3.0, res=1024, seed=253101, plain=False, upscale=None,
                          hypothesis='steps/cfg/sampler 对厚涂笔触与色块分区的影响'))
    # shift 扫描
    for shift in [2.0, 4.0, 5.0]:
        v.append(dict(group='A-shift', model='qwen2512', steps=4, cfg=1.0, sampler='euler',
                      shift=shift, res=1024, seed=253101, plain=False, upscale=None,
                      hypothesis='AuraFlow shift 对对比度/明度的影响'))
    # B组：模型对比（同 prompt/seed/参数）
    for model in ['qwen2512', 'qwen21t', 'krea2']:
        for steps, cfg in [(2, 1.0), (4, 1.0)]:
            v.append(dict(group='B-model', model=model, steps=steps, cfg=cfg, sampler='euler',
                          shift=3.0, res=1024, seed=253101, plain=False, upscale=None,
                          hypothesis='不同底模在手绘卡通写实设定下的质感差异'))
    # C组：分辨率
    for res in [896, 1152, 1280, 1536]:
        v.append(dict(group='C-resolution', model='qwen2512', steps=4, cfg=1.0, sampler='euler',
                      shift=3.0, res=res, seed=253101, plain=False, upscale=None,
                      hypothesis='分辨率对细节密度与笔触可读性的影响（16GB 卡上限）'))
    # D组：去地面投影（纯底）
    for model in ['qwen2512', 'qwen21t', 'krea2']:
        v.append(dict(group='D-plainbg', model=model, steps=4, cfg=1.0, sampler='euler',
                      shift=3.0, res=1024, seed=253101, plain=True, upscale=None,
                      hypothesis='neutral 纯底能否消除外部地面投影'))
    # E组：真实超分（对最佳候选参数出图后 4x）
    for upscale in ['4x-UltraSharp.pth', 'RealESRGAN_x4plus.pth']:
        v.append(dict(group='E-upscale', model='qwen2512', steps=4, cfg=1.0, sampler='euler',
                      shift=3.0, res=1024, seed=253101, plain=True, upscale=upscale,
                      hypothesis='真实 4x 超分放大笔触细节的效果'))
    # F组：多 seed 稳定性（对最终强候选参数）
    for seed in [253103, 253104, 253105, 253106]:
        v.append(dict(group='F-seeds', model='qwen2512', steps=4, cfg=1.0, sampler='euler',
                      shift=3.0, res=1024, seed=seed, plain=True, upscale=None,
                      hypothesis='强候选参数在不同 seed 下的稳定性'))
    # 编号与前缀
    for i, x in enumerate(v):
        x['id'] = 'QM-%03d' % (i + 1)
        x['prefix'] = x['id']
        x['status'] = 'pending'
    return v


def read_matrix():
    if not os.path.exists(MATRIX):
        return []
    out = []
    for ln in open(MATRIX, encoding='utf-8-sig'):
        ln = ln.strip()
        if ln:
            try:
                out.append(json.loads(ln))
            except Exception:
                pass
    return out


def write_matrix(rows):
    os.makedirs(OUT, exist_ok=True)
    with open(MATRIX, 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--build', action='store_true')
    ap.add_argument('--enqueue', action='store_true')
    ap.add_argument('--report', action='store_true')
    a = ap.parse_args()

    if a.build:
        os.makedirs(WF_DIR, exist_ok=True)
        rows = all_variants()
        for r in rows:
            wf = build_wf(r['model'], r['steps'], r['cfg'], r['sampler'], r['shift'],
                          r['res'], r['seed'], r['plain'], r['upscale'])
            wp = os.path.join(WF_DIR, r['id'] + '.json')
            with open(wp, 'w', encoding='utf-8') as f:
                json.dump(wf, f, ensure_ascii=False, indent=1)
            r['wf'] = wp
            save_node = [n for n, d in wf.items() if d.get('class_type') == 'SaveImage'][0]
            wf[save_node]['inputs']['filename_prefix'] = r['prefix']
            with open(wp, 'w', encoding='utf-8') as f:
                json.dump(wf, f, ensure_ascii=False, indent=1)
        write_matrix(rows)
        print('BUILT %d variants -> %s' % (len(rows), MATRIX))

    if a.report:
        rows = read_matrix()
        groups = {}
        for r in rows:
            groups[r['group']] = groups.get(r['group'], 0) + 1
        print('MATRIX %d variants' % len(rows))
        for g, c in groups.items():
            print('  %-16s %d' % (g, c))
        for r in rows:
            print('  %s %-16s %-10s s=%-2d cfg=%-3s %-9s shift=%-3s res=%-4d seed=%-6d %s' % (
                r['id'], r['group'], r['model'], r['steps'], r['cfg'], r['sampler'],
                r['shift'], r['res'], r['seed'], 'PLAIN' if r['plain'] else ''))

    if a.enqueue:
        import subprocess
        import sys
        rows = read_matrix()
        arb = os.path.join(REPO, 'Tools', 'fleet', 'comfy_arbiter.py')
        outdir = os.path.join(OUT, 'results')
        for r in rows:
            if r['status'] != 'pending':
                continue
            prio = 100 - int(r['id'][3:])
            cmd = [sys.executable, arb, '--enqueue', '--owner', 'quality-matrix',
                   '--key', r['id'].lower(), '--wf', r['wf'], '--prefix', r['prefix'],
                   '--outdir', outdir, '--priority', str(prio)]
            p = subprocess.run(cmd, capture_output=True, text=True)
            if p.returncode == 0 and ('ENQUEUED' in p.stdout or 'DEDUP' in p.stdout):
                r['status'] = 'enqueued'
                print('ENQ', r['id'])
            else:
                print('ENQ-FAIL', r['id'], (p.stdout + p.stderr)[:200])
        write_matrix(rows)


if __name__ == '__main__':
    main()

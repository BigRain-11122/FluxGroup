"""
本地生图（diffusers / SD1.5 / 8GB 显存）—— 单张与批量两种用法

  单张（调提示词用，每次重新加载模型约 20 秒）：
    python gen.py --prompt "..." --out E:/Flux/world/ugc/tmp/sd/x.png [--seed 42] [--steps 28] [--size 768] [--cfg 7]

  批量（只加载一次模型，之后每张 768px 约十秒；提示词来自 asset.prompts.json）：
    python gen.py --batch ../../asset.prompts.json --outdir ../../tmp/sd/r1 [--seeds 42,43]
                  [--only bld-repair-01,prop-lamp-01] [--camera "..."] [--prefix "..."] [--suffix "..."] [--negative "..."]
                  [--size 768] [--steps 28] [--skip-existing] [--dry-run]

解释器固定用 E:/Flux/tools/sd/.venv/Scripts/python.exe（torch CUDA 版）。
  ⚠ 系统 python 与 conda base 里没有 CUDA 版 torch——跑错解释器会直接报「看不到 CUDA」，不会静默退回 CPU 跑几十分钟。

约定：
  - 提示词四段 = subject + stylePrefix + camera + styleSuffix（主体放最前，SD1.5 对靠前的词更敏感）；
    地面类图层（road / terrain / water / decal）用 camera.ground，其余用 camera.object；负面词全表统一
  - 长提示词分段编码（每 75 个 token 一段再拼接）：管线默认截到 77 个 token，后面的约束会整段丢失
  - 固定 seed：同一件资产一次只变一个因素，才知道是哪个改动起了作用
  - 每张图的完整参数写进 PNG 的 parameters 文本块；批目录下 manifest.json 按「同名重生成追加一条」记录
  - VAE 用 fp32 解码：SD1.5 的 fp16 VAE 在部分尺寸下会解出纯黑图，多占约 300MB 显存换稳定
"""
import argparse
import json
import os
import sys
import time

# from_single_file 要从 HF 拉几份配置；huggingface.co 在国内不通，默认走镜像（可用环境变量覆盖）
os.environ.setdefault('HF_ENDPOINT', 'https://hf-mirror.com')

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass

DEFAULT_MODEL = r'E:\Flux\tools\sd\models\v1-5-pruned-emaonly.safetensors'
BATCH_DOC = {}  # 批量模式下缓存提示词集，供读取 model 字段
TI_TOKENS = []  # 负面嵌入的触发词，出图时追加到负面提示词末尾

ap = argparse.ArgumentParser(description='本地生图（SD1.5 系）')
g_single = ap.add_argument_group('单张')
g_single.add_argument('--prompt')
g_single.add_argument('--out')
g_batch = ap.add_argument_group('批量')
g_batch.add_argument('--batch', help='asset.prompts.json 路径')
g_batch.add_argument('--outdir')
g_batch.add_argument('--only', help='只生成这些 id（逗号分隔）')
g_batch.add_argument('--seeds', default='42', help='逗号分隔的种子列表，默认 42')
g_batch.add_argument('--skip-existing', action='store_true', help='输出文件已存在且非空就跳过（断点续跑）')
g_batch.add_argument('--dry-run', action='store_true', help='只打印每张图的正向提示词，不加载模型')
g_over = ap.add_argument_group('覆盖提示词各段（做对照实验用，不改 JSON）')
g_over.add_argument('--camera', help='覆盖 camera.object')
g_over.add_argument('--prefix', help='覆盖 stylePrefix')
g_over.add_argument('--suffix', help='覆盖 styleSuffix')
g_over.add_argument('--negative')
g_gen = ap.add_argument_group('生成参数')
g_gen.add_argument('--seed', type=int, default=42)
g_gen.add_argument('--steps', type=int, default=28)
g_gen.add_argument('--size', type=int, default=768)
g_gen.add_argument('--cfg', type=float, default=7.0)
g_gen.add_argument('--model', default=None,
                   help='权重文件 / 本地 diffusers 目录 / HF 仓库名；缺省读提示词集的 model 字段，再缺省用 SD1.5 原版')
g_ctl = ap.add_argument_group('寻优开关：ControlNet / LoRA / 负面嵌入（一次只换一个变量做对照）')
g_ctl.add_argument('--control', help='单张模式：深度图 PNG（voxel-gbuffer 的 .depth.png）')
g_ctl.add_argument('--control-dir', help='批量模式：深度图目录，按资产 voxel 字段找 <voxel>-p<俯角>-x<密度>.depth.png')
g_ctl.add_argument('--control-pitch', type=float, default=60)
g_ctl.add_argument('--control-pxm', type=float, default=48)
g_ctl.add_argument('--control-strength', type=float, default=0.9)
g_ctl.add_argument('--control-model', default=r'E:\Flux\tools\sd\models\control-sd15-depth')
g_ctl.add_argument('--lora', action='append', help='LoRA 文件或目录[:权重]，可重复；例 E:/lora/a.safetensors:0.8')
g_ctl.add_argument('--ti', help='负面文本嵌入 .pt（如 EasyNegative）')
g_ctl.add_argument('--control-end', type=float, default=1.0, help='ControlNet 只在 0–该值 的步数区间内生效，后段放开补细节')
g_ctl.add_argument('--init-dir', help='批量模式：草模预览图目录，在其基础上重绘（SDEdit），按 <voxel>-p<俯角>-x<密度>.preview.png 找')
g_ctl.add_argument('--init', help='单张模式：初始图，在其基础上重绘')
g_ctl.add_argument('--denoise', type=float, default=0.7, help='重绘强度：0 等于原图，1 等于完全重画')
a = ap.parse_args()


def fail(msg, code=2):
    print('[gen] ' + msg, file=sys.stderr)
    sys.exit(code)


DEFAULT_NEG = ('blurry, low quality, jpeg artifacts, watermark, text, signature, extra limbs, cropped, out of frame, '
               'harsh shadow, warm dusk light, sunset, night, outline, gradient background, people, photo, realistic photograph')
GROUND_LAYERS = {'road', 'terrain', 'water', 'decal'}
BUILDING_LAYERS = {'building', 'foundation', 'attachment'}
ID_RULE_OK = lambda s: s and s.replace('-', '').isalnum() and s.islower() and '-' in s


def clamp(s, n):
    return s if len(s) <= n else s[:n - 1] + '…'


def build_jobs(a):
    """返回 [{name, positive, negative, seed, meta}]；顺序即生成顺序。"""
    if not a.batch:
        if not (a.prompt and a.out):
            fail('要么 --prompt + --out（单张），要么 --batch + --outdir（批量）')
        meta = {'kind': 'single', 'subject': clamp(a.prompt, 200)}
        return [dict(name=os.path.basename(os.path.abspath(a.out)), positive=a.prompt,
                     negative=a.negative or DEFAULT_NEG, seed=a.seed, control=a.control, init=a.init, meta=meta)]

    if not a.outdir:
        fail('--batch 需要配 --outdir')
    if not os.path.isfile(a.batch):
        fail('找不到提示词集 ' + a.batch)
    doc = json.load(open(a.batch, encoding='utf-8'))
    BATCH_DOC.clear()
    BATCH_DOC.update(doc)
    for key in ('stylePrefix', 'styleSuffix', 'negative', 'assets'):
        if not doc.get(key):
            fail(f'{a.batch} 缺字段 {key}')
    cam = doc.get('camera') or {}
    only = {x.strip() for x in a.only.split(',') if x.strip()} if a.only else None
    try:
        seeds = [int(s) for s in a.seeds.split(',') if s.strip()]
    except ValueError:
        fail('--seeds 只能是逗号分隔的整数')
    if not seeds:
        fail('--seeds 不能为空')

    jobs, seen = [], set()
    for asset in doc['assets']:
        aid = asset.get('id')
        if not ID_RULE_OK(aid):
            fail('资产 id 不合法（要小写 kebab-case）：' + repr(aid))
        if aid in seen:
            fail('资产 id 重复：' + aid)
        seen.add(aid)
        if only and aid not in only:
            continue
        if not isinstance(asset.get('subject'), str) or len(asset['subject'].strip()) < 10:
            fail(aid + ' 的 subject 缺失或过短')
        ctl = None
        ini = None
        if a.init_dir and asset.get('voxel'):
            ini = os.path.join(a.init_dir, f"{asset['voxel']}-p{a.control_pitch:g}-x{a.control_pxm:g}.preview.png")
            if not os.path.isfile(ini):
                fail(f'{aid} 的草模预览图不存在：{ini}')
        if a.control_dir:
            if asset.get('voxel'):
                ctl = os.path.join(a.control_dir, f"{asset['voxel']}-p{a.control_pitch:g}-x{a.control_pxm:g}.depth.png")
                if not os.path.isfile(ctl):
                    fail(f'{aid} 的深度图不存在：{ctl}（先跑 node tools/voxel-gbuffer.mjs --tile 12）')
        # 三套模板：地面 = 平铺纹理（不是立体资产）；建筑 = 屋顶为主的固定机位；道具/人物 = 同样俯角但不提屋顶
        layer = asset.get('layer')
        tpl = 'texture' if layer in GROUND_LAYERS else ('building' if layer in BUILDING_LAYERS else 'prop')
        prefix = a.prefix or (doc.get('texturePrefix') if tpl == 'texture' else None) or doc['stylePrefix']
        suffix = a.suffix or (doc.get('textureSuffix') if tpl == 'texture' else None) or doc['styleSuffix']
        base_neg = (doc.get('textureNegative') if tpl == 'texture' else None) or doc['negative']
        cam_key = {'texture': 'ground', 'building': 'object', 'prop': 'prop'}[tpl]
        cam_text = (a.camera if (cam_key != 'ground' and a.camera) else cam.get(cam_key)) or ''
        # 逐件剔除个别负面词（例：人物件必须把 people 拿掉，否则负面词会和主体打架）
        drop = {x.strip() for x in asset.get('negativeDrop', [])}
        negative = ','.join(w for w in (a.negative or base_neg).split(',') if w.strip() and w.strip() not in drop)
        parts = [asset['subject'].strip().rstrip(','), prefix.strip().rstrip(','), cam_text.strip().rstrip(','), suffix.strip().rstrip(',')]
        positive = ', '.join(p for p in parts if p)
        for seed in seeds:
            jobs.append(dict(
                name=f'{aid}-s{seed}.png', positive=positive, negative=negative, seed=seed, control=ctl, init=ini,
                meta={'kind': 'asset', 'id': aid, 'layer': asset.get('layer'), 'camera': cam_key, 'negativeDrop': sorted(drop),
                      'overrides': {k: v for k, v in (('prefix', a.prefix), ('camera', a.camera), ('suffix', a.suffix), ('negative', a.negative)) if v}}))
    if only:
        missing = sorted(only - seen)
        if missing:
            fail('提示词集里找不到这些 id：' + ', '.join(missing))
    if not jobs:
        fail('没有可生成的条目')
    return jobs


def load_pipe(a):
    import torch
    from diffusers import DPMSolverMultistepScheduler, StableDiffusionPipeline
    torch.set_grad_enabled(False)  # 纯推理进程；分段编码/解码是我们手工调的，不在管线的 no_grad 保护内
    if not torch.cuda.is_available():
        fail('torch 看不到 CUDA。当前解释器 ' + sys.executable + '，torch ' + torch.__version__ +
             ' —— 请用 E:/Flux/tools/sd/.venv/Scripts/python.exe', 3)
    t0 = time.time()
    kw = dict(torch_dtype=torch.float16, safety_checker=None, requires_safety_checker=False)
    if a.model.endswith('.safetensors') or os.path.isfile(a.model):
        # 单文件权重首次加载后转存成本地 diffusers 目录：之后不再联网核对配置（镜像慢时会卡好几分钟），加载也更快
        cache = os.path.splitext(a.model)[0] + '-diffusers'
        ready = os.path.isfile(os.path.join(cache, 'model_index.json')) and \
            os.path.getmtime(os.path.join(cache, 'model_index.json')) >= os.path.getmtime(a.model)
        if ready:
            pipe = StableDiffusionPipeline.from_pretrained(cache, **kw)
        else:
            pipe = StableDiffusionPipeline.from_single_file(a.model, **kw)
            pipe.save_pretrained(cache)
    else:  # HF 仓库名或本地 diffusers 目录，如 Lykon/dreamshaper-8；仓库首次用会自动下载到 HF 缓存
        # 只取出图必需的组件：安全检查器 / 图像预处理器对文生图没用，本地目录也常常没下
        kw.update(feature_extractor=None, image_processor=None)
        try:
            pipe = StableDiffusionPipeline.from_pretrained(a.model, variant='fp16', **kw)
        except Exception:  # 仓库没有 fp16 变体文件时退回普通权重
            try:
                pipe = StableDiffusionPipeline.from_pretrained(a.model, **kw)
            except Exception as e:
                fail(f'加载模型失败 {a.model}：{e}', 3)
    try:  # 只留错误级日志：tokenizer 对长提示词的「会截断」告警在这里不成立（我们自己分段）
        from transformers import logging as hf_logging
        hf_logging.set_verbosity_error()
    except Exception:
        pass
    pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True)
    TI_TOKENS.clear()
    if a.ti:  # 负面文本嵌入：新加进词表的词就是触发词，出图时追加到负面提示词
        before = set(pipe.tokenizer.get_vocab())
        pipe.load_textual_inversion(a.ti)
        TI_TOKENS.extend(sorted(set(pipe.tokenizer.get_vocab()) - before))
    for spec in (a.lora or []):
        p, _, w = spec.partition(':')
        pipe.load_lora_weights(p)
        pipe.fuse_lora(lora_scale=float(w) if w else 1.0)
    if a.control or a.control_dir:  # 体素草模深度图当条件：构图、机位、大小照草模
        from diffusers import ControlNetModel, StableDiffusionControlNetPipeline
        controlnet = None
        for kw2 in ({'variant': 'fp16'}, {}):  # 目录里可能只有 fp16 变体文件
            try:
                controlnet = ControlNetModel.from_pretrained(a.control_model, torch_dtype=torch.float16, **kw2)
                break
            except Exception:
                continue
        if controlnet is None:
            controlnet = ControlNetModel.from_pretrained(a.control_model, torch_dtype=torch.float16)
        pipe = StableDiffusionControlNetPipeline(**pipe.components, controlnet=controlnet)
    elif a.init or a.init_dir:  # 重绘走图生图管线；此时 VAE 保持 fp16，否则管线自带的编码路径类型不匹配
        from diffusers import StableDiffusionImg2ImgPipeline
        pipe = StableDiffusionImg2ImgPipeline(**pipe.components)
    pipe = pipe.to('cuda')
    if not (a.init or a.init_dir):
        pipe.vae = pipe.vae.to(dtype=torch.float32)
    pipe.unet = pipe.unet.to(memory_format=torch.channels_last)
    if a.size >= 1024:
        pipe.enable_attention_slicing()
    pipe.set_progress_bar_config(disable=True)
    free, total = torch.cuda.mem_get_info()
    print(f'[gen] 模型加载 {time.time() - t0:.1f}s · torch {torch.__version__} · {torch.cuda.get_device_name(0)}'
          f' · 显存空 {free / 2**30:.1f}/{total / 2**30:.1f}GB')
    return pipe, torch


def _embed_chunk(pipe, torch, ids):
    """把一串 token id（首尾加 BOS/EOS、补齐到模型长度）过一遍文本编码器，返回 [1, 77, 768]。"""
    tok = pipe.tokenizer
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    part = [tok.bos_token_id] + list(ids) + [tok.eos_token_id]
    part = part + [pad] * (tok.model_max_length - len(part))
    return pipe.text_encoder(torch.tensor([part], device=pipe.device))[0]


def encode_text(pipe, torch, text, chunk=75):
    """长提示词分段编码，返回 (各段嵌入的列表, token 数)。
    SD1.5 管线默认把提示词截到 77 个 CLIP token（首尾各占 1 个）——我们一条提示词两百多 token，
    镜头/光照/透明底这些排在前 75 个 token 之后的约束会整段丢失。这里按 75 个一块分别过文本编码器，
    再沿序列维拼接；UNet 的交叉注意力吃任意长度（Automatic1111 的同款做法）。"""
    ids = pipe.tokenizer(text, add_special_tokens=False).input_ids
    return [_embed_chunk(pipe, torch, ids[i:i + chunk]) for i in range(0, max(len(ids), 1), chunk)], len(ids)


def generate(pipe, torch, job, a):
    """出一张图。VAE 是 fp32，所以潜变量先转 dtype 再自己解码（管线的解码路径不做这步转换）。"""
    pos, n_pos = encode_text(pipe, torch, job['positive'])
    neg_text = job['negative'] + (', ' + ', '.join(TI_TOKENS) if TI_TOKENS else '')
    neg, n_neg = encode_text(pipe, torch, neg_text)
    # 管线要求正向/负向形状一致：短的一侧用「整段填充符」的嵌入补到同样长度
    tok = pipe.tokenizer
    filler = _embed_chunk(pipe, torch, [tok.pad_token_id or tok.eos_token_id] * 75)
    need = max(len(pos), len(neg))
    pos = torch.cat(pos + [filler] * (need - len(pos)), dim=1)
    neg = torch.cat(neg + [filler] * (need - len(neg)), dim=1)
    gen = torch.Generator(device='cuda').manual_seed(job['seed'])
    extra = {}
    if job.get('control') and hasattr(pipe, 'controlnet'):
        from PIL import Image as _Image
        extra = dict(image=_Image.open(job['control']).convert('RGB').resize((a.size, a.size), _Image.LANCZOS),
                     controlnet_conditioning_scale=a.control_strength, control_guidance_end=a.control_end)
    if job.get('init'):
        from PIL import Image as _Image
        extra = dict(image=_Image.open(job['init']).convert('RGB').resize((a.size, a.size), _Image.LANCZOS), strength=a.denoise)
    latent = pipe(prompt_embeds=pos, negative_prompt_embeds=neg, num_inference_steps=a.steps,
                  guidance_scale=a.cfg, height=a.size, width=a.size, generator=gen, output_type='latent', **extra).images
    image = pipe.vae.decode((latent / pipe.vae.config.scaling_factor).to(pipe.vae.dtype), return_dict=False)[0]
    img = pipe.image_processor.postprocess(image, output_type='pil', do_denormalize=[True])[0]
    return img, {'tokens': n_pos, 'chunks': need, 'negative_tokens': n_neg,
                 'control': job.get('control'), 'control_strength': a.control_strength if job.get('control') else None,
                 'control_end': a.control_end if job.get('control') else None,
                 'init': job.get('init'), 'denoise': a.denoise if job.get('init') else None,
                 'lora': a.lora or [], 'ti': bool(a.ti)}


def save(img, out, meta):
    from PIL import PngImagePlugin
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    info = PngImagePlugin.PngInfo()
    info.add_text('parameters', json.dumps(meta, ensure_ascii=False))
    img.save(out, pnginfo=info)


def record(manifest_path, name, meta):
    """manifest.json：files[文件名] 是「每次生成一条」的列表，重生成只追加不覆盖。"""
    doc = {'schema': 'flux.sd-manifest/1', 'files': {}}
    if os.path.isfile(manifest_path):
        try:
            doc = json.load(open(manifest_path, encoding='utf-8'))
            if not isinstance(doc.get('files'), dict):
                raise ValueError('files 不是对象')
        except ValueError:
            os.replace(manifest_path, manifest_path + '.corrupt-' + time.strftime('%H%M%S'))
            doc = {'schema': 'flux.sd-manifest/1', 'files': {}}
    doc['files'].setdefault(name, []).append(meta)
    tmp = manifest_path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    os.replace(tmp, manifest_path)


def main():
    jobs = build_jobs(a)
    a.model = a.model or BATCH_DOC.get('model') or DEFAULT_MODEL
    if a.dry_run:
        for j in jobs:
            print(f"--- {j['name']} (seed {j['seed']})\n{j['positive']}")
        return
    pipe, torch = load_pipe(a)
    from PIL import ImageStat
    manifest = os.path.join(os.path.abspath(a.outdir or os.path.dirname(os.path.abspath(a.out))), 'manifest.json')
    for i, job in enumerate(jobs, 1):
        out = os.path.join(a.outdir, job['name']) if a.outdir else os.path.abspath(a.out)
        if a.skip_existing and os.path.isfile(out) and os.path.getsize(out) > 0:
            print(f"[gen] {i}/{len(jobs)} 已存在，跳过 {job['name']}")
            continue
        t = time.time()
        img, info = generate(pipe, torch, job, a)
        if max(ImageStat.Stat(img.convert('RGB')).stddev) < 4:
            print(f"[gen] 警告：{job['name']} 画面几乎纯色（可能是坏解码）", file=sys.stderr)
        meta = dict(job['meta'], prompt=job['positive'], negative=job['negative'], seed=job['seed'],
                    model=os.path.basename(a.model), steps=a.steps, cfg=a.cfg, size=a.size,
                    tokens=info['tokens'], chunks=info['chunks'],
                    control=info['control'], control_strength=info['control_strength'], control_end=info['control_end'],
                    init=info['init'], denoise=info['denoise'], lora=info['lora'], ti=info['ti'],
                    seconds=round(time.time() - t, 1), at=time.strftime('%Y-%m-%d %H:%M:%S'))
        save(img, out, meta)
        record(manifest, job['name'], meta)
        print(f"[gen] {i}/{len(jobs)} {job['name']}  {info['tokens']} token/{info['chunks']} 段  {time.time() - t:.1f}s  -> {out}")
    print(f'[gen] 完成 {len(jobs)} 张 · {a.size}px · {a.steps} 步 · manifest {manifest}')


if __name__ == '__main__':
    main()

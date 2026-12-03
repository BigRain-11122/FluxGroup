"""
本地生图（diffusers / SD1.5 / 8GB 显存）
  python E:/Flux/world/ugc/tools/sd/gen.py --prompt "..." --out E:/Flux/world/ugc/tmp/x.png
                                             [--seed 42] [--steps 28] [--size 768] [--cfg 7]

要点：
  - fp16 + attention slicing：8GB 显存跑 768px 稳，1024px 会慢但能出
  - 固定 seed：便于"同一件资产反复调提示词"
  - 统一负面词：防止风格跑偏
"""
import argparse, os, time, torch

p = argparse.ArgumentParser()
p.add_argument('--prompt', required=True)
p.add_argument('--negative', default=(
    'blurry, low quality, jpeg artifacts, watermark, text, signature, '
    'extra limbs, cropped, out of frame, harsh shadow, warm dusk light, sunset, night, '
    'outline, gradient background, people, photo, realistic photograph'))
p.add_argument('--out', required=True)
p.add_argument('--seed', type=int, default=42)
p.add_argument('--steps', type=int, default=28)
p.add_argument('--size', type=int, default=768)
p.add_argument('--cfg', type=float, default=7.0)
p.add_argument('--model', default=r'E:\Flux\tools\sd\models\v1-5-pruned-emaonly.safetensors')
a = p.parse_args()

from diffusers import StableDiffusionPipeline, DPMSolverMultistepScheduler

t0 = time.time()
pipe = StableDiffusionPipeline.from_single_file(
    a.model, torch_dtype=torch.float16, safety_checker=None, requires_safety_checker=False
)
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config)
pipe.enable_attention_slicing()
pipe = pipe.to('cuda')
pipe.set_progress_bar_config(disable=True)
print(f'[gen] loaded in {time.time()-t0:.1f}s  cuda={torch.cuda.get_device_name(0)}')

gen = torch.Generator('cuda').manual_seed(a.seed)
img = pipe(
    prompt=a.prompt, negative_prompt=a.negative, num_inference_steps=a.steps,
    guidance_scale=a.cfg, height=a.size, width=a.size, generator=gen
).images[0]

os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
img.save(a.out)
print(f'[gen] OK -> {a.out}  {a.size}px  {time.time()-t0:.1f}s  seed={a.seed}')

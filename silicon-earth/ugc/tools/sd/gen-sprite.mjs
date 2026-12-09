/**
 * 本地生图客户端（ComfyUI API）
 *   node tools/sd/gen-sprite.mjs --prompt "..." --out tmp/x.png [--steps 24] [--seed 42] [--size 1024]
 *
 * 设计要点（8GB 显存）：
 *   - 先按 1024 出（SD1.5 原生 512，但可出 768/1024，慢一点但可用）
 *   - 固定 seed 便于复现与对比
 *   - 负面词统一，保证风格不跑偏
 */
import fs from 'node:fs';
import path from 'node:path';

const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i >= 0 ? process.argv[i + 1] : d; };
const HOST = arg('host', 'http://127.0.0.1:8188');

const prompt = arg('prompt', '2D game asset sprite, stylized voxel art, a small two-storey repair shop garage, isometric three-quarter front view, camera pitched 34 degrees down, neutral flat lighting with soft contact ambient occlusion, muted concrete grey and warm beige, teal accents, crisp silhouette, transparent background, no text');
const negative = arg('negative', 'blurry, low quality, jpeg artifacts, watermark, text, signature, extra limbs, cropped, out of frame, harsh shadow, warm dusk light, sunset, night, outline, gradient background, people');
const out = path.resolve(arg('out', 'tmp/sprite.png'));
const steps = Number(arg('steps', '24'));
const seed = Number(arg('seed', '42'));
const size = Number(arg('size', '1024'));
const ckpt = arg('ckpt', 'sd15_v1-5-pruned-emaonly.safetensors');

const workflow = {
  3: {
    class_type: 'KSampler',
    inputs: { seed, steps, cfg: 7, sampler_name: 'dpmpp_2m', scheduler: 'karras',
      denoise: 1, model: ['4', 0], positive: ['6', 0], negative: ['7', 0], latent_image: ['5', 0] }
  },
  4: { class_type: 'CheckpointLoaderSimple', inputs: { ckpt_name: ckpt } },
  5: { class_type: 'EmptyLatentImage', inputs: { width: size, height: size, batch_size: 1 } },
  6: { class_type: 'CLIPTextEncode', inputs: { text: prompt, clip: ['4', 1] } },
  7: { class_type: 'CLIPTextEncode', inputs: { text: negative, clip: ['4', 1] } },
  8: { class_type: 'VAEDecode', inputs: { samples: ['3', 0], vae: ['4', 2] } },
  9: { class_type: 'SaveImage', inputs: { filename_prefix: 'ugc', images: ['8', 0] } }
};

const post = async (url, body) => {
  const r = await fetch(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body), signal: AbortSignal.timeout(60000) });
  if (!r.ok) throw new Error(`${url} ${r.status}`);
  return r.json();
};
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

try {
  const q = await post(`${HOST}/prompt`, { prompt: workflow, client_id: 'ugc-tools' });
  const id = q.prompt_id;
  console.log(`[gen] queued ${id}  seed=${seed} steps=${steps} ${size}px`);
  for (let i = 0; i < 240; i++) {
    await sleep(2000);
    const h = await fetch(`${HOST}/history/${id}`, { signal: AbortSignal.timeout(10000) }).then(r => r.json()).catch(() => ({}));
    const item = h[id];
    if (item && item.status && item.status.completed) {
      const imgs = (item.outputs && item.outputs[9] && item.outputs[9].images) || [];
      if (!imgs.length) { console.log('[gen] 完成但没有输出图'); process.exit(1); }
      const info = imgs[0];
      const src = `${HOST}/view?filename=${encodeURIComponent(info.filename)}&subfolder=${encodeURIComponent(info.subfolder || '')}&type=${info.type || 'output'}`;
      const buf = Buffer.from(await fetch(src, { signal: AbortSignal.timeout(60000) }).then(r => r.arrayBuffer()));
      fs.mkdirSync(path.dirname(out), { recursive: true });
      fs.writeFileSync(out, buf);
      console.log(`[gen] OK → ${out} (${Math.round(buf.length / 1024)}KB)`);
      process.exit(0);
    }
    if (i % 10 === 0) process.stdout.write('.');
  }
  console.log('\n[gen] 超时（8 分钟）');
  process.exit(1);
} catch (e) {
  console.error('[gen] 失败：' + e.message);
  process.exit(1);
}

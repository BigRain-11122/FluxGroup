# -*- coding: utf-8 -*-
"""娘子 12 镜 · DreamShaper 快线（8 步·~12s/张）
针对上一批的两个年代错：欧式吊灯/墙挂画框 → 负向封杀；柳色过饱和 → 描述压绿
"""
import json, os, time, urllib.request, urllib.parse, uuid

COMFY = 'http://127.0.0.1:8188'
OUT = r'K:\Fluxgroup\FluxGroup\media\mv-album-001-jay\niangzi\kf12-ds'
os.makedirs(OUT, exist_ok=True)
W, H = 1344, 768

BASE = ("cinematic film still, 35mm, natural light, desaturated earth palette, fine film grain, deep shadows "
        "with detail, documentary texture, no gloss, 16:9, ancient northern China, Song dynasty, plain rammed "
        "earth walls, coarse hemp cloth, simple clay oil lamp, no decoration")
NEG = ("chandelier, western interior, european furniture, framed paintings on wall, wallpaper, cartoon, anime, 3d, "
       "cgi, illustration, neon, oversaturated, vivid green, text, watermark, modern objects, people looking at "
       "camera, blurry, low detail")

SHOTS = [
    ('NZ-11', "interior of a mud-brick roadside inn at night, a rough wooden table with a chipped earthenware bowl and rising steam, a small pile of ancient bronze coins with square holes, one simple clay oil lamp, soot-stained beams"),
    ('NZ-12', "close detail of a weathered old innkeeper's hand placing a coarse ceramic cup on a rough wooden table, hemp sleeve, oil lamp light from the left, no face visible"),
    ('NZ-21', "a lone traveller in coarse hemp cloth walking along a dune ridge in blowing sand, seen from behind, small in frame, wind streaks across the lower third, hard overcast light, cold ochre and grey"),
    ('NZ-22', "close detail of a thin horse standing in sand, ribs faintly visible under the coat, reins hanging slack, dust in the air, grey ochre light, no people"),
    ('NZ-31', "a low stone step at the edge of a slow river under overcast light, worn round and wet, moss in the cracks, a willow trunk cut to a short stub with thin hanging branches, pale grey-green reflection on the water"),
    ('NZ-32', "close detail of a woman's hand resting on a weathered wooden washing board beside still river water, coarse blue-grey cloth, no face, soft overcast light"),
    ('NZ-41', "detail of a worn leather scabbard with a deep notch chipped out of its edge, coarse hemp cloth wrapping, rain droplets on the leather, dim grey daylight, shallow focus, no people"),
    ('NZ-42', "interior of a dim empty wine house in the rain, simple wooden benches, a clay wine jar, wet footprints on the dirt floor, cold grey light from the doorway, no people"),
    ('NZ-51', "wide shot of a small ancient village entrance at dusk, plain rammed-earth wall with a simple rectangular opening, a lone traveller standing far off with his back to camera, bare trees, thin mist, low sun behind the wall"),
    ('NZ-52', "close detail of one dry red bean held in a weathered palm, coarse linen sleeve, low evening light, shallow focus, no face"),
    ('NZ-53', "close shot of a short willow stub with an ancient bronze coin tied by a faded red cord, the coin flat and worn with a square hole in the centre, evening light, weathered bark, shallow focus"),
    ('NZ-54', "an empty riverside path at dusk, a willow stub and a stone step, no people, thin mist over the water, cold grey blue with one warm patch of last light"),
]


def wf(prompt, seed):
    return {
        '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': 'DreamShaperXL_Lightning-SFW.safetensors'}},
        '2': {'class_type': 'CLIPTextEncode', 'inputs': {'text': prompt, 'clip': ['1', 1]}},
        '3': {'class_type': 'CLIPTextEncode', 'inputs': {'text': NEG, 'clip': ['1', 1]}},
        '4': {'class_type': 'EmptyLatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': 1}},
        '5': {'class_type': 'KSampler', 'inputs': {'seed': seed, 'steps': 8, 'cfg': 2.0, 'sampler_name': 'euler',
                                                   'scheduler': 'normal', 'denoise': 1.0, 'model': ['1', 0],
                                                   'positive': ['2', 0], 'negative': ['3', 0], 'latent_image': ['4', 0]}},
        '6': {'class_type': 'VAEDecode', 'inputs': {'samples': ['5', 0], 'vae': ['1', 2]}},
        '7': {'class_type': 'SaveImage', 'inputs': {'images': ['6', 0], 'filename_prefix': 'nz_ds12'}},
    }


def post(p, payload):
    for i in range(4):
        try:
            r = urllib.request.Request(COMFY + p, data=json.dumps(payload).encode(),
                                       headers={'Content-Type': 'application/json'})
            return json.loads(urllib.request.urlopen(r, timeout=30).read())
        except Exception:
            if i == 3:
                raise
            time.sleep(2)


jobs = {}
for i, (sid, body) in enumerate(SHOTS):
    dst = os.path.join(OUT, sid + '.png')
    if os.path.exists(dst) and os.path.getsize(dst) > 150000:
        continue
    jobs[dst] = post('/prompt', {'prompt': wf(BASE + ', ' + body, 60600000 + i),
                                 'client_id': uuid.uuid4().hex})['prompt_id']
print('提交 %d 张' % len(jobs), flush=True)

t0, pend = time.time(), dict(jobs)
while pend and time.time() - t0 < 900:
    for dst, pid in list(pend.items()):
        try:
            v = json.loads(urllib.request.urlopen(COMFY + '/history/' + pid, timeout=10).read()).get(pid)
        except Exception:
            v = None
        if not v:
            continue
        if v.get('status', {}).get('status_str') == 'success':
            for _, o in (v.get('outputs') or {}).items():
                for im in o.get('images', []):
                    qs = urllib.parse.urlencode({'filename': im['filename'], 'subfolder': im.get('subfolder', ''),
                                                 'type': im.get('type', 'output')})
                    open(dst, 'wb').write(urllib.request.urlopen(COMFY + '/view?' + qs, timeout=120).read())
                    break
                else:
                    continue
                break
            print('  %s (%.0fs)' % (os.path.basename(dst), time.time() - t0), flush=True)
        pend.pop(dst)
    time.sleep(2)
print('完成 %d/%d，用时 %.0fs（平均 %.1fs/张）' % (len(jobs) - len(pend), len(jobs), time.time() - t0,
                                              (time.time() - t0) / max(1, len(jobs))))

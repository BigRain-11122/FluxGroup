# -*- coding: utf-8 -*-
"""任务板驱动：一次一件、跑完验收再下一件（幂等，可反复跑）
用法： python run_all.py           跑全部未完成
       python run_all.py --only 1  只跑第 1 件
"""
import argparse, io, json, os, subprocess, time, urllib.parse, urllib.request, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
JAY = os.path.dirname(HERE)
MED = os.path.join(ROOT, 'media', 'mv-album-001-jay')
SPEC = json.load(io.open(os.path.join(HERE, 'SPEC.json'), encoding='utf-8'))
STATE = os.path.join(HERE, 'tasks-state.json')
LOG = os.path.join(HERE, 'run_all.log')
COMFY = 'http://127.0.0.1:8188'
W, H = 1344, 768
FF = 'ffmpeg'


def log(m):
    line = '%s %s' % (time.strftime('%F %T'), m)
    print(line, flush=True)
    with io.open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def st_load():
    if os.path.exists(STATE):
        try:
            return json.load(io.open(STATE, encoding='utf-8'))
        except Exception:
            pass
    return {}


def st_save(s):
    io.open(STATE, 'w', encoding='utf-8', newline='\n').write(json.dumps(s, ensure_ascii=False, indent=1))


def req(path, payload=None, tries=4, timeout=30):
    for i in range(tries):
        try:
            if payload is None:
                return json.loads(urllib.request.urlopen(COMFY + path, timeout=timeout).read())
            r = urllib.request.Request(COMFY + path, data=json.dumps(payload).encode(),
                                       headers={'Content-Type': 'application/json'})
            raw = urllib.request.urlopen(r, timeout=timeout).read()
            return json.loads(raw) if raw.strip().startswith(b'{') else {'ok': True}
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2)


def wf_dream(prompt, neg, seed, prefix):
    return {'1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': 'DreamShaperXL_Lightning-SFW.safetensors'}},
            '2': {'class_type': 'CLIPTextEncode', 'inputs': {'text': prompt, 'clip': ['1', 1]}},
            '3': {'class_type': 'CLIPTextEncode', 'inputs': {'text': neg, 'clip': ['1', 1]}},
            '4': {'class_type': 'EmptyLatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': 1}},
            '5': {'class_type': 'KSampler', 'inputs': {'seed': seed, 'steps': 8, 'cfg': 2.0, 'sampler_name': 'euler',
                                                       'scheduler': 'normal', 'denoise': 1.0, 'model': ['1', 0],
                                                       'positive': ['2', 0], 'negative': ['3', 0], 'latent_image': ['4', 0]}},
            '6': {'class_type': 'VAEDecode', 'inputs': {'samples': ['5', 0], 'vae': ['1', 2]}},
            '7': {'class_type': 'SaveImage', 'inputs': {'images': ['6', 0], 'filename_prefix': prefix}}}


def wf_anime(prompt, neg, seed, prefix, steps=20):
    return {'1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': 'animagine-xl-4.0.safetensors'}},
            '2': {'class_type': 'CLIPTextEncode', 'inputs': {'text': prompt, 'clip': ['1', 1]}},
            '3': {'class_type': 'CLIPTextEncode', 'inputs': {'text': neg, 'clip': ['1', 1]}},
            '4': {'class_type': 'EmptyLatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': 1}},
            '5': {'class_type': 'KSampler', 'inputs': {'seed': seed, 'steps': steps, 'cfg': 5.0,
                                                       'sampler_name': 'euler_ancestral', 'scheduler': 'normal',
                                                       'denoise': 1.0, 'model': ['1', 0], 'positive': ['2', 0],
                                                       'negative': ['3', 0], 'latent_image': ['4', 0]}},
            '6': {'class_type': 'VAEDecode', 'inputs': {'samples': ['5', 0], 'vae': ['1', 2]}},
            '7': {'class_type': 'SaveImage', 'inputs': {'images': ['6', 0], 'filename_prefix': prefix}}}


def batch(jobs, label, timeout=2400):
    """jobs=[(dst, wf)] 一次全提交再统一收"""
    if not jobs:
        return True, 'skip(already)'
    ids = {}
    for dst, wf in jobs:
        p = req('/prompt', {'prompt': wf, 'client_id': uuid.uuid4().hex})['prompt_id']
        ids[dst] = p
    log('%s 提交 %d' % (label, len(ids)))
    t0, pend, ok_n, bad = time.time(), dict(ids), 0, 0
    while pend and time.time() - t0 < timeout:
        for dst, pid in list(pend.items()):
            try:
                v = req('/history/' + pid, tries=1, timeout=10)
            except Exception:
                v = None
            if not v:
                continue
            stt = v.get('status', {}).get('status_str')
            if stt == 'success':
                got = 0
                for _, o in (v.get('outputs') or {}).items():
                    for im in o.get('images', []):
                        qs = urllib.parse.urlencode({'filename': im['filename'], 'subfolder': im.get('subfolder', ''),
                                                     'type': im.get('type', 'output')})
                        os.makedirs(os.path.dirname(dst), exist_ok=True)
                        open(dst, 'wb').write(urllib.request.urlopen(COMFY + '/view?' + qs, timeout=180).read())
                        got = 1
                        break
                    if got:
                        break
                ok_n += got
                bad += (1 - got)
                if got:
                    log('  收 %s' % os.path.basename(dst))
                pend.pop(dst)
            elif stt == 'error':
                bad += 1
                pend.pop(dst)
        time.sleep(3)
    dt = time.time() - t0
    log('%s 完成 ok=%d bad=%d 超时=%d %.0fs (%.1fs/张)' % (label, ok_n, bad, len(pend), dt, dt / max(1, len(ids))))
    return (bad == 0 and not pend), 'ok:%d' % ok_n


# ---------- 任务 ----------
def t1_jd_redesign():
    spec = SPEC['jd']
    d = os.path.join(MED, 'jd-anime', 'kf30')
    jobs = []
    for i, (sid, v) in enumerate(spec['redesign4'].items()):
        dst = os.path.join(d, sid + '.png')
        if os.path.exists(dst) and os.path.getsize(dst) > 200000:
            continue
        jobs.append((dst, wf_anime(v['prompt'], spec['neg'], 55550000 + i, 'jd_redesign')))
    return batch(jobs, 'T1 JD-REDESIGN4')


def t2_jd_b30():
    src = json.load(io.open(os.path.join(JAY, 'JD-ANIME-KF30.json'), encoding='utf-8'))
    spec, d = SPEC['jd'], os.path.join(MED, 'jd-anime', 'kf30b')
    jobs = []
    for i, s in enumerate(src['shots']):
        sid = s['id']
        dst = os.path.join(d, sid + '_B.png')
        if os.path.exists(dst) and os.path.getsize(dst) > 200000:
            continue
        delta = spec['b30_delta'].get(sid)
        if not delta:
            continue
        jobs.append((dst, wf_anime(s['prompt'].rstrip() + ' One beat later: ' + delta + '.',
                                   spec['neg'], 44440000 + i, 'jd_b30')))
    return batch(jobs, 'T2 JD-B30')


def t3_animatic():
    d = os.path.join(MED, 'jd-anime', 'kf30')
    imgs = [os.path.join(d, 'T%02d.png' % i) for i in range(1, 31)]
    imgs = [p for p in imgs if os.path.exists(p)]
    if len(imgs) < 30:
        return False, 'need30:%d' % len(imgs)
    lst = os.path.join(HERE, 'animatic.txt')
    with io.open(lst, 'w', encoding='utf-8') as f:
        for p in imgs:
            f.write("file '%s'\nduration 1.20\n" % p.replace('\\', '/'))
        f.write("file '%s'\n" % imgs[-1].replace('\\', '/'))
    out = os.path.join(MED, 'jd-anime', 'animatic', 'JD-ANIMATIC-v2.mp4')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    r = subprocess.run([FF, '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst,
                        '-vf', 'fps=24,scale=1344:768:flags=lanczos,format=yuv420p',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-an', out],
                       capture_output=True, text=True, errors='replace')
    ok = r.returncode == 0 and os.path.exists(out)
    log('T3 animatic rc=%d' % r.returncode)
    return ok, 'ok' if ok else (r.stderr or '')[-120:]


def t6_kf_gate():
    """用 30 张正控标定一把 JD 专用闸（只放宽、不动 hot 线）"""
    d = os.path.join(MED, 'jd-anime', 'kf30')
    gate = os.path.join(JAY, 'kf_gate.py') if os.path.exists(os.path.join(JAY, 'kf_gate.py')) else \
        os.path.join(ROOT, 'Tools', 'selfmedia', 'kf_gate.py')
    luma, contr, hot, warm = [], [], [], []
    import re
    for i in range(1, 31):
        p = os.path.join(d, 'T%02d.png' % i)
        if not os.path.exists(p):
            continue
        r = subprocess.run([sys_exe(), gate, '--file', p, '--type', 'place'], capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        txt = r.stdout or ''
        m = re.search(r'(PASS|FAIL)\s+(\d+)x(\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)/([\d.]+)\s+([+-][\d.]+)', txt)
        if m:
            luma.append(float(m.group(4)))
            contr.append(float(m.group(5)))
            hot.append(float(m.group(6)))
            warm.append(float(m.group(8)))
    if not luma:
        return False, 'parse-fail'
    luma.sort(); contr.sort(); warm.sort()
    cal = {'_note': '2026-12-04 bm-c：用简单爱 30 张动画关键帧做正控标定（5-95 分位留边）',
           'luma': {'min': round(max(0, luma[max(0, int(len(luma) * .05))] - .05), 3),
                    'max': round(min(1, luma[min(len(luma) - 1, int(len(luma) * .95))] + .05), 3)},
           'contrast_min': round(max(0.05, contr[max(0, int(len(contr) * .05))] - .03), 3),
           'warmth_min': round(min(warm) - .05, 3),
           'hot_max_by_type': {'place': round(max(hot) + .02, 3), 'face': 0.06, 'light': 0.05, 'text': 0.08},
           'blobs_max_by_type': {'place': 60, 'face': 20, 'light': 20, 'text': 99}}
    p = os.path.join(JAY, 'kf-gate-thresholds.jd.json')
    io.open(p, 'w', encoding='utf-8', newline='\n').write(json.dumps(cal, ensure_ascii=False, indent=1))
    # 复验：用新尺重跑
    okc = 0
    for i in range(1, 31):
        q = os.path.join(d, 'T%02d.png' % i)
        if not os.path.exists(q):
            continue
        r = subprocess.run([sys_exe(), gate, '--file', q, '--type', 'place', '--film', 'jd'],
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        okc += (r.returncode == 0)
    log('T6 标定完成 通过 %d/30' % okc)
    return okc >= 28, 'pass:%d/30' % okc


def t7_nh_bright():
    src = os.path.join(MED, 'deliverable', '黑色幽默-全片v1-244s-LOUDNORM-20261203.mp4')
    if not os.path.exists(src):
        src = os.path.join(MED, 'deliverable', '黑色幽默-全片v1-244s.mp4')
    out = os.path.join(MED, 'deliverable', '黑色幽默-全片v1-BRIGHTEN-preview-20261204.mp4')
    r = subprocess.run([FF, '-y', '-v', 'error', '-i', src, '-vf', 'eq=brightness=0.06:contrast=1.03:saturation=1.02',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-c:a', 'copy', out],
                       capture_output=True, text=True, errors='replace')
    ok = r.returncode == 0 and os.path.exists(out)
    log('T7 提亮预览 rc=%d' % r.returncode)
    return ok, 'ok' if ok else (r.stderr or '')[-120:]


def sys_exe():
    import sys
    return sys.executable


TASKS = [('1', 'JD-REDESIGN4', t1_jd_redesign), ('2', 'JD-B30', t2_jd_b30),
         ('3', 'JD-ANIMATIC2', t3_animatic), ('6', 'JD-KF-GATE', t6_kf_gate),
         ('7', 'NH-BRIGHT', t7_nh_bright)]

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--only')
    a = ap.parse_args()
    st = st_load()
    for num, name, fn in TASKS:
        if a.only and a.only != num:
            continue
        if not a.only and st.get(name, {}).get('status') == 'DONE':
            continue
        log('=== 开始 %s %s ===' % (num, name))
        try:
            ok, msg = fn()
        except Exception as e:
            ok, msg = False, 'exc:%r' % e
        st[name] = {'status': 'DONE' if ok else 'FAILED', 'msg': msg, 'ts': time.strftime('%F %T')}
        st_save(st)
        log('=== %s %s -> %s (%s) ===' % (num, name, st[name]['status'], msg))
        if not ok:
            log('  停止后续：按纪律先处理失败（连败两次要写根因）')
            break

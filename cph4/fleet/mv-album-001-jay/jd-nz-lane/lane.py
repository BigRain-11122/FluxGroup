# -*- coding: utf-8 -*-
"""JD-NZ 流水站（自决·2026-12-03 bm-c）
设计原则：
  · 幂等：每站按「产物齐不齐」判 SKIP，重复 tick 安全
  · 单飞：文件锁 + pid 校验，绝不让两个 tick 同时改同一批文件
  · 显卡礼让：8188 队列非空（别的车道在烧）就本轮让路，不抢卡
  · 只做执行：创作判断全在 SPEC.json / 正典里，本文件不发明内容
用法：
  python lane.py --tick     跑一站（下一个未完成站）
  python lane.py --status   看现状
  python lane.py --run <ID> 指定站强跑（跳过 SKIP 判定需加 --force）
"""
import argparse, io, json, os, subprocess, sys, time, uuid, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))       # FluxGroup 根
JAY = os.path.dirname(HERE)                                             # cph4/fleet/mv-album-001-jay
MED = os.path.join(ROOT, 'media', 'mv-album-001-jay')
SPEC = json.load(io.open(os.path.join(HERE, 'SPEC.json'), encoding='utf-8'))
STATE = os.path.join(HERE, 'state.json')
LOG = os.path.join(HERE, 'lane.log')
LOCK = os.path.join(HERE, 'lane.lock')
COMFY = 'http://127.0.0.1:8188'
W, H = 1344, 768
MAX_TRIES = 3


def log(msg):
    line = '%s %s' % (time.strftime('%F %T'), msg)
    print(line, flush=True)
    with io.open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def load_state():
    if os.path.exists(STATE):
        try:
            return json.load(io.open(STATE, encoding='utf-8'))
        except Exception:
            pass
    return {'stages': {}}


def save_state(st):
    io.open(STATE, 'w', encoding='utf-8', newline='\n').write(
        json.dumps(st, ensure_ascii=False, indent=1))


def acquire_lock():
    if os.path.exists(LOCK):
        try:
            pid = int(io.open(LOCK, encoding='utf-8').read().strip() or 0)
        except Exception:
            pid = 0
        alive = False
        if pid:
            try:
                os.kill(pid, 0)
                alive = True
            except Exception:
                alive = False
        if alive and pid != os.getpid():
            return False
        try:
            os.remove(LOCK)
        except Exception:
            pass
    io.open(LOCK, 'w', encoding='utf-8').write(str(os.getpid()))
    return True


def release_lock():
    try:
        if os.path.exists(LOCK) and io.open(LOCK, encoding='utf-8').read().strip() == str(os.getpid()):
            os.remove(LOCK)
    except Exception:
        pass


def comfy_busy():
    try:
        q = json.loads(urllib.request.urlopen(COMFY + '/queue', timeout=8).read())
        return (len(q.get('queue_running', [])) + len(q.get('queue_pending', []))) > 0
    except Exception:
        return None      # ComfyUI 不在 → 视为不可用


def submit(wf):
    req = urllib.request.Request(COMFY + '/prompt', data=json.dumps(
        {'prompt': wf, 'client_id': uuid.uuid4().hex}).encode(),
        headers={'Content-Type': 'application/json'})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())['prompt_id']


def hist(pid):
    try:
        return json.loads(urllib.request.urlopen(COMFY + '/history/' + pid, timeout=15).read()).get(pid)
    except Exception:
        return None


def fetch_image(pid, dst, timeout_s=900):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        v = hist(pid)
        if v:
            s = v.get('status', {}).get('status_str')
            if s == 'success':
                for _, o in v.get('outputs', {}).items():
                    for im in o.get('images', []):
                        qs = urllib.parse.urlencode({'filename': im['filename'],
                                                     'subfolder': im.get('subfolder', ''),
                                                     'type': im.get('type', 'output')})
                        data = urllib.request.urlopen(COMFY + '/view?' + qs, timeout=180).read()
                        os.makedirs(os.path.dirname(dst), exist_ok=True)
                        open(dst, 'wb').write(data)
                        return len(data)
                return 0
            if s == 'error':
                return 0
        time.sleep(5)
    return 0


# ---------- 工作流 ----------
def wf_sdxl(ckpt, prompt, neg, seed, prefix):
    return {
        '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': ckpt}},
        '2': {'class_type': 'CLIPTextEncode', 'inputs': {'text': prompt, 'clip': ['1', 1]}},
        '3': {'class_type': 'CLIPTextEncode', 'inputs': {'text': neg, 'clip': ['1', 1]}},
        '4': {'class_type': 'EmptyLatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': 1}},
        '5': {'class_type': 'KSampler', 'inputs': {'seed': seed, 'steps': 30, 'cfg': 5.0,
                                                   'sampler_name': 'euler_ancestral', 'scheduler': 'normal',
                                                   'denoise': 1.0, 'model': ['1', 0], 'positive': ['2', 0],
                                                   'negative': ['3', 0], 'latent_image': ['4', 0]}},
        '6': {'class_type': 'VAEDecode', 'inputs': {'samples': ['5', 0], 'vae': ['1', 2]}},
        '7': {'class_type': 'SaveImage', 'inputs': {'images': ['6', 0], 'filename_prefix': prefix}},
    }


def wf_qwen(prompt, seed, prefix):
    p = os.path.join(JAY, 'kf-workflows', 'wf_qwen_image_2512_2steps.json')
    d = json.load(io.open(p, encoding='utf-8'))
    for k, v in d.items():
        ct = v.get('class_type')
        if ct == 'CLIPTextEncode':
            v['inputs']['text'] = prompt
        elif ct == 'KSampler':
            v['inputs']['seed'] = int(seed)
        elif ct == 'EmptySD3LatentImage':
            v['inputs']['width'] = W
            v['inputs']['height'] = H
        elif ct == 'SaveImage':
            v['inputs']['filename_prefix'] = prefix
    return d


# ---------- 各站 ----------
def stage_jd_fix6():
    d = os.path.join(MED, 'jd-anime', 'kf30')
    spec = SPEC['jd']
    todo = [(sid, v) for sid, v in spec['fix6'].items()
            if not (os.path.exists(os.path.join(d, sid + '.png'))
                    and os.path.getsize(os.path.join(d, sid + '.png')) > 200000)]
    for i, (sid, v) in enumerate(todo):
        prompt = spec['era'] + ', ' + v['body']
        pid = submit(wf_sdxl('animagine-xl-4.0.safetensors', prompt, spec['neg'], 11120000 + i, 'jd_fix6'))
        n = fetch_image(pid, os.path.join(d, sid + '.png'))
        log('  JD-FIX6 %s %s -> %d KB' % (sid, v['note'], n // 1024))
        if not n:
            return False, 'fail:%s' % sid
    return True, 'ok(%d)' % len(todo)


def stage_nz_fix3():
    d = os.path.join(MED, 'niangzi', 'styling')
    spec = SPEC['nz']
    todo = list(spec['fix3'].items())
    for i, (sid, v) in enumerate(todo):
        dst = os.path.join(d, sid + '-v2.png')
        if os.path.exists(dst) and os.path.getsize(dst) > 200000:
            continue
        pid = submit(wf_qwen(spec['base'] + ', ' + v['body'], 22220000 + i, 'nz_fix'))
        n = fetch_image(pid, dst)
        log('  NZ-FIX3 %s %s -> %d KB' % (sid, v['note'], n // 1024))
        if not n:
            return False, 'fail:%s' % sid
    return True, 'ok'


def stage_nz_kf12():
    d = os.path.join(MED, 'niangzi', 'kf12')
    spec = SPEC['nz']
    left = 0
    for i, s in enumerate(spec['kf12']):
        dst = os.path.join(d, s['id'] + '.png')
        if os.path.exists(dst) and os.path.getsize(dst) > 200000:
            continue
        pid = submit(wf_qwen(spec['base'] + ', ' + s['body'], 33330000 + i, 'nz_kf'))
        n = fetch_image(pid, dst)
        log('  NZ-KF12 %s(%s) -> %d KB' % (s['id'], s['act'], n // 1024))
        if not n:
            left += 1
    return (left == 0), ('ok' if left == 0 else 'fail:%d' % left)


def stage_jd_b30():
    src = json.load(io.open(os.path.join(JAY, 'JD-ANIME-KF30.json'), encoding='utf-8'))
    spec = SPEC['jd']
    d = os.path.join(MED, 'jd-anime', 'kf30b')
    os.makedirs(d, exist_ok=True)
    todo = []
    for s in src['shots']:
        sid = s['id']
        dst = os.path.join(d, sid + '_B.png')
        if os.path.exists(dst) and os.path.getsize(dst) > 200000:
            continue
        delta = spec['b30_delta'].get(sid)
        if not delta:
            continue
        todo.append((sid, s['prompt'], delta))
    for i, (sid, prompt, delta) in enumerate(todo):
        full = prompt.rstrip() + ' One beat later: ' + delta + '.'
        pid = submit(wf_sdxl('animagine-xl-4.0.safetensors', full, spec['neg'], 44440000 + i, 'jd_b30'))
        n = fetch_image(pid, os.path.join(d, sid + '_B.png'))
        log('  JD-B30 %s -> %d KB' % (sid, n // 1024))
        if not n:
            return False, 'fail:%s' % sid
    return True, 'ok(%d)' % len(todo)


def stage_cpu_animatic():
    lst = os.path.join(HERE, 'animatic.txt')
    d = os.path.join(MED, 'jd-anime', 'kf30')
    imgs = [os.path.join(d, 'T%02d.png' % i) for i in range(1, 31)]
    imgs = [p for p in imgs if os.path.exists(p)]
    if len(imgs) < 30:
        return False, 'need30:%d' % len(imgs)
    with io.open(lst, 'w', encoding='utf-8') as f:
        for p in imgs:
            f.write("file '%s'\nduration 1.20\n" % p.replace('\\', '/'))
        f.write("file '%s'\n" % imgs[-1].replace('\\', '/'))
    out = os.path.join(MED, 'jd-anime', 'animatic', 'JD-ANIME-30SHOT-ANIMATIC-v2.mp4')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    r = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst,
                        '-vf', 'fps=24,scale=1344:768:flags=lanczos,format=yuv420p',
                        '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-an', out],
                       capture_output=True, text=True, errors='replace')
    log('  CPU-ANIMATIC rc=%d -> %s' % (r.returncode, os.path.basename(out)))
    return (r.returncode == 0), ('ok' if r.returncode == 0 else (r.stderr or '')[-120:])


def stage_jd_redesign4():
    spec = SPEC['jd']
    d = os.path.join(MED, 'jd-anime', 'kf30')
    left = 0
    for i, (sid, v) in enumerate(spec['redesign4'].items()):
        dst = os.path.join(d, sid + '.png')
        if os.path.exists(dst) and os.path.getsize(dst) > 200000:
            continue
        pid = submit(wf_sdxl('animagine-xl-4.0.safetensors', v['prompt'], spec['neg'], 55550000 + i, 'jd_redesign'))
        n = fetch_image(pid, dst)
        log('  JD-REDESIGN4 %s %s -> %d KB' % (sid, v['note'], n // 1024))
        if not n:
            left += 1
    return (left == 0), ('ok' if left == 0 else 'fail:%d' % left)

STAGES = [
    ('JD-FIX6', 'gpu', stage_jd_fix6),
    ('JD-REDESIGN4', 'gpu', stage_jd_redesign4),
    ('NZ-FIX3', 'gpu', stage_nz_fix3),
    ('NZ-KF12', 'gpu', stage_nz_kf12),
    ('JD-B30', 'gpu', stage_jd_b30),
    ('CPU-ANIMATIC', 'cpu', stage_cpu_animatic),
]


def tick(force=None):
    if not acquire_lock():
        log('tick skip: another tick holds the lock')
        return 0
    try:
        st = load_state()
        stages = st.setdefault('stages', {})
        busy = comfy_busy()
        if busy is None:
            log('tick skip: ComfyUI 不可用')
            return 2
        for sid, lane, fn in STAGES:
            rec = stages.setdefault(sid, {'status': 'PENDING', 'tries': 0})
            if rec['status'] == 'DONE' and force != sid:
                continue
            if rec['status'] == 'FAILED' and rec['tries'] >= MAX_TRIES and force != sid:
                continue
            if force and force != sid:
                continue
            if lane == 'gpu' and busy:
                log('tick wait: GPU 车道被占（%s 待跑，下轮再试）' % sid)
                return 0
            log('run %s' % sid)
            ok, msg = fn()
            rec['tries'] = rec.get('tries', 0) + 1 if not ok else rec.get('tries', 0)
            rec['status'] = 'DONE' if ok else ('FAILED' if rec['tries'] >= MAX_TRIES else 'PENDING')
            rec['last'] = msg
            rec['ts'] = time.strftime('%F %T')
            save_state(st)
            log('  %s -> %s (%s)' % (sid, rec['status'], msg))
            return 0 if ok else 1
        log('tick: 全部站点 DONE')
        return 0
    finally:
        release_lock()


def status():
    st = load_state()
    print('== JD-NZ lane ==')
    for sid, lane, _ in STAGES:
        rec = st.get('stages', {}).get(sid, {})
        print('  %-14s %-4s %-8s tries=%s  %s' % (sid, lane, rec.get('status', 'PENDING'),
                                                  rec.get('tries', 0), rec.get('last', '')))
    busy = comfy_busy()
    print('  comfy:', 'busy' if busy else ('idle' if busy is False else 'DOWN'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--tick', action='store_true')
    ap.add_argument('--status', action='store_true')
    ap.add_argument('--run')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    if a.status:
        status()
    elif a.run:
        sys.exit(tick(force=a.run if a.force else None))
    else:
        sys.exit(tick())

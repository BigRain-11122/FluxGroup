# -*- coding: utf-8 -*-
"""统一自循环管线（2026-12-04 bm-c 自决）
设计：
  一条有序任务队列 + 一个驱动 + 一把锁 + 每件机械判据；跑完一件验收再下一件。
  `--drain` 一次跑完全部未完成；`--status` 看板；`--run <ID> --force` 指定重跑。
  显卡：pending>3 或 running>1 才让路（单任务在跑时照常排队）。
任务（顺序即依赖）：
  1 NZ-EVID-KF   娘子物证补镜 4 张（铜钱×2 / 柳枝×2）
  2 NZ-EVID-B    上述 4 镜尾帧
  3 NZ-EVID-I2V  4 条 3s 480P
  4 JD-SUBS      简单爱歌词字卡 .ass（30 条 @6s）
  5 JD-V3        提亮提暖 + 烧字卡 → 母本 v3
  6 PROBE-768    两片各 1 镜 768P 试烧
  7 GATE+RCPT    交付闸 + 回执
"""
import argparse, glob, io, json, os, subprocess, sys, time, urllib.parse, urllib.request, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
JAY = os.path.dirname(HERE)
MED = os.path.join(ROOT, 'media', 'mv-album-001-jay')
COMFY = 'http://127.0.0.1:8188'
OUTDIR = r'D:\ComfyUI\ComfyUI\output'
STATE = os.path.join(HERE, 'pipeline-state.json')
LOG = os.path.join(HERE, 'pipeline.log')
LOCK = os.path.join(HERE, 'pipeline.lock')
W, H = 1344, 768
MAX_TRIES = 3


def log(m):
    line = '%s %s' % (time.strftime('%F %T'), m)
    print(line, flush=True)
    with io.open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def load_state():
    if os.path.exists(STATE):
        try:
            return json.load(io.open(STATE, encoding='utf-8'))
        except Exception:
            pass
    return {}


def save_state(s):
    io.open(STATE, 'w', encoding='utf-8', newline='\n').write(json.dumps(s, ensure_ascii=False, indent=1))


def _pid_alive(pid):
    """Windows 判活：os.kill(pid,0) 在 Windows 上不可用，用 OpenProcess 试打开。"""
    import ctypes
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    h = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
    if not h:
        return False
    ctypes.windll.kernel32.CloseHandle(h)
    return True


def lock():
    if os.path.exists(LOCK):
        try:
            pid = int(io.open(LOCK, encoding='utf-8').read().strip() or 0)
        except Exception:
            pid = 0
        if pid and pid != os.getpid() and _pid_alive(pid):
            return False
        os.remove(LOCK)
    io.open(LOCK, 'w', encoding='utf-8').write(str(os.getpid()))
    return True


def unlock():
    try:
        if os.path.exists(LOCK) and io.open(LOCK, encoding='utf-8').read().strip() == str(os.getpid()):
            os.remove(LOCK)
    except Exception:
        pass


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


def gpu_busy():
    try:
        q = req('/queue', tries=2, timeout=10)
        return (len(q.get('queue_pending', [])) > 3) or (len(q.get('queue_running', [])) > 1)
    except Exception:
        return None


def wf_sdxl(ckpt, prompt, neg, seed, prefix, steps=8, cfg=2.0):
    return {'1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': ckpt}},
            '2': {'class_type': 'CLIPTextEncode', 'inputs': {'text': prompt, 'clip': ['1', 1]}},
            '3': {'class_type': 'CLIPTextEncode', 'inputs': {'text': neg, 'clip': ['1', 1]}},
            '4': {'class_type': 'EmptyLatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': 1}},
            '5': {'class_type': 'KSampler', 'inputs': {'seed': seed, 'steps': steps, 'cfg': cfg,
                                                       'sampler_name': 'euler', 'scheduler': 'normal',
                                                       'denoise': 1.0, 'model': ['1', 0], 'positive': ['2', 0],
                                                       'negative': ['3', 0], 'latent_image': ['4', 0]}},
            '6': {'class_type': 'VAEDecode', 'inputs': {'samples': ['5', 0], 'vae': ['1', 2]}},
            '7': {'class_type': 'SaveImage', 'inputs': {'images': ['6', 0], 'filename_prefix': prefix}}}


def batch_gen(items, prefix, ckpt='DreamShaperXL_Lightning-SFW.safetensors', steps=8, cfg=2.0, timeout=1800):
    """items=[(dst, prompt, neg, seed)] → 提交后按输出目录前缀回收"""
    if not items:
        return True, 'skip'
    t_mark = time.time() - 1
    for dst, prompt, neg, seed in items:
        req('/prompt', {'prompt': wf_sdxl(ckpt, prompt, neg, seed, prefix, steps, cfg),
                        'client_id': uuid.uuid4().hex})
    log('  提交 %d 张 (%s)' % (len(items), prefix))
    got, t0 = [], time.time()
    while len(got) < len(items) and time.time() - t0 < timeout:
        fs = [f for f in glob.glob(os.path.join(OUTDIR, prefix + '*.png')) if os.path.getmtime(f) > t_mark]
        fs.sort(key=lambda p: int(''.join(ch for ch in os.path.basename(p) if ch.isdigit()) or 0))
        if len(fs) > len(got):
            got = fs
            log('   %d/%d (%.0fs)' % (len(got), len(items), time.time() - t0))
        if len(got) >= len(items):
            break
        time.sleep(3)
    ok = 0
    for (dst, _, _, _), src in zip(items, got):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        io.open(dst, 'wb').write(open(src, 'rb').read())
        ok += 1
    log('  落位 %d/%d %.0fs' % (ok, len(items), time.time() - t0))
    return ok == len(items), 'ok:%d' % ok


# ---------------- 任务 ----------------
NZ_KDIR = os.path.join(MED, 'niangzi', 'kf12-ds')
NZ_BASE = ("cinematic film still, 35mm, natural light, desaturated earth palette, fine film grain, deep shadows "
           "with detail, documentary texture, 16:9, ancient China, coarse hemp cloth, plain rammed earth, "
           "no decoration")
NZ_NEG = ("chandelier, western interior, framed paintings, wallpaper, cartoon, anime, 3d, cgi, neon, "
          "oversaturated, vivid green, text, watermark, blurry, low detail, multiple objects")
EVID = {
    'NZ-55': ("extreme close-up of a small pile of ancient bronze coins with square holes on a rough wooden table, "
              "one coin worn thin at its rim, warm oil-lamp light, shallow focus"),
    'NZ-56': ("extreme close-up of one ancient bronze coin with a square hole resting in an open weathered palm, "
              "the rim worn thin and polished by use, low warm light, shallow focus"),
    'NZ-57': ("extreme close-up of a fresh break on a willow branch, pale green wood exposed, bark peeled back, "
              "one strand of thin branch hanging, cold overcast light, shallow focus"),
    'NZ-58': ("wide shot of an old willow beside a river, its trunk cut down to a short stub, thin hanging branches "
              "still green, worn stone step at the water edge, grey overcast light, quiet emptiness"),
}
EVID_DELTA = {
    'NZ-55': "the lamp flame leans and the top coin shifts a fraction",
    'NZ-56': "the fingers close a little around the coin",
    'NZ-57': "the hanging strand swings once",
    'NZ-58': "a thin branch dips and the water surface shivers",
}


def t1_nz_evid_kf():
    jobs = []
    for i, (sid, p) in enumerate(EVID.items()):
        dst = os.path.join(NZ_KDIR, sid + '.png')
        if os.path.exists(dst) and os.path.getsize(dst) > 150000:
            continue
        jobs.append((dst, NZ_BASE + ', ' + p, NZ_NEG, 71710000 + i))
    return batch_gen(jobs, 'nz_evid')


def t2_nz_evid_b():
    bdir = os.path.join(NZ_KDIR, 'b')
    jobs = []
    for i, (sid, p) in enumerate(EVID.items()):
        a = os.path.join(NZ_KDIR, sid + '.png')
        dst = os.path.join(bdir, sid + '_B.png')
        if not os.path.exists(a) or (os.path.exists(dst) and os.path.getsize(dst) > 150000):
            continue
        jobs.append((dst, NZ_BASE + ', ' + p + '. One beat later: ' + EVID_DELTA[sid] + '.', NZ_NEG, 72720000 + i))
    return batch_gen(jobs, 'nz_evidb')


def t3_nz_evid_i2v():
    man = os.path.join(HERE, 'run-nz-evid-4units.json')
    units = []
    for sid, _ in EVID.items():
        a = os.path.join(NZ_KDIR, sid + '.png')
        b = os.path.join(NZ_KDIR, 'b', sid + '_B.png')
        if not (os.path.exists(a) and os.path.exists(b)):
            return False, 'need-frames'
        units.append({'id': 'nzu-' + sid,
                      'frame': os.path.relpath(a, ROOT).replace('\\', '/'),
                      'last_frame': os.path.relpath(b, ROOT).replace('\\', '/'),
                      'src_s': 3.0,
                      'i2v_prompt': ('photoreal, ancient China, cinematic film still look, 35mm, natural light, '
                                     'desaturated earth palette, fine grain, camera locked, restrained motion; '
                                     + EVID_DELTA[sid])})
    io.open(man, 'w', encoding='utf-8', newline='\n').write(
        json.dumps({'_note': '娘子物证补镜 4 单元（3s/480P）', 'units': units}, ensure_ascii=False, indent=1))
    out = os.path.join(MED, 'niangzi', 'i2v-evid')
    r = subprocess.run([sys.executable, '-u', os.path.join(JAY, 'local-i2v', 'h3_i2v_album.py'),
                        '--repo', ROOT.replace('\\', '/'), '--lane', 'bmc', '--server', COMFY,
                        '--manifest', os.path.relpath(man, ROOT).replace('\\', '/'),
                        '--out', os.path.relpath(out, ROOT).replace('\\', '/'),
                        '--wf', 'cph4/fleet/mv-album-001-jay/local-i2v/wf_h3_i2v_768p_int8.json',
                        '--width', '832', '--height', '480', '--timeout', '5400'],
                       capture_output=True, text=True, errors='replace')
    log('  i2v rc=%d %s' % (r.returncode, (r.stdout or '')[-160:].replace('\n', ' ')))
    got = len(glob.glob(os.path.join(out, '*.mp4')))
    return (got >= 4), 'clips:%d' % got


LYRICS = [
    "说不上为什么 我变得很主动", "若爱上一个人 什么都会值得去做", "我想大声宣布 对你依依不舍",
    "连隔壁邻居都猜到我现在的感受", "河边的风 在吹着头发飘动", "牵着你的手 一阵莫名感动",
    "我想带你回我的外婆家", "一起看着日落 一直到我们都睡着", "我想就这样牵着你的手不放开",
    "爱能不能够永远单纯没有悲哀", "我想带你骑单车", "我想和你看棒球",
    "想这样没担忧 唱着歌一直走", "我想就这样牵着你的手不放开", "爱可不可以简简单单没有伤害",
    "你靠着我的肩膀", "你在我胸口睡着", "像这样的生活 我爱你你爱我",
    "想简简单单爱", "说不上为什么 我变得很主动",
    "若爱上一个人 什么都会值得去做", "我想大声宣布 对你依依不舍", "河边的风 在吹着头发飘动",
    "牵着你的手 一阵莫名感动", "我想就这样牵着你的手不放开", "爱能不能够永远单纯没有悲哀",
    "你靠着我的肩膀", "你在我胸口睡着", "像这样的生活 我爱你你爱我", "想简简单单爱",
]


def t4_jd_subs():
    """按 6s/镜生成 .ass（30 条）"""
    out = os.path.join(MED, 'jd-anime', 'JD-LYRICS-30.ass')
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1344
PlayResY: 768
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,Microsoft YaHei,46,&H00F0F0F0,&H000000FF,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,0,2,2,80,80,64,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def ts(t):
        h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
        return '%d:%02d:%05.2f' % (h, m, s)
    lines = []
    for i, ly in enumerate(LYRICS):
        a, b = i * 6.0 + 0.4, i * 6.0 + 5.6
        lines.append('Dialogue: 0,%s,%s,Main,,0,0,0,,%s' % (ts(a), ts(b), ly))
    io.open(out, 'w', encoding='utf-8', newline='\n').write(head + '\n'.join(lines) + '\n')
    log('  字卡 -> %s (%d 条)' % (os.path.basename(out), len(LYRICS)))
    return os.path.exists(out), 'events:%d' % len(LYRICS)


def t5_jd_v3():
    src = os.path.join(MED, 'jd-anime', 'JD-MASTER-182s-v1.mp4')
    ass = os.path.join(MED, 'jd-anime', 'JD-LYRICS-30.ass')
    dst = os.path.join(MED, 'jd-anime', 'JD-MASTER-182s-v3-warm-subs.mp4')
    if not (os.path.exists(src) and os.path.exists(ass)):
        return False, 'need-src-or-ass'
    # 字幕滤镜按 cwd 相对路径（Windows 绝对路径的冒号转义极易炸）
    work = os.path.dirname(dst)
    vf = ("eq=brightness=0.045:contrast=1.04:saturation=1.06:gamma_r=1.02:gamma_b=0.985,"
          "unsharp=3:3:0.25,ass=%s" % os.path.basename(ass))
    r = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', os.path.basename(src), '-vf', vf,
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-an',
                        os.path.basename(dst)],
                       capture_output=True, text=True, errors='replace', cwd=work)
    log('  v3 rc=%d %s' % (r.returncode, (r.stderr or '')[-140:]))
    return (r.returncode == 0 and os.path.exists(dst)), ('ok' if r.returncode == 0 else 'fail')


def t6_probe_768():
    man = os.path.join(HERE, 'run-probe-768.json')
    units = [
        {'id': 'p768-jd-T08', 'frame': 'media/mv-album-001-jay/jd-anime/kf30/T08.png',
         'last_frame': 'media/mv-album-001-jay/jd-anime/kf30b/T08_B.png', 'src_s': 3.0,
         'i2v_prompt': ('2D cel-shaded anime, flat color, thin ink outline, 1990s TV anime, hold the hand-drawn '
                        'look; two teenagers seen from behind on a river embankment at sunset, leaning slightly '
                        'toward each other, camera locked')},
        {'id': 'p768-nz-NZ-21', 'frame': 'media/mv-album-001-jay/niangzi/kf12-ds/NZ-21.png',
         'last_frame': 'media/mv-album-001-jay/niangzi/kf12-ds/b/NZ-21_B.png', 'src_s': 4.0,
         'i2v_prompt': ('photoreal, ancient northern China, 35mm, natural light, desaturated earth palette; a lone '
                        'traveller walking away along a dune ridge in blowing sand, camera locked')},
    ]
    io.open(man, 'w', encoding='utf-8', newline='\n').write(
        json.dumps({'_note': '两片各 1 镜 768P 试烧', 'units': units}, ensure_ascii=False, indent=1))
    out = os.path.join(MED, 'probe-768')
    r = subprocess.run([sys.executable, '-u', os.path.join(JAY, 'local-i2v', 'h3_i2v_album.py'),
                        '--repo', ROOT.replace('\\', '/'), '--lane', 'bmc', '--server', COMFY,
                        '--manifest', os.path.relpath(man, ROOT).replace('\\', '/'),
                        '--out', os.path.relpath(out, ROOT).replace('\\', '/'),
                        '--wf', 'cph4/fleet/mv-album-001-jay/local-i2v/wf_h3_i2v_768p_int8.json',
                        '--width', '1344', '--height', '768', '--timeout', '7200'],
                       capture_output=True, text=True, errors='replace')
    log('  768P rc=%d %s' % (r.returncode, (r.stdout or '')[-160:].replace('\n', ' ')))
    got = len(glob.glob(os.path.join(out, '*.mp4')))
    return got >= 2, 'clips:%d' % got


def t7_gate():
    files = [os.path.join(MED, 'jd-anime', 'JD-MASTER-182s-v3-warm-subs.mp4'),
             os.path.join(MED, 'niangzi', 'i2v-12', 'NZ-I2V12-CUT-v3.mp4')]
    rows = []
    for p in files:
        if not os.path.exists(p):
            continue
        j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                                       'format=duration,size:stream=width,height,r_frame_rate',
                                       '-of', 'json', p], capture_output=True, text=True).stdout or '{}')
        st = (j.get('streams') or [{}])[0]
        dur = float((j.get('format') or {}).get('duration') or 0)
        rf = subprocess.run(['ffmpeg', '-v', 'info', '-i', p, '-an', '-vf',
                             'blackdetect=d=0.30:pic_th=0.90:pix_th=0.10,freezedetect=n=0.001:d=0.50',
                             '-f', 'null', '-'], capture_output=True, text=True, errors='replace')
        txt = rf.stderr or ''
        rows.append({'file': os.path.basename(p), 'dur': round(dur, 2), 'w': st.get('width'), 'h': st.get('height'),
                     'black': len([l for l in txt.splitlines() if 'black_start' in l]),
                     'freeze': len([l for l in txt.splitlines() if 'freeze_start' in l])})
    out = os.path.join(JAY, 'jd-nz-lane', 'GATE-LATEST.json')
    io.open(out, 'w', encoding='utf-8', newline='\n').write(json.dumps(rows, ensure_ascii=False, indent=1))
    ok = all(r['black'] == 0 and r['freeze'] == 0 for r in rows) and len(rows) >= 2
    log('  交付闸 %s' % rows)
    return ok, 'rows:%d' % len(rows)


TASKS = [('1', 'NZ-EVID-KF', 'gpu', t1_nz_evid_kf),
         ('2', 'NZ-EVID-B', 'gpu', t2_nz_evid_b),
         ('3', 'NZ-EVID-I2V', 'gpu', t3_nz_evid_i2v),
         ('4', 'JD-SUBS', 'cpu', t4_jd_subs),
         ('5', 'JD-V3', 'cpu', t5_jd_v3),
         ('6', 'PROBE-768', 'gpu', t6_probe_768),
         ('7', 'GATE', 'cpu', t7_gate)]


def run_all(only=None, force=False):
    if not lock():
        log('skip: 另一实例持锁')
        return 0
    try:
        st = load_state()
        for num, name, lane, fn in TASKS:
            if only and only not in (num, name):
                continue
            rec = st.setdefault(name, {'status': 'PENDING', 'tries': 0})
            if rec['status'] == 'DONE' and not force:
                continue
            if rec['status'] == 'FAILED' and rec.get('tries', 0) >= MAX_TRIES and not force:
                continue
            busy = gpu_busy()
            if busy is None:
                log('skip: ComfyUI 不可用')
                return 2
            if lane == 'gpu' and busy:
                log('让路: 显卡积压（%s 下轮再试）' % name)
                continue
            log('run %s %s' % (num, name))
            try:
                ok, msg = fn()
            except Exception as e:
                ok, msg = False, 'exc:%r' % e
            rec['tries'] = rec.get('tries', 0) + (0 if ok else 1)
            rec['status'] = 'DONE' if ok else ('FAILED' if rec['tries'] >= MAX_TRIES else 'PENDING')
            rec['last'], rec['ts'] = msg, time.strftime('%F %T')
            save_state(st)
            log('  %s -> %s (%s)' % (name, rec['status'], msg))
        return 0
    finally:
        unlock()


def status():
    st = load_state()
    print('== pipeline ==')
    for num, name, lane, _ in TASKS:
        r = st.get(name, {})
        print('  %s %-12s %-4s %-8s tries=%s  %s' % (num, name, lane, r.get('status', 'PENDING'),
                                                     r.get('tries', 0), r.get('last', '')))
    b = gpu_busy()
    print('  comfy:', 'busy' if b else ('idle' if b is False else 'DOWN'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--drain', action='store_true')
    ap.add_argument('--tick', action='store_true')
    ap.add_argument('--status', action='store_true')
    ap.add_argument('--run')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    if a.status:
        status()
    elif a.run:
        sys.exit(run_all(only=a.run, force=a.force))
    else:
        sys.exit(run_all())

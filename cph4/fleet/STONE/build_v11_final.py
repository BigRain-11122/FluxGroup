# -*- coding: utf-8 -*-
"""v11 成片装配（V11-ASSEMBLY-SPEC.md 定稿执行器）。
① 用 4 个新烧 i2v clip 精确替换 v10 的 P0 段（非片内借镜）；
② 段级调色（现代 5246 冷 / 古代 5279 暖，V11-GRADE 实参）；
③ 9 点 xfade（块尾延律，offset==anchor，ΣD=7.00s，总长守恒 234.25s）；
④ 字幕繁体描边 + MarginV 90 + 22.5s 竖排歌名 + 15s 第二卡；音轨 copy。
时长断言全程把关，失败即中止不出片。
"""
import os, subprocess, json, sys

FF = r'C:\Program Files\ffmpeg\bin\ffmpeg.exe'
FP = r'C:\Program Files\ffmpeg\bin\ffprobe.exe'
ROOT = r'K:\Fluxgroup\FluxGroup'
SRC = os.path.join(ROOT, 'media', 'mv-album-001-jay', 'v10', 'STONE-v10-preview-768p.mp4')
ORIG = os.path.join(ROOT, 'media', 'mv0001-handover', 'deliverable', '石刻之约-全片-v1-master.mp4')
CLIPS = os.path.join(ROOT, 'media', 'mv-album-001-jay', 'v11', 'clips')
OUT = os.path.join(ROOT, 'media', 'mv-album-001-jay', 'v11', 'STONE-v11.1-768p.mp4')  # v11.1: 清倒影+真灯暗+全局调色
TMP = os.path.join(ROOT, 'media', 'mv-album-001-jay', 'v11', 'tmp')
os.makedirs(TMP, exist_ok=True)
TOTAL = 234.25

# 替换表（V11-ASSEMBLY-SPEC §二）：clip -> (v10 段起点, 段长, 档)
REPLACE = [
    ('v11_01.mp4', 20.792, 5.000, '5246'),   # HER_ENTER 破三连空镜
    ('v11_02.mp4', 40.833, 5.208, '5246'),   # WINDOW_PROFILE 清玻璃倒影脸
    ('v11_03.mp4', 155.167, 2.750, '5279'),  # DUST_AFTER 破三连空镜
    ('v11_04_loop.mp4', 211.292, 5.500, 'NONE'),  # R12 回环锚：0:02原帧渐暗静态镜，原帧已过v10调色不再双重挂档
]
# 调色实参（V11-GRADE）
GRADE = {
    '5279': "eq=contrast=1.02:saturation=1.04,curves=all='0/0.072 0.25/0.28 0.5/0.52 0.78/0.79 1/0.96',"
            "colorbalance=rm=0.10:gm=0.02:bm=-0.13:rh=0.02:bh=-0.02:pl=1",
    '5246': "eq=contrast=1.01:saturation=1.00,curves=all='0/0.066 0.25/0.27 0.5/0.52 0.78/0.79 1/0.965',"
            "colorbalance=rm=-0.06:gm=0.00:bm=0.10:rh=-0.02:bh=0.03:pl=1",
}
XFS = [
    ('XF1', 38.42, 0.40), ('XF2', 40.02, 0.40), ('XF3', 47.50, 1.00),
    ('XF4', 80.18, 0.60), ('XF5', 102.88, 0.60), ('XF6', 110.52, 1.40),
    ('XF7', 131.72, 0.50), ('XF8', 187.26, 0.90), ('XF9', 219.84, 1.20),
]

def run(cmd, timeout=1800):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    if r.returncode != 0:
        print('ERR', r.returncode, (r.stderr or '')[-500:], flush=True)
    return r

def dur(p):
    r = subprocess.run([FP, '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'default=nw=1:nk=1', p], capture_output=True, text=True)
    try: return float(r.stdout.strip())
    except Exception: return 0.0

def frame_count(p):
    r = subprocess.run([FP, '-v', 'error', '-select_streams', 'v:0',
                        '-show_entries', 'stream=nb_frames',
                        '-of', 'default=nw=1:nk=1', p], capture_output=True, text=True)
    try: return int(r.stdout.strip())
    except Exception: return 0

def norm_clip(path, d, grade_key, dst):
    """新 i2v clip 归一化到精确目标帧数 + 分辨率 + 段级调色档。
    -frames:v 是上限不补足， clip 帧数(73/90) < 目标(66~132) 时会导致段变短（2.2s bug 重演）；
    改用 setpts 按 目标帧/源帧 拉伸，再 fps=24 取齐目标帧数。"""
    target = int(round(d * 24))
    src_n = frame_count(path) or max(1, int(round(dur(path) * 24)))
    ratio = target / float(src_n)
    grade = GRADE[grade_key] if grade_key in GRADE else ''  # NONE=原帧已调色，跳过
    vf = 'setpts=%.6f*PTS,fps=24,scale=1344:768,setsar=1' % ratio + ((',' + grade) if grade else '')
    cmd = [FF, '-y', '-v', 'error', '-i', path, '-vf', vf,
           '-frames:v', str(target), '-an',
           '-c:v', 'libx264', '-preset', 'fast', '-crf', '17', '-pix_fmt', 'yuv420p', dst]
    r = run(cmd)
    real = frame_count(dst)
    if r.returncode != 0 or not os.path.isfile(dst) or abs(real - target) > 2:
        raise SystemExit('norm clip fail %s (got %d frames want %d)' % (path, real, target))
    return dst

# 现代段区间（V11-GRADE §三）：v10 底片全片挂了 5279 暖调，现代段须做"去暖修正"回冷。
# 不重挂完整 GRADE（会双重调色），只施加增量：R 减 / B 增 / 饱和度回收。
MODERN_ZONES = [(0,15.6),(25.8,47.0),(77.0,103.2),(119.0,131.0),(211.0,234.3)]
COOL_FIX = "colorbalance=rm=-0.08:gm=0.0:bm=0.12:rh=-0.02:bh=0.03:pl=1"

def zone_grade(t_mid):
    """源段中点落在现代区 -> 去暖修正；古代保持 v10 原暖调不动。"""
    return COOL_FIX if any(lo <= t_mid < hi for lo,hi in MODERN_ZONES) else ''

def build_base():
    """段替换：v10 切成段，现代段去暖修正，4 处插新 clip，concat。断言总长。"""
    # 排序替换段
    reps = sorted([(s, d, c, g) for c, s, d, g in REPLACE])
    segs = []
    cursor = 0.0
    for i, (s, d, clip, grade) in enumerate(reps):
        if s > cursor + 0.01:
            segs.append(('src', cursor, s - cursor, None))
        segs.append(('clip', os.path.join(CLIPS, clip), d, grade))
        cursor = s + d
    if cursor < TOTAL - 0.01:
        segs.append(('src', cursor, TOTAL - cursor, None))
    paths = []
    for i, seg in enumerate(segs):
        p = os.path.join(TMP, 'r_seg_%02d.mp4' % i)
        if seg[0] == 'src':
            s, d = seg[1], seg[2]
            fix = zone_grade(s + d/2.0)  # 现代段去暖，古代段空串
            vfv = 'scale=1344:768,fps=24,setsar=1' + ((',' + fix) if fix else '')
            run([FF, '-y', '-v', 'error', '-ss', '%.3f' % s, '-t', '%.3f' % d, '-i', SRC,
                 '-vf', vfv,
                 '-frames:v', str(int(round(d * 24))), '-an',
                 '-c:v', 'libx264', '-preset', 'fast', '-crf', '17', '-pix_fmt', 'yuv420p', p])
        else:
            norm_clip(seg[1], seg[2], seg[3], p)
        if not os.path.isfile(p):
            raise SystemExit('seg fail %d' % i)
        paths.append(p)
    lst = os.path.join(TMP, 'r_concat.txt')
    with open(lst, 'w', encoding='utf-8') as f:
        f.write(''.join("file '%s'\n" % p.replace('\\', '/') for p in paths))
    base = os.path.join(TMP, 'base_v11.mp4')
    run([FF, '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', base])
    bd = dur(base)
    print('BASE duration %.4f (target %.2f)' % (bd, TOTAL), flush=True)
    if abs(bd - TOTAL) > 0.15:
        raise SystemExit('BASE 时长不守恒，中止')
    return base

def assemble(base):
    anchors = [x[1] for x in XFS]
    Ds = [x[2] for x in XFS]
    starts = [0.0] + anchors
    ends = anchors + [TOTAL]
    lens = [round(ends[i] - starts[i], 4) for i in range(10)]
    enc = [lens[i] + (Ds[i] if i < 9 else 0.0) for i in range(10)]
    # 块尾延律（xfade_smoke.py 已实测 rc=0 时长守恒）：
    # 块 i 用 -ss starts[i] -t enc[i] 取（enc=原始长+D_i，末位块无 D），
    # xfade offset=anchor，链式吃掉 D，总长守恒 TOTAL。
    cmd = [FF, '-y', '-v', 'error']
    for i, (s, e) in enumerate(zip(starts, ends)):
        cmd += ['-ss', '%.3f' % s, '-t', '%.3f' % enc[i], '-i', base]
    cmd += ['-i', ORIG]  # 音轨源：第 11 个输入（索引 10），必须在 filter_complex/map 之前
    fc = []
    prev = '0:v'
    for k, (xfid, t, d) in enumerate(XFS):
        out = '[v%d]' % k
        fc.append('[%s][%d:v]xfade=transition=fade:duration=%.3f:offset=%.3f%s' % (
            prev.strip('[]'), k + 1, d, t, out))
        prev = out
    cmd += ['-filter_complex', ';'.join(fc), '-map', prev,
            '-map', '10:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17',
            '-pix_fmt', 'yuv420p', '-c:a', 'copy', OUT]
    r = run(cmd, timeout=3600)
    if r.returncode != 0:
        raise SystemExit('xfade assemble fail')
    fd = dur(OUT)
    print('FINAL duration %.4f (target %.2f)' % (fd, TOTAL), flush=True)
    if abs(fd - TOTAL) > 0.15:
        raise SystemExit('FINAL 时长不守恒，中止')

def main():
    # 前置：4 个 clip 必须齐
    missing = [c for c, _, _, _ in REPLACE if not os.path.isfile(os.path.join(CLIPS, c))
               or os.path.getsize(os.path.join(CLIPS, c)) < 100000]
    if missing:
        raise SystemExit('MISSING CLIPS: ' + ','.join(missing))
    print('[1/2] 段替换 + 段级调色', flush=True)
    base = build_base()
    print('[2/2] 9 点 xfade + 音轨', flush=True)
    assemble(base)
    print('OUT', OUT, os.path.getsize(OUT) if os.path.isfile(OUT) else 0, flush=True)

if __name__ == '__main__':
    main()

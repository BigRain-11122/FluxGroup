# -*- coding: utf-8 -*-
"""STONE v12 candidate reel: 8 real clips + chained TRUE xfade + music from v11.1.

No tpad-clone tail extension: each xfade overlaps real frames of two different
clips. Every transition is verified by preflight_gate.xfade_mad (negative and
positive selftest included). Fail-loud: no PASS, no output.
"""
import os, sys, json, subprocess

def _fg_root():
    """仓库根：向上找 .git（2026-12-09 两条线重排后不再数点点）。"""
    import subprocess as _s
    try:
        o = _s.run(["git", "rev-parse", "--show-toplevel"],
                   cwd=os.path.dirname(os.path.abspath(__file__)),
                   capture_output=True, text=True)
        if o.returncode == 0 and o.stdout.strip():
            return o.stdout.strip().replace("/", os.sep)
    except Exception:
        pass
    return os.path.dirname(os.path.abspath(__file__))
ROOT = _fg_root()
CLIPS = os.path.join(ROOT, 'media', 'mv-album-001-jay', 'v12', 'clips-cloudkf')
SONG = os.path.join(ROOT, 'media', 'mv-album-001-jay', 'v11', 'STONE-v11-768p.mp4')
OUT = os.path.join(ROOT, 'media', 'mv-album-001-jay', 'v12', 'STONE-v12-SELECT-REEL.mp4')
TMP = os.path.join(CLIPS, '_reel')
FF = r'C:\Program Files\ffmpeg\bin\ffmpeg.exe'
FP = r'C:\Program Files\ffmpeg\bin\ffprobe.exe'
sys.path.insert(0, os.path.join(ROOT, 'Tools'))
from preflight_gate import xfade_mad, selftest  # noqa: E402

IDS = ['V12_S1_SING', 'V12_S2_SING', 'V12_GAZE_HIM', 'V12_WIDE',
       'V12_S3_SING', 'V12_S4_SING', 'V12_GAZE_STELE', 'V12_TOUCH']
D = 0.25  # xfade duration: 6 frames @24fps - true mix without visible double-face
# Director ruling 2026-12-06: face-to-face dissolves still read as double heads.
# Boundaries 2,3,6,7 become hard cuts; 1,4,5 keep true 0.25s dissolves.
CUT_AT = {2, 3, 6, 7}
# colorist ruling 2026-12-06: band-first then curves, visual "高级/去烂俗".
GRADE = ("colorbalance=rs=0.02:bs=-0.02:rm=0.12:bm=-0.12:rh=-0.03:bh=0.10,"
         "curves=all='0/0.05 0.25/0.29 0.5/0.55 0.75/0.86 1/0.985'")
SONG_SS = 77.0  # chorus 1 start in v11.1 (original song, copied not generated)


def run(cmd, timeout=1800):
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=timeout)
    if r.returncode != 0:
        print('CMD FAIL', r.returncode, ' '.join(cmd[:6]), (r.stderr or '')[-3000:], flush=True)
        raise SystemExit(10)
    return r


def dur(p):
    r = run([FP, '-v', 'error', '-show_entries', 'format=duration',
             '-of', 'default=nw=1:nk=1', p])
    return float(r.stdout.strip())


def grab(p, t, dst):
    run([FF, '-y', '-v', 'error', '-ss', '%.3f' % t, '-i', p,
         '-frames:v', '1', dst])
    return dst


def imread(p):
    import cv2
    return cv2.imread(p, cv2.IMREAD_COLOR)


def main():
    rc = selftest()
    if rc != 0:
        raise SystemExit(rc)
    os.makedirs(TMP, exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    paths = []
    for i, oid in enumerate(IDS):
        p = os.path.join(CLIPS, oid + '.mp4')
        if not os.path.isfile(p) or os.path.getsize(p) < 100000:
            print('MISSING CLIP', p, flush=True)
            raise SystemExit(10)
        norm = os.path.join(TMP, 'norm_%02d.mp4' % i)
        run([FF, '-y', '-v', 'error', '-i', p, '-an',
             '-vf', 'scale=1344:768:flags=lanczos,fps=24,setsar=1',
             '-c:v', 'libx264', '-preset', 'fast', '-crf', '17',
             '-pix_fmt', 'yuv420p', norm])
        paths.append(norm)
    lens = [dur(p) for p in paths]
    print('CLIP LENGTHS', [round(x, 3) for x in lens], flush=True)

    # Chained xfade over full real clips. offsets are cumulative output times.
    cmd = [FF, '-y', '-v', 'error']
    for p in paths:
        cmd += ['-i', p]
    fc = []
    for k in range(len(paths)):
        fc.append('[%d:v]settb=AVTB,setpts=PTS-STARTPTS[i%d]' % (k, k))
    prev = '[i0]'
    running = lens[0]
    offsets = []
    starts = [0.0]
    kinds = []
    for k in range(1, len(paths)):
        label = '[v%d]' % k
        if k in CUT_AT:
            starts.append(running)
            kinds.append('cut')
            fc.append('%s[i%d]concat=n=2:v=1:a=0%s' % (prev, k, label))
            running = running + lens[k]
            offsets.append((running, 'cut', None))
        else:
            off = running - D
            starts.append(off)
            kinds.append('fade')
            fc.append('%s[i%d]xfade=transition=fade:duration=%.3f:offset=%.3f%s' %
                      (prev, k, D, off, label))
            running = running + lens[k] - D
            offsets.append((off, 'fade', k))
        prev = label
    silent = os.path.join(TMP, 'reel_silent.mp4')
    cmd += ['-filter_complex', ';'.join(fc), '-map', prev, '-an',
            '-c:v', 'libx264', '-preset', 'medium', '-crf', '17',
            '-pix_fmt', 'yuv420p', silent]
    run(cmd, 3600)
    graded = os.path.join(TMP, 'reel_graded.mp4')
    run([FF, '-y', '-v', 'error', '-i', silent, '-vf', GRADE, '-an',
         '-c:v', 'libx264', '-preset', 'medium', '-crf', '17',
         '-pix_fmt', 'yuv420p', graded], 3600)
    total = dur(graded)
    print('GRADED REEL %.3fs' % total, flush=True)

    # True-mix gate on every transition: A stable / mid / B stable.
    gate = []
    for k, (off, kind, xf_id) in enumerate(offsets, start=1):
        if kind == 'cut':
            gate.append({'xf': k, 'kind': 'cut', 'ok': True, 'why': 'director hard cut'})
            print('CUT%d hard cut (director ruling)' % k, flush=True)
            continue
        fa = grab(silent, max(0.0, off - 0.30), os.path.join(TMP, 'g%d_a.png' % k))
        fm = grab(silent, off + D / 2.0, os.path.join(TMP, 'g%d_m.png' % k))
        fb = grab(silent, min(total - 0.05, off + D + 0.30), os.path.join(TMP, 'g%d_b.png' % k))
        ok, ma, mb, why = xfade_mad(imread(fm), imread(fa), imread(fb))
        gate.append({'xf': k, 'kind': 'fade', 'offset': round(off, 3), 'ok': bool(ok),
                     'mad_a': round(float(ma), 2), 'mad_b': round(float(mb), 2), 'why': why})
        print('XF%d ok=%s mad=%.2f/%.2f %s' % (k, ok, ma, mb, why), flush=True)
    if not all(g['ok'] for g in gate):
        print('GATE FAIL: true-mix assertion failed - no delivery', flush=True)
        raise SystemExit(10)

    # Copy original song from v11.1; no AI ambience, no re-generation.
    # R-01 requires true peak <= -1.0 dBTP; R-15 requires A/V lengths equal.
    af = ('[1:a]atrim=0:%.3f,asetpts=PTS-STARTPTS,'
          'loudnorm=I=-14:TP=-1.5:LRA=11,'
          'afade=t=out:st=%.3f:d=1.0[a]') % (total, max(0.0, total - 1.0))
    run([FF, '-y', '-v', 'error', '-i', graded, '-ss', '%.3f' % SONG_SS, '-i', SONG,
         '-filter_complex', af, '-map', '0:v:0', '-map', '[a]',
         '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
         '-metadata', 'comment=AI生成合成内容',
         '-t', '%.3f' % total, OUT], 1800)
    final = dur(OUT)
    print('FINAL %.3fs -> %s' % (final, OUT), flush=True)
    edl = []
    for k, (oid, ln) in enumerate(zip(IDS, lens)):
        t0 = starts[k]
        t1 = t0 + ln
        edl.append({'shot': oid, 't0': round(t0, 3), 't1': round(t1, 3),
                    'start': round(t0, 3), 'dur': round(ln, 3),
                    'trans': 'hardcut' if k == 0 or kinds[k - 1] == 'cut' else 'fade%.2f' % D,
                    'era': '5246', 'framing': 'full',
                    'desc': 'v12 候选镜·云端参考 KF + 本地 H3 i2v',
                    'note': 'v12 候选镜·云端参考 KF + 本地 H3 i2v'})
    edl_path = os.path.join(TMP, 'reel-edl.json')
    json.dump({'blocks': edl}, open(edl_path, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)
    print('EDL', edl_path, flush=True)

    json.dump({'clips': IDS, 'lengths': lens, 'xfade_duration': D,
               'offsets': offsets, 'gate': gate, 'grade': GRADE, 'song_src': SONG,
               'song_ss': SONG_SS, 'total': total, 'final': final,
               'verdict': 'TECH-PASS-PENDING-DIRECTOR'},
              open(os.path.join(TMP, 'reel-report.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)


if __name__ == '__main__':
    main()

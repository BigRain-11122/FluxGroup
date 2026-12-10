# -*- coding: utf-8 -*-
"""Batch Wav2Lip for STONE singing shots, driven by the ORIGINAL song segments.

Outputs silent blended clips (no AI audio) to subsidiaries/media/.../v12/clips-lipsync/.
Wav2Lip license is research/non-commercial: internal R&D use only.
"""
import os, json, subprocess, sys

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
W2L = r'K:\Fluxgroup\.tools\Wav2Lip'
CKPT = os.path.join(W2L, 'checkpoints', 'wav2lip_gan.pth')
PY = r'D:\ComfyUI\python_embeded\python.exe'
FF = r'C:\Program Files\ffmpeg\bin\ffmpeg.exe'
SONG_WAV = os.path.join(ROOT, 'media', 'mv-album-001-jay', 'v12', '_stone_song.wav')
SRC = os.path.join(ROOT, 'media', 'mv-album-001-jay', 'v12', 'clips-cloudkf')
OUT = os.path.join(ROOT, 'media', 'mv-album-001-jay', 'v12', 'clips-lipsync')
TMP = os.path.join(OUT, '_tmp')
os.makedirs(OUT, exist_ok=True)
os.makedirs(TMP, exist_ok=True)

# shot id -> original-song start time in v11.1 (from reel EDL, SONG_SS=77.0)
JOBS = [
    ('V12_S1_SING', 77.000),
    ('V12_S2_SING', 80.958),
    ('V12_S3_SING', 94.250),
    ('V12_S4_SING', 98.208),
]

for sid, t0 in JOBS:
    face = os.path.join(SRC, sid + '.mp4')
    if not os.path.isfile(face):
        print('MISSING', face, flush=True)
        continue
    audio = os.path.join(TMP, sid + '_audio.wav')
    raw = os.path.join(TMP, sid + '_raw.mp4')
    silent = os.path.join(TMP, sid + '_silent.mp4')
    dst = os.path.join(OUT, sid + '.mp4')
    print('JOB', sid, 'song_start', t0, flush=True)
    subprocess.run([FF, '-y', '-v', 'error', '-ss', '%.3f' % t0, '-t', '4.60',
                    '-i', SONG_WAV, '-c:a', 'pcm_s16le', audio], check=True)
    env = dict(os.environ)
    env['PYTHONIOENCODING'] = 'utf-8'
    env['PYTHONUTF8'] = '1'
    r = subprocess.run([PY, '_run.py', '--checkpoint_path', CKPT,
                        '--face', face, '--audio', audio, '--outfile', raw,
                        '--pads', '0', '10', '0', '0',
                        '--face_det_batch_size', '8', '--wav2lip_batch_size', '64',
                        '--nosmooth'], cwd=W2L, env=env,
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0 or not os.path.isfile(raw):
        print('W2L FAIL', sid, (r.stderr or '')[-500:], flush=True)
        continue
    subprocess.run([FF, '-y', '-v', 'error', '-i', raw, '-an', '-c:v', 'copy', silent], check=True)
    r2 = subprocess.run([PY, os.path.join(ROOT, 'Tools', 'wav2lip_blend.py'),
                         face, silent, dst], env=env,
                        capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r2.returncode != 0:
        print('BLEND FAIL', sid, (r2.stderr or '')[-500:], flush=True)
        continue
    print('DONE', sid, os.path.getsize(dst), flush=True)
print('BATCH DONE', flush=True)

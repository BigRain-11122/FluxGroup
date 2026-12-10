# -*- coding: utf-8 -*-
"""Extract word-level lyric timings from the original song track with faster-whisper.

Output: subsidiaries/media/mv-album-001-jay/v12/lyric-words.json
No audio generation: reads the existing song from v11.1 master.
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
FILM = os.path.join(ROOT, 'media', 'mv-album-001-jay', 'v11', 'STONE-v11-768p.mp4')
WAV = os.path.join(ROOT, 'media', 'mv-album-001-jay', 'v12', '_stone_song.wav')
OUT = os.path.join(ROOT, 'media', 'mv-album-001-jay', 'v12', 'lyric-words.json')
FF = r'C:\Program Files\ffmpeg\bin\ffmpeg.exe'

subprocess.run([FF, '-y', '-v', 'error', '-i', FILM, '-vn',
                '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', WAV], check=True)
print('AUDIO', os.path.getsize(WAV), flush=True)

from faster_whisper import WhisperModel  # noqa: E402

model = WhisperModel('small', device='cpu', compute_type='int8')
segments, info = model.transcribe(
    WAV, language='zh', word_timestamps=True, beam_size=5,
    initial_prompt='原创男声《石刻之约》歌词：深白色的玄武岩，刻着未知的契约……')
words = []
for seg in segments:
    for w in (seg.words or []):
        words.append({'word': w.word.strip(), 'start': round(float(w.start), 3),
                      'end': round(float(w.end), 3),
                      'probability': round(float(w.probability), 3)})
print('WORDS', len(words), 'LANG', info.language, flush=True)
json.dump({'source': FILM, 'model': 'faster-whisper-small-int8', 'words': words},
          open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('OUT', OUT, flush=True)

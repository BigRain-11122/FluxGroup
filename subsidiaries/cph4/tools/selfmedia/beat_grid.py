# -*- coding: utf-8 -*-
"""beat_grid.py — estimate tempo + beat grid from the song, and dump it for cut snapping."""
import io, json, subprocess, sys
import numpy as np

SONG = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv0001-handover\audio\mv001_source_320k.mp3"
OUT = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv-album-001-original\.beat-grid.json"

SR = 22050
# decode first 200s mono float32
p = subprocess.run(["ffmpeg", "-v", "error", "-i", SONG, "-t", "200", "-ac", "1", "-ar", str(SR),
                    "-f", "f32le", "-"], capture_output=True)
x = np.frombuffer(p.stdout, dtype=np.float32)
print("samples", len(x), "=%.1fs" % (len(x) / SR), flush=True)

# onset envelope: positive diff of short-time energy
hop = 512
win = 1024
frames = 1 + (len(x) - win) // hop
energy = np.array([np.sum(x[i * hop:i * hop + win] ** 2) for i in range(frames)])
energy = np.log1p(energy * 100)
onset = np.diff(energy, prepend=energy[0])
onset[onset < 0] = 0
onset = onset - np.convolve(onset, np.ones(16) / 16, mode="same")
onset[onset < 0] = 0
fps_e = SR / hop

# autocorrelation over plausible beat periods (60-180 BPM)
ac = np.correlate(onset, onset, mode="full")[len(onset) - 1:]
min_lag = int(fps_e * 60 / 180)
max_lag = int(fps_e * 60 / 60)
seg = ac[min_lag:max_lag]
lag = int(np.argmax(seg)) + min_lag
bpm = 60.0 * fps_e / lag
# refine with harmonics: prefer 2x if the half-lag is also strong
for mult in (2.0, 1.0, 0.5):
    cand = bpm * mult
    if 70 <= cand <= 160:
        bpm = cand
        break
period = 60.0 / bpm
print("BPM≈%.2f  period=%.3fs" % (bpm, period), flush=True)

beats = [round(i * period, 3) for i in range(int(200 / period) + 1)]
# downbeat guess: strongest onset phase
phase_scores = []
for off in np.arange(0, period, 0.02):
    s = sum(onset[int((b + off) * fps_e)] for b in beats[:120] if int((b + off) * fps_e) < len(onset))
    phase_scores.append((s, float(off)))
phase_scores.sort(reverse=True)
offset = phase_scores[0][1]
print("beat offset≈%.2fs" % offset, flush=True)

beats = [round(b + offset, 3) for b in beats if b + offset < 235]
grid = {"bpm": round(bpm, 2), "period_s": round(period, 4), "offset_s": round(offset, 3),
        "beats": beats, "bar_s": round(period * 4, 3),
        "bars": [round(offset + i * period * 4, 3) for i in range(int(235 / (period * 4)) + 1)]}
io.open(OUT, "w", encoding="utf-8").write(json.dumps(grid, ensure_ascii=False, indent=1))
print("bars:", grid["bars"][:8], "... total", len(grid["bars"]))
print("wrote", OUT)

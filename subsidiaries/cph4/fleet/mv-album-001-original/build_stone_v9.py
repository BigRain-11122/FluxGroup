# -*- coding: utf-8 -*-
"""v9 build: semantic edit + per-shot RELIGHT (single-source feel) + bloom + typography + water shadow."""
import io, json, os, re, subprocess, time

JAY = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv-album-001-jay"
PLAN = os.path.join(JAY, ".assembly-plan-v9.json")
LRC = os.path.join(JAY, "lyrics", "石刻之约.lrc")
SONG = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv0001-handover\audio\mv001_source_320k.mp3"
MED = r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay"
SEG = os.path.join(MED, "v9", "seg768")
REL = os.path.join(MED, "release")
ASS = os.path.join(MED, "v9", "stone-subs-v9.ass")
RAW = os.path.join(MED, "v9", "_concat768.mp4")
CAU = os.path.join(MED, "finishing", "caustics-10s.mp4")
OUT = os.path.join(REL, "STONE-v9-768p.mp4")
for d in (SEG, REL, os.path.dirname(ASS)):
    os.makedirs(d, exist_ok=True)

W, H, FPS, TOTAL = 1344, 768, 24, 234.25
plan = json.load(io.open(PLAN, encoding="utf-8"))
FRAMES = {}
_cum = 0.0
_prev = 0
for _p in plan:
    _cum += _p["dur"]
    _now = int(round(_cum * FPS))
    FRAMES[_p["id"]] = max(2, _now - _prev)
    _prev = _now


# relight: filmic highlight rolloff + warm unify + soft bloom (kills "studio multi-point" look)
GRADE = ("eq=contrast=1.02:saturation=1.12,"
         "curves=all='0/0.02 0.25/0.27 0.5/0.52 0.78/0.79 1/0.97',"
         "colorbalance=rm=0.02:bm=0.0,vignette=0.10")
BLOOM = ("split[bs][bb];[bb]gblur=sigma=11,eq=brightness=-0.05:contrast=0.9[bg];"
         "[bs][bg]blend=all_mode=screen:all_opacity=0.13")


def cdur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                        "default=nw=1:nk=1", p], capture_output=True, text=True, timeout=60)
    try:
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def move_filter(move, need):
    n = max(2, int(round(need * FPS)))
    if move == "push":
        return "zoompan=z='min(1+0.15*on/%d,1.16)':d=1:fps=%d:s=%dx%d:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'" % (n, FPS, W, H)
    if move == "pull":
        return "zoompan=z='max(1.16-0.15*on/%d,1.0)':d=1:fps=%d:s=%dx%d:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'" % (n, FPS, W, H)
    if move in ("pan_l", "pan_r"):
        bw, bh = int(W * 1.12), int(H * 1.12)
        x = "'(iw-ow)*(n/%d)'" % n if move == "pan_l" else "'(iw-ow)*(1-n/%d)'" % n
        return "scale=%d:%d,crop=%d:%d:%s:'(ih-oh)/2'" % (bw, bh, W, H, x)
    # drift/hold: still needs real displacement, otherwise the frame freezes (gate: 0 frozen frames)
    return "zoompan=z='min(1+0.10*on/%d,1.11)':d=1:fps=%d:s=%dx%d:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'" % (n, FPS, W, H)


def build_seg(it):
    sid, need, move, path = it["id"], it["dur"], it.get("move", "drift"), it.get("path")
    seg = os.path.join(SEG, sid + ".mp4")
    if os.path.exists(seg) and os.path.getsize(seg) > 5000:
        return seg
    if not path or not os.path.exists(path):
        _fb = it.get("fallback_seg")
        _fbp = os.path.join(MED, "final-v6", "seg768", _fb + ".mp4") if _fb else ""
        if _fb and os.path.exists(_fbp):
            _chain = ["scale=%d:%d" % (W, H),
                      "eq=brightness=0.03:gamma=1.08:saturation=1.06",
                      move_filter(move, need), "setsar=1"]
            _frames = FRAMES.get(sid) or max(2, int(round(need * FPS)))
            _cmd = ["ffmpeg", "-y", "-v", "error", "-i", _fbp, "-vf", ",".join(_chain),
                    "-frames:v", str(_frames), "-r", str(FPS), "-an",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "17",
                    "-pix_fmt", "yuv420p", seg]
            subprocess.run(_cmd, capture_output=True, timeout=900)
            if os.path.exists(seg) and os.path.getsize(seg) > 5000:
                print("FALLBACK", sid, "<-", _fb, flush=True)
                return seg
        print("BLACK", sid, flush=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                        "color=c=black:s=%dx%d:r=%d" % (W, H, FPS), "-t", "%.3f" % need, "-an",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", seg],
                       capture_output=True)
        return seg
    avail = cdur(path)
    factor = max(1.0, need / avail)
    _pre = []
    _punch = it.get("punch")
    if _punch:
        _pre = ["crop=iw/%s:ih/%s" % (_punch, _punch)]
    chain = _pre + ["scale=%d:%d" % (W, H), GRADE, move_filter(move, need)]
    if factor > 1.03:
        chain.append("setpts=%.4f*PTS" % min(factor, 1.8))
    chain.append("setsar=1")
    cmd = ["ffmpeg", "-y", "-v", "error"]
    if factor <= 1.03:
        cmd += ["-ss", "%.3f" % max(0.0, (avail - need) / 2.0)]
    frames = FRAMES.get(sid) or max(2, int(round(need * FPS)))
    cmd += ["-i", path, "-vf", ",".join(chain), "-frames:v", str(frames), "-r", str(FPS), "-an",
            "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", seg]
    r = subprocess.run(cmd, capture_output=True, timeout=900)
    ok = os.path.exists(seg) and os.path.getsize(seg) > 5000 and cdur(seg) >= need * 0.9
    if not ok:
        print("SEGFAIL", sid, r.stderr[-300:], flush=True)
        try:
            os.remove(seg)
        except Exception:
            pass
        fb = ["ffmpeg", "-y", "-v", "error"]
        if factor <= 1.03:
            fb += ["-ss", "%.3f" % max(0.0, (avail - need) / 2.0)]
        fb += ["-i", path, "-vf", ",".join(["scale=%d:%d" % (W, H), GRADE, "setsar=1"]),
               "-frames:v", str(FRAMES.get(sid) or max(2, int(round(need * FPS)))), "-r", str(FPS), "-an",
               "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", seg]
        subprocess.run(fb, capture_output=True, timeout=900)
    return seg


segs, t0 = [], time.time()
for i, it in enumerate(plan, 1):
    segs.append(build_seg(it))
    if i % 12 == 0:
        print("[seg %d/%d] %.0fs" % (i, len(plan), time.time() - t0), flush=True)
print("segments done", flush=True)

lst = os.path.join(SEG, "concat.txt")
io.open(lst, "w", encoding="utf-8").write("".join("file '%s'\n" % s.replace("\\", "/") for s in segs))
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", RAW],
               capture_output=True, timeout=900)
_raw_d = cdur(RAW) if os.path.exists(RAW) else 0
_plan_d = sum(p["dur"] for p in plan)
print("concat:", os.path.exists(RAW), "raw=%.2fs plan=%.2fs" % (_raw_d, _plan_d), flush=True)
if abs(_raw_d - _plan_d) > 0.6:
    print("FATAL: concat length mismatch (segments too short) — abort before final encode", flush=True)
    raise SystemExit(2)


def ts(x):
    return "%d:%02d:%05.2f" % (int(x // 3600), int(x % 3600 // 60), x % 60)


lrc = []
for line in io.open(LRC, encoding="utf-8", errors="replace"):
    m = re.match(r"\[(\d+):(\d+\.\d+)\](.+)$", line.strip())
    if m:
        lrc.append((int(m.group(1)) * 60 + float(m.group(2)), m.group(3).strip()))
lrc.sort()
ev = []
for i, (st, txt) in enumerate(lrc):
    en = lrc[i + 1][0] if i + 1 < len(lrc) else min(st + 4.0, TOTAL)
    en = min(max(en, st + 1.2), st + 5.5)
    ev.append("Dialogue: 0,%s,%s,Lyric,,0,0,0,,{\\fad(170,190)\\fsp1.6\\blur0.6}%s" % (ts(st), ts(en), txt))

head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1344
PlayResY: 768
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Noto Serif SC,96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,26,0,1,0,0,5,60,60,0,1
Style: SubTitle,Noto Sans SC,26,&H00D8D8D8,&H00D8D8D8,&H00000000,&H00000000,0,0,0,0,100,100,8,0,1,0,0,5,60,60,0,1
Style: Lyric,Noto Sans SC,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,1.6,0,1,0,2,2,80,80,66,1
Style: Tag,Noto Sans SC,18,&H60FFFFFF,&H60FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,2,0,1,0,0,7,24,24,24,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
events = [
    "Dialogue: 0,%s,%s,Title,,0,0,0,,{\\pos(672,318)\\fad(700,800)\\blur1.2}石刻之约" % (ts(0.9), ts(5.6)),
    "Dialogue: 0,%s,%s,SubTitle,,0,0,0,,{\\pos(672,424)\\fad(700,800)\\fsp10}词 词作者　　曲 原创男声" % (ts(1.9), ts(5.6)),
    "Dialogue: 0,%s,%s,Tag,,0,0,0,,{\\pos(1050,724)}AI 生成" % (ts(0), ts(TOTAL)),
] + ev
io.open(ASS, "w", encoding="utf-8").write(head + "\n".join(events))
print("ass:", os.path.exists(ASS), flush=True)

r = subprocess.run(["ffmpeg", "-hide_banner", "-i", SONG, "-af",
                    "loudnorm=I=-14:TP=-1.0:LRA=11:print_format=json", "-f", "null", "-"],
                   capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
ln = json.loads(m.group(0)) if m else {}
af = ("loudnorm=I=-14:TP=-1.0:LRA=11:measured_I=%s:measured_TP=%s:measured_LRA=%s:"
      "measured_thresh=%s:offset=%s:linear=true,alimiter=limit=0.620:level=false" %
      (ln.get("input_i", -14), ln.get("input_tp", 0), ln.get("input_lra", 11),
       ln.get("input_thresh", -24), ln.get("target_offset", 0)))

fc = ("[0:v]" + BLOOM.split("[bs]")[0].replace("split", "split[bs]") + "[bloomv];" if False else
      "[0:v]split[bs][bb];[bb]gblur=sigma=11,eq=brightness=-0.05:contrast=0.9[bg];"
      "[bs][bg]blend=all_mode=screen:all_opacity=0.04:shortest=1[bv];"
      "[bv]split[base][m0];"
      "[m0]format=gray,gblur=sigma=7,negate,eq=contrast=1.30:brightness=-0.05[mask];"
      "[2:v]scale=%d:%d,format=gray,eq=contrast=1.2[cau];"
      "[mask][cau]blend=all_mode=multiply:shortest=1[dark];"
      "[base][dark]blend=all_mode=screen:all_opacity=0.03:shortest=1[lit];"
      "[lit]tpad=stop_mode=clone:stop_duration=0.9,ass=%s[v]" % (W, H, os.path.basename(ASS)))
cmd = ["ffmpeg", "-y", "-v", "error", "-i", RAW, "-i", SONG, "-stream_loop", "-1", "-i", CAU,
       "-filter_complex", fc, "-map", "[v]", "-map", "1:a", "-af", af,
       "-t", "%.2f" % TOTAL, "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "18",
       "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", OUT]
r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                   timeout=3600, cwd=os.path.dirname(ASS))
print("final rc=", r.returncode, (r.stderr or "")[-400:], flush=True)
if os.path.exists(OUT):
    print(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size",
                          "-show_entries", "stream=width,height", "-of", "json", OUT],
                         capture_output=True, text=True).stdout[-300:])

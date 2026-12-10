# -*- coding: utf-8 -*-
"""mv_review.py — 审片裁决卡（MV-SOP-v3 的"审"）：机器体检 + 联系表 + 显式裁决，引擎读卡放行。

一个镜头两个卡位：
  test   试烧审（480 片 + 关键帧）—— 决定提示词是否定稿、能否进 768 正烧
  final  成镜审（768 片）        —— 决定这一镜能不能算 DONE
规则：没有裁决 = 原地等审。机器闸只管能算的（规格/帧数/复读/黑场/色温线），
      身份/年代/材质/表演这些要看的，必须有人（导演席）或视觉模型签字，引擎不代签。

用法：
  python subsidiaries/cph4/tools/selfsubsidiaries/media/mv_review.py pending [--film stone]
  python subsidiaries/cph4/tools/selfsubsidiaries/media/mv_review.py verdict <shot> --decision PASS|REVISE_MOTION|REVISE_KF|REBURN
         [--motion "..."] [--kfA "..."] [--kfB "..."] [--denoise 0.7] [--init loc-x] [--fails identity,light] [--note "..."] [--by director]
  python subsidiaries/cph4/tools/selfsubsidiaries/media/mv_review.py show <shot>
  python subsidiaries/cph4/tools/selfsubsidiaries/media/mv_review.py strip <shot> [--stage test|final]
  python subsidiaries/cph4/tools/selfsubsidiaries/media/mv_review.py sheet --scene sc01 [--film stone]
"""
import argparse, io, json, os, subprocess, sys, tempfile, time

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
JAY = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "mv-album-001-jay")
MED = os.path.join(ROOT, "subsidiaries", "media", "mv-album-001-jay")
KF = os.path.join(MED, "kf-loop")
CLIPS = os.path.join(MED, "clips-loop")
REVIEW = os.path.join(MED, "review")
QUEUE = os.path.join(JAY, "shotqueue.jsonl")
FPS = 24.0

# 审什么：每镜十二项，裁决时用这些名字报缺陷（出生站拦截律：缺陷在最早能查的一站查）
CHECKS = {
    "identity": "身份：脸与定妆板是同一人，服装与造型卡一致",
    "era": "年代地域：无错位物件、无韩系/中国风串味，现代=2000前后台湾、古代=巴比伦",
    "material": "材质：玄武岩黑致密/泥板棕黄/青铜哑光/麻毛素色（按材质字典）",
    "light": "光：单一光源、方向对、古代暖 1900–2200K / 现代冷白 5200–5600K、无塑料 AI 光",
    "composition": "构图：景别与分镜一致（full/punch）、谁在看谁、主体位置",
    "performance": "表演：不字面化（不叹气不张嘴）、有反应延迟、长脸镜有眨眼",
    "text": "文字：无乱码招牌、无拉丁字母混入、楔形字用真实字形",
    "hands": "手与肢体：指头数量、持物关系、无穿模",
    "ai_feel": "AI 感：蜡皮/过饱和/对称模板构图/涂抹",
    "lyric": "歌词对位：画面是这句的意象，不直译",
    "continuity": "连戏：同一件道具/同一处刻痕/服装/轴线/视线方向",
    "tech": "技术：规格 1344×768/24fps、时长足、无复读帧、无中段黑场、无水印字幕",
}
MAX_MACHINE_FAILS = 2   # 机器体检连续不过：重烧次数，超过交导演
MAX_REVISIONS = 3       # 导演改提示词/关键帧的轮数，超过交导演席裁决（说明是设计问题不是提示词问题）
MAX_REBURN = 2
_LOGGED = set()


def now():
    return time.strftime("%F %T")


def card_path(film, shot):
    return os.path.join(JAY, "reviews", film or "_", shot + ".json")


def load_card(film, shot):
    try:
        return json.load(io.open(card_path(film, shot), encoding="utf-8"))
    except Exception:
        return {"shot": shot, "film": film or ""}


def save_card(c):
    p = card_path(c.get("film"), c["shot"])
    os.makedirs(os.path.dirname(p), exist_ok=True)
    io.open(p, "w", encoding="utf-8").write(json.dumps(c, ensure_ascii=False, indent=1))


def rows_of_queue():
    out = []
    if os.path.exists(QUEUE):
        for line in io.open(QUEUE, encoding="utf-8"):
            if line.strip():
                out.append(json.loads(line))
    return out


def clip_of(shot, stage):
    return os.path.join(CLIPS, "%s_%s.mp4" % (shot, "480" if stage == "test" else "768"))


# ---------- 机器体检（只算能算的） ----------
def frame_stats(path):
    import numpy as np
    from PIL import Image
    with Image.open(path) as im:
        small = np.asarray(im.convert("RGB").resize((192, 108)), dtype=np.float32) / 255.0
    lum = small[:, :, 0] * 0.299 + small[:, :, 1] * 0.587 + small[:, :, 2] * 0.114
    return {"luma": round(float(lum.mean()), 3), "contrast": round(float(lum.std()), 3),
            "warmth": round(float((small[:, :, 0] - small[:, :, 2]).mean()), 3)}


def film_cal(film):
    """只认本片的标定文件（kf-gate-thresholds.<film>.json）；别的片的尺（含全局那把琥珀尺）不默认套用。"""
    try:
        return json.load(io.open(os.path.join(JAY, "kf-gate-thresholds.%s.json" % film), encoding="utf-8"))
    except Exception:
        return {}


def line_thresholds(film):
    """色温线只在标定文件里写明了才生效（石刻之约：古代必须暖、现代必须冷——四道闸里最抗漂的一道）。
    星夜晴朗夜街钠灯是暖的现代戏，所以这条不能当全局默认。返回 (古代暖下限, 现代冷上限)，None = 不查。"""
    ln = (film_cal(film).get("line") or {})
    return ((ln.get("ancient") or {}).get("warmth_min"), (ln.get("modern") or {}).get("warmth_max"))


def clip_machine(clip, line=None, film=None, min_seconds=None):
    """规格/帧数/时长/复读/中段黑场/色温线。返回 {ok, fails, ...}。"""
    m = {"clip": clip, "exists": os.path.exists(clip), "fails": []}
    if not m["exists"]:
        m["ok"] = False; m["fails"] = ["missing clip"]; return m
    m["bytes"] = os.path.getsize(clip)
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
                            "-show_entries", "stream=width,height,r_frame_rate,nb_read_packets,duration",
                            "-of", "json", clip], capture_output=True, text=True, timeout=180)
        st = json.loads(r.stdout)["streams"][0]
        num, den = st["r_frame_rate"].split("/")
        m.update(w=int(st["width"]), h=int(st["height"]), fps=round(float(num) / float(den), 3),
                 frames=int(st.get("nb_read_packets") or 0), duration=round(float(st.get("duration") or 0), 3))
    except Exception as e:
        m["ok"] = False; m["fails"] = ["ffprobe failed: %r" % (e,)]; return m
    if m["bytes"] < 60000:
        m["fails"].append("clip under 60KB")
    if (m.get("w"), m.get("h")) not in ((832, 480), (1344, 768)):
        m["fails"].append("size %sx%s" % (m.get("w"), m.get("h")))
    if abs(m.get("fps", 0) - FPS) > 0.01:
        m["fails"].append("fps %s" % m.get("fps"))
    if min_seconds and m.get("duration", 0) + 0.05 < float(min_seconds):
        m["fails"].append("duration %.2fs < %.2fs" % (m.get("duration", 0), float(min_seconds)))
    # 逐帧哈希：复读帧（卡带感）与最长定格
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", clip, "-vf", "framemd5", "-f", "framemd5", "-"],
                           capture_output=True, text=True, timeout=300)
        hs = [ln.rsplit(",", 1)[-1].strip() for ln in (r.stdout or "").splitlines() if ln and not ln.startswith("#")]
        dup = sum(1 for i in range(1, len(hs)) if hs[i] == hs[i - 1])
        run = best = 1
        for i in range(1, len(hs)):
            run = run + 1 if hs[i] == hs[i - 1] else 1
            best = max(best, run)
        m["frames_hashed"] = len(hs)
        m["dup_ratio"] = round(dup / float(max(1, len(hs) - 1)), 4)
        m["freeze_frames"] = int(best)
        if m["dup_ratio"] > 0.20:
            m["fails"].append("repeated frames %.0f%%" % (100 * m["dup_ratio"]))
        if best >= 13 and best > 0.25 * max(1, len(hs)):   # 半秒以上定格且占片长四分之一
            m["fails"].append("freeze %d frames" % best)
    except Exception as e:
        m["fails"].append("framemd5 failed: %r" % (e,))
    # 中段黑场（首尾淡入淡出不算）
    try:
        r = subprocess.run(["ffmpeg", "-v", "info", "-i", clip, "-vf", "blackdetect=d=0.12:pix_th=0.10",
                            "-an", "-f", "null", "-"], capture_output=True, text=True, timeout=300)
        segs = []
        for ln in (r.stderr or "").splitlines():
            if "black_start:" in ln and "black_end:" in ln:
                try:
                    s = float(ln.split("black_start:")[1].split()[0]); e = float(ln.split("black_end:")[1].split()[0])
                    segs.append([round(s, 2), round(e, 2)])
                except Exception:
                    pass
        m["black_segments"] = segs
        dur = m.get("duration", 0)
        if any(s > 0.15 and e < dur - 0.15 and (e - s) > 0.30 for s, e in segs):
            m["fails"].append("blackout inside the clip %s" % segs)
    except Exception as e:
        m["fails"].append("blackdetect failed: %r" % (e,))
    # 三帧亮度与色温（首/中/尾）
    try:
        tmp = tempfile.mkdtemp(prefix="mvrev-")
        stats = []
        for i, frac in enumerate((0.0, 0.5, 1.0)):
            p = os.path.join(tmp, "f%d.png" % i)
            t = max(0.0, m.get("duration", 0) * frac - (0.05 if i == 2 else 0.0))
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % t, "-i", clip, "-frames:v", "1", p],
                           capture_output=True, text=True, timeout=120)
            if os.path.exists(p) and os.path.getsize(p) > 1000:
                stats.append(frame_stats(p))
        m["frame_stats"] = stats
        if len(stats) == 3:
            warm = stats[1]["warmth"]
            m["warmth_mid"] = warm
            lo, hi = line_thresholds(film)
            if line == "ancient" and lo is not None and warm < lo:
                m["fails"].append("ancient line not warm enough: warmth %+.3f < %+.3f" % (warm, lo))
                if line == "modern" and hi is not None and warm > hi:
                    m["fails"].append("modern line not cool: warmth %+.3f > %+.3f" % (warm, hi))
    except Exception as e:
        m["fails"].append("frame stats failed: %r" % (e,))
    m["ok"] = not m["fails"]
    return m


# ---------- 联系表 ----------
def _font(size):
    from PIL import ImageFont
    for f in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def grab(clip, t, out):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % max(0.0, t), "-i", clip, "-frames:v", "1", out],
                   capture_output=True, text=True, timeout=120)
    return out if os.path.exists(out) and os.path.getsize(out) > 1000 else None


def build_strip(row, stage, clip, out, tile_w=500, cols=3):
    """关键帧 A | 片内四帧 | 关键帧 B，一行两排；给人眼和视觉模型看的同一张板。"""
    from PIL import Image, ImageDraw
    shot = row["id"]
    tmp = tempfile.mkdtemp(prefix="mvrev-")
    dur = 0.0
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip],
                           capture_output=True, text=True, timeout=60)
        dur = float((r.stdout or "0").strip() or 0)
    except Exception:
        pass
    tiles = [(os.path.join(KF, "%s_A.png" % shot), "KF-A")]
    for i, frac in enumerate((0.0, 0.33, 0.66, 1.0)):
        p = os.path.join(tmp, "g%d.png" % i)
        grab(clip, dur * frac - (0.05 if i == 3 else 0.0), p)
        tiles.append((p, "t=%.2fs" % (dur * frac)))
    tiles.append((os.path.join(KF, "%s_B.png" % shot), "KF-B"))
    tile_h = int(round(tile_w * 9 / 16))
    lab = 26
    rows = (len(tiles) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * (tile_w + 6) + 6, 44 + rows * (tile_h + lab + 6) + 6), (18, 16, 14))
    draw = ImageDraw.Draw(canvas)
    f = _font(17)
    draw.text((8, 8), "%s  %s  [%s]  scene=%s  line=%s  dur=%.2fs" % (
        row.get("film", ""), shot, stage, row.get("scene"), row.get("line"), dur), font=_font(19), fill=(236, 220, 190))
    for i, (p, t) in enumerate(tiles):
        r_, c_ = divmod(i, cols)
        x = 6 + c_ * (tile_w + 6); y = 44 + r_ * (tile_h + lab + 6)
        if p and os.path.exists(p):
            with Image.open(p) as im:
                canvas.paste(im.convert("RGB").resize((tile_w, tile_h), Image.LANCZOS), (x, y))
        draw.text((x + 4, y + tile_h + 3), t, font=f, fill=(230, 214, 186))
    canvas.save(out, quality=86)
    for i in range(4):
        try:
            os.remove(os.path.join(tmp, "g%d.png" % i))
        except Exception:
            pass
    return out


# ---------- 三轮回审 ----------
def retro_text(n=3):
    """近 n 轮的裁决统计（给集体复盘填实数）：几镜完成、改了几轮、哪一项缺陷最多、还有几镜等签字。"""
    try:
        ev = [json.loads(l) for l in io.open(os.path.join(JAY, "loop-cycles.jsonl"), encoding="utf-8") if l.strip()]
    except Exception:
        ev = []
    done = [e for e in ev if e.get("event") == "CYCLE_DONE"][-n:]
    shots = {e["shot"]: e.get("film", "") for e in done}
    fails, dec, pend = {}, {}, []
    base = os.path.join(JAY, "reviews")
    for film in (os.listdir(base) if os.path.isdir(base) else []):
        d = os.path.join(base, film)
        for fn in (os.listdir(d) if os.path.isdir(d) else []):
            if not fn.endswith(".json"):
                continue
            shot = fn[:-5]
            try:
                c = json.load(io.open(os.path.join(d, fn), encoding="utf-8"))
            except Exception:
                continue
            for stage in ("test", "final"):
                s = c.get(stage) or {}
                v = s.get("verdict")
                if v:
                    if shot in shots:
                        dec[v.get("decision", "?")] = dec.get(v.get("decision", "?"), 0) + 1
                        for f in v.get("fails") or []:
                            fails[f] = fails.get(f, 0) + 1
                elif (s.get("machine") or {}).get("ok"):
                    pend.append(shot)
    top = sorted(fails.items(), key=lambda kv: -kv[1])[:6]
    return "- 近 %d 轮完成 %d 镜；裁决：%s\n- 缺陷计数（按审什么）：%s\n- 仍在等签字：%d 镜" % (
        n, len(done), ", ".join("%s×%d" % kv for kv in sorted(dec.items())) or "无",
        ", ".join("%s×%d" % kv for kv in top) or "无", len(set(pend)))


# ---------- 引擎接口 ----------
def rel(p):
    """仓内相对路径；不在同一个盘就原样返回（relpath 跨盘会抛错，不能让一次记账炸掉整个 tick）。"""
    try:
        return os.path.relpath(p, ROOT).replace("\\", "/")
    except ValueError:
        return (p or "").replace("\\", "/")


def slot_stale(slot, clip):
    m = os.path.getmtime(clip) if os.path.exists(clip) else 0
    return (not slot) or slot.get("clip_mtime") != m or not slot.get("machine")


def build(row, stage):
    """材料过时就重做（片子的修改时间变了=新一轮），旧裁决随之作废。"""
    film, shot = row.get("film", ""), row["id"]
    clip = clip_of(shot, stage)
    c = load_card(film, shot)
    if slot_stale(c.get(stage) or {}, clip):
        machine = clip_machine(clip, row.get("line"), film, row.get("src_s") or row.get("dur"))
        strip = ""
        if machine.get("exists"):
            strip_path = os.path.join(REVIEW, film or "_", "%s-%s-%d.jpg" % (shot, stage, int(machine.get("clip_mtime") or 0)))
            strip = strip_path
            try:
                os.makedirs(os.path.dirname(strip_path), exist_ok=True)
                build_strip(row, stage, clip, strip_path)
            except Exception as e:
                machine["fails"].append("strip failed: %r" % (e,)); machine["ok"] = False
        c[stage] = {"clip": rel(clip), "clip_mtime": os.path.getmtime(clip) if os.path.exists(clip) else 0,
                    "strip": rel(strip) if strip else "",
                    "machine": machine, "round": row.get("test_round" if stage == "test" else "final_round", 0),
                    "built_at": now(), "verdict": None}
        c.update(shot=shot, film=film, scene=row.get("scene"), lyric=row.get("lyric"))
        save_card(c)
    return c


def ready(row, stage):
    """这一卡现在有没有可执行的事（机器不过要重烧 / 有裁决要落实）；都没有=等审，引擎先去做别的。"""
    if not os.path.exists(clip_of(row["id"], stage)):
        return True
    c = load_card(row.get("film", ""), row["id"])
    s = c.get(stage) or {}
    if slot_stale(s, clip_of(row["id"], stage)):
        return True
    return (not s["machine"].get("ok")) or bool(s.get("verdict"))


def _once(key, msg):
    if key not in _LOGGED:
        _LOGGED.add(key); return msg
    return None


def apply(row, stage):
    """返回 (动作, 值…)：("goto", state) / ("block", reason, detail) / ("stay", log-or-None)。会改 row。"""
    c = build(row, stage)
    s = c[stage]
    shot = row["id"]
    if not s["machine"].get("ok"):
        key = "test_tries" if stage == "test" else "qc_fails"
        row[key] = row.get(key, 0) + 1
        detail = ",".join(s["machine"]["fails"])[:160]
        if row[key] > MAX_MACHINE_FAILS:
            return ("block", "TEST-QC" if stage == "test" else "SHOT-QC", "clip failed machine checks x%d: %s" % (row[key], detail))
        row["burn_salt"] = row.get("burn_salt", 0) + 1
        return ("goto", "BURN480" if stage == "test" else "BURN768")
    v = s.get("verdict")
    if not v:
        return ("stay", _once((shot, stage, s["clip_mtime"]), "waiting for a verdict on %s [%s] strip=%s" % (shot, stage, s.get("strip"))))
    d = v.get("decision")
    row["review_by"] = v.get("by") or "?"
    if stage == "test":
        if d == "PASS":
            row["motion_locked"] = row.get("motion")
            row["prompt_locked_at"] = now()
            return ("goto", "BURN768")
        row["revisions"] = row.get("revisions", 0) + 1
        note = (v.get("note") or "")[:120]
        if row["revisions"] > MAX_REVISIONS:
            return ("block", "TEST-QC", "revised %d times without a pass; last note: %s" % (row["revisions"] - 1, note))
        if d == "REVISE_MOTION":
            if v.get("motion"):
                row["motion"] = v["motion"]
            return ("goto", "BURN480")
        if d == "REVISE_KF":
            for k in ("kfA", "kfB", "denoise", "init", "gate_type"):
                if v.get(k) is not None:
                    row[k] = v[k]
            row["kf_round"] = row.get("kf_round", 0) + 1
            return ("goto", "NEW")
        return ("stay", "unknown decision %r on %s" % (d, shot))
    if d == "PASS":
        row["final_review"] = v.get("by") or "?"
        return ("goto", "DONE")
    if d == "REBURN":
        row["reburns"] = row.get("reburns", 0) + 1
        if row["reburns"] > MAX_REBURN:
            return ("block", "FINAL-REVIEW", "rebuilt %d times, last note: %s" % (row["reburns"] - 1, (v.get("note") or "")[:120]))
        if v.get("motion"):
            row["motion"] = v["motion"]
        row["burn_salt"] = row.get("burn_salt", 0) + 1
        return ("goto", "BURN768")
    if d == "REVISE_KF":
        for k in ("kfA", "kfB", "denoise", "init", "gate_type"):
            if v.get(k) is not None:
                row[k] = v[k]
        row["kf_round"] = row.get("kf_round", 0) + 1
        row["revisions"] = row.get("revisions", 0) + 1
        return ("goto", "NEW")
    return ("stay", "unknown decision %r on %s" % (d, shot))


# ---------- 命令行 ----------
def _lock():
    """与引擎共用的循环锁：裁决落盘不让引擎的回写盖掉。"""
    import importlib.util as il
    spec = il.spec_from_file_location("mvloop", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "mv_loop.py"))
    mv = il.module_from_spec(spec); spec.loader.exec_module(mv)
    return mv, mv.acquire_loop_lock()


def find_row(shot):
    for r in rows_of_queue():
        if r["id"] == shot:
            return r
    return None


def cmd_pending(film):
    rows = rows_of_queue()
    pend = []
    for r in rows:
        if film and r.get("film") != film:
            continue
        for stage in ("test", "final"):
            if r["state"] == ("TEST_QC" if stage == "test" else "FINAL_REVIEW"):
                c = load_card(r.get("film", ""), r["id"]).get(stage) or {}
                if c and not c.get("verdict") and (c.get("machine") or {}).get("ok"):
                    pend.append((r, stage, c))
    print("pending reviews: %d" % len(pend))
    for r, stage, c in pend:
        print("  %-14s %-6s scene=%-5s %-10s strip=%s" % (r["id"], stage, r.get("scene"), (r.get("lyric") or "")[:10], c.get("strip")))
    return 0


def cmd_verdict(a):
    r = find_row(a.shot)
    if r is None:
        print("no such shot in queue:", a.shot); return 2
    stage = a.stage
    if stage == "auto":
        stage = "test" if r["state"] == "TEST_QC" else ("final" if r["state"] == "FINAL_REVIEW" else "test")
    mv, got = _lock()
    t0 = time.time()
    while not got and time.time() - t0 < 25:
        time.sleep(1); got = mv.acquire_loop_lock()
    try:
        c = build(r, stage)
        s = c[stage]
        v = {"decision": a.decision, "by": a.by, "at": now(), "round": s.get("round"),
             "fails": [x.strip() for x in (a.fails or "").split(",") if x.strip()], "note": a.note or ""}
        for k in ("motion", "kfA", "kfB", "denoise", "init", "gate_type"):
            val = getattr(a, k, None)
            if val not in (None, ""):
                v[k] = val
        if a.decision != "PASS" and not v["fails"] and not v["note"]:
            print("a non-PASS verdict must say what is wrong (--fails and/or --note)"); return 2
        s["verdict"] = v
        save_card(c)
        print("verdict saved: %s [%s] %s by %s (engine applies it on its next tick)" % (a.shot, stage, a.decision, a.by))
        return 0
    finally:
        mv.release_loop_lock()


def cmd_show(a):
    r = find_row(a.shot)
    if r is None:
        print("no such shot:", a.shot); return 2
    c = load_card(r.get("film", ""), a.shot)
    print("state=%s scene=%s line=%s kf_round=%s test_round=%s" % (r["state"], r.get("scene"), r.get("line"), r.get("kf_round", 0), r.get("test_round", 0)))
    print("lyric:", r.get("lyric"))
    print("motion:", r.get("motion"))
    for stage in ("test", "final"):
        s = c.get(stage)
        if not s:
            continue
        print("--", stage, "machine:", "PASS" if s["machine"].get("ok") else "FAIL", s["machine"].get("fails"),
              "| frames=%s dur=%s dup=%s warmth=%s" % (s["machine"].get("frames"), s["machine"].get("duration"),
                                                      s["machine"].get("dup_ratio"), s["machine"].get("warmth_mid")))
        print("   strip:", os.path.join(ROOT, s.get("strip") or ""))
        print("   verdict:", json.dumps(s.get("verdict"), ensure_ascii=False) if s.get("verdict") else "pending")


def cmd_strip(a):
    r = find_row(a.shot)
    if r is None:
        print("no such shot:", a.shot); return 2
    stage = a.stage
    clip = clip_of(a.shot, stage)
    if not os.path.exists(clip):
        print("no clip:", clip); return 2
    out = os.path.join(REVIEW, r.get("film") or "_", "%s-%s-%s.jpg" % (a.shot, stage, time.strftime("%H%M%S")))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    build_strip(r, stage, clip, out)
    print(os.path.join(ROOT, out))
    return 0


def cmd_sheet(a):
    """一幕总览板：每镜一行（KF-A / 片内两帧 / KF-B 缩略），给导演席逐幕过目用。"""
    from PIL import Image, ImageDraw
    rows = [r for r in rows_of_queue() if (not a.film or r.get("film") == a.film) and r.get("scene") == a.scene]
    rows.sort(key=lambda r: r.get("beat", 0))
    if not rows:
        print("no rows in scene", a.scene); return 2
    TW, TH, LAB = 300, 169, 24
    n = 5
    W = 10 + n * (TW + 4)
    H = 46 + len(rows) * (TH + LAB + 8)
    canvas = Image.new("RGB", (W, H), (18, 16, 14))
    draw = ImageDraw.Draw(canvas)
    draw.text((10, 10), "%s / %s  —  %d takes  (%s)" % (a.film or "all", a.scene, len(rows), now()), font=_font(20), fill=(236, 220, 190))
    tmp = tempfile.mkdtemp(prefix="mvsheet-")
    y = 46
    for r in rows:
        shot = r["id"]
        tiles = [os.path.join(KF, "%s_A.png" % shot)]
        clip = clip_of(shot, "final" if r["state"] == "DONE" else "test")
        dur = 0.0
        if os.path.exists(clip):
            try:
                q = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip],
                                   capture_output=True, text=True, timeout=60)
                dur = float((q.stdout or "0").strip() or 0)
            except Exception:
                pass
            for i, frac in enumerate((0.33, 0.66, 1.0)):
                tiles.append(grab(clip, dur * frac - (0.05 if i == 2 else 0.0), os.path.join(tmp, "%s_%d.png" % (shot, i))))
        else:
            tiles += [None, None, None]
        tiles.append(os.path.join(KF, "%s_B.png" % shot))
        for i, p in enumerate(tiles):
            x = 10 + i * (TW + 4)
            if p and os.path.exists(p):
                with Image.open(p) as im:
                    canvas.paste(im.convert("RGB").resize((TW, TH), Image.LANCZOS), (x, y))
            else:
                draw.rectangle([x, y, x + TW, y + TH], fill=(40, 36, 32))
        draw.text((10, y + TH + 2), "%s  %s  %s" % (shot, r["state"], (r.get("lyric") or "")[:14]), font=_font(15), fill=(230, 214, 186))
        y += TH + LAB + 8
    out = os.path.join(REVIEW, a.film or "_", "SHEET-%s-%s.jpg" % (a.scene, time.strftime("%m%d-%H%M")))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    canvas.save(out, quality=84)
    print(os.path.join(ROOT, out))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("pending"); p.add_argument("--film", default="")
    p = sub.add_parser("verdict"); p.add_argument("shot"); p.add_argument("--stage", default="auto", choices=["auto", "test", "final"])
    p.add_argument("--decision", required=True, choices=["PASS", "REVISE_MOTION", "REVISE_KF", "REBURN"])
    for k in ("motion", "kfA", "kfB", "init", "gate_type", "fails", "note"):
        p.add_argument("--" + k, default="")
    p.add_argument("--denoise", type=float, default=None); p.add_argument("--by", default="director")
    p = sub.add_parser("show"); p.add_argument("shot")
    p = sub.add_parser("strip"); p.add_argument("shot"); p.add_argument("--stage", default="test", choices=["test", "final"])
    p = sub.add_parser("sheet"); p.add_argument("--scene", required=True); p.add_argument("--film", default="stone")
    a = ap.parse_args()
    if a.cmd == "pending":
        return cmd_pending(a.film)
    if a.cmd == "verdict":
        return cmd_verdict(a)
    if a.cmd == "show":
        return cmd_show(a)
    if a.cmd == "strip":
        return cmd_strip(a)
    if a.cmd == "sheet":
        return cmd_sheet(a)
    ap.print_help(); return 2


if __name__ == "__main__":
    sys.exit(main() or 0)

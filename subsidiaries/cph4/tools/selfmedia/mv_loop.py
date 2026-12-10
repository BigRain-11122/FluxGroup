# -*- coding: utf-8 -*-
"""mv_loop.py — MV 自循环引擎（状态机 + 异步提交 + 防闲置/防断档/防幻觉 + 复盘）。

一轮 = 一个镜头从"首尾帧"走到"成片质量通过"。
每次 tick 只做一步、不阻塞；克重作业用 ComfyUI 异步提交 + 轮询。

用法:
  python subsidiaries/cph4/tools/selfsubsidiaries/media/mv_loop.py tick      # 推进一步（调度器每 2 分钟一次）
  python subsidiaries/cph4/tools/selfsubsidiaries/media/mv_loop.py status    # 打印队列/状态
  python subsidiaries/cph4/tools/selfsubsidiaries/media/mv_loop.py reset     # 清状态（不动产物）

状态机（每镜，MV-SOP-v3）:
  NEW -> KF_A -> KF_B -> KF_GATE -> BURN480 -> TEST_QC -> BURN768 -> SHOT_QC -> FINAL_REVIEW -> DONE
  关键帧从已签资产板出发（ASSET-CANON：角色/场景/道具/灯光键/调色板先定稿，镜头只引用资产 id）
  TEST_QC       试烧审：480 片 + 关键帧一张板，签字才进 768；改提示词回 BURN480，改关键帧回 NEW
  SHOT_QC       成镜机器体检（规格/帧数/复读/中段黑场/色温线/尾帧对位）
  FINAL_REVIEW  成镜审：签字才算 DONE
  任一步失败: 回退到该步（最多 3 次，超限 -> BLOCKED 并等导演裁决）
  一幕一幕走: 同幕还有关键帧/试烧没做完，这一幕的 768 正烧不排

防三类病:
  闲置/断档: 队列空 -> 立刻从 SHOTLIST 补货；补不到 -> 写 PRODUCER-VIOLATION
  幻觉    : 每个"完成"必须以磁盘事实为准（文件存在+尺寸+闸输出），无产物不算完成
  停顿    : 每次提交记 (prompt_id, since)；超过该阶段预算 -> 视为停顿，清理并重试
"""
import io, json, math, os, subprocess, sys, time, urllib.parse, urllib.request, uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mv_review  # 审片裁决卡：引擎只读卡放行，不替人签字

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
STATE = os.path.join(JAY, "loop-state.json")
QUEUE = os.path.join(JAY, "shotqueue.jsonl")
CYCLE_LOG = os.path.join(JAY, "loop-cycles.jsonl")
ALERTS = os.path.join(JAY, "ALERTS.jsonl")      # 机器告警台账：空闲/等人签/全阻塞/闸败，一 kind 半小时一条
_ALERT_AT = {}
RETRO = os.path.join(JAY, "loop-retros.md")
CANON = os.path.join(JAY, "ASSET-CANON")  # signed world (characters / locations / props / scenes)
_PV_LAST = [0.0]  # last time a PRODUCER-VIOLATION line was written (idle ticks would spam the ledger)
SHOTLIST = os.path.join(JAY, "SHOTLIST-v3.json")
SHOTLIST_INDEX = os.path.join(JAY, "SHOTLIST-INDEX.json")
COMFY = "http://127.0.0.1:8188"
HEART = os.path.join(JAY, "loop-heartbeat.json")
LOCK = r"K:\Fluxgroup\.codely-cli\mv-loop.lock"  # one writer at a time for queue + state
TICKLOG = r"K:\Fluxgroup\.codely-cli\mv-loop-tick.log"
LOG_FILE = None  # set in daemon mode so the shared progress log keeps flowing
def snap_length(seconds, fps=24.0):
    """H3 合法长度网格 = 17k+5 帧（124≈5s，90≈3.75s，107≈4.46s）。"""
    frames = int(round(float(seconds) * fps))
    k = max(0, math.ceil((frames - 5) / 17.0))
    return 17 * k + 5


BUDGET = {"KF": 240, "GATE": 120, "BURN480": 900, "BURN768": 2400, "QC": 300}
MAX_TRIES = 3
# Character LoRA follows the row's `char` token; anything unknown falls back to the male lead.
LORA_BY_CHAR = {"jman": "jman_v4.safetensors", "ljher": "ljher_v1.safetensors"}
# C 轮实证（2026-12-03 fix2）：这串负向词压住了 煤油灯/蜡烛/和服韩服/镜子反脸/重复人 这些吸引子
NEG_BASE = ("lowres, blurry, extra fingers, deformed face, text, watermark, cartoon, lantern, kerosene lamp, glass chimney, candle, "
            "candlestick, kimono, hanfu, crossed collar, wide sleeves, vest, waistcoat, patch pocket, suspenders, shoulder straps, braces, silk, satin, mirror reflection, rings, jewellery")
NEG_DUP = "crowd, duplicate person, two people, twin"
# One pass longer than this (about 10 s at 24 fps) killed ComfyUI three times on this machine (2026-11-02/09).
MAX_SINGLE_FRAMES = 240
# kf_gate prints Chinese check names; force UTF-8 on the child's side regardless of who started the loop.
GATE_ENV = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")

# 失败 -> 只改一处（缺陷出生地拦截律：改在出生站，不靠后处理）
FAIL_ACTIONS = {
    "曝光":   "add one visible practical light source at frame left, lift the shadow detail so the stone reads",
    "对比":   "deepen the blacks behind the subject, keep one warm light so the form separates from the background",
    "高光占比": "smaller flame, tighter light pool, let the surrounding stone fall into darkness",
    "亮点团":  "single light source only, one flame or one lamp, no second glow anywhere in frame",
    "色温":    "warm tungsten light only, amber cast on the stone and skin",
    "规格":    "same scene recomposed for a 16:9 cinematic frame",
}

for d in (KF, CLIPS):
    os.makedirs(d, exist_ok=True)
os.makedirs(os.path.dirname(RETRO), exist_ok=True)


def log(m):
    line = time.strftime("[%m-%d %H:%M:%S] ") + m
    print(line, flush=True)
    if LOG_FILE:
        try:
            with io.open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass


def beat_ts():
    io.open(HEART, "w", encoding="utf-8").write(json.dumps({"ts": time.time(), "at": time.strftime("%F %T")}))

_lock_fh = None


def acquire_loop_lock(block=False, wait=1500):
    """Single writer for the whole loop: the daemon and one-shot ticks borrow the lock per tick.

    Non-blocking by default: returns False at once when the engine is inside a tick.
    block=True waits up to `wait` seconds (the daemon uses it between ticks).
    """
    global _lock_fh
    import msvcrt
    t0 = time.time()
    while True:
        fh = io.open(LOCK, "a+")
        try:
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            fh.close()
            if not block or time.time() - t0 > wait:
                return False
            time.sleep(2)
            continue
        _lock_fh = fh
        return True


def release_loop_lock():
    global _lock_fh
    if _lock_fh is not None:
        try:
            _lock_fh.close()
        except Exception:
            pass
        _lock_fh = None


def http(url, payload=None, timeout=40):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def load_state():
    if os.path.exists(STATE):
        return json.load(io.open(STATE, encoding="utf-8"))
    return {"shot": None, "stage": None, "prompt_id": None, "since": 0, "attempts": 0, "cycle": 0}


def save_state(st):
    io.open(STATE, "w", encoding="utf-8").write(json.dumps(st, ensure_ascii=False, indent=1))


def load_queue():
    rows = []
    if os.path.exists(QUEUE):
        for line in io.open(QUEUE, encoding="utf-8"):
            if line.strip():
                rows.append(json.loads(line))
    return rows


def save_queue(rows):
    io.open(QUEUE, "w", encoding="utf-8").write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def save_queue_merged(rows, touched):
    """Write back only the rows this tick changed (ids in `touched`).

A tick can poll for up to 40 minutes with an in-memory snapshot; other sessions add or edit
rows meanwhile. Overwriting the whole file with the stale snapshot silently dropped 10 shots
on 2026-12-03, so untouched rows keep their on-disk version and rows added meanwhile survive.
"""
    cur = {r["id"]: r for r in load_queue()}
    out = []
    for r in rows:
        c = cur.pop(r["id"], None)
        out.append(r if (r["id"] in touched or c is None) else c)
    out += list(cur.values())
    save_queue(out)


def asset_gate(row):
    """Asset-first rule (CEO 2026-12-03): no keyframe before the film's world is locked.

    A film is open only when every slot listed in ASSET-CANON/registry.json has a signed card, and the row must
    name the assets it uses (asset_refs) so the keyframe is built from locked references, not described again.
    Returns (ok, detail).
    """
    if os.path.exists(os.path.join(JAY, "ASSET-LOCK")):
        return False, "asset build in progress (ASSET-LOCK present)"
    reg_path = os.path.join(CANON, "registry.json")
    try:
        reg = json.load(io.open(reg_path, encoding="utf-8"))
    except Exception as e:
        return False, "registry unreadable: %r" % (e,)
    signed, missing = set(), []
    for kind, ids in (reg.get("slots") or {}).items():
        for aid in ids or []:
            try:
                card = json.load(io.open(os.path.join(CANON, kind, aid + ".json"), encoding="utf-8"))
            except Exception:
                card = {}
            if card.get("signed_by"):
                signed.add(aid)
            else:
                missing.append(aid)
    if missing:
        return False, "%d asset(s) not signed: %s" % (len(missing), ",".join(missing[:8]))
    refs = row.get("asset_refs") or []
    if not refs:
        return False, "row has no asset_refs (the keyframe would be described from scratch)"
    unknown = [a for a in refs if a not in signed]
    if unknown:
        return False, "asset_refs not in the signed canon: %s" % ",".join(unknown[:8])
    return True, ""


def alert(kind, detail, every=1800):
    """写一条机器告警（去重不刷屏，但绝不静默）。空转一整夜没人知道=2026-12-04 的病灶。"""
    now_ = time.time()
    if now_ - _ALERT_AT.get(kind, 0) < every:
        return
    _ALERT_AT[kind] = now_
    rec = {"ts": time.strftime("%F %T"), "kind": kind, "detail": (detail or "")[:400], "state": "OPEN"}
    with io.open(ALERTS, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    log("ALERT %s: %s" % (kind, rec["detail"][:150]))


def refill():
    """队列空 -> 从注册表里所有影片的 shotlist 补货；补不到才报生产者违规。"""
    rows = load_queue()
    have = {r["id"] for r in rows}
    added = 0
    films = []
    if os.path.exists(SHOTLIST_INDEX):
        films = json.load(io.open(SHOTLIST_INDEX, encoding="utf-8")).get("films", [])
    else:
        films = [{"id": "stone", "shotlist": os.path.basename(SHOTLIST)}]
    for film in films:
        if film.get("status") not in (None, "active"):
            continue
        sp = os.path.join(JAY, film["shotlist"])
        if not os.path.exists(sp):
            continue
        fdata = json.load(io.open(sp, encoding="utf-8"))
        for s in fdata.get("shots", []):
            fid = "%s-%s" % (film["id"], s["id"])
            if fid in have:
                continue
            rows.append({"id": fid, "film": film["id"], "film_name": film.get("name", film["id"]),
                         "beat": s["beat"], "lyric": s["lyric"], "engine": s["engine"],
                         "char": s.get("char"), "dur": s["dur"], "move": s["move"],
                         "kfA": s["kfA"], "kfB": s["kfB"], "motion": s["motion"],
                         "scene": s.get("scene"), "asset_refs": s.get("asset_refs") or [],
                         "gate_type": s.get("gate_type"), "init": s.get("init"), "denoise": s.get("denoise"),
                         "line": s.get("line"), "src_s": s.get("src_s"), "edl": s.get("edl"),
                         "denoise_b": s.get("denoise_b"), "size": s.get("size", "full"), "crowd": bool(s.get("crowd")),
                         "glyph": s.get("glyph"),
                         "state": "NEW", "tries": 0})
            added += 1
    save_queue(rows)
    if added == 0 and not any(r["state"] not in ("DONE", "BLOCKED") for r in rows) and time.time() - _PV_LAST[0] > 3600:
        _PV_LAST[0] = time.time()
        with io.open(CYCLE_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": time.strftime("%F %T"), "event": "PRODUCER-VIOLATION",
                                "why": "所有影片的 shotlist 都跑完了，需要新的镜头设计"}, ensure_ascii=False) + "\n")
        log("PRODUCER-VIOLATION: nothing to produce")
        alert("PRODUCER-VIOLATION", "所有影片的 shotlist 都跑完了，需要新的镜头设计")
    return added


PRE_FINAL = ("NEW", "KF_A", "KF_B", "KF_GATE", "BURN480", "TEST_QC")   # 关键帧与试烧
FINAL_SIDE = ("BURN768", "SHOT_QC", "FINAL_REVIEW")                       # 正烧与成镜审


def can_act(row):
    """这一行现在推进会不会有产出：等审的行（试烧审/成镜审还没有裁决）先让位。"""
    if row["state"] in ("TEST_QC", "FINAL_REVIEW"):
        return mv_review.ready(row, "test" if row["state"] == "TEST_QC" else "final")
    return True


def pick_active(rows):
    """严格幕序（CEO 2026-12-03：一幕幕出关键帧、烧出合适的提示词，再推进烧视频）。
    当前幕还有能动的行就不碰后面的幕；幕内关键帧/试烧没做完不排 768 正烧（低清先把整幕的问题暴露完）；
    整幕都在等审才轮到下一幕。"""
    live = [r for r in rows if r["state"] not in ("DONE", "BLOCKED")]
    order = []
    for r in live:
        key = (r.get("film"), r.get("scene"))
        if key not in order:
            order.append(key)
    for key in order:
        g = [r for r in live if (r.get("film"), r.get("scene")) == key]
        pre = [r for r in g if r["state"] in PRE_FINAL]
        for r in (pre or g):
            if can_act(r):
                return r
    return None


# ---------- ComfyUI 提交/轮询 ----------
def submit(wf):
    r = http(COMFY + "/prompt", {"prompt": wf, "client_id": uuid.uuid4().hex})
    if r.get("node_errors"):
        raise RuntimeError("node_errors: %s" % json.dumps(r["node_errors"])[:300])
    return r["prompt_id"]


def poll(pid, budget):
    """返回 (state, outputs)；state in {'running','done','timeout'}"""
    t0 = time.time()
    while time.time() - t0 < budget:
        try:
            h = http(COMFY + "/history/" + pid, timeout=20)
        except Exception:
            time.sleep(4); continue
        if pid in h:
            return "done", h[pid]
        beat_ts()
        time.sleep(max(4, min(20, budget / 60)))
    return "timeout", None


def qwen_wf(prompt, seed, w=1344, h=768):
    wf = json.load(io.open(os.path.join(JAY, "kf-workflows", "wf_qwen_image_2512_2steps.json"), encoding="utf-8"))
    for k, v in wf.items():
        ct = v.get("class_type")
        if ct == "CLIPTextEncode":
            v["inputs"]["text"] = prompt
        elif ct == "KSampler":
            v["inputs"]["seed"] = int(seed)
        elif ct == "EmptySD3LatentImage":
            v["inputs"]["width"] = w; v["inputs"]["height"] = h
        elif ct == "SaveImage":
            v["inputs"]["filename_prefix"] = "mvloop"
    return wf


def lora_wf(prompt, seed, char):
    wf = json.load(io.open(os.path.join(JAY, "kf-workflows", "wf_dreamshaper_xl_lightning_8steps.json"), encoding="utf-8"))
    wf["4"]["inputs"]["ckpt_name"] = "DreamShaperXL_Lightning-SFW.safetensors"
    wf["6"]["inputs"]["text"] = prompt
    wf["7"]["inputs"]["text"] = "lowres, blurry, extra fingers, deformed face, text, watermark, oversaturated, cartoon"
    wf["3"]["inputs"]["seed"] = int(seed)
    wf["5"]["inputs"]["width"] = 1344
    wf["5"]["inputs"]["height"] = 768
    wf["3"]["inputs"]["steps"] = 8
    wf["3"]["inputs"]["cfg"] = 2.0
    lora = LORA_BY_CHAR.get(char or "jman", LORA_BY_CHAR["jman"])
    wf["90"] = {"class_type": "LoraLoaderModelOnly",
                "inputs": {"model": ["4", 0], "lora_name": lora, "strength_model": 0.85}}
    wf["3"]["inputs"]["model"] = ["90", 0]
    wf["9"]["inputs"]["filename_prefix"] = "mvloop"
    return wf


def canon_cards(refs):
    """行引用的已签资产卡 {id: card}（ASSET-CANON/<kind>/<id>.json）。"""
    out = {}
    for aid in refs or []:
        for kind in ("characters", "locations", "props", "scenes"):
            p = os.path.join(CANON, kind, aid + ".json")
            if os.path.exists(p):
                try:
                    out[aid] = json.load(io.open(p, encoding="utf-8"))
                except Exception:
                    pass
                break
    return out


def locked_wording(row):
    """世界只说一遍：关键帧提示词里关于角色/场景/道具/灯光的词面取自已签资产卡的 look，按 asset_refs 顺序拼接。
    角色卡另带 wardrobe[故事线]：古代/现代同一张脸、两套衣服，由行的 line 决定穿哪一套。"""
    cards = canon_cards(row.get("asset_refs"))
    parts = []
    for aid in row.get("asset_refs") or []:
        c = cards.get(aid) or {}
        w = c.get("look") or ""
        wd = (c.get("wardrobe") or {}).get(row.get("line") or "")
        if wd:
            w = (w.rstrip(". ") + ", " + wd) if w else wd
        if w:
            parts.append(w.strip().rstrip("."))
    return ", ".join(parts)


def init_plate(row):
    """关键帧的底图：行里点名的 init 资产（人物特写可点名角色板），否则第一个场景资产；都没有 = 纯文字出图。
    角色板只在该行显式点名时才用——中景/全景的人物镜底图=场景板，脸交给 LoRA；auto/缺板永不落到角色板上。"""
    def card_plate(aid):
        c = canon_cards([aid]).get(aid) if aid else None
        p = os.path.join(CANON, c["plate"]) if c and c.get("plate") else None
        return p if p and os.path.exists(p) else None
    want = (row.get("init") or "").strip()
    if want in ("text", "none", "no-plate"):
        return None      # 纯文字出图（人脸/近景镜）：底图换成空场景板会把人物摆进布景里（S014/S047 实锚）
    p = None if want in ("", "auto") else card_plate(want)
    if p:
        return p
    for a in row.get("asset_refs") or []:
        if a.startswith("loc-"):
            p = card_plate(a)
            if p:
                return p
    return None


def upload_fit(path, w=1344, h=768):
    """底图按 16:9 居中裁切后上传到 ComfyUI，返回服务器端文件名。"""
    from PIL import Image
    tmp = os.path.join(os.environ.get("TEMP", "."), "init-%s.png" % uuid.uuid4().hex[:8])
    with Image.open(path) as im:
        im = im.convert("RGB")
        if im.size != (w, h):
            sw, sh = im.size
            if sw / float(sh) > w / float(h):
                nw = int(round(sh * w / float(h))); box = ((sw - nw) // 2, 0, (sw - nw) // 2 + nw, sh)
            else:
                nh = int(round(sw * h / float(w))); box = (0, (sh - nh) // 2, sw, (sh - nh) // 2 + nh)
            im = im.crop(box)
        im.resize((w, h), Image.LANCZOS).save(tmp, format="PNG")
    with open(tmp, "rb") as fh:
        data = fh.read()
    try:
        os.remove(tmp)
    except Exception:
        pass
    boundary = "----init" + uuid.uuid4().hex
    body = (("--%s\r\nContent-Disposition: form-data; name=\"image\"; filename=\"%s\"\r\n"
             "Content-Type: image/png\r\n\r\n") % (boundary, os.path.basename(path))).encode() + data + \
           ("\r\n--%s--\r\n" % boundary).encode()
    req = urllib.request.Request(COMFY + "/upload/image?overwrite=true", data=body,
                                 headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
    return json.loads(urllib.request.urlopen(req, timeout=180).read()).get("name")


def shot_wf(prompt, seed, row, tag="A"):
    """一张从已锁世界出发的关键帧：同一个模型（SDXL Lightning）+ 角色 LoRA + 底图低重绘。
    首帧：底图 = 已签场景板。尾帧：底图 = 刚出的首帧（denoise_b，默认 0.30）——同构图只改变化量，
    首尾帧各起种子会让两个构图不同，图生视频就成了"变形"。"""
    wf = json.load(io.open(os.path.join(JAY, "kf-workflows", "wf_dreamshaper_xl_lightning_8steps.json"), encoding="utf-8"))
    wf["4"]["inputs"]["ckpt_name"] = "DreamShaperXL_Lightning-SFW.safetensors"
    wf["6"]["inputs"]["text"] = prompt
    # 负向词：技术瑕疵 + 年代错位物常驻；"重复人/人群"只给单人镜（人群镜、双人镜带了会压掉本该有的人）
    both = {"char-him", "char-her"} <= set(row.get("asset_refs") or [])
    wf["7"]["inputs"]["text"] = NEG_BASE if (row.get("crowd") or both) else NEG_BASE + ", " + NEG_DUP
    wf["3"]["inputs"]["seed"] = int(seed)
    wf["3"]["inputs"]["steps"] = 8
    wf["3"]["inputs"]["cfg"] = 2.0
    wf["5"]["inputs"]["width"] = 1344
    wf["5"]["inputs"]["height"] = 768
    if row.get("char"):
        lora = LORA_BY_CHAR.get(row["char"], LORA_BY_CHAR["jman"])
        wf["90"] = {"class_type": "LoraLoaderModelOnly",
                    "inputs": {"model": ["4", 0], "lora_name": lora, "strength_model": 0.85}}
        wf["3"]["inputs"]["model"] = ["90", 0]
    plate = init_plate(row)
    denoise = float(row.get("denoise") or 0.62)
    if tag == "B":
        first = os.path.join(KF, "%s_A.png" % row["id"])
        if os.path.exists(first) and os.path.getsize(first) > 100000:
            plate, denoise = first, float(row.get("denoise_b") or 0.30)
    if plate:
        wf["10"] = {"class_type": "LoadImage", "inputs": {"image": upload_fit(plate)}}
        wf["12"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["10", 0], "vae": ["4", 2]}}
        wf["3"]["inputs"]["latent_image"] = ["12", 0]
        wf["3"]["inputs"]["denoise"] = denoise
    wf["9"]["inputs"]["filename_prefix"] = "mvloop"
    return wf


def kf_wf(row, tag):
    """关键帧工作流。带 asset_refs 的行走资产先行（锁定词面 + 底图 + LoRA）；旧行保留纯文字路线。"""
    text = row["kfA" if tag == "A" else "kfB"]
    seed = 70000 + row["beat"] + 1000 * row.get("kf_round", 0) + (0 if tag == "A" else 1)
    if not row.get("asset_refs"):
        return qwen_wf(text, seed) if row["engine"] == "qwen" else lora_wf(text, seed, row.get("char"))
    world = locked_wording(row)
    return shot_wf((world + ". " + text) if world else text, seed, row, tag)


def stamp_glyph(row, path):
    """字形镜（行里带 glyph 配置）：图像模型写不出真字——关键帧落盘后，把真实字形层按四点压回去。
    不带 glyph 的行不触发；压印失败不拦流程，只在日志里留一行（审片时看得出）。"""
    g = row.get("glyph")
    if not g or not os.path.exists(path):
        return False
    lp = os.path.join(ROOT, g["layer"])
    if not os.path.exists(lp):
        log("GLYPH layer missing for %s: %s" % (row.get("id"), g["layer"])); return False
    cmd = [sys.executable, os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "glyph_layer.py"), "apply", "--base", path, "--layer", lp,
           "--out", path, "--quad", ",".join(str(x) for x in g["quad"]), "--depth", str(g.get("depth", 0.5)),
           "--rim", str(g.get("rim", 0.3)), "--light", g.get("light", "ul")]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    if r.returncode != 0:
        log("GLYPH stamp failed for %s: %s" % (row.get("id"), (r.stderr or "")[-200:])); return False
    log("GLYPH stamped %s (%s)" % (row.get("id"), os.path.basename(g["layer"])))
    return True


def save_image(out_info, dest):
    imgs = []
    for node in out_info.get("outputs", {}).values():
        imgs += node.get("images", [])
    if not imgs:
        raise RuntimeError("no image output")
    im = imgs[0]
    q = urllib.parse.urlencode({"filename": im["filename"], "subfolder": im.get("subfolder", ""),
                                "type": im.get("type", "output")})
    data = urllib.request.urlopen(COMFY + "/view?" + q, timeout=120).read()
    io.open(dest, "wb").write(data)
    return len(data)


def block_row(row, reason, detail):
    """Terminal block: stays BLOCKED until a director ruling; the watchdog never auto-unblocks these rows."""
    row["block_state"] = row["state"]
    row["state"] = "BLOCKED"
    row["block_reason"] = reason
    row["block_detail"] = detail[:200]
    log("BLOCKED %s [%s] %s" % (row["id"], reason, detail[:120]))


def gate_fails(stdout):
    """Failing check names from one kf_gate.py row (frame verdict size luma contrast hot warm fails)."""
    for line in (stdout or "").splitlines():
        p = line.split()
        if len(p) >= 7 and p[1] == "PASS":
            return "ok"
        if len(p) >= 8 and p[1] == "FAIL":
            return p[7]
    return "?"


def apply_fix(row, gate_out):
    """从闸输出里取失败项，按 FAIL_ACTIONS 只追加一条约束（不推翻原描述）。"""
    fixes = []
    for key, act in FAIL_ACTIONS.items():
        if key in gate_out:
            fixes.append(act)
    if not fixes:
        return False
    add = " " + fixes[0]
    for k in ("kfA", "kfB"):
        if add.strip() not in row.get(k, ""):
            row[k] = row.get(k, "") + add
    row["last_fix"] = fixes[0][:80]
    return True


VARIANT_MUTATIONS = [
    ("low_angle", "seen from a very low angle close to the ground, the stone towering"),
    ("hard_side", "one hard side light from the right, everything else black"),
    ("long_lens", "long lens compression, background falling away into darkness"),
    ("night_blue", "night exterior with a single warm window as the only light"),
    ("silhouette", "subject reduced to a silhouette against a lit wall"),
]


def make_variant(row, cycle):
    """每 3 轮给一条新镜加一个变异（创新不占正片预算，赢了进配方库）。"""
    if cycle == 0 or cycle % 3 != 0:
        return row
    name, add = VARIANT_MUTATIONS[(cycle // 3) % len(VARIANT_MUTATIONS)]
    row["kfA"] = row.get("kfA", "") + ", " + add
    row["variant"] = name
    log("VARIANT %s on %s" % (name, row["id"]))
    return row


# ---------- 主 tick ----------
def tick():
    beat_ts()
    st = load_state()
    rows = load_queue()
    touched = set()
    if not rows:
        refill(); rows = load_queue()

    # 收账优先：已有裁决卡的试烧审/终审行先结（零 GPU，不占烧制窗），再挑要烧的活
    closed = 0
    for _r in list(rows):
        if _r["state"] in ("TEST_QC", "FINAL_REVIEW"):
            _stage = "test" if _r["state"] == "TEST_QC" else "final"
            if mv_review.ready(_r, _stage):
                apply_review(_r, mv_review.apply(_r, _stage), st)
                touched.add(_r["id"]); closed += 1
    if closed:
        save_queue_merged(rows, touched); save_state(st)
        log("CLOSE %d reviewed row(s)" % closed)
        return          # 收账轮独立：下一轮再挑要烧的活（避免同一轮跨阶段推进）

    # 预取：烧制在飞时，先把"下一镜的首帧"塞进 ComfyUI 队列（模型不卸载就不空窗）
    pf = st.get("prefetch")
    if pf:
        state_pf, out_pf = poll(pf["prompt_id"], 30)
        if state_pf == "done":
            try:
                n = save_image(out_pf, os.path.join(KF, "%s_A.png" % pf["shot"]))
                for r in rows:
                    if r["id"] == pf["shot"] and r["state"] == "NEW":
                        r["state"] = "KF_B"
                        touched.add(r["id"])
                log("PREFETCH KF_A done %s (%dKB)" % (pf["shot"], n // 1024))
            except Exception as e:
                log("PREFETCH save failed %r" % (e,))
            st["prefetch"] = None
            save_queue_merged(rows, touched); save_state(st)
        elif state_pf == "timeout" and time.time() - pf.get("since", 0) > 900:
            st["prefetch"] = None
            save_queue_merged(rows, touched); save_state(st)

    # 有在飞提交 -> 先收
    if st.get("prompt_id"):
        stage = st.get("stage")
        _bk = "KF" if stage.startswith("KF") else ("GATE" if stage.startswith("GATE") else stage.split(":")[0])
        budget = BUDGET.get(_bk, 600)
        if stage == "BURN480" and any(r["id"] == st.get("shot") and r.get("long_probe") for r in rows):
            budget = 3600  # a long-take probe runs far past the normal 480 budget
        state, out = poll(st["prompt_id"], max(5, budget - (time.time() - st.get("since", time.time()))))
        if state == "timeout":
            log("STALL %s on %s -> retry" % (stage, st.get("shot")))
            st.update(prompt_id=None, stage=None)
            for r in rows:
                if r["id"] == st.get("shot"):
                    touched.add(r["id"])
                    r["tries"] = r.get("tries", 0) + 1
                    if r["tries"] >= MAX_TRIES:
                        block_row(r, "STALL", "%s stalled %d times" % (stage, r["tries"]))
            save_queue_merged(rows, touched); save_state(st); return
        shot = st["shot"]
        row = next((r for r in rows if r["id"] == shot), None)
        touched.add(shot)
        if row is None:
            st.update(prompt_id=None, stage=None); save_state(st); return

        if stage == "KF_A":
            pa = os.path.join(KF, "%s_A.png" % shot)
            n = save_image(out, pa)
            if row.get("glyph"):
                stamp_glyph(row, pa)
            row["state"] = "KF_B"; log("KF_A done %s (%dKB)" % (shot, n // 1024))
        elif stage == "KF_B":
            pb = os.path.join(KF, "%s_B.png" % shot)
            n = save_image(out, pb)
            if row.get("glyph"):
                stamp_glyph(row, pb)
            row["state"] = "KF_GATE"; log("KF_B done %s (%dKB)" % (shot, n // 1024))
        elif stage in ("BURN480", "BURN768"):
            stt = (out or {}).get("status", {}) or {}
            if stt.get("status_str") == "error":
                msg = json.dumps(stt.get("messages", []))[:240]
                log("BURN error %s: %s" % (shot, msg))
            vids = []
            for node in out.get("outputs", {}).values():
                vids += node.get("gifs", []) or node.get("videos", []) or node.get("images", []) or []
            if not vids:
                row["tries"] = row.get("tries", 0) + 1
                log("BURN no video output %s (try %d)" % (shot, row["tries"]))
                if row["tries"] >= MAX_TRIES:
                    block_row(row, "BURN", "no video output; comfy status=%s" % stt.get("status_str"))
            else:
                v = vids[0]
                q = urllib.parse.urlencode({"filename": v["filename"], "subfolder": v.get("subfolder", ""),
                                            "type": v.get("type", "output")})
                data = urllib.request.urlopen(COMFY + "/view?" + q, timeout=600).read()
                if len(data) < 60000:
                    row["tries"] = row.get("tries", 0) + 1
                    log("BURN tiny clip %s (try %d)" % (shot, row["tries"]))
                    if row["tries"] >= MAX_TRIES:
                        block_row(row, "BURN", "clip under 60KB x%d" % row["tries"])
                else:
                    suffix = "480" if stage == "BURN480" else "768"
                    dest = os.path.join(CLIPS, "%s_%s.mp4" % (shot, suffix))
                    io.open(dest, "wb").write(data)
                    if stage == "BURN480":
                        row["state"] = "TEST_QC"; row["test_round"] = row.get("test_round", 0) + 1
                    else:
                        row["state"] = "SHOT_QC"; row["final_round"] = row.get("final_round", 0) + 1
                    log("BURN%s done %s (%.1fMB)" % (suffix, shot, len(data) / 1048576))
        st.update(prompt_id=None, stage=None)
        save_queue_merged(rows, touched); save_state(st); return

    # 无在飞 -> 取下一条并推进一步
    row = pick_active(rows)
    if row is None:
        added = refill()
        rows = load_queue(); row = pick_active(rows)
        if row is None:
            log("IDLE: nothing to do (added=%d)" % added)
            live = [r for r in rows if r["state"] not in ("DONE", "BLOCKED")]
            wait = [r["id"] for r in live if r["state"] in ("TEST_QC", "FINAL_REVIEW")]
            blocked = [r for r in rows if r["state"] == "BLOCKED"]
            if wait:
                alert("NEEDS-VERDICT", "%d 行等裁决（人眼签字后才动）：%s" % (len(wait), ",".join(wait[:10])))
            elif blocked:
                why = {}
                for r in blocked:
                    k = r.get("block_reason") or "?"
                    why[k] = why.get(k, 0) + 1
                alert("ALL-BLOCKED", "全部行阻塞：%s（看 ALERTS/block_detail 决定补什么）" % json.dumps(why, ensure_ascii=False))
            save_queue_merged(rows, touched); return

    shot, state = row["id"], row["state"]
    touched.add(shot)  # this branch advances the row itself (gate / submit / QC): its changes must be written back
    st.update(shot=shot, attempts=row.get("tries", 0))

    if state in ("NEW", "KF_A"):   # KF_A 走到这里 = 首帧交出去后引擎/ComfyUI 重启过，没有在飞可收 -> 重交
        ok, why = asset_gate(row)
        if not ok:
            alert("ASSET-LOCK", "%s 资产闸拦下：%s（板/词面未签或引用未签）" % (shot, (why or "")[:200]))
            block_row(row, "ASSET-LOCK", why)
            save_queue_merged(rows, touched); save_state(st); return
        wf = kf_wf(row, "A")
        st.update(stage="KF_A", prompt_id=submit(wf), since=time.time())
        log("submit KF_A %s%s" % (shot, " (resubmit)" if state == "KF_A" else ""))
    elif state == "KF_B":
        wf = kf_wf(row, "B")
        st.update(stage="KF_B", prompt_id=submit(wf), since=time.time())
        log("submit KF_B %s" % shot)
    elif state == "KF_GATE":
        pa = os.path.join(KF, "%s_A.png" % shot); pb = os.path.join(KF, "%s_B.png" % shot)
        kind = row.get("gate_type") or ("face" if (row["engine"] == "lora" or row.get("char")) else "place")
        gargs = [sys.executable, "-u", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "kf_gate.py"),
                 "--film", row.get("film") or "", "--line", row.get("line") or ""]
        r = subprocess.run(gargs + ["--file", pa, "--type", kind], capture_output=True, text=True, encoding="utf-8",
                            errors="replace", env=GATE_ENV)
        r2 = subprocess.run(gargs + ["--file", pb, "--type", kind], capture_output=True, text=True, encoding="utf-8",
                             errors="replace", env=GATE_ENV)
        ok = (r.returncode == 0 and r2.returncode == 0)
        with io.open(CYCLE_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": time.strftime("%F %T"), "event": "KF_GATE", "shot": shot, "pass": ok,
                                "A": (r.stdout or "")[-140:].strip(), "B": (r2.stdout or "")[-140:].strip()},
                               ensure_ascii=False) + "\n")
        if ok:
            row["state"] = "BURN480"; log("KF_GATE PASS %s -> BURN480" % shot)
        else:
            row["tries"] = row.get("tries", 0) + 1
            row["kf_round"] = row.get("kf_round", 0) + 1   # 同种子同词重出只会得到同一张挂掉的帧
            # FAIL_ACTIONS describes the amber-on-black look; on 2026-12-03 those lines rewrote three shots
            # (river glints, street lamps, cold-grey dawn) toward "smaller flame / amber cast". Rewriting the prompt
            # is opt-in per row (auto_fix); a persistent gate failure goes to the director with its failing checks.
            if row.get("auto_fix"):
                apply_fix(row, (r.stdout or "") + (r2.stdout or ""))
            detail = "A:%s B:%s ruler=%s" % (gate_fails(r.stdout), gate_fails(r2.stdout), kind)
            log("KF_GATE FAIL %s (try %d) %s" % (shot, row["tries"], detail))
            if row["tries"] >= MAX_TRIES:
                alert("KF-GATE-FAIL", "%s 连挂 %d 次：A:%s B:%s（要导演席定：改镜/改板/放宽尺）"
                      % (shot, row["tries"], gate_fails(r.stdout), gate_fails(r2.stdout)))
                block_row(row, "KF_GATE", detail)
            else:
                row["state"] = "NEW"
    elif state in ("BURN480", "BURN768"):
        frames = snap_length(row.get("src_s") or row.get("dur", 3.81))   # 慢放镜按源片秒数烧
        if frames > MAX_SINGLE_FRAMES and not (state == "BURN480" and row.get("long_probe")):
            block_row(row, "LONG_SHOT", "%d frames > %d: split into shorter segments before burning" % (frames, MAX_SINGLE_FRAMES))
            save_queue_merged(rows, touched); save_state(st); return
        wf = json.load(io.open(os.path.join(JAY, "local-i2v", "wf_h3_i2v_768p_int8.json"), encoding="utf-8"))
        wf["1"]["inputs"]["unet_name"] = "minimax_h3_fl2va_pruned_int8_convrot.safetensors"
        wf["2"]["inputs"]["lora_name"] = "minimax_h3_fl2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors"
        wf["3"]["inputs"]["clip_name"] = "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors"
        wf["4"]["inputs"]["vae_name"] = "minimax_h3_video_vae_fp16.safetensors"
        wf["6"]["inputs"]["prompt"] = (row.get("motion_locked") or row["motion"]) + ". Single continuous take at 24fps, 16:9."
        wf["6"]["inputs"]["length"] = snap_length(row.get("src_s") or row.get("dur", 3.81))   # 慢放镜按源片秒数烧
        wf["6"]["inputs"]["width"] = 832 if state == "BURN480" else 1344
        wf["6"]["inputs"]["height"] = 480 if state == "BURN480" else 768
        wf["10"]["inputs"]["noise_seed"] = 80000 + row["beat"] + 1000 * row.get("kf_round", 0) + 100 * row.get("burn_salt", 0)
        # 首尾帧都挂上（fl2va）
        for tag, key in (("A", "first_frame"), ("B", "last_frame")):
            img_path = os.path.join(KF, "%s_%s.png" % (shot, tag))
            with open(img_path, "rb") as fh:
                data = fh.read()
            boundary = "----loop" + uuid.uuid4().hex
            body = (("--%s\r\nContent-Disposition: form-data; name=\"image\"; filename=\"%s\"\r\n"
                     "Content-Type: image/png\r\n\r\n") % (boundary, os.path.basename(img_path))).encode() + data + \
                   ("\r\n--%s--\r\n" % boundary).encode()
            req = urllib.request.Request(COMFY + "/upload/image?overwrite=true", data=body,
                                         headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
            name = json.loads(urllib.request.urlopen(req, timeout=180).read()).get("name")
            wf.setdefault("16", {"class_type": "LoadImage", "inputs": {}})
            wf.setdefault("17", {"class_type": "LoadImage", "inputs": {}})
            node = "16" if tag == "A" else "17"
            wf[node]["inputs"]["image"] = name
            wf["6"]["inputs"][key] = [node, 0]
        st.update(stage=state, prompt_id=submit(wf), since=time.time())
        log("submit %s %s" % (state, shot))
        # 预取下一镜首帧（只预取一次，避免堆积）
        if not st.get("prefetch"):
            nxt = next((r for r in rows if r["id"] != shot and r["state"] == "NEW" and can_act(r)
                        and asset_gate(r)[0]), None)   # 世界没签齐的行不预取（预取了也进不了片）
            if nxt:
                wf2 = kf_wf(nxt, "A")
                st["prefetch"] = {"shot": nxt["id"], "stage": "KF_A",
                                  "prompt_id": submit(wf2), "since": time.time()}
                log("PREFETCH submit KF_A %s" % nxt["id"])
    elif state == "TEST_QC":
        apply_review(row, mv_review.apply(row, "test"), st)
    elif state == "FINAL_REVIEW":
        apply_review(row, mv_review.apply(row, "final"), st)
    elif state == "SHOT_QC":
        # 成镜机器体检（规格/帧数/复读/中段黑场/色温线）+ 尾帧对位；过了才送成镜审
        clip = os.path.join(CLIPS, "%s_768.mp4" % shot)
        tgt = os.path.join(KF, "%s_B.png" % shot)
        ok = os.path.exists(clip) and os.path.getsize(clip) > 60000
        detail = "clip missing or under 60KB"
        if ok:
            mc = mv_review.build(row, "final")["final"]["machine"]
            ok = bool(mc.get("ok"))
            detail = ",".join(mc.get("fails") or ["clip machine checks failed"])
        if ok and not os.path.exists(tgt):
            ok = False
            detail = "B keyframe missing on disk (cannot check the last frame)"
        if ok:
            r = subprocess.run([sys.executable, "-u", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "tailframe_hit.py"),
                                "--clip", clip, "--target", tgt, "--min", "0.70"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", env=GATE_ENV)
            ok = (r.returncode == 0)
            log("TAILFRAME %s: %s" % (shot, (r.stdout or "").strip()[-120:]))
            if not ok:
                detail = "last frame missed the B keyframe"
        if ok:
            row["state"] = "FINAL_REVIEW"
            log("SHOT_QC PASS %s -> FINAL_REVIEW (waiting for a verdict)" % shot)
        else:
            row["qc_fails"] = row.get("qc_fails", 0) + 1
            row["burn_salt"] = row.get("burn_salt", 0) + 1
            row["state"] = "BURN768"
            log("SHOT_QC FAIL %s (x%d) %s" % (shot, row["qc_fails"], detail[:120]))
            if row["qc_fails"] >= MAX_TRIES:
                block_row(row, "SHOT-QC", detail[:160])
    save_queue_merged(rows, touched); save_state(st)


def apply_review(row, act, st):
    """落实一张裁决卡：goto=换站；block=终止阻塞等导演；stay=等审（只在状态变化时记一行）。"""
    if act[0] == "goto":
        if act[1] == "DONE":
            finish(row, st)
        else:
            row["state"] = act[1]
            log("REVIEW %s -> %s (by %s)" % (row["id"], act[1], row.get("review_by", "-")))
    elif act[0] == "block":
        block_row(row, act[1], act[2])
    elif act[1]:
        log("REVIEW %s" % act[1])


def finish(row, st):
    """一镜走完全流程才算 DONE：关键帧闸 → 480 试烧 → 试烧审签字 → 768 正烧 → 机器体检 → 成镜审签字。"""
    row["state"] = "DONE"
    row["tier"] = "final"
    st["cycle"] = st.get("cycle", 0) + 1
    with io.open(CYCLE_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": time.strftime("%F %T"), "event": "CYCLE_DONE", "shot": row["id"],
                            "lyric": row["lyric"], "film": row.get("film", ""), "scene": row.get("scene"),
                            "cycle": st["cycle"], "kf_round": row.get("kf_round", 0),
                            "revisions": row.get("revisions", 0), "review_by": row.get("review_by")},
                           ensure_ascii=False) + "\n")
    with io.open(RETRO, "a", encoding="utf-8") as f:
        f.write("\n### 第 %d 轮复盘 · %s（%s）\n- 交付：`clips-loop/%s_768.mp4`\n- 过程：关键帧改 %d 轮、提示词改 %d 轮；试烧审=%s，成镜审=%s\n- 定稿提示词：`%s`\n" % (
            st["cycle"], row["id"], row["lyric"], row["id"], row.get("kf_round", 0), row.get("revisions", 0),
            row.get("review_by", "-"), row.get("final_review", "-"),
            (row.get("motion_locked") or row.get("motion") or "")[:200]))
    log("CYCLE %d DONE: %s" % (st["cycle"], row["id"]))
    if st["cycle"] % 3 == 0:
        with io.open(RETRO, "a", encoding="utf-8") as f:
            f.write("\n## 三轮回审（第 %d 轮）\n%s\n" % (st["cycle"], mv_review.retro_text(3)))
        log("COLLECTIVE REVIEW at cycle %d" % st["cycle"])


def release_asset_blocks():
    """资产签齐后放行因 ASSET-LOCK 阻塞的行（回到被阻塞时的站点；行自己的 asset_refs 仍要过资产闸）。"""
    if not acquire_loop_lock(block=True, wait=30):
        print("loop busy"); return 3
    try:
        st = load_state(); rows = load_queue(); touched = set(); n = 0; held = 0
        if os.path.exists(os.path.join(JAY, "ASSET-LOCK")):
            print("ASSET-LOCK still held (an asset build is running)"); return 3
        for r in rows:
            if r["state"] == "BLOCKED" and r.get("block_reason") == "ASSET-LOCK":
                touched.add(r["id"])
                ok, why = asset_gate(r)
                r.pop("block_reason", None); r.pop("block_detail", None)
                if ok:
                    r["state"] = r.get("block_state") or "NEW"; n += 1
                else:
                    r["block_reason"] = "ASSET-LOCK"; r["block_detail"] = why[:200]; held += 1
        save_queue_merged(rows, touched); save_state(st)
        print("released %d row(s), still held %d" % (n, held))
        return 0
    finally:
        release_loop_lock()


def write_board(rows, st):
    """给人看的一页看板：队列状态 + 最近复盘 + 本轮变异 + 判据。"""
    p = os.path.join(JAY, "BOARD-MV-LOOP.md")
    done = [r for r in rows if r["state"] == "DONE"]
    act = next((r for r in rows if r["state"] not in ("DONE", "BLOCKED")), None)
    lines = ["# MV 自循环看板", "",
             "更新时间：%s　｜　轮次：%d　｜　完成 %d / %d　｜　阻塞 %d" %
             (time.strftime("%F %T"), st.get("cycle", 0), len(done), len(rows),
              sum(1 for r in rows if r["state"] == "BLOCKED")), "",
             "## 队列", "", "| 镜 | 片 | 状态 | 试次 | 歌词 | 变异 |", "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append("| %s | %s | %s | %d | %s | %s |" % (r["id"], r.get("film_name", "—"), r["state"],
                                                       r.get("tries", 0), r["lyric"][:12], r.get("variant", "—")))
    if act:
        lines += ["", "## 在办", "", "- 镜：%s（%s）" % (act["id"], act["lyric"]),
                  "- 阶段：%s　试次：%d" % (act["state"], act.get("tries", 0))]
        if act.get("last_fix"):
            lines.append("- 上次修正：%s" % act["last_fix"])
    lines += ["", "## 判据（每轮必过）", "",
              "- KF：规格 1344×768 / 曝光 0.10–0.58 / 对比 ≥0.07 / 高光 ≤3%（字纹 6%）/ 色温 R−B ≥ −0.02 / 亮点团 ≤3",
              "- 烧片：480 试烧 → 768 正烧；片段 ≥60KB 且能解码",
              "- 复盘：每轮写 `loop-cycles.jsonl`；每 3 轮写 `loop-retros.md` 集体复审",
              "- 本地化：`local_only_guard.py` 必须 LOCAL-ONLY PASS"]
    io.open(p, "w", encoding="utf-8").write("\n".join(lines))


def status():
    rows = load_queue()
    st = load_state()
    print("shots: %d | done: %d | blocked: %d | active: %s@%s" % (
        len(rows), sum(1 for r in rows if r["state"] == "DONE"),
        sum(1 for r in rows if r["state"] == "BLOCKED"), st.get("shot"), st.get("stage")))
    for r in rows:
        note = ("  [%s] %s" % (r["block_reason"], r.get("block_detail", "")[:70])) if r.get("block_reason") else ""
        print("  %-5s %-12s tries=%d  %s%s" % (r["id"], r["state"], r.get("tries", 0), r["lyric"][:18], note))


    al = []
    if os.path.exists(ALERTS):
        al = [json.loads(l) for l in io.open(ALERTS, encoding="utf-8") if l.strip()][-5:]
    if al:
        print("-- alerts (last %d) --" % len(al))
        for x in al:
            print("  %s  %-20s %s" % (x.get("ts"), x.get("kind"), (x.get("detail") or "")[:90]))


def daemon(hours=12, poll=8):
    """连续流：不停 tick，间隔仅 poll 秒（消灭 2 分钟空窗）。心跳写 loop-heartbeat.json。"""
    if not acquire_loop_lock(block=True, wait=max(1.0, hours * 3600)):
        log("DAEMON abort: loop lock never became free")
        return
    end = time.time() + hours * 3600
    idle = 0
    log("DAEMON start (%.1fh, poll=%ds)" % (hours, poll))
    while time.time() < end:
        m0 = os.path.getmtime(STATE) if os.path.exists(STATE) else 0
        try:
            tick()
        except Exception as e:
            log("tick error: %r" % (e,))
            time.sleep(30)
        finally:
            release_loop_lock()
        beat_ts()
        m1 = os.path.getmtime(STATE) if os.path.exists(STATE) else 0
        idle = 0 if m1 != m0 else idle + 1
        # Nothing was written = queue is idle: back off (kept under the 180s heartbeat rule).
        time.sleep(poll if m1 != m0 else min(30 * idle, 120))
        if time.time() < end and not acquire_loop_lock(block=True, wait=max(1.0, end - time.time())):
            break
    release_loop_lock()
    log("DAEMON end")


def main():
    global LOG_FILE
    cmd = sys.argv[1] if len(sys.argv) > 1 else "tick"
    if cmd == "tick":
        if not acquire_loop_lock():
            return  # the daemon (or another tick) owns the loop right now
        try:
            tick()
        finally:
            release_loop_lock()
    elif cmd == "daemon":
        hours = float(sys.argv[2]) if len(sys.argv) > 2 else 12.0
        LOG_FILE = TICKLOG
        daemon(hours)
    elif cmd == "status":
        status()
    elif cmd in ("verdict", "pending", "show", "strip", "sheet"):
        sys.argv = [sys.argv[0], cmd] + sys.argv[2:]
        mv_review.main()
    elif cmd == "unblock-asset":
        release_asset_blocks()
    elif cmd == "reset":
        save_state({"shot": None, "stage": None, "prompt_id": None, "since": 0, "attempts": 0, "cycle": 0})
        print("state reset")
    else:
        print("usage: mv_loop.py [tick|daemon <hours>|status|reset|verdict <shot> --decision ...|pending|show <shot>|"
              "strip <shot>|sheet --scene sc01|unblock-asset]")


if __name__ == "__main__":
    main()

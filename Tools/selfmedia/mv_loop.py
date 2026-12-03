# -*- coding: utf-8 -*-
"""mv_loop.py — MV 自循环引擎（状态机 + 异步提交 + 防闲置/防断档/防幻觉 + 复盘）。

一轮 = 一个镜头从"首尾帧"走到"成片质量通过"。
每次 tick 只做一步、不阻塞；克重作业用 ComfyUI 异步提交 + 轮询。

用法:
  python Tools/selfmedia/mv_loop.py tick      # 推进一步（调度器每 2 分钟一次）
  python Tools/selfmedia/mv_loop.py status    # 打印队列/状态
  python Tools/selfmedia/mv_loop.py reset     # 清状态（不动产物）

状态机（每镜）:
  NEW -> KF_A -> KF_B -> KF_GATE -> BURN480 -> BURN768 -> SHOT_QC -> DONE
  任一步失败: attempts++ 并回退到该步（最多 3 次，超限 -> BLOCKED 并上报）

防三类病:
  闲置/断档: 队列空 -> 立刻从 SHOTLIST 补货；补不到 -> 写 PRODUCER-VIOLATION
  幻觉    : 每个"完成"必须以磁盘事实为准（文件存在+尺寸+闸输出），无产物不算完成
  停顿    : 每次提交记 (prompt_id, since)；超过该阶段预算 -> 视为停顿，清理并重试
"""
import io, json, math, os, subprocess, sys, time, urllib.parse, urllib.request, uuid

ROOT = r"K:\Fluxgroup\FluxGroup"
JAY = os.path.join(ROOT, "cph4", "fleet", "mv-album-001-jay")
MED = os.path.join(ROOT, "media", "mv-album-001-jay")
KF = os.path.join(MED, "kf-loop")
CLIPS = os.path.join(MED, "clips-loop")
STATE = os.path.join(JAY, "loop-state.json")
QUEUE = os.path.join(JAY, "shotqueue.jsonl")
CYCLE_LOG = os.path.join(JAY, "loop-cycles.jsonl")
RETRO = os.path.join(JAY, "loop-retros.md")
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


BUDGET = {"KF": 300, "GATE": 120, "BURN480": 900, "BURN768": 2400, "QC": 300}
MAX_TRIES = 3
# Character LoRA follows the row's `char` token; anything unknown falls back to the male lead.
LORA_BY_CHAR = {"jman": "jman_v4.safetensors", "ljher": "ljher_v1.safetensors"}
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


def refill():
    """队列空 -> 从注册表里所有影片的 shotlist 补货；补不到才报生产者违规。"""
    rows = load_queue()
    have = {r["id"] for r in rows}
    added = 0
    films = []
    if os.path.exists(SHOTLIST_INDEX):
        films = json.load(io.open(SHOTLIST_INDEX, encoding="utf-8")).get("films", [])
    else:
        films = [{"id": "ayxq", "shotlist": os.path.basename(SHOTLIST)}]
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
                         "state": "NEW", "tries": 0})
            added += 1
    save_queue(rows)
    if added == 0 and not any(r["state"] not in ("DONE", "BLOCKED") for r in rows):
        with io.open(CYCLE_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": time.strftime("%F %T"), "event": "PRODUCER-VIOLATION",
                                "why": "所有影片的 shotlist 都跑完了，需要新的镜头设计"}, ensure_ascii=False) + "\n")
        log("PRODUCER-VIOLATION: nothing to produce")
    return added


def pick_active(rows):
    for r in rows:
        if r["state"] not in ("DONE", "BLOCKED"):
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
        budget = BUDGET.get(stage.split(":")[0], 600)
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
            n = save_image(out, os.path.join(KF, "%s_A.png" % shot))
            row["state"] = "KF_B"; log("KF_A done %s (%dKB)" % (shot, n // 1024))
        elif stage == "KF_B":
            n = save_image(out, os.path.join(KF, "%s_B.png" % shot))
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
                    row["state"] = "BURN768" if stage == "BURN480" else "SHOT_QC"
                    log("BURN%s done %s (%.1fMB)" % (suffix, shot, len(data) / 1048576))
        st.update(prompt_id=None, stage=None)
        save_queue_merged(rows, touched); save_state(st); return

    # 无在飞 -> 取下一条并推进一步
    row = pick_active(rows)
    if row is None:
        added = refill()
        rows = load_queue(); row = pick_active(rows)
        if row is None:
            log("IDLE: nothing to do (added=%d)" % added); save_queue_merged(rows, touched); return

    shot, state = row["id"], row["state"]
    touched.add(shot)  # this branch advances the row itself (gate / submit / QC): its changes must be written back
    st.update(shot=shot, attempts=row.get("tries", 0))

    if state == "NEW":
        wf = qwen_wf(row["kfA"], 70000 + row["beat"]) if row["engine"] == "qwen" else lora_wf(row["kfA"], 70000 + row["beat"], row.get("char"))
        st.update(stage="KF_A", prompt_id=submit(wf), since=time.time())
        log("submit KF_A %s" % shot)
    elif state == "KF_B":
        wf = qwen_wf(row["kfB"], 70001 + row["beat"]) if row["engine"] == "qwen" else lora_wf(row["kfB"], 70001 + row["beat"], row.get("char"))
        st.update(stage="KF_B", prompt_id=submit(wf), since=time.time())
        log("submit KF_B %s" % shot)
    elif state == "KF_GATE":
        pa = os.path.join(KF, "%s_A.png" % shot); pb = os.path.join(KF, "%s_B.png" % shot)
        kind = row.get("gate_type") or ("face" if row["engine"] == "lora" else "light")
        r = subprocess.run([sys.executable, "-u", os.path.join(ROOT, "Tools", "selfmedia", "kf_gate.py"),
                            "--file", pa, "--type", kind], capture_output=True, text=True, encoding="utf-8",
                            errors="replace", env=GATE_ENV)
        r2 = subprocess.run([sys.executable, "-u", os.path.join(ROOT, "Tools", "selfmedia", "kf_gate.py"),
                             "--file", pb, "--type", kind], capture_output=True, text=True, encoding="utf-8",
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
            # FAIL_ACTIONS describes the amber-on-black look; on 2026-12-03 those lines rewrote three shots
            # (river glints, street lamps, cold-grey dawn) toward "smaller flame / amber cast". Rewriting the prompt
            # is opt-in per row (auto_fix); a persistent gate failure goes to the director with its failing checks.
            if row.get("auto_fix"):
                apply_fix(row, (r.stdout or "") + (r2.stdout or ""))
            detail = "A:%s B:%s ruler=%s" % (gate_fails(r.stdout), gate_fails(r2.stdout), kind)
            log("KF_GATE FAIL %s (try %d) %s" % (shot, row["tries"], detail))
            if row["tries"] >= MAX_TRIES:
                block_row(row, "KF_GATE", detail)
            else:
                row["state"] = "NEW"
    elif state in ("BURN480", "BURN768"):
        frames = snap_length(row.get("dur", 3.81))
        if frames > MAX_SINGLE_FRAMES and not (state == "BURN480" and row.get("long_probe")):
            block_row(row, "LONG_SHOT", "%d frames > %d: split into shorter segments before burning" % (frames, MAX_SINGLE_FRAMES))
            save_queue_merged(rows, touched); save_state(st); return
        wf = json.load(io.open(os.path.join(JAY, "local-i2v", "wf_h3_i2v_768p_int8.json"), encoding="utf-8"))
        wf["1"]["inputs"]["unet_name"] = "minimax_h3_fl2va_pruned_int8_convrot.safetensors"
        wf["2"]["inputs"]["lora_name"] = "minimax_h3_fl2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors"
        wf["3"]["inputs"]["clip_name"] = "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors"
        wf["4"]["inputs"]["vae_name"] = "minimax_h3_video_vae_fp16.safetensors"
        wf["6"]["inputs"]["prompt"] = row["motion"] + ". Single continuous take at 24fps, 16:9."
        wf["6"]["inputs"]["length"] = snap_length(row.get("dur", 3.81))
        wf["6"]["inputs"]["width"] = 832 if state == "BURN480" else 1344
        wf["6"]["inputs"]["height"] = 480 if state == "BURN480" else 768
        wf["10"]["inputs"]["noise_seed"] = 80000 + row["beat"]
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
            nxt = next((r for r in rows if r["id"] != shot and r["state"] == "NEW"), None)
            if nxt:
                wf2 = (qwen_wf(nxt["kfA"], 70000 + nxt["beat"]) if nxt["engine"] == "qwen"
                       else lora_wf(nxt["kfA"], 70000 + nxt["beat"], nxt.get("char")))
                st["prefetch"] = {"shot": nxt["id"], "stage": "KF_A",
                                  "prompt_id": submit(wf2), "since": time.time()}
                log("PREFETCH submit KF_A %s" % nxt["id"])
    elif state == "SHOT_QC":
        clip = os.path.join(CLIPS, "%s_768.mp4" % shot)
        tgt = os.path.join(KF, "%s_B.png" % shot)
        ok = os.path.exists(clip) and os.path.getsize(clip) > 60000
        if ok and os.path.exists(tgt):
            r = subprocess.run([sys.executable, "-u", os.path.join(ROOT, "Tools", "selfmedia", "tailframe_hit.py"),
                                "--clip", clip, "--target", tgt, "--min", "0.70"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            ok = (r.returncode == 0)
            log("TAILFRAME %s: %s" % (shot, (r.stdout or "").strip()[-120:]))
        if ok:
            row["state"] = "DONE"
        else:
            row["qc_fails"] = row.get("qc_fails", 0) + 1
            row["state"] = "BURN768"
            if row["qc_fails"] >= 2:
                block_row(row, "TAILFRAME", "last frame missed the B keyframe %d times" % row["qc_fails"])
        if ok:
            st["cycle"] = st.get("cycle", 0) + 1
            with io.open(CYCLE_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps({"ts": time.strftime("%F %T"), "event": "CYCLE_DONE", "shot": shot,
                                    "lyric": row["lyric"], "film": row.get("film", ""), "cycle": st["cycle"]}, ensure_ascii=False) + "\n")
            with io.open(RETRO, "a", encoding="utf-8") as f:
                f.write("\n### 第 %d 轮复盘 · %s（%s）\n- 交付：`clips-loop/%s_768.mp4`\n- 通过：KF 双帧闸 + 480 试烧 + 768 正烧 + 逐镜 QC\n- 下一步：立刻接 %s\n" %
                        (st["cycle"], shot, row["lyric"], shot, "下一镜"))
            log("CYCLE %d DONE: %s" % (st["cycle"], shot))
            if st["cycle"] % 3 == 0:
                with io.open(RETRO, "a", encoding="utf-8") as f:
                    f.write("\n## 三轮回审（第 %d 轮）\n- 本三轮产出的共性缺陷、闸的误杀/漏杀、下一步要改的流程\n" % st["cycle"])
                log("COLLECTIVE REVIEW at cycle %d" % st["cycle"])
    save_queue_merged(rows, touched); save_state(st)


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
    elif cmd == "reset":
        save_state({"shot": None, "stage": None, "prompt_id": None, "since": 0, "attempts": 0, "cycle": 0})
        print("state reset")
    else:
        print("usage: mv_loop.py [tick|daemon <hours>|status|reset]")


if __name__ == "__main__":
    main()

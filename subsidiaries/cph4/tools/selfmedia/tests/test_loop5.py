# -*- coding: utf-8 -*-
# Unit checks for patch 5 on temp paths: no real queue / state / ComfyUI is written.
import io, json, os, shutil, sys, tempfile, time, types, urllib.parse
import importlib.util as il

SRC = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\tools\selfmedia"
REAL_JAY = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv-album-001-jay"
FR_A = r"D:\ComfyUI\ComfyUI\output\mvloop_00103_.png"
FR_B = r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\kf-loop\stone-Q11_B.png"

tmp = tempfile.mkdtemp(prefix="mvloop5-")
kf, clips, jay = (os.path.join(tmp, d) for d in ("kf", "clips", "jay"))
for d in (kf, clips, os.path.join(jay, "local-i2v"), os.path.join(jay, "kf-workflows")):
    os.makedirs(d)
json.dump({"1": {"inputs": {}}, "2": {"inputs": {}}, "3": {"inputs": {}}, "4": {"inputs": {}},
           "6": {"inputs": {}}, "10": {"inputs": {}}},
          io.open(os.path.join(jay, "local-i2v", "wf_h3_i2v_768p_int8.json"), "w", encoding="utf-8"))
shutil.copy(os.path.join(REAL_JAY, "kf-workflows", "wf_dreamshaper_xl_lightning_8steps.json"),
            os.path.join(jay, "kf-workflows"))
# 生产目录里全局尺是常驻输入；临时目录不带它，kf_gate 会落到内置尺（face 亮点团<=3），A 帧被误判——与生产对齐
shutil.copy(os.path.join(REAL_JAY, "kf-gate-thresholds.json"), os.path.join(jay, "kf-gate-thresholds.json"))


def load(name, path):
    spec = il.spec_from_file_location(name, path)
    m = il.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


mv = load("mvloop_t", os.path.join(SRC, "mv_loop.py"))
mv.KF, mv.CLIPS, mv.JAY = kf, clips, jay
mv.STATE, mv.QUEUE = os.path.join(tmp, "state.json"), os.path.join(tmp, "q.jsonl")
mv.CYCLE_LOG, mv.RETRO, mv.HEART, mv.LOCK = (os.path.join(tmp, n) for n in
                                             ("cycles.jsonl", "retro.md", "heart.json", "lock"))
submits, scripted = [], {}
mv.submit = lambda wf: submits.append(wf) or "fake-pid"
mv.poll = lambda pid, budget: scripted.pop("poll", ("timeout", None))
mv.save_image = lambda out, dest: (io.open(dest, "wb").write(b"x" * 10), 10)[1]
mv.qwen_wf = lambda prompt, seed, w=1344, h=768: {"p": prompt}


class FakeResp(object):
    def read(self):
        return b'{"name":"img.png"}'


class FakeReq(object):
    def __init__(self, url, data=None, headers=None):
        self.url = url


mv.urllib = types.SimpleNamespace(parse=urllib.parse, request=types.SimpleNamespace(
    Request=FakeReq, urlopen=lambda req, timeout=0: FakeResp()))


def row(**kw):
    base = {"id": "t", "film": "", "beat": 3, "lyric": "x", "engine": "qwen", "char": None, "dur": 3.81,
            "move": "push", "kfA": "PROMPT_A", "kfB": "PROMPT_B", "motion": "m", "state": "NEW", "tries": 0}
    base.update(kw)
    return base


def write_q(rows):
    io.open(mv.QUEUE, "w", encoding="utf-8").write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def read_q():
    return [json.loads(x) for x in io.open(mv.QUEUE, encoding="utf-8") if x.strip()]


def fresh_state(**kw):
    st = {"shot": None, "stage": None, "prompt_id": None, "since": 0, "attempts": 0, "cycle": 0, "prefetch": None}
    st.update(kw)
    mv.save_state(st)


def expect(cond, what):
    if not cond:
        raise SystemExit("FAIL: " + what)
    print("PASS:", what)


for sid in ("t-long", "t-short", "t-probe"):
    for tag in ("A", "B"):
        shutil.copy(FR_A, os.path.join(kf, "%s_%s.png" % (sid, tag)))
for tag, src in (("A", FR_A), ("B", FR_B)):
    for sid in ("stone-Q11", "t-pass"):
        shutil.copy(src, os.path.join(kf, "%s_%s.png" % (sid, tag)))

# 1 long takes are stopped before any upload/submit; a short take goes through
write_q([row(id="t-long", dur=14.14, state="BURN480")]); fresh_state(); del submits[:]
mv.tick()
r = read_q()[0]
expect(r["state"] == "BLOCKED" and r["block_reason"] == "LONG_SHOT" and r["block_state"] == "BURN480" and not submits,
       "long take (%d frames) blocked as LONG_SHOT before submitting" % mv.snap_length(14.14))
write_q([row(id="t-short", state="BURN480")]); fresh_state(); del submits[:]
mv.tick()
expect(len(submits) == 1 and submits[0]["6"]["inputs"]["length"] == 107 and read_q()[0]["state"] == "BURN480",
       "short take passes the guard and is submitted (107 frames)")
expect(submits[0]["6"]["inputs"]["first_frame"] == ["16", 0] and submits[0]["6"]["inputs"]["last_frame"] == ["17", 0],
       "first/last frames still wired")
write_q([row(id="t-probe", dur=14.14, state="BURN768", long_probe=True)]); fresh_state(); del submits[:]
mv.tick()
expect(read_q()[0]["block_reason"] == "LONG_SHOT" and not submits, "a flagged long take never reaches the 768 pass")
write_q([row(id="t-probe", dur=14.14, state="BURN480", long_probe=True)]); fresh_state(); del submits[:]
mv.tick()
expect(len(submits) == 1 and submits[0]["6"]["inputs"]["length"] == 345, "a flagged long take is submitted at 480 only (345 frames)")

# 2 gate failure x3 -> terminal block, prompts untouched; same frames pass under the right ruler
for i in range(3):
    write_q([row(id="stone-Q11", state="KF_GATE", tries=i, gate_type="face")]); fresh_state()
    mv.tick()
r = read_q()[0]
expect(r["state"] == "BLOCKED" and r["block_reason"] == "KF_GATE" and r["tries"] == 3, "3 gate failures end in BLOCKED[KF_GATE]")
expect(r["kfA"] == "PROMPT_A" and r["kfB"] == "PROMPT_B" and "last_fix" not in r, "a gate failure never rewrites the prompt")
expect("A:ok" in r["block_detail"] and "B:亮点团" in r["block_detail"] and "ruler=face" in r["block_detail"],
       "block detail names the failing check: " + r["block_detail"])
write_q([row(id="t-pass", state="KF_GATE", gate_type="place")]); fresh_state()
mv.tick()
expect(read_q()[0]["state"] == "BURN480", "the same frames under the place ruler pass -> BURN480")

# 3 stall x3 -> BLOCKED[STALL] remembering the stage
write_q([row(id="t-stall", state="BURN480")])
for i in range(3):
    fresh_state(shot="t-stall", stage="BURN480", prompt_id="p", since=time.time() - 5000, attempts=i)
    scripted["poll"] = ("timeout", None)
    mv.tick()
r = read_q()[0]
expect(r["state"] == "BLOCKED" and r["block_reason"] == "STALL" and r["block_state"] == "BURN480",
       "3 stalls end in BLOCKED[STALL] with block_state=BURN480")

# 4 成镜体检失配 -> 换盐重烧（SOP v3 契约：满 MAX_TRIES 才 BLOCKED[SHOT-QC]，终态路径由 test_loop7 §7 覆盖）
for i in range(2):
    write_q([row(id="t-qc", state="SHOT_QC", qc_fails=i, burn_salt=i)]); fresh_state()
    mv.tick()
r = read_q()[0]
expect(r["state"] == "BURN768" and r["qc_fails"] == 2 and r["burn_salt"] == 2 and r["state"] != "FINAL_REVIEW",
       "2 SHOT_QC misses re-burn with a new salt (never a silent pass): state=%s qc_fails=%s salt=%s" % (
           r["state"], r.get("qc_fails"), r.get("burn_salt")))

# 5 the LoRA follows the char token
expect(mv.lora_wf("p", 1, "ljher")["90"]["inputs"]["lora_name"] == "ljher_v1.safetensors", "char=ljher loads ljher_v1")
expect(mv.lora_wf("p", 1, "jman")["90"]["inputs"]["lora_name"] == "jman_v4.safetensors", "char=jman loads jman_v4")
expect(mv.lora_wf("p", 1, None)["90"]["inputs"]["lora_name"] == "jman_v4.safetensors", "empty char falls back to jman_v4")

# 6 watchdog R4: director blocks stay; transient blocks get a capped plain retry
wd = load("wd_t", os.path.join(SRC, "loop_watchdog.py"))
wd.QUEUE, wd.LEDGER, wd._MV = mv.QUEUE, os.path.join(tmp, "selfheal.jsonl"), mv
write_q([{"id": "b-dir", "state": "BLOCKED", "block_reason": "KF_GATE", "kfA": "K", "tries": 3},
         {"id": "b-tr", "state": "BLOCKED", "block_state": "BURN480", "kfA": "K", "tries": 3}])
wd.r4_auto_unblock({})
d = {x["id"]: x for x in read_q()}
expect(d["b-dir"]["state"] == "BLOCKED", "a row with block_reason is never auto-unblocked")
expect(d["b-tr"]["state"] == "BURN480" and d["b-tr"]["tries"] == 0 and d["b-tr"]["unblocks"] == 1 and d["b-tr"]["kfA"] == "K",
       "a transient block resumes at its stage with no prompt rewrite (retry 1/2)")
d["b-tr"].update(state="BLOCKED", tries=3); write_q(list(d.values())); wd.r4_auto_unblock({})
d = {x["id"]: x for x in read_q()}
expect(d["b-tr"]["state"] == "BURN480" and d["b-tr"]["unblocks"] == 2, "second plain retry allowed")
d["b-tr"].update(state="BLOCKED", tries=3); write_q(list(d.values())); wd.r4_auto_unblock({})
d = {x["id"]: x for x in read_q()}
expect(d["b-tr"]["state"] == "BLOCKED" and d["b-tr"]["unblocks"] == 2, "cap: no third auto-unblock")
print("ALL PASS", tmp)

# -*- coding: utf-8 -*-
# Unit checks for patch 7 (review verdict cards, keyframes from locked plates, strict scene order) on temp paths.
import io, json, os, subprocess, sys, tempfile, time, types, urllib.parse
import importlib.util as il

SRC = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\tools\selfmedia"
PY = sys.executable
tmp = tempfile.mkdtemp(prefix="mvloop7-")
kf, clips, jay, canon, med = (os.path.join(tmp, d) for d in ("kf", "clips", "jay", "canon", "subsidiaries", "media"))
for d in (kf, clips, os.path.join(jay, "local-i2v"), canon):
    os.makedirs(d)
json.dump({"1": {"inputs": {}}, "2": {"inputs": {}}, "3": {"inputs": {}}, "4": {"inputs": {}}, "6": {"inputs": {}}, "10": {"inputs": {}}},
          io.open(os.path.join(jay, "local-i2v", "wf_h3_i2v_768p_int8.json"), "w", encoding="utf-8"))
os.makedirs(os.path.join(jay, "kf-workflows"))
import shutil
shutil.copy(os.path.join(r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv-album-001-jay", "kf-workflows", "wf_dreamshaper_xl_lightning_8steps.json"),
            os.path.join(jay, "kf-workflows", "wf_dreamshaper_xl_lightning_8steps.json"))

spec = il.spec_from_file_location("mvloop_t7", os.path.join(SRC, "mv_loop.py"))
mv = il.module_from_spec(spec)
spec.loader.exec_module(mv)
mr = mv.mv_review
assert "mv_review" in sys.modules and sys.modules["mv_review"] is mr
mv.KF, mv.CLIPS, mv.JAY, mv.CANON = kf, clips, jay, canon
mv.STATE, mv.QUEUE = os.path.join(tmp, "state.json"), os.path.join(tmp, "q.jsonl")
mv.CYCLE_LOG, mv.RETRO, mv.HEART, mv.LOCK = (os.path.join(tmp, n) for n in ("cycles.jsonl", "retro.md", "heart.json", "lock"))
mr.JAY, mr.MED, mr.KF, mr.CLIPS, mr.REVIEW, mr.QUEUE = jay, med, kf, clips, os.path.join(med, "review"), mv.QUEUE
mr.JAY = jay   # cards live under the temp jay
mr.line_thresholds = lambda film: (0.020, -0.005)
submits = []
mv.submit = lambda wf: submits.append(wf) or "fake-pid"
mv.upload_fit = lambda path, w=1344, h=768: "t-fake-init.png"   # 底图上传桩：收账同轮可能直接进关键帧
mv.poll = lambda pid, budget: ("timeout", None)
mv.save_image = lambda out, dest: 10
mv.qwen_wf = lambda prompt, seed, w=1344, h=768: {"p": prompt}   # the text route is stubbed; only the asset route is under test
mv.urllib = types.SimpleNamespace(parse=urllib.parse,
                                  request=types.SimpleNamespace(urlopen=lambda url, timeout=None: types.SimpleNamespace(read=lambda: b"x" * 70000)))
BIG = b"x" * 70000


def expect(cond, what):
    if not cond:
        raise SystemExit("FAIL: " + what)
    print("PASS:", what)


def write_q(rows):
    io.open(mv.QUEUE, "w", encoding="utf-8").write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def read_q():
    return [json.loads(x) for x in io.open(mv.QUEUE, encoding="utf-8") if x.strip()]


def reset_state():
    mv.save_state({"shot": None, "stage": None, "prompt_id": None, "since": 0, "attempts": 0, "cycle": 0, "prefetch": None})


def row(i, scene, state, **kw):
    r = {"id": "t-%s" % i, "film": "stone", "beat": i, "lyric": "l%s" % i, "engine": "qwen", "char": None, "dur": 3.81,
         "src_s": 3.81, "move": "push", "kfA": "a", "kfB": "b", "motion": "m%s" % i, "scene": scene,
         "asset_refs": ["loc-a"], "line": "ancient", "state": state, "tries": 0}
    r.update(kw)
    return r


# ---- world: one signed location with a plate and a locked look
from PIL import Image
os.makedirs(os.path.join(canon, "locations")); os.makedirs(os.path.join(canon, "plates"))
Image.new("RGB", (1344, 768), (60, 40, 30)).save(os.path.join(canon, "plates", "loc-a.png"))
io.open(os.path.join(canon, "locations", "loc-a.json"), "w", encoding="utf-8").write(json.dumps(
    {"id": "loc-a", "type": "location", "plate": "plates/loc-a.png", "look": "a narrow mud-brick chamber with one oil lamp at frame left.",
     "signed_by": "director"}))
io.open(os.path.join(canon, "registry.json"), "w", encoding="utf-8").write(json.dumps({"slots": {"locations": ["loc-a"]}}))

# 1 strict scene order
rows = [row(1, "sc01", "BURN768"), row(2, "sc01", "NEW"), row(3, "sc02", "BURN768"), row(4, "sc02", "NEW")]
expect(mv.pick_active(rows)["id"] == "t-2", "scene 1 still has keyframes to do -> its own KF row goes first (no 768 anywhere yet)")
expect(mv.pick_active([rows[0], rows[2], rows[3]])["id"] == "t-1", "scene 1 only has a 768 burn left -> that goes before scene 2")
clip = os.path.join(clips, "t-5_480.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x6a4a2a:s=832x480:r=24:d=1.2", "-vf", "noise=alls=12:allf=t", "-pix_fmt", "yuv420p", clip], check=True)
pend = row(5, "sc01", "TEST_QC", src_s=1.0)
write_q([pend, rows[3]]); reset_state(); mv.tick(); after = read_q()
expect(after[0]["state"] == "TEST_QC" and mv.pick_active(after)["id"] == "t-4", "scene 1 is only waiting for review (clip passes machine checks) -> scene 2 keyframes proceed")
rows[2]["state"] = "BLOCKED"; rows[2]["block_reason"] = "x"
expect(mv.pick_active([pend, rows[2]]) is None, "everything waiting or blocked -> nothing to do")

# 2 keyframe from the locked plate
mv.upload_fit = lambda path, w=1344, h=768: "srv-" + os.path.basename(path)
r = row(6, "sc01", "NEW", char="ljher")
wf = mv.kf_wf(r, "A")
expect(wf["90"]["inputs"]["lora_name"] == "ljher_v1.safetensors", "the character's own LoRA follows the row (X05 bug: a hardcoded male LoRA)")
expect(wf["10"]["class_type"] == "LoadImage" and wf["12"]["class_type"] == "VAEEncode" and wf["3"]["inputs"]["latent_image"] == ["12", 0], "the signed location plate is the init image")
expect(wf["3"]["inputs"]["denoise"] == 0.62, "default denoise 0.62 when the row does not say")
expect(wf["6"]["inputs"]["text"].startswith("a narrow mud-brick chamber with one oil lamp at frame left. a"), "the locked wording from the card leads the prompt")
expect(wf["3"]["inputs"]["seed"] == 70006 and mv.kf_wf(dict(r, kf_round=2), "A")["3"]["inputs"]["seed"] == 72006, "a new keyframe round means a new seed")
r2 = row(7, "sc01", "NEW", char="jman", denoise=0.75)
expect(mv.kf_wf(r2, "B")["3"]["inputs"]["denoise"] == 0.75, "per-row denoise is honoured")
expect(mv.kf_wf(row(8, "sc01", "NEW", asset_refs=[]), "A") == {"p": "a"}, "rows without asset_refs keep the old text route")

# 3 KF_A with nothing in flight is resubmitted (used to spin forever)
reset_state(); write_q([row(9, "sc01", "KF_A")]); del submits[:]   # world is signed, asset_refs valid
mv.tick()
expect(len(submits) == 1 and mv.load_state()["stage"] == "KF_A", "a row stuck at KF_A is resubmitted instead of deadlocking the queue")

# 4 BURN480 done -> TEST_QC; a missing clip is a machine failure; two retries then blocked
def burn_done(shot, suffix):
    st = mv.load_state()
    st.update(shot=shot, stage="BURN480" if suffix == "480" else "BURN768", prompt_id="pid-" + shot, since=time.time())
    mv.save_state(st)
    mv.poll = lambda pid, budget: ("done", {"status": {"status_str": "success"}, "outputs": {"15": {"gifs": [{"filename": "x_%s.mp4" % suffix}]}}})
    mv.tick()

reset_state(); write_q([row(10, "sc01", "BURN480")])
burn_done("t-10", "480")
q = read_q()[0]
expect(q["state"] == "TEST_QC" and q["test_round"] == 1, "a finished 480 test goes to the review gate, not straight to 768")
for want in ("BURN480", "BURN480"):
    write_q([dict(q, state="TEST_QC")]); reset_state(); mv.tick(); q = read_q()[0]
    expect(q["state"] == want, "no verdict + unusable clip -> automatic re-burn (%s)" % q["state"])
write_q([dict(q, state="TEST_QC")]); reset_state(); mv.tick(); q = read_q()[0]
expect(q["state"] == "BLOCKED" and q["block_reason"] == "TEST-QC", "machine failure three times -> BLOCKED for the director: " + q.get("block_detail", ""))

# 5 machine PASS + no verdict -> waits (and yields to other rows); PASS verdict -> 768
clip = os.path.join(clips, "t-11_480.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x6a4a2a:s=832x480:r=24:d=1.2", "-vf", "noise=alls=12:allf=t", "-pix_fmt", "yuv420p", clip], check=True)
q = row(11, "sc01", "TEST_QC", src_s=1.0)
write_q([q, row(12, "sc02", "NEW")]); reset_state(); del submits[:]
mv.tick()   # closing pass builds the review card; the waiting review yields, the engine may take scene 2's keyframe in the same tick
expect(read_q()[0]["state"] == "TEST_QC", "a pending review is never advanced by the engine itself")
if not submits:
    mv.tick()
expect(read_q()[0]["state"] == "TEST_QC" and len(submits) == 1 and submits[0]["6"]["inputs"]["text"].startswith("a narrow mud-brick chamber"), "a pending review stays put and the engine moves on to the next scene's keyframe")
c = mr.load_card("stone", "t-11")
expect(c["test"]["machine"]["ok"] and os.path.exists(os.path.join(mv.ROOT, c["test"]["strip"])), "the card holds machine PASS and a strip for eyes-on review")
c["test"]["verdict"] = {"decision": "PASS", "by": "director", "at": time.strftime("%F %T"), "fails": [], "note": "ok"}
mr.save_card(c)
write_q([read_q()[0], row(12, "sc02", "NEW")]); reset_state(); mv.tick(); q = read_q()[0]
expect(q["state"] == "BURN768" and q["motion_locked"] == "m11" and q["review_by"] == "director", "a PASS verdict unlocks the 768 burn and locks the prompt")

# 6 REVISE_MOTION / REVISE_KF
def verdict(cur, decision, **kw):
    c = mr.load_card("stone", "t-11"); c["test"]["verdict"] = dict({"decision": decision, "by": "director", "at": time.strftime("%F %T"), "fails": ["light"], "note": "n"}, **kw)
    mr.save_card(c)
    write_q([dict(cur, state="TEST_QC")]); reset_state(); mv.tick(); return read_q()[0]


x = verdict(read_q()[0], "REVISE_MOTION", motion="slower push, lamp breathes")
expect(x["state"] == "BURN480" and x["motion"] == "slower push, lamp breathes" and x["revisions"] == 1, "REVISE_MOTION -> back to the 480 test with the new prompt")
x = verdict(x, "REVISE_KF", kfA="new framing", denoise=0.7)
expect(x["state"] == "NEW" and x["kf_round"] == 1 and x["kfA"] == "new framing" and x["denoise"] == 0.7, "REVISE_KF -> back to the keyframe with the fix and a new round")
for _ in range(4):
    x = verdict(x, "REVISE_MOTION", motion="again")
expect(x["state"] == "BLOCKED" and x["block_reason"] == "TEST-QC", "three revisions without a pass -> BLOCKED (a design problem, not a prompt problem)")

# 7 768 done -> SHOT_QC (machine + tailframe) -> FINAL_REVIEW -> DONE only with a verdict
clip768 = os.path.join(clips, "t-13_768.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x6a4a2a:s=1344x768:r=24:d=1.2", "-vf", "noise=alls=12:allf=t", "-pix_fmt", "yuv420p", clip768], check=True)
q = row(13, "sc01", "SHOT_QC", src_s=1.0)
write_q([q]); reset_state(); mv.tick(); q = read_q()[0]
expect(q["state"] == "BURN768" and q["qc_fails"] == 1, "a 768 clip without the B keyframe on disk fails SHOT_QC and is re-burnt")
from PIL import Image as I2
I2.new("RGB", (1344, 768), (60, 40, 30)).save(os.path.join(kf, "t-13_B.png"))
_real_run = mv.subprocess.run
mv.subprocess.run = lambda *a, **k: types.SimpleNamespace(returncode=0, stdout="TAILFRAME hit 0.9", stderr="")   # tailframe stub
write_q([dict(q, state="SHOT_QC", qc_fails=0)]); reset_state(); mv.tick(); q = read_q()[0]
mv.subprocess.run = _real_run
expect(q["state"] == "FINAL_REVIEW", "machine PASS + tailframe hit -> waiting for the final-shot verdict")
c = mr.load_card("stone", "t-13"); c["final"]["verdict"] = {"decision": "PASS", "by": "director", "at": time.strftime("%F %T"), "fails": [], "note": "ok"}
mr.save_card(c)
write_q([q]); reset_state(); mv.tick(); q = read_q()[0]
expect(q["state"] == "DONE" and q["tier"] == "final" and mv.load_state()["cycle"] == 1, "DONE only after the final-shot verdict")
retro = io.open(mv.RETRO, encoding="utf-8").read()
expect("定稿提示词" in retro and "试烧审=director" in retro, "the per-cycle retrospective records rounds, who signed and the locked prompt")

# 8 unblock-asset after the world is signed
held = row(14, "sc01", "BLOCKED", block_state="NEW", block_reason="ASSET-LOCK", block_detail="x")
bad = row(15, "sc01", "BLOCKED", block_state="KF_B", block_reason="ASSET-LOCK", block_detail="x", asset_refs=["loc-ghost"])
write_q([held, bad]); reset_state()
rc = mv.release_asset_blocks()
q = read_q()
expect(rc == 0 and q[0]["state"] == "NEW" and "block_reason" not in q[0] and q[1]["state"] == "BLOCKED" and "loc-ghost" in q[1]["block_detail"],
       "unblock-asset releases rows whose assets are signed, keeps rows naming unsigned assets")

# 9 keyframe gate: colour-temperature line only when the film's calibration declares it
kg = il.spec_from_file_location("kf_gate_t7", os.path.join(SRC, "kf_gate.py")); k = il.module_from_spec(kg); kg.loader.exec_module(k)
warm = os.path.join(tmp, "warm.png"); cool = os.path.join(tmp, "cool.png")
I2.new("RGB", (1344, 768), (150, 100, 60)).save(warm); I2.new("RGB", (1344, 768), (70, 100, 150)).save(cool)
plain = dict(k.load_cal("no-such-film")); declared = dict(plain, line_ancient_min=0.05, line_modern_max=-0.02)
expect("色温" not in k.check(cool, 1344, 768, "place", "ancient", plain)["fails"], "no line rule declared -> a cold frame is not failed for being cold (风之回旋 cold dawn case)")
expect("色温" in k.check(cool, 1344, 768, "place", "ancient", declared)["fails"], "declared: an ancient-line frame must be warm")
expect("色温" in k.check(warm, 1344, 768, "place", "modern", declared)["fails"], "declared: a modern-line frame must be cool")
expect("色温" not in k.check(warm, 1344, 768, "place", "ancient", declared)["fails"], "declared: a warm ancient-line frame passes the line")
print("ALL PATCH7 CHECKS PASS", tmp)

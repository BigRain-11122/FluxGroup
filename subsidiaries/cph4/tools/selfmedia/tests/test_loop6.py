# -*- coding: utf-8 -*-
# Unit checks for patch 6 (asset-first gate) on temp paths: no real queue / state / ComfyUI writes.
import io, json, os, sys, tempfile, time, types, urllib.parse
import importlib.util as il

SRC = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\tools\selfmedia"
REAL_JAY = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv-album-001-jay"

tmp = tempfile.mkdtemp(prefix="mvloop6-")
kf, clips, jay, canon = (os.path.join(tmp, d) for d in ("kf", "clips", "jay", "canon"))
for d in (kf, clips, os.path.join(jay, "local-i2v"), canon):
    os.makedirs(d)
json.dump({"1": {"inputs": {}}, "2": {"inputs": {}}, "3": {"inputs": {}}, "4": {"inputs": {}}, "6": {"inputs": {}}, "10": {"inputs": {}}},
          io.open(os.path.join(jay, "local-i2v", "wf_h3_i2v_768p_int8.json"), "w", encoding="utf-8"))
os.makedirs(os.path.join(jay, "kf-workflows"))   # patch 7: rows with asset_refs build keyframes from the SDXL workflow
import shutil
shutil.copy(os.path.join(REAL_JAY, "kf-workflows", "wf_dreamshaper_xl_lightning_8steps.json"),
            os.path.join(jay, "kf-workflows", "wf_dreamshaper_xl_lightning_8steps.json"))

spec = il.spec_from_file_location("mvloop_t6", os.path.join(SRC, "mv_loop.py"))
mv = il.module_from_spec(spec)
spec.loader.exec_module(mv)
mv.KF, mv.CLIPS, mv.JAY, mv.CANON = kf, clips, jay, canon
mv.STATE, mv.QUEUE = os.path.join(tmp, "state.json"), os.path.join(tmp, "q.jsonl")
mv.CYCLE_LOG, mv.RETRO, mv.HEART, mv.LOCK = (os.path.join(tmp, n) for n in ("cycles.jsonl", "retro.md", "heart.json", "lock"))
submits = []
mv.submit = lambda wf: submits.append(wf) or "fake-pid"
mv.poll = lambda pid, budget: ("timeout", None)
mv.save_image = lambda out, dest: 10
mv.qwen_wf = lambda prompt, seed, w=1344, h=768: {"p": prompt}
mv.urllib = types.SimpleNamespace(parse=urllib.parse)


def expect(cond, what):
    if not cond:
        raise SystemExit("FAIL: " + what)
    print("PASS:", what)


def write_q(rows):
    io.open(mv.QUEUE, "w", encoding="utf-8").write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def read_q():
    return [json.loads(x) for x in io.open(mv.QUEUE, encoding="utf-8") if x.strip()]


def card(kind, aid, signed):
    d = os.path.join(canon, kind)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, aid + ".json")
    if signed is None:
        if os.path.exists(p):
            os.remove(p)
        return
    io.open(p, "w", encoding="utf-8").write(json.dumps({"id": aid, "signed_by": "director" if signed else None}))


slots = {"characters": ["c1"], "locations": ["l1", "l2"], "props": ["p1"], "scenes": ["s1"]}
io.open(os.path.join(canon, "registry.json"), "w", encoding="utf-8").write(json.dumps({"slots": slots}))
row = {"id": "t-1", "film": "stone", "beat": 1, "lyric": "x", "engine": "qwen", "char": None, "dur": 3.81, "move": "push",
       "kfA": "a", "kfB": "b", "motion": "m", "state": "NEW", "tries": 0}

# 1 nothing signed -> blocked before any submit
write_q([dict(row)])
mv.save_state({"shot": None, "stage": None, "prompt_id": None, "since": 0, "attempts": 0, "cycle": 0, "prefetch": None})
del submits[:]
mv.tick()
r = read_q()[0]
expect(r["state"] == "BLOCKED" and r["block_reason"] == "ASSET-LOCK" and not submits and "not signed" in r["block_detail"],
       "unsigned world -> BLOCKED[ASSET-LOCK], nothing submitted: " + r["block_detail"])

# 2 all signed but the row names no assets -> still blocked
for kind, ids in slots.items():
    for aid in ids:
        card(kind, aid, True)
ok, why = mv.asset_gate(row)
expect(not ok and "no asset_refs" in why, "a row without asset_refs cannot start a keyframe")

# 3 the row names an asset that is not signed -> blocked; signed refs -> open
row["asset_refs"] = ["c1", "l1", "ghost"]
ok, why = mv.asset_gate(row)
expect(not ok and "ghost" in why, "an asset_ref outside the signed canon is refused")
card("locations", "l2", False)
row["asset_refs"] = ["c1", "l1"]
ok, why = mv.asset_gate(row)
expect(not ok and "l2" in why, "one unsigned slot keeps the whole film closed")
card("locations", "l2", True)
ok, why = mv.asset_gate(row)
expect(ok, "every slot signed + refs valid -> the film is open")

# 4 open film -> the keyframe is submitted
write_q([dict(row)])
mv.save_state({"shot": None, "stage": None, "prompt_id": None, "since": 0, "attempts": 0, "cycle": 0, "prefetch": None})
del submits[:]
mv.tick()
expect(len(submits) == 1 and read_q()[0]["state"] == "NEW", "open film -> KF_A submitted")

# 5 an asset build in progress closes the gate again
io.open(os.path.join(jay, "ASSET-LOCK"), "w", encoding="utf-8").write("build")
ok, why = mv.asset_gate(row)
expect(not ok and "build in progress" in why, "ASSET-LOCK file closes the gate")
os.remove(os.path.join(jay, "ASSET-LOCK"))

# 6 the idle PRODUCER-VIOLATION ledger line is rate limited
json.dump({"films": []}, io.open(os.path.join(jay, "SHOTLIST-INDEX.json"), "w", encoding="utf-8"))
mv.SHOTLIST_INDEX = os.path.join(jay, "SHOTLIST-INDEX.json")
write_q([dict(row, state="DONE")])
mv.refill(); mv.refill(); mv.refill()
pv = [l for l in io.open(mv.CYCLE_LOG, encoding="utf-8").read().splitlines() if "PRODUCER-VIOLATION" in l]
expect(len(pv) == 1, "three idle refills write one PRODUCER-VIOLATION line (was three)")
print("ALL PATCH6 CHECKS PASS", tmp)

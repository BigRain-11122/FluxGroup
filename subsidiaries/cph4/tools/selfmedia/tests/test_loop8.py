# -*- coding: utf-8 -*-
# Unit checks for patch 8: init plate selection (character plates only when named) and refill carrying denoise_b/size.
import io, json, os, shutil, subprocess, sys, tempfile
import importlib.util as il

SRC = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\tools\selfmedia"
tmp = tempfile.mkdtemp(prefix="mvloop8-")
kf, clips, jay, canon, med = (os.path.join(tmp, d) for d in ("kf", "clips", "jay", "canon", "subsidiaries", "media"))
for d in (kf, clips, os.path.join(jay, "local-i2v"), canon):
    os.makedirs(d)
json.dump({"1": {"inputs": {}}, "2": {"inputs": {}}, "3": {"inputs": {}}, "4": {"inputs": {}}, "6": {"inputs": {}}, "10": {"inputs": {}}},
          io.open(os.path.join(jay, "local-i2v", "wf_h3_i2v_768p_int8.json"), "w", encoding="utf-8"))
os.makedirs(os.path.join(jay, "kf-workflows"))

spec = il.spec_from_file_location("mvloop_t8", os.path.join(SRC, "mv_loop.py"))
mv = il.module_from_spec(spec)
spec.loader.exec_module(mv)
mr = mv.mv_review
mv.KF, mv.CLIPS, mv.JAY, mv.CANON = kf, clips, jay, canon
mv.STATE, mv.QUEUE = os.path.join(tmp, "state.json"), os.path.join(tmp, "q.jsonl")
mv.CYCLE_LOG, mv.RETRO, mv.HEART, mv.LOCK = (os.path.join(tmp, n) for n in ("cycles.jsonl", "retro.md", "heart.json", "lock"))
mr.JAY, mr.MED, mr.KF, mr.CLIPS, mr.REVIEW, mr.QUEUE = jay, med, kf, clips, os.path.join(med, "review"), mv.QUEUE
mv.SHOTLIST_INDEX = os.path.join(jay, "SHOTLIST-INDEX.json")
mv.SHOTLIST = os.path.join(jay, "SHOTLIST-v3.json")

for k in ("characters", "locations", "props", "scenes"):
    os.makedirs(os.path.join(canon, k))
os.makedirs(os.path.join(canon, "plates"))
def plate(name):
    p = os.path.join(canon, "plates", name); io.open(p, "wb").write(b"png"); return "plates/" + name
def card(kind, aid, plate_rel):
    io.open(os.path.join(canon, kind, aid + ".json"), "w", encoding="utf-8").write(
        json.dumps({"id": aid, "type": kind[:-1], "look": "L " + aid, "wardrobe": {}, "plate": plate_rel} if plate_rel else
                   {"id": aid, "type": kind[:-1], "look": "L " + aid, "wardrobe": {}}))
CHAR, LOC, LOC2, PROP, PROPNP = plate("char.jpg"), plate("loc.jpg"), plate("loc2.jpg"), plate("prop.jpg"), None
card("characters", "char-him", CHAR)
card("locations", "loc-a", LOC)
card("locations", "loc-b", LOC2)
card("locations", "loc-noplate", None)
card("props", "prop-x", PROP)
card("props", "prop-noplate", PROPNP)

ok = 0
def expect(cond, what):
    global ok
    if not cond:
        raise SystemExit("FAIL: " + what)
    ok += 1; print("PASS:", what)
def P(x):
    return os.path.join(canon, x) if x else None

# --- init_plate
expect(mv.init_plate({"asset_refs": ["char-him", "loc-a"]}) == P(LOC), "no init named -> location plate, never the character plate")
expect(mv.init_plate({"init": "auto", "asset_refs": ["char-him", "loc-a"]}) == P(LOC), "init='auto' is not an asset id -> location plate (was: no plate at all)")
expect(mv.init_plate({"init": "char-him", "asset_refs": ["char-him", "loc-a"]}) == P(CHAR), "a row that names the character plate gets it (face close-up)")
expect(mv.init_plate({"init": "char-zzz", "asset_refs": ["char-him", "loc-a"]}) == P(LOC), "a named init with no card/plate falls back to the location plate")
expect(mv.init_plate({"asset_refs": ["char-him", "prop-noplate"]}) is None, "no location and nothing named -> text only")
expect(mv.init_plate({"init": "prop-x", "asset_refs": ["prop-x", "loc-a"]}) == P(PROP), "a named prop plate is used (chisel-on-stone close-up)")
expect(mv.init_plate({"asset_refs": ["loc-noplate", "loc-b"]}) == P(LOC2), "first location without a plate -> the next location's plate")
expect(mv.init_plate({"asset_refs": ["loc-missing", "char-him"]}) is None, "a location id without a card -> text only (no character plate by accident)")

# --- refill carries denoise_b / size
io.open(mv.SHOTLIST_INDEX, "w", encoding="utf-8").write(json.dumps({"films": [{"id": "stone", "name": "t", "shotlist": "SHOTLIST-v3.json", "status": "active"}]}))
row = {"id": "S013", "beat": 100130, "lyric": "x", "engine": "qwen", "char": None, "dur": 1.2, "move": "static", "kfA": "a", "kfB": "b",
       "motion": "m", "scene": "sc01", "asset_refs": ["prop-x", "sc01"], "gate_type": "macro", "init": None, "denoise": 0.5,
       "denoise_b": 0.62, "line": "", "src_s": 3.75, "edl": "", "size": "full"}
io.open(mv.SHOTLIST, "w", encoding="utf-8").write(json.dumps({"shots": [row, dict(row, id="S014", denoise_b=None)]}))
io.open(mv.QUEUE, "w", encoding="utf-8").write("")
n = mv.refill()
q = mv.load_queue()
r13 = next(r for r in q if r["id"] == "stone-S013"); r14 = next(r for r in q if r["id"] == "stone-S014")
expect(n == 2 and r13.get("denoise_b") == 0.62, "refill carries denoise_b into the queue row (was dropped: tail frame always 0.30)")
expect(r13.get("size") == "full", "refill carries the framing field (full/punch)")
expect(r14.get("denoise_b") is None, "a row without denoise_b stays empty -> engine default 0.30")
mv.shot_wf = None  # not exercised here (needs ComfyUI upload); shot_wf reads row['denoise_b'] itself, covered by test_loop7 per-row checks

# --- glyph stamping: the real tool runs on a temp image; ink lands inside the quad, pixels outside stay identical
import numpy as np
from PIL import Image
lay = os.path.join(tmp, "wall-v1.png")
r0 = subprocess.run([sys.executable, "-X", "utf8", os.path.join(SRC, "glyph_layer.py"), "signs", "--out", lay, "--size", "400x300",
                     "--rows", "4", "--cols", "6", "--cell", "66x75", "--divider", "2"], capture_output=True, text=True, encoding="utf-8")
assert r0.returncode == 0, r0.stderr[-300:]
grey = os.path.join(tmp, "grey.png")
Image.fromarray(np.full((768, 1344, 3), 120, dtype=np.uint8)).save(grey)
before = np.asarray(Image.open(grey).convert("RGB"), dtype=np.int16)
grow = {"id": "t-glyph", "glyph": {"layer": lay, "quad": [500, 200, 490, 600, 900, 600, 910, 190], "depth": 0.5, "rim": 0.3, "light": "ll"}}
expect(mv.stamp_glyph(grow, grey) is True, "a row with a glyph config gets the real glyph layer stamped onto its keyframe")
after = np.asarray(Image.open(grey).convert("RGB"), dtype=np.int16)
delta = np.abs(after - before).max(axis=2)
inside = delta[210:590, 505:895]; outside = np.concatenate([delta[:150].ravel(), delta[650:].ravel(), delta[:, :450].ravel(), delta[:, 950:].ravel()])
expect(inside.min() < 60 and (inside > 20).mean() > 0.15, "glyph ink is visible inside the quad (dark grooves on a mid-grey base)")
expect(outside.max() == 0, "pixels outside the glyph quad are untouched")
g2 = dict(grow); g2["glyph"] = dict(grow["glyph"], layer=os.path.join(tmp, "missing.png"))
expect(mv.stamp_glyph(g2, grey) is False, "a missing layer file is reported, not stamped")
expect(mv.stamp_glyph({"id": "t-plain"}, grey) is False and np.array_equal(np.asarray(Image.open(grey).convert("RGB"), dtype=np.int16), after),
       "a row without a glyph config never touches the keyframe")
print("ALL PATCH8 CHECKS PASS (%d) %s" % (ok, tmp))
shutil.rmtree(tmp, ignore_errors=True)

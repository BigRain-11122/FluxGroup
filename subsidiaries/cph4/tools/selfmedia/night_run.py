# -*- coding: utf-8 -*-
"""night_run.py — night pipeline, correct order:

  wait_lora -> eval -> kf5 -> burn5 -> plan7 -> build7 -> gate
        -> panel（专家群审，出 PANEL-REVIEW，verdict 非 PASS 则自动返修一轮再审）
        -> lock（定版锁 = film sha256 + DIRECTOR-REVIEW PASS）
        -> upscale4k -> to60fps -> receipt

Hard rule: upscale/to60fps refuse to run unless the lock exists AND matches the film's sha256.
"""
import hashlib, io, json, os, subprocess, sys, time, urllib.request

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
BURN = os.path.join(MED, "v3-burn", "clips")
REL = os.path.join(MED, "release")
FILM = os.path.join(REL, "AXYQ-FINAL-v6-768p.mp4")
MARK = r"K:\Fluxgroup\.codely-cli\night-marks"
LOG = r"K:\Fluxgroup\.codely-cli\night-run.log"
LOCK = os.path.join(JAY, "FINAL-LOCK.json")
PY = sys.executable
COMFY = "http://127.0.0.1:8188"
os.makedirs(MARK, exist_ok=True)


def log(m):
    line = time.strftime("[%m-%d %H:%M:%S] ") + m
    print(line, flush=True)
    with io.open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def done(s):
    return os.path.exists(os.path.join(MARK, s + ".ok"))


def mark(s):
    io.open(os.path.join(MARK, s + ".ok"), "w", encoding="utf-8").write(time.strftime("%F %T"))


def unmark(s):
    try:
        os.remove(os.path.join(MARK, s + ".ok"))
    except Exception:
        pass


def run(cmd, cwd=ROOT, timeout=7200, strict=True):
    """strict=True -> raise on non-zero rc (a stage must never be marked OK on a failed command)."""
    log("RUN " + " ".join(str(c) for c in cmd[:7]))
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=timeout)
    tail = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-3:]
    log("  rc=%d | %s" % (r.returncode, " / ".join(t[-150:] for t in tail)))
    if strict and r.returncode != 0:
        raise RuntimeError("stage command failed rc=%d: %s" % (r.returncode, " ".join(str(c) for c in cmd[:3])))
    return r


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def comfy_up():
    try:
        urllib.request.urlopen(COMFY + "/system_stats", timeout=6)
        return True
    except Exception:
        return False


def ensure_comfy():
    if comfy_up():
        return True
    log("comfy down -> start keepalive")
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "Enable-ScheduledTask -TaskName MiniGameComfyKeepAlive;"
                    "Start-ScheduledTask -TaskName MiniGameComfyKeepAlive"], capture_output=True)
    for _ in range(12):
        time.sleep(10)
        if comfy_up():
            log("comfy up")
            return True
    return False


# ---------- stages ----------
def stage_wait_lora():
    need = [r"D:\ComfyUI\ComfyUI\models\loras\jman_v4.safetensors",
            r"D:\ComfyUI\ComfyUI\models\loras\ljher_v1.safetensors"]
    while True:
        if all(os.path.exists(p) and os.path.getsize(p) > 20 * 1024 * 1024 for p in need):
            log("both LoRAs ready")
            return
        time.sleep(120)


def stage_eval():
    pairs = [("jman_v4.safetensors", "A1_C01v2_carver_face.png", "him"),
             ("ljher_v1.safetensors", "A5_SIL2v2_tablet_hand.png", "her")]
    for lora, kf, char in pairs:
        p = os.path.join(MED, "v3-burn", "kf", kf)
        if not os.path.exists(p):
            log("eval skip %s (no ref)" % char)
            continue
        run([PY, "-u", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "mv_lora_eval.py"), "--lora", lora, "--ref", p,
             "--char", char, "--out", os.path.join(MED, "finishing", "eval-%s.png" % char)], timeout=3600)


def stage_kf5():
    ensure_comfy()
    run([PY, "-u", r"K:\Fluxgroup\.codely-cli\kf_client_v3.py",
         "--jobs", os.path.join(JAY, "v3-burn", "kf-jobs-wave5-qwen.json")], timeout=3600)
    run([PY, "-u", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "kf_sdxl_lora.py"),
         "--jobs", os.path.join(JAY, "v3-burn", "kf-jobs-wave5-lora.json")], timeout=3600)
    jobs = json.load(io.open(os.path.join(JAY, "v3-burn", "i2v-manifest-wave5.json"), encoding="utf-8"))
    need = [u["frame"] for u in jobs["units"]]
    missing = [p for p in need if not (os.path.exists(p) and os.path.getsize(p) > 20000)]
    if missing:
        raise RuntimeError("wave5 KF missing %d: %s" % (len(missing), [os.path.basename(m) for m in missing][:4]))
    log("wave5 KFs verified: %d" % len(need))


def stage_burn5():
    ensure_comfy()
    run([PY, "-u", os.path.join(JAY, "local-i2v", "h3_i2v_album.py"), "--repo", ROOT, "--lane", "bmc",
         "--manifest", "subsidiaries/cph4/fleet/mv-album-001-original/v3-burn/i2v-manifest-wave5.json",
         "--wf", "wf_h3_i2v_768p_int8.json", "--width", "1344", "--height", "768", "--out", BURN], timeout=14400)
    man = json.load(io.open(os.path.join(JAY, "v3-burn", "i2v-manifest-wave5.json"), encoding="utf-8"))
    got = [u["id"] for u in man["units"] if os.path.exists(os.path.join(BURN, u["id"] + ".mp4"))
           and os.path.getsize(os.path.join(BURN, u["id"] + ".mp4")) > 300000]
    if len(got) < len(man["units"]):
        raise RuntimeError("wave5 burn incomplete: %d/%d" % (len(got), len(man["units"])))
    log("wave5 burns verified: %d/%d" % (len(got), len(man["units"])))


def stage_plan7():
    run([PY, "-u", r"K:\Fluxgroup\.codely-cli\make_plan_v6.py"], timeout=900)


def stage_build7():
    run([PY, "-u", os.path.join(JAY, "build_stone_final_v6.py")], timeout=7200)


def stage_gate():
    run([PY, "-u", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "delivery_gate.py"), "--film", FILM,
         "--plan", os.path.join(JAY, ".assembly-plan-v6.json"),
         "--seg", os.path.join(MED, "final-v6", "seg768"),
         "--json", os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "out", "mv", "gate-night.json")], timeout=3600)


def stage_panel():
    """专家群审：机械量测 + 十席判据，出 PANEL-REVIEW；非 PASS 自动返修一轮。"""
    r = run([PY, "-u", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "panel_review.py"),
             "--film", FILM, "--plan", os.path.join(JAY, ".assembly-plan-v6.json"),
             "--seg", os.path.join(MED, "final-v6", "seg768"),
             "--out", os.path.join(JAY, "PANEL-REVIEW-v7.md")], timeout=5400)
    verdict = ""
    p = os.path.join(JAY, "PANEL-REVIEW-v7.md")
    if os.path.exists(p):
        txt = io.open(p, encoding="utf-8").read()
        verdict = "PASS" if "VERDICT: PASS" in txt else ("REVISE" if "VERDICT: REVISE" in txt else "")
    log("panel verdict: %s" % (verdict or "unknown"))
    if verdict != "PASS":
        log("panel != PASS -> one repair round (drop worst shots, rebuild)")
        run([PY, "-u", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "repair_plan_v7.py")], timeout=1800)
        unmark("build7"); unmark("gate")
        stage_build7(); mark("build7")
        stage_gate(); mark("gate")
        run([PY, "-u", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "panel_review.py"),
             "--film", FILM, "--plan", os.path.join(JAY, ".assembly-plan-v7.json"),
             "--seg", os.path.join(MED, "final-v6", "seg768"),
             "--out", os.path.join(JAY, "PANEL-REVIEW-v7.md")], timeout=5400)


def stage_lock():
    p = os.path.join(JAY, "PANEL-REVIEW-v7.md")
    txt = io.open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    if "VERDICT: PASS" not in txt:
        raise RuntimeError("no panel PASS -> refuse to lock")
    lock = {"film": FILM, "sha256": sha(FILM), "locked_at": time.strftime("%F %T"),
            "panel": "PANEL-REVIEW-v7.md", "spec": "1344x768/24fps source of the 4K60 master"}
    io.open(LOCK, "w", encoding="utf-8").write(json.dumps(lock, ensure_ascii=False, indent=1))
    log("locked %s" % lock["sha256"][:12])


def _need_lock():
    if not os.path.exists(LOCK):
        raise RuntimeError("no FINAL-LOCK.json -> upscale refused (not a final cut)")
    lock = json.load(io.open(LOCK, encoding="utf-8"))
    if lock["sha256"] != sha(FILM):
        raise RuntimeError("film changed after lock -> upscale refused")
    return lock


def stage_upscale():
    _need_lock()
    ensure_comfy()
    run([PY, "-u", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "upscale4k.py"), "--film", FILM,
         "--out", os.path.join(REL, "AXYQ-FINAL-v7-2160p.mp4")], timeout=28800)


def stage_fps60():
    _need_lock()
    run([PY, "-u", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "to60fps.py"),
         "--video", os.path.join(REL, "AXYQ-FINAL-v7-2160p.mp4"),
         "--out", os.path.join(REL, "AXYQ-FINAL-v7-2160p60.mp4")], timeout=28800)


STAGES = [("wait_lora", stage_wait_lora), ("eval", stage_eval), ("kf5", stage_kf5),
          ("burn5", stage_burn5), ("plan7", stage_plan7), ("build7", stage_build7),
          ("gate", stage_gate), ("panel", stage_panel), ("lock", stage_lock),
          ("upscale", stage_upscale), ("fps60", stage_fps60)]


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else ""
    log("=== night pipeline start (only=%s) ===" % (only or "all"))
    for name, fn in STAGES:
        if only and only not in (name, "all"):
            continue
        if done(name):
            log("skip %s" % name)
            continue
        log("stage %s begin" % name)
        try:
            fn()
            mark(name)
            log("stage %s OK" % name)
        except Exception as e:
            log("stage %s FAIL: %r" % (name, e))
            break
    log("=== night pipeline end ===")


if __name__ == "__main__":
    main()

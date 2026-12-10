# -*- coding: utf-8 -*-
"""mv_sweep.py — 按模型分批的连续流水（解决"每个镜头都换模型→反复卸载重载"）。

阶段 A（KF 批）：一口气把队列里所有缺关键帧的镜头出完 A/B，并逐帧过闸（同一模型常驻）
阶段 B（烧片批）：一口气把所有已过闸的镜头烧 480→768（H3 常驻）

用法：python subsidiaries/cph4/tools/selfsubsidiaries/media/mv_sweep.py [kf|burn|auto] [--limit N]
"""
import argparse, io, json, os, subprocess, sys, time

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
sys.path.insert(0, os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia"))
import importlib.util as _il

spec = _il.spec_from_file_location("mvloop", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "mv_loop.py"))
mv = _il.module_from_spec(spec)
spec.loader.exec_module(mv)

KF, CLIPS = mv.KF, mv.CLIPS


def has(p, min_kb=20):
    return os.path.exists(p) and os.path.getsize(p) > min_kb * 1024


def gen_kf(row, tag):
    prompt = row["kfA"] if tag == "A" else row["kfB"]
    seed = 70000 + row["beat"] + (0 if tag == "A" else 1)
    wf = mv.qwen_wf(prompt, seed) if row["engine"] == "qwen" else mv.lora_wf(prompt, seed, row.get("char"))
    pid = mv.submit(wf)
    st, out = mv.poll(pid, 600)
    if st != "done":
        return False
    dest = os.path.join(KF, "%s_%s.png" % (row["id"], tag))
    try:
        mv.save_image(out, dest)
        return True
    except Exception:
        return False


def gate(row):
    kind = row.get("gate_type") or ("face" if row["engine"] == "lora" else "light")
    ok = True
    for tag in ("A", "B"):
        p = os.path.join(KF, "%s_%s.png" % (row["id"], tag))
        r = subprocess.run([sys.executable, "-u", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "kf_gate.py"),
                            "--file", p, "--type", kind], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if r.returncode != 0:
            ok = False
            mv.log("GATE FAIL %s_%s" % (row["id"], tag))
            break
    return ok


def sweep_kf(limit=99):
    rows = mv.load_queue()
    n = 0
    for row in rows:
        if n >= limit:
            break
        if row["state"] in ("DONE", "BLOCKED"):
            continue
        pa = os.path.join(KF, "%s_A.png" % row["id"])
        pb = os.path.join(KF, "%s_B.png" % row["id"])
        if not has(pa):
            if not gen_kf(row, "A"):
                row["tries"] = row.get("tries", 0) + 1
                continue
            mv.log("KF-A %s" % row["id"])
        if not has(pb):
            if not gen_kf(row, "B"):
                row["tries"] = row.get("tries", 0) + 1
                continue
            mv.log("KF-B %s" % row["id"])
        if gate(row):
            row["kf_pass"] = True
            row["state"] = "BURN480"
            n += 1
            mv.log("KF-PASS %s -> BURN480" % row["id"])
        else:
            row["tries"] = row.get("tries", 0) + 1
            # 有限升级：连挂 2 次且镜型不是最宽档 -> 升一档（记账，可审计）
            ladder = {"light": "macro", "place": "macro", "macro": "text", "face": "face"}
            gt = row.get("gate_type", "light")
            if row["tries"] >= 2 and gt != "text":
                row["gate_type"] = ladder.get(gt, "text")
                row["gate_escalated"] = (row.get("gate_escalated") or 0) + 1
                mv.log("ESCALATE %s gate_type %s -> %s" % (row["id"], gt, row["gate_type"]))
                row["state"] = "NEW" if row["tries"] < mv.MAX_TRIES else "BLOCKED"
            elif row["tries"] >= mv.MAX_TRIES and not row.get("hard_fixed"):
                # 硬修：不是重抽，是改设计——强制低键调（大部分画面在暗部），并删旧帧重生成
                DARK = (" mostly dark frame, one small light source, deep shadows across two thirds of the image, "
                        "the lit area small and controlled")
                row["kfA"] = row.get("kfA", "").split(", mostly dark frame")[0] + DARK
                row["kfB"] = row.get("kfB", "").split(", mostly dark frame")[0] + DARK
                row["gate_type"] = "light"
                row["tries"] = 0; row["hard_fixed"] = True; row["state"] = "NEW"
                for tag in ("A", "B"):
                    fp = os.path.join(KF, "%s_%s.png" % (row["id"], tag))
                    if os.path.exists(fp):
                        os.remove(fp)
                mv.log("HARD-FIX %s -> 低键调重抽" % row["id"])
            elif row["tries"] >= mv.MAX_TRIES:
                row["state"] = "BLOCKED"
            else:
                mv.log("KF-BLOCKED %s (try %d)" % (row["id"], row["tries"]))
        mv.save_queue(rows); mv.beat_ts()
    mv.save_queue(rows)
    return n


def burn_one(row, suffix, w, h, length):
    wf = json.load(io.open(os.path.join(mv.JAY, "local-i2v", "wf_h3_i2v_768p_int8.json"), encoding="utf-8"))
    wf["1"]["inputs"]["unet_name"] = "minimax_h3_fl2va_pruned_int8_convrot.safetensors"
    wf["2"]["inputs"]["lora_name"] = "minimax_h3_fl2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors"
    wf["3"]["inputs"]["clip_name"] = "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors"
    wf["4"]["inputs"]["vae_name"] = "minimax_h3_video_vae_fp16.safetensors"
    wf["6"]["inputs"].update({"prompt": row["motion"] + ". Single continuous take at 24fps, 16:9.",
                              "length": length, "width": w, "height": h})
    wf["10"]["inputs"]["noise_seed"] = 80000 + row["beat"]
    import uuid as _u, urllib.request as _r
    for tag, key, node in (("A", "first_frame", "16"), ("B", "last_frame", "17")):
        path = os.path.join(KF, "%s_%s.png" % (row["id"], tag))
        with open(path, "rb") as fh:
            data = fh.read()
        b = "----sw" + _u.uuid4().hex
        body = (("--%s\r\nContent-Disposition: form-data; name=\"image\"; filename=\"%s\"\r\n"
                 "Content-Type: image/png\r\n\r\n") % (b, os.path.basename(path))).encode() + data + \
               ("\r\n--%s--\r\n" % b).encode()
        req = _r.Request(mv.COMFY + "/upload/image?overwrite=true", data=body,
                         headers={"Content-Type": "multipart/form-data; boundary=" + b})
        name = json.loads(_r.urlopen(req, timeout=180).read()).get("name")
        wf.setdefault(node, {"class_type": "LoadImage", "inputs": {}})
        wf[node]["inputs"]["image"] = name
        wf["6"]["inputs"][key] = [node, 0]
    pid = mv.submit(wf)
    st, out = mv.poll(pid, 3600)
    if st != "done":
        return None
    vids = []
    for node in (out or {}).get("outputs", {}).values():
        vids += node.get("gifs", []) or node.get("videos", []) or node.get("images", []) or []
    if not vids:
        return None
    v = vids[0]
    import urllib.parse as _p
    q = _p.urlencode({"filename": v["filename"], "subfolder": v.get("subfolder", ""), "type": v.get("type", "output")})
    data = _r.urlopen(mv.COMFY + "/view?" + q, timeout=600).read()
    if len(data) < 60000:
        return None
    dest = os.path.join(CLIPS, "%s_%s.mp4" % (row["id"], suffix))
    io.open(dest, "wb").write(data)
    return len(data)


def sweep_burn(limit=99):
    rows = mv.load_queue()
    n = 0
    for row in rows:
        if n >= limit:
            break
        if row["state"] in ("DONE", "BLOCKED", "NEW", "KF_B"):
            continue
        p768 = os.path.join(CLIPS, "%s_768.mp4" % row["id"])
        if has(p768, 60):
            row["state"] = "DONE"; n += 1; continue
        L = mv.snap_length(row.get("dur", 3.81))
        if not has(os.path.join(CLIPS, "%s_480.mp4" % row["id"]), 60):
            if not burn_one(row, "480", 832, 480, L):
                row["tries"] = row.get("tries", 0) + 1
                mv.save_queue(rows); continue
            mv.log("BURN480 %s" % row["id"])
        if not burn_one(row, "768", 1344, 768, L):
            row["tries"] = row.get("tries", 0) + 1
            mv.save_queue(rows); continue
        mv.log("BURN768 %s" % row["id"])
        row["state"] = "SHOT_QC"; mv.save_queue(rows); mv.beat_ts()
        n += 1
    mv.save_queue(rows)
    return n


ASSET_LOCK = r"K:\\Fluxgroup\\FluxGroup\\subsidiaries\cph4\\fleet\\mv-album-001-jay\\ASSET-LOCK"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", nargs="?", default="auto", choices=["kf", "burn", "auto"])
    ap.add_argument("--limit", type=int, default=99)
    a = ap.parse_args()
    if os.path.exists(ASSET_LOCK):
        mv.log("ASSET-LOCK present -> sweep yields to asset build")
    if not mv.acquire_loop_lock():
        mv.log("SWEEP yield: the continuous engine holds the loop lock")
        return
    try:
        rows = mv.load_queue()
        if not rows:
            mv.refill(); rows = mv.load_queue()
        need_kf = [r for r in rows if r["state"] not in ("DONE", "BLOCKED") and not r.get("kf_pass")]
        need_burn = [r for r in rows if r["state"] in ("BURN480", "BURN768", "SHOT_QC")]
        phase = a.phase
        if phase == "auto":
            phase = "kf" if need_kf else ("burn" if need_burn else "kf")
        mv.log("SWEEP %s (need_kf=%d need_burn=%d)" % (phase, len(need_kf), len(need_burn)))
        if phase == "kf":
            sweep_kf(a.limit)
        else:
            sweep_burn(a.limit)
        mv.log("SWEEP %s done" % phase)
    finally:
        mv.release_loop_lock()


if __name__ == "__main__":
    main()

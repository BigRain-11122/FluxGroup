# -*- coding: utf-8 -*-
"""reuse_apply.py - 把 v3 成片里经导演席目检通过的片段接进 v4 队列（CEO 2026-12-04：以前可以的镜头利用起来，不要浪费）。

原则（严格判断）：
  - 只接"内容对位 + 片段时长 >= 该镜 src_s/dur"的（v3 片段统一 5.875s，长镜不复用）
  - 拷贝成 clips-loop/<shot>_768.mp4，行置 FINAL_REVIEW，写 final PASS 卡（by=director-reuse，note 记来源）
  - 机器体检在引擎侧 apply() 里跑：过=machine ok -> DONE；不过=自动改回 BURN768 重烧（自保护，不会假 DONE）
  - 来源写进 subsidiaries/media/mv-album-001-jay/reuse-v3.used.json（可追溯）
"""
import importlib.util as il
import io
import json
import os
import subprocess
import sys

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
MED = os.path.join(ROOT, "subsidiaries", "media", "mv-album-001-jay")
JAY = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "mv-album-001-jay")
CLIPS = os.path.join(MED, "clips-loop")
REPORT = os.path.join(MED, "reuse-v3.json")

_sp = il.spec_from_file_location("mvl", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "mv_loop.py"))
ml = il.module_from_spec(_sp)
_sp.loader.exec_module(ml)

# 导演席对位（2026-12-04 目检两张接触表后的定夺）：v4 镜头 -> 清单序号
MAP = {
    "stone-S003": 32,   # P4_empty_stele_hall   展厅柜灯苏醒前的静立（把灯"醒"的动留在这条里）
    "stone-S006": 30,   # P2_she_walks_past     她从柜前走过（背影）
    "stone-S012": 27,   # N12_dust_light_hall   光柱里的浮尘（现代厅堂回气）
    "stone-S014": 39,   # W6_she_at_glass       她在柜前侧脸（正面+柜光）
    "stone-S019": 33,   # W10_glass_audience    有人影在柜前读碑
    "stone-S021": 17,   # B2v3_N_river_night    河面金色反光
    "stone-P05": 16,    # B2v2_N_river_wedges   河面近景
    "stone-S023": 37,   # W4_slab_torch_sweep   火把扫过刻满字的石板
    "stone-S011": 34,   # W1_first_strike       凿尖起白屑（干净，无爆散）
    "stone-C08": 26,    # N11_hand_chisel_close 手握凿抵石
    "stone-C09": 7,     # A4v3_slab_cuneiform   石板成行刻痕
    "stone-D03": 5,     # A4_KF3v2_male_carver  刻字人与碑（暖光）
    "stone-R3": 36,     # W3_chips_and_hand     起笔的手与凿
    "stone-C01": 11,    # A8_C01v3_carver_alt   他刻字（近）
    "stone-C06": 0,     # A10_D01v2_carver_alt  刻字特写
    "stone-C07": 20,    # B5_N_loop_lights_out  火盆环立的碑厅
    "stone-R1": 12,     # A9_C01v4_carver_wide  他执凿（中景）
    "stone-C02": 8,     # A5_SIL2v2_tablet_hand 双手捧泥板
    "stone-C04": 21,    # B6_N_tablet_close     泥板字行近景
    "stone-P04": 21,    # B6（同源二次利用：宏镜 1.0s 可切用）
    "stone-B03": 3,     # A2_B01v2_weary        他疲倦的脸（火光）
    "stone-B02": 1,     # A11_B02v2_far_home    离家（名实相副）
    "stone-B04": 25,    # N10_fire_embers_close 火盆余烬
    "stone-S055": 35,   # W2_incision_lit       刻痕在暗处亮起
    "stone-P06": 38,    # W5_incisions_in_dark  风化刻痕
    "stone-D08": 9,     # A6_E04v2_replay_faces 石上双人浮雕 + 她的脸（重演）
    "stone-P08": 32,    # P4（同源二次利用）
    "stone-E03a": 40,   # W7_he_looks_up        他抬眼
    "stone-E03b": 19,   # B4_N_modern_her_glass 她在柜前
    "stone-Z02": 22,    # B7_N_stars_time       星空长曝下的碑（片尾字存）
}


def main():
    rec = json.load(io.open(REPORT, encoding="utf-8"))
    if not ml.acquire_loop_lock(block=True, wait=120):
        print("loop lock busy")
        return 3
    used = []
    try:
        rows = ml.load_queue()
        by_id = {r["id"]: r for r in rows}
        for shot, idx in sorted(MAP.items()):
            r = by_id.get(shot)
            if not r:
                print("skip (not in queue):", shot)
                continue
            src = os.path.join(MED, rec[idx]["path"])
            dst = os.path.join(CLIPS, "%s_768.mp4" % shot)
            with io.open(src, "rb") as fi, io.open(dst, "wb") as fo:
                fo.write(fi.read())
            r["state"] = "FINAL_REVIEW"
            r["reused_from"] = rec[idx]["path"]
            for k in ("stage", "prompt_id", "tries", "block_reason", "block_detail", "block_state", "last_fix"):
                r.pop(k, None)
            used.append({"shot": shot, "from": rec[idx]["path"], "dur": rec[idx]["dur"],
                         "size": "%sx%s" % (rec[idx]["w"], rec[idx]["h"])})
            print("reuse %-10s <- #%-2d %-32s %ss" % (shot, idx, rec[idx]["name"], rec[idx]["dur"]))
        ml.save_queue(rows)
    finally:
        ml.release_loop_lock()
    io.open(os.path.join(MED, "reuse-v3.used.json"), "w", encoding="utf-8").write(
        json.dumps(used, ensure_ascii=False, indent=1))
    # 裁决卡：final PASS（机器体检不过时引擎会自动改成重烧，卡只是导演意见）
    for u in used:
        subprocess.run([sys.executable, os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "mv_review.py"), "verdict",
                        u["shot"], "--stage", "final", "--decision", "PASS",
                        "--note", "复用 v3 成片片段 %s（导演席目检：内容对位、时长够槽）" % u["from"],
                        "--by", "director-reuse"], capture_output=True)
    print("applied %d reuse(s); verdict cards written" % len(used))
    return 0


if __name__ == "__main__":
    sys.exit(main())

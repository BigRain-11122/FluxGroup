# -*- coding: utf-8 -*-
"""narrative_plan_v2.py — 叙述版剪辑表 v2（带密度曲线 / 峰值切入 / 重演换机位）。

解决 CEO 点名的两个病：
  A「AI 图生视频都是 5 秒、速度很平均」→ 三招：
     ① **永不放满**：除前奏/尾奏外，每镜只取 2.4-4.5s（源 5.17s 有余量）
     ② **切入落在动作峰值前 0.35s**（用 SHOT-MOTION.json 的 peak_t）→ 刀落在"动"上
     ③ **重演换机位**：同一镜第 2/3/4 次出现时，换切入(+1.2s) 并推近(punch 1.15/1.30)
  B「要有美感」→ 密度曲线：前奏 5.0-5.6s → 主歌 3.2-4.5s → 副歌 2.6-3.4s → 桥 4.6-5.1s
     → 末副歌 2.6s（最密）→ 尾奏 3.3-5.0s。叙事双线（今·他 / 今·她 / 古）交替。

输入：pool/SHOT-POOL.json + pool/SHOT-MOTION.json
输出：pool/EDIT-PLAN-NARRATIVE.json（含 in_pt / dur / punch）
"""
import json
import os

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
POOL_DIR = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "mv0001-handover", "pool")
OUT = os.path.join(POOL_DIR, "EDIT-PLAN-NARRATIVE.json")

# (段名, 起, 止, [(镜头ID, 目标时长, 线, 备注)])
SECTIONS = [
    ("前奏·他在书房写字", 0.00, 25.80, [
        ("V718_S3_DESK_REPRISE", 1.60, "今·他", "笔尖落在纸上（冷开场只给手）"),
        ("INT1", 5.20, "今·他", "台灯下伏案写"),
        ("V718_S2_PHOTO", 3.80, "今·他", "手边那张两人合照"),
        ("INT3", 5.00, "今·他", "翻一叠纸·像在比对"),
        ("KF1", 5.20, "古", "火把亮起·刻痕被唤醒（入古代）"),
        ("SIL1", 5.00, "古", "玄武岩石碑逆光"),
    ]),
    ("引子·火与刻痕", 25.80, 31.12, [
        ("KF2", 5.32, "古", "镜头沿刻痕推移（谜面：这字是谁刻的）"),
    ]),
    ("主歌1·刻字人", 31.12, 74.60, [
        ("D03", 4.50, "古", "持火把照亮碑面（古代感最强·开场）"),
        ("D04", 5.20, "古", "凿子按进石面"),
        ("KF6", 5.20, "古", "凿击·石屑"),
        ("D01", 4.50, "古", "他停下看自己刻的字"),
        ("C04", 3.20, "古", "黑色玄武岩上白色的楔文"),
        ("C01", 4.50, "古", "刻字人侧脸（后置·不与现代造型正面对撞）"),
        ("KF3", 3.60, "古", "石碑全景"),
        ("KF4", 3.60, "古", "碑顶：王与神授受"),
        ("KF5", 3.20, "古", "火盆与满墙刻痕"),
        ("V56_SING1", 2.00, "古", "他站在火前（过门）"),
        ("SIL1", 3.98, "古", "石碑逆光·收束"),
    ]),
    ("间奏·火前", 74.60, 77.34, [
        ("V56_SING1", 2.74, "古", "他站在火前的过门"),
    ]),
    ("副歌1·她在碑前", 77.34, 108.20, [
        ("KF7", 3.20, "今·她", "博物馆长廊"),
        ("KF8", 3.40, "今·她", "她的倒影落在碑面"),
        ("KF9", 3.00, "今·她", "侧脸·一行行看那些字"),
        ("R06", 3.00, "今·她", "她站在碑前"),
        ("N02", 2.60, "今·她", "人潮里她只是其中一个"),
        ("R02", 2.80, "今·她", "更长的人潮"),
        ("KF7", 2.60, "今·她", "长廊（重演·换机位）"),
        ("INT3", 2.60, "今·他", "他手边那张拓片（他在旁看她）"),
        ("R06", 2.80, "今·她", "碑前（重演）"),
        ("INT4", 2.40, "今·他", "他低头又写（舍不得移开眼）"),
        ("KF9", 2.46, "今·她", "她抬眼看碑顶·断开他的四连"),
    ]),
    ("间奏·她的脸", 108.20, 110.52, [
        ("R06", 2.32, "今·她", "她的脸（她还在看）"),
    ]),
    ("主歌2·两段时间", 110.52, 138.48, [
        ("INT4", 3.60, "今·他", "他又低下头写"),
        ("KF9", 3.20, "今·她", "她还在看"),
        ("INT3", 3.40, "今·他", "手边那叠纸"),
        ("KF7", 3.20, "今·她", "长廊"),
        ("INT5", 3.40, "今·他", "他停笔"),
        ("R06", 3.20, "今·她", "她的脸（她在想什么）"),
        ("INT1", 3.60, "今·他", "笔尖"),
        ("KF8", 3.36, "今·她", "倒影"),
    ]),
    ("间奏·笔尖", 138.48, 141.82, [
        ("V718_S1_OPEN", 3.34, "今·他", "笔尖落在纸上"),
    ]),
    ("副歌2·刻与写", 141.82, 172.50, [
        ("D04", 2.80, "古", "刻"),
        ("INT1", 2.80, "今·他", "写"),
        ("KF6", 2.80, "古", "凿"),
        ("KF3", 2.80, "古", "碑"),
        ("SIL4", 2.80, "古", "三个人站在光柱里"),
        ("C04", 2.80, "古", "白字"),
        ("KF5", 2.80, "古", "火盆"),
        ("D03", 2.80, "古", "火把"),
        ("KF4", 2.80, "古", "碑顶"),
        ("KF2", 2.80, "古", "刻痕墙推移"),
        ("C01", 3.08, "古", "刻字人（收）"),
    ]),
    ("桥段·出土", 172.50, 187.04, [
        ("SIL1", 4.80, "古", "石碑逆光（时间过去）"),
        ("N02", 4.60, "今·她", "人潮"),
        ("KF7", 5.14, "今·她", "展厅（慢·呼吸）"),
    ]),
    ("副歌3·一切又重演", 187.04, 221.00, [
        ("E03", 2.60, "今", "他看向她（只属于我的那画面）"),
        ("C01", 2.60, "古", "刻字人"),
        ("KF9", 2.60, "今·她", "她"),
        ("SING", 2.60, "古", "火与墙"),
        ("KF4", 2.60, "古", "碑顶"),
        ("R06", 2.60, "今·她", "她"),
        ("KF8", 2.60, "今·她", "倒影"),
        ("INT5", 2.60, "今·他", "他抬头"),
        ("D01", 2.60, "古", "刻字人"),
        ("KF2", 2.60, "古", "刻痕"),
        ("SIL4", 2.60, "古", "光柱"),
        ("E03", 3.16, "今", "再看向她（重演）"),
    ]),
    ("尾奏·灯还亮着", 221.00, 234.25, [
        ("KF10", 4.60, "今·她", "她转身走开"),
        ("V718_S2_PHOTO", 3.20, "今·他", "他举起那张合照看了看"),
        ("INT1", 3.20, "今·他", "他把照片放回桌上，重新提笔"),
        ("V718_S3_DESK_REPRISE", 3.25, "今·他", "笔尖落回纸上——一切又重演"),
    ]),
]

PUNCH = [1.0, 1.15, 1.30, 1.15]      # 第 n 次出现的推近倍率


def main():
    pool = {s["id"]: s for s in json.load(open(os.path.join(POOL_DIR, "SHOT-POOL.json"),
                                               encoding="utf-8"))["shots"]}
    mot = json.load(open(os.path.join(POOL_DIR, "SHOT-MOTION.json"), encoding="utf-8"))

    plan, warn, t = [], [], 0.0
    used = {}
    for sec, s0, s1, shots in SECTIONS:
        span = s1 - s0
        want = sum(d for _, d, _, _ in shots)
        if abs(want - span) > 0.05:
            # 按比例微调整段，保证时间轴严格对齐
            k = span / want
            shots = [(i, round(d * k, 3), l, n) for i, d, l, n in shots]
        for sid, d, line, note in shots:
            src = pool[sid]
            m = mot.get(sid, {})
            n = used.get(sid, 0)
            used[sid] = n + 1
            punch = PUNCH[min(n, len(PUNCH) - 1)]
            peak = float(m.get("peak_t", src["dur"] * 0.4))
            # 切入：首用取峰值前 0.35s；重演后移 1.2s（换一段动作）
            in_pt = peak - 0.35 + (1.2 * n)
            in_pt = max(0.0, min(in_pt, max(0.0, src["dur"] - d)))
            plan.append({
                "t0": round(t, 3), "t1": round(t + d, 3), "dur": d,
                "section": sec, "id": sid, "line": line, "note": note,
                "src": src["path"], "src_dur": src["dur"],
                "in_pt": round(in_pt, 3), "punch": punch,
                "w": src["w"], "h": src["h"],
            })
            if d > src["dur"]:
                warn.append("%s 目标 %.2fs > 源 %.2fs" % (sid, d, src["dur"]))
            t += d

    json.dump({"total_s": round(t, 3), "clips": len(plan), "sections": len(SECTIONS),
               "warnings": warn, "plan": plan},
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print("PLAN v2: %d 段 / %d 镜 / %.2fs" % (len(SECTIONS), len(plan), t))
    lens = [p["dur"] for p in plan]
    print("镜长: 均值 %.2f  最短 %.2f  最长 %.2f" % (sum(lens) / len(lens), min(lens), max(lens)))
    print("密度(每30s段均镜长):")
    for sec, s0, s1, _ in SECTIONS:
        seg = [p["dur"] for p in plan if p["section"] == sec]
        print("  %-18s %.2fs/镜 × %d" % (sec, sum(seg) / len(seg), len(seg)))
    print("重演统计:", {k: v for k, v in used.items() if v > 1})
    for w in warn:
        print("  ! " + w)


if __name__ == "__main__":
    main()

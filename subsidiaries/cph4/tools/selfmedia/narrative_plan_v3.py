# -*- coding: utf-8 -*-
"""narrative_plan_v3.py — v2 重建剪辑表（身份统一 + 单光源 + 光源匹配转场）。

针对 CEO 六条批语：
 ①男主一致性 → 全部换成新烧的 AN_01..08（同一张脸）/ MO_01..06（同一张脸）
 ②叙事混乱   → 时间线只翻 4 次（今他 → 古 → 今她 → 古 → 今），每次翻面都给"光"做路标
 ③两个火把   → KF3/KF5 用单侧裁切（crop），只留一个光源
 ④表演无情绪 → 新 take 全部带 眨眼/呼吸/停顿；关键情绪镜 0.88x 慢放
 ⑤运镜单调   → 新 take 覆盖 推/拉/横移/手持/低角度/升降
 ⑥转场突兀   → 朝代交界用「光源匹配剪」（火焰 ↔ 台灯，两个圆形暖光），不用闪白/叠化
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
POOL = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "mv0001-handover", "pool", "SHOT-POOL.json")
NEW = os.path.join(ROOT, "subsidiaries", "media", "mv0001-handover", "v2-reburn")
OUT = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "mv0001-handover", "pool", "EDIT-PLAN-V2.json")

# 新烧件（同脸）
NEW_SHOTS = {
    "AN_01": ("AN_01_PUSH.mp4", 4.0), "AN_02": ("AN_02_LOOKDOWN.mp4", 4.0),
    "AN_03": ("AN_03_TOUCHSTONE.mp4", 4.0), "AN_04": ("AN_04_HANDHELD.mp4", 4.0),
    "AN_05": ("AN_05_LOWANGLE.mp4", 4.0), "AN_06": ("AN_06_REACHLIGHT.mp4", 4.0),
    "AN_07": ("AN_07_STAND.mp4", 4.0), "AN_08": ("AN_08_TURNAWAY.mp4", 4.0),
    "MO_01": ("MO_01_WRITE.mp4", 4.0), "MO_02": ("MO_02_LOOKUP.mp4", 4.0),
    "MO_03": ("MO_03_PHOTO.mp4", 4.0), "MO_04": ("MO_04_SIDE.mp4", 4.0),
    "MO_05": ("MO_05_HAND.mp4", 4.0), "MO_06": ("MO_06_WIDE.mp4", 4.0),
}
# 保留的旧镜头（环境/她/人群，无身份冲突）
OLD_CROP = {"KF3": (0.26, 0.0, 0.60, 1.0), "KF5": (0.0, 0.0, 0.72, 1.0)}  # 单侧裁切（x,y,w,h 归一）

# (段名, 起, 止, [(id, 目标时长, 线, 备注)])
SECTIONS = [
    ("前奏·他在书房", 0.00, 25.80, [
        ("MO_05", 4.60, "今·他", "笔尖落纸（冷开场只给手）"),
        ("MO_01", 5.20, "今·他", "台灯下写字"),
        ("MO_03", 5.20, "今·他", "拿起那张合照"),
        ("MO_06", 5.40, "今·他", "拉远·一个人一盏灯"),
        ("AN_01", 5.40, "古", "火光亮起·他抬眼（光源匹配剪：台灯→火盆）"),
    ]),
    ("引子·刻痕", 25.80, 31.12, [
        ("KF2", 5.32, "古", "镜头沿刻痕推移（谜面）"),
    ]),
    ("主歌1·刻碑", 31.12, 77.34, [
        ("AN_02", 4.60, "古", "低头看手里的凿子"),
        ("AN_04", 4.60, "古", "手持·凿两下再看刻痕"),
        ("AN_03", 4.60, "古", "手掌按在石面上"),
        ("KF6", 3.60, "古", "凿击·石屑（无脸·可留）"),
        ("AN_07", 4.60, "古", "从跪姿站起·呼吸"),
        ("KF3", 4.20, "古", "石碑全景（单侧裁切·只留一个火把）"),
        ("KF4", 3.60, "古", "碑顶·王与神"),
        ("AN_08", 4.40, "古", "刻完一行·转向火光"),
        ("KF5", 3.20, "古", "满墙刻痕（单侧裁切）"),
        ("SIL1", 4.60, "古", "石碑逆光·收束"),
    ]),
    ("副歌1·她在碑前", 77.34, 108.20, [
        ("KF7", 3.20, "今·她", "博物馆长廊（回到今天的光）"),
        ("KF8", 3.40, "今·她", "玻璃倒影落在碑面"),
        ("KF9", 3.00, "今·她", "她一行行看那些字"),
        ("R06", 3.00, "今·她", "她站在碑前"),
        ("N02", 2.60, "今·她", "人潮里她只是其中一个"),
        ("R02", 2.80, "今·她", "更长的人潮"),
        ("KF7", 2.60, "今·她", "长廊（换机位）"),
        ("INT3", 2.60, "今·他", "他手边的拓片（他在旁看她）"),
        ("R06", 2.80, "今·她", "碑前（重演）"),
        ("MO_02", 2.40, "今·他", "他抬头（像听见什么）"),
        ("KF9", 2.46, "今·她", "她抬眼看碑顶"),
    ]),
    ("主歌2·两段时间", 110.52, 138.48, [
        ("MO_04", 3.60, "今·他", "侧脸·笔在指间松了"),
        ("KF9", 3.20, "今·她", "她还在看"),
        ("MO_03", 3.40, "今·他", "把照片凑到灯下"),
        ("KF7", 3.20, "今·她", "长廊"),
        ("MO_02", 3.40, "今·他", "他停笔抬头"),
        ("R06", 3.20, "今·她", "她的脸"),
        ("MO_01", 3.60, "今·他", "又低下头写"),
        ("KF8", 3.36, "今·她", "倒影"),
    ]),
    ("副歌2·刻与写", 141.82, 172.50, [
        ("AN_04", 2.80, "古", "凿"),
        ("MO_05", 2.80, "今·他", "写"),
        ("KF6", 2.80, "古", "凿击"),
        ("AN_03", 2.80, "古", "手按石面"),
        ("SIL4", 2.80, "古", "三人光柱"),
        ("KF3", 2.80, "古", "石碑（单侧）"),
        ("KF5", 2.80, "古", "刻痕（单侧）"),
        ("AN_07", 2.80, "古", "站起"),
        ("KF4", 2.80, "古", "碑顶"),
        ("KF2", 2.80, "古", "刻痕推移"),
        ("AN_01", 3.08, "古", "他抬眼（收）"),
    ]),
    ("桥段·出土", 172.50, 187.04, [
        ("SIL1", 4.80, "古", "石碑逆光·时间过去"),
        ("N02", 4.60, "今·她", "人潮"),
        ("KF7", 5.14, "今·她", "展厅（慢·呼吸）"),
    ]),
    ("副歌3·一切又重演", 187.04, 221.00, [
        ("KF9", 2.60, "今·她", "她"),
        ("AN_01", 2.60, "古", "他抬眼"),
        ("MO_02", 2.60, "今·他", "他抬头"),
        ("KF8", 2.60, "今·她", "倒影"),
        ("R06", 2.60, "今·她", "她"),
        ("AN_05", 2.60, "古", "低角度·他转头核对"),
        ("KF4", 2.60, "古", "碑顶"),
        ("KF7", 2.60, "今·她", "长廊"),
        ("AN_06", 2.60, "古", "伸手探火"),
        ("KF2", 2.60, "古", "刻痕"),
        ("SIL4", 2.60, "古", "光柱"),
        ("KF9", 3.16, "今·她", "她再看一眼（重演）"),
    ]),
    ("尾奏·灯还亮着", 221.00, 234.25, [
        ("KF10", 4.60, "今·她", "她转身走开"),
        ("MO_03", 3.20, "今·他", "他举起那张合照"),
        ("MO_05", 3.20, "今·他", "放回照片，重新提笔"),
        ("MO_01", 3.25, "今·他", "笔尖落回纸上——一切又重演"),
    ]),
]

PUNCH = [1.0, 1.15, 1.28]


def main():
    pool = {s["id"]: s for s in json.load(open(POOL, encoding="utf-8"))["shots"]}
    plan, t, used, warn = [], 0.0, {}, []
    for sec, s0, s1, shots in SECTIONS:
        span = s1 - s0
        want = sum(d for _, d, _, _ in shots)
        if abs(want - span) > 0.05 and want > 0:
            k = span / want
            shots = [(i, round(d * k, 3), l, n) for i, d, l, n in shots]
        for sid, d, line, note in shots:
            n = used.get(sid, 0)
            used[sid] = n + 1
            if sid in NEW_SHOTS:
                fn, sdur = NEW_SHOTS[sid]
                src = os.path.join("v2-reburn", fn)
                base = NEW
                exists = os.path.exists(os.path.join(base, fn))
            else:
                s = pool[sid]
                src, sdur, base = s["path"], s["dur"], os.path.join(ROOT, "subsidiaries", "media", "MV", "mv0001")
                exists = True
            if not exists:
                warn.append("缺件 %s" % sid)
            in_pt = 0.25 if sid in NEW_SHOTS else 0.0
            crop = OLD_CROP.get(sid)
            plan.append({
                "t0": round(t, 3), "t1": round(t + d, 3), "dur": d,
                "section": sec, "id": sid, "line": line, "note": note,
                "src": src.replace("\\", "/"), "src_dur": sdur, "in_pt": in_pt,
                "punch": PUNCH[min(n, len(PUNCH) - 1)], "crop": crop,
                "w": 1344, "h": 768,
            })
            t += d

    json.dump({"total_s": round(t, 3), "clips": len(plan), "warnings": warn, "plan": plan},
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("PLAN v3: %d 镜 / %.2fs / 警告 %d" % (len(plan), t, len(warn)))
    for w in warn:
        print("  !", w)
    print("重演:", {k: v for k, v in used.items() if v > 1})


if __name__ == "__main__":
    main()

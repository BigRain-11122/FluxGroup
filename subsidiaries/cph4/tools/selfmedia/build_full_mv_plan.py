# -*- coding: utf-8 -*-
"""build_full_mv_plan.py — 生成《石刻之约》全片剪辑表（234.25s）。

依据：
  - 镜头池 = subsidiaries/cph4/fleet/mv0001-handover/pool/SHOT-POOL.json（40 个不同镜头，剔除预制块 blockA/blockB/preview）
  - 段落 = anchors/石刻之约.json 的行级时间（ASR 文本不可用，只用时间）
  - 90s 港台 MV 语法（mv-edit-rhythm 正典）：硬切为主；前奏 4-6s，主歌 3-5s，
    副歌 3-5s 且在副歌进点给重音符；重演律（主歌2/副歌3 复用已产镜头）
  - AI 单镜上限 5.17s：所有镜头按满长或裁短使用，不依赖长镜
输出：subsidiaries/cph4/fleet/mv0001-handover/pool/EDIT-PLAN.json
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
OUT = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "mv0001-handover", "pool", "EDIT-PLAN.json")

# (开始秒, 结束秒, 段落名, [(镜头ID, 该段内占比权重)...])
SECTIONS = [
    (0.00, 25.80, "前奏·火与碑", [("KF1", 1), ("KF2", 1), ("KF3", 1), ("KF4", 1), ("SIL1", 1)]),
    (25.80, 31.12, "引子·神殿", [("KF5", 1)]),
    (31.12, 74.60, "主歌1·她与刻字人", [("INT3", 1), ("B01", 1), ("C01", 1), ("KF6", 1),
                                        ("C04", 1), ("D01", 1), ("E01c", 1), ("INT4", 1)]),
    (74.60, 77.34, "间奏", [("KFT", 1)]),
    (77.34, 108.20, "副歌1", [("KFT", 1), ("KF3", 1), ("SIL4", 1), ("SING", 1),
                             ("KF1", 1), ("KF10", 1)]),
    (108.20, 110.52, "间奏", [("V718_S1_OPEN", 1)]),
    (110.52, 138.48, "主歌2·重演", [("INT1", 1), ("B01", 1), ("KF8", 1), ("E03", 1),
                                    ("N02", 1), ("INT5", 1)]),
    (138.48, 141.82, "间奏", [("V719_E03_gaze_meet", 1)]),
    (141.82, 172.50, "副歌2", [("KFT", 1), ("KF2", 1), ("C01", 1), ("KF9", 1),
                              ("SIL1", 1), ("R02", 1)]),
    (172.50, 187.04, "桥段", [("KF5", 1), ("D04", 1), ("INT2", 1)]),
    (187.04, 221.00, "副歌3·重演", [("KF7", 1), ("KF4", 1), ("E04", 1), ("V56_SING1", 1),
                                    ("KF10", 1), ("SIL4", 1), ("KF3", 1)]),
    (221.00, 234.25, "尾奏", [("KF9", 1), ("KF10", 1)]),
]


def main():
    pool = {s["id"]: s for s in json.load(open(POOL, encoding="utf-8"))["shots"]}
    plan, missing = [], []
    for t0, t1, name, shots in SECTIONS:
        span = t1 - t0
        wsum = sum(w for _, w in shots)
        cur = t0
        for i, (sid, w) in enumerate(shots):
            dur = span * w / wsum
            dur = round(dur, 3)
            if i == len(shots) - 1:
                dur = round(t1 - cur, 3)          # 段尾对齐，防累积误差
            src = pool.get(sid)
            if not src:
                missing.append(sid)
                cur += dur
                continue
            avail = src["dur"]
            use = min(dur, avail)                  # 镜不足以满填时留空由下一段吸
            plan.append({
                "t0": round(cur, 3), "t1": round(cur + dur, 3), "dur": dur,
                "section": name, "id": sid, "src": src["path"],
                "src_dur": avail, "use_src": round(min(use, avail), 3),
                "speed": round(avail / dur, 4) if dur > 0 else 1.0,
                "w": src["w"], "h": src["h"],
            })
            cur += dur
    total = plan[-1]["t1"] if plan else 0
    json.dump({"sections": len(SECTIONS), "clips": len(plan), "total_s": total,
               "missing": missing, "plan": plan},
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("PLAN: %d 段 / %d 镜 / 总长 %.2fs / 缺镜 %s" % (len(SECTIONS), len(plan), total, missing or "无"))
    slow = [p for p in plan if p["speed"] > 1.25]
    print("需要慢放>1.25x 的段: %d" % len(slow))
    for p in plan[:6]:
        print("  %6.2f-%6.2f %-14s %-16s src=%.2fs speed=%.2f"
              % (p["t0"], p["t1"], p["section"], p["id"], p["src_dur"], p["speed"]))


if __name__ == "__main__":
    main()

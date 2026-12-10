# -*- coding: utf-8 -*-
"""daily_report.py — 每日产出日报（真实数据，不修饰）。写 subsidiaries/cph4/fleet/mv-album-001-jay/DAILY-<date>.md"""
import io, json, os, time, datetime

JAY = r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv-album-001-jay"
MED = r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay"


def load(p):
    if not os.path.exists(p):
        return []
    out = []
    for line in io.open(p, encoding="utf-8"):
        if line.strip():
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return out


def main():
    q = load(os.path.join(JAY, "shotqueue.jsonl"))
    cyc = load(os.path.join(JAY, "loop-cycles.jsonl"))
    heal = load(os.path.join(JAY, "selfheal.jsonl"))
    today = datetime.date.today().isoformat()
    done = [r for r in q if r.get("state") == "DONE"]
    blocked = [r for r in q if r.get("state") == "BLOCKED"]
    runs_today = [c for c in cyc if c.get("ts", "").startswith(today)]
    cycles_done = [c for c in runs_today if c.get("event") == "CYCLE_DONE"]
    gates = [c for c in cyc if c.get("event") == "KF_GATE"]
    gpass = [g for g in gates if g.get("pass")]
    heals_today = [h for h in heal if h.get("ts", "").startswith(today)]
    heals_act = [h for h in heals_today if h.get("rule") != "OK"]

    clips = [f for f in os.listdir(os.path.join(MED, "clips-loop"))] if os.path.isdir(os.path.join(MED, "clips-loop")) else []
    kfs = [f for f in os.listdir(os.path.join(MED, "kf-loop"))] if os.path.isdir(os.path.join(MED, "kf-loop")) else []

    lines = [
        "# MV 产线日报 %s" % today, "",
        "## 产出", "",
        "- 队列：%d 镜（完成 %d / 阻塞 %d）" % (len(q), len(done), len(blocked)),
        "- 今日完成轮次：%d %s" % (len(cycles_done), [c["shot"] for c in cycles_done][:10]),
        "- 关键帧在位：%d 张　｜　片段在位：%d 条" % (len(kfs), len(clips)),
        "",
        "## 闸效率", "",
        "- KF 双帧闸：%d 次判定，通过 %d（%.0f%%）" % (len(gates), len(gpass), 100 * len(gpass) / max(1, len(gates))),
        "",
        "## 自愈事件", "",
        "- 今日 %d 条动作记录，非健康规则 %d 条" % (len(heals_today), len(heals_act)),
    ]
    for h in heals_act[-8:]:
        lines.append("- %s [%s] %s" % (h.get("ts", "")[-8:], h.get("rule"), h.get("detail", "")[:90]))
    lines += ["", "## 未闭环", ""]
    if blocked:
        for b in blocked:
            lines.append("- %s（%s）tries=%d" % (b["id"], b.get("lyric", "")[:12], b.get("tries", 0)))
    else:
        lines.append("- 无")
    out = os.path.join(JAY, "DAILY-%s.md" % today)
    io.open(out, "w", encoding="utf-8").write("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()

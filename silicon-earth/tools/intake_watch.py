# -*- coding: utf-8 -*-
"""intake_watch · 仓库瞭望（CEO 令「经常检查仓库更新，尤其是商业化和 UGC，尽早合理接入」）。

只读：git fetch 后，对比上次记住的远端提交，列出新增；按线分类（UGC / 商业化 / 居民域 / 游戏 / 机队）；
写 REPORTS/INTAKE.json；有"待接入"新增则 rc=1（复盘器会把红带出来）。
用法：python tools/intake_watch.py [--quiet]      状态文件 .state/intake-seen.json
"""
import json
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
REPO = os.path.abspath(os.path.join(ROOT, ".."))
SEEN = os.path.join(ROOT, ".state", "intake-seen.json")
OUT = os.path.join(ROOT, "REPORTS", "INTAKE.json")
# (标签, 远端 ref 或 路径过滤, 线)
WATCH = [
    ("ugc", "origin/codex/ugc-import", "UGC（小钢炮地块工坊）"),
    ("ugc-v2", "origin/codex/ugc-import-v2", "UGC（块契约/资产管线）"),
    ("ugc-hd", "origin/codex/ugc-a1-hd", "UGC（4K tile 载荷）"),
    ("main-domain", "origin/main", "商业化/居民域/游戏（按路径过滤）"),
]


def git(*a):
    return subprocess.run(["git", "-C", REPO] + list(a), capture_output=True, text=True, encoding="utf-8", errors="replace")


def main():
    if "--no-fetch" not in sys.argv:
        git("fetch", "origin", "--quiet")
    seen = json.load(open(SEEN, encoding="utf-8")) if os.path.exists(SEEN) else {}
    items, now = [], {}
    for key, ref, line in WATCH:
        tip = (git("rev-parse", ref).stdout or "").strip()
        now[key] = tip
        if not tip:
            continue
        old = seen.get(key)
        if old == tip:
            continue
        rng = "%s..%s" % (old, tip) if old else ""
        if key == "main-domain":
            log = git("log", "--format=%h %ad %an %s", "--date=format:%m-%d %H:%M", "--since=7 days ago", ref, "--",
                      "subsidiaries/domain/BigDomain", "subsidiaries/domain/BigDomain-docs", "silicon-earth/life/BigLife", "gaming", "subsidiaries/cph4/fleet/memory/inbox").stdout
        else:
            log = git("log", "--format=%h %ad %an %s", "--date=format:%m-%d %H:%M", "-n", "8", *( [rng] if rng else [tip] )).stdout
        lines = [l for l in log.splitlines() if l.strip()]
        if lines or old is None:
            items.append({"key": key, "line": line, "ref": ref, "tip": tip[:9], "first_seen": old is None, "commits": lines[:8]})
    os.makedirs(os.path.dirname(SEEN), exist_ok=True)
    with open(SEEN, "w", encoding="utf-8") as f:
        json.dump(now, f, indent=1)
    fresh = [i for i in items if not i["first_seen"] or i["commits"]]
    report = {"ts": time.strftime("%Y-%m-%d %H:%M"), "watching": [w[0] for w in WATCH], "new": fresh, "pending": len(fresh)}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    if "--quiet" not in sys.argv:
        for i in fresh:
            print("▲ %s · %s @%s%s" % (i["line"], i["key"], i["tip"], "（首次登记）" if i["first_seen"] and not i["commits"] else ""))
            for c in i["commits"]:
                print("    " + c[:110])
        print("瞭望：待接入 %d 项 · %s" % (len(fresh), OUT))
    return 1 if fresh else 0


if __name__ == "__main__":
    sys.exit(main())

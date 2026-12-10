#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""硅基世界发布前资产闸（2026-12-09）。
读取 subsidiaries/cph4/tools/thirdparty.lock.json 的 release_exclude/release_allow，扫描工程 Assets，
命中排除项即 FAIL（非零退出），阻断构建。不删文件、只报告。
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "Tools" / "thirdparty.lock.json"


def load_lock():
    with LOCK.open("r", encoding="utf-8") as f:
        return json.load(f)


def match(path: str, patterns):
    """Simple glob-ish prefix match supporting trailing /** and literal dirs."""
    p = path.replace("\\", "/")
    for pat in patterns:
        pat = pat.replace("\\", "/")
        if pat.endswith("/**"):
            base = pat[:-3]
            if p == base or p.startswith(base + "/"):
                return pat
        elif p == pat or p.startswith(pat + "/"):
            return pat
    return None


def main():
    # Dev mode allows excluded reference assets to remain mounted; release mode enforces.
    # Usage: python subsidiaries/cph4/tools/build_release_filter.py --release   (hard gate)
    #        python subsidiaries/cph4/tools/build_release_filter.py            (dev info, exit 0)
    release = "--release" in sys.argv
    lock = load_lock()
    excludes = lock.get("release_exclude", [])
    hits = []
    for dirpath, dirnames, filenames in os.walk(str(ROOT / "Assets")):
        for name in dirnames:
            rel = os.path.relpath(os.path.join(dirpath, name), str(ROOT)).replace("\\", "/")
            pat = match(rel, excludes)
            if pat:
                hits.append((rel, pat))
                dirnames[:] = [d for d in dirnames if d != name]
    if hits:
        for rel, pat in hits[:40]:
            print("  EXCLUDED_PRESENT %s (rule %s)" % (rel, pat))
        if release:
            print("RELEASE_GATE=FAIL")
            print("Action: move excluded assets out of Assets before release build.")
            return 2
        print("DEV_GATE=INFO excluded reference assets present (OK in dev; release build will fail)")
        return 0
    print("RELEASE_GATE=PASS excluded assets not present in Assets")
    return 0


if __name__ == "__main__":
    sys.exit(main())

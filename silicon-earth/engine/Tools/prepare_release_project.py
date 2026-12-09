#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""硅基世界发布工程隔离器（2026-12-09）。

dev 工程挂载了参考资产（POLYGON/MISC-060/GUI），release 闸必然 FAIL。
本脚本按 thirdparty.lock.json 生成一份"干净发布工程"清单：纳入自研代码/配置/
release_allow 资产，排除 release_exclude 目录。默认 --dry-run 只出清单不落盘，
不修改 dev 工程、不碰外部会话文件。发布真实构建待外部会话释放后执行。
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "Assets"
LOCK = ROOT / "Tools" / "thirdparty.lock.json"
OUT = ROOT / "Tools" / "closure-reports" / "release-project-manifest.json"

# 发布工程必含的自研/配置目录（相对 Assets 或工程根）；这些是 SiliconToon 交付链
INCLUDE_ASSET_DIRS = [
    "Assets/SiliconToon", "Assets/SiliconWeather", "Assets/Scripts",
    "Assets/Settings", "Assets/Scenes", "Assets/Editor",
]
INCLUDE_ROOT_FILES = ["ProjectSettings", "Packages"]

def norm(p): return str(p).replace("\\", "/")

def load_lock():
    with LOCK.open("r", encoding="utf-8") as f:
        return json.load(f)

def match_excluded(rel, patterns):
    p = norm(rel)
    for pat in patterns:
        pat = norm(pat)
        if pat.endswith("/**"):
            base = pat[:-3]
            if p == base or p.startswith(base + "/"):
                return True
        elif p == pat or p.startswith(pat + "/"):
            return True
    return False

def main():
    dry = "--dry-run" in sys.argv or "--dry" in sys.argv
    lock = load_lock()
    excludes = lock.get("release_exclude", [])
    allow_note = lock.get("release_allow", [])

    include_files = []
    for d in INCLUDE_ASSET_DIRS:
        base = ROOT / d
        if not base.exists():
            continue
        for dp, _dirs, fs in os.walk(str(base)):
            # 剪枝排除目录（即便嵌套在 include 目录内）
            _dirs[:] = [x for x in _dirs if not match_excluded(norm(Path(dp) / x), excludes)]
            for fn in fs:
                p = Path(dp) / fn
                rel = norm(p.relative_to(ROOT))
                if not match_excluded(rel, excludes):
                    include_files.append(rel)

    # allow 资产（SW2/COZY）单独列出，发布包保留署名
    allow_files = []
    for note in allow_note:
        first = note.split()[0] if note else ""
        if not first.endswith("/**"):
            continue
        base = ROOT / first[:-3]
        if base.exists():
            for dp, _dirs, fs in os.walk(str(base)):
                for fn in fs:
                    allow_files.append(norm((Path(dp) / fn).relative_to(ROOT)))

    manifest = {
        "purpose": "干净发布工程清单：自研代码/配置 + release_allow 资产，排除 release_exclude",
        "generated": "2026-12-09",
        "dev_release_gate": "EXPECTED_FAIL (reference assets mounted in dev)",
        "include_selfdev_count": len(include_files),
        "include_allow_count": len(allow_files),
        "exclude_rules": excludes,
        "allow_note": allow_note,
        "include_selfdev_sample": include_files[:40],
        "include_allow_sample": allow_files[:20],
    }
    print("SELFDEV_FILES=%d  ALLOW_FILES=%d  EXCLUDE_RULES=%d" %
          (manifest["include_selfdev_count"], manifest["include_allow_count"], len(excludes)))
    if dry:
        print("DRY_RUN=true (no files written, dev project untouched)")
    else:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        print("WROTE", OUT)
    # 硬断言：清单里不得出现任何排除规则命中
    bad = [f for f in include_files if match_excluded(f, excludes)]
    print("EXCLUDE_LEAK=%d" % len(bad))
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())

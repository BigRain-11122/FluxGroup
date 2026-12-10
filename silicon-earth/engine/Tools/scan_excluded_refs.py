#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发布排除资产的反向引用扫描（2026-12-09）。

收集 release_exclude 目录下所有 .meta 的 GUID，再扫描 Assets 下其余文件，
找出仍引用这些 GUID 的地方。零引用 => 可安全把排除目录移出 Assets。
只读，不修改任何文件。
"""
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "Assets"
EXCLUDED = [
    "Assets/_External/Reference/_Reference/POLYGON",
    "Assets/_External/Vendor/ThirdParty/Shader/MISC-060",
    "Assets/_External/Vendor/ThirdParty/GUI",
]
GUID_RE = re.compile(r"\b[0-9a-fA-F]{32}\b")
# 可能含 GUID 引用的文本类扩展名（序列化资产 / 代码 / 配置）
TEXT_EXT = {
    ".unity", ".prefab", ".mat", ".asset", ".anim", ".controller", ".meta",
    ".cs", ".shader", ".hlsl", ".cginc", ".json", ".txt", ".xml", ".asmdef",
    ".physicMaterial", ".physicsMaterial2D", ".guiskin", ".fontsettings",
    ".renderTexture", ".cubemap", ".lighting", ".giparams", ".signal", ".preset",
}


def norm(p):
    return str(p).replace("\\", "/")


def main():
    excluded_abs = [(ROOT / e).resolve() for e in EXCLUDED]
    excluded_norm = [norm(a) for a in excluded_abs]

    def is_excluded(p: Path) -> bool:
        np = norm(p.resolve())
        return any(np == base or np.startswith(base + "/") for base in excluded_norm)

    # 1. 收集排除目录内 meta GUID -> 资产路径
    guid_to_asset = {}
    for base in excluded_abs:
        if not base.exists():
            print("WARN missing exclude dir:", base)
            continue
        for dirpath, _dirs, files in os.walk(str(base)):
            for fn in files:
                if not fn.endswith(".meta"):
                    continue
                mp = Path(dirpath) / fn
                try:
                    txt = mp.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                m = re.search(r"^guid:\s*([0-9a-fA-F]{32})\s*$", txt, re.M)
                if m:
                    guid_to_asset[m.group(1).lower()] = norm(mp)[:-5]  # strip .meta
    print("EXCLUDED_GUIDS=%d" % len(guid_to_asset))

    # 2. 扫 Assets 下非排除目录的文本文件，找这些 GUID 的引用
    hits = []
    scanned = 0
    for dirpath, _dirs, files in os.walk(str(ASSETS)):
        # 原地剪枝：不进入排除目录
        _dirs[:] = [d for d in _dirs if not is_excluded(Path(dirpath) / d)]
        for fn in files:
            p = Path(dirpath) / fn
            if p.suffix.lower() not in TEXT_EXT:
                continue
            scanned += 1
            try:
                txt = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            found = set(g.lower() for g in GUID_RE.findall(txt)) & set(guid_to_asset)
            for g in found:
                hits.append((norm(p.relative_to(ROOT)), g, guid_to_asset[g]))

    print("SCANNED_FILES=%d" % scanned)
    if hits:
        print("REF_HITS=%d" % len(hits))
        # 按引用方聚合，避免刷屏
        by_ref = {}
        for ref, g, asset in hits:
            by_ref.setdefault(ref, []).append((g, asset))
        for ref, items in sorted(by_ref.items())[:60]:
            print("  REF %s -> %d guid(s); e.g. %s" % (ref, len(items), items[0][1]))
        print("VERDICT=REFERENCES_PRESENT (do NOT move without resolving)")
        return 2
    print("VERDICT=ZERO_REFERENCES (safe to move excluded dirs out of Assets)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

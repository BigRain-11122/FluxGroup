#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""排除资产引用方归属聚合（2026-12-09）。
按 Assets 下二级目录聚合 ref 数 / 文件数 / 最新 mtime，判断是否外部会话活跃线。
"""
import os, re, subprocess, sys, time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "Assets"
EXCLUDED = ["Assets/_External/Reference/_Reference/POLYGON", "Assets/_External/Vendor/ThirdParty/Shader/MISC-060", "Assets/_External/Vendor/ThirdParty/GUI"]
GUID_RE = re.compile(r"\b[0-9a-fA-F]{32}\b")
TEXT_EXT = {".unity",".prefab",".mat",".asset",".anim",".controller",".meta",".cs",
            ".shader",".hlsl",".json",".txt",".physicMaterial",".renderTexture",".preset"}

def norm(p): return str(p).replace("\\", "/")

def main():
    ex_abs = [(ROOT / e).resolve() for e in EXCLUDED]
    ex_norm = [norm(a) for a in ex_abs]
    def is_ex(p):
        np = norm(p.resolve()); return any(np==b or np.startswith(b+"/") for b in ex_norm)
    guids = set()
    for base in ex_abs:
        if not base.exists(): continue
        for dp,_,fs in os.walk(str(base)):
            for fn in fs:
                if not fn.endswith(".meta"): continue
                try: txt=(Path(dp)/fn).read_text(encoding="utf-8",errors="ignore")
                except OSError: continue
                m=re.search(r"^guid:\s*([0-9a-fA-F]{32})\s*$",txt,re.M)
                if m: guids.add(m.group(1).lower())
    ref_by_top = defaultdict(int)
    files_by_top = defaultdict(int)
    mtime_by_top = defaultdict(float)
    for dp,dirs,fs in os.walk(str(ASSETS)):
        dirs[:] = [d for d in dirs if not is_ex(Path(dp)/d)]
        for fn in fs:
            p=Path(dp)/fn
            if p.suffix.lower() not in TEXT_EXT: continue
            try:
                txt=p.read_text(encoding="utf-8",errors="ignore")
                mt=p.stat().st_mtime
            except OSError: continue
            found=set(g.lower() for g in GUID_RE.findall(txt)) & guids
            if not found: continue
            rel=norm(p.relative_to(ROOT))
            parts=rel.split("/")
            top="/".join(parts[:3]) if len(parts)>=3 else rel  # Assets/<分组>/<子目录>
            ref_by_top[top]+=len(found)
            files_by_top[top]+=1
            mtime_by_top[top]=max(mtime_by_top[top],mt)
    print("GUID_POOL=%d" % len(guids))
    print("REF_GROUPS=%d  (top = Assets/<group>/<subdir>)" % len(ref_by_top))
    now=time.time()
    for top in sorted(ref_by_top, key=lambda t:-ref_by_top[t]):
        age=(now-mtime_by_top[top])/60
        print("  %-55s refs=%-6d files=%-5d lastmod=%.1fmin ago" % (top,ref_by_top[top],files_by_top[top],age))
    return 0

if __name__=="__main__": sys.exit(main())

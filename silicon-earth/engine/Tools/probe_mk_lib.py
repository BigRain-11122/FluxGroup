#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""定位 MK Toon URP shader 依赖的 HLSL Lib 在哪个 unitypackage 里。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unitypackage_unpack import scan
ROOT = r'D:\FluxGroup\silicon-earth\engine\Assets\_External\Vendor\ThirdParty\Shader\MISC-060\MK\MKToon'

if len(sys.argv) > 1:
    targets = [sys.argv[1]]
else:
    targets = [os.path.join(dp, fn) for dp, _ds, fs in os.walk(ROOT)
               for fn in fs if fn.endswith('.unitypackage')]

for pkg in targets:
    recs = scan(pkg)
    hits = [(g, v['dest']) for g, v in recs.items()
            if v['dest'] and (v['dest'].lower().endswith('.hlsl') or '/Lib/' in v['dest'])]
    print('PKG %s members=%d hlsl/lib=%d' % (os.path.basename(pkg), len(recs), len(hits)))
    for _g, dest in hits[:40]:
        print('    ' + dest)

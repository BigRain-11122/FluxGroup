#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 MK Toon 完整 unitypackage 中只提取 Shader/Lib 的 HLSL 依赖，不动 demo 资源。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unitypackage_unpack import scan

PKG = r'D:\FluxGroup-store\staging\asset-import-20261208\loose\MK Toon - Stylized Shader 3.4.2B.unitypackage'
ROOT = r'D:\FluxGroup\silicon-earth\engine'
PREFIX = 'Assets/MK/MKToon/Shader/Lib/'

recs = scan(PKG)
written = meta = skipped = 0
for _guid, rec in recs.items():
    dest = rec['dest']
    if not dest or not dest.startswith(PREFIX) or not dest.lower().endswith('.hlsl'):
        continue
    if rec['asset'] is None:
        skipped += 1
        continue
    target = os.path.join(ROOT, dest.replace('/', os.sep))
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, 'wb') as f:
        f.write(rec['asset'])
    written += 1
    if rec['meta'] is not None:
        with open(target + '.meta', 'wb') as f:
            f.write(rec['meta'])
        meta += 1
print('MK_LIB written=%d meta=%d skipped=%d' % (written, meta, skipped))
sys.exit(0 if written else 1)

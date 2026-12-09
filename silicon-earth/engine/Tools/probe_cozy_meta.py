#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 COZY 源 unitypackage 找 prefab 引用的原始 hex32 GUID 对应脚本。"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unitypackage_unpack import scan

PKG = r'D:\FluxGroup-store\staging\asset-import-20261208\loose\COZY Stylized Weather 3 v3.6.23 .unitypackage'
TARGETS = [
    '12fb4c6168a6068438c5659902a12d6f',
    '474bcb49853aa07438625e644c072ee6',
]

recs = scan(PKG)
for t in TARGETS:
    rec = recs.get(t)
    if rec:
        meta = rec['meta'].decode('utf-8', 'replace') if rec['meta'] else ''
        print('GUID %s -> %s' % (t, rec['dest']))
        print('  META_HEAD: ' + meta[:120].replace('\n', ' | '))
    else:
        print('GUID %s -> NOT_IN_PACKAGE' % t)

# 顺带统计源包里所有 .cs.meta 的 guid 位数分布
hex32 = enc60 = other = 0
import re
for _g, rec in recs.items():
    if not rec['dest'] or not rec['dest'].endswith('.cs.meta') or not rec['meta']:
        continue
    m = re.search(rb'guid:\s*([A-Za-z0-9+/=]+)', rec['meta'])
    if not m:
        other += 1
        continue
    v = m.group(1).decode('ascii', 'replace')
    if len(v) == 32 and re.fullmatch(r'[0-9a-f]+', v):
        hex32 += 1
    elif len(v) >= 56:
        enc60 += 1
    else:
        other += 1
print('SOURCE_META hex32=%d enc60=%d other=%d' % (hex32, enc60, other))

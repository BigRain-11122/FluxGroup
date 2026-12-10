#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修复 COZY 包脚本 meta 断链：从源 unitypackage 写回原始 hex32 .cs.meta。

根因：解包落盘后 .cs.meta 的 guid 被团结改成 60 位加密格式，
prefab 里 m_Script 仍引用源包 hex32 guid → 11 个组件断链。
修复：用源包原始 meta 覆盖，恢复 GUID 对齐。幂等。
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unitypackage_unpack import scan

PKG = r'D:\FluxGroup-store\staging\asset-import-20261208\loose\COZY Stylized Weather 3 v3.6.23 .unitypackage'
ENGINE = r'D:\FluxGroup\silicon-earth\engine'
PREFIX = 'Assets/_External/Vendor/ThirdParty/VFX/MISC-049/Packages/com.distantlands.cozy.core'

recs = scan(PKG)
fixed = skipped = no_dir = no_meta = 0
for guid, rec in recs.items():
    dest = rec['dest']
    if not dest or not dest.endswith('.cs') or rec['meta'] is None:
        continue
    # 源 meta 的 guid 必须是 hex32（等于该记录的 key）
    m = re.search(rb'guid:\s*([0-9a-fA-F]{32})', rec['meta'])
    if not m:
        no_meta += 1
        continue
    src_guid = m.group(1).decode('ascii')
    # 源包路径 Packages/com.distantlands.cozy.core/... -> 落盘路径
    rel = dest.split('com.distantlands.cozy.core/', 1)[-1]
    target = os.path.join(ENGINE, PREFIX, rel.replace('/', os.sep)) + '.meta'
    if not os.path.exists(os.path.dirname(target)):
        no_dir += 1
        continue
    cur = open(target, 'rb').read() if os.path.exists(target) else b''
    cm = re.search(rb'guid:\s*([A-Za-z0-9+/=]+)', cur)
    cur_guid = cm.group(1).decode('ascii', 'replace') if cm else ''
    if cur_guid.lower() == src_guid.lower():
        skipped += 1
        continue
    with open(target, 'wb') as f:
        f.write(rec['meta'])
    fixed += 1
    print('FIX %-40s %s => %s' % (rel.split('/')[-1], cur_guid[:14], src_guid))

print('RESULT fixed=%d skipped=%d no_dir=%d no_meta=%d' % (fixed, skipped, no_dir, no_meta))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""验证 Cozy Weather Sphere.prefab 的 MonoScript GUID 是否全部解析到恢复后的脚本。"""
import os
import re

ENGINE = r'D:\FluxGroup\silicon-earth\engine'
COZY = os.path.join(ENGINE, 'Assets', 'ThirdParty', 'VFX', 'MISC-049',
                    'Packages', 'com.distantlands.cozy.core')
PREFAB = os.path.join(COZY, 'Content', 'Resources', 'Cozy Prefabs',
                      'Cozy Weather Sphere.prefab')

# 1) 建 hex32 guid -> meta 路径索引（团结 meta 可能 60 位加密，这里只收 hex32）
guid_map = {}
for dp, _ds, fs in os.walk(COZY):
    for fn in fs:
        if not fn.endswith('.cs.meta'):
            continue
        txt = open(os.path.join(dp, fn), 'r', encoding='utf-8', errors='replace').read()
        m = re.search(r'guid:\s*([0-9a-fA-F]{32})', txt)
        if m:
            guid_map[m.group(1).lower()] = os.path.relpath(os.path.join(dp, fn), COZY)

# 2) 读 prefab 的 m_Script guid
txt = open(PREFAB, 'r', encoding='utf-8', errors='replace').read()
script_guids = re.findall(r'm_Script:\s*\{fileID:\s*\d+,\s*guid:\s*([0-9a-fA-F]{32})', txt)
uniq = sorted(set(g.lower() for g in script_guids))
hit = [g for g in uniq if g in guid_map]
miss = [g for g in uniq if g not in guid_map]
print('PREFAB_SCRIPT_REFS=%d UNIQUE=%d RESOLVED=%d MISSING=%d' %
      (len(script_guids), len(uniq), len(hit), len(miss)))
for g in hit:
    print('  OK   %s -> %s' % (g, guid_map[g]))
for g in miss:
    print('  MISS %s' % g)

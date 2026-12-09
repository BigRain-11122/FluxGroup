#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""COZY 天气包落地前的一次性判据探针（只读）。"""
import os
import re
import sys

ENGINE = r'D:\FluxGroup\silicon-earth\engine'
COZY = os.path.join(ENGINE, 'Assets', 'ThirdParty', 'VFX', 'MISC-049',
                    'Packages', 'com.distantlands.cozy.core')

ASMDEF_GUIDS = [
    'df380645f10b7bc4b97d4f5eb6303d95',
    'b3763d1fcf07dc949b5260d9806d3565',
    '15fc0a57446b3144c949da3e2b9737a9',
    'd60799ab2a985554ea1a39cd38695018',
    '0169ec9b0d8746d41bf129d2e8c3cebc',
    '825ad574da7360d4e8aea558f272972e',
    'c510c16908c8a1049a7de49d5448b92b',
    '0a4d98f57ae02944fbc90ee5a0ea62a2',
]


def walk_files(root, exts):
    for dp, _ds, fs in os.walk(root):
        for fn in fs:
            if fn.lower().endswith(exts):
                yield os.path.join(dp, fn)


def main():
    # 1) asmdef GUID 解析：在工程所有 .asmdef.meta 里找
    guid_map = {g: [] for g in ASMDEF_GUIDS}
    asmdef_count = 0
    for meta in walk_files(ENGINE, ('.asmdef.meta',)):
        asmdef_count += 1
        try:
            txt = open(meta, 'r', encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        m = re.search(r'guid:\s*([0-9a-fA-F]{32})', txt)
        if not m:
            continue
        g = m.group(1).lower()
        if g in guid_map:
            rel = os.path.relpath(meta, ENGINE)
            guid_map[g].append(rel)
    print('ASMMETA_SCANNED=%d' % asmdef_count)
    for g in ASMDEF_GUIDS:
        hits = guid_map[g]
        print('GUID %s -> %s' % (g, hits[0] if hits else 'MISSING'))

    # 2) shader include 依赖（Packages/... vs 相对）
    inc_all = {}
    hf_hits = []
    shaders = list(walk_files(os.path.join(COZY, 'Runtime', 'Shaders'), ('.shader',)))
    for sh in shaders:
        txt = open(sh, 'r', encoding='utf-8', errors='replace').read()
        for inc in re.findall(r'#include\s+"([^"]+)"', txt):
            inc_all[inc] = inc_all.get(inc, 0) + 1
        # 团结 HLSL 字面量后缀坑：数字后紧跟 h/f，如 1.0f / 0.5h
        for lm in re.finditer(r'(?<![A-Za-z0-9_])\d+\.\d+[hf]\b', txt):
            line = txt.count('\n', 0, lm.start()) + 1
            hf_hits.append('%s:%d:%s' % (os.path.basename(sh), line, lm.group(0)))
    print('SHADERS=%d INCLUDES_UNIQUE=%d HF_SUFFIX_HITS=%d' %
          (len(shaders), len(inc_all), len(hf_hits)))
    for inc, n in sorted(inc_all.items(), key=lambda x: -x[1])[:15]:
        print('  INC x%d %s' % (n, inc))
    for h in hf_hits[:10]:
        print('  HF ' + h)

    # 3) 脚本分类：Runtime / Editor / Samples
    cats = {'Runtime': 0, 'Editor': 0, 'Samples': 0, 'Other': 0}
    for cs in walk_files(COZY, ('.cs.bak',)):
        rel = os.path.relpath(cs, COZY).replace('\\', '/')
        if rel.startswith('Runtime/'):
            cats['Runtime'] += 1
        elif rel.startswith('Editor/'):
            cats['Editor'] += 1
        elif rel.startswith('Samples~/'):
            cats['Samples'] += 1
        else:
            cats['Other'] += 1
    print('CS_BAK Runtime=%d Editor=%d Samples=%d Other=%d' %
          (cats['Runtime'], cats['Editor'], cats['Samples'], cats['Other']))

    # 4) 包体量与 demo 占比
    total = demo = 0
    for f in walk_files(COZY, ()):
        try:
            sz = os.path.getsize(f)
        except OSError:
            continue
        total += sz
        if 'Samples~' in f.replace('\\', '/') or 'Demo' in f.replace('\\', '/'):
            demo += sz
    print('PKG_BYTES=%d DEMO_OR_SAMPLES_BYTES=%d (%.1f%%)' %
          (total, demo, 100.0 * demo / total if total else 0))

    # 5) manifest 依赖
    mf = os.path.join(ENGINE, 'Packages', 'manifest.json')
    txt = open(mf, 'r', encoding='utf-8', errors='replace').read()
    print('MANIFEST_PACKAGES=%d' % len(re.findall(r'"com\.', txt)))


if __name__ == '__main__':
    sys.exit(main())

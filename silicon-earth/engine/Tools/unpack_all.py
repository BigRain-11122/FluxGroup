#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 subsidiaries/cph4/tools/asset_import_list.tsv 把 unitypackage 解包重建到 Assets/_External/Vendor/ThirdParty。
幂等：目标已存在且非空则跳过（除非 --force）。支持分片并行。
用法: python unpack_all.py [--start N] [--end N] [--shard K] [--of M] [--force]
  --shard K --of M : 只处理 idx % M == K 的行（多进程并行）
"""
import os
import sys
import time
from unitypackage_unpack import unpack

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST = os.path.join(ROOT, 'Tools', 'asset_import_list.tsv')


def main():
    start, end, force = 0, 10**9, False
    shard, of = 0, 1
    args = sys.argv[1:]
    for i, a in enumerate(args):
        if a == '--start': start = int(args[i+1])
        elif a == '--end': end = int(args[i+1])
        elif a == '--shard': shard = int(args[i+1])
        elif a == '--of': of = int(args[i+1])
        elif a == '--force': force = True
    rows = []
    with open(LIST, encoding='utf-8') as f:
        for line in f:
            if line.startswith('#') or not line.strip(): continue
            c = line.rstrip('\n').split('\t')
            if len(c) >= 5: rows.append(c)
    report = []
    ok = skipped = failed = 0
    t0 = time.time()
    for idx, c in enumerate(rows):
        if idx < start or idx >= end: continue
        if idx % of != shard: continue
        rid, category, name, pkg = c[0], c[1], c[2], c[3]
        prefix = 'Assets/_External/Vendor/ThirdParty/' + category + '/' + rid
        target = os.path.join(ROOT, prefix.replace('/', os.sep))
        if os.path.isdir(target) and any(os.scandir(target)) and not force:
            skipped += 1
            report.append('SKIP\t%s\t%s (exists)' % (rid, name))
            continue
        if not os.path.exists(pkg):
            failed += 1
            report.append('MISSING\t%s\t%s' % (rid, pkg))
            continue
        try:
            res = unpack(pkg, ROOT, prefix)
            ok += 1
            report.append('OK\t%s\t%s\t%s' % (rid, name, res))
        except Exception as e:
            failed += 1
            report.append('FAIL\t%s\t%s\t%s' % (rid, name, e))
        print('[%d/%d] %s %s' % (idx+1, len(rows), rid, name), flush=True)
    tag = 'shard%dof%d' % (shard, of)
    log = os.path.join(ROOT, 'Logs', 'unpack-all-%s.log' % tag)
    os.makedirs(os.path.dirname(log), exist_ok=True)
    with open(log, 'w', encoding='utf-8') as f:
        f.write('\n'.join(report))
    print('DONE shard=%d/%d ok=%d skipped=%d failed=%d sec=%.0f report=%s' % (
        shard, of, ok, skipped, failed, time.time()-t0, log), flush=True)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())

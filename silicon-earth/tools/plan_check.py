#!/usr/bin/env python3
"""plan_check.py - 校验 PLAN.json（并行分区）与模块实况是否自洽。

只读不写。退出码：0 全绿；1 有告警；2 有错误（必须修）。

校验项：
  1. PLAN 覆盖且只覆盖 modules/m-*/ 实际存在的模块
  2. 同一个模块不得出现两次
  3. 未退役模块必须有 owner；退役模块必须 owner=null 且不得有 writes
  4. 同一分区内所有模块属于同一个 owner
  5. 不同分区的写集不得相交（前缀相同即视为相交）
  6. 每个分区引用的模块必须存在

用法：python tools/plan_check.py
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN = os.path.join(ROOT, 'PLAN.json')
MODDIR = os.path.join(ROOT, 'modules')

errors = []
warns = []


def load_plan():
    with open(PLAN, encoding='utf-8') as f:
        return json.load(f)


def load_modules():
    out = {}
    for md in sorted(glob.glob(os.path.join(MODDIR, 'm-*', 'module.json'))):
        mid = os.path.basename(os.path.dirname(md))
        try:
            with open(md, encoding='utf-8') as f:
                meta = json.load(f)
        except Exception as e:                                    # noqa: BLE001
            errors.append('%s: module.json 解析失败 %s' % (mid, e))
            continue
        out[mid] = {
            'status': meta.get('status'),
            'writes': [w.replace('\\', '/') for w in (meta.get('writes') or [])],
        }
    return out


def overlap(a, b):
    a = a.rstrip('/')
    b = b.rstrip('/')
    return a == b or a.startswith(b + '/') or b.startswith(a + '/')


def main():
    if not os.path.exists(PLAN):
        print('缺少 PLAN.json')
        return 2
    plan = load_plan()
    mods = load_modules()

    parcels = {p['id']: p for p in plan.get('parcels', [])}
    rows = plan.get('modules', [])

    seen = {}
    for r in rows:
        mid = r.get('id')
        if mid in seen:
            errors.append('模块重复登记：%s' % mid)
        seen[mid] = r
        if mid not in mods:
            errors.append('PLAN 登记了不存在的模块：%s' % mid)
        if r.get('parcel') not in parcels:
            errors.append('%s 的分区不存在：%s' % (mid, r.get('parcel')))

    for mid in mods:
        if mid not in seen:
            errors.append('模块没进 PLAN：%s' % mid)

    # 3 退役 / owner
    for mid, r in seen.items():
        retired = bool(r.get('retired'))
        owner = r.get('owner')
        if retired:
            if owner:
                errors.append('退役模块不该有 owner：%s' % mid)
            writes = mods.get(mid, {}).get('writes') or []
            if writes:
                warns.append('退役模块仍有 writes 声明：%s -> %s' % (mid, writes))
        else:
            if not owner:
                errors.append('在役模块没有 owner：%s' % mid)

    # 4 同一分区同一 owner
    by_parcel = {}
    for mid, r in seen.items():
        if r.get('retired'):
            continue
        by_parcel.setdefault(r.get('parcel'), set()).add(r.get('owner'))
    for pid, owners in by_parcel.items():
        if len(owners) > 1:
            errors.append('分区 %s 内有多个 owner：%s（同分区必须一人）' % (pid, sorted(owners)))

    # 5 跨分区写集不相交
    live = [(mid, r) for mid, r in seen.items() if not r.get('retired')]
    for i in range(len(live)):
        for j in range(i + 1, len(live)):
            a_id, a = live[i]
            b_id, b = live[j]
            if a.get('parcel') == b.get('parcel'):
                continue
            for wa in mods.get(a_id, {}).get('writes') or []:
                for wb in mods.get(b_id, {}).get('writes') or []:
                    if overlap(wa, wb):
                        errors.append('跨分区写集相交：%s(%s) 与 %s(%s) 都写 %s / %s'
                                      % (a_id, a.get('parcel'), b_id, b.get('parcel'), wa, wb))

    # 汇总
    print('模块数=%d  PLAN 登记=%d  分区=%d' % (len(mods), len(seen), len(parcels)))
    for w in warns:
        print('[WARN]  ' + w)
    for e in errors:
        print('[ERROR] ' + e)
    if errors:
        print('结论：不通过（%d 错 / %d 警）' % (len(errors), len(warns)))
        return 2
    if warns:
        print('结论：通过但有告警（%d）' % len(warns))
        return 1
    print('结论：通过')
    return 0


if __name__ == '__main__':
    sys.exit(main())

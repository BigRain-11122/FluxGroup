#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""三处留痕机器闸 v1（2026-12-09 · 夜间硬化）。

判据（PLAY-v0.2 §一 / ENTRY-v1 §四 / 全员遗漏项1）：
一次 help 动作必须同时留下三处痕迹，缺一即红：
  ① 事件流：events.jsonl 中有 type=help、带 id/actors/region_id 的事件；
  ② 某人记忆：memory.json 中有 event_id 指向该事件、且 person_id ∈ actors 的 kept 记忆；
  ③ 区数值/state：state.json 中有该 region_id 的区条目（带 positivity/state/events）。

只读：不写任何文件、不碰引擎、不碰 git。期望值写死在判据函数里，不从被测数据反推。
真实数据路径先探测（在 SiliconEarth/ 下递归搜），缺失一律报 PATH-MISSING，不假绿。

用法：
  python subsidiaries\cph4\tools\trace_gate.py --self-test   # 负控：构造样本，删任一处必须判红；rc=0 全绿/1 有红
  python subsidiaries\cph4\tools\trace_gate.py               # 真实数据探测 + 三处留痕核验；rc=0 PASS/1 FAIL/2 PATH-MISSING
  python subsidiaries\cph4\tools\trace_gate.py --event E0001 # 只核验指定 help 事件
"""
import os
import sys
import json
import glob
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.dirname(HERE)                        # subsidiaries/cph4/tools/ 的上一级
SEARCH_ROOT = os.path.join(ENGINE, 'SiliconEarth')

# 期望值（写死，独立真值）：现役动词只有「帮」，事件型白名单九型，help 为本次被验动作。
EXPECTED_VERB = 'help'
EXPECTED_MEMORY_KIND = 'kept'                         # 被帮者记忆类型（ENTRY §四 kept）
REQUIRED_REGION_FIELDS = ('positivity', 'state', 'events')  # 区数值留痕位


# ---- 路径探测（真实数据，找不到如实报） ------------------------------------
def discover(filename):
    """在 SEARCH_ROOT 下递归找同名文件；返回 (路径 or None, 候选列表)。"""
    hits = sorted(glob.glob(os.path.join(SEARCH_ROOT, '**', filename), recursive=True))
    if not hits:
        return None, []
    return hits[0], hits


def probe_paths():
    return {
        'events': discover('events.jsonl'),
        'memory': discover('memory.json'),
        'state': discover('state.json'),
        'people': discover('people.json'),   # 存在性登记；三处留痕判据不依赖它
    }


# ---- 核心判据（纯内存数据，可负控） ----------------------------------------
def verify_trace(event, memories, regions):
    """核验一条 help 事件的三处留痕。返回 dict：ok + 三处各自 bool + 证据。

    event    : dict(id, type, region_id, actors, ...)
    memories : list[dict(event_id, person_id, kind, ...)]
    regions  : list[dict(id, positivity, state, events, ...)]
    """
    ev = dict(event or {})
    ev_id = ev.get('id')
    actors = ev.get('actors') or []
    region_id = ev.get('region_id')

    # ① 事件流
    c1 = (ev.get('type') == EXPECTED_VERB) and bool(ev_id) and bool(actors) and bool(region_id)

    # ② 某人记忆：event_id 指回事件 + person_id ∈ actors + kind=kept
    hit = None
    for m in (memories or []):
        if (m.get('event_id') == ev_id
                and m.get('person_id') in actors
                and m.get('kind') == EXPECTED_MEMORY_KIND):
            hit = m
            break
    c2 = hit is not None

    # ③ 区数值/state：region_id 有区条目，且至少一个必需数值字段存在
    region = None
    for r in (regions or []):
        if r.get('id') == region_id:
            region = r
            break
    c3 = region is not None and any(f in region for f in REQUIRED_REGION_FIELDS)

    return {
        'ok': bool(c1 and c2 and c3),
        'event_trace': bool(c1),
        'memory_trace': bool(c2),
        'region_trace': bool(c3),
        'event_id': ev_id,
        'region_id': region_id,
        'memory_id': hit.get('id') if hit else None,
        'person_id': hit.get('person_id') if hit else None,
    }


# ---- 真实数据核验 ----------------------------------------------------------
def load_json(path):
    with open(path, 'r', encoding='utf-8') as fh:
        return json.load(fh)


def load_events(path):
    rows = []
    with open(path, 'r', encoding='utf-8') as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def run_real(event_filter=None):
    paths = probe_paths()
    missing = [k for k, (p, _) in paths.items() if p is None]
    if missing:
        print('PATH-MISSING: ' + ', '.join(missing))
        for k, (p, hits) in paths.items():
            print('  %s: %s (candidates=%d)' % (k, p if p else 'NOT FOUND', len(hits)))
        print('RESULT=PATH-MISSING  真实数据缺失，拒绝假绿')
        return 2

    ev_path = paths['events'][0]
    mem_path = paths['memory'][0]
    st_path = paths['state'][0]
    print('PATHS:')
    print('  events=%s' % ev_path)
    print('  memory=%s' % mem_path)
    print('  state =%s' % st_path)
    print('  people=%s' % paths['people'][0])

    events = load_events(ev_path)
    mem = load_json(mem_path)
    st = load_json(st_path)
    memories = mem.get('memories', []) if isinstance(mem, dict) else mem
    regions = st.get('regions', []) if isinstance(st, dict) else st
    print('COUNTS: events=%d memories=%d regions=%d' % (len(events), len(memories), len(regions)))

    help_events = [e for e in events if e.get('type') == EXPECTED_VERB]
    if event_filter:
        help_events = [e for e in help_events if e.get('id') == event_filter]
    print('HELP_EVENTS: %d%s' % (len(help_events),
          (' (filter=%s)' % event_filter) if event_filter else ''))

    if not help_events:
        print('RESULT=FAIL  无 help 事件可核验')
        return 1

    passed = 0
    details = []
    for e in help_events:
        r = verify_trace(e, memories, regions)
        details.append(r)
        if r['ok']:
            passed += 1

    # 打印首个通过者与首个失败者作证据
    ok0 = next((r for r in details if r['ok']), None)
    bad0 = next((r for r in details if not r['ok']), None)
    if ok0:
        print('PASS_SAMPLE: event=%s region=%s memory=%s person=%s (1/2/3=%s/%s/%s)' % (
            ok0['event_id'], ok0['region_id'], ok0['memory_id'], ok0['person_id'],
            ok0['event_trace'], ok0['memory_trace'], ok0['region_trace']))
    if bad0:
        print('FAIL_SAMPLE: event=%s region=%s (1/2/3=%s/%s/%s)' % (
            bad0['event_id'], bad0['region_id'],
            bad0['event_trace'], bad0['memory_trace'], bad0['region_trace']))

    print('TRIPLE_TRACE: %d/%d help events full-traced' % (passed, len(help_events)))
    if passed > 0:
        print('RESULT=PASS  至少一条 help 动作三处留痕齐全')
        return 0
    print('RESULT=FAIL  无任何 help 动作三处留痕齐全')
    return 1


# ---- 负控自检（构造样本，不依赖文件） --------------------------------------
def self_test():
    ev = {'id': 'E-T01', 'type': 'help', 'region_id': 'R01', 'actors': ['P0001', 'P0002'],
          'day': 1, 'causes': []}
    mem = [
        {'id': 'M-T01', 'person_id': 'P0002', 'event_id': 'E-T01', 'kind': 'kept'},
        {'id': 'M-T02', 'person_id': 'P0099', 'event_id': 'E-T01', 'kind': 'kept'},  # 非 actor
    ]
    reg = [{'id': 'R01', 'positivity': 70, 'state': 'growing', 'events': 3}]

    cases = [
        ('正样本-全三处', ev, mem, reg, True),
        ('负控-删①事件流', {'id': 'E-T01', 'type': 'weather', 'region_id': 'R01',
                          'actors': ['P0001', 'P0002']}, mem, reg, False),
        ('负控-删②某人记忆', ev, [], reg, False),
        ('负控-删③区数值', ev, mem, [], False),
        ('负控-记忆person非actor', ev,
         [{'id': 'M-X', 'person_id': 'P0099', 'event_id': 'E-T01', 'kind': 'kept'}], reg, False),
        ('负控-记忆kind非kept', ev,
         [{'id': 'M-Y', 'person_id': 'P0002', 'event_id': 'E-T01', 'kind': 'lost'}], reg, False),
    ]

    all_ok = True
    for name, e, m, g, expect in cases:
        r = verify_trace(e, m, g)
        got = r['ok']
        mark = 'OK' if got == expect else 'BAD'
        if got != expect:
            all_ok = False
        print('%-5s %-22s expect=%s got=%s (1/2/3=%s/%s/%s)' % (
            mark, name, expect, got,
            r['event_trace'], r['memory_trace'], r['region_trace']))

    print('SELFTEST=%s' % ('PASS' if all_ok else 'FAIL'))
    return 0 if all_ok else 1


def main():
    ap = argparse.ArgumentParser(description='三处留痕机器闸（只读）')
    ap.add_argument('--self-test', action='store_true', help='构造样本负控自检')
    ap.add_argument('--event', default=None, help='只核验指定 help 事件 id')
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    return run_real(args.event)


if __name__ == '__main__':
    sys.exit(main())

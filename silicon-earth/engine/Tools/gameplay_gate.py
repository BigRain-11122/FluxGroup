#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""玩法闭环闸 v1（2026-12-08）：证明「资产全覆盖 / 规格自洽 / 三切片可产出」。

只读检查，不写任何文件。判据期望值全部在本文件写死，绝不从被测文件反推。
被测规格尚未落盘时（另一席在写）对应闸优雅 SKIP 并标注，不伪装成 PASS。

用法：
  python subsidiaries\cph4\tools\gameplay_gate.py            # 全闸；rc=0 通过 / 1 有硬伤
  python subsidiaries\cph4\tools\gameplay_gate.py --self-test # 只跑负控（假「金币」动词必须判红）
"""
import os
import re
import sys
import json

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.dirname(HERE)                       # subsidiaries/cph4/tools/ 的上一级
AD_ROOT = os.path.join(ENGINE, 'Assets', '_Reference', 'POLYGON')
DESIGN = os.path.join(ENGINE, 'SiliconEarth', 'DESIGN',
                      'POLYGON-FACTIONS-PLAY-v1.md')
SPEC = os.path.join(ENGINE, 'SiliconEarth', 'DESIGN', 'spec',
                    'gameplay-systems-spec-v1.json')

# ---- 写死的期望值（独立真值，禁止取自被测文件） -------------------------
EXPECTED_AD = tuple('AD-%03d' % i for i in range(1, 49))          # 48 套
ALLOWED_VERBS = ('帮', '问', '记', '建')
ALLOWED_ECONOMY = ('记忆', '关系', '算力')
# 引擎现行事件白名单：m-w2-clock/tools/drift_1000.py 的 TYPES 与
# m-p1-resident/tests/harness.py 的 EVENT_TYPES（两处一致，九型）
ALLOWED_EVENTS = ('build', 'help', 'teach', 'repair', 'gather',
                  'weather', 'blackout', 'slip', 'breach')
SLICE_IDS = ('A', 'B', 'C')
FACTIONS = ('协议方', '产能方', '资本方', '法规方', '能量方',
            '无主', '封锁区', '边境帮派', '裂谷派系')
SHARED_POOL_MARK = '通用/事件资产'
AD_RE = re.compile(r'AD-\d{3}')
SPLIT_RE = re.compile(r'[/,，、;；\s]+')
MISSING = object()

# 规格字段别名：只认这些键（含 world_response 嵌套），缺键即 FAIL
F_VERB = ('allowed_verbs', 'verbs', 'verb', 'actions', 'action', '动词')
F_ECON = ('economies', 'allowed_economies', 'economy', 'economy_types',
          'resources', 'resource', 'currencies', '经济')
F_EVENT = ('event_types', 'events', 'event_type', 'events_used', '事件')
F_METRIC = ('metrics', 'indicators', 'kpi', '指标')
F_ACCEPT = ('acceptance_criteria', 'acceptance', 'accept_criteria',
            'criteria', '验收判据', '验收')
F_SLICE_ASSETS = ('polygon_assets', 'assets', 'asset_ids', 'ad_assets', '资产')
NESTED = ('world_response', 'response', 'world_response_data')

VERB_ALIAS = {'help': '帮', 'ask': '问', 'remember': '记',
              'record': '记', 'build': '建'}
ECON_ALIAS = {'memory': '记忆', 'relation': '关系',
              'relationship': '关系', 'compute': '算力',
              'compute_power': '算力'}


# ---- 通用工具 -----------------------------------------------------------
def first_field(obj, keys):
    for k in keys:
        if k in obj:
            return obj[k]
    return MISSING


def field(obj, keys):
    """先查顶层，再查 world_response 等嵌套节点。"""
    v = first_field(obj, keys)
    if v is not MISSING:
        return v
    for n in NESTED:
        sub = obj.get(n)
        if isinstance(sub, dict):
            v = first_field(sub, keys)
            if v is not MISSING:
                return v
    return MISSING


def tokens(value):
    """把字符串/列表/字典摊平成不可再分的 token；事件字典取 type/name/id。"""
    if value is None:
        return []
    if isinstance(value, str):
        return [x for x in SPLIT_RE.split(value.strip()) if x]
    if isinstance(value, dict):
        for k in ('type', 'name', 'id', 'event'):
            if k in value:
                return tokens(value[k])
        out = []
        for v in value.values():
            out.extend(tokens(v))
        return out
    if isinstance(value, (list, tuple, set)):
        out = []
        for v in value:
            out.extend(tokens(v))
        return out
    return [str(value)]


def norm(t, alias):
    t = str(t).strip()
    return alias.get(t.lower(), t) if t.lower() in alias else t


def extract_section(text, cn_num):
    """按 '## <中文序号> ' 取章节正文，到下一个 '## ' 或文末。"""
    m = re.search(r'(?ms)^##\s*' + re.escape(cn_num) + r'[^\n]*\n(.*?)(?=^##\s|\Z)', text)
    return m.group(1) if m else ''


def read_text(path):
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as f:
            return f.read()
    except OSError:
        return ''


def ad_dirs():
    try:
        names = os.listdir(AD_ROOT)
    except OSError:
        return set()
    return set(n for n in names
               if re.fullmatch(r'AD-\d{3}', n)
               and os.path.isdir(os.path.join(AD_ROOT, n)))


def has_asset_file(folder):
    """目录里至少有一个非 .meta 文件，防止空壳目录假绿。"""
    for dp, _ds, fs in os.walk(folder):
        for f in fs:
            if not f.lower().endswith('.meta'):
                return True
    return False


def slice_key(label, value):
    s = str(label or '')
    if not s and isinstance(value, dict):
        s = str(value.get('slice') or value.get('id') or value.get('name') or '')
    m = re.search(r'(?<![A-Z])([ABC])(?![A-Z])', s.upper())
    return m.group(1) if m else None


def systems_of(doc):
    """返回 (系统列表, 结构错误列表)；dict 形态按 key 补 id。"""
    errs = []
    if not isinstance(doc, dict):
        return [], [('structure', 'root_not_dict')]
    systems = doc.get('systems', doc.get('gameplay_systems'))
    if isinstance(systems, dict):
        items = []
        for k, v in systems.items():
            if isinstance(v, dict):
                d = dict(v)
                d.setdefault('id', k)
                items.append(d)
            else:
                errs.append(('structure', 'system_%s_not_dict' % k))
    elif isinstance(systems, list):
        items = systems
    else:
        return [], [('structure', 'systems_missing_or_bad_type')]
    if not items:
        errs.append(('structure', 'systems_empty'))
    return items, errs


# ---- 规格校验（负控复用同一个函数，确保负控真的测到判据） ----------------
def validate_systems(doc):
    """返回 [(错误码, 说明), ...]；空列表表示规格自洽。"""
    items, errs = systems_of(doc)
    for idx, s in enumerate(items):
        if not isinstance(s, dict):
            errs.append(('structure', 'system_%d_not_dict' % idx))
            continue
        label = str(s.get('id') or s.get('name') or ('#%d' % idx))

        v = field(s, F_VERB)
        if v is MISSING:
            errs.append(('verb', label + ':missing_field'))
        else:
            vs = [norm(t, VERB_ALIAS) for t in tokens(v)]
            vs = [t for t in vs if t]
            if not vs:
                errs.append(('verb', label + ':empty'))
            bad = [t for t in vs if t not in ALLOWED_VERBS]
            if bad:
                errs.append(('verb', label + ':' + '/'.join(bad)))

        v = field(s, F_ECON)                      # 只查「只含」，空集合不额外判红
        if v is not MISSING:
            es = [norm(t, ECON_ALIAS) for t in tokens(v)]
            bad = [t for t in es if t and t not in ALLOWED_ECONOMY]
            if bad:
                errs.append(('economy', label + ':' + '/'.join(bad)))

        v = field(s, F_EVENT)
        if v is not MISSING:
            bad = [t for t in tokens(v) if t not in ALLOWED_EVENTS]
            if bad:
                errs.append(('event', label + ':' + '/'.join(bad)))

        v = field(s, F_METRIC)
        if v is MISSING or not tokens(v):
            errs.append(('metrics', label + ':empty_or_missing'))

        v = field(s, F_ACCEPT)
        if v is MISSING or not tokens(v):
            errs.append(('acceptance', label + ':empty_or_missing'))
    return errs


def validate_contracts(doc):
    """顶层 contracts 自报的白名单也必须落在写死的引擎白名单内。"""
    if not isinstance(doc, dict):
        return [('contracts', 'root_not_dict')]
    c = doc.get('contracts')
    if c is MISSING or c is None:
        return [('contracts', 'missing')]
    if not isinstance(c, dict):
        return [('contracts', 'not_dict')]
    errs = []
    v = first_field(c, F_VERB)
    if isinstance(v, dict):
        v = first_field(v, ('allowed', 'allowed_verbs', 'verbs'))
    if v is MISSING or not tokens(v):
        errs.append(('contract_verb', 'empty_or_missing'))
    else:
        bad = [t for t in (norm(x, VERB_ALIAS) for x in tokens(v))
               if t not in ALLOWED_VERBS]
        if bad:
            errs.append(('contract_verb', '/'.join(bad)))
    v = first_field(c, F_ECON)
    if v is MISSING or not tokens(v):
        errs.append(('contract_economy', 'empty_or_missing'))
    else:
        bad = [t for t in (norm(x, ECON_ALIAS) for x in tokens(v))
               if t not in ALLOWED_ECONOMY]
        if bad:
            errs.append(('contract_economy', '/'.join(bad)))
    v = first_field(c, F_EVENT)
    if v is MISSING or not tokens(v):
        errs.append(('contract_event', 'empty_or_missing'))
    else:
        bad = [t for t in tokens(v) if t not in ALLOWED_EVENTS]
        if bad:
            errs.append(('contract_event', '/'.join(bad)))
    return errs


def slice_asset_ids(val):
    v = field(val, F_SLICE_ASSETS) if isinstance(val, dict) else MISSING
    if v is MISSING:
        v = val
    return sorted(set(AD_RE.findall(str(v))))


def validate_slices(doc, present):
    """三切片各有 >=1 个已知且落盘的 AD 资产（支持显式 slices 或 systems[].slice）。"""
    errs = []
    if not isinstance(doc, dict):
        return [('structure', 'root_not_dict')]
    groups = {}
    sl = doc.get('slices', doc.get('vertical_slices'))
    if isinstance(sl, dict):
        for label, val in sl.items():
            sid = slice_key(label, val)
            if sid:
                groups.setdefault(sid, []).append(val)
    elif isinstance(sl, list):
        for val in sl:
            sid = slice_key(None, val)
            if sid:
                groups.setdefault(sid, []).append(val)
    else:
        items, serr = systems_of(doc)
        errs.extend(serr)
        for s in items:
            if not isinstance(s, dict):
                continue
            sid = slice_key(str(s.get('slice') or s.get('slice_id') or ''), s)
            if sid:
                groups.setdefault(sid, []).append(s)

    for sid in SLICE_IDS:
        if sid not in groups:
            errs.append(('slice_' + sid, 'missing'))
            continue
        ids = sorted(set(a for val in groups[sid] for a in slice_asset_ids(val)))
        if not ids:
            errs.append(('slice_' + sid, 'no_ad_asset'))
            continue
        bad = [a for a in ids if a not in EXPECTED_AD or a not in present]
        if bad:
            errs.append(('slice_' + sid, 'bad_ad:' + '/'.join(bad)))
    return errs


def negative_control():
    """基线须合法；假系统（含 allowed_verbs=['金币']）必须被判红。"""
    base = {'id': 'S-NEG-BASE', 'verbs': ['帮'], 'economy': ['记忆'],
            'events': ['repair'], 'metrics': ['订单完成率'],
            'acceptance': ['居民来谢且 positivity 变化']}
    errs = validate_systems({'systems': [base]})
    if errs:
        return False, 'baseline_invalid:' + str(errs[:2])
    cases = [
        ('verb_金币', {'verbs': ['金币']}, 'verb', ()),
        ('allowed_verbs_金币', {'allowed_verbs': ['金币']}, 'verb', ()),
        ('economy_金币', {'economy': ['金币']}, 'economy', ()),
        ('event_gold', {'events': ['gold']}, 'event', ()),
        ('nested_event_gold',
         {'world_response': {'events': [{'type': 'gold'}]}}, 'event', ('events',)),
        ('metrics_empty', {'metrics': []}, 'metrics', ()),
        ('acceptance_empty', {'acceptance': []}, 'acceptance', ()),
    ]
    missed = []
    for name, patch, code, drop in cases:
        fake = dict(base)
        for k in drop:
            fake.pop(k, None)
        fake.update(patch)
        got = set(c for c, _m in validate_systems({'systems': [fake]}))
        if code not in got:
            missed.append(name + '(expected=' + code + ')')
    if missed:
        return False, 'not_detected:' + ','.join(missed)
    return True, '7/7 fake systems rejected; 金币 verb -> FAIL'


# ---- 闸体 ---------------------------------------------------------------
RESULTS = []


def emit(status, gate, detail):
    RESULTS.append(status)
    print('%s %s %s' % (status, gate, detail))


def check_design_assets():
    present = ad_dirs()
    missing = [a for a in EXPECTED_AD if a not in present]
    empty = [a for a in EXPECTED_AD if a in present
             and not has_asset_file(os.path.join(AD_ROOT, a))]
    ok = not missing and not empty
    emit('PASS' if ok else 'FAIL', 'G1_AD_ON_DISK',
         'dirs=%d/48 missing=%s empty=%s' % (len(present), missing, empty))
    return present


def check_mapping():
    text = read_text(DESIGN)
    sec = extract_section(text, '二')
    if not sec:
        emit('FAIL', 'G2_AD_MAPPING', 'design doc section 二 missing')
        return
    ids = set(AD_RE.findall(sec))
    missing = [a for a in EXPECTED_AD if a not in ids]
    # 归属：AD 必须出现在「九势力行」或「跨势力事件/底材池」小节里。
    shared = False
    unassigned = set()
    for line in sec.splitlines():
        if SHARED_POOL_MARK in line:
            shared = True
            continue
        line_ids = set(AD_RE.findall(line))
        if not line_ids:
            continue
        owned = shared or any(f in line for f in FACTIONS)
        if not owned:
            unassigned |= line_ids
    bad = sorted(set(missing) | unassigned)
    emit('PASS' if not bad else 'FAIL', 'G2_AD_MAPPING',
         'mapped=%d/48 missing=%s unassigned=%s' %
         (len(set(EXPECTED_AD) - set(missing)), missing, sorted(unassigned)))


def check_slices_in_design(present):
    text = read_text(DESIGN)
    sec = extract_section(text, '四')
    parts = re.split(r'(?m)^###\s*切片\s*([ABC])(?![A-Z])', sec)
    slices = {}
    for i in range(1, len(parts) - 1, 2):
        slices[parts[i]] = parts[i + 1]
    problems = []
    for sid in SLICE_IDS:
        body = slices.get(sid)
        if body is None:
            problems.append(sid + ':missing')
            continue
        ids = sorted(set(AD_RE.findall(body)))
        if not ids:
            problems.append(sid + ':no_ad_asset')
            continue
        bad = [a for a in ids if a not in EXPECTED_AD or a not in present]
        if bad:
            problems.append(sid + ':bad_ad=' + '/'.join(bad))
    emit('PASS' if not problems else 'FAIL', 'G3_SLICES_DESIGN',
         'A/B/C each>=1 AD; problems=%s' % problems)


SPEC_GATES = ('G4_SPEC_JSON', 'G5A_VERBS', 'G5B_ECONOMY', 'G5C_EVENTS',
              'G5D_METRICS', 'G5E_ACCEPTANCE', 'G5F_STRUCTURE',
              'G5G_SLICES_SPEC', 'G5H_CONTRACTS')


def main():
    self_test = '--self-test' in sys.argv

    if self_test:
        ok, detail = negative_control()
        emit('PASS' if ok else 'FAIL', 'G6_NEG_CONTROL', detail)
    else:
        present = check_design_assets()
        check_mapping()
        check_slices_in_design(present)

        # 规格文件可能尚未落盘（另一席在写）：只跳过规格闸，不判绿。
        spec = None
        skip_reason = ''
        try:
            with open(SPEC, 'r', encoding='utf-8') as f:
                spec = json.load(f)
        except FileNotFoundError:
            skip_reason = 'spec not written yet'
        except Exception as e:
            emit('FAIL', 'G4_SPEC_JSON', 'load_error:%s' % e)

        if spec is not None:
            emit('PASS', 'G4_SPEC_JSON', 'json.load OK: ' + os.path.basename(SPEC))
            codes = {}
            for c, m in validate_systems(spec):
                codes.setdefault(c, []).append(m)
            for gate, code in (('G5A_VERBS', 'verb'),
                               ('G5B_ECONOMY', 'economy'),
                               ('G5C_EVENTS', 'event'),
                               ('G5D_METRICS', 'metrics'),
                               ('G5E_ACCEPTANCE', 'acceptance'),
                               ('G5F_STRUCTURE', 'structure')):
                hits = codes.get(code, [])
                emit('PASS' if not hits else 'FAIL', gate,
                     'violations=%d %s' % (len(hits), hits[:6]))
            serr = validate_slices(spec, present)
            emit('PASS' if not serr else 'FAIL', 'G5G_SLICES_SPEC',
                 'A/B/C each>=1 AD; violations=%s' % serr)
            cerr = validate_contracts(spec)
            codes_c = {}
            for c, m in cerr:
                codes_c.setdefault(c, []).append(m)
            emit('PASS' if not cerr else 'FAIL', 'G5H_CONTRACTS',
                 'violations=%d %s' % (len(cerr), cerr[:6]))
        elif skip_reason:
            for gate in SPEC_GATES:
                emit('SKIP', gate, skip_reason)

        ok, detail = negative_control()
        emit('PASS' if ok else 'FAIL', 'G6_NEG_CONTROL', detail)

    npass = RESULTS.count('PASS')
    nfail = RESULTS.count('FAIL')
    nskip = RESULTS.count('SKIP')
    verdict = 'FAIL' if nfail else ('PASS_WITH_SKIPS' if nskip else 'PASS')
    print('SUMMARY PASS=%d FAIL=%d SKIP=%d' % (npass, nfail, nskip))
    print('VERDICT=%s' % verdict)
    return 1 if nfail else 0


if __name__ == '__main__':
    sys.exit(main())

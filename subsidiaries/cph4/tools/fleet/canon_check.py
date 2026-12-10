#!/usr/bin/env python3
"""canon_check.py - 正典机检：覆盖 / 结构 / 时效 / 教训落点 / 索引一致。

只读。退出码 0 全绿 / 1 告警（过期或待落点）/ 2 错误（缺文件缺节）。

用法：python subsidiaries/cph4/tools/fleet/canon_check.py
"""
import json
import os
import sys
import time

def _fg_root():
    """仓库根：向上找 .git（2026-12-09 两条线重排后不再数点点）。"""
    import subprocess as _s
    try:
        o = _s.run(["git", "rev-parse", "--show-toplevel"],
                   cwd=os.path.dirname(os.path.abspath(__file__)),
                   capture_output=True, text=True)
        if o.returncode == 0 and o.stdout.strip():
            return o.stdout.strip().replace("/", os.sep)
    except Exception:
        pass
    return os.path.dirname(os.path.abspath(__file__))
ROOT = _fg_root()
CANON = os.path.join(ROOT, 'cph4', 'canon')
LINES = os.path.join(ROOT, 'cph4', 'fleet', 'LINES-v1.json')
SECTIONS = ['## 一、定位', '## 二、现状', '## 三、规则与契约指针',
            '## 四、经验与教训', '## 五、待决与下一步', '## 六、复核']

# 预算（超过即告警，不许正典膨胀）
BUDGET_LINE = 80        # 每份分正典行数上限
BUDGET_MASTER = 160     # 总正典行数上限
BUDGET_LESSONS = 400    # 教训台账行数上限（超了要按年归档）
BUDGET_TOTAL = 40       # 正典目录文件数上限（11 线 + 总典 + 索引 + 台账 + 余量）

errors = []
warns = []


def load_json(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def parse_review(text):
    """从分正典里取 下次复核 日期。"""
    for ln in text.splitlines():
        if '下次复核' in ln and '|' in ln:
            cells = [c.strip() for c in ln.strip().strip('|').split('|')]
            for c in cells:
                if c.count('-') == 2 and c[:2] == '20':
                    return c
    return None


def main():
    if not os.path.isdir(CANON):
        print('缺少 subsidiaries/cph4/canon/')
        return 2
    if not os.path.exists(LINES):
        print('缺少 LINES-v1.json')
        return 2

    lanes = load_json(LINES).get('lanes', [])
    idx_path = os.path.join(CANON, 'INDEX.json')
    index = load_json(idx_path) if os.path.exists(idx_path) else {'lines': []}
    idx_by_id = {x['id']: x for x in index.get('lines', [])}

    today = time.strftime('%Y-%m-%d')
    checked = 0

    for lane in lanes:
        lid = lane['id']
        entry = idx_by_id.get(lid)
        if not entry:
            errors.append('%s 在 canon/INDEX.json 里没有条目' % lid)
            continue
        rel = entry['canon']
        p = os.path.join(ROOT, rel.replace('/', os.sep))
        if not os.path.exists(p):
            errors.append('%s 的分正典不存在：%s' % (lid, rel))
            continue
        with open(p, encoding='utf-8') as f:
            text = f.read()
        checked += 1
        nline = len(text.splitlines())
        if nline > BUDGET_LINE:
            warns.append('%s 有 %d 行，超过正典上限 %d 行（正典只写结论，细节外移）'
                         % (rel, nline, BUDGET_LINE))
        for sec in SECTIONS:
            if sec not in text:
                errors.append('%s 缺章节：%s' % (rel, sec))
        rb = parse_review(text)
        if not rb:
            warns.append('%s 没写下次复核日期' % rel)
        elif rb < today:
            warns.append('%s 已过期（%s）' % (rel, rb))

    # 教训台账
    lessons = os.path.join(CANON, 'LESSONS.jsonl')
    total = 0
    pending = []
    if os.path.exists(lessons):
        with open(lessons, encoding='utf-8') as f:
            for i, ln in enumerate(f, 1):
                ln = ln.strip()
                if not ln:
                    continue
                total += 1
                try:
                    rec = json.loads(ln)
                except Exception:                                  # noqa: BLE001
                    errors.append('LESSONS.jsonl 第 %d 行不是合法 JSON' % i)
                    continue
                for k in ('t', 'line', 'symptom', 'root', 'landed'):
                    if not rec.get(k):
                        errors.append('LESSONS.jsonl 第 %d 行缺字段 %s' % (i, k))
                if rec.get('landed') in ('待落点', 'TBD', '-'):
                    pending.append('%s %s: %s' % (rec.get('t'), rec.get('line'), rec.get('symptom', '')[:40]))
    else:
        warns.append('没有 LESSONS.jsonl')

    # 预算：总典 / 台账 / 件数
    master = os.path.join(CANON, 'MASTER.md')
    if os.path.exists(master):
        n = len(open(master, encoding='utf-8').read().splitlines())
        if n > BUDGET_MASTER:
            warns.append('MASTER.md 有 %d 行，超过上限 %d 行' % (n, BUDGET_MASTER))
    nfiles = len([x for x in os.listdir(CANON) if os.path.isfile(os.path.join(CANON, x))])
    if nfiles > BUDGET_TOTAL:
        warns.append('subsidiaries/cph4/canon 有 %d 个文件，超过上限 %d（正典不许膨胀，新线先砍旧线）'
                     % (nfiles, BUDGET_TOTAL))
    if total > BUDGET_LESSONS:
        warns.append('LESSONS.jsonl 有 %d 条，超过 %d（按年归档到 canon/archive/）'
                     % (total, BUDGET_LESSONS))

    # 索引里多余的条目
    lane_ids = {l['id'] for l in lanes}
    for x in index.get('lines', []):
        if x['id'] not in lane_ids:
            warns.append('INDEX.json 有 LINES 里不存在的线：%s' % x['id'])

    print('条线=%d  已检正典=%d  教训=%d  待落点=%d' % (len(lanes), checked, total, len(pending)))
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

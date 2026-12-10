#!/usr/bin/env python3
"""lines_check.py - 条线册机检：路径不得重叠、顶层不得无主、循环必须登记。

只读。退出码 0 全绿 / 1 告警 / 2 错误。

校验：
  1 lanes 的有效路径之间不得重叠（nesting 必须用 exclude 显式挖掉）
  2 顶层每个目录/文件都能归到恰好一条线（按最深有效前缀）
  3 每条线必须有 owner；非本地区必须有 publisher
  4 一个循环只能属于一条线

用法：python subsidiaries/cph4/tools/fleet/lines_check.py
"""
import json
import os
import sys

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
SPEC = os.path.join(ROOT, 'cph4', 'fleet', 'LINES-v1.json')

errors = []
warns = []


def norm(p):
    p = p.replace('\\', '/')
    if p == '<root>':
        return p
    return p.rstrip('/') + '/'


def under(path, prefix):
    return path == prefix or path.startswith(prefix)


def covered(lane, path):
    """path 是否由该线认领：命中某条 paths，且不被该线 exclude 挖掉。"""
    if path == '<root>':
        return '<root>' in [norm(p) for p in lane.get('paths', [])]
    for p in lane.get('paths', []):
        q = norm(p)
        if q == '<root>':
            continue
        if under(path, q):
            for e in lane.get('exclude', []) or []:
                if under(path, norm(e)):
                    return False
            return True
    return False


def main():
    if not os.path.exists(SPEC):
        print('缺少 LINES-v1.json')
        return 2
    with open(SPEC, encoding='utf-8') as f:
        spec = json.load(f)

    lanes = spec.get('lanes', [])
    if not lanes:
        print('lanes 为空')
        return 2

    # 1 同一路径不得被两条线同时认领
    probes = set()
    for l in lanes:
        for p in l.get('paths', []):
            q = norm(p)
            if q != '<root>':
                probes.add(q)
        for e in l.get('exclude', []) or []:
            probes.add(norm(e))

    for path in sorted(probes):
        owners = [l['id'] for l in lanes if covered(l, path)]
        if len(owners) > 1:
            errors.append('路径 %s 被多条线同时认领：%s' % (path, owners))

    # 2 顶层归线
    def lane_of(path):
        best, best_len = None, -1
        for l in lanes:
            if not covered(l, path):
                continue
            span = max((len(norm(p)) for p in l['paths'] if norm(p) != '<root>' and under(path, norm(p))), default=0)
            if path == '<root>' and covered(l, '<root>'):
                span = 0
            if span > best_len:
                best, best_len = l['id'], span
        return best

    entries = [e.name for e in os.scandir(ROOT) if e.name != '.git']
    for name in sorted(entries):
        key = name + '/'
        if os.path.isfile(os.path.join(ROOT, name)):
            lid = lane_of('<root>')
        else:
            lid = lane_of(key)
        if lid is None:
            errors.append('顶层无主：%s（归到某条线，或登记为 root）' % name)

    # 3 owner / publisher
    for l in lanes:
        if not l.get('owner'):
            errors.append('%s 没有 owner' % l['id'])
        g = l.get('git') or {}
        if l.get('kind') != '本地' and not g.get('publisher'):
            warns.append('%s 没有登记 publisher' % l['id'])
        blob = str(g.get('publisher', '')) + str(g.get('repo', ''))
        if '待定' in blob or '伪备份' in blob:
            warns.append('%s 的仓库/推送者有问题：%s / %s' % (l['id'], g.get('repo'), g.get('publisher')))

    # 4 循环唯一
    seen = {}
    for l in lanes:
        for lp in l.get('loops', []) or []:
            if lp in seen:
                errors.append('循环 %s 同时登记在 %s 与 %s' % (lp, seen[lp], l['id']))
            seen[lp] = l['id']

    print('条线=%d  顶层项=%d  已登记循环=%d' % (len(lanes), len(entries), len(seen)))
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

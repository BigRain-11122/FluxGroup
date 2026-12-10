#!/usr/bin/env python3
"""subrepo_probe.py - 子仓巡检：脏文件 / 未推送 / 伪远程。

背景：2026-12-02 实测，主仓 git status 全干净，但 silicon-earth/life/BigLife 已与远端分叉
（领先 1277 / 落后 27955），GimmeAll 的 origin 是同盘本地路径（伪备份）。
主仓干净 != 子仓干净，所以必须单独探。

用法：python subsidiaries/cph4/tools/fleet/subrepo_probe.py [--fetch] [--write]
  --fetch  先 fetch（慢，能拿到真实 behind 数）
  --write  把结果写到 subsidiaries/cph4/fleet/SUBREPO-STATUS.md

退出码：0 全绿 / 1 有告警 / 2 有错误（未推送>0 或伪远程）
"""
import argparse
import os
import subprocess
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

# 自有子仓（第三方 vendor 不在此列）
REPOS = [
    ('silicon-earth/life/BigLife', '居民域', 'main'),
    ('subsidiaries/domain/BigDomain', '商业化域', 'main'),
    ('subsidiaries/compute/BigCompute', '算力', 'main'),
    ('subsidiaries/quant/bigmoney', '量化', 'main'),
    ('subsidiaries/gaming/work/GimmeAll', '游戏', 'main'),
]


def git(repo, *args):
    p = subprocess.run(['git', '-C', repo, *args], capture_output=True,
                       text=True, encoding='utf-8', errors='replace')
    return p.returncode, (p.stdout or '').strip()


def is_local_remote(url):
    if not url:
        return True
    u = url.replace('\\', '/')
    if u.startswith('git@github.com:') or u.startswith('https://'):
        return False
    return bool(len(u) > 1 and u[1] == ':') or u.startswith('/') or u.startswith('.')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    rows = []
    errors = 0
    warns = 0

    for rel, lane, branch in REPOS:
        repo = os.path.join(ROOT, rel.replace('/', os.sep))
        if not os.path.isdir(os.path.join(repo, '.git')):
            rows.append((rel, lane, '-', '-', '-', 'MISSING'))
            errors += 1
            continue

        _, url = git(repo, 'config', '--get', 'remote.origin.url')
        _, dirty = git(repo, 'status', '--porcelain')
        dirty_n = len([x for x in dirty.splitlines() if x.strip()])

        ahead = '?'
        if a.fetch:
            git(repo, 'fetch', '--quiet', 'origin')
        rc, cnt = git(repo, 'rev-list', '--left-right', '--count',
                      'origin/%s...HEAD' % branch)
        if rc == 0 and cnt:
            parts = cnt.split()
            if len(parts) == 2:
                behind, ah = parts
                ahead = '+%s/-%s' % (ah, behind)

        local_remote = is_local_remote(url)
        flag = 'OK'
        if local_remote:
            flag = 'ERR:伪远程'
            errors += 1
        elif ahead.startswith('+') and ahead != '+0/-0':
            try:
                ah = int(ahead.split('/')[0][1:])
            except ValueError:
                ah = 0
            if ah > 0:
                flag = 'WARN:未推送'
                warns += 1

        rows.append((rel, lane, ahead, str(dirty_n), '本地' if local_remote else '远端', flag))

    w = [15, 10, 16, 6, 6, 14]
    print('%-*s %-*s %-*s %-*s %-*s %s' % (w[0], '仓库', w[1], '线', w[2],
                                           '未推送/落后', w[3], '脏', w[4], '远端', '判定'))
    for r in rows:
        print('%-*s %-*s %-*s %-*s %-*s %s' % (w[0], r[0], w[1], r[1], w[2], r[2],
                                               w[3], r[3], w[4], r[4], r[5]))

    if a.write:
        out = os.path.join(ROOT, 'cph4', 'fleet', 'SUBREPO-STATUS.md')
        lines = ['# 子仓巡检（%s）' % __import__('time').strftime('%Y-%m-%d %H:%M'), '',
                 '| 仓库 | 线 | 未推送/落后 | 脏文件 | 远端 | 判定 |', '|---|---|---|---|---|---|']
        for r in rows:
            lines.append('| `%s` | %s | %s | %s | %s | %s |' % r)
        lines.append('')
        lines.append('判据：伪远程 = 直接错；未推送 >0 = 告警（连续 3 天升级为错）。')
        with open(out, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
        print('\nwritten: %s' % out)

    print('\n错误=%d 告警=%d' % (errors, warns))
    return 2 if errors else (1 if warns else 0)


if __name__ == '__main__':
    sys.exit(main())

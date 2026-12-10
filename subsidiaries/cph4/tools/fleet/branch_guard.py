#!/usr/bin/env python3
"""branch_guard.py - 机队分支纪律机检。

只读。退出码 0 绿 / 1 警 / 2 错。

检查五项（判据见 subsidiaries/cph4/fleet/GIT-FLEET-MODEL-v1.md §七）：
  1 分支绑定：本机当前分支是否等于 FLEET-BRANCHES.json 里该机的分支
  2 落后：origin/main..HEAD 落后是否超过上限
  3 未推送：HEAD 领先自己远端分支的数量
  4 身份：全仓 email 去重数
  5 分支量：远端分支总数

用法：python subsidiaries/cph4/tools/fleet/branch_guard.py [--host <机器名>]
不传 --host 时按 hostname 自动匹配，匹配不到只报不判。
"""
import argparse
import json
import os
import socket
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
SPEC = os.path.join(ROOT, 'cph4', 'fleet', 'FLEET-BRANCHES.json')

errors = []
warns = []


def git(*args):
    p = subprocess.run(['git', '-C', ROOT, *args], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    return p.returncode, (p.stdout or '').strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default=None)
    ap.add_argument('--no-fetch', action='store_true')
    a = ap.parse_args()

    if not os.path.exists(SPEC):
        print('缺少 FLEET-BRANCHES.json')
        return 2
    spec = json.load(open(SPEC, encoding='utf-8'))
    limits = spec.get('limits', {})

    host = a.host or socket.gethostname()
    me = None
    for m in spec.get('machines', []):
        names = [m.get('node', ''), m.get('machine', '')] + list(m.get('hosts', []) or [])
        if any(n and n.lower() in host.lower() for n in names):
            me = m
            break

    if not a.no_fetch:
        git('fetch', '--quiet', 'origin')

    rc, cur = git('branch', '--show-current')
    print('机器=%s  绑定分支=%s  当前分支=%s' % (
        (me['machine'] if me else '未知(' + host + ')'), (me['branch'] if me else '?'), cur or '(detached)'))

    if me and cur and cur != me['branch']:
        errors.append('分支漂移：本机应停在 %s，实际在 %s（禁自动切换，人工确认后切回）'
                      % (me['branch'], cur))

    rc, cnt = git('rev-list', '--left-right', '--count', 'origin/main...HEAD')
    if rc == 0 and cnt:
        behind, ahead = [int(x) for x in cnt.split()]
        print('vs origin/main: 落后 %d / 领先 %d' % (behind, ahead))
        if behind > limits.get('max_behind', 50):
            warns.append('落后 origin/main %d 个提交，超过 %d：该 rebase' % (behind, limits.get('max_behind', 50)))

    if cur:
        rc, cnt2 = git('rev-list', '--left-right', '--count', 'origin/%s...HEAD' % cur)
        if rc == 0 and cnt2:
            b2, a2 = [int(x) for x in cnt2.split()]
            if a2 > limits.get('max_unpushed', 0):
                errors.append('本分支 %d 个提交未推送：先 git push origin %s' % (a2, cur))

    rc, emails = git('log', '--format=%ae', '-n', '500')
    if rc == 0:
        uniq = sorted({e for e in emails.splitlines() if e})
        print('近 500 提交的 email 种类=%d' % len(uniq))
        if len(uniq) > limits.get('max_emails', 1):
            warns.append('身份不统一：出现 %d 种 email %s' % (len(uniq), uniq[:4]))

    rc, refs = git('ls-remote', '--heads', 'origin')
    if rc == 0:
        n = len([x for x in refs.splitlines() if x.strip()])
        print('远端分支数=%d' % n)
        if n > limits.get('max_remote_branches', 8):
            warns.append('远端分支 %d 条，超过 %d：该回收（先 bundle 再删）'
                         % (n, limits.get('max_remote_branches', 8)))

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

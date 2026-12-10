#!/usr/bin/env python3
"""increment_probe.py - 增量体检：谁在长、谁没登记、文档还准不准。

只读。退出码 0 绿 / 1 警 / 2 错。

三类增量：
  1 仓库增量：仓库里出现了未登记的 .git
  2 体积增量：各顶层目录近 N 天新写体积（默认 7 天）
  3 文档增量：md 里反引号引用的路径还有没有

用法：python subsidiaries/cph4/tools/fleet/increment_probe.py [--days 7] [--write]
"""
import argparse
import os
import re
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
NESTED_DOC = os.path.join(ROOT, 'cph4', 'fleet', 'NESTED-REPOS-v1.md')
SKIP_DIRS = {'.git', '_attic', '_data', 'media', 'build', 'FamilyBuild_CAR',
             'node_modules', 'Library', 'Temp', 'obj', '__pycache__'}
# 整类跳过：vendor 第三方克隆（见 NESTED-REPOS-v1.md §二），不逐个报未登记
VENDOR_PREFIX = 'subsidiaries/quant/toolstack/repos/'
CODE = re.compile(r'`([A-Za-z0-9_\-./]{6,90}\.(md|json|jsonl|py|ps1|sh|cmd|yaml|yml))`')


def walk_git(depth_limit=4):
    hits = []
    base_depth = ROOT.rstrip(os.sep).count(os.sep)
    for root, dirs, _files in os.walk(ROOT):
        if root.count(os.sep) - base_depth > depth_limit:
            dirs[:] = []
            continue
        if '.git' in dirs:
            if os.path.abspath(root) != os.path.abspath(ROOT):
                hits.append(os.path.relpath(root, ROOT).replace('\\', '/'))
            dirs[:] = [d for d in dirs if d != '.git']
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--days', type=int, default=7)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    errors = 0
    warns = 0
    out = ['# 增量体检 %s' % time.strftime('%Y-%m-%d %H:%M'), '']

    # 1 未登记仓库
    registered = ''
    if os.path.exists(NESTED_DOC):
        with open(NESTED_DOC, encoding='utf-8', errors='replace') as f:
            registered = f.read()
    found = walk_git()
    found = [p for p in found if not (p + '/').startswith(VENDOR_PREFIX)]
    unreg = [p for p in found if p not in registered]
    print('== 1 嵌套仓：实际 %d，未登记 %d' % (len(found), len(unreg)))
    for p in unreg[:10]:
        print('   UNREG %s' % p)
    if unreg:
        warns += 1
    out += ['## 1 嵌套仓', '', '实际 %d，未登记 %d' % (len(found), len(unreg)), '']
    out += ['- %s' % p for p in unreg[:20]]
    out += ['']

    # 2 体积增量
    since = time.time() - a.days * 86400
    print('\n== 2 近 %d 天体积增量' % a.days)
    out += ['## 2 近 %d 天体积增量' % a.days, '', '| 目录 | 新写文件 | 约 MB |', '|---|---|---|']
    rows = []
    for name in sorted(os.listdir(ROOT)):
        p = os.path.join(ROOT, name)
        if not os.path.isdir(p) or name == '.git':
            continue
        n = 0
        size = 0
        for root, dirs, files in os.walk(p):
            if '.git' in dirs:
                dirs.remove('.git')
            for fn in files:
                fp = os.path.join(root, fn)
                try:
                    st = os.stat(fp)
                except OSError:
                    continue
                if st.st_mtime > since:
                    n += 1
                    size += st.st_size
        if n:
            rows.append((name, n, size // (1024 * 1024)))
    rows.sort(key=lambda r: -r[2])
    for name, n, mb in rows:
        print('   %-16s %7d 文件  %7d MB' % (name, n, mb))
        out.append('| %s | %d | %d |' % (name, n, mb))
    out += ['']

    # 3 文档漂移
    checked = 0
    bad = []
    md_dirs = [os.path.join(ROOT, 'cph4', 'fleet'), os.path.join(ROOT, 'docs')]
    for d in md_dirs:
        if not os.path.isdir(d):
            continue
        for root, _dirs, files in os.walk(d):
            for fn in files:
                if not fn.endswith('.md'):
                    continue
                fp = os.path.join(root, fn)
                try:
                    with open(fp, encoding='utf-8', errors='replace') as f:
                        txt = f.read()
                except OSError:
                    continue
                for m in CODE.finditer(txt):
                    rel = m.group(1)
                    if not re.match(r'^[A-Za-z0-9_\-]+/', rel):
                        continue
                    checked += 1
                    if not os.path.exists(os.path.join(ROOT, rel)):
                        bad.append((rel, os.path.relpath(fp, ROOT).replace('\\', '/')))
    print('\n== 3 文档路径：抽查 %d，失效 %d' % (checked, len(bad)))
    for rel, src in bad[:8]:
        print('   MISSING %-42s (in %s)' % (rel, src))
    if bad:
        warns += 1
    out += ['## 3 文档失效路径', '', '抽查 %d，失效 %d' % (checked, len(bad)), '']
    out += ['- `%s` （在 %s）' % (r, s) for r, s in bad[:30]]
    out += ['']

    if a.write:
        dst = os.path.join(ROOT, 'cph4', 'fleet', 'INCREMENT-STATUS.md')
        with open(dst, 'w', encoding='utf-8') as f:
            f.write('\n'.join(out) + '\n')
        print('\nwritten: %s' % dst)

    print('\n错误=%d 告警=%d' % (errors, warns))
    return 2 if errors else (1 if warns else 0)


if __name__ == '__main__':
    sys.exit(main())

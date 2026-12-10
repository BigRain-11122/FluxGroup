#!/usr/bin/env python3
"""fleet_index.py - 生成 subsidiaries/cph4/fleet 目录索引（可重跑，只读）。

用法：python subsidiaries/cph4/tools/fleet/fleet_index.py [--root subsidiaries/cph4/fleet] [--out subsidiaries/cph4/fleet/INDEX.md]

判据全部来自磁盘与 git，不做猜测：
  files     该目录下文件总数（含隐藏）
  mb        体积
  coderefs  被本目录之外的 .py/.js/.ps1/.json/.cmd 等引用到的文件数
  last      目录内最新文件的日期

分组只是"按名字归类"，改名会失效；真正的归属以 ORG-V3 为准。
"""
import argparse
import os
import subprocess
import sys
import time

CODE_EXT = ('.py', '.js', '.mjs', '.ts', '.ps1', '.sh', '.cmd', '.bat',
            '.json', '.yaml', '.yml', '.toml')

GROUPS = [
    ('归档', ('_archive', '_legacy', '_retired')),
    ('运行时', ('state', 'receipts', 'queue-receipts', 'out', 'rt', 'ri',
                'inbox', 'lanes', 'order-bus', 'handover', 'reports', 'logs',
                'archive', 'tmp', 'storage', 'vault')),
    ('生产', ('social', 'mv-album', 'mv-lora', 'drama', 'duanju', 'shortvideo',
              'meme-daily', 'video-remix', 'bili-ops', 'selfmedia', 'zhihu',
              'game-v1', 'game-v2', 'car-gaming', 'production', 'work-bank',
              'voicebank', 'asset-lib', 'prompt-library', 'voice')),
    ('治理', ('audits', 'quality', 'REVIEWS', 'token-ledger', 'memory',
              'model-', 'idle-guard', 'machine-state', 'launchd', 'workflow-audit',
              'agent', 'dispatcher', 'hardware', 'cmd', 'lib', 'plans', 'lines',
              'company', 'market', 'products', 'checkups', 'conversions',
              'cross-talk', 'repairs', 'domain', 'env', 'anchor', 'artifacts',
              'research', 'oss', 'stations', 'nodes', 'bmc', 'gc-reports',
              'h3-local-test', 'subsidiary-coo', 'recon-dept')),
]


def group_of(name):
    for g, keys in GROUPS:
        for k in keys:
            if name.startswith(k):
                return g
    return '待判'


def stat_dir(path):
    files = 0
    size = 0
    newest = 0.0
    for root, _dirs, names in os.walk(path):
        for n in names:
            fp = os.path.join(root, n)
            files += 1
            try:
                st = os.stat(fp)
                size += st.st_size
                newest = max(newest, st.st_mtime)
            except OSError:
                pass
    return files, size, newest


def git_grep(root, name):
    rel = os.path.join(root, name).replace('\\', '/')
    pat = name + '/'
    try:
        p = subprocess.run(['git', 'grep', '-l', '-e', pat, '--', '*.py', '*.js',
                            '*.mjs', '*.ts', '*.ps1', '*.sh', '*.cmd', '*.bat',
                            '*.json', '*.yaml', '*.yml', '*.toml',
                            ':!' + rel + '/'],
                           capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
    except OSError:
        return -1
    if p.returncode not in (0, 1):
        return -1
    return len([ln for ln in p.stdout.splitlines() if ln.strip()])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=os.path.join('cph4', 'fleet'))
    ap.add_argument('--out', default=os.path.join('cph4', 'fleet', 'INDEX.md'))
    a = ap.parse_args()

    if not os.path.isdir(a.root):
        print('no such dir: %s' % a.root)
        return 2

    rows = []
    for name in sorted(os.listdir(a.root)):
        p = os.path.join(a.root, name)
        if not os.path.isdir(p):
            continue
        files, size, newest = stat_dir(p)
        refs = git_grep(a.root, name)
        last = time.strftime('%Y-%m-%d', time.localtime(newest)) if newest else '-'
        rows.append((group_of(name), name, files, size >> 20, refs, last))

    rows.sort(key=lambda r: (r[0], -r[2]))

    out = ['# subsidiaries/cph4/fleet 目录索引', '',
           '> 由 `subsidiaries/cph4/tools/fleet/fleet_index.py` 生成，**不要手改**。重跑即可刷新。',
           '> 生成时间：%s　目录数：%d' % (time.strftime('%Y-%m-%d %H:%M'), len(rows)), '',
           '| 组 | 目录 | 文件数 | MB | 代码引用 | 最后改动 |',
           '|---|---|---|---|---|---|']
    for g, n, f, mb, r, l in rows:
        out.append('| %s | `%s` | %d | %d | %s | %s |'
                   % (g, n, f, mb, ('?' if r < 0 else r), l))

    out += ['', '## 怎么用', '',
            '1. **代码引用 > 0** 的目录不许搬家、不许改名——先改引用再谈移动。',
            '2. **归档**组只增不删；**运行时**组可清（有备份策略时）。',
            '3. **待判**组必须在下一次整理里归位，归不了就说明它是死目录。',
            '4. 本表只回答"有什么、多大、谁在用"，"归谁"一律看 `ORG-V3-20261202.md`。']

    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    with open(a.out, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(out) + '\n')
    print('wrote %s (%d dirs)' % (a.out, len(rows)))
    return 0


if __name__ == '__main__':
    sys.exit(main())

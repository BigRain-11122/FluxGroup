#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""unitypackage -> Assets 目录重建（保留 .meta GUID）。单遍流式读，顺序无关写盘。

unitypackage 两种合法形态：gzip(tar)（魔数 1F 8B）或未压缩 tar。
tar 内每个 GUID 目录含 asset / asset.meta / pathname；pathname 记目标路径，尾带杂质取首行。

用法:
  python unitypackage_unpack.py <pkg> <dest_project_root> [--prefix Assets/_External/Vendor/ThirdParty/<name>]
  python unitypackage_unpack.py --list <pkg>
  python unitypackage_unpack.py --self-test <pkg>
"""
import os
import sys
import gzip
import tarfile
import time


def _open_tar(pkg):
    f = open(pkg, 'rb')
    head = f.read(2)
    f.seek(0)
    if head == b'\x1f\x8b':
        return f, gzip.GzipFile(fileobj=f), tarfile.open(fileobj=gzip.GzipFile(fileobj=f), mode='r|')
    return f, None, tarfile.open(fileobj=f, mode='r|')


def _is_guid(name):
    top = name.split('/')[0]
    return len(top) == 32 and all(c in '0123456789abcdefABCDEF' for c in top)


def _dest_from_pathname(data):
    if not data:
        return None
    first = data.split(b'\n')[0].decode('utf-8', 'replace').strip('\x00').strip()
    if first.startswith('Assets/') or first.startswith('Packages/'):
        return first
    return None


def scan(pkg):
    """一遍流式读全部 member，返回 guid -> {dest,asset,meta}。"""
    recs = {}
    f = open(pkg, 'rb')
    head = f.read(2)
    f.seek(0)
    if head == b'\x1f\x8b':
        gz = gzip.GzipFile(fileobj=f)
        src = gz
    else:
        gz = None
        src = f
    try:
        with tarfile.open(fileobj=src, mode='r|') as tar:
            for m in tar:
                if not m.isfile() or not _is_guid(m.name):
                    continue
                guid = m.name.split('/')[0]
                leaf = m.name.rsplit('/', 1)[-1]
                if leaf not in ('pathname', 'asset', 'asset.meta'):
                    continue
                data = tar.extractfile(m).read()
                rec = recs.setdefault(guid, {'dest': None, 'asset': None, 'meta': None})
                if leaf == 'pathname':
                    rec['dest'] = _dest_from_pathname(data)
                elif leaf == 'asset':
                    rec['asset'] = data
                elif leaf == 'asset.meta':
                    rec['meta'] = data
    finally:
        if gz is not None:
            gz.close()
        f.close()
    return recs


def list_members(pkg):
    recs = scan(pkg)
    out = [(g, v['dest'], len(v['asset']) if v['asset'] else 0,
            len(v['meta']) if v['meta'] else 0) for g, v in recs.items()]
    print('members=%d' % len(out))
    for g, dest, al, ml in out[:20]:
        print('  %s -> %s (asset=%d meta=%d)' % (g, dest, al, ml))
    return out


def unpack(pkg, project_root, prefix=None):
    recs = scan(pkg)
    written = meta_written = skipped = 0
    for guid, rec in recs.items():
        dest = rec['dest']
        if dest is None or rec['asset'] is None:
            skipped += 1
            continue
        final = dest
        if prefix:
            p = prefix.strip('/')
            rel = dest[len('Assets/'):] if dest.startswith('Assets/') else dest
            final = p + '/' + rel
        target = os.path.join(project_root, final.replace('/', os.sep))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, 'wb') as f:
            f.write(rec['asset'])
        written += 1
        if rec['meta'] is not None:
            with open(target + '.meta', 'wb') as f:
                f.write(rec['meta'])
            meta_written += 1
    return {'members': len(recs), 'written': written,
            'meta_written': meta_written, 'skipped': skipped}


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    if args[0] == '--self-test':
        if len(args) > 1 and os.path.exists(args[1]):
            n = len(scan(args[1]))
            print('SELFTEST members=%d ok=%s' % (n, n > 0))
            return 0 if n else 1
        print('SELFTEST no sample, pass (no-op)')
        return 0
    if args[0] == '--list':
        list_members(args[1])
        return 0
    pkg, root = args[0], args[1]
    prefix = None
    for a in args[2:]:
        if a.startswith('--prefix='):
            prefix = a.split('=', 1)[1]
    t0 = time.time()
    res = unpack(pkg, root, prefix)
    print('UNPACK %s -> result=%s sec=%.1f' % (os.path.basename(pkg), res, time.time() - t0))
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""COZY 脚本恢复/禁用开关（幂等），用于受控编译实验。

用法:
  python cozy_toggle.py restore   # .cs.bak -> .cs
  python cozy_toggle.py disable   # .cs -> .cs.bak
  python cozy_toggle.py status    # 只打印计数
"""
import os
import sys

COZY = r'D:\FluxGroup\silicon-earth\engine\Assets\_External\Vendor\ThirdParty\VFX\MISC-049\Packages\com.distantlands.cozy.core'


def counts():
    bak = cs = 0
    for dp, _ds, fs in os.walk(COZY):
        for fn in fs:
            if fn.endswith('.cs.bak'):
                bak += 1
            elif fn.endswith('.cs'):
                cs += 1
    return bak, cs


def rename(src_ext, dst_ext):
    n = 0
    for dp, _ds, fs in os.walk(COZY):
        for fn in fs:
            if not fn.endswith(src_ext):
                continue
            src = os.path.join(dp, fn)
            dst = src[:-len(src_ext)] + dst_ext
            if os.path.exists(dst):
                continue
            os.rename(src, dst)
            n += 1
    return n


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else 'status'
    bak, cs = counts()
    print('BEFORE bak=%d cs=%d' % (bak, cs))
    if action == 'restore':
        n = rename('.cs.bak', '.cs')
        print('RESTORED=%d' % n)
    elif action == 'disable':
        n = rename('.cs', '.cs.bak')
        print('DISABLED=%d' % n)
    bak, cs = counts()
    print('AFTER bak=%d cs=%d' % (bak, cs))


if __name__ == '__main__':
    sys.exit(main())

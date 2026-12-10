#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""建立 源包prefab里的旧hex32 guid -> 当前落盘 .cs 的路径 映射。

思路：源包里的 .cs 本体（asset）里没有 guid，但 prefab 引用的 guid 对应
哪个 .cs，可由源包 asset.meta 提供——但源包 meta 缺失。
替代：用类名反查。prefab 断链组件的 m_Script guid 来自源工程；
我们用团结生成的当前 .cs.meta 的 60 位 guid 无法直接匹配 hex32。
因此改用「组件名 <-> 脚本文件名」的语义映射，靠 Unity API 重挂。

本探针只做一件事：打印当前所有 .cs 的文件名 + meta guid（无论格式），
供人工/脚本确认哪些脚本可被重挂。
"""
import os
import re

COZY = r'D:\FluxGroup\silicon-earth\engine\Assets\_External\Vendor\ThirdParty\VFX\MISC-049\Packages\com.distantlands.cozy.core'
for dp, _ds, fs in os.walk(os.path.join(COZY, 'Runtime')):
    for fn in fs:
        if not fn.endswith('.cs'):
            continue
        meta = os.path.join(dp, fn + '.meta')
        if not os.path.exists(meta):
            continue
        txt = open(meta, 'r', encoding='utf-8', errors='replace').read()
        m = re.search(r'guid:\s*(\S+)', txt)
        print('%s | %s' % (fn, m.group(1) if m else 'NO_GUID'))

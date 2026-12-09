#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""扫描 MK Toon 完整 unitypackage，找许可/版权/README 类资产。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unitypackage_unpack import scan

PKG = r'D:\FluxGroup-store\staging\asset-import-20261208\loose\MK Toon - Stylized Shader 3.4.2B.unitypackage'
KEY = ('license', 'licence', 'readme', 'copyright', 'eula', 'terms', '.txt', '.pdf', 'changelog')

recs = scan(PKG)
print('TOTAL_MEMBERS=%d' % len(recs))
hits = []
for g, v in recs.items():
    d = v['dest'] or ''
    if any(k in d.lower() for k in KEY) and v['asset'] is not None:
        hits.append((d, v['asset']))
print('HITS=%d' % len(hits))
for d, data in hits[:30]:
    print('--- %s (%d bytes) is_pdf=%s ---' % (d, len(data), data[:4] == b'%PDF'))
    # 二进制（如 PDF）落盘供 pdf 技能读取；文本只打印 ASCII 安全部分
    if data[:4] == b'%PDF':
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'MK_Toon_ReadMe.pdf')
        with open(out, 'wb') as f:
            f.write(data)
        print('WROTE ' + out)
    else:
        safe = ''.join(c if ord(c) < 128 else '?' for c in data.decode('utf-8', 'replace')[:800])
        print(safe)

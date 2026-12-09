#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""提取 MK Toon Read Me.pdf 的文本，筛出版权/许可相关段落。"""
import os
import re
import sys

PDF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'MK_Toon_ReadMe.pdf')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'MK_Toon_ReadMe.txt')

try:
    from pypdf import PdfReader
except ImportError:
    try:
        from PyPDF2 import PdfReader
    except ImportError:
        print('NO_PDF_LIB')
        sys.exit(2)

reader = PdfReader(PDF)
print('PAGES=%d' % len(reader.pages))
all_text = []
for i, page in enumerate(reader.pages):
    t = page.extract_text() or ''
    all_text.append('===== PAGE %d =====\n%s' % (i + 1, t))

full = '\n'.join(all_text)
with open(OUT, 'w', encoding='utf-8') as f:
    f.write(full)
print('WROTE=%s bytes=%d' % (OUT, len(full)))

# 版权/许可关键词命中段落
KEYS = ['license', 'licence', 'copyright', 'eula', 'permission', 'redistribut',
        'commercial', 'usage', 'terms', 'may not', 'allowed', 'store', 'asset store']
lines = full.split('\n')
print('=== LICENSE-RELATED LINES ===')
for i, line in enumerate(lines):
    if any(k in line.lower() for k in KEYS):
        safe = ''.join(c if ord(c) < 128 else '?' for c in line)
        print('L%d: %s' % (i + 1, safe[:200]))

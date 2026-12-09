#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""解析 web_fetch 保存的 GitHub API 结果（文件头带前缀文本），输出紧凑仓库清单。"""
import json
import sys

for path in sys.argv[1:]:
    print('=== ' + path.split('\\')[-1] + ' ===')
    try:
        s = open(path, 'r', encoding='utf-8', errors='replace').read()
        i = s.find('{"total_count"')
        if i < 0:
            print('NO_JSON')
            continue
        # 文件可能拼接多个 JSON；用 raw_decode 只解析第一个
        d, _end = json.JSONDecoder().raw_decode(s[i:])
        items = d.get('items', [])
        print('total=%d returned=%d' % (d.get('total_count', 0), len(items)))
        for x in items:
            lic = (x.get('license') or {}).get('spdx_id') or 'NONE'
            desc = (x.get('description') or '').replace('\n', ' ')[:60]
            desc = ''.join(c if ord(c) < 128 else '?' for c in desc)
            print('  %4d  %-55s %-10s %s' %
                  (x.get('stargazers_count', 0), x['full_name'], lic, desc))
    except Exception as e:
        print('ERR ' + repr(e))

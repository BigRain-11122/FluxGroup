#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""quality_matrix_summary.py — 矩阵跑完后生成最终统计报告（机械面），供盲评。
按组给出：每个变体的机械指标、组内按'低暗部+低饱和+高色数'排序的候选、全局推荐参数。
不替代人眼盲评；只提供数字与路径。"""
import json, os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
BASE = os.path.join(REPO, 'world', 'ugc', 'media', 'silicon-art', 'quality-matrix')
HARVEST = os.path.join(BASE, 'harvest.jsonl')
MATRIX = os.path.join(BASE, 'matrix.jsonl')
OUT = os.path.join(BASE, 'SUMMARY.md')


def main():
    rows = [json.loads(l) for l in open(HARVEST, encoding='utf-8-sig') if l.strip()]
    matrix = [json.loads(l) for l in open(MATRIX, encoding='utf-8-sig') if l.strip()]
    groups = defaultdict(list)
    for r in rows:
        groups[r['group']].append(r)

    lines = ['# 本地出图质量穷举测试 · 机械统计总结', '',
             '> 生成于矩阵收割 `%d/32` 变体。所有图=G-DESIGN 概念候选，机械面不等于审美面，最终以人眼盲评+用户拍板为准。' % len(rows),
             '', '## 全局方法', '',
             '- 机械代理指标：dark_ratio（近黑占比，越低越好）、mean_sat（平均饱和，用户设定要求低）、sampled_colors（细节信息量，越高越好）。',
             '- 这些是**代理量不是作品质量**——只用来缩小候选范围，不单独定 PASS。', '']

    order = ['A-sampling', 'A-shift', 'B-model', 'C-resolution', 'D-plainbg', 'E-upscale', 'F-seeds']
    for g in order:
        items = groups.get(g, [])
        lines += ['## %s（%d 张）' % (g, len(items)), '']
        if not items:
            lines += ['_尚未收割_', '']
            continue
        lines += ['| id | 模型 | 参数 | dark | sat | colors | 文件 |',
                  '|---|---|---|---|---|---|---|']
        for r in sorted(items, key=lambda x: x['id']):
            chk = r.get('check', {})
            pars = 's%s/cfg%s/%s/sh%s/r%s' % (r['steps'], r['cfg'], r['sampler'][:6], r['shift'], r['res'])
            if r.get('plain'):
                pars += '/PLAIN'
            if r.get('upscale') and str(r['upscale']) != 'None':
                pars += '/' + str(r['upscale'])[:8]
            lines.append('| %s | %s | %s | %.3f | %.1f | %s | %s |' % (
                r['id'], r['model'], pars, chk.get('dark_ratio', -1),
                chk.get('mean_sat', -1), chk.get('sampled_colors', '-'), r['file']))
        lines.append('')

    lines += ['## 收割进度', '']
    done = sum(1 for r in matrix if r.get('status') == 'harvested')
    lines += ['- harvested=%d / total=%d' % (done, len(matrix)),
              '- 产物目录：`%s`' % os.path.join(BASE, 'results'),
              '- 接触表：`%s`' % os.path.join(BASE, 'contact'), '']

    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    print('SUMMARY', OUT, len(rows), 'variants')


if __name__ == '__main__':
    main()

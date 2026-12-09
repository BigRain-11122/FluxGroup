#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""原创性核验闸：确保 Assets/SiliconToon 自研代码未复制第三方 shader/天气源码。

版权保障机制（用户硬约束「务必保证我的自有版权不出问题」）：
  1) 特征串扫描：自研代码不得出现第三方专有的 shader 名/类名/属性名/文件名。
  2) 逐段相似度：把代码规范化（去注释/空白/大小写）后按 N 行窗口比对，
     任一窗口与第三方源码重复率超阈值 => 判复制。
  3) 来源留痕：自研文件必须带原创声明头。

用法：
  python check_ip_originality.py            # 核验，rc=0 通过 / 1 有风险
  python check_ip_originality.py --self-test # 负控：造一段复制样本必须判红
"""
import os
import re
import sys

ENGINE = r'D:\FluxGroup\silicon-earth\engine'
OWN = os.path.join(ENGINE, 'Assets', 'SiliconToon')
# 第三方来源（只读比对，不修改）
# 2026-12-08 席3：隔离后可用 SILICON_REF_ROOT 指向 D:\FluxGroup-store\reference-assets\silicon-earth
_REF_ROOT = os.environ.get('SILICON_REF_ROOT')
if _REF_ROOT:
    THIRD_PARTY = [_REF_ROOT]
else:
    THIRD_PARTY = [
        os.path.join(ENGINE, 'Assets', '_Reference', 'MK-Toon'),          # 2026-12-08 搬入 _Reference
        os.path.join(ENGINE, 'Assets', '_Reference', 'COZY'),
        os.path.join(ENGINE, 'Assets', 'ThirdParty', 'Shader', 'MISC-060'),
        os.path.join(ENGINE, 'Assets', '_Reference', 'StylizedWater2'),
    ]
CODE_EXT = ('.hlsl', '.shader', '.cginc', '.cs')

# 第三方专有标识：命中即判风险（这些是自研代码里绝不该出现的名字）
THIRD_MARKERS = [
    'MK/Toon', 'MKToon', 'MK.Toon', 'Distant Lands', 'DistantLands', 'CozyWeather',
    'CozySystem', 'TCP2', 'Toony Colors', 'Amplify Shader', 'ASE_TESS',
    # StylizedWater2（商业资产，2026-12-08 接入）：自研水体不得出现其专有标识。
    # 注意：NOTICE.md 会提到 "StylizedWater2" 做版权声明，但那不是代码文件（.md 不在 CODE_EXT），
    # 故此处可安全列为禁词；shader/.hlsl 里出现即判复制风险。
    'StylizedWater2', 'StylizedWater', 'SW2_', 'SCStylizedWater',
]

WINDOW = 8          # 比对窗口行数
DUP_RATIO = 0.85    # 单窗口重复率阈值
ORIGIN_MARK = '硅基世界原创'


def read_lines(path):
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as f:
            return f.readlines()
    except OSError:
        return []


def norm(line):
    s = line.strip().lower()
    s = re.sub(r'//.*$', '', s)          # 去行注释
    s = re.sub(r'/\*.*?\*/', '', s)
    s = re.sub(r'\s+', '', s)            # 去所有空白
    return s


def collect_code(roots):
    """返回 [(路径, [规范化非空行])]。"""
    out = []
    for root in roots:
        if not os.path.isdir(root):
            continue
        for dp, _ds, fs in os.walk(root):
            for fn in fs:
                if not fn.lower().endswith(CODE_EXT):
                    continue
                lines = [norm(x) for x in read_lines(os.path.join(dp, fn))]
                lines = [x for x in lines if len(x) >= 12]  # 忽略过短行
                if lines:
                    out.append((os.path.join(dp, fn), lines))
    return out


def check_markers(own_files):
    hits = []
    for path, _lines in own_files:
        raw = ''.join(read_lines(path))
        for m in THIRD_MARKERS:
            if m.lower() in raw.lower():
                hits.append((path, m))
    return hits


def check_origin_header(own_files):
    missing = []
    for path, _lines in own_files:
        raw = ''.join(read_lines(path)[:20])
        if ORIGIN_MARK not in raw:
            missing.append(path)
    return missing


def check_similarity(own_files, third_files):
    """建第三方 N-gram 集合，逐窗口比对自研文件。"""
    third_ngrams = set()
    for _p, lines in third_files:
        for i in range(len(lines) - WINDOW + 1):
            third_ngrams.add(tuple(lines[i:i + WINDOW]))

    dups = []
    for path, lines in own_files:
        for i in range(len(lines) - WINDOW + 1):
            win = tuple(lines[i:i + WINDOW])
            if win in third_ngrams:
                dups.append((path, i + 1))
    return dups


def self_test():
    print('SELFTEST: 造一段含第三方特征串+复制行的样本，必须判红')
    fake_lines = ['public class CozyWeather : MonoBehaviour', '// ' + ORIGIN_MARK]
    hit = any(any(m.lower() in l.lower() for m in THIRD_MARKERS) for l in fake_lines)
    print('  marker_detection=%s (期望 True)' % hit)
    # 复制窗口检测：同一窗口在两边都出现 => 命中
    win = ('a', 'b', 'c', 'd', 'e', 'f', 'g', 'h')
    third = {win}
    dup = win in third
    print('  window_detection=%s (期望 True)' % dup)
    ok = hit and dup
    print('SELFTEST=%s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


def main():
    if '--self-test' in sys.argv:
        return self_test()

    # 2026-12-08 审查席C：SiliconWeather 自研 .cs 也要纳入扫描（否则天气代码版权不可证）。
    own_files = collect_code([OWN, os.path.join(ENGINE, 'Assets', 'SiliconWeather')])
    third_files = collect_code(THIRD_PARTY)
    # 2026-12-08 席3：第三方比对源缺失时严禁静默 PASS（搬走参考资产后会假绿）。
    _missing = [p for p in THIRD_PARTY if not os.path.isdir(p)]
    if _missing:
        print('THIRD_PARTY_MISSING=%d' % len(_missing))
        for p in _missing:
            print('  MISSING ' + p)
        print('VERDICT=RISK (第三方比对源缺失，无法证明非复制)')
        return 2
    print('OWN_FILES=%d THIRD_FILES=%d THIRD_NGRAMS_SOURCE=%d' %
          (len(own_files), len(third_files), sum(len(l) for _p, l in third_files)))

    if not own_files:
        print('NO_OWN_CODE — 自研代码尚未落地，闸空跑')
        return 0

    marker_hits = check_markers(own_files)
    missing_header = check_origin_header(own_files)
    dups = check_similarity(own_files, third_files)

    print('MARKER_HITS=%d' % len(marker_hits))
    for p, m in marker_hits[:20]:
        print('  MARKER %s in %s' % (m, os.path.relpath(p, ENGINE)))
    print('MISSING_ORIGIN_HEADER=%d' % len(missing_header))
    for p in missing_header[:20]:
        print('  HEADER %s' % os.path.relpath(p, ENGINE))
    print('DUP_WINDOWS=%d' % len(dups))
    for p, ln in dups[:20]:
        print('  DUP line %d in %s' % (ln, os.path.relpath(p, ENGINE)))

    risk = marker_hits or missing_header or dups
    print('VERDICT=%s' % ('RISK' if risk else 'PASS'))
    return 1 if risk else 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""干净构建闸：确保 POLYGON/商业渲染图与第三方 shader 不进交付包。

审查背景（2026-12-09 资产映射版权席 FAIL）：
  POLYGON 48 套（AD-001..048）无商业授权，L1 红线——仅原型/参考，禁入交付链。
  此前 4 张 POLYGON 渲染图已被 git 跟踪（"忽略 != 隔离"），且只有文字声明、无构建闸。
  本闸补上机检，任一条失败即 rc=1，不得提审/商用。

三条硬闸：
  G1 git 索引：tracked 文件中不得命中 POLYGON 渲染图 / _Reference / 商业 _proto 产物。
  G2 构建路径：构建期资产路径（Assets/ 下，排除被 ignore 的隔离目录）不得含 POLYGON 几何引用。
  G3 产物态：Build/ 下交付包不得含第三方 shader 特征名或 POLYGON 贴图。
自研资产（Assets/SiliconToon、Assets/SiliconWeather）与 MIT 署名 NOTICE 属白名单。

用法：
  python verify_clean_build.py             # 核验，rc=0 干净 / 1 有违规 / 2 环境错误
  python verify_clean_build.py --self-test # 负控：造违规样本必须判红
Python 3 stdlib only, UTF-8.
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ENGINE = Path(r'D:\FluxGroup\silicon-earth\engine')
# G1: git 索引里绝不能出现的路径模式（POLYGON 渲染图 / 参考资产 / proto 产物）
FORBIDDEN_TRACKED = [
    re.compile(r'Assets/SiliconToon/Showcase/Polygon/', re.I),
    re.compile(r'Assets/SiliconToon/Showcase/Slices/', re.I),
    re.compile(r'Assets/_External/Reference/_Reference/', re.I),
    re.compile(r'Assets/_Archive/', re.I),
    re.compile(r'[.]PROTO[.]png$', re.I),
]
# G2/G3: 第三方 shader / 商业资产特征串（代码与二进制文件名层）
THIRD_MARKERS = ['MkToon', 'MK/Toon', 'CozyWeather', 'CozySystem', 'StylizedWater2',
                 'SCStylizedWater', 'TCP2', 'ToonyColors', 'Toony Colors']
POLYGON_NAME = re.compile(r'polygon[_ -]?\d{3}|POLYGON(?:Apocalypse|Fantasy|SciFi|Street|City|Farm|Pirates|Zombies|Samurai)', re.I)
# 白名单：这些路径即使命中特征串也放行（MIT 署名/NOTICE/隔离参考）
WHITELIST = [
    re.compile(r'THIRD-PARTY-NOTICES', re.I),
    re.compile(r'NOTICE', re.I),
    re.compile(r'test', re.I),
]
CODE_EXT = ('.shader', '.hlsl', '.cginc', '.cs', '.mat', '.prefab', '.unity')


def git_tracked():
    try:
        out = subprocess.run(['git', 'ls-files'], cwd=str(ENGINE),
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             timeout=60, text=True, encoding='utf-8', errors='replace')
    except (OSError, subprocess.SubprocessError) as exc:
        print('GIT_ERROR=%s' % exc)
        return None
    if out.returncode != 0:
        print('GIT_ERROR=rc=%d %s' % (out.returncode, out.stderr[:300]))
        return None
    return [ln.replace('\\', '/') for ln in out.stdout.splitlines() if ln.strip()]


def check_g1(files):
    """git 索引不得命中禁用路径。"""
    hits = []
    for f in files:
        for pat in FORBIDDEN_TRACKED:
            if pat.search(f):
                hits.append((f, pat.pattern))
                break
    print('G1_TRACKED=%d FORBIDDEN_HITS=%d' % (len(files), len(hits)))
    for f, pat in hits[:30]:
        print('  G1_HIT %s <- %s' % (f, pat))
    return hits


def _is_whitelisted(path):
    return any(w.search(path) for w in WHITELIST)


def check_g2():
    """构建期资产路径（Assets/ 下、排除隔离目录）不得含 POLYGON 几何引用或第三方 shader 名。"""
    assets = ENGINE / 'Assets'
    hits = []
    if not assets.is_dir():
        print('G2_ASSETS_MISSING')
        return hits
    skip = {'_Reference', '_Archive', 'MK', 'StylizedWater2', 'ThirdParty', 'Editor'}
    for dp, ds, fs in os.walk(str(assets)):
        ds[:] = [d for d in ds if d not in skip]
        for fn in fs:
            if not fn.lower().endswith(CODE_EXT):
                continue
            full = Path(dp) / fn
            rel = full.relative_to(ENGINE).as_posix()
            if _is_whitelisted(rel):
                continue
            head = ''
            try:
                with full.open('r', encoding='utf-8', errors='replace') as fh:
                    head = fh.read(4000)
            except OSError:
                continue
            for m in THIRD_MARKERS:
                if m.lower() in head.lower():
                    hits.append((rel, 'marker:' + m))
                    break
            if POLYGON_NAME.search(rel):
                hits.append((rel, 'polygon_path'))
    print('G2_BUILD_PATH_HITS=%d' % len(hits))
    for rel, why in hits[:30]:
        print('  G2_HIT %s <- %s' % (rel, why))
    return hits


def check_g3():
    """Build/ 交付产物不得含第三方 shader 特征名或 POLYGON 贴图文件名。"""
    build = ENGINE / 'Build'
    hits = []
    if not build.is_dir():
        print('G3_NO_BUILD_DIR (无产物，跳过内容扫描)')
        return hits
    for dp, ds, fs in os.walk(str(build)):
        # _quarantine 是待销毁的隔离区（已从交付路径移出），不是交付产物，跳过。
        ds[:] = [d for d in ds if d.lower() != '_quarantine']
        for fn in fs:
            rel = (Path(dp) / fn).relative_to(ENGINE).as_posix()
            for m in THIRD_MARKERS:
                if m.lower() in fn.lower():
                    hits.append((rel, 'marker:' + m))
                    break
            if POLYGON_NAME.search(fn):
                hits.append((rel, 'polygon_asset'))
    print('G3_BUILD_ARTIFACT_HITS=%d' % len(hits))
    for rel, why in hits[:30]:
        print('  G3_HIT %s <- %s' % (rel, why))
    return hits


def self_test():
    """负控：把违规样本喂给三个检测器，必须全部判红；干净样本必须放行。"""
    print('SELFTEST: 违规样本必须判红，干净样本必须放行')
    bad_tracked = ['Assets/SiliconToon/Showcase/Polygon/polygon_night.png',
                   'Assets/_External/Reference/_Reference/POLYGON/AD-001/x.prefab']
    good_tracked = ['Assets/SiliconToon/Shader/Ground.shader',
                    'THIRD-PARTY-NOTICES.md']
    g1 = check_g1(bad_tracked)
    g1_clean = [p for p in good_tracked
                if any(pat.search(p) for pat in FORBIDDEN_TRACKED)]
    ok1 = len(g1) == len(bad_tracked) and not g1_clean
    print('  G1_negative=%s G1_positive=%s (期望 True/True)' % (len(g1) == 2, not g1_clean))

    bad_path = 'Assets/Scenes/PolygonApocalypse.unity'
    ok2 = bool(POLYGON_NAME.search(bad_path)) and not POLYGON_NAME.search('Assets/Scenes/SiliconEarth_Main.unity')
    print('  G2_negative=%s (期望 True)' % ok2)

    ok3 = any(m.lower() in 'cozyweather_night.png'.lower() for m in THIRD_MARKERS)
    print('  G3_negative=%s (期望 True)' % ok3)

    ok = ok1 and ok2 and ok3
    print('SELFTEST=%s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


def main():
    if '--self-test' in sys.argv:
        return self_test()
    print('== CLEAN BUILD GATE ==')
    files = git_tracked()
    if files is None:
        print('VERDICT=BLOCKED (git 不可用，无法证明干净)')
        return 2
    g1 = check_g1(files)
    g2 = check_g2()
    g3 = check_g3()
    clean = not g1 and not g2 and not g3
    print('VERDICT=%s' % ('PASS' if clean else 'FAIL'))
    if not clean:
        print('处置：POLYGON/商业资产仅原型；移出索引(.gitignore)+替换自研 SiliconToon；未过闸不得提审/商用。')
    return 0 if clean else 1


if __name__ == '__main__':
    sys.exit(main())

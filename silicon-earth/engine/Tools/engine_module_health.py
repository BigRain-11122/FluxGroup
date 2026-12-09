# -*- coding: utf-8 -*-
# 模块健康闸 v2（2026-12-08）：只对『有代码』的模块要求 asmdef/测试，避免假红。
# 2026-12-09 校正三处：
#   1) 世界树已迁回 silicon-earth/ 根（engine/SiliconEarth/ 影子树已删）→ 读 ../modules 与 ../OWNERS-world.json
#   2) OWNERS-world.json 的 features 用 module 键（engine/OWNERS.json 用 path 键）→ 两键都认
#   3) 原来硬缺口从不改退出码（闸形同虚设）→ hard>0 时 rc=1；世界模块目录缺失也判硬缺口
import os, json
ENGINE = r'D:\FluxGroup\silicon-earth\engine'
SE = os.path.abspath(os.path.join(ENGINE, '..'))
REPORT = os.path.join(ENGINE,'Tools','module-health-report.txt')
UNITY_FEATS = ['SiliconToon','SiliconWeather','RegionView','UGC']
def walk(d):
    out=[]
    for dp,_,fs in os.walk(d):
        for f in fs: out.append(os.path.join(dp,f))
    return out
def has_asmdef(d): return any(f.endswith('.asmdef') for f in walk(d))
def has_cs(d): return any(f.endswith('.cs') and (os.sep+'Tests'+os.sep) not in f for f in walk(d))
def has_tests(d):
    return os.path.isdir(d) and any(n.lower()=='tests' and os.path.isdir(os.path.join(d,n)) for n in os.listdir(d))
hard=[]; notes=[]; lines=[]
lines.append('== UNITY 模块 ==')
for feat in UNITY_FEATS:
    d=os.path.join(ENGINE,'Assets',feat)
    if not os.path.isdir(d): lines.append('  MISSING Assets/%s'%feat); hard.append('unity:missing:'+feat); continue
    cs=has_cs(d); a=has_asmdef(d); t=has_tests(d)
    needA = cs
    lines.append('  %-15s hasCs=%s asmdef=%s tests=%s'%(feat,cs,a,t))
    if needA and not a: hard.append('unity:no_asmdef:'+feat)
    if cs and not t: notes.append('unity:no_tests:'+feat)
world=os.path.join(SE,'modules')
lines.append('== WORLD 模块（%s）=='%world)
mods=[]
if not os.path.isdir(world):
    hard.append('world:missing_modules_dir'); lines.append('  MISSING %s'%world)
else:
    mods=sorted([n for n in os.listdir(world) if os.path.isfile(os.path.join(world,n,'module.json'))])
for m in mods:
    d=os.path.join(world,m); fs=walk(d); py=[f for f in fs if f.endswith('.py')]; t=has_tests(d)
    if py and not t: notes.append('world:no_tests:'+m)
    lines.append('  %-14s py=%d tests=%s'%(m,len(py),t))
def owners():
    s=set()
    for fn in [os.path.join(ENGINE,'OWNERS.json'), os.path.join(SE,'OWNERS-world.json')]:
        try:
            j=json.load(open(fn,encoding='utf-8'))
            for x in j.get('features',[]):
                key=x.get('path') or x.get('module') or ''
                if key: s.add(os.path.basename(key.rstrip('/')))
        except Exception as e: lines.append('  OWNERS load fail '+fn+': '+str(e))
    return s
op=owners()
for feat in UNITY_FEATS:
    if feat not in op: hard.append('owners:missing:'+feat)
for m in mods:
    if m not in op: hard.append('owners:missing:'+m)
lines.append('== 硬缺口 %d / 软提示 %d =='%(len(hard),len(notes)))
for g in hard: lines.append('  HARD '+g)
for g in notes: lines.append('  NOTE '+g)
verdict='PASS' if not hard and not notes else ('PASS_WITH_NOTES' if not hard else 'FAIL')
lines.append('VERDICT='+verdict)
open(REPORT,'w',encoding='utf-8').write(chr(10).join(lines))
print('VERDICT=%s hard=%d notes=%d'%(verdict,len(hard),len(notes)))
raise SystemExit(1 if hard else 0)

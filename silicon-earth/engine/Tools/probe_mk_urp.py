import sys, re
sys.path.insert(0, r'D:\FluxGroup\silicon-earth\engine\Tools')
from unitypackage_unpack import scan

p = r'D:\FluxGroup\silicon-earth\engine\Assets\_External\Vendor\ThirdParty\Shader\MISC-060\MK\MKToon\ShadersURP.unitypackage'
recs = scan(p)
shaders = [(v['dest'], v['asset']) for v in recs.values()
           if v['dest'] and v['dest'].endswith('.shader')]
print('URP_SHADERS=%d' % len(shaders))
for d, a in shaders:
    print('  ' + d.encode('ascii', 'replace').decode())
# 团结 2022.3 HLSL 字面量后缀坑（记忆判例：h/f 后缀报 unexpected token）
bad_total = 0
for d, a in shaders:
    txt = (a or b'').decode('utf-8', 'replace')
    bad = re.findall(r'\b\d+\.\d+[hf]\b', txt)
    bad_total += len(bad)
print('HF_SUFFIX_TOTAL=%d' % bad_total)
# 检查 include 路径是否指向 URP 标准库
inc_ok = 0
for d, a in shaders:
    txt = (a or b'').decode('utf-8', 'replace')
    if 'com.unity.render-pipelines.universal' in txt or 'Packages/com.unity.render-pipelines' in txt:
        inc_ok += 1
print('URP_INCLUDE_SHADERS=%d/%d' % (inc_ok, len(shaders)))
# 关键子资产：Editor 脚本数量
editors = [v['dest'] for v in recs.values() if v['dest'] and '/Editor/' in v['dest'] and v['dest'].endswith('.cs')]
print('EDITOR_SCRIPTS=%d' % len(editors))

# -*- coding: utf-8 -*-
# 门禁等价静态校验 v3（2026-12-10 全面改造）：契约闸 B/C2/D + NPR 死函数"真调用"判据。
# 核心防假绿：函数"定义了"不算数，必须在渲染链里"被调用"才算落地。
import os, re, sys
SHADER_DIR = r"D:\FluxGroup\silicon-earth\engine\Assets\SiliconToon\Shaders"
CORE = os.path.join(SHADER_DIR, "Includes", "SiliconToonCore.hlsl")
DRIVER = r"D:\FluxGroup\silicon-earth\engine\Assets\SiliconToon\Runtime\SiToonExtensionDriver.cs"
CHAR = os.path.join(SHADER_DIR, "SiliconToon_Character.shader")
GROUND = os.path.join(SHADER_DIR, "SiliconToon_Ground.shader")
shadowable = ["SiliconToon_Ground.shader","SiliconToon_Building.shader","SiliconToon_Character.shader",
              "SiliconToon_Simple.shader","SiliconToon_Foliage.shader","SiliconToon_Terrain.shader"]
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass

def norm(s):
    s = re.sub(r"\s+", "", s or ""); return s.replace("half4","float4").replace("half","float")
def rd(p): return open(p, encoding="utf-8").read()
def strip_defs(t, fn):
    """剥掉函数定义行，剩下的 fn( 就是真调用点。"""
    out=[]
    for line in t.split("\n"):
        code=line.split("//",1)[0]
        # 定义特征：返回类型 + 函数名 + '('，且行尾/附近有 '{' 或在声明原型（以 ; 结尾）
        if re.search(r'\b(half|half3|half4|float|float2|float3|float4|void)\s+'+re.escape(fn)+r'\s*\(', code):
            continue
        out.append(code)
    return "\n".join(out)
def call_count(t, fn):
    return len(re.findall(re.escape(fn)+r'\s*\(', strip_defs(t, fn)))

fails=[]
def chk(n, ok, d=""):
    print(("PASS " if ok else "FAIL ")+n+" "+d)
    if not ok: fails.append(n)

files = [os.path.join(SHADER_DIR,f) for f in os.listdir(SHADER_DIR) if f.endswith(".shader")]

# --- B. CBUFFER 跨 pass 逐字一致（本轮改动未碰 CBUFFER，必须仍一致）---
for p in files:
    t = rd(p)
    blocks = [norm(m) for m in re.findall(r"CBUFFER_START\(UnityPerMaterial\)(.*?)CBUFFER_END", t, re.S)]
    if len(blocks) <= 1: continue
    chk("cbuffer.identical:"+os.path.basename(p), all(b==blocks[0] for b in blocks), "passes=%d"%len(blocks))

# --- C2. 不透明域 Shadow+Depth ---
for f in shadowable:
    p=os.path.join(SHADER_DIR,f)
    if not os.path.exists(p): chk("pass.shadow:"+f, False, "missing"); continue
    t=rd(p); chk("pass.shadow:"+f, ('"LightMode" = "ShadowCaster"' in t) and ('"LightMode" = "DepthOnly"' in t), "ok")

# --- D. 描边像素口径 ---
for p in files:
    t = rd(p)
    if '"SiToonOutline"' not in t: continue
    code="\n".join(l.split("//",1)[0] for l in t.split("\n"))
    chk("outline.pixel:"+os.path.basename(p), (not re.search(r"_SiOutlineWidth\s*\*\s*0\.0015",code)) and (("perPixel" in code) or ("SiliconToonOutlineExpand" in code)), "ok")

core = rd(CORE)
# --- E. 结构：括号平衡 + 前置声明存在（HLSL 函数顺序正确性）---
chk("core.braces", core.count("{")==core.count("}"), "{%d}vs}{%d}"%(core.count("{"),core.count("}")))
for fn in ["SiliconToonRampLUT","SiliconToonMatcap","SiliconToonAnisoSpec"]:
    proto = re.search(r'\b(half|half3|half4|float)\s+'+re.escape(fn)+r'\s*\([^;{]*\);', core)
    chk("core.prototype:"+fn, proto is not None, "declared before use" if proto else "MISSING proto")

# --- F. 死函数"真调用"判据（本轮核心，防假绿）---
# RampLUT：必须在 PBR / Lighting 函数体里被调用（>=2 处真实调用）
chk("wire.rampLUT.realcall", call_count(core, "SiliconToonRampLUT") >= 2,
    "calls=%d"%call_count(core, "SiliconToonRampLUT"))
# Matcap：必须在 PBR return 前被调用
chk("wire.matcap.realcall", call_count(core, "SiliconToonMatcap") >= 1,
    "calls=%d"%call_count(core, "SiliconToonMatcap"))
# Dither helper：必须被 AlphaClip 调用，且 AlphaClip 被 shader 调用
chk("wire.dither.helper", call_count(core, "SiliconToonDither") >= 1,
    "calls=%d"%call_count(core, "SiliconToonDither"))
for f in ["SiliconToon_Ground.shader","SiliconToon_Building.shader","SiliconToon_Character.shader","SiliconToon_Simple.shader"]:
    t=rd(os.path.join(SHADER_DIR,f))
    chk("wire.alphaClip:"+f, call_count(t, "SiliconToonAlphaClip") >= 1, "called")
# Aniso：Character Frag 必须真调用
chk("wire.aniso.realcall", call_count(rd(CHAR), "SiliconToonAnisoSpec") >= 1,
    "calls=%d"%call_count(rd(CHAR), "SiliconToonAnisoSpec"))
# TriplanarUV：Ground 世界投影路径必须真调用
chk("wire.triplanar.realcall", call_count(rd(GROUND), "SiliconToonTriplanarUV") >= 1,
    "calls=%d"%call_count(rd(GROUND), "SiliconToonTriplanarUV"))
# RimG：三支接线仍在
for f in ["SiliconToon_Ground.shader","SiliconToon_Building.shader","SiliconToon_Simple.shader"]:
    t=rd(os.path.join(SHADER_DIR,f)); chk("wire.rim:"+f, call_count(t,"SiliconToonRimG")>=1, "called")

# --- G. 递归防护：RampColor 不得调 RampLUT（否则无限递归）---
rampcolor_body = re.search(r'half3\s+SiliconToonRampColor\s*\([^)]*\)\s*\{(.*?)\}', core, re.S)
chk("no.recursion", rampcolor_body is not None and "SiliconToonRampLUT" not in rampcolor_body.group(1),
    "RampColor is pure baseline")

# --- H. 全局量：Core 声明 + 驱动写入配对 ---
pairs = {
    "_SiRimColorG":"_RimColor", "_SiRampOn":"_RampOn", "_SiMatcapStrength":"_Matcap",
    "_SiAnisoStrength":"_AnisoStrength", "_SiDitherOn":"_DitherOn", "_SW_Season":None
}
for g, sid in pairs.items():
    chk("core.global:"+g, ("%s"%g) in core, "declared")
d = rd(DRIVER) if os.path.exists(DRIVER) else ""
for g, sid in pairs.items():
    if sid is None: continue  # _SW_Season 由天气宿主写，非本驱动
    chk("driver.writes:"+g, ("PropertyToID(\"%s\")"%g) in d and ("SetGlobal" in d), "sid="+sid)
chk("driver.braces", d.count("{")==d.count("}"), "{%d}vs}{%d}"%(d.count("{"),d.count("}")))

# --- I. 零回归：所有新增全局默认 0/关闭 ---
chk("zero.regress", all(x in d for x in ["rampOn = 0f","matcapStrength = 0f","anisoStrength = 0f","ditherOn = 0f"]),
    "ramp/matcap/aniso/dither default off")

print("")
print("SUMMARY fails=%d VERDICT=%s"%(len(fails),"PASS" if not fails else "FAIL"))
sys.exit(0 if not fails else 1)

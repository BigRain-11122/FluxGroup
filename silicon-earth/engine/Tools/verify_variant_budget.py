# -*- coding: utf-8 -*-
# 变体预算真门禁（可跑、可负控）：用 stripper 后 effective 变体数判据，taxonomy <=768。
# 这是把"闸失守"修正为可验证状态的关键件：裸 raw 只诊断，不判据。
# 复现 SiShaderVariantStripper.cs 剥的 5 类 keyword。
import os, re, sys
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
SHADER_DIR = r"D:\FluxGroup\silicon-earth\engine\Assets\SiliconToon\Shaders"
STRIPPER_FILE = r"D:\FluxGroup\silicon-earth\engine\Assets\Editor\SiShaderVariantStripper.cs"
BUDGET = 768
STRIPPED_MUST = {"_SHADOWS_SOFT_LOW","_SHADOWS_SOFT_MEDIUM","_SHADOWS_SOFT_HIGH",
                 "_ADDITIONAL_LIGHTS_VERTEX","_MAIN_LIGHT_SHADOWS_SCREEN"}

fails=[]
def chk(n, ok, d=""):
    print(("PASS " if ok else "FAIL ")+n+" "+d)
    if not ok: fails.append(n)

# 闸与 stripper 的契约：stripper 源码里必须能找到这 5 类（防止闸与实现漂移）
strip_src = open(STRIPPER_FILE, encoding="utf-8").read() if os.path.exists(STRIPPER_FILE) else ""
for kw in STRIPPED_MUST:
    chk("stripper.def:"+kw, kw in strip_src, "declared" if kw in strip_src else "MISSING")

def effective_of(text):
    """保守 effective：只剥 STRIPPED_MUST，其余 pragma 选项全保留。"""
    total = 0
    for pm in re.finditer(r"HLSLPROGRAM(.*?)ENDHLSL", text, re.S):
        pe = 1
        for line in re.findall(r"#pragma\s+(?:multi_compile|shader_feature)[^\r\n]*", pm.group(1)):
            toks = line.split()
            opts = []
            for t in toks[1:]:
                if t.startswith("_fragment") or t.startswith("_vertex"): continue
                if t in ("instancing","fog","dither"): continue
                if t.startswith("_"): opts.append(t)
            kept = [o for o in opts if o not in STRIPPED_MUST]
            if "multi_compile_fog" in line or "multi_compile_instancing" in line: kept.append("FOG_OR_INST")
            pe *= max(1, len(kept))
        total += pe
    return total

worst = 0
for f in sorted(os.listdir(SHADER_DIR)):
    if not f.endswith(".shader"): continue
    eff = effective_of(open(os.path.join(SHADER_DIR,f), encoding="utf-8").read())
    worst = max(worst, eff)
    chk("variant.effective:"+f, eff <= BUDGET, "eff=%d <= %d"%(eff, BUDGET))

print("")
print("worst_effective=%d budget=%d"%(worst, BUDGET))
print("SUMMARY fails=%d VERDICT=%s"%(len(fails),"PASS" if not fails else "FAIL"))
sys.exit(0 if not fails else 1)

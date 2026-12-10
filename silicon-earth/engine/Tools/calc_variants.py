# -*- coding: utf-8 -*-
# SiShaderVariantBudget.cs / SiShaderVariantStripper.cs 的 Python 等价实现（纯文本，无需编辑器）。
# 双口径：raw=裸乘(诊断) / effective=stripper 剥除后的有效变体数(判据)。
# stripper 剥 5 类 keyword: _SHADOWS_SOFT_LOW/MEDIUM/HIGH, _ADDITIONAL_LIGHTS_VERTEX, _MAIN_LIGHT_SHADOWS_SCREEN
import os, re, sys
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
SHADER_DIR = r"D:\FluxGroup\silicon-earth\engine\Assets\SiliconToon\Shaders"
STRIPPED = {"_SHADOWS_SOFT_LOW","_SHADOWS_SOFT_MEDIUM","_SHADOWS_SOFT_HIGH",
            "_ADDITIONAL_LIGHTS_VERTEX","_MAIN_LIGHT_SHADOWS_SCREEN"}

def parse_line(line):
    """返回该 pragma 行的 (raw_options, effective_options)。"""
    toks = line.split()
    raw = 0
    for t in toks[1:]:
        if t.startswith("_fragment") or t.startswith("_vertex"): continue
        if t in ("instancing","fog","dither"): raw = max(raw, 2); continue
        raw += 1
    if raw < 1: raw = 1
    if "multi_compile_fog" in line or "multi_compile_instancing" in line: raw = max(raw, 2)
    # effective: 从选项里剔除 stripper 会剥的 keyword；两组各至少保留 1 个选项
    opts = []
    for t in toks[1:]:
        if t.startswith("_fragment") or t.startswith("_vertex"): continue
        if t in ("instancing","fog","dither"): continue
        if t.startswith("_"): opts.append(t)
    kept = [o for o in opts if o not in STRIPPED]
    if "multi_compile_fog" in line or "multi_compile_instancing" in line: kept.append("FOG_OR_INST")
    eff = max(1, len(kept))
    return raw, eff

def count(text):
    raw_total, eff_total, passes, details = 0, 0, 0, []
    for pm in re.finditer(r"HLSLPROGRAM(.*?)ENDHLSL", text, re.S):
        passes += 1
        pr, pe = 1, 1
        for line in re.findall(r"#pragma\s+(?:multi_compile|shader_feature)[^\r\n]*", pm.group(1)):
            r, e = parse_line(line)
            pr *= r; pe *= e
            if pr > 2**31-1: pr = 2**31-1
            if pe > 2**31-1: pe = 2**31-1
        raw_total += pr; eff_total += pe
        details.append("raw%d=%d/eff%d=%d"%(passes, pr, passes, pe))
    return passes, raw_total, eff_total, ",".join(details)

rows=[]
for f in sorted(os.listdir(SHADER_DIR)):
    if not f.endswith(".shader"): continue
    p, r, e, d = count(open(os.path.join(SHADER_DIR,f), encoding="utf-8").read())
    rows.append((e, r, f, p, d))
rows.sort(reverse=True)
print("%-32s %9s %9s %6s  %s"%("shader","effective","raw","passes","detail"))
for e, r, f, p, d in rows:
    flag = "  <-- >768" if e > 768 else ""
    print("%-32s %9d %9d %6d  %s%s"%(f, e, r, p, d, flag))
print("")
print("effective = stripper 剥 5 类 keyword 后理论值；raw = 裸乘。taxonomy <=768 应对 effective。")

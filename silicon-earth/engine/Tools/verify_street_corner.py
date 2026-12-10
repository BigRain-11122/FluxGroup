# -*- coding: utf-8 -*-
# 静态闸：SiStreetCornerBuilder 的正确性（纯文本，无需编辑器）。
# 校验：脚本结构 / 机位契约一致 / kits16 源齐全 / POLYGON 零引用 / 幂等产物路径。
import os, re, sys
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass

ROOT  = r"D:\FluxGroup\silicon-earth"
ENGINE = os.path.join(ROOT, "engine")
BUILDER = os.path.join(ENGINE, "Assets", "Editor", "SiStreetCornerBuilder.cs")
CONTRACT = os.path.join(ROOT, "CONTRACTS", "art-world-v1.json")
KITS = os.path.join(ROOT, "world", "ugc", "assets", "voxel", "kits16")

fails=[]
def chk(n, ok, d=""):
    print(("PASS " if ok else "FAIL ")+n+" "+d)
    if not ok: fails.append(n)

src = open(BUILDER, encoding="utf-8").read()

# A. C# 结构
chk("cs.braces", src.count("{")==src.count("}"), "{%d}vs}{%d}"%(src.count("{"),src.count("}")))
chk("cs.has_batch", "RunBatch" in src and "EditorApplication.Exit" in src, "ok")
chk("cs.has_menu", "[MenuItem" in src, "ok")

# B. 法务硬门：不得引用 POLYGON / _External 作为资产源
bad = re.findall(r'AssetDatabase\.LoadAssetAtPath[^;]*(?:POLYGON|_External)', src)
chk("legal.no_polygon_ref", len(bad)==0 and "polygon-catalog" not in src, "refs=%d"%len(bad))
chk("legal.count_guard", "CountPolygonRefs" in src and "polygonRefs == 0" in src, "guard present")

# C. 机位契约一致（构建器的兜底值 == 契约值）
contract = open(CONTRACT, encoding="utf-8").read()
def jf(key, default):
    m = re.search(r'"%s"\s*:\s*(-?[\d.]+)'%key, contract)
    return float(m.group(1)) if m else default
cx, cy = jf("x",55), jf("y",25)
osz = jf("orthographicSize",13)
chk("camera.contract_ortho", '"projection": "orthographic"' in contract, "orthographic")
chk("camera.builder_reads_contract", "ReadCameraContract" in src and "ExtractFloat" in src, "ok")
chk("camera.fallback_matches", ("new Vector3(%df, %df, 0f)"%(cx,cy)) in src, "euler(%g,%g,0)"%(cx,cy))
chk("camera.size_matches", ("DefaultOrthoSize = %gf"%osz) in src, "size=%g"%osz)
chk("camera.no_perspective", "orthographic = true" in src and "fieldOfView" not in src, "ortho only")

# D. kits16 源齐全（Plan 里每个 stem 的 beauty 图存在）
stems = re.findall(r'new Placement\("[^"]+",\s*"([^"]+)"', src)
chk("plan.nonempty", len(stems)>=16, "placements=%d"%len(stems))
missing=[s for s in stems if not os.path.exists(os.path.join(KITS, s+"-p60-x96.beauty.png"))]
chk("kits.all_beauty_exist", len(missing)==0, "missing="+str(missing))

# E. 幂等 + 产物路径 + 回执
chk("idem.import_guard", "File.Exists(Path.Combine(project, dstFile))" in src, "copy guarded")
chk("out.scene_saved", '"Assets/Scenes/StreetCorner.unity"' in src, "ok")
chk("out.receipt", "street-corner-receipt.json" in src and "verdict" in src, "ok")
chk("out.ppu96", "PPU = 96f" in src, "ok")

# F. 资产来源诚实性：beauty 图直接呈现，不冒充 PBR shader（防假绿断言）
chk("shader.no_urp_lit", 'Shader.Find("Universal Render Pipeline/Lit")' not in src, "no URP/Lit")
chk("beauty.selfdev", '"-p60-x96.beauty.png"' in src and "KitsDest" in src, "self-dev beauty via SpriteRenderer")
chk("claim.honest", "不是 SiliconToon PBR shader" in src, "no false PBR claim")

print("")
print("SUMMARY fails=%d VERDICT=%s"%(len(fails),"PASS" if not fails else "FAIL"))
sys.exit(0 if not fails else 1)

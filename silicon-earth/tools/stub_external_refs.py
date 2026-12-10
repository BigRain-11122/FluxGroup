# -*- coding: utf-8 -*-
"""stub_external_refs · 引用外部资产的 GUID 占位工厂（2026-12-10，ADR-20261210 ADR-3）

问题：tracked 的 .mat/.prefab/.unity 引用了被 gitignore 的外部付费资产（POLYGON/COZY 等），
新机 clone 后引用悬空。裁定：付费资产零入库，改为「自研占位 + 引用改指新 GUID」。

做法：
  1. 索引全部 tracked .meta 的 GUID；
  2. 扫 tracked YAML（.unity/.prefab/.mat/.asset/.controller/.anim/.playable）里的 {fileID, guid} 引用；
  3. 仓内解析不到的 GUID → 按 fileID 推断类型 → 在 Assets/SiliconEarth/Art/Placeholders/ 生成占位资产，
     新 GUID = md5(旧 GUID)[:32]（确定性，重跑同结果）；
  4. 把引用改指新 GUID（只替换 guid 串，保留 fileID 与原字段结构）；
  5. 写回执 JSON（新建/改写/不支持类型清单）。

支持类型：2800000 Texture2D、21300000 Sprite、2100000 Material。
其余（Shader 4800000 / AudioClip 12800000 / Font、Animator 等）只报不改，列债。

用法：python silicon-earth/tools/stub_external_refs.py [--check|--apply] [--json] [--selftest]
rc=0 无缺失（或 apply 后清零）/ 1 仍有缺失或写入失败 / 2 环境错误
"""
import argparse
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import zlib

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))  # silicon-earth/tools -> repo root
ENGINE = "silicon-earth/engine"
PLACEHOLDER_DIR = ENGINE + "/Assets/SiliconEarth/Art/Placeholders"

YAML_EXT = (".unity", ".prefab", ".mat", ".asset", ".controller", ".anim", ".playable", ".overridecontroller")
META_GUID_RE = re.compile(rb"^guid: ([0-9a-f]{32})", re.M)
REF_RE = re.compile(rb"\{fileID: (-?\d+), guid: ([0-9a-f]{32})")
BUILTIN = {b"0000000000000000f000000000000000", b"0000000000000000e000000000000000",
           b"0000000000000000d000000000000000"}
KIND = {2800000: "Texture2D", 21300000: "Sprite", 2100000: "Material"}
URP_LIT = b"933532a4fcc9baf4fa0491de14d08ed7"


def git(*a):
    r = subprocess.run(["git"] + list(a), cwd=REPO, capture_output=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("✗ git %s 失败: %s" % (" ".join(a), (r.stderr or "")[:200]), file=sys.stderr)
        sys.exit(2)
    return r.stdout


def tracked(prefix):
    out = git("ls-files", "-z", prefix)
    return [x for x in out.split(chr(0)) if x]


def build_known():
    known = {}
    for f in tracked(ENGINE):
        if not f.endswith(".meta"):
            continue
        p = os.path.join(REPO, f.replace("/", os.sep))
        try:
            with open(p, "rb") as fh:
                m = META_GUID_RE.search(fh.read(4096))
        except OSError:
            continue
        if m:
            known[m.group(1)] = f
    return known


def png(gray=190, alpha=255):
    w = h = 4
    raw = b""
    for _ in range(h):
        raw += b"\x00" + bytes([gray, gray, gray, alpha]) * w
    def chunk(t, d):
        c = t + d
        return struct.pack(">I", len(d)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


TEX_META = """fileFormatVersion: 2
guid: {guid}
TextureImporter:
  internalIDToNameTable: []
  externalObjects: {{}}
  serializedVersion: 12
  mipmaps:
    mipMapMode: 0
    enableMipMap: 0
    sRGBTexture: 1
    linearTexture: 0
    fadeOut: 0
    borderMipMap: 0
    mipMapsPreserveCoverage: 0
    alphaTestReferenceValue: 0.5
    mipMapFadeDistanceStart: 1
    mipMapFadeDistanceEnd: 3
  bumpmap:
    convertToNormalMap: 0
    externalNormalMap: 0
    heightScale: 0.25
    normalMapFilter: 0
    flipGreenChannel: 0
  isReadable: 0
  streamingMipmaps: 0
  streamingMipmapsPriority: 0
  vTOnly: 0
  ignoreMipmapLimit: 0
  grayScaleToAlpha: 0
  generateCubemap: 6
  cubemapConvolution: 0
  seamlessCubemap: 0
  textureFormat: 1
  maxTextureSize: 64
  textureSettings:
    serializedVersion: 2
    filterMode: 1
    aniso: 1
    mipBias: 0
    wrapU: 1
    wrapV: 1
    wrapW: 0
  nPOTScale: 0
  lightmap: 0
  compressionQuality: 50
  spriteMode: {sprite_mode}
  spriteExtrude: 1
  spriteMeshType: 1
  alignment: 0
  spritePivot: {{x: 0.5, y: 0.5}}
  spritePixelsToUnits: 100
  spriteBorder: {{x: 0, y: 0, z: 0, w: 0}}
  spriteGenerateFallbackPhysicsShape: 1
  alphaUsage: 1
  alphaIsTransparency: 1
  spriteTessellationDetail: -1
  textureType: {texture_type}
  textureShape: 1
  singleChannelComponent: 0
  flipbookRows: 1
  flipbookColumns: 1
  maxTextureSizeSet: 0
  compressionQualitySet: 0
  textureFormatSet: 0
  userData:
  assetBundleName:
  assetBundleVariant:
"""

MAT = """%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!21 &2100000
Material:
  serializedVersion: 8
  m_Name: Placeholder_{id8}
  m_Shader: {{fileID: 4800000, guid: {shader}, type: 3}}
  m_Parent: {{fileID: 0}}
  m_ModifiedSerializedProperties: 0
  m_ValidKeywords: []
  m_InvalidKeywords: []
  m_LightmapFlags: 4
  m_EnableInstancingVariants: 0
  m_DoubleSidedGI: 0
  m_CustomRenderQueue: -1
  stringTagMap: {{}}
  disabledShaderPasses: []
  m_LockedProperties:
  m_SavedProperties:
    serializedVersion: 3
    m_TexEnvs: []
    m_Ints: []
    m_Floats:
    - _Cutoff: 0.5
    m_Colors:
    - _BaseColor: {{r: 0.75, g: 0.75, b: 0.75, a: 1}}
  m_BuildTextureStacks: []
"""

MAT_META = """fileFormatVersion: 2
guid: {guid}
NativeFormatImporter:
  externalObjects: {{}}
  mainObjectFileID: 2100000
  userData:
  assetBundleName:
  assetBundleVariant:
"""


def new_guid(old):
    return hashlib.md5(old + b"|si-placeholder|ADR-20261210").hexdigest().encode()


def scan(known, yaml_files):
    """返回 {guid: {"kind":Kind|None, "refs":[(rel, fileID)]}}"""
    miss = {}
    for rel in yaml_files:
        p = os.path.join(REPO, rel.replace("/", os.sep))
        try:
            with open(p, "rb") as fh:
                data = fh.read()
        except OSError:
            continue
        for m in REF_RE.finditer(data):
            fid, g = int(m.group(1)), m.group(2)
            if g in known or g in BUILTIN:
                continue
            e = miss.setdefault(g, {"kind": KIND.get(fid), "refs": []})
            e["refs"].append((rel, fid))
    return miss


def apply_missing(miss):
    created, unsupported, rewritten = [], [], set()
    plan = {}
    for g, e in sorted(miss.items()):
        if e["kind"] is None:
            unsupported.append({"guid": g.decode(), "refs": len(e["refs"]),
                                "file_ids": sorted({f for _, f in e["refs"]}),
                                "sample": e["refs"][0][0]})
            continue
        ng = new_guid(g)
        plan[g] = ng
        kind = e["kind"]
        id8 = ng.decode()[:8]
        if kind == "Material":
            rel = "%s/Material/Placeholder_%s.mat" % (PLACEHOLDER_DIR, id8)
            body = MAT.format(id8=id8, shader=URP_LIT.decode()).encode()
            meta = MAT_META.format(guid=ng.decode()).encode()
        else:
            sprite = kind == "Sprite"
            rel = "%s/%s/Placeholder_%s.png" % (PLACEHOLDER_DIR, kind, id8)
            body = png()
            meta = TEX_META.format(guid=ng.decode(),
                                   sprite_mode=1 if sprite else 0,
                                   texture_type=8 if sprite else 0).encode()
        dp = os.path.join(REPO, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(dp), exist_ok=True)
        with open(dp, "wb") as fh:
            fh.write(body)
        with open(dp + ".meta", "wb") as fh:
            fh.write(meta)
        created.append({"guid_old": g.decode(), "guid_new": ng.decode(), "kind": kind, "path": rel,
                        "refs": len(e["refs"])})
    for g, ng in plan.items():
        for rel, _ in miss[g]["refs"]:
            p = os.path.join(REPO, rel.replace("/", os.sep))
            with open(p, "rb") as fh:
                data = fh.read()
            nd = data.replace(b"guid: " + g, b"guid: " + ng)
            if nd != data:
                with open(p, "wb") as fh:
                    fh.write(nd)
                rewritten.add(rel)
    return created, unsupported, sorted(rewritten)


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true")
    g.add_argument("--apply", action="store_true")
    ap.add_argument("--force", action="store_true",
                    help="允许改 YAML（默认拒绝：团结 .meta 用 60 字加密 GUID，静态无法判定引用是否真悬空）")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        ok = new_guid(b"a" * 32) != new_guid(b"b" * 32) and len(new_guid(b"x" * 32)) == 32
        print("SELFTEST " + ("PASS" if ok else "FAIL"))
        return 0 if ok else 2
    if not os.path.isdir(os.path.join(REPO, ".git")):
        print("✗ 仓库根判定失败: " + REPO, file=sys.stderr)
        return 2
    known = build_known()
    files = [f for f in tracked(ENGINE) if f.lower().endswith(YAML_EXT)]
    miss = scan(known, files)
    report = {"mode": "apply" if a.apply else "check", "yaml_scanned": len(files),
              "meta_indexed": len(known), "missing_guids": len(miss),
              "missing_refs": sum(len(e["refs"]) for e in miss.values())}
    rc = 0
    if a.apply and miss and not a.force:
        print("拒绝执行：团结 1.11 的 .meta 写 60 字加密 GUID，而 YAML 仍是 hex32——"
              "静态扫描分不清「真缺资产」与「格式不同」，盲改会毁引用。"
              "先跑编辑器 Reimport 取证，确认真缺再 --apply --force。", file=sys.stderr)
        return 2
    if a.apply and miss:
        created, unsupported, rewritten = apply_missing(miss)
        report.update({"created": created, "unsupported": unsupported, "files_rewritten": len(rewritten)})
        # 落地后复算
        known2 = build_known()
        for c in created:
            known2[c["guid_new"].encode()] = c["path"]
        miss2 = scan(known2, files)
        report["remaining_guids"] = len(miss2)
        report["remaining_refs"] = sum(len(e["refs"]) for e in miss2.values())
        rc = 0 if not miss2 else 1
    else:
        report["remaining_guids"] = len(miss)
        report["remaining_refs"] = sum(len(e["refs"]) for e in miss.values())
        rc = 0 if not miss else 1
    if a.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("占位工厂：%s｜扫 %d 个 YAML / 索引 %d 个 GUID / 缺 %d 个 GUID（%d 处引用）"
              % (report["mode"], report["yaml_scanned"], report["meta_indexed"],
                 report["missing_guids"], report["missing_refs"]))
        for c in report.get("created", []):
            print("  + %s ← %s (%d 处) %s" % (c["kind"], c["guid_old"][:8], c["refs"], c["path"]))
        for u in report.get("unsupported", []):
            print("  ! 不支持 fid=%s ×%d %s" % (u["file_ids"], u["refs"], u["sample"]))
        print("  剩余缺失 GUID: %d（%d 处引用）" % (report["remaining_guids"], report["remaining_refs"]))
    return rc


if __name__ == "__main__":
    sys.exit(main())

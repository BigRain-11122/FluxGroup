#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""blender_normalize.py — W5 3D/PBR 席：HY3D GLB 归一化 + 五图 PBR 整理（Blender 5.1 无头）。

职责（Job 17 授权范围）：
  1. 导入 repair-shop.glb，把 mesh 归一到 1 Blender 单位 = 1 米；
  2. footprint 意图 4 m × 4 m，三维尺寸吸附到 0.25 m 结构栅格，pivot 归到底面角；
  3. 补齐/整理 PBR 五图 albedo / normal / roughness / metallic / AO；
  4. 用 glTF Material Output 节点组把 AO 真正写进 glTF 的 occlusionTexture；
  5. 导出 normalized GLB + 机器可读 manifest。

正典口径：world.units.json（1 单位=1 米、voxel.structure=0.25 m）。
本脚本 **不** 判 G3/G4，**不** 做引擎导入验证；只证明几何与通道自洽。

运行：
  "C:\\Program Files\\Blender Foundation\\Blender 5.1\\blender.exe" \
      --background --factory-startup --python blender_normalize.py

可用 -- 之后传覆盖参数：
  ... --python blender_normalize.py -- --src <glb> --tex-dir <dir> --out-dir <dir>
"""
import argparse
import hashlib
import json
import os
import shutil
import struct
import sys
import time
import zlib

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
UGC = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(UGC))

DEFAULT_SRC = r"K:\Fluxgroup\.codely-cli\tmp\hy3d-test\repair-shop.glb"
DEFAULT_TEX = os.path.join(UGC, "media", "silicon-art", "blender-test")
DEFAULT_OUT = os.path.join(UGC, "media", "silicon-art", "hy3d-normalized")

TARGET_FOOTPRINT_M = 4.0        # 概念契约里的 4 m × 4 m 基座模块
GRID_M = 0.25                   # world.units.json voxel.structure
METALLIC_VALUE = 0.0            # 保守占位：未提供金属度实测，全部当介质


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def log(msg):
    print("[w5-normalize] " + str(msg), flush=True)


# --------------------------------------------------------------------------- GLB IO
def read_glb(path):
    """Return (json_dict, bin_bytes). Minimal GLB 2.0 reader, no external deps."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] != b"glTF":
        raise ValueError("not a GLB: " + path)
    version, total = struct.unpack_from("<II", data, 4)
    if version != 2 or total != len(data):
        raise ValueError("bad GLB header: version=%s total=%s actual=%s"
                         % (version, total, len(data)))
    off, js, binary = 12, None, b""
    chunks = []
    while off < len(data):
        length, ctype = struct.unpack_from("<I4s", data, off)
        payload = data[off + 8: off + 8 + length]
        chunks.append((ctype.decode("ascii", "replace"), length))
        if ctype == b"JSON":
            js = json.loads(payload.decode("utf-8"))
        elif ctype.startswith(b"BIN"):
            binary = payload
        off += 8 + length
    if js is None:
        raise ValueError("GLB has no JSON chunk")
    return js, binary, chunks


def extract_embedded_base_color(glb_path, out_path):
    """把 GLB 内嵌的 baseColor 原样抠出，保留模型自己的 UV 对齐 albedo。"""
    js, binary, _ = read_glb(glb_path)
    images = js.get("images", [])
    if not images:
        raise ValueError("GLB has no images")
    src = images[0]
    if "bufferView" not in src:
        raise ValueError("baseColor image has no bufferView")
    bv = js["bufferViews"][src["bufferView"]]
    start = bv.get("byteOffset", 0)
    raw = binary[start: start + bv["byteLength"]]
    with open(out_path, "wb") as f:
        f.write(raw)
    log("extracted GLB baseColor %d bytes -> %s" % (len(raw), os.path.basename(out_path)))
    return describe_png(out_path), len(images)


def png_meta(path):
    """PIL-free PNG header reader: (width, height, bitdepth, colortype)."""
    with open(path, "rb") as f:
        head = f.read(33)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not PNG: " + path)
    w, h, depth, ctype = struct.unpack_from(">IIBB", head, 16)
    return w, h, depth, ctype


def describe_png(path):
    w, h, depth, ctype = png_meta(path)
    return {"file": os.path.basename(path), "size": [w, h], "bitDepth": depth,
            "colorType": ctype, "bytes": os.path.getsize(path),
            "sha256": sha256_file(path)}


def write_flat_png(path, width, height, rgb=(0, 0, 0)):
    """Dependency-free 8-bit RGB PNG writer (used for the metallic placeholder)."""
    def chunk(tag, payload):
        return (struct.pack(">I", len(payload)) + tag + payload
                + struct.pack(">I", zlib.crc32(tag + payload) & 0xffffffff))
    row = bytes(int(round(max(0.0, min(1.0, c)) * 255)) for c in rgb) * width
    raw = b"".join(b"\x00" + row for _ in range(height))
    data = (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)
    log("wrote metallic placeholder %dx%d -> %s" % (width, height, os.path.basename(path)))


# --------------------------------------------------------------------------- geometry
def world_bbox(objects):
    # Use vertex coordinates, not ob.bound_box: the latter is a cached value that
    # does not refresh inside a headless script after Mesh.transform().
    pts = []
    for ob in objects:
        mw = ob.matrix_world
        for v in ob.data.vertices:
            pts.append(mw @ v.co)
    lo = Vector(tuple(min(p[i] for p in pts) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in pts) for i in range(3)))
    return lo, hi, hi - lo


def normalize_geometry(src):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=src)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError("import produced no mesh: " + src)

    # Bake every object's TRS into mesh data; afterwards origins are clean.
    for ob in meshes:
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    lo0, hi0, dim0 = world_bbox(meshes)
    tris0 = sum(len(p.vertices) - 2 for ob in meshes for p in ob.data.polygons)

    # Uniform base scale puts the larger horizontal axis on the 4 m footprint target.
    base = TARGET_FOOTPRINT_M / max(dim0.x, dim0.y)
    snapped = [round(d * base / GRID_M) * GRID_M for d in (dim0.x, dim0.y, dim0.z)]
    axes = (snapped[0] / dim0.x, snapped[1] / dim0.y, snapped[2] / dim0.z)
    scale_m = Matrix.Diagonal((axes[0], axes[1], axes[2], 1.0))
    for ob in meshes:
        ob.data.transform(scale_m)
        ob.data.update()

    lo1, hi1, dim1 = world_bbox(meshes)
    # pivot -> bottom corner: translate all mesh vertices by -min corner.
    to_origin = Matrix.Translation(Vector((-lo1.x, -lo1.y, -lo1.z)))
    for ob in meshes:
        ob.data.transform(to_origin)
        ob.location = (0.0, 0.0, 0.0)
        ob.rotation_euler = (0.0, 0.0, 0.0)
        ob.scale = (1.0, 1.0, 1.0)
        ob.data.update()

    lo2, hi2, dim2 = world_bbox(meshes)
    tris1 = sum(len(p.vertices) - 2 for ob in meshes for p in ob.data.polygons)
    if max(abs(lo2[i]) for i in range(3)) > 1e-5:
        raise AssertionError("pivot is not at the bottom corner: %s" % list(lo2))
    for got, want in zip(dim2, snapped):
        if abs(got - want) > 1e-4:
            raise AssertionError("grid snap failed: got %s want %s" % (got, want))
    if tris0 != tris1:
        raise AssertionError("triangle count changed: %s -> %s" % (tris0, tris1))

    report = {
        "sourceBoundsM": [round(v, 6) for v in dim0],
        "sourceBoundsMinM": [round(v, 6) for v in lo0],
        "sourceBoundsMaxM": [round(v, 6) for v in hi0],
        "triangles": tris1,
        "meshCount": len(meshes),
        "uniformBaseScale": round(base, 6),
        "axisScaleFactors": [round(v, 6) for v in axes],
        "gridM": GRID_M,
        "normalizedMinM": [round(v, 6) for v in lo2],
        "normalizedMaxM": [round(v, 6) for v in hi2],
        "normalizedDimsM": [round(v, 6) for v in dim2],
        "pivot": "bottom-corner @ (0,0,0)",
        "unit": "1 Blender unit = 1 metre (scene METRIC, scale_length 1.0)",
    }
    log("geometry %s -> %s (tri=%d)" % (report["sourceBoundsM"],
                                        report["normalizedDimsM"], tris1))
    return meshes, report


# --------------------------------------------------------------------------- material
def load_image(path, non_color):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    img.alpha_mode = "NONE"
    return img


def build_pbr_material(meshes, paths):
    mat = bpy.data.materials.new("W5_Normalized_PBR")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (520, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def tex(name, path, non_color, y):
        n = nodes.new("ShaderNodeTexImage")
        n.name = name
        n.label = name
        n.image = load_image(path, non_color)
        n.location = (-560, y)
        return n

    albedo = tex("albedo", paths["albedo"], False, 460)
    ao = tex("ao", paths["ao"], True, 180)
    rough = tex("roughness", paths["roughness"], True, -60)
    metal = tex("metallic", paths["metallic"], True, -300)
    normal = tex("normal", paths["normal"], True, -560)

    links.new(albedo.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(rough.outputs["Color"], bsdf.inputs["Roughness"])
    links.new(metal.outputs["Color"], bsdf.inputs["Metallic"])
    nmap = nodes.new("ShaderNodeNormalMap")
    nmap.name = "tangent_space_normal"
    nmap.space = "TANGENT"
    nmap.location = (220, -560)
    nmap.inputs["Strength"].default_value = 1.0
    links.new(normal.outputs["Color"], nmap.inputs["Color"])
    links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    # Blender 5.1 Principled has no Occlusion socket. The glTF exporter reads AO
    # from a node group whose name starts with "glTF Material Output".
    group = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
    group.interface.new_socket("Occlusion", socket_type="NodeSocketFloat")
    group.interface.new_socket("Thickness", socket_type="NodeSocketFloat")
    group.nodes.new("NodeGroupOutput")
    group.nodes.new("NodeGroupInput")
    gltf = nodes.new("ShaderNodeGroup")
    gltf.name = "glTF Material Output"
    gltf.node_tree = group
    gltf.location = (520, -300)
    links.new(ao.outputs["Color"], gltf.inputs["Occlusion"])

    for ob in meshes:
        ob.data.materials.clear()
        ob.data.materials.append(mat)
    return mat


# --------------------------------------------------------------------------- verify
def mat4_from_node(node):
    loc = node.get("translation", [0, 0, 0])
    rot = node.get("rotation", [0, 0, 0, 1])   # quaternion x,y,z,w
    scl = node.get("scale", [1, 1, 1])
    x, y, z, w = rot
    m = [
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ]
    R = [[m[r][c] * scl[c] for c in range(3)] for r in range(3)]
    rows = [R[r] + [loc[r]] for r in range(3)] + [[0, 0, 0, 1]]
    return rows


def apply_mat4(m, p):
    return [sum(m[r][c] * p[c] for c in range(3)) + m[r][3] for r in range(3)]


def inspect_glb(path):
    js, _, chunks = read_glb(path)
    mats = js.get("materials", [])
    mat = mats[0] if mats else {}
    pbr = mat.get("pbrMetallicRoughness", {})
    # world AABB from POSITION accessor min/max transformed by every node matrix
    corners = []
    for mesh in js.get("meshes", []):
        for prim in mesh.get("primitives", []):
            acc = js["accessors"][prim["attributes"]["POSITION"]]
            if "min" not in acc or "max" not in acc:
                continue
            lo, hi = acc["min"], acc["max"]
            for i in range(8):
                p = [lo[k] if (i >> k) & 1 else hi[k] for k in range(3)]
                corners.append(p)
    world = []
    chain = []
    for ni, node in enumerate(js.get("nodes", [])):
        mm = mat4_from_node(node)
        if ni in [m.get("node") for m in js.get("meshes", [])]:
            chain.append(mm)
    for p in corners:
        for mm in chain:
            p = apply_mat4(mm, p)
        world.append(p)
    gltf_bounds = {
        "min": [round(min(p[i] for p in world), 6) for i in range(3)] if world else None,
        "max": [round(max(p[i] for p in world), 6) for i in range(3)] if world else None,
    }
    return {
        "generator": js.get("asset", {}).get("generator"),
        "chunks": chunks,
        "meshCount": len(js.get("meshes", [])),
        "nodeCount": len(js.get("nodes", [])),
        "materialCount": len(mats),
        "imageCount": len(js.get("images", [])),
        "textureCount": len(js.get("textures", [])),
        "channels": {
            "baseColorTexture": bool(pbr.get("baseColorTexture")),
            "metallicRoughnessTexture": bool(pbr.get("metallicRoughnessTexture")),
            "normalTexture": bool(mat.get("normalTexture")),
            "occlusionTexture": bool(mat.get("occlusionTexture")),
        },
        "gltfYupBounds": gltf_bounds,
        "bytes": os.path.getsize(path),
        "sha256": sha256_file(path),
    }


# --------------------------------------------------------------------------- main
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=DEFAULT_SRC)
    ap.add_argument("--tex-dir", default=DEFAULT_TEX)
    ap.add_argument("--out-dir", default=DEFAULT_OUT)
    args = ap.parse_args(argv)

    src, tex, out = args.src, args.tex_dir, args.out_dir
    if not os.path.isfile(src):
        raise SystemExit("missing input GLB: " + src)
    if not os.path.isdir(tex):
        raise SystemExit("missing texture dir: " + tex)
    os.makedirs(out, exist_ok=True)

    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0

    t0 = time.time()
    meshes, geom = normalize_geometry(src)

    paths = {}
    provenance = {}

    # albedo: the GLB's own embedded baseColor, UV-aligned with the model.
    paths["albedo"] = os.path.join(out, "repair-shop-albedo.png")
    _, embedded_count = extract_embedded_base_color(src, paths["albedo"])
    provenance["albedo"] = "GLB embedded baseColor (image #1 of %d), byte-exact" % embedded_count

    # Provided wall tile maps: treat as normal / roughness / AO channels.
    for channel, src_name, dst_name in (
        ("normal", "wall-normal.png", "repair-shop-normal.png"),
        ("roughness", "wall-roughness.png", "repair-shop-roughness.png"),
        ("ao", "wall-ao.png", "repair-shop-ao.png"),
    ):
        s, d = os.path.join(tex, src_name), os.path.join(out, dst_name)
        shutil.copyfile(s, d)
        paths[channel] = d
        provenance[channel] = "blender-test/%s (byte-exact copy)" % src_name

    # metallic: no measurement supplied -> conservative dielectric placeholder.
    w0, h0, _, _ = png_meta(paths["roughness"])
    paths["metallic"] = os.path.join(out, "repair-shop-metallic.png")
    write_flat_png(paths["metallic"], w0, h0, (METALLIC_VALUE,) * 3)
    provenance["metallic"] = ("generated flat %.2f placeholder; NOT a measured metalness mask"
                              % METALLIC_VALUE)

    # Preserve the supplied wall albedo as an unused, clearly-labelled alternative.
    alt = os.path.join(out, "wall-albedo-source-unused.png")
    shutil.copyfile(os.path.join(tex, "wall-albedo.png"), alt)
    provenance["wallAlbedoAlternative"] = (
        "blender-test/wall-albedo.png — tileable wall-panel sample, not UV-aligned "
        "to the diorama; preserved but NOT wired into the exported material")

    build_pbr_material(meshes, paths)

    out_glb = os.path.join(out, "repair-shop-normalized.glb")
    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format="GLB",
        export_image_format="AUTO",
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_yup=True,
        export_apply=False,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_extras=True,
        use_selection=False,
    )
    log("exported " + os.path.basename(out_glb))

    glb_check = inspect_glb(out_glb)
    textures = {k: describe_png(v) for k, v in sorted(paths.items())}
    textures["wallAlbedoAlternative"] = describe_png(alt)

    result = {
        "schema": "flux.w5-pbr-normalize/1",
        "createdAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "blender": bpy.app.version_string,
        "script": os.path.relpath(os.path.abspath(__file__), REPO).replace("\\", "/"),
        "inputs": {
            "glb": src, "glbSha256": sha256_file(src),
            "textureDir": tex,
        },
        "policy": {
            "unit": "1 unit = 1 metre",
            "footprintTargetM": TARGET_FOOTPRINT_M,
            "gridM": GRID_M,
            "pivot": "bottom corner at (0,0,0)",
            "scaling": "uniform base scale to 4 m, then per-axis snap to 0.25 m grid",
        },
        "geometry": geom,
        "textures": textures,
        "provenance": provenance,
        "outputGlb": {
            "file": os.path.basename(out_glb), "path": out_glb,
            "sha256": glb_check["sha256"], "bytes": glb_check["bytes"],
        },
        "glbInspection": glb_check,
        "checks": {
            "singleMesh": geom["meshCount"] == 1,
            "triangleCountPreserved": geom["triangles"] == 3998,
            "gridSnapped": all(abs(v / GRID_M - round(v / GRID_M)) < 1e-5
                               for v in geom["normalizedDimsM"]),
            "pivotAtBottomCorner": geom["normalizedMinM"] == [0.0, 0.0, 0.0],
            "fiveMapsPresent": len(paths) == 5,
            "glbAllFourChannels": all(glb_check["channels"].values()),
        },
        "scopeNote": (
            "Self-consistency of geometry + PBR channels only. Does NOT claim G3/G4 "
            "pass, engine import pass, or production readiness."
        ),
        "elapsedSeconds": round(time.time() - t0, 2),
    }
    result["checks"]["allLocalChecks"] = all(v for k, v in result["checks"].items()
                                             if k != "allLocalChecks")

    manifest = os.path.join(out, "repair-shop-normalize.manifest.json")
    with open(manifest, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    log("manifest -> " + manifest)
    print("RESULT_JSON " + json.dumps({
        "geometry": geom, "channels": glb_check["channels"],
        "gltfYupBounds": glb_check["gltfYupBounds"],
        "checks": result["checks"], "glbBytes": glb_check["bytes"],
    }, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()

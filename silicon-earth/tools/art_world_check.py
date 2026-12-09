#!/usr/bin/env python3
"""art_world_check.py — 首街美术 / 世界坐标机检（唯一参数源 = CONTRACTS/art-world-v1.json）

用法：
  python tools/art_world_check.py                     # 只校验参数表自身（派生值 / 整除关系）
  python tools/art_world_check.py --root <sample_dir> # 追加校验一份导出的首街样板
  python tools/art_world_check.py --root <sample_dir> --json   # 机读结论

校验项（任一 FAIL 即退出码 1）：
  1 参数：16:9 宽、26/sin55° 地面纵深、12m×96=1152px、48=4×12、24×0.5=12、25=24+1
  2 样板：cameraDigest 与参数表一致；16 块齐全
  3 地形：每块 625 个高度（毫米、0.05m 倍数、范围内）、576 个通行格
  4 跨块：相邻块共享边界顶点高度逐位相等（无断缝）
  5 通行：从人行道格 BFS 到门口格，单步高差 ≤ 0.2m
  6 挂点：雨棚挂点与门锚点水平偏差 ≤ 0.125m，垂直落在门顶 +0.2~0.6m
  7 朝向：占位件与贴片只允许 0/90/180/270
  8 换材质：结构哈希前后一致（通行与碰撞不随材质变）
  9 贴片：清单带 cameraDigest 与二维锚点

退出码：0 全绿 / 1 有失败 / 2 参数错
"""
import argparse
import hashlib
import json
import math
import os
import sys


FAILS = []
PASSES = 0


def ok(cond, msg):
    global PASSES
    if cond:
        PASSES += 1
    else:
        FAILS.append(msg)
    return bool(cond)


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def canon(doc):
    return json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha(doc):
    return "sha256:" + hashlib.sha256(canon(doc).encode("utf-8")).hexdigest()


def check_params(P):
    cam, ws, ter, ras, fx = P["camera"], P["workshop"], P["terrain"], P["raster"], P["fixtures"]
    ortho = cam["orthographicSize"]
    aspect = cam["aspect"]
    width = 2.0 * ortho * aspect
    depth = 2.0 * ortho / math.sin(math.radians(cam["eulerDeg"]["x"]))

    ok(abs(width - cam["viewM"]["width"]) < 0.01, f"视宽 {width:.4f} ≠ 参数表 {cam['viewM']['width']}")
    ok(abs(depth - cam["groundFootprintM"]["depth"]) < 0.01, f"地面纵深 {depth:.4f} ≠ 参数表 {cam['groundFootprintM']['depth']}")
    ok(abs(cam["viewM"]["height"] - 2 * ortho) < 1e-9, "视高必须 = 2 × Orthographic Size")
    ok(ws["domainM"] == ws["blocksPerSide"] * ws["blockM"], "工坊域必须 = 块数 × 块边长")
    ok(abs(ter["cellsPerBlock"] * ter["cellM"] - ws["blockM"]) < 1e-9, "地形格数 × 格宽 必须 = 块边长")
    ok(ter["vertsPerSide"] == ter["cellsPerBlock"] + 1, "顶点数必须 = 格数 + 1（共享边界）")
    ok(ras["pxPerBlock"] == ws["blockM"] * ras["pxPerM"], "每块像素必须 = 块边长 × px/m")
    ok(ras["ppu"] == ras["pxPerM"], "PPU 必须 = px/m（1 单位 = 1 米）")
    ok(abs(ras["pxPerBlock"] - ras["spritePixels"]) < 1e-9, "贴片像素必须 = 每块像素")
    ok(P["units"]["engineUnitMeters"] == 1, "1 引擎单位必须 = 1 世界米")
    ok(P["units"]["coordStorage"]["unit"] == "mm", "世界坐标必须存整数毫米")
    ok(set(P["placement"]["worldRotationsDeg"]) == {0, 90, 180, 270}, "世界朝向只允许 0/90/180/270")
    ok(P["placement"]["cameraYawIsProjectionOnly"] is True, "相机 25° 必须声明为「仅投影」")
    ok(P["anchors"]["requiresCameraDigest"] is True, "贴片必须要求 cameraDigest")
    ok(fx["curbHeightM"] > 0 and fx["stepUpToleranceM"] >= fx["curbHeightM"], "路沿高必须 ≤ 单步容差（能走上去）")
    return sha(cam)


def block_path(root, bid):
    return os.path.join(root, "blocks", bid + ".json")


def check_sample(P, root, cam_digest):
    S = load_json(os.path.join(root, "sample.json"))
    ws, ter = P["workshop"], P["terrain"]
    N = ws["blocksPerSide"]
    cells = ter["cellsPerBlock"]
    verts = ter["vertsPerSide"]

    ok(S.get("schema") == "flux.art-sample/1", "sample.json schema 必须是 flux.art-sample/1")
    ok(S.get("cameraDigest") == cam_digest, "sample.cameraDigest 与参数表不一致")

    blocks = {}
    global_verts = {}
    for bz in range(N):
        for bx in range(N):
            bid = f"b{bx}_{bz}"
            p = block_path(root, bid)
            if not ok(os.path.exists(p), f"缺块 {bid}"):
                continue
            B = load_json(p)
            blocks[(bx, bz)] = B
            ok(B.get("schema") == "flux.terrain-block/1", f"{bid} schema 错")
            ok(len(B.get("heights", [])) == verts * verts, f"{bid} 高度数必须 {verts*verts}")
            ok(len(B.get("walkable", [])) == cells * cells, f"{bid} 通行格数必须 {cells*cells}")

            hmin, hmax = P["terrain"]["heightRangeM"]["min"], P["terrain"]["heightRangeM"]["max"]
            for h in B.get("heights", []):
                if not (isinstance(h, int) and h % 50 == 0):
                    ok(False, f"{bid} 高度 {h} 必须是 50mm 的整数倍（毫米存储）")
                    break
            else:
                ok(True, f"{bid} 高度全部对齐 0.05m")

            ox, oz = bx * ws["blockM"], bz * ws["blockM"]
            for j in range(verts):
                for i in range(verts):
                    x = round((ox + i * ter["cellM"]) * 1000)
                    z = round((oz + j * ter["cellM"]) * 1000)
                    h = B["heights"][j * verts + i]
                    if not (hmin * 1000 <= h <= hmax * 1000):
                        ok(False, f"{bid} 顶点 ({i},{j}) 高度 {h}mm 越界")
                    global_verts.setdefault((x, z), set()).add(h)

    bad = [(k, v) for k, v in global_verts.items() if len(v) > 1]
    ok(len(bad) == 0, f"跨块共享顶点高度不一致（断缝）共 {len(bad)} 处，例：{bad[:3]}")

    # 通行 BFS：全球格网
    GX = N * cells
    walk = [[False] * GX for _ in range(GX)]
    hcell = [[0.0] * GX for _ in range(GX)]
    for (bx, bz), B in blocks.items():
        for j in range(cells):
            for i in range(cells):
                gi, gj = bx * cells + i, bz * cells + j
                walk[gj][gi] = bool(B["walkable"][j * cells + i])
                q = [(i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1)]
                hs = [B["heights"][jj * verts + ii] for ii, jj in q]
                hcell[gj][gi] = sum(hs) / 4.0 / 1000.0

    route = S.get("route")
    if ok(isinstance(route, dict) and "from" in route and "to" in route, "sample.route 缺 from/to（米坐标）"):
        def cell_of(pt):
            return (int(pt[0] / ter["cellM"]), int(pt[1] / ter["cellM"]))

        sx, sz = cell_of(route["from"])
        tx, tz = cell_of(route["to"])
        ok(0 <= sx < GX and 0 <= sz < GX and 0 <= tx < GX and 0 <= tz < GX, "route 端点越界")
        if 0 <= sx < GX and 0 <= sz < GX and 0 <= tx < GX and 0 <= tz < GX:
            ok(walk[sz][sx], "route 起点不可通行")
            ok(walk[tz][tx], "route 终点（门口）不可通行")
            seen = {(sx, sz)}
            stack = [(sx, sz)]
            tol = P["fixtures"]["stepUpToleranceM"]
            while stack:
                cx, cz = stack.pop()
                for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, nz = cx + dx, cz + dz
                    if not (0 <= nx < GX and 0 <= nz < GX) or (nx, nz) in seen:
                        continue
                    if not walk[nz][nx]:
                        continue
                    if abs(hcell[nz][nx] - hcell[cz][cx]) > tol:
                        continue
                    seen.add((nx, nz))
                    stack.append((nx, nz))
            ok((tx, tz) in seen, "从人行道走不到门口（通行或高差挡路）")

    # 锚点：门 / 雨棚
    anchors = {}
    for B in blocks.values():
        for a in B.get("anchors", []):
            anchors[a["id"]] = a
    door, awn = anchors.get("door"), anchors.get("awning")
    if ok(door is not None and awn is not None, "缺 door / awning 锚点"):
        dx = abs(awn["posMm"]["x"] - door["posMm"]["x"]) / 1000.0
        dz = abs(awn["posMm"]["z"] - door["posMm"]["z"]) / 1000.0
        ok(max(dx, dz) <= P["voxel"]["attachmentSnapM"], f"雨棚挂点与门水平偏差 {max(dx,dz):.3f}m > 0.125m")
        dy = (awn["posMm"]["y"] - door["posMm"]["y"]) / 1000.0
        top = P["fixtures"]["doorHeightM"]
        ok(top + 0.2 - 0.001 <= dy <= top + 0.6 + 0.001, f"雨棚挂点高 {dy:.2f}m 必须落在门顶 +0.2~0.6m")

    for (bx, bz), B in blocks.items():
        for o in B.get("occupiers", []):
            ok(o.get("rotDeg") in P["placement"]["worldRotationsDeg"], f"{o.get('id')} 朝向 {o.get('rotDeg')} 非法")

    # 换材质：结构哈希不变
    swap = S.get("swap")
    if ok(isinstance(swap, dict) and "before" in swap and "after" in swap, "sample.swap 缺 before/after"):
        struct = []
        for (bx, bz), B in sorted(blocks.items()):
            struct.append({
                "block": [bx, bz],
                "heights": B["heights"],
                "walkable": B["walkable"],
                "occupiers": [{k: o[k] for k in ("id", "kind", "footprintMm", "heightMm", "rotDeg")} for o in B.get("occupiers", [])],
                "anchors": B.get("anchors", []),
            })
        h = sha(struct)
        ok(swap["before"] == swap["after"] == h, "换材质前后结构哈希不等（通行/碰撞会变）")

    sp = os.path.join(root, "sprites")
    if os.path.isdir(sp):
        for name in sorted(os.listdir(sp)):
            if not name.endswith(".json"):
                continue
            M = load_json(os.path.join(sp, name))
            ok(M.get("cameraDigest") == cam_digest, f"贴片 {name} cameraDigest 不一致")
            ok(M.get("rotationDeg") in P["placement"]["worldRotationsDeg"], f"贴片 {name} 朝向非法")
            ok(isinstance(M.get("anchor"), dict) and "x" in M["anchor"] and "y" in M["anchor"], f"贴片 {name} 缺二维锚点")


# ───────────────────────── 96×48 连续建造样板（sample/2） ─────────────────────────

def _hash_state(P, state, NX, NZ, cells, verts):
    arr = []
    for bx in range(NX):
        for bz in range(NZ):
            bid = f"b{bx}_{bz}"
            arr.append({
                "block": [bx, bz],
                "heights": state["heights"][bid],
                "walkable": state["walkable"][bid],
                "occupiers": [{k: o[k] for k in ("id", "kind", "footprintMm", "heightMm", "rotDeg")}
                              for o in state["occupiers"].get(bid, [])],
                "anchors": state["anchors"].get(bid, []),
            })
    return sha(arr)


def check_sample2(P, root, cam_digest):
    S = load_json(os.path.join(root, "sample.json"))
    B = P["workshop"]["blockM"]
    CELL = P["terrain"]["cellM"]
    CELLS = P["terrain"]["cellsPerBlock"]
    VERTS = P["terrain"]["vertsPerSide"]
    ws = S.get("workspace") or {}
    NX, NZ = (ws.get("blocksPerSide") or [0, 0])[:2]

    ok(S.get("schema") == "flux.art-sample/2", "sample schema 必须是 flux.art-sample/2")
    ok(S.get("cameraDigest") == cam_digest, "sample.cameraDigest 与参数表不一致")
    ok(ws.get("widthM") == 96 and ws.get("depthM") == 48, "工作区必须是 96×48 m")
    ok(len(ws.get("plots") or []) == 2, "必须恰好 2 个 48m 编辑地块")
    ok(NX * NZ == 32 and NX == 8 and NZ == 4, f"必须是 8×4=32 个 12m 块，实际 {NX}×{NZ}")
    ok(ws.get("blockM") == B, "装配块边长必须是 12m")

    # 读块（正序 + 逆序各读一次，验加载顺序无关）
    def load_blocks(order):
        st = {"heights": {}, "walkable": {}, "surfaces": {}, "occupiers": {}, "anchors": {}}
        for bx, bz in order:
            bid = f"b{bx}_{bz}"
            p = os.path.join(root, "blocks", bid + ".json")
            if not os.path.exists(p):
                ok(False, f"缺块 {bid}")
                continue
            Bk = load_json(p)
            st["heights"][bid] = Bk["heights"]
            st["walkable"][bid] = Bk["walkable"]
            st["surfaces"][bid] = Bk.get("surfaces") or []
            st["occupiers"][bid] = Bk.get("occupiers") or []
            st["anchors"][bid] = Bk.get("anchors") or []
        return st

    fwd = [(bx, bz) for bx in range(NX) for bz in range(NZ)]
    state = load_blocks(fwd)
    state_rev = load_blocks(list(reversed(fwd)))
    ok(_hash_state(P, state, NX, NZ, CELLS, VERTS) == _hash_state(P, state_rev, NX, NZ, CELLS, VERTS),
       "两种加载顺序得到的世界不一致")

    # 地形：共享边界顶点 + 0.05m 对齐
    gv = {}
    for (bx, bz), _ in [(k, 1) for k in fwd]:
        bid = f"b{bx}_{bz}"
        hs = state["heights"].get(bid) or []
        ok(len(hs) == VERTS * VERTS, f"{bid} 高度数必须 {VERTS*VERTS}")
        ok(all(isinstance(h, int) and h % 50 == 0 for h in hs), f"{bid} 高度必须 50mm 整数倍")
        for j in range(VERTS):
            for i in range(VERTS):
                x = round((bx * B + i * CELL) * 1000)
                z = round((bz * B + j * CELL) * 1000)
                gv.setdefault((x, z), set()).add(hs[j * VERTS + i])
    bad = [(k, v) for k, v in gv.items() if len(v) > 1]
    ok(not bad, f"跨块共享顶点高度不一致（断缝）{len(bad)} 处，例 {bad[:3]}")

    # 道路：走廊内高度 0；两条路沿沿线高度一致（相邻块对得上）
    road = S.get("road") or {}
    z0 = (road.get("points") or [[0, 0]])[0][1] - road.get("widthM", 12) / 2
    z1 = z0 + road.get("widthM", 12)
    inside = [(x, z, h) for (x, z), hs in gv.items() if z0 * 1000 < z < z1 * 1000 for h in hs]
    ok(inside and all(h == 0 for _, _, h in inside), "道路走廊内顶点必须全部为 0（未整平）")
    for cz, name in ((z0, "南路沿"), (z1, "北路沿")):
        vals = {h for (x, z), hs in gv.items() if z == round(cz * 1000) for h in hs}
        ok(len(vals) == 1, f"{name}沿线高度不一致：{sorted(vals)}")

    # 跨界建筑：单一实例，两个块引用同一几何
    inst = (S.get("instances") or {}).get("bld-01")
    if ok(inst is not None, "缺跨界建筑实例 bld-01"):
        ok(len(inst["blocks"]) >= 2, "bld-01 必须被 ≥2 个块引用（跨界）")
        seen = []
        for bid in inst["blocks"]:
            occ = [o for o in (state["occupiers"].get(bid) or []) if o.get("instanceRef") == "bld-01"]
            ok(len(occ) == 1, f"{bid} 必须引用一次 bld-01（实际 {len(occ)}）")
            for o in occ:
                seen.append((o["footprintMm"]["w"], o["footprintMm"]["h"], o["heightMm"], o["rotDeg"]))
        ok(len(set(seen)) == 1, f"bld-01 各块几何不一致：{set(seen)}")
        # 其他块不得出现同 id 的不同实例
        for bid, occ in state["occupiers"].items():
            for o in occ:
                if o.get("id") == "bld-01" and bid not in inst["blocks"]:
                    ok(False, f"{bid} 也放了 bld-01（重复实例）")

    # 通行：路 → 门，且经过雨棚下方
    route = S.get("route") or {}
    GX, GZ = NX * CELLS, NZ * CELLS
    walk = [[False] * GX for _ in range(GZ)]
    hcell = [[0.0] * GX for _ in range(GZ)]
    for bx in range(NX):
        for bz in range(NZ):
            bid = f"b{bx}_{bz}"
            w = state["walkable"].get(bid) or [False] * (CELLS * CELLS)
            hs = state["heights"].get(bid) or [0] * (VERTS * VERTS)
            for j in range(CELLS):
                for i in range(CELLS):
                    gi, gj = bx * CELLS + i, bz * CELLS + j
                    walk[gj][gi] = bool(w[j * CELLS + i])
                    four = [hs[jj * VERTS + ii] for ii, jj in ((i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1))]
                    hcell[gj][gi] = sum(four) / 4.0 / 1000.0

    if ok("from" in route and "to" in route and "underAwning" in route, "route 缺 from/to/underAwning"):
        def cell_of(pt):
            return (int(pt[0] / CELL), int(pt[1] / CELL))
        sx, sz = cell_of(route["from"])
        tx, tz = cell_of(route["to"])
        tol = P["fixtures"]["stepUpToleranceM"]
        seen = {(sx, sz)}
        stack = [(sx, sz)]
        parent = {}
        while stack:
            cx, cz = stack.pop()
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, nz = cx + dx, cz + dz
                if not (0 <= nx < GX and 0 <= nz < GZ) or (nx, nz) in seen:
                    continue
                if not walk[nz][nx] or abs(hcell[nz][nx] - hcell[cz][cx]) > tol:
                    continue
                seen.add((nx, nz))
                parent[(nx, nz)] = (cx, cz)
                stack.append((nx, nz))
        ok((tx, tz) in seen, "居民从马路走不到店门口")
        if (tx, tz) in seen:
            path, cur = [], (tx, tz)
            while cur != (sx, sz):
                path.append(cur)
                cur = parent[cur]
            path.append((sx, sz))
            ux, uz = route["underAwning"]
            dmin = min(max(abs((cx + 0.5) * CELL - ux), abs((cz + 0.5) * CELL - uz)) for cx, cz in path)
            ok(dmin <= 0.6, f"路径未经过雨棚下方（最近 {dmin:.2f}m）")

    # 整笔撤销 / 重做 / 保存：按 stages 补丁回放
    hist = S.get("history") or {}
    stages = S.get("stages") or []
    if ok(isinstance(stages, list) and len(stages) >= 2 and "baseHash" in hist and "finalHash" in hist, "stages/history 缺失"):
        # 前进
        st = {"heights": {}, "walkable": {}, "surfaces": {}, "occupiers": {}, "anchors": {}}
        for bx in range(NX):
            for bz in range(NZ):
                bid = f"b{bx}_{bz}"
                Bk = load_json(os.path.join(root, "blocks", bid + ".json"))
                for f in st:
                    st[f][bid] = Bk[f] if f in Bk else ([] if f in ("occupiers", "anchors", "surfaces") else None)
        final = _hash_state(P, st, NX, NZ, CELLS, VERTS)
        ok(final == hist["finalHash"], "落盘状态与 history.finalHash 不一致（保存不可复现）")

        cur = {f: {bid: (json.loads(json.dumps(v)) if isinstance(v, (list, dict)) else v) for bid, v in st[f].items()} for f in ("heights", "walkable", "surfaces", "occupiers", "anchors")}
        for s in reversed(stages):
            for bid, patch in (s.get("blocks") or {}).items():
                for f, ab in patch.items():
                    cur[f][bid] = json.loads(json.dumps(ab["from"]))
        ok(_hash_state(P, cur, NX, NZ, CELLS, VERTS) == hist["baseHash"], "整笔撤销后未回到 baseHash")

        for s in stages:
            for bid, patch in (s.get("blocks") or {}).items():
                for f, ab in patch.items():
                    cur[f][bid] = json.loads(json.dumps(ab["to"]))
        ok(_hash_state(P, cur, NX, NZ, CELLS, VERTS) == hist["finalHash"], "重做后未回到 finalHash")

        # 跨块笔画必须真的跨块
        for s in stages:
            if s.get("tool") in ("terrain", "road"):
                ok(len(s.get("blocks") or {}) >= 2, f"笔画 {s.get('id')} 只影响 1 块，不能证明跨块整笔")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=None, help="导出的首街样板目录")
    ap.add_argument("--params", default=None, help="art-world-v1.json 路径")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    params_path = a.params or os.path.join(here, "..", "CONTRACTS", "art-world-v1.json")
    if not os.path.exists(params_path):
        print("FAIL 找不到参数表：" + params_path)
        return 2

    P = load_json(params_path)
    ok(P.get("schema") == "flux.art-world/1", "参数表 schema 必须是 flux.art-world/1")
    cam_digest = check_params(P)

    if a.root:
        sample_path = os.path.join(a.root, "sample.json")
        schema = ""
        try:
            schema = (load_json(sample_path) or {}).get("schema", "")
        except Exception:
            schema = ""
        if schema == "flux.art-sample/2":
            check_sample2(P, a.root, cam_digest)
        else:
            check_sample(P, a.root, cam_digest)

    verdict = {"cameraDigest": cam_digest, "passes": PASSES, "failures": FAILS, "ok": not FAILS}
    if a.json:
        print(json.dumps(verdict, ensure_ascii=False, indent=1))
    else:
        for f in FAILS:
            print("FAIL " + f)
        print(f"{'PASS' if not FAILS else 'FAIL'} {PASSES} 项通过 · {len(FAILS)} 项失败")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())

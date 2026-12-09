"""Validate the fresh art/world profile and its coordinate invariants."""
import argparse
import hashlib
import json
from math import cos, radians, sin
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "CONTRACTS" / "art-world-v1.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_profile(path):
    profile = json.loads(path.read_text(encoding="utf-8-sig"))
    require(profile["schema"] == "silicon-earth.art-world/1", "unknown art/world profile")
    axes = profile["coordinateSystem"]
    require(axes == {"ground": "XZ", "height": "Y", "storage": "integer-millimetres",
                     "metresPerEngineUnit": 1}, "invalid coordinate system")
    grid = profile["grid"]
    sizes = [grid[name] for name in ("plotMm", "chunkMm", "terrainCellMm",
                                    "structureVoxelMm", "detailSnapMm")]
    require(all(type(size) is int and size > 0 for size in sizes), "grid sizes must be positive integers")
    require(all(parent % child == 0 for parent, child in zip(sizes, sizes[1:])), "grid sizes must nest")
    height = grid["terrainHeightSnapMm"]
    require(type(height) is int and height > 0 and 150 % height == 0
            and 200 % height == 0, "height step cannot express curb and stair")
    require(grid["heightSamples"] == "shared-grid-vertices", "unsupported height sampling")
    camera, art = profile["camera"], profile["art"]
    require(camera["projection"] == "orthographic" and camera["rollDeg"] == 0
            and 0 < camera["pitchDeg"] < 90 and -180 <= camera["yawDeg"] <= 180
            and camera["orthoSizeM"] > 0 and camera["followDistanceM"] > 0,
            "invalid orthographic camera")
    require(camera["referenceAspect"] == [16, 9], "unsupported reference aspect")
    require(type(art["sourcePixelsPerMetre"]) is int and art["sourcePixelsPerMetre"] > 0
            and art["spritePPU"] == art["sourcePixelsPerMetre"]
            and art["anchor"] == "screen-xy", "invalid sprite scale or anchor")
    require(art["placementYawDeg"] == [0, 90, 180, 270], "invalid placement yaw")
    return profile


def chunk_of(x_mm, z_mm, chunk_mm):
    return x_mm // chunk_mm, z_mm // chunk_mm


def height_vertex(chunk, index, cells):
    return tuple(c * cells + i for c, i in zip(chunk, index))


def report(profile):
    grid, camera, art = profile["grid"], profile["camera"], profile["art"]
    cells = grid["chunkMm"] // grid["terrainCellMm"]
    require(chunk_of(-1, -1, grid["chunkMm"]) == (-1, -1), "negative chunk ownership")
    require(chunk_of(0, 0, grid["chunkMm"]) == (0, 0), "half-open origin boundary")
    require(chunk_of(grid["chunkMm"], 0, grid["chunkMm"]) == (1, 0), "east chunk ownership")
    for offset in range(cells + 1):
        require(height_vertex((-1, 0), (cells, offset), cells) ==
                height_vertex((0, 0), (0, offset), cells), "west/east height boundary mismatch")
        require(height_vertex((0, -1), (offset, cells), cells) ==
                height_vertex((0, 0), (offset, 0), cells), "south/north height boundary mismatch")
    plane_height = 2 * camera["orthoSizeM"]
    pitch, yaw = radians(camera["pitchDeg"]), radians(camera["yawDeg"])
    metres = grid["chunkMm"] / 1000
    projection_width = metres * (abs(cos(yaw)) + abs(sin(yaw)))
    density = art["sourcePixelsPerMetre"]
    camera_identity = {"camera": camera, "density": density,
                       "metresPerEngineUnit": profile["coordinateSystem"]["metresPerEngineUnit"]}
    digest = hashlib.sha256(json.dumps(camera_identity, sort_keys=True,
                                       separators=(",", ":")).encode("utf-8")).hexdigest()
    return {
        "profile": profile["schema"],
        "cameraDigest": "sha256:" + digest,
        "chunksPerPlotAxis": grid["plotMm"] // grid["chunkMm"],
        "terrainCellsPerChunkAxis": cells,
        "terrainVerticesPerChunkAxis": cells + 1,
        "viewPlaneMetres": [round(plane_height * 16 / 9, 3), plane_height],
        "groundDepthAlongCameraMetres": round(plane_height / sin(pitch), 3),
        "flatChunkProjectedSpanPx": [round(projection_width * density, 2),
                                     round(projection_width * sin(pitch) * density, 2)],
        "checks": ["grid nesting", "curb and stair height", "negative chunk ownership",
                   "shared east/west and north/south height vertices", "camera and art units"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", nargs="?", type=Path, default=PROFILE)
    args = parser.parse_args()
    try:
        print(json.dumps(report(load_profile(args.profile)), indent=2))
    except (KeyError, TypeError, ValueError, OSError) as error:
        parser.exit(1, f"art/world profile rejected: {error}\n")

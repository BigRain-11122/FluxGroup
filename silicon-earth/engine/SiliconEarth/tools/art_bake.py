"""Bake a reproducible camera comparison with the upstream UGC renderer."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[1]
CHANNELS = "beauty albedo normal depth mask material emissive ao".split()


def bake(output, angles, density):
    units = json.loads((ROOT / "ugc/world.units.json").read_text(encoding="utf-8"))
    camera = units["camera"]
    if (camera["projection"], camera["yawDeg"]) != ("orthographic", 0):
        raise ValueError("Current voxel renderer requires an orthographic, north-up camera")
    tile = units["world"]["tileMeters"]
    models = ("shop-repair", "ground-road", "ground-sidewalk", "lamp-street", "tree-street")
    output.mkdir(parents=True, exist_ok=False)
    profiles = {}
    for pitch in angles:
        folder = output / str(pitch)
        subprocess.run(["node", str(ROOT / "ugc/tools/voxel-render2.mjs"), "--out", str(folder),
                        "--models", ",".join(models), "--pitch", str(pitch),
                        "--tile", str(tile), "--pxm", str(density)], check=True)
        files = {}
        for name in models:
            stem = f"{name}-p{pitch}-x{density}"
            metadata = folder / f"{stem}.gb.json"
            meta = json.loads(metadata.read_text(encoding="utf-8"))
            if (meta["projection"], meta["pitchDeg"], meta["yawDeg"], meta["pxPerMeter"]) != (
                    "orthographic", pitch, 0, density):
                raise ValueError(f"Projection mismatch: {metadata}")
            paths = [metadata]
            for channel in CHANNELS:
                path = folder / f"{stem}.{channel}.png"
                png = path.read_bytes()
                if png[12:16] != b"IHDR" or struct.unpack(">II", png[16:24]) != (meta["width"], meta["height"]):
                    raise ValueError(f"Channel dimensions mismatch: {path}")
                paths.append(path)
            for path in paths:
                files[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        profiles[str(pitch)] = files
    (output / "manifest.json").write_text(json.dumps({
        "tile_m": tile, "density_px_per_m": density, "baseline_pitch_deg": camera["pitchDeg"],
        "profiles": profiles,
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New output directory")
    parser.add_argument("--pitch", nargs="+", type=int, default=[50, 60, 70])
    parser.add_argument("--density", type=int, default=32)
    args = parser.parse_args()
    if len(set(args.pitch)) != len(args.pitch) or any(not 1 <= angle <= 89 for angle in args.pitch):
        parser.error("Camera angles must be distinct and between 1 and 89 degrees")
    if not 1 <= args.density <= 96:
        parser.error("Density must be between 1 and 96 px/m")
    bake(args.output.resolve(), args.pitch, args.density)

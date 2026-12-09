"""Build a local, periodic basalt paving material for the first-street art proof."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


def noise(rng, size, lattice):
    table = rng.random((lattice, lattice))
    position = np.arange(size) * lattice / size
    cell = position.astype(int)
    t = position - cell
    t = t * t * (3 - 2 * t)
    next_cell = (cell + 1) % lattice
    columns = table[:, cell] * (1 - t) + table[:, next_cell] * t
    return columns[cell] * (1 - t[:, None]) + columns[next_cell] * t[:, None]


def bake(output, size, seed):
    rng = np.random.default_rng(seed)
    output.mkdir(parents=True, exist_ok=False)
    y, x = np.indices((size, size), dtype=np.float64)
    stone_width, stone_height = size / 4, size / 6
    row = (y / stone_height).astype(int)
    offset_x = (x + (row % 2) * stone_width / 2) % size
    col = (offset_x / stone_width).astype(int)
    sx, sy = offset_x % stone_width, y % stone_height
    boundary = np.minimum(np.minimum(sx, stone_width - sx), np.minimum(sy, stone_height - sy))
    broad = noise(rng, size, 10) - 0.5
    grain = noise(rng, size, 83) - 0.5
    bevel = np.clip((boundary * 512 / size + grain * 1.0 - 0.9) / 2.8, 0, 1)
    bevel = bevel * bevel * (3 - 2 * bevel)
    tint = rng.uniform(-8, 8, (6, 4))[row, col]
    lightness = tint + broad * 17 + grain * 17 + (rng.random((size, size)) - 0.5) * 6
    mortar = np.array([42, 45, 46]) + grain[..., None] * 10
    basalt = np.array([83, 92, 99]) + lightness[..., None]
    albedo = mortar * (1 - bevel[..., None]) + basalt * bevel[..., None]
    height = bevel * (0.68 + broad * 0.08 + grain * 0.034)
    roughness = np.clip(0.88 - bevel * 0.19 + broad * 0.09 + grain * 0.08, 0, 1)
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 1.35
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 1.35
    normal = np.stack((-dx, dy, np.ones_like(height)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    stone = np.where(bevel >= 0.5, 255, 0)
    maps = {"albedo": albedo, "height": height * 255, "roughness": roughness * 255,
            "normal": (normal * 0.5 + 0.5) * 255, "stone-mask": stone}
    artifacts = {}
    for name, values in maps.items():
        path = output / f"basalt-{name}.png"
        Image.fromarray(np.clip(np.rint(values), 0, 255).astype(np.uint8)).save(path)
        artifacts[name] = {"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    manifest = {"asset": "basalt-paving-proof", "seed": seed, "size": size, "repeat": "xy",
                "colorSpace": {"albedo": "srgb", "data": "linear"}, "maps": artifacts}
    (output / "material.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--size", type=int, default=512, choices=(512, 1024))
    parser.add_argument("--seed", type=int, default=8182401)
    args = parser.parse_args()
    bake(args.output, args.size, args.seed)

"""Render four intentionally grid-limited, original residents from actual solid voxels."""
import argparse
import json
from math import cos, radians, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PALETTE = {
    "white": (217, 231, 228), "edge": (243, 248, 236), "dark": (28, 46, 57),
    "mid": (53, 78, 89), "blue": (42, 113, 192), "cyan": (95, 243, 228),
    "orange": (246, 140, 76), "yellow": (250, 212, 107), "green": (88, 155, 118),
    "lime": (142, 199, 122), "violet": (134, 115, 195),
}
NORMALS = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def character(parts):
    cells = {}
    for tag, xmin, ymin, zmin, width, height, depth in parts:
        for x in range(xmin, xmin + width):
            for y in range(ymin, ymin + height):
                for z in range(zmin, zmin + depth):
                    cells[x, y, z] = tag
    return cells


def residents():
    yield "维修工", "宽肩与工具臂", character([
        ("dark",-3,0,-2,3,2,5),("dark",1,0,-2,3,2,5),
        ("white",-3,2,-1,3,3,4),("white",1,2,-1,3,3,4),
        ("mid",-3,5,-2,7,2,5),("white",-4,7,-2,9,4,5),
        ("blue",-4,10,-2,9,1,5),("edge",-3,9,-3,6,1,1),
        ("orange",2,7,-3,2,2,1),("white",-2,11,-2,5,3,4),
        ("edge",-1,14,-1,3,1,2),("dark",-2,12,-3,5,2,1),
        ("cyan",-1,12,-4,3,1,1),("orange",-6,8,-1,2,3,4),
        ("white",5,8,-1,2,3,4),("mid",-6,6,-2,2,2,3),
        ("blue",5,6,-1,2,2,3),("dark",5,5,-2,2,1,2),
        ("mid",5,8,-4,2,1,3),("cyan",5,8,-5,2,1,1),
        ("blue",-3,7,3,7,3,1)
    ])
    yield "配送员", "窄躯干与高背包", character([
        ("dark",-2,0,-3,2,2,4),("dark",1,0,0,2,2,4),
        ("white",-2,2,-2,2,4,2),("white",1,2,0,2,4,2),
        ("blue",-2,6,-1,5,2,3),("white",-2,8,-2,5,3,4),
        ("mid",-1,11,-1,3,1,2),("white",-2,12,-2,5,3,4),
        ("dark",-2,13,-3,5,1,1),("cyan",-1,13,-4,3,1,1),
        ("yellow",-2,8,2,5,6,4),("edge",-2,13,2,5,1,4),
        ("orange",-3,9,2,1,3,4),("orange",3,9,2,1,3,4),
        ("white",-3,8,-2,1,3,2),("white",3,8,-1,1,3,2),
        ("mid",-4,7,-3,2,1,2),("mid",3,7,0,2,1,2),
        ("cyan",2,10,-3,1,1,1),
    ])
    yield "园艺居民", "矮身与侧挂培育盒", character([
        ("dark",-3,0,-2,3,2,4),("dark",1,0,-2,3,2,4),
        ("green",-3,2,-1,7,3,4),("white",-4,5,-2,9,4,5),
        ("green",-4,6,-3,9,2,1),("white",-2,9,-2,5,3,4),
        ("dark",-2,10,-3,5,1,1),("cyan",0,10,-4,2,1,1),
        ("lime",-2,12,-1,5,1,3),("green",-5,6,-1,1,2,2),
        ("mid",5,5,-1,1,3,3),("white",6,4,-2,4,2,5),
        ("cyan",6,6,-2,4,1,5),("green",7,7,0,1,3,1),
        ("lime",6,8,-1,1,1,3),("green",8,9,0,2,1,1),
        ("lime",7,10,0,1,1,1)
    ])
    yield "街道清扫员", "低重心与宽滚刷", character([
        ("dark",-5,0,-2,2,4,6),("dark",4,0,-2,2,4,6),
        ("mid",-6,1,-1,1,2,3),("mid",6,1,-1,1,2,3),
        ("white",-4,2,-3,9,4,8),("edge",-3,6,-2,7,1,6),
        ("blue",-2,7,-1,5,1,4),("cyan",-1,8,0,3,1,2),
        ("dark",-3,4,-4,7,2,1),("cyan",-2,4,-5,5,1,1),
        ("orange",-4,2,-4,9,1,1),("mid",-4,1,-5,9,1,2),
        ("yellow",-4,0,-6,9,1,2),("white",-4,5,2,2,2,3),
        ("white",3,5,2,2,2,3)
    ])


class Camera:
    def __init__(self, spec):
        p, y = radians(spec["pitchDeg"]), radians(spec["yawDeg"])
        self.forward = np.array([cos(p) * sin(y), -sin(p), cos(p) * cos(y)])
        self.right = np.array([cos(y), 0, -sin(y)])
        self.up = np.cross(self.forward, self.right)

    def project(self, points):
        return np.column_stack((points @ self.right, -(points @ self.up), points @ self.forward))


def voxel_faces(cells, camera):
    light = np.array([-0.48, 0.8, -0.36])
    faces = []
    for cell, material in cells.items():
        origin = np.array(cell, dtype=float)
        for direction in NORMALS:
            normal = np.array(direction)
            if normal @ camera.forward >= 0 or tuple(origin + normal) in cells:
                continue
            axis = int(np.nonzero(normal)[0][0])
            side = [i for i in range(3) if i != axis]
            corner = origin + np.maximum(normal, 0)
            u, v = np.eye(3)[side]
            vertices = np.array([corner, corner + u, corner + u + v, corner + v])
            exposure = 0.68 + 0.30 * max(0, normal @ light) + (0.05 if axis == 1 else 0)
            color = np.array(PALETTE[material]) * exposure
            if material == "cyan":
                color = np.array(PALETTE[material])
            faces.append((camera.project(vertices), np.minimum(255, color).astype(np.uint8)))
    return faces


def triangle(vertices, color, pixels, depth):
    lo = np.maximum(np.floor(vertices[:, :2].min(axis=0)).astype(int), 0)
    hi = np.minimum(np.ceil(vertices[:, :2].max(axis=0)).astype(int), [depth.shape[1], depth.shape[0]])
    if np.any(hi <= lo):
        return
    x, y = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5)
    a, b, c = vertices
    ab, ac = b - a, c - a
    den = ab[0] * ac[1] - ab[1] * ac[0]
    if abs(den) < 1e-8:
        return
    s = ((x - a[0]) * ac[1] - (y - a[1]) * ac[0]) / den
    t = (ab[0] * (y - a[1]) - ab[1] * (x - a[0])) / den
    z = a[2] + s * ab[2] + t * ac[2]
    region = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
    area = depth[region]
    visible = (s >= -1e-9) & (t >= -1e-9) & (s + t <= 1 + 1e-9) & (z < area)
    area[visible] = z[visible]
    pixels[region][visible] = [*color, 255]


def render(faces, px_per_cell):
    points = np.concatenate([vertices[:, :2] for vertices, _ in faces])
    base = points.min(axis=0)
    scale = px_per_cell * 2
    width, height = (np.ceil((points.max(axis=0) - base) * scale) + 4).astype(int)
    pixels = np.zeros((height, width, 4), dtype=np.uint8)
    depth = np.full((height, width), np.inf)
    for points, color in faces:
        v = points.copy()
        v[:, :2] = (v[:, :2] - base) * scale + 2
        triangle(v[[0, 1, 2]], color, pixels, depth)
        triangle(v[[0, 2, 3]], color, pixels, depth)
    return Image.fromarray(pixels).resize(((width + 1) // 2, (height + 1) // 2), Image.Resampling.LANCZOS)


def board(output):
    profile = json.loads((ROOT / "CONTRACTS/art-world-v1.json").read_text(encoding="utf-8-sig"))
    spec = profile["camera"]
    cell = profile["grid"]["detailSnapMm"] / 1000
    density = 1080 / (2 * spec["orthoSizeM"]) * cell
    camera = Camera(spec)
    art = Image.new("RGBA", (1440, 900), "#101b25")
    draw = ImageDraw.Draw(art)
    font = Path("C:/Windows/Fonts/msyh.ttc")
    def text(x, y, value, size, color="#edf6f3"):
        draw.text((x, y), value, font=ImageFont.truetype(str(font), size), fill=color)
    text(44, 35, "硅基居民  /  方体素风格样板", 42)
    text(46, 99, f"{cell:g} m 方体素  ·  正交 {spec['pitchDeg']}° / {spec['yawDeg']}°  ·  同一结构与材质语法", 22, "#a9beca")
    stats = []
    for index, (name, brief, cells) in enumerate(residents()):
        faces = voxel_faces(cells, camera)
        hero, game = render(faces, 13.8), render(faces, density)
        left = 44 + index * 346
        draw.rounded_rectangle((left, 166, left + 314, 702), radius=20, fill="#21323d", outline="#3e5662", width=2)
        draw.line((left + 28, 512, left + 286, 512), fill="#526e77", width=1)
        art.alpha_composite(hero, (left + (314 - hero.width)//2, 498 - hero.height))
        text(left + 23, 536, name, 29)
        text(left + 23, 586, brief, 20, "#b9cad0")
        height_cells = max(pos[1] for pos in cells) + 1
        text(left + 23, 630, f"结构高度 {height_cells} 格 · {height_cells * cell:g} m", 18, "#87aebd")
        draw.rounded_rectangle((left, 755, left + 314, 852), radius=12, fill="#243641")
        alpha_box = game.getchannel("A").point(lambda value: 255 if value >= 128 else 0).getbbox()
        visible_height = alpha_box[3] - alpha_box[1]
        art.alpha_composite(game, (left + 26, 803 - game.height//2))
        text(left + 151, 779, name, 18)
        text(left + 151, 805, f"{visible_height} px 剪影高度", 15, "#b9cad0")
        stats.append((name, len(cells), height_cells, visible_height))
    text(45, 713, "1080p 实际显示比例", 21, "#c7dde1")
    if output.exists():
        raise FileExistsError(output)
    art.convert("RGB").save(output)
    for row in stats:
        print(*row, sep=" / ")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    board(parser.parse_args().output)

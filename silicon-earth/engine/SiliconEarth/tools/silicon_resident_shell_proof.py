"""Render one locally authored curved-shell resident without voxel-cube silhouettes."""
import argparse
import json
from math import cos, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
PROFILE = json.loads((ROOT / "CONTRACTS/art-world-v1.json").read_text(encoding="utf-8"))


def surface(name, rgba, roughness, metal=0, emission=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgba, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgba, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Emission Color"].default_value = (*rgba, 1)
    shader.inputs["Emission Strength"].default_value = emission
    return mat


def finish(obj, name, mat, smooth=True):
    obj.name = name
    obj.data.materials.append(mat)
    if smooth:
        for face in obj.data.polygons:
            face.use_smooth = True
    return obj


def ellipsoid(name, point, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=point)
    obj = bpy.context.object
    obj.scale = scale
    return finish(obj, name, mat)


def box(name, point, dimensions, radius, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=point)
    obj = bpy.context.object
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bevel = obj.modifiers.new("Manufactured edge", "BEVEL")
    bevel.width = radius
    bevel.segments = 5
    obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return finish(obj, name, mat, False)


def tapered_shell(name, origin, sections, mat):
    vertices = []
    for z, width, depth, forward in sections:
        for x, y in ((-1,-1),(1,-1),(1,1),(-1,1)):
            vertices.append((origin[0]+x*width/2, origin[1]+forward+y*depth/2, origin[2]+z))
    faces = [(3,2,1,0)]
    for row in range(len(sections)-1):
        a = row*4
        for i in range(4):
            j = (i+1)%4
            faces.append((a+i,a+j,a+4+j,a+4+i))
    a = len(vertices)-4
    faces.append((a,a+1,a+2,a+3))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bevel = obj.modifiers.new("Precision radius", "BEVEL")
    bevel.width = .058
    bevel.segments = 5
    obj.modifiers.new("Panel normals", "WEIGHTED_NORMAL")
    return finish(obj, name, mat, False)


def link(name, start, end, width, depth, bevel, mat):
    a, b = Vector(start), Vector(end)
    delta = b - a
    obj = box(name, (a+b)/2, (width, depth, delta.length), bevel, mat)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = delta.to_track_quat("Z", "Y")
    return obj


def light(name, pos, target, energy, size, color):
    bpy.ops.object.light_add(type="AREA", location=pos)
    obj = bpy.context.object
    obj.name = name
    obj.data.energy, obj.data.shape, obj.data.size = energy, "DISK", size
    obj.data.color = color
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()


def build(output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cream = surface("Satin ceramic", (.60,.75,.74), .51)
    blue = surface("Deep petrol shell", (.015,.13,.19), .44, .23)
    dark = surface("Graphite joints", (.018,.029,.055), .42, .15)
    glass = surface("Smoked optical glass", (.004,.015,.032), .34, .15)
    aqua = surface("Mint status glass", (.028,.89,.58), .28, .08, .65)
    ochre = surface("Amber service identifiers", (.96,.33,.105), .29)
    metal = surface("Pale titanium", (.34,.47,.53), .29, .58)
    stage = surface("Slate backdrop", (.038,.075,.095), .85)
    # Mechanical datum in metres. The tool mount is a grid-aligned, reusable socket.
    socket = Vector((.625,-.25,.875))
    for side in (-1,1):
        hip = (side*.14,.0,.82)
        knee = (side*.205,-.055,.51)
        ankle = (side*.22,.02,.16)
        ellipsoid("Hip bearing", hip, (.115,.102,.12), dark)
        link("Upper leg armor", hip, knee, .215,.24,.075, cream)
        ellipsoid("Knee joint", knee, (.104,.106,.094), dark)
        link("Shin casing", knee, ankle, .21,.23,.065, blue)
        box("Foot sole", (side*.225,-.064,.045), (.25,.37,.09), .037, dark)
        box("Ceramic toe", (side*.225,-.105,.095), (.235,.28,.09), .04, cream)
    ellipsoid("Suspended waist", (0,.02,.82), (.25,.16,.145), dark)
    ellipsoid("Pressure housing", (0,.019,1.075), (.345,.215,.32), blue)
    chest = box("Wraparound chest panel", (0,-.112,1.116), (.51,.243,.376), .116, cream)
    chest.rotation_euler.x = radians(-7)
    box("Service stripe", (-.15,-.235,1.12), (.033,.014,.155), .006, ochre)
    box("Status indicator", (.105,-.233,1.153), (.095,.02,.025), .01, aqua)
    box("Replaceable back battery", (0,.226,1.087), (.32,.14,.39), .06, dark)
    for index in range(3):
        box("Battery heat sink", (0,.3,1.0+index*.072), (.2,.022,.03), .009, metal)
    ellipsoid("Neck gimbal", (0,-.003,1.342), (.15,.12,.09), dark)
    tapered_shell("Sensor shell", (0,-.017,1.37),
        [(0,.31,.26,.025),(.1,.525,.40,0),(.29,.54,.39,.02),(.43,.36,.28,.027)], cream)
    box("Sealed optical strip", (0,-.217,1.565), (.43,.064,.128), .05, glass)
    for x in (-.103,.103):
        box("Split optic", (x,-.252,1.56), (.071,.021,.045), .013, aqua)
    box("Ceramic joint cover", (.271,.04,1.575), (.067,.186,.14), .03, ochre)
    for idx in range(3):
        box("Roof vent marking", (-.055+idx*.05,.032,1.800), (.023,.082,.008), .002, blue)

    for side in (-1,1):
        shoulder = (side*.343,.015,1.205)
        elbow = (side*.47,-.055,1.025)
        wrist = Vector((side*.485,-.196,.84)) if side < 0 else socket
        ellipsoid("Rotary shoulder", shoulder, (.12,.141,.115), dark)
        if side < 0:
            tapered_shell("Service shoulder shield", (side*.403,.008,1.139),
                [(0,.271,.31,0),(.12,.299,.346,0),(.235,.206,.28,.025)], blue)
            box("Shoulder service band", (-.426,-.169,1.283), (.126,.015,.025), .006, ochre)
        else:
            box("Smaller articulated shoulder shell", (side*.375,.008,1.248), (.23,.228,.215), .077, cream)
        link("Upper arm", shoulder, elbow, .152,.17,.055, blue)
        ellipsoid("Arm hinge", elbow, (.08,.083,.09), dark)
        link("Forearm shell", elbow, wrist, .154,.174,.054, cream)
        ellipsoid("Wrist interface", wrist, (.08,.081,.073), dark)
    box("Left gripper palm", (-.49,-.213,.784), (.132,.113,.10), .031, blue)
    for finger in (-1,1):
        link("Left gripper jaw", (-.49+finger*.053,-.236,.777),
             (-.49+finger*.05,-.276,.719), .032,.038,.012, metal)
    ellipsoid("Tool cartridge base", socket, (.107,.09,.09), ochre)
    link("Precision service tool", socket, (.66,-.43,.69), .11,.12,.026, dark)
    for side in (-1,1):
        link("Fork tip", (.66+side*.035,-.43,.695),(.66+side*.062,-.50,.636), .039,.048,.012, metal)
    box("Tool indicator", (.67,-.367,.782), (.05,.016,.035), .006, aqua)

    for i in range(4):
        box("Chest vent", (.075+i*.028,-.236,1.018), (.014,.012,.056), .005, dark)
    box("Calibration gauge", (.635,-.255,.89), (.102,.026,.048), .009, blue)
    box("Gauge status line", (.635,-.273,.89), (.073,.014,.02), .007, aqua)
    bpy.ops.mesh.primitive_plane_add(size=200)
    finish(bpy.context.object, "Studio floor", stage, False)
    light("Soft key", (-3,-4,5), (0,0,.8), 390, 3.8, (.82,.98,1))
    light("Warm bounce", (3,-2,2), (0,0,.9), 155, 2.6, (1,.78,.56))
    light("Clean rim", (2,3,4), (0,0,1), 480, 2.6, (.48,.80,1))
    world = bpy.data.worlds.new("Studio hemisphere")
    world.use_nodes = True
    world.node_tree.nodes.get("Background").inputs[0].default_value = (.19,.25,.31,1)
    world.node_tree.nodes.get("Background").inputs[1].default_value = .32
    scene = bpy.context.scene
    scene.world = world
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    pitch, yaw = map(radians, (PROFILE["camera"]["pitchDeg"], PROFILE["camera"]["yawDeg"]))
    delta = Vector((-cos(pitch)*sin(yaw),-cos(pitch)*cos(yaw),sin(pitch)))
    target = Vector((.075,-.05,.89))
    camera.location = target + delta*6
    camera.rotation_euler = (-delta).to_track_quat("-Z","Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2.18
    scene.camera = camera
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 8
    scene.render.resolution_x = scene.render.resolution_y = 1056
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.render.filepath = str(output)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    build(args.output.resolve())

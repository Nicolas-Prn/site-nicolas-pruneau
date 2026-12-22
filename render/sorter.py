"""Procedural Blender scene of the document sorter shown on the homepage.

Every image of the machine on the site comes out of this file: the daylight and
evening stills, the 'line' sequence (what the crank drives) and one 'drop' clip
per sheet (what gravity does once a sheet has been let go). They share one
virtual camera, so a sequence rendered on a sub-rectangle lands exactly on the
still behind it. See render/README.md for usage.

Axes: x to the right, y away from the camera, z up. One unit is ten centimetres.
"""
import argparse
import json
import math
import os
import random

import bpy
from mathutils import Euler, Matrix, Vector

PAPERS = os.path.expanduser(os.environ.get("PAPERS", "~/renders/papers"))

# --- Geometry ---------------------------------------------------------------
DOC_W, DOC_H = 0.90, 1.20
LINE_Z = 3.0
PULLEY_R = 0.28
LEFT_X, RIGHT_X = -3.30, 3.35
STACK_X = -3.0
LENS = Vector((-1.75, -0.42, 2.72))
LENS_R = 0.40
HUB = Vector((-1.75, -0.42, 0.95))
HANDLE_R = 0.50
BOXES = {"facture": -0.55, "commande": 0.60, "contrat": 1.75}
LABELS = {"facture": "Factures", "commande": "Commandes", "contrat": "Contrats"}
STAND_X = 2.90
FLOOR = 0.23

# --- Timeline ---------------------------------------------------------------
LINE_FRAMES = 160
TRAVEL = 10.24
DEG_PER_FRAME = 6.0
FIRST_X = -1.67
LOOP = 2 * (RIGHT_X - LEFT_X) + 2 * math.pi * PULLEY_R
PITCH = LOOP / 14
SHEETS = ["facture", "commande", "contrat", "facture", "contrat", "blue", "commande"]
BLUE_INDEX = 5
DROP_FRAMES = {k: 34 if kind == "blue" else 22 for k, kind in enumerate(SHEETS)}

# --- Virtual image: every render is a window into it ------------------------
VW, VH = 3400, 3400
PX_PER_UNIT = 205


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# --- Materials --------------------------------------------------------------
def material(name, **inputs):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    for key, value in inputs.items():
        bsdf.inputs[key.replace("_", " ")].default_value = value
    return m, m.node_tree, bsdf


def wood(name, dark, light, scale=(1.0, 9.0, 9.0), rough=0.42, ply=False):
    m, nt, bsdf = material(name, Roughness=rough)
    n, l = nt.nodes, nt.links
    coord = n.new("ShaderNodeTexCoord")
    mapping = n.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = scale
    l.new(coord.outputs["Object"], mapping.inputs["Vector"])
    grain = n.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 1.6
    grain.inputs["Detail"].default_value = 9
    grain.inputs["Distortion"].default_value = 0.7
    l.new(mapping.outputs[0], grain.inputs["Vector"])
    fine = n.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 9
    fine.inputs["Detail"].default_value = 6
    l.new(mapping.outputs[0], fine.inputs["Vector"])
    mix = n.new("ShaderNodeMath")
    mix.operation = "MULTIPLY_ADD"
    l.new(fine.outputs[0], mix.inputs[0])
    mix.inputs[1].default_value = 0.35
    l.new(grain.outputs[0], mix.inputs[2])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.48
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (*light, 1)
    l.new(mix.outputs[0], ramp.inputs[0])
    color = ramp.outputs[0]
    if ply:
        sep = n.new("ShaderNodeSeparateXYZ")
        l.new(coord.outputs["Object"], sep.inputs[0])
        wave = n.new("ShaderNodeMath")
        wave.operation = "PINGPONG"
        l.new(sep.outputs["Y"], wave.inputs[0])
        wave.inputs[1].default_value = 0.02
        gt = n.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        l.new(wave.outputs[0], gt.inputs[0])
        gt.inputs[1].default_value = 0.011
        geo = n.new("ShaderNodeNewGeometry")
        nsep = n.new("ShaderNodeSeparateXYZ")
        l.new(geo.outputs["Normal"], nsep.inputs[0])
        edge = n.new("ShaderNodeMath")
        edge.operation = "ABSOLUTE"
        l.new(nsep.outputs["Y"], edge.inputs[0])
        side = n.new("ShaderNodeMath")
        side.operation = "LESS_THAN"
        l.new(edge.outputs[0], side.inputs[0])
        side.inputs[1].default_value = 0.5
        both = n.new("ShaderNodeMath")
        both.operation = "MULTIPLY"
        l.new(gt.outputs[0], both.inputs[0])
        l.new(side.outputs[0], both.inputs[1])
        plymix = n.new("ShaderNodeMix")
        plymix.data_type = "RGBA"
        l.new(both.outputs[0], plymix.inputs["Factor"])
        l.new(color, plymix.inputs[6])
        plymix.inputs[7].default_value = (*[c * 0.55 for c in dark], 1)
        color = plymix.outputs[2]
    l.new(color, bsdf.inputs["Base Color"])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.02
    l.new(fine.outputs[0], bump.inputs["Height"])
    l.new(bump.outputs[0], bsdf.inputs["Normal"])
    return m


def plaster(name, color):
    m, nt, bsdf = material(name, Roughness=0.92)
    n, l = nt.nodes, nt.links
    coord = n.new("ShaderNodeTexCoord")
    cloud = n.new("ShaderNodeTexNoise")
    cloud.inputs["Scale"].default_value = 0.35
    cloud.inputs["Detail"].default_value = 7
    cloud.inputs["Distortion"].default_value = 1.1
    l.new(coord.outputs["Object"], cloud.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.3
    ramp.color_ramp.elements[0].color = (*[c * 0.88 for c in color], 1)
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = (*color, 1)
    l.new(cloud.outputs[0], ramp.inputs[0])
    l.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    trowel = n.new("ShaderNodeTexNoise")
    trowel.inputs["Scale"].default_value = 2.4
    trowel.inputs["Detail"].default_value = 10
    l.new(coord.outputs["Object"], trowel.inputs["Vector"])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.06
    l.new(trowel.outputs[0], bump.inputs["Height"])
    l.new(bump.outputs[0], bsdf.inputs["Normal"])
    return m


# --- Mesh helpers -----------------------------------------------------------
def finish(obj, mat, parent, smooth_shade=True):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if smooth_shade and obj.type == "MESH":
        for poly in obj.data.polygons:
            poly.use_smooth = True
    if parent:
        obj.parent = parent
    return obj


def group(name):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    return e


def box(size, loc, mat, parent=None, bevel=0.03):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, scale=True)
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments, b.limit_method = bevel, 4, "ANGLE"
    return finish(o, mat, parent, False)


def cylinder(a, b, r, mat, parent=None, bevel=0.012, verts=64):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(a + b) / 2, vertices=verts)
    o = bpy.context.object
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    m = o.modifiers.new("b", "BEVEL")
    m.width, m.segments, m.limit_method = bevel, 3, "ANGLE"
    finish(o, mat, parent)
    m2 = o.modifiers.new("n", "WEIGHTED_NORMAL")
    m2.keep_sharp = True
    return o


def tube(points, r, mat, parent=None):
    c = bpy.data.curves.new("tube", "CURVE")
    c.dimensions = "3D"
    c.bevel_depth, c.bevel_resolution, c.use_fill_caps = r, 6, True
    s = c.splines.new("POLY")
    s.points.add(len(points) - 1)
    for p, q in zip(s.points, points):
        p.co = (*q, 1)
    s.use_smooth = True
    o = bpy.data.objects.new("tube", c)
    bpy.context.collection.objects.link(o)
    return finish(o, mat, parent)


def sphere(r, mat, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=64, ring_count=32)
    return finish(bpy.context.object, mat, parent)


def lathe(profile, loc, mat, parent=None, steps=96):
    verts, faces = [], []
    for i in range(steps):
        a = 2 * math.pi * i / steps
        verts += [(p[0] * math.cos(a), p[0] * math.sin(a), p[1]) for p in profile]
    k = len(profile)
    for i in range(steps):
        j = (i + 1) % steps
        faces += [(i * k + q, j * k + q, j * k + q + 1, i * k + q + 1) for q in range(k - 1)]
    me = bpy.data.meshes.new("lathe")
    me.from_pydata(verts, [], faces)
    o = bpy.data.objects.new("lathe", me)
    bpy.context.collection.objects.link(o)
    o.location = loc
    return finish(o, mat, parent)


# --- Where every sheet is ---------------------------------------------------
def target_x(k):
    return BOXES.get(SHEETS[k], STAND_X)


def line_x(k, frame):
    return FIRST_X + TRAVEL * frame / LINE_FRAMES - k * PITCH


RELEASE = [math.ceil((target_x(k) - FIRST_X + k * PITCH) / TRAVEL * LINE_FRAMES - 1e-6) for k in range(len(SHEETS))]


def in_stack(k):
    """Untidy resting pose in the hopper: top-centre of the sheet, then its roll."""
    rng = random.Random(40 + k)
    side = 1 if k % 2 else -1
    if SHEETS[k] == "blue":
        return Vector((STACK_X + 0.17, 0.04 + 0.028 * k, LINE_Z + 0.10)), math.radians(9)
    return (Vector((STACK_X + rng.uniform(-0.12, 0.08), 0.04 + 0.028 * k, LINE_Z - 0.07 + rng.uniform(-0.05, 0.08))),
            math.radians(side * rng.uniform(4, 12)))


def on_line(k, frame):
    """Pose while the crank is in charge: (top centre, roll, lean)."""
    x = line_x(k, frame)
    pile, roll = in_stack(k)
    if x <= STACK_X:
        return pile, roll, 0.0
    t = smooth((x - STACK_X) / 0.75)
    held = Vector((x, -0.02, LINE_Z - 0.05))
    p = pile.lerp(held, t)
    p.x = pile.x + (x - STACK_X) - (pile.x - STACK_X) * t
    return p, roll * (1 - t), 0.0


def filed(k):
    """Resting pose once dropped."""
    kind = SHEETS[k]
    if kind == "blue":
        return Vector((STAND_X, -0.42, 0.37 + DOC_H * math.cos(0.21))), math.radians(-1.0), 0.21
    rank = sum(1 for j in range(k) if SHEETS[j] == kind)
    rng = random.Random(70 + k)
    return (Vector((target_x(k) + rng.uniform(-0.03, 0.03), 0.10 - 0.07 * rank, FLOOR + DOC_H)),
            math.radians(rng.uniform(-1.6, 1.6)), 0.06)


def dropping(k, f):
    """Pose f frames after the peg lets go. Gravity only: nothing here depends on the crank."""
    a, roll_a, _ = on_line(k, RELEASE[k])
    b, roll_b, lean = filed(k)
    last = DROP_FRAMES[k]
    fall = 21 if SHEETS[k] == "blue" else 13
    if f <= fall:
        t = f / fall
        p = a.lerp(b, t)
        p.z = a.z + (b.z - a.z) * t ** 1.9
        p.y = a.y + (b.y - a.y) * smooth(t * 1.15)
        swing = 9 if SHEETS[k] == "blue" else 2.6
        roll = roll_a + (roll_b - roll_a) * t + math.radians(swing) * math.sin(math.pi * 2 * t) * (1 - t * 0.6)
        return p, roll, lean * t
    t = (f - fall) / (last - fall)
    p = b.copy()
    p.z += 0.055 * abs(math.sin(math.pi * 1.7 * t)) * (1 - t) ** 2
    return p, roll_b + math.radians(1.6) * math.sin(math.pi * 3 * t) * (1 - t) ** 2, lean


def loop_pose(u):
    """Point and outward angle at distance u along the line, starting under the left pulley."""
    run = RIGHT_X - LEFT_X
    turn = math.pi * PULLEY_R
    u %= LOOP
    low, mid = LINE_Z, LINE_Z + PULLEY_R
    if u < run:
        return Vector((LEFT_X + u, 0, low)), 0.0
    if u < run + turn:
        a = (u - run) / PULLEY_R
        return Vector((RIGHT_X + PULLEY_R * math.sin(a), 0, mid - PULLEY_R * math.cos(a))), a
    if u < 2 * run + turn:
        return Vector((RIGHT_X - (u - run - turn), 0, low + 2 * PULLEY_R)), math.pi
    a = (u - 2 * run - turn) / PULLEY_R
    return Vector((LEFT_X - PULLEY_R * math.sin(a), 0, mid + PULLEY_R * math.cos(a))), math.pi + a


# --- Scene ------------------------------------------------------------------
def paper(image):
    m, nt, bsdf = material("paper-" + image, Roughness=0.72)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(PAPERS, image + ".png"), check_existing=True)
    nt.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
    return m


def sheet(image, seed):
    """A slightly curled sheet whose origin is the middle of its top edge."""
    rng = random.Random(seed)
    curl, twist = rng.uniform(0.018, 0.045), rng.uniform(-0.02, 0.02)
    nx, nz = 16, 20
    verts, uvs, faces = [], [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / nz
            y = -curl * (2 * u - 1) ** 2 * (0.35 + v) + twist * (2 * u - 1) * v
            verts.append(((u - 0.5) * DOC_W, y, -v * DOC_H))
            uvs.append((u, 1 - v))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + nx + 1, a + nx + 2, a + 1))
    me = bpy.data.meshes.new("sheet")
    me.from_pydata(verts, [], faces)
    layer = me.uv_layers.new()
    for loop in me.loops:
        layer.data[loop.index].uv = uvs[loop.vertex_index]
    o = bpy.data.objects.new("sheet", me)
    bpy.context.collection.objects.link(o)
    s = o.modifiers.new("s", "SOLIDIFY")
    s.thickness = 0.005
    e = o.modifiers.new("e", "EDGE_SPLIT")
    e.split_angle = math.radians(40)
    return finish(o, paper(image), None)


def place(o, pose):
    p, roll, lean = pose
    o.location = p
    o.rotation_euler = Euler((-lean, roll, 0), "XYZ")


def glass():
    """Clear lens that lets the sun through instead of throwing a black disc."""
    m = bpy.data.materials.new("glass")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    out, mix = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeMixShader")
    lens, clear, ray = n.new("ShaderNodeBsdfGlass"), n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeLightPath")
    lens.inputs["Roughness"].default_value = 0.0
    lens.inputs["IOR"].default_value = 1.5
    clear.inputs[0].default_value = (0.93, 0.95, 0.95, 1)
    l.new(ray.outputs["Is Shadow Ray"], mix.inputs[0])
    l.new(lens.outputs[0], mix.inputs[1])
    l.new(clear.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs[0])
    return m


def drilled(r, half, holes, hole_at, hole_r, mat, parent):
    """Upright disc with a ring of real holes through it."""
    c = bpy.data.curves.new("disc", "CURVE")
    c.dimensions, c.fill_mode, c.extrude, c.bevel_depth, c.bevel_resolution = "2D", "BOTH", half, 0.012, 3
    loops = [(0, 0, r, 160, 1)]
    for i in range(holes):
        a = 2 * math.pi * (i + 0.5) / holes
        loops.append((hole_at * math.cos(a), hole_at * math.sin(a), hole_r, 48, -1))
    for cx, cy, radius, count, way in loops:
        s = c.splines.new("POLY")
        s.points.add(count - 1)
        for i, p in enumerate(s.points):
            a = way * 2 * math.pi * i / count
            p.co = (cx + radius * math.cos(a), cy + radius * math.sin(a), 0, 1)
        s.use_cyclic_u = True
    bpy.ops.object.select_all(action="DESELECT")
    o = bpy.data.objects.new("disc", c)
    bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    o.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    return finish(o, mat, parent, False)


def label(text, x, y, z, size, mat):
    c = bpy.data.curves.new("label", "FONT")
    c.body, c.size, c.align_x, c.align_y = text, size, "CENTER", "CENTER"
    c.font = bpy.data.fonts.load(os.path.join(PAPERS, "label.ttf"), check_existing=True)
    c.extrude = 0.002
    o = bpy.data.objects.new("label", c)
    bpy.context.collection.objects.link(o)
    o.location, o.rotation_euler = (x, y, z), (math.radians(90), 0, 0)
    return finish(o, mat, None, False)


def materials():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(11)
    mats = {}
    mats["steel"] = material("steel", Base_Color=(0.62, 0.63, 0.64, 1), Metallic=1.0, Roughness=0.24)[0]
    mats["satin"] = material("satin", Base_Color=(0.55, 0.56, 0.57, 1), Metallic=1.0, Roughness=0.38)[0]
    mats["blue"] = material("blue", Base_Color=(0.004, 0.045, 0.62, 1), Roughness=0.12,
                            Coat_Weight=1.0, Coat_Roughness=0.03)[0]
    mats["birch"] = wood("birch", (0.50, 0.31, 0.16), (0.74, 0.54, 0.34), (0.8, 6, 7))
    mats["wheel"] = wood("wheel", (0.50, 0.31, 0.16), (0.74, 0.54, 0.34), (0.8, 6, 7), ply=True)
    mats["walnut"] = wood("walnut", (0.050, 0.022, 0.011), (0.19, 0.092, 0.045), (0.7, 7, 7), 0.36)
    mats["table"] = wood("table", (0.30, 0.185, 0.105), (0.50, 0.335, 0.205), (0.35, 5, 5), 0.46)
    mats["leaf"] = material("leaf", Base_Color=(0.05, 0.12, 0.04, 1), Roughness=0.5)[0]
    mats["engraving"] = material("engraving", Base_Color=(0.03, 0.018, 0.012, 1), Roughness=0.7)[0]
    mats["wall"] = plaster("wall", (0.66, 0.69, 0.67))
    mats["glass"] = glass()
    return mats


def room(mats):
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 3.4, 0), rotation=(math.radians(90), 0, 0))
    finish(bpy.context.object, mats["wall"], None, False)
    box((40, 13.4, 0.5), (0, -3.4, -0.25), mats["table"], None, 0.05)


def build(tidy=False):
    mats = materials()
    room(mats)

    # Frame
    middle = (LEFT_X + RIGHT_X) / 2
    top = LINE_Z + PULLEY_R
    box((RIGHT_X - LEFT_X + 0.62, 1.5, 0.16), (middle, -0.08, 0.13), mats["walnut"], None, 0.04)
    for x in (LEFT_X, RIGHT_X):
        for y in (-0.6, 0.45):
            cylinder((x, y, 0), (x, y, 0.06), 0.09, mats["satin"])
        box((0.17, 0.13, top + 0.12), (x, 0.44, (top + 0.12) / 2 + 0.2), mats["walnut"], None, 0.03)
        cylinder((x, -0.10, top), (x, 0.42, top), 0.04, mats["steel"])
    box((RIGHT_X - LEFT_X, 0.09, 0.13), (middle, 0.44, top), mats["walnut"], None, 0.025)

    # Hopper: the shelf the pile leans in
    box((1.14, 0.42, 0.055), (STACK_X, 0.12, LINE_Z - DOC_H - 0.17), mats["birch"], None, 0.015)
    box((1.14, 0.045, 0.92), (STACK_X, 0.33, LINE_Z - 0.86), mats["birch"], None, 0.015)
    box((1.14, 0.04, 0.17), (STACK_X, -0.10, LINE_Z - DOC_H - 0.115), mats["birch"], None, 0.012)

    # Filing boxes, each with two sheets already in place
    for kind, x in BOXES.items():
        w, d, h, t = 1.05, 0.62, 0.74, 0.045
        z = FLOOR - 0.02
        box((w, d, t), (x, 0.02, z + t / 2), mats["birch"], None, 0.01)
        box((w, t, h), (x, 0.02 - d / 2, z + h / 2), mats["birch"], None, 0.012)
        box((w, t, h + 0.12), (x, 0.02 + d / 2, z + (h + 0.12) / 2), mats["birch"], None, 0.012)
        for side in (-1, 1):
            box((t, d, h), (x + side * (w - t) / 2, 0.02, z + h / 2), mats["birch"], None, 0.012)
        label(LABELS[kind], x, 0.02 - d / 2 - t / 2 - 0.002, z + h / 2, 0.185, mats["engraving"])
        for i in range(2):
            rng = random.Random(kind + str(i))
            place(sheet(f"{kind}-2", kind + str(i)),
                  (Vector((x + rng.uniform(-0.03, 0.03), 0.24 - 0.06 * i, FLOOR + DOC_H + 0.03 * (1 - i))),
                   math.radians(rng.uniform(-1.5, 1.5)), 0.06))

    # Stand for the one sheet that needs a person
    box((0.86, 0.40, 0.17), (STAND_X, -0.44, 0.295), mats["walnut"], None, 0.03)
    back = box((0.66, 0.035, 0.72), (STAND_X, -0.245, 0.68), mats["walnut"], None, 0.012)
    back.rotation_euler = (-0.21, 0, 0)

    # Line, pulleys and pegs
    tube([loop_pose(LOOP * i / 240)[0] for i in range(241)], 0.013, mats["steel"])
    pulleys = []
    for x in (LEFT_X, RIGHT_X):
        root = group("pulley")
        root.location = (x, 0, top)
        drilled(0.265, 0.03, 5, 0.165, 0.05, mats["satin"], root)
        cylinder((0, -0.06, 0), (0, 0.06, 0), 0.07, mats["steel"], root)
        pulleys.append(root)
    pegs = []
    for _ in range(14):
        root = group("peg")
        box((0.085, 0.075, 0.23), (0, -0.01, -0.035), mats["walnut"], root, 0.014)
        cylinder((-0.05, -0.01, 0.0), (0.05, -0.01, 0.0), 0.022, mats["steel"], root, 0.004, 24)
        pegs.append(root)

    # Reading lens, hung from the beam
    bpy.ops.mesh.primitive_torus_add(major_radius=LENS_R, minor_radius=0.034, major_segments=96, minor_segments=20,
                                     location=LENS, rotation=(math.radians(90), 0, 0))
    finish(bpy.context.object, mats["steel"], None)
    rim, bulge = LENS_R - 0.01, 0.024
    profile = [(rim * i / 24, -bulge * (1 - (i / 24) ** 2) - 0.006) for i in range(25)]
    profile += [(r, -z) for r, z in reversed(profile)]
    disc = lathe(profile, LENS, mats["glass"])
    disc.rotation_euler = (math.radians(90), 0, 0)
    tube([(LENS.x, LENS.y, LENS.z + LENS_R), (LENS.x, LENS.y, top + 0.22), (LENS.x, LENS.y + 0.08, top + 0.32),
          (LENS.x, 0.34, top + 0.32), (LENS.x, 0.44, top + 0.24), (LENS.x, 0.44, top)], 0.026, mats["steel"])

    # Crank wheel, with the part made for a hand in blue
    crank = group("crank")
    crank.location = HUB
    drilled(0.61, 0.045, 5, 0.385, 0.115, mats["wheel"], crank)
    cylinder((0, -0.10, 0), (0, 0.10, 0), 0.17, mats["satin"], crank, 0.012, 96)
    cylinder((0, -0.13, 0), (0, 0.34, 0), 0.05, mats["steel"], crank)
    lathe([(0.0, -0.19), (0.09, -0.19), (0.125, -0.17), (0.138, -0.09), (0.13, 0.04), (0.105, 0.14), (0.085, 0.17),
           (0.0, 0.17)], (HANDLE_R, -0.25, 0), mats["blue"], crank).rotation_euler = (math.radians(-90), 0, 0)
    box((0.26, 0.09, 0.85), (HUB.x, -0.24, 0.62), mats["walnut"], None, 0.03)
    # Drive cord from the crank to the left pulley
    d = Vector((LEFT_X, 0, top)) - Vector((HUB.x, 0, HUB.z))
    n = Vector((-d.z, 0, d.x)).normalized()
    for side in (-1, 1):
        tube([Vector((HUB.x, 0.36, HUB.z)) + n * side * 0.13, Vector((LEFT_X, 0.36, top)) + n * side * 0.13], 0.011,
             mats["engraving"])
    cylinder((HUB.x, 0.32, HUB.z), (HUB.x, 0.40, HUB.z), 0.13, mats["satin"])
    cylinder((LEFT_X, 0.32, top), (LEFT_X, 0.40, top), 0.13, mats["satin"])

    furnish(mats, tidy)

    seen, sheets = {}, []
    for k, kind in enumerate(SHEETS):
        i = seen.get(kind, 0)
        seen[kind] = i + 1
        sheets.append(sheet("blue" if kind == "blue" else f"{kind}-{i}", k))
    return {"crank": crank, "pulleys": pulleys, "pegs": pegs, "sheets": sheets}, mats


def leaf_mesh(rng):
    """Glossy blade that folds along its midrib and droops towards the tip."""
    nx, ny = 8, 14
    droop, fold, wave = rng.uniform(0.10, 0.42), rng.uniform(0.10, 0.26), rng.uniform(0, 6)
    verts, faces = [], []
    for j in range(ny + 1):
        v = j / ny
        half = 0.27 * math.sin(math.pi * v ** 0.82) ** 0.72 + 0.004
        for i in range(nx + 1):
            u = 2 * i / nx - 1
            verts.append((u * half, v, abs(u) * half * fold * 2 - droop * v * v
                          + 0.012 * math.sin(9 * v + wave) * abs(u) - 0.014 * math.exp(-(u * 7) ** 2)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new("blade")
    me.from_pydata(verts, [], faces)
    return me


def foliage():
    m, nt, bsdf = material("foliage", Roughness=0.30, Coat_Weight=0.35, Coat_Roughness=0.2)
    n, l = nt.nodes, nt.links
    info, ramp = n.new("ShaderNodeObjectInfo"), n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.012, 0.050, 0.020, 1)
    ramp.color_ramp.elements[1].color = (0.060, 0.150, 0.035, 1)
    l.new(info.outputs["Random"], ramp.inputs[0])
    l.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    thin, mix = n.new("ShaderNodeBsdfTranslucent"), n.new("ShaderNodeMixShader")
    thin.inputs[0].default_value = (0.16, 0.34, 0.05, 1)
    mix.inputs[0].default_value = 0.22
    l.new(bsdf.outputs[0], mix.inputs[1])
    l.new(thin.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], n["Material Output"].inputs[0])
    return m


def plant(foot, stems, mat, bark):
    rng = random.Random(5)
    for lean, side, height in stems:
        points, heading = [Vector(foot)], Vector((lean, side, 1.0)).normalized()
        for _ in range(int(height / 0.2)):
            heading = (heading + Vector((lean * 0.05 + rng.uniform(-0.05, 0.05), side * 0.04, 0.03))).normalized()
            points.append(points[-1] + heading * 0.2)
        tube(points, 0.032, bark)
        turn = rng.uniform(0, 6)
        for i, p in enumerate(points[4:]):
            turn += 2.4 + rng.uniform(-0.35, 0.35)
            top = i / max(1, len(points) - 5)
            o = bpy.data.objects.new("blade", leaf_mesh(rng))
            bpy.context.collection.objects.link(o)
            finish(o, mat, None)
            size = (1.50 - 0.50 * top) * rng.uniform(0.85, 1.12)
            o.location, o.scale = p, (size, size, size)
            o.rotation_euler = Euler((math.radians(18 + 48 * top + rng.uniform(-10, 10)), rng.uniform(-0.3, 0.3), turn), "XYZ")


def book(size, loc, turn, cover, pages):
    w, d, h = size
    root = group("book")
    root.location, root.rotation_euler = loc, (0, 0, turn)
    for z in (0.012, h - 0.012):
        box((w, d, 0.024), (0, 0, z), cover, root, 0.006)
    box((w, 0.024, h), (0, -d / 2 + 0.012, h / 2), cover, root, 0.008)
    box((w - 0.05, d - 0.06, h - 0.05), (0, 0.01, h / 2), pages, root, 0.004)


def paper_ball(loc, r, mat, seed):
    from mathutils import noise
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=5, location=loc)
    o = bpy.context.object
    for v in o.data.vertices:
        q = v.co.normalized() * 2.1 + Vector((seed, 0, 0))
        v.co *= 0.80 + 0.42 * noise.voronoi(q)[0][0] + 0.10 * noise.voronoi(q * 2.7)[0][0]
    return finish(o, mat, None, False)


def furnish(mats, tidy):
    """The rest of the desk: what makes the room lived in. Nothing here ever moves."""
    clay = material("clay", Base_Color=(0.82, 0.79, 0.73, 1), Roughness=0.55)[0]
    soil = material("soil", Base_Color=(0.03, 0.02, 0.015, 1), Roughness=0.95)[0]
    pages = material("pages", Base_Color=(0.78, 0.74, 0.65, 1), Roughness=0.9)[0]
    white = material("sheet", Base_Color=(0.86, 0.85, 0.81, 1), Roughness=0.75)[0]
    foot = (4.05, 2.05, 0)
    lathe([(0, 0), (0.62, 0), (0.68, 0.03), (0.86, 1.10), (0.88, 1.20), (0.84, 1.22), (0.80, 1.18), (0.78, 1.05), (0, 1.05)],
          foot, clay)
    lathe([(0, 1.06), (0.78, 1.07)], foot, soil)
    plant((foot[0], foot[1], 1.0), [(-0.34, -0.03, 4.0), (0.05, 0.05, 4.7), (0.36, -0.08, 3.7), (-0.62, 0.06, 2.9), (0.62, 0.0, 2.6)],
          foliage(), mats["walnut"])

    if not tidy:
        clutter(clay, soil, pages, white)

    # Planner on the wall
    w, h = 1.72, 1.86
    bpy.ops.mesh.primitive_plane_add(size=1, location=(1.95, 3.365, 4.86), rotation=(math.radians(88.6), 0, 0))
    o = bpy.context.object
    o.scale = (w, h, 1)
    finish(o, paper("planner"), None, False)
    box((w + 0.04, 0.05, 0.09), (1.95, 3.345, 4.86 + h / 2), mats["walnut"], None, 0.012)
    tube([(1.95 - 0.5, 3.36, 4.88 + h / 2), (1.95, 3.37, 5.12 + h / 2), (1.95 + 0.5, 3.36, 4.88 + h / 2)], 0.009, mats["engraving"])


def clutter(clay, soil, pages, white):
    """What lies about during the day. By evening it has been put away, which also leaves room for the form."""
    colours = {"ochre": (0.56, 0.27, 0.045), "brick": (0.33, 0.055, 0.03), "bottle": (0.018, 0.085, 0.065), "bone": (0.66, 0.60, 0.48)}
    covers = {k: material(k, Base_Color=(*v, 1), Roughness=0.62)[0] for k, v in colours.items()}
    z = 0.0
    for name, size, dx, turn in (("bottle", (1.75, 1.20, 0.25), 0, 0.10), ("ochre", (1.55, 1.10, 0.17), 0.05, -0.07),
                                 ("bone", (1.60, 1.05, 0.13), -0.04, 0.16), ("brick", (1.30, 0.92, 0.20), 0.03, 0.02)):
        book(size, (-5.55 + dx, 1.05, z), turn, covers[name], pages)
        z += size[2]
    cup = (-6.95, 0.15, 0)
    lathe([(0, 0), (0.22, 0), (0.27, 0.03), (0.30, 0.55), (0.29, 0.565), (0.275, 0.55), (0.25, 0.06), (0, 0.05)], cup, clay)
    lathe([(0, 0.46), (0.272, 0.46)], cup, soil)
    tube([Vector((cup[0] + 0.29 + 0.17 * math.sin(math.pi * i / 16), cup[1] - 0.02, 0.14 + 0.30 * i / 16)) for i in range(17)], 0.035, clay)

    # Paper that never made it to the pile
    for image, x, y, turn in (("facture-1", -4.75, -1.55, 0.42), ("commande-2", -5.35, -2.15, -0.30), ("contrat-0", -4.35, -2.35, 0.12)):
        o = sheet(image, image)
        o.location, o.rotation_euler = (x, y, 0.012 + 0.012 * abs(turn)), (math.radians(-90), 0, turn)
    paper_ball((-3.95, -1.25, 0.17), 0.22, white, 3)


def pose(g, frame, show):
    """Moves everything the crank drives. show(k) says where released sheets are: a pose, or None to hide."""
    g["crank"].rotation_euler = (0, math.radians(frame * DEG_PER_FRAME), 0)
    travelled = TRAVEL * frame / LINE_FRAMES
    for p in g["pulleys"]:
        p.rotation_euler = (0, -travelled / PULLEY_R, 0)
    for i, peg in enumerate(g["pegs"]):
        p, a = loop_pose(FIRST_X - LEFT_X + travelled - i * PITCH)
        peg.location, peg.rotation_euler = p, (0, -a, 0)
    for k, o in enumerate(g["sheets"]):
        where = on_line(k, frame) if frame < RELEASE[k] else show(k)
        o.hide_render = where is None
        if where:
            place(o, where)


def area(name, loc, target, size, power, color):
    d = bpy.data.lights.new(name, "AREA")
    d.shape, d.size, d.size_y, d.energy, d.color = "RECTANGLE", size[0], size[1], power, color
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    return o


def window(mats, toward):
    """Shadow-only window with a branch in front of it, between the sun and the room."""
    centre = Vector((0.3, 1.2, 3.2)) + toward * 11
    rot = toward.to_track_quat("Z", "Y")
    root = group("window")
    root.location, root.rotation_mode, root.rotation_quaternion = centre, "QUATERNION", rot
    w, h = 11.5, 7.6
    parts = [((14, 20, 0.1), (-w / 2 - 7, 0, 0)), ((14, 20, 0.1), (w / 2 + 7, 0, 0)),
             ((w, 10, 0.1), (0, h / 2 + 5, 0)), ((w, 10, 0.1), (0, -h / 2 - 5, 0))]
    parts += [((0.13, h, 0.1), (x, 0, 0)) for x in (-w / 6, w / 6)] + [((w, 0.13, 0.1), (0, 1.0, 0))]
    objs = [box(s, l, mats["leaf"], root, 0.005) for s, l in parts]
    me = bpy.data.meshes.new("leaf")
    outline = [(0, 0), (0.10, 0.13), (0.14, 0.32), (0.10, 0.52), (0, 0.72), (-0.10, 0.52), (-0.14, 0.32), (-0.10, 0.13)]
    me.from_pydata([(x, y, 0) for x, y in outline], [], [tuple(range(8))])
    for b in range(7):
        p = Vector((-w / 2 - 0.4, -h / 2 + 0.6 + b * 0.75, -0.8))
        heading = random.uniform(0.0, 0.7)
        pts = [p.copy()]
        for _ in range(random.randint(9, 15)):
            heading += random.uniform(-0.16, 0.13)
            p = p + Vector((math.cos(heading), math.sin(heading), 0)) * 0.27
            pts.append(p.copy())
            for side in (-1, 1):
                if random.random() < 0.15:
                    continue
                leaf = bpy.data.objects.new("leaf", me)
                bpy.context.collection.objects.link(leaf)
                leaf.location = p
                leaf.rotation_euler = (random.uniform(-0.7, 0.7), random.uniform(-0.7, 0.7),
                                       heading - math.pi / 2 + side * random.uniform(0.5, 1.1))
                k = random.uniform(0.75, 1.25)
                leaf.scale = (k, k, k)
                leaf.parent = root
                leaf.data.materials.append(mats["leaf"]) if not leaf.data.materials else None
                objs.append(leaf)
        objs.append(tube(pts, 0.022, mats["leaf"], root))
    for o in objs:
        o.visible_camera = o.visible_glossy = o.visible_diffuse = o.visible_transmission = False


def light(mats, evening):
    world = bpy.data.worlds.new("w")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    if evening:
        bg.inputs[0].default_value = (0.045, 0.075, 0.17, 1)
        bg.inputs[1].default_value = 0.30
        area("dusk", (-9, -5, 5), (0, 1, 1.5), (4, 4), 130, (0.30, 0.45, 1.0))
        area("lamp", (3.9, -1.0, 6.6), (0.6, 0.6, 0.4), (0.8, 0.8), 330, (1.0, 0.60, 0.29))
        area("front", (4.5, -7.0, 5.0), (-0.5, 0, 1.6), (1.2, 1.2), 95, (1.0, 0.66, 0.38))
        return
    bg.inputs[0].default_value = (0.70, 0.83, 1.0, 1)
    bg.inputs[1].default_value = 0.34
    toward = Vector((-0.80, -1.0, 0.62)).normalized()
    s = bpy.data.lights.new("sun", "SUN")
    s.energy, s.color, s.angle = 7.2, (1.0, 0.80, 0.56), math.radians(0.9)
    o = bpy.data.objects.new("sun", s)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()
    window(mats, toward)
    area("sky", (-9, -7, 6), (0, 0, 1.5), (5, 5), 430, (0.80, 0.90, 1.0))
    area("strip", (3, -8, 8), (0, 0, 1.5), (6, 0.8), 110, (1, 0.97, 0.92))


def camera():
    cam = bpy.data.cameras.new("cam")
    o = bpy.data.objects.new("cam", cam)
    bpy.context.collection.objects.link(o)
    target = Vector((-0.6, -0.3, 1.75))
    o.location = target + Vector((0.0, -18.0, 4.6))
    o.rotation_euler = (target - o.location).to_track_quat("-Z", "Y").to_euler()
    dist = (target - o.location).length
    cam.sensor_fit = "HORIZONTAL"
    cam.angle = 2 * math.atan((VW / PX_PER_UNIT / 2) / dist)
    cam.dof.use_dof = True
    cam.dof.focus_distance = dist
    cam.dof.aperture_fstop = 0.16
    bpy.context.scene.camera = o
    return o


def project(p):
    """Pixel position of a world point in the virtual image, origin top left."""
    from bpy_extras.object_utils import world_to_camera_view
    v = world_to_camera_view(bpy.context.scene, bpy.context.scene.camera, Vector(p))
    return [round(v.x * VW, 1), round((1 - v.y) * VH, 1)]


# name: (camera position, target, focus point, lens in mm, frame)
DETAILS = {
    "twice": ((-3.4, -5.8, 2.9), (-0.15, 0.0, 1.35), (-0.55, -0.1, 1.35), 62, 160),
    "crank": ((0.2, -5.6, 2.3), (-1.85, -0.3, 1.45), (-1.45, -0.7, 1.0), 62, 46),
    "pile": ((-5.4, -5.4, 3.5), (-2.75, 0.0, 2.35), (-2.7, -0.05, 2.6), 66, 0),
}

def detail_camera(name):
    pos, target, focus, lens, _ = DETAILS[name]
    cam = bpy.data.cameras.new("detail")
    o = bpy.data.objects.new("detail", cam)
    bpy.context.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    cam.lens = lens
    cam.dof.use_dof = True
    cam.dof.focus_distance = (Vector(focus) - o.location).length
    cam.dof.aperture_fstop = 0.45
    bpy.context.scene.camera = o


# --- Lookup board: one card per name and source, turned over by a button -----
ROWS, COLS, LEAD = 6, 4, (3, 2)
CELL = (1.06, 0.74)
CARD = (0.95, 0.62)
GRID = Vector((-1.62, -0.30, 1.36))  # lower left corner of the cells, on the front plane
FLIP = (0, 24, 50, 76, 104, 132, 160, 188, 180)
BOARD_PX = (1800, 1980)
BOARD_WIDTH = 6.5
BUTTON = Vector((-1.75, -0.62, 0.62))
BUTTON_R = 0.27


def cell_centre(r, c):
    return Vector((GRID.x + (c + 0.5) * CELL[0], 0, GRID.z + (ROWS - r - 0.5) * CELL[1]))


def board(phase, pressed):
    mats = materials()
    room(mats)
    left, right = GRID.x - 1.06, GRID.x + COLS * CELL[0] + 0.02
    low, high = GRID.z - 0.02, GRID.z + ROWS * CELL[1] + 0.56
    mid, w, h = (left + right) / 2, right - left, high - low
    front, depth = GRID.y, 0.66
    box((w, 0.05, h), (mid, front + depth, (low + high) / 2), mats["walnut"], None, 0.01)
    for x in (left - 0.04, right + 0.04):
        box((0.11, depth + 0.06, h + 0.16), (x, front + depth / 2, (low + high) / 2), mats["birch"], None, 0.018)
    for z in (low - 0.02, high + 0.02):
        box((w + 0.10, depth + 0.056, 0.11), (mid, front + depth / 2, z), mats["birch"], None, 0.018)
    # Solid margins that carry the labels
    box((GRID.x - left + 0.02, depth, h + 0.02), ((left + GRID.x) / 2 - 0.01, front + depth / 2 + 0.01, (low + high) / 2), mats["birch"], None, 0.008)
    head = high - (GRID.z + ROWS * CELL[1])
    box((w + 0.02, depth, head + 0.02), (mid, front + depth / 2 + 0.012, high - head / 2), mats["birch"], None, 0.008)
    for c in range(COLS + 1):
        box((0.05, depth, ROWS * CELL[1]), (GRID.x + c * CELL[0], front + depth / 2 + 0.02, GRID.z + ROWS * CELL[1] / 2), mats["birch"], None, 0.008)
    for r in range(ROWS + 1):
        box((COLS * CELL[0], depth, 0.05), (GRID.x + COLS * CELL[0] / 2, front + depth / 2 + 0.024, GRID.z + r * CELL[1]), mats["birch"], None, 0.008)
    for r in range(ROWS):
        label(f"Nom {'ABCDEF'[r]}", (left + GRID.x) / 2 - 0.02, front - 0.001, cell_centre(r, 0).z, 0.215, mats["engraving"])
    for c in range(COLS):
        label(f"Source {c + 1}", cell_centre(0, c).x, front + 0.001, high - head / 2 - 0.01, 0.205, mats["engraving"])

    # Cards: two printed faces around a steel spindle
    faces = {k: paper(f"slip-{k}") for k in ("blank", "none", "lead")}
    for r in range(ROWS):
        for c in range(COLS):
            pivot = group("card")
            pivot.location = cell_centre(r, c) + Vector((0, 0.02, 0))
            for name, y, turn in (("blank", -0.008, 0), ("lead" if (r, c) == LEAD else "none", 0.008, math.pi)):
                bpy.ops.mesh.primitive_plane_add(size=1, rotation=(math.radians(90) + turn, 0, 0), location=(0, y, 0))
                o = bpy.context.object
                o.scale = (*CARD, 1)
                finish(o, faces[name], pivot, False)
            pivot.rotation_euler = (-math.radians(FLIP[phase]), 0, 0)
            z = pivot.location
            for side in (-1, 1):
                cylinder((z.x + side * CARD[0] / 2, z.y, z.z), (z.x + side * CELL[0] / 2, z.y, z.z), 0.016, mats["steel"], None, 0.002, 16)

    # Plinth with the button
    box((w + 0.34, 1.5, 1.02), (mid, 0.13, 0.62), mats["walnut"], None, 0.05)
    for x in (left, right):
        cylinder((x, -0.4, 0), (x, -0.4, 0.12), 0.10, mats["satin"])
    face = BUTTON + Vector((0, 0, 0))
    travel = 0.10 if pressed else 0.0
    ring = lathe([(BUTTON_R + 0.02, 0), (BUTTON_R + 0.02, 0.10), (BUTTON_R + 0.04, 0.115), (BUTTON_R + 0.09, 0.105), (BUTTON_R + 0.10, 0)],
                 face, mats["steel"])
    ring.rotation_euler = (math.radians(90), 0, 0)
    dome = lathe([(0, 0.27), (0.10, 0.262), (0.19, 0.235), (0.245, 0.19), (BUTTON_R, 0.13), (BUTTON_R, -0.02)][::-1],
                 face + Vector((0, travel, 0)), mats["blue"])
    dome.rotation_euler = (math.radians(90), 0, 0)
    inlay = material("inlay", Base_Color=(0.83, 0.72, 0.56, 1), Roughness=0.5)[0]
    o = label("Lancer les recherches", BUTTON.x + 0.62, -0.622, BUTTON.z, 0.34, inlay)
    o.data.align_x = "LEFT"
    return mats


def board_camera():
    """Level camera with a vertical shift, so that every cell stays a true rectangle on the page."""
    cam = bpy.data.cameras.new("board")
    o = bpy.data.objects.new("board", cam)
    bpy.context.collection.objects.link(o)
    o.location = (0, -19, 4.3)
    o.rotation_euler = (math.radians(90), 0, 0)
    cam.sensor_fit = "HORIZONTAL"
    cam.angle = 2 * math.atan(BOARD_WIDTH / 2 / (19 + GRID.y))
    cam.shift_y = (3.40 - 4.3) / BOARD_WIDTH
    bpy.context.scene.camera = o
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = BOARD_PX


def board_points():
    from bpy_extras.object_utils import world_to_camera_view
    s = bpy.context.scene
    bpy.context.view_layer.update()

    def at(p):
        v = world_to_camera_view(s, s.camera, Vector(p))
        return v.x * 100, (1 - v.y) * 100
    x0, y0 = at((GRID.x, GRID.y, GRID.z + ROWS * CELL[1]))
    x1, y1 = at((GRID.x + COLS * CELL[0], GRID.y, GRID.z))
    bx, by = at(BUTTON)
    rx, _ = at(BUTTON + Vector((BUTTON_R + 0.10, 0, 0)))
    ex, _ = at(BUTTON + Vector((4.35, 0, 0)))
    return {"grid": [x0, y0, x1, y1], "button": [bx, by, rx - bx], "labelEnd": ex, "phases": len(FLIP), "lead": LEAD[0] * COLS + LEAD[1],
            "size": BOARD_PX}


def configure(samples, scale):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "HIP"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == "HIP"
    c = s.cycles
    c.device = "GPU"
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = samples, True, 0.02
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 8, 3, 5
    c.sample_clamp_indirect = 4
    c.seed = 3
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = VW, VH
    s.render.resolution_percentage = scale
    s.render.image_settings.file_format = "PNG"
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"


def render(path, rect):
    s = bpy.context.scene
    x0, y0, x1, y1 = rect
    s.render.use_border = s.render.use_crop_to_border = True
    s.render.border_min_x, s.render.border_max_x = x0 / VW, x1 / VW
    s.render.border_min_y, s.render.border_max_y = 1 - y1 / VH, 1 - y0 / VH
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


RESTED = filed


def hidden(_):
    return None


def drop_rect(k):
    """Window around everything sheet k can cover while it falls."""
    points = []
    for f in range(DROP_FRAMES[k] + 1):
        p, roll, lean = dropping(k, f)
        m = Matrix.Translation(p) @ Euler((-lean, roll, 0)).to_matrix().to_4x4()
        points += [project(m @ Vector((x, 0, z))) for x in (-DOC_W / 2, DOC_W / 2) for z in (0, -DOC_H)]
    pad, step = 40, 20
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return [int((min(xs) - pad) // step * step), int((min(ys) - pad) // step * step),
            int((max(xs) + pad) // step * step + step), int((max(ys) + pad) // step * step + step)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("job", choices=["still", "line", "drop", "points", "detail", "board", "board-points"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--rect", default="0,0,3400,2600", help="x0,y0,x1,y1 in virtual pixels")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frame", type=int, default=0)
    ap.add_argument("--evening", action="store_true")
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--reverse", action="store_true", help="last first, to share a job between two processes")
    ap.add_argument("--name", choices=list(DETAILS), help="which close-up, for 'detail'")
    ap.add_argument("--phase", type=int, default=0, help="how far the cards have turned, for 'board'")
    ap.add_argument("--pressed", action="store_true", help="button pushed in, for 'board'")
    a = ap.parse_args()
    s = bpy.context.scene
    if a.job.startswith("board"):
        light(board(a.phase, a.pressed), False)
        board_camera()
        if a.job == "board-points":
            json.dump(board_points(), open(a.out, "w"))
            return
        configure(a.samples, a.scale)
        s = bpy.context.scene
        s.render.resolution_x, s.render.resolution_y = BOARD_PX
        s.render.filepath = a.out
        bpy.ops.render.render(write_still=True)
        return
    g, mats = build(a.evening)
    light(mats, a.evening)
    camera()
    configure(a.samples, a.scale)
    if a.job == "detail":
        s = bpy.context.scene
        detail_camera(a.name)
        pose(g, DETAILS[a.name][4], RESTED)
        s.render.resolution_x, s.render.resolution_y = 1800, 1350
        s.render.filepath = a.out
        bpy.ops.render.render(write_still=True)
        return
    bpy.context.view_layer.update()
    if a.job == "points":
        blue, _, _ = filed(BLUE_INDEX)
        json.dump({"release": RELEASE, "drops": [{"rect": drop_rect(k), "frames": DROP_FRAMES[k]} for k in range(len(SHEETS))],
                   "blueIndex": BLUE_INDEX, "lineFrames": LINE_FRAMES, "degreesPerFrame": DEG_PER_FRAME,
                   "hub": project(HUB), "lens": project(LENS), "blue": project(blue - Vector((0, 0, DOC_H / 2)))},
                  open(a.out, "w"))
        return
    if a.job == "still":
        pose(g, a.frame, RESTED)
        render(a.out, [int(v) for v in a.rect.split(",")])
        return
    os.makedirs(a.out, exist_ok=True)
    jobs = []
    if a.job == "line":
        rect = [int(v) for v in a.rect.split(",")]
        jobs = [(f"{f:03d}", f, hidden, rect) for f in range(0, LINE_FRAMES + 1, a.step)]
    else:
        for k in range(len(SHEETS)):
            def state(f, k=k):
                return lambda j: (None if f is None else dropping(k, f)) if j == k else (filed(j) if RELEASE[j] < RELEASE[k] else None)
            jobs.append((f"{k}-base", RELEASE[k], state(None), drop_rect(k)))
            jobs += [(f"{k}-{f:02d}", RELEASE[k], state(f), drop_rect(k)) for f in range(DROP_FRAMES[k] + 1)]
    for name, frame, show, rect in reversed(jobs) if a.reverse else jobs:
        target = os.path.join(a.out, name + ".png")
        if not os.path.exists(target):
            pose(g, frame, show)
            render(target, rect)


if __name__ == "__main__":
    main()

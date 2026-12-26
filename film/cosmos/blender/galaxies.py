"""Create One Petal's original galaxies with Blender. One length unit is a kiloparsec.
The editable surfaces, dust, gas, arms and stars are all procedural. No image inputs.
"""

import argparse
from pathlib import Path
import sys, os, time, json, math
import numpy as np
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(os.environ.get("PETAL_FILM", ROOT.parent.parent))))
import spec

# Axes of the sky in camera coordinates. No celestial image or colour input.
X = np.array([0.9873546192590871, 0.08111083818709043, -0.13620531471210298])
Y = np.array([-0.06735021472197845, 0.9924225360540396, 0.10276895692990026])
Z = np.array([0.14350890008682124, -0.09229594714904055, 0.985335807598464])
BASIS = np.array([X, Y, Z]).T
SOLAR_RADIUS = 8.18


def width(f):
    return spec.SPHERE_D / float(spec.sphere_frac(f / 24.0)) / 3.0857e19


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def camera_position(f):
    w = width(f)
    pan = smooth(math.log10(w * 3.0857e19), 20.35, 21.30)
    return SOLAR_RADIUS * (pan - 1) * X + np.array([0.0, 0.0, w / (2 * math.tan(math.radians(28.0)))])


def link(obj, group):
    group.objects.link(obj)
    return obj


def group(scene, name, parent=None):
    collection = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(collection)
    return collection


# Helpers for a native Cycles graph. All values below are visible as sockets in Blender.
class Graph:
    def __init__(self, name):
        m = self.mat = bpy.data.materials.new(name)
        m.use_nodes = True
        m.cycles.emission_sampling = "NONE"
        self.tree = m.node_tree
        self.tree.nodes.clear()

    def node(self, kind, name="", **attrs):
        n = self.tree.nodes.new("ShaderNode" + kind)
        if name:
            n.name = n.label = name
        for key, val in attrs.items():
            setattr(n, key, val)
        return n

    def feed(self, n, i, x):
        if hasattr(x, "node"):
            self.tree.links.new(x, n.inputs[i])
        else:
            n.inputs[i].default_value = x
        return n

    def op(self, kind, *args):
        n = self.node("Math", operation=kind)
        for i, x in enumerate(args):
            self.feed(n, i, x)
        return n.outputs[0]

    def mul(self, *args):
        r = args[0]
        for x in args[1:]:
            r = self.op("MULTIPLY", r, x)
        return r

    def add(self, *args):
        r = args[0]
        for x in args[1:]:
            r = self.op("ADD", r, x)
        return r

    def sub(self, a, b):
        return self.op("SUBTRACT", a, b)

    def power(self, a, p):
        return self.op("POWER", a, p)

    def gauss(self, x):
        return self.op("EXPONENT", self.mul(-1, x, x))

    def expo(self, v, s):
        return self.op("EXPONENT", self.mul(v, -1 / s))

    def clip(self, x):
        return self.feed(self.node("Clamp"), 0, x).outputs[0]

    def ramp(self, x, a, b):
        n = self.node("MapRange", interpolation_type="SMOOTHSTEP", clamp=True)
        for i, v in enumerate([x, a, b]):
            self.feed(n, i, v)
        return n.outputs[0]

    def vec(self, kind, a, b):
        n = self.node("VectorMath", operation=kind)
        self.feed(n, 0, a)
        self.feed(n, 3 if kind == "SCALE" else 1, b)
        return n.outputs[0]

    def col(self, c, a):
        return self.vec("SCALE", c, a)

    def layers(self, *ls):
        r = ls[0]
        for x in ls[1:]:
            r = self.vec("ADD", r, x)
        return r

    def noise(self, p, hz, detail, rough=0.58, dist=0, name="", color=False):
        n = self.node("TexNoise", name, noise_dimensions="3D")
        for key, x in [
            ("Vector", p),
            ("Scale", hz),
            ("Detail", detail),
            ("Roughness", rough),
            ("Distortion", dist),
        ]:
            self.feed(n, key, x)
        return n.outputs["Color" if color else "Fac"]

    def emission(self, color, strength=1.0, passthrough=False):
        n = self.node("Emission", "Star light")
        self.feed(n, "Color", color)
        self.feed(n, "Strength", strength)
        output = n.outputs[0]
        if passthrough:
            shader = self.node("AddShader", "Optically thin light")
            self.feed(shader, 0, n.outputs[0])
            self.feed(shader, 1, self.node("BsdfTransparent").outputs[0])
            output = shader.outputs[0]
        out = self.node("OutputMaterial")
        self.feed(out, 0, output)
        self.layout(out)
        return self.mat

    def layout(self, target):
        depth = {}

        def walk(n, d):
            if depth.get(n, -1) >= d:
                return
            depth[n] = d
            for s in n.inputs:
                for l in s.links:
                    walk(l.from_node, d + 1)

        walk(target, 0)
        counts = {}
        for n, d in depth.items():
            h = counts.get(d, 0)
            n.location = (250 * (1 - d), h)
            n.width = 190
            counts[d] = h - (
                590 if n.type == "TEX_NOISE" else 405 if n.type in ["MAP_RANGE", "TEX_COORD"] else 257
            )


def disk_material(seed, style):
    b = Graph("Tidal lanes • %02d" % seed)
    mul, add, sub, op = b.mul, b.add, b.sub, b.op
    p = b.node("TexCoord", "Model space").outputs["Object"]
    q = b.vec("ADD", p, (seed * 1.75, 34.19 - seed * 2.1, seed * 0.6 - 7.04))
    sep = b.node("SeparateXYZ")
    b.feed(sep, 0, p)
    x, y, z = sep.outputs[:]
    r = op("SQRT", add(mul(x, x), mul(y, y), 0.00005))
    r.node.label = "Radius in kiloparsecs"
    random = np.random.default_rng(seed)
    # Broad shear and narrow, nearly parallel ridges along the shock fronts.
    eddy = b.noise(q, 0.385, 6, 0.52, 0.25, "Broken gas streams", True)
    fine = b.noise(q, 1.72, 5, 0.54, 0.3, "Cloud turbulence", True)
    flow = b.layers(
        p,
        b.col(b.vec("SUBTRACT", eddy, (0.5, 0.5, 0.5)), 2.48),
        b.col(b.vec("SUBTRACT", fine, (0.5, 0.5, 0.5)), 0.54),
    )
    sep2 = b.node("SeparateXYZ", "Deflected orbits")
    b.feed(sep2, 0, flow)
    u, v = sep2.outputs[:2]
    phase = float(random.uniform(-1.52, 1.5))
    arms = 2 if style == "spiral" else 3
    tilt = float(random.uniform(3.5, 4.56))
    if seed == 17:
        phase = 0.91
        tilt = 4.02
    rho = op("SQRT", add(mul(u, u), mul(v, v), 0.04))
    twist = op("LOGARITHM", add(rho, 1.25), math.e)
    theta = op("ARCTAN2", v, u)
    bend = add(theta, mul(twist, -tilt), phase, mul(0.18, op("SINE", mul(0.94, rho))))
    bend.node.label = "Logarithmic pitch"

    def wave(p, m, k, d=0):
        return b.power(add(0.5, mul(0.5, op("COSINE", add(mul(m, p), d)))), k)

    first = wave(bend, arms, 4.5)
    secondary = add(theta, mul(twist, -tilt * 0.831), phase, -0.08, mul(0.22, op("SINE", mul(1.52, rho))))
    branch = wave(secondary, 3 if arms == 2 else 4, 6.0)
    dustline = wave(bend, arms, 16.0, 0.84)
    plumes = wave(secondary, 3 if arms == 2 else 4, 22.0, 0.8)
    bar = b.ramp(r, 1.05, 3.4)
    density = mul(bar, add(mul(first, 1.24), mul(branch, 0.58)))
    density.node.label = "Star forming arms"
    broad = b.noise(q, 0.34, 5, 0.61, 0.55, "Nebula complexes")
    n = b.noise(q, 1.51, 7, 0.7, 0.28, "Dust knots")
    wisps = b.noise(q, 7.7, 5, 0.67, 0.31, "Frayed edges")
    grain = b.noise(q, 38.0, 4, 0.64, 0, "Small clouds")
    tau = add(mul(0.8, broad), mul(1.06, n), mul(0.58, wisps), mul(0.39, grain))
    absorption = mul(b.ramp(tau, 1.24, 1.67), add(0.5, mul(2.65, dustline), mul(1.65, plumes), mul(0.41, density)))
    if style == "dwarf":
        absorption = mul(b.ramp(tau, 1.28, 1.69), add(0.25, mul(2.15, broad)))
    absorption.node.label = "Dust optical depth"
    red = b.expo(absorption, 1.34)
    green = b.expo(absorption, 0.87)
    blue = b.expo(absorption, 0.59)
    comb = b.node("CombineXYZ", "Stellar reddening")
    for i, c in enumerate((red, green, blue)):
        b.feed(comb, i, c)
    haze = add(0.32, mul(2.9, b.power(broad, 2.3)))
    smooth = mul(b.expo(r, 5.5), add(0.55, mul(0.85, haze)), 0.41)
    shine = mul(b.expo(r, 7.8), density, add(0.35, mul(1.23, n)), haze)
    # Older, warmer central population and the long bar.
    s, t = math.cos(phase), math.sin(phase)
    along = add(mul(x, s), mul(y, t))
    across = sub(mul(y, s), mul(x, t))
    core = op("SQRT", add(mul(0.75, along, along), mul(1.82, across, across), 0.0001))
    bar_r = op("SQRT", add(mul(0.31, along, along), mul(4.1, across, across), 0.0001))
    warm = mul(b.expo(bar_r, 1.22), 0.87, add(0.91, mul(0.26, n)))
    # Keep incomplete, blue arm fragments beyond the visible disc.
    edge = add(r, mul(5.4, sub(broad, 0.5)), mul(2.0, sub(wisps, 0.5)))
    fall = sub(1.0, b.ramp(edge, 10.2, 17.2))
    if style == "dwarf":
        boundary = add(edge, mul(8.0, sub(n, 0.5)), mul(1.3, op("SINE", mul(0.64, x))))
        fall = mul(b.expo(core, 7.5), sub(1.0, b.ramp(boundary, 6.7, 15.5)))
        shine = mul(b.power(haze, 2.5), b.ramp(n, 0.31, 0.62), 1.09)
        warm = mul(0.44, warm)
    if style == "elliptical":
        light = b.col((1.08, 0.92, 0.72), add(mul(1.7, b.expo(core, 2.9)), mul(3.3, b.expo(core, 0.75))))
        return b.emission(light, fall)
    color = b.layers(
        b.col((1.0, 0.76, 0.57), smooth), b.col((0.49, 0.707, 1.18), shine), b.col((1.23, 0.83, 0.49), warm)
    )
    color = b.vec("MULTIPLY", color, comb.outputs[0])
    burst = b.ramp(add(mul(1.35, n), mul(0.68, wisps), grain), 1.64, 1.93)
    young = mul(shine, burst, add(0.35, mul(4.0, grain)))
    hii = mul(shine, b.ramp(add(mul(1.4, wisps), grain, n), 1.906, 2.20), 4.21)
    centre = add(mul(1.42, b.expo(core, 1.71)), mul(5.1, b.expo(r, 0.33)))
    if style == "dwarf":
        centre = mul(0.054, centre)
    color = b.layers(
        color, b.col((0.43, 0.72, 1.7), young), b.col((2.12, 0.10, 0.42), hii), b.col((1.14, 0.91, 0.62), centre)
    )
    if seed == 17:
        # The immediate solar neighbourhood has smaller voids and bright
        # stellar filaments. All scales stay locked in the same 3D coordinates.
        off = add(x, 8.18)
        distance = op("SQRT", add(mul(off, off), mul(y, y)))
        field = mul(0.94, sub(1.0, b.ramp(distance, 0.93, 3.9)))
        nearby = b.noise(flow, 2.37, 6, 0.59, 0.38, "Local bubble")
        mid = b.noise(q, 11.0, 6, 0.65, 0.42, "Local dust")
        fine = b.noise(q, 85.0, 5, 0.63, 0.0, "Fine gas")
        density = b.ramp(add(mul(nearby, 1.2), mid, mul(0.72, fine)), 1.08, 1.84)
        ratio = add(0.47, mul(0.86, density))
        blue = b.power(density, 2.34)
        extra = b.layers(
            b.col((0.33, 0.60, 1.10), mul(blue, 0.22)), b.col((0.88, 0.66, 0.52), mul(mid, fine, 0.155))
        )
        around = b.layers(b.col(color, ratio), extra)
        color = b.layers(b.col(color, sub(1.0, field)), b.col(around, field))
    return b.emission(color, fall, True)


def warp(x, y):
    t = (x * x + y * y) / 270
    return 0.33 * t * np.sin(np.arctan2(y, x) * 2.0) + 0.041 * np.sin(0.63 * y) * np.cos(0.72 * x)


def surface(col, parent, seed, style):
    side = 161
    grid = np.linspace(-18.6, 18.6, side, dtype=np.float32)
    x, y = np.meshgrid(grid, grid)
    z = warp(x, y)
    verts = np.stack((x, y, z), axis=-1).reshape(-1, 3)
    idx = np.arange(len(verts)).reshape(side, side)[:-1, :-1].ravel()
    faces = np.stack((idx, idx + 1, idx + side + 1, idx + side), axis=-1)
    mesh = bpy.data.meshes.new("Curved stellar disc")
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    mesh.update()
    o = link(bpy.data.objects.new("Dust • gas • blue associations", mesh), col)
    o.parent = parent
    o.data.materials.append(disk_material(seed, style))
    return o


def point_mesh(parent, group, name, positions, light, diameter):
    """An editable stellar population. The camera sets the minimum apparent size."""
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(positions))
    mesh.vertices.foreach_set("co", np.ascontiguousarray(positions, np.float32).ravel())
    flux = mesh.attributes.new("Light", "FLOAT_VECTOR", "POINT")
    flux.data.foreach_set("vector", np.ascontiguousarray(light, np.float32).ravel())
    rad = mesh.attributes.new("Radius", "FLOAT", "POINT")
    rad.data.foreach_set("value", np.ascontiguousarray(diameter / 2, np.float32).ravel())
    mesh.update()
    obj = link(bpy.data.objects.new(name, mesh), group)
    obj.parent = parent
    b = Graph(name + " • light")
    attr = b.node("Attribute", "Star colour", attribute_name="Light")
    mat = b.emission(attr.outputs["Vector"])
    mesh.materials.append(mat)
    m = obj.modifiers.new("Resolve stars", "NODES")
    tree = m.node_group = bpy.data.node_groups.new(name + " • particles", "GeometryNodeTree")
    for io in ("INPUT", "OUTPUT"):
        tree.interface.new_socket(name="Geometry", in_out=io, socket_type="NodeSocketGeometry")

    def node(k, x, y):
        n = tree.nodes.new(k)
        n.location = (x, y)
        return n

    src = node("NodeGroupInput", -620, 140)
    named = node("GeometryNodeInputNamedAttribute", -620, -40)
    named.data_type = "FLOAT"
    named.inputs["Name"].default_value = "Radius"
    pts = node("GeometryNodeMeshToPoints", -290, 140)
    setmat = node("GeometryNodeSetMaterial", -50, 140)
    setmat.inputs["Material"].default_value = mat
    end = node("NodeGroupOutput", 180, 140)
    for a, i, b, j in [
        (src, 0, pts, "Mesh"),
        (named, "Attribute", pts, "Radius"),
        (pts, 0, setmat, 0),
        (setmat, 0, end, 0),
    ]:
        tree.links.new(a.outputs[i], b.inputs[j])
    return obj


def generate_stars(col, parent, seed, out):
    # Warm field stars and an exponential older population, plus bound groups in
    # the spiral arms. The thickness of the disc grows with galactocentric radius.
    rng = np.random.default_rng(seed * 529 + 1)

    def emit(name, x, y, z, colours, lum, size, collection):
        r = np.sqrt(x * x + y * y)
        p = np.column_stack((x, y, z + warp(x, y)))
        xyz = np.clip(colours, 0.004, 4.0)
        valid = r < 18.5
        p = p[valid]
        l = lum[valid]
        rgb = xyz[valid]
        rad = size[valid]
        obj = point_mesh(parent, col, name, p, rgb * np.sqrt(l[:, None]) * 1.75, rad * 0.57)
        collection.append(np.column_stack((p, l, rgb)).astype("f"))
        return obj

    clouds = []
    objects = []
    n = 253000
    r = rng.gamma(1.94, 3.65, n)
    t = rng.random(n) * math.tau
    x, y = r * np.cos(t), r * np.sin(t)
    z = rng.normal(0.08, 0.16 + r * 0.016, n)
    cool = rng.random(n)
    u = rng.random(n)
    col0 = np.column_stack((1.46 - 0.78 * cool, 0.66 + 0.36 * np.sin(np.pi * cool), 0.39 + cool**1.6))
    lum = np.minimum(22.0, 0.028 * (0.00035 + u) ** -0.88)
    objects.append(
        emit("Field • disc and halo", x, y, z, col0, lum, 0.013 + 0.036 * np.clip(lum, 0, 3) ** 0.42, clouds)
    )
    n = 8900
    # Each blue association has its own radius, age and orbital drift.
    r = np.minimum(rng.gamma(2.63, 3.7, n), 21.0)
    j = rng.integers(0, 2, n)
    a = 4.02 * np.log(r + 1.25) - 0.91 - 0.18 * np.sin(0.94 * r) + j * np.pi
    side = rng.random(n) < 0.33
    a[side] = (
        4.02 * 0.831 * np.log(r[side] + 1.25)
        - 0.83
        - 0.22 * np.sin(1.52 * r[side])
        + rng.integers(0, 3, side.sum()) * math.tau / 3.0
    )
    a += rng.normal(0, 0.17 + 0.32 / (r + 1), n) + np.sin(r * 1.8 + j * 1.77) * 0.043
    sx = r * np.cos(a)
    sy = r * np.sin(a)
    luminous = rng.exponential(1, n) ** 1.15
    count = np.clip((luminous * 28.0 * np.exp(-r / 13)).astype(int) + 1, 1, 110)
    ix = np.repeat(np.arange(n), count)
    xx = sx[ix]
    yy = sy[ix]
    size = np.exp(rng.uniform(-3.75, -1.15, n))[ix]
    m = len(ix)
    x = xx + rng.normal(0, 1, m) * size
    y = yy + rng.normal(0, 1, m) * size
    z = 0.077 + rng.normal(0, 0.076, m)
    col0 = np.array(
        [[0.46, 0.69, 1.72], [0.85, 0.93, 1.21], [1.44, 0.68, 0.46], [1.95, 0.32, 0.54], [0.50, 0.84, 1.44]]
    )
    col1 = col0[rng.choice(len(col0), m, p=[0.41, 0.24, 0.09, 0.11, 0.15])]
    lum = np.minimum(18.0, (0.036 + 0.095 * rng.random(m)) * (0.001 + rng.random(m)) ** -0.75)
    objects.append(
        emit(
            "Associations • young stars", x, y, z, col1, lum, 0.019 + 0.032 * np.clip(lum, 0, 2.5) ** 0.45, clouds
        )
    )
    # Subpixel stars use the same locations in the optical pass and in the .blend.
    # Passing the geometry to the lens avoids sampling a faint star on one
    # exposure and missing it on the next.
    data = np.concatenate(clouds)
    data = data[np.argsort(-data[:, 3])]
    data.astype("<f4").tofile(out / "cloud.f32")
    return objects


def bulge(col, parent):
    # The front half of a tilted stellar spheroid contributes light along
    # the length of each chord, with a soft falloff at grazing angles.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48)
    o = bpy.context.object
    o.name = "Nuclear bar • old stars"
    for item in list(o.users_collection):
        item.objects.unlink(o)
    col.objects.link(o)
    o.parent = parent
    o.scale = (3.4, 1.8, 0.85)
    o.rotation_euler.z = 0.91
    for p in o.data.polygons:
        p.use_smooth = True
    b = Graph("Warm stellar spheroid")
    tc = b.node("TexCoord").outputs["Object"]
    sep = b.node("SeparateXYZ")
    b.feed(sep, 0, tc)
    x, y = sep.outputs[:2]
    r = b.op("SQRT", b.add(b.mul(x, x), b.mul(y, y)))
    g = b.mul(0.88, b.expo(r, 0.34), b.sub(1, b.ramp(r, 0.58, 1.0)))
    mat = b.emission((1.0, 0.79, 0.53, 1.0), g, True)
    o.data.materials.append(mat)
    return o


def setup(camera="main", samples=4):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = "One Petal • Galaxies"
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.max_bounces = 0
    sc.cycles.transparent_max_bounces = 6
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = False
    sc.cycles.use_animated_seed = False
    sc.cycles.seed = 7
    sc.render.resolution_percentage = 100
    sc.render.use_persistent_data = True
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 4
    sc.render.fps = 24
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "16"
    sc.render.image_settings.exr_codec = "ZIP"
    sc.view_settings.view_transform = "AgX"
    cm = group(sc, "00   Camera")
    data = bpy.data.cameras.new("56 degree lens")
    cam = link(bpy.data.objects.new("Flight • 24 fps", data), cm)
    sc.camera = cam
    data.sensor_fit = "HORIZONTAL"
    data.sensor_width = 36
    data.angle = math.radians(56.0)
    data.clip_start = 0.000001
    data.clip_end = 20000000
    sc.frame_start = 1515
    sc.frame_end = 1629
    for f in range(1514, 1631):
        cam.location = tuple(camera_position(f))
        cam.keyframe_insert(data_path="location", frame=f)
    sc.frame_set(1564)
    return sc


def galaxy(sc, seed, style, name, position=(0.0, 0.0, 0.0), transform=BASIS):
    col = group(sc, name)
    o = link(bpy.data.objects.new(name, None), col)
    o.matrix_world = Matrix(transform.tolist()).to_4x4()
    o.location = position
    o.empty_display_size = 0.04
    o["seed"] = seed
    o["morphology"] = style
    surface(col, o, seed, style)
    return o, col


def neighbours(sc):
    # Centre offsets from the existing scene's numerical sky directions, in kpc.
    # Each companion has its own tilt, size, morphology, dust and light.
    from mathutils import Euler

    items = [
        ("02   Large cloud", (-1.66, -38.49, -30.91), (0.641, 0.48, 0.53), (0.65, 0.19, 0.5), 33, "dwarf"),
        ("03   Small cloud", (-6.095, -31.39, -48.10), (0.367, 0.22, 0.26), (-0.21, 0.45, -0.49), 52, "dwarf"),
        ("04   Andromeda", (-453.88, 600.67, -163.64), (1.64, 1.36, 1.0), (1.24, -0.12, 0.35), 23, "spiral"),
        ("05   Triangulum", (-592.30, 513.25, -307.36), (0.68, 0.59, 0.4), (0.55, 0.18, -1.1), 47, "irregular"),
    ]
    for name, pos, scale, angle, seed, kind in items:
        parent, col = galaxy(sc, seed, kind, name, pos, np.eye(3))
        parent.rotation_euler = Euler(angle)
        parent.scale = scale
        if kind == "spiral":
            bulge(col, parent)


def sun_field(directory, host):
    # Small, deep populations local to the camera, in kiloparsecs. The tiny
    # values are relative to a local origin so sub-parsec structure is kept.
    # More distant views cannot separate single members of these groups.
    rng = np.random.default_rng(2027)
    arr = []
    n = 145000
    for j, sz in enumerate((0.002, 0.008, 0.032, 0.128, 0.512, 2.048, 8.192)):
        # Mixture of a disk and loose young associations.
        p = rng.uniform(-0.665, 0.665, size=(n, 3))
        # The nearest several groups really have depth in front of the lens.
        p[:, 2] *= 0.51 / (1 + sz)
        temp = rng.random(n)
        lum = np.minimum(19.0, 0.075 * (rng.random(n) + 0.0008) ** -0.91)
        colours = np.column_stack((1.36 - 0.81 * temp, 0.69 + 0.30 * np.sin(np.pi * temp), 0.52 + temp**1.75))
        arr.append(np.column_stack((p * sz, lum, colours, np.full(n, sz))).astype("f"))
    q = np.concatenate(arr)
    q.astype("<f4").tofile(directory / "local.f32")
    mesh = bpy.data.meshes.new("Seven nested stellar fields")
    mesh.vertices.add(len(q))
    mesh.vertices.foreach_set("co", np.ascontiguousarray(q[:, :3]).ravel())
    for name, start, stop, kind, attrib in [
        ("Luminosity", 3, 4, "FLOAT", "value"),
        ("Spectrum", 4, 7, "FLOAT_VECTOR", "vector"),
        ("Scale", 7, 8, "FLOAT", "value"),
    ]:
        field = mesh.attributes.new(name, kind, "POINT")
        field.data.foreach_set(attrib, np.ascontiguousarray(q[:, start:stop]).ravel())
    mesh.update()
    obj = link(bpy.data.objects.new("Local stars • lens pass", mesh), host)
    obj.location = tuple(-SOLAR_RADIUS * X)
    obj.hide_render = True
    obj.hide_viewport = True
    return obj


def render(sc, frame, dst):
    sc.frame_set(frame)
    sc.render.filepath = str(dst)
    start = time.monotonic()
    bpy.ops.render.render(write_still=True)
    print("Finished", frame, "in", round(time.monotonic() - start, 2), "seconds", flush=True)


def main(a):
    sc = setup(samples=a.samples)
    sc.render.resolution_x = a.width
    sc.render.resolution_y = a.height
    sc.render.threads = a.threads
    mw, col = galaxy(sc, 17, "spiral", "01   Milky Way")
    bulge(col, mw)
    a.out.mkdir(exist_ok=True, parents=True)
    clouds = generate_stars(col, mw, 17, a.out)
    neighbours(sc)
    sun_field(a.out, group(sc, "06   Lens populations"))
    if a.save:
        sc.render.filepath = "//Frames/"
        sc.frame_set(1565)
        for tag, f in [("Solar neighbourhood", 1528), ("Disc", 1547), ("Spiral", 1556), ("Local group", 1598)]:
            sc.timeline_markers.new(tag, frame=f)
        sc["About"] = (
            "The geometry and materials use no photographs. The small stars also export as points for the film lens."
        )
        sc["Scale"] = "One scene unit is one kiloparsec."
        sc["Generator"] = "One Petal • original galaxies"
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == "VIEW_3D":
                    space = area.spaces.active
                    space.region_3d.view_perspective = "CAMERA"
                    space.overlay.show_overlays = False
                    space.clip_start = 0.0001
                    space.clip_end = 1000000
        assert all(
            n.type not in ("TEX_IMAGE", "TEX_ENVIRONMENT")
            for m in bpy.data.materials
            if m.node_tree
            for n in m.node_tree.nodes
        )
        bpy.ops.wm.save_as_mainfile(filepath=str(a.out / "Galaxies.blend"), compress=True, check_existing=False)
    if not a.points:
        for obj in clouds:
            obj.hide_render = True
    for f in a.frames:
        if not (dst := a.out / ("%05d.exr" % f)).exists():
            render(sc, f, dst)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True, type=Path)
    a.add_argument("--frames", nargs="+", type=int, default=[])
    a.add_argument("--samples", type=int, default=6)
    a.add_argument("--width", type=int, default=1920)
    a.add_argument("--height", type=int, default=1080)
    a.add_argument("--threads", type=int, default=4)
    a.add_argument("--save", action="store_true")
    a.add_argument("--points", action="store_true")
    main(a.parse_args())

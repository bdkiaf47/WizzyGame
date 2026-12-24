# Pet A, Emberfox version: an angular, flat-shaded fire fox made of large facets.
# Run it from Blender's Scripting tab. It rebuilds only the things named "Ember" and touches nothing else.
# Stages: 1 body and legs (done), 2 head, ears and face (done), 3 mane and tail (done), 4 ankle flames (done), 5 materials and presentation (done).
# The creature faces -Y. Its left is +X.
import math
import os

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

UP_TO = 5
LABEL = "preview"  # the first word of the picture names


def srgb(text):
    c = [int(text[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)


CHARCOAL, PAW, GROOVE = srgb("342A36"), srgb("3B313D"), srgb("120C12")
CREAM, MARK, INK, GOLD = srgb("F8CC8E"), srgb("F02A10"), srgb("2A0E10"), srgb("FFC71C")
IRIS, PUPIL, NOSE, MOUTH, LINING = srgb("F05A10"), srgb("8E1208"), srgb("171014"), srgb("2C1112"), srgb("FF7418")
HEAT = [(0, srgb("C81408")), (.28, srgb("FA3410")), (.62, srgb("FF8412")), (1, srgb("FFCA24"))]  # root to tip of a flame
DARK = srgb("2A262D")  # the backdrop


# ------------------------------------------------------------------ building blocks
def chance(p, salt=0):
    """A steady "random" number from -1 to 1. Left and right get the same one, so the pet stays symmetrical."""
    v = math.sin(round(abs(p[0]), 3) * 127.1 + round(p[1], 3) * 311.7 + round(p[2], 3) * 74.7 + salt * 19.3) * 43758.5453
    return (v - math.floor(v)) * 2 - 1


def heat(t):
    """The flame color at t: deep red at 0, through orange, to gold at 1."""
    t = min(max(t, 0), 1)
    for (a, ca), (b, cb) in zip(HEAT, HEAT[1:]):
        if t <= b:
            k = (t - a) / (b - a)
            return tuple(u + (v - u) * k for u, v in zip(ca, cb))


class Piece:
    """Collects flat facets, each with its own color, into one mesh."""

    def __init__(self):
        self.faces, self.colors = [], []

    def solid(self, faces, color, vary=.09):
        """A closed shape. Bent four-sided faces are split into two triangles, which gives the cut-gem look."""
        volume = sum(Vector(f[0]).dot(Vector(a).cross(Vector(b))) for f in faces for a, b in zip(f[1:-1], f[2:]))
        for f in faces:
            f = [Vector(p) for p in (f if volume > 0 else reversed(f))]
            parts = [f]
            if len(f) == 4:
                flat = (f[1] - f[0]).cross(f[2] - f[0])
                if flat.length < 1e-9 or abs((f[3] - f[0]).dot(flat.normalized())) > .002:
                    parts = [[f[0], f[1], f[2]], [f[0], f[2], f[3]]] if (f[0] - f[2]).length <= (f[1] - f[3]).length else [[f[1], f[2], f[3]], [f[1], f[3], f[0]]]
            for q in parts:
                k = 1 + vary * chance(sum(q, Vector()) / len(q), 1)
                self.faces.append(q)
                # A color can also be a function of the position; then every corner gets its own, which blends across the facet
                self.colors.append([tuple(v * k for v in color(p)) for p in q] if callable(color) else tuple(v * k for v in color))

    def loft(self, rings, color, rough=.007, vary=.09):
        """Joins outlines with the same number of corners. rough nudges the corners, so the facets are not all alike."""
        def nudge(p):
            return (p[0] + (math.copysign(rough * chance(p, 2), p[0]) if abs(p[0]) > 1e-6 else 0), p[1] + rough * chance(p, 3), p[2] + rough * chance(p, 4))

        rings, n = [[nudge(p) for p in r] for r in rings], len(rings[0])
        faces = [list(rings[0]), list(reversed(rings[-1]))]
        for a, b in zip(rings, rings[1:]):
            faces += [[a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]] for k in range(n)]
        self.solid(faces, color, vary)

    def blade(self, path, widths, facing, thick, color, vary=.07, under=.6):
        """A flat pointed tuft with a raised ridge down the middle. path runs from the root to the tip."""
        path, facing, rings = [Vector(p) for p in path], Vector(facing).normalized(), []
        for k, (p, w) in enumerate(zip(path[:-1], widths)):
            along = (path[k + 1] - path[max(k - 1, 0)]).normalized()
            side = along.cross(facing).normalized()
            up = side.cross(along).normalized()
            rings.append([p + side * w, p + up * thick, p - side * w, p - up * thick * under])
        faces = [rings[0], list(reversed(rings[-1]))][:1]
        for a, b in zip(rings, rings[1:]):
            faces += [[a[k], b[k], b[(k + 1) % 4], a[(k + 1) % 4]] for k in range(4)]
        faces += [[rings[-1][k], path[-1], rings[-1][(k + 1) % 4]] for k in range(4)]
        self.solid(faces, color, vary)

    def flame(self, path, widths, facing, thick, cool=0.0, hot=1.0, under=.6):
        """A pointed flame. Its color runs from cool at the root to hot at the tip."""
        root, along = Vector(path[0]), Vector(path[-1]) - Vector(path[0])
        self.blade(path, widths, facing, thick, lambda p: heat(cool + (hot - cool) * (p - root).dot(along) / along.length_squared), .06, under)

    def add(self, other):
        self.faces += other.faces
        self.colors += other.colors
        return self

    def mirrored(self):
        other = Piece()
        other.faces = [[Vector((-p.x, p.y, p.z)) for p in reversed(f)] for f in self.faces]
        other.colors = [c[::-1] if isinstance(c, list) else c for c in self.colors]
        return other

    def finish(self, home, name, mat, joint, parent=None):
        """Makes the object. Its origin sits at the joint, so it can be rotated there when animated."""
        joint, spots, faces, colors = Vector(joint), {}, [], []
        for f, c in zip(self.faces, self.colors):
            f = [spots.setdefault(tuple(round(v, 5) for v in p - joint), len(spots)) for p in f]
            if len(set(f)) == len(f):
                faces.append(f)
                colors.append(c)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(list(spots), [], faces)
        layer = mesh.color_attributes.new("Color", 'FLOAT_COLOR', 'CORNER')
        layer.data.foreach_set("color", [v for p, c in zip(mesh.polygons, colors) for k in range(len(p.vertices)) for v in (*(c[k] if isinstance(c, list) else c), 1)])
        mesh.polygons.foreach_set("use_smooth", [False] * len(mesh.polygons))
        mesh.materials.append(mat)
        o = bpy.data.objects.new(name, mesh)
        home.objects.link(o)
        o.parent = parent
        o.location = joint - Vector(parent["joint"]) if parent else joint
        o["joint"] = list(joint)
        return o


def across(y, half, top, bottom, shoulder=.55, spine=.45, widest=.5):
    """A slice across the body: narrow along the spine, widest partway down, narrow again at the belly."""
    mid = bottom + (top - bottom) * widest
    side = [(half * spine, y, top), (half * .92, y, top - (top - mid) * shoulder), (half, y, mid), (half * .88, y, mid - (mid - bottom) * .62), (half * .42, y, bottom)]
    return side + [(-x, yy, z) for x, yy, z in reversed(side)]


def around(x, y, z, hx, hy, tilt=0.0):
    """A slice through a leg: a six-sided outline with a ridge down the outside. tilt lowers its front edge."""
    outline = [(-.80, -1), (.45, -1), (1, -.25), (.85, .72), (.25, 1), (-.80, .95)]
    return [(x + a * hx, y + b * hy, z + b * tilt) for a, b in outline]


def collection(name, parent):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in parent.children:
        parent.children.link(c)
    for o in list(c.objects):
        data = o.data
        bpy.data.objects.remove(o)
        if data and data.users == 0:
            bpy.data.batch_remove([data])
    return c


def material(name, rough, glow=0.0, shine=.12):
    """The colors are stored on the mesh, so no picture files are needed."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.clear()
    shader, out, color = nodes.new("ShaderNodeBsdfPrincipled"), nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeVertexColor")
    color.layer_name = "Color"
    links.new(color.outputs[0], shader.inputs["Base Color"])
    links.new(color.outputs[0], shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = glow
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Specular IOR Level"].default_value = shine
    links.new(shader.outputs[0], out.inputs[0])
    return m


# ------------------------------------------------------------------ stage 1: body and legs
LEG_X = .325
JOINTS = {  # hip or shoulder, knee, ankle
    "Front": ((LEG_X, -.55, 1.02), (LEG_X, -.52, .70), (LEG_X, -.58, .27)),
    "Hind": ((LEG_X, .42, 1.06), (LEG_X, .60, .62), (LEG_X, .74, .27)),
}


def stage1(home, mats):
    body = Piece()
    body.loft([across(.72, .16, 1.16, .94, .5, .55), across(.52, .30, 1.27, .86), across(.12, .285, 1.265, .84),
               across(-.40, .345, 1.29, .71), across(-.70, .310, 1.24, .73), across(-.88, .190, 1.12, .84, .5, .5)], CHARCOAL)
    torso = body.finish(home, "Ember_Torso", mats["Body"], (0, 0, 1.05))

    neck = Piece()
    neck.loft([[(x * 1.0, y, z) for x, y, z in ring] for ring in (
        [(.12, -.89, 1.02), (.28, -.70, 1.06), (.28, -.48, 1.16), (.12, -.28, 1.24), (-.12, -.28, 1.24), (-.28, -.48, 1.16), (-.28, -.70, 1.06), (-.12, -.89, 1.02)],
        [(.09, -.93, 1.30), (.20, -.80, 1.34), (.20, -.60, 1.42), (.09, -.47, 1.47), (-.09, -.47, 1.47), (-.20, -.60, 1.42), (-.20, -.80, 1.34), (-.09, -.93, 1.30)],
        [(.08, -.95, 1.54), (.17, -.86, 1.56), (.17, -.70, 1.61), (.08, -.60, 1.64), (-.08, -.60, 1.64), (-.17, -.70, 1.61), (-.17, -.86, 1.56), (-.08, -.95, 1.54)])], CHARCOAL)
    neck.finish(home, "Ember_Neck", mats["Body"], (0, -.60, 1.20), torso)

    stub = Piece()  # the dark root of the tail, which the flames will grow out of
    stub.loft([across(.56, .16, 1.18, .94, .5, .5), across(.78, .135, 1.15, .93, .5, .5), across(.98, .105, 1.12, .94, .5, .5)], CHARCOAL)
    stub.finish(home, "Ember_TailRoot", mats["Body"], (0, .62, 1.07), torso)

    x = LEG_X
    # The last outline of the upper leg is also the second outline of the lower leg, so the knee has no seam
    front_knee, hind_knee = around(x, -.51, .70, .126, .158), around(x, .60, .575, .118, .190, tilt=-.060)
    upper = {"Front": [around(x - .09, -.56, 1.20, .09, .14), around(x, -.54, .95, .140, .200), front_knee],
             "Hind": [around(x - .10, .42, 1.255, .11, .15), around(x, .40, 1.04, .152, .255, tilt=-.01), around(x + .005, .47, .76, .146, .245, tilt=-.035), hind_knee]}
    lower = {"Front": [around(x, -.51, .78, .100, .125), front_knee, around(x, -.57, .40, .104, .118), around(x, -.58, .14, .100, .112)],
             "Hind": [around(x, .57, .66, .092, .150, tilt=-.050), hind_knee, around(x, .755, .400, .104, .122, tilt=-.020), around(x, .745, .14, .100, .112)]}
    for leg, (hip, knee, ankle) in JOINTS.items():
        a, b, paw = Piece(), Piece(), Piece()
        a.loft(upper[leg], CHARCOAL)
        b.loft(lower[leg], CHARCOAL)
        y = ankle[1]

        def slice_y(yy, half, top, edge):  # an upright slice through the foot
            return [(x - half, yy, 0), (x - half * 1.02, yy, edge), (x - half * .66, yy, top), (x + half * .66, yy, top), (x + half * 1.02, yy, edge), (x + half, yy, 0)]

        paw.loft([slice_y(y + .150, .125, .235, .150), slice_y(y + .02, .155, .250, .150), slice_y(y - .09, .172, .205, .140)], PAW, .004)
        # Three chunky toes, with narrow dark grooves between them
        for k, (middle, half, ahead) in enumerate(((-.116, .052, 0), (0, .054, .028), (.116, .052, 0))):
            back, front, c = y - .075, y - .285 - ahead, x + middle
            outer = (-1 if k == 0 else 1 if k == 2 else 0)
            drop = .028 * abs(outer)
            profile = [(back, 0), (back, .212 - drop), (y - .185 - ahead, .200 - drop), (front + .014, .136), (front, 0)]
            left = [(c - half, yy, zz - (.02 if outer < 0 and zz > .15 else 0)) for yy, zz in profile]
            right = [(c + half, yy, zz - (.02 if outer > 0 and zz > .15 else 0)) for yy, zz in profile]
            paw.loft([left, right], PAW, 0, .07)
        paw.loft([[(x - .125, yy, z) for yy, z in ((y - .06, .004), (y - .06, .150), (y - .18, .135), (y - .258, .080), (y - .262, .004))],
                  [(x + .125, yy, z) for yy, z in ((y - .06, .004), (y - .06, .150), (y - .18, .135), (y - .258, .080), (y - .262, .004))]], GROOVE, 0, 0)
        for side, s in (("L", 1), ("R", -1)):
            p, q, r = (a, b, paw) if s > 0 else (a.mirrored(), b.mirrored(), paw.mirrored())
            thigh = p.finish(home, f"Ember_UpperLeg_{leg}{side}", mats["Body"], (s * hip[0], *hip[1:]), torso)
            shin = q.finish(home, f"Ember_LowerLeg_{leg}{side}", mats["Body"], (s * knee[0], *knee[1:]), thigh)
            r.finish(home, f"Ember_Paw_{leg}{side}", mats["Body"], (s * ankle[0], *ankle[1:]), shin)


# ------------------------------------------------------------------ stage 2: head, ears and face
HEAD = (0, -.66, 1.50)
EYE_BACK, EYE_FRONT = Vector((.302, -.845)), Vector((.125, -1.098))  # the flat slanted side of the head, seen from above
# Eye shapes: how far along from the outer corner (0) to the inner corner (1), and height
EYE = [
    (MARK, .006, [(0, 1.822), (.30, 1.806), (.58, 1.780), (.84, 1.722), (1, 1.634), (.56, 1.636), (.27, 1.678), (.12, 1.738)]),
    (INK, .010, [(.22, 1.768), (.53, 1.747), (.76, 1.708), (.96, 1.642), (.60, 1.650), (.38, 1.692)]),
    (GOLD, .014, [(.31, 1.744), (.54, 1.726), (.71, 1.700), (.885, 1.651), (.63, 1.657), (.45, 1.690)]),
    (IRIS, .017, [(.60, 1.717), (.70, 1.701), (.79, 1.677), (.78, 1.662), (.70, 1.660), (.62, 1.678)]),
    (PUPIL, .020, [(.672, 1.705), (.725, 1.692), (.728, 1.668), (.700, 1.662), (.672, 1.676)]),
]


def both_sides(points):
    """A half outline from back to front, completed with its mirror image."""
    return [tuple(p) for p in points] + [(-x, y, z) for x, y, z in reversed(points)]


def ridged(points):
    """Like both_sides, for a half outline whose last point lies on the middle line."""
    return [tuple(p) for p in points] + [(-x, y, z) for x, y, z in reversed(points[:-1])]


def stage2(home, mats):
    b, f = EYE_BACK, EYE_FRONT
    skull = Piece()
    # Every outline has a point on the middle line, so the forehead is a faceted wedge that narrows toward the top
    skull.loft([ridged([(.20, -.62, 1.50), (.275, -.84, 1.50), (.115, -1.06, 1.50), (0, -1.08, 1.50)]),
                ridged([(.295, -.60, 1.63), (b.x, b.y, 1.62), (f.x, f.y, 1.62), (0, -1.125, 1.62)]),
                ridged([(.300, -.58, 1.80), (b.x, b.y, 1.832), (f.x, f.y, 1.775), (0, -1.115, 1.765)]),
                ridged([(.225, -.59, 1.905), (.180, -.80, 1.930), (.078, -1.005, 1.868), (0, -1.045, 1.858)]),
                ridged([(.110, -.64, 1.955), (.085, -.76, 1.975), (.040, -.90, 1.942), (0, -.915, 1.957)])], CHARCOAL, 0)
    # The bridge: one slope with a middle ridge, from the forehead, between the eyes, down to the nose
    skull.loft([ridged([(.124, -1.070, 1.57), (.124, -1.090, 1.655), (.075, -1.110, 1.760), (0, -1.070, 1.845)]),
                ridged([(.118, -1.115, 1.565), (.115, -1.118, 1.630), (.060, -1.128, 1.712), (0, -1.130, 1.752)]),
                ridged([(.104, -1.160, 1.558), (.100, -1.160, 1.596), (.048, -1.165, 1.655), (0, -1.165, 1.676)]),
                ridged([(.054, -1.238, 1.545), (.056, -1.238, 1.562), (.034, -1.238, 1.590), (0, -1.238, 1.602)])], CHARCOAL, 0)
    jaw = Piece()
    jaw.loft([both_sides([(.10, -.70, 1.455), (.15, -.88, 1.445), (.036, -1.175, 1.432)]),
              both_sides([(.24, -.68, 1.505), (.268, -.87, 1.500), (.076, -1.222, 1.472)]),
              both_sides([(.312, -.66, 1.690), (.316, -.86, 1.632), (.066, -1.242, 1.556)])], CREAM, 0, .05)
    out = Vector((b.y - f.y, -(b.x - f.x))).normalized()
    out = out if out.x > 0 else -out
    # Brow: an angular ridge that follows the upper edge of the eye marking, from beside the bridge to the outer corner
    brow, rings = Piece(), []
    for k, z, tall, deep in ((1.02, 1.668, .030, .008), (.85, 1.738, .046, .017), (.58, 1.793, .052, .022), (.30, 1.818, .042, .016), (.02, 1.832, .012, .003)):
        p = b.lerp(f, .055 + .905 * k)
        rings.append([(p.x + out.x * d, p.y + out.y * d, h) for d, h in ((-.05, z), (deep, z), (deep * .45, z + tall), (-.05, z + tall * 1.15))])
    brow.loft(rings, PAW, 0, .05)
    skull.add(brow).add(brow.mirrored())
    head = skull.add(jaw).finish(home, "Ember_Head", mats["Body"], HEAD, bpy.data.objects["Ember_Neck"])

    # Eyes and markings: thin flat shapes stacked on the slanted sides of the head
    eye = Piece()
    for color, lift, shape in EYE:
        rings = []
        for depth in (-.02, lift):
            spots = [(b.lerp(f, .055 + .905 * k), z) for k, z in shape]
            rings.append([(p.x + out.x * depth, p.y + out.y * depth, z) for p, z in spots])
        eye.loft(rings, color, 0, .03)
    eye.add(eye.mirrored())
    eye.finish(home, "Ember_Eyes", mats["Eyes"], HEAD, head)

    # Nose, mouth and cheek fur
    face = Piece()
    face.loft([[(.058, -1.225, 1.588), (-.058, -1.225, 1.588), (-.050, -1.225, 1.545), (0, -1.225, 1.498), (.050, -1.225, 1.545)],
               [(.044, -1.292, 1.580), (-.044, -1.292, 1.580), (-.040, -1.300, 1.548), (0, -1.282, 1.505), (.040, -1.300, 1.548)]], NOSE, 0, .15)
    points, index = [], []
    for q in jaw.faces:
        index.append(list(range(len(points), len(points) + len(q))))
        points += q
    tree = BVHTree.FromPolygons(points, index)

    def on_jaw(y, z, lift):
        at, normal, _, _ = tree.ray_cast(Vector((1, y, z)), Vector((-1, 0, 0)))
        return at + normal * lift

    half = Piece()
    smirk = [(-.980, 1.584), (-1.030, 1.562), (-1.095, 1.529), (-1.190, 1.484), (-1.095, 1.511), (-1.018, 1.543)]
    half.loft([[on_jaw(y, z, d) for y, z in smirk] for d in (-.02, .005)], MOUTH, 0, 0)
    half.blade([(.225, -.940, 1.600), (.318, -.815, 1.638), (.415, -.690, 1.676), (.520, -.555, 1.755)], (.022, .078, .068), (.85, -.45, .25), .030, CREAM)
    half.blade([(.195, -.950, 1.555), (.325, -.810, 1.550), (.405, -.705, 1.540), (.490, -.585, 1.528)], (.018, .056, .046), (.85, -.45, .15), .032, CREAM)
    half.blade([(.150, -.985, 1.512), (.275, -.865, 1.482), (.335, -.775, 1.434), (.390, -.650, 1.340)], (.018, .058, .048), (.85, -.45, -.10), .034, CREAM)
    face.add(half).add(half.mirrored())
    face.finish(home, "Ember_Face", mats["Body"], HEAD, head)

    # Ears: hollow-fronted triangles, turned a little outward, with a set-back orange lining
    o, i, t = Vector((.388, -.660, 1.890)), Vector((.078, -.872, 1.910)), Vector((.368, -.695, 2.440))
    base = o + (i - o) * .22
    back = (i - o).cross(t - base).normalized()
    back = back if back.y > 0 else -back

    def at(s, h, deep=0.0):  # s runs from the outer to the inner edge, h from the base to the tip
        return o + (i - o) * s + (t - base) * h + back * deep

    rim = [at(0, 0), at(.22, 1), at(1, 0), at(.95, -.30), at(.14, -.30)]
    hole = [at(.31, .03), at(.41, .53), at(.865, 0), at(.80, -.24), at(.38, -.24)]
    floor = [p + back * .018 for p in hole]
    r1, r2 = at(.38, .04, .120), at(.45, -.30, .110)
    ear = Piece()
    shell = [[rim[k], rim[(k + 1) % 5], hole[(k + 1) % 5], hole[k]] for k in range(5)] + [[hole[k], hole[(k + 1) % 5], floor[(k + 1) % 5], floor[k]] for k in range(5)]
    shell += [floor, [rim[1], rim[0], r1], [rim[2], rim[1], r1], [rim[0], rim[4], r2, r1], [rim[3], rim[2], r1, r2], [rim[4], rim[3], r2]]
    ear.solid(shell, CHARCOAL)
    ear.colors = [LINING if len(f) == 5 else c for f, c in zip(ear.faces, ear.colors)]  # the floor of the hollow
    for side, piece, m in (("L", ear, 1), ("R", ear.mirrored(), -1)):
        piece.finish(home, "Ember_Ear_" + side, mats["Body"], (m * .22, -.74, 1.88), head)


# ------------------------------------------------------------------ stage 3: mane and tail
# The mane runs around the neck like a clock face: 0 is behind the ears, 90 the side of the neck, 180 the chest.
# For each spot: where a lock starts and where its tip ends
MANE = [
    (0, (0, -.62, 1.86), (0, -.10, 2.34)),
    (35, (.16, -.58, 1.82), (.32, -.02, 2.20)),
    (65, (.25, -.56, 1.71), (.53, .06, 1.93)),
    (90, (.29, -.56, 1.58), (.65, .07, 1.63)),
    (115, (.29, -.60, 1.47), (.67, -.02, 1.30)),
    (140, (.25, -.70, 1.40), (.60, -.36, 1.00)),
    (160, (.16, -.84, 1.38), (.37, -.86, .84)),
    (180, (0, -.93, 1.37), (0, -1.04, .68)),
]
# Three layers, back to front: where the locks sit, their length, width, how far forward, and their colors
LAYERS = [
    ((0, 31, 59, 85, 111, 136, 158, 180), 1.00, .195, .00, .10, 1.00),
    ((15, 45, 72, 98, 124, 147, 169), .80, .180, .05, .02, .88),
    ((86, 111, 135, 158, 180), .60, .155, .07, -.05, .76),
]
# Locks that fill the back of the mane and lie down over the shoulders: start and tip
NAPE = [
    ((0, -.52, 1.72), (0, .06, 1.98)), ((0, -.46, 1.52), (0, .16, 1.66)), ((0, -.40, 1.36), (0, .20, 1.36)),
    ((.14, -.50, 1.62), (.30, .10, 1.80)), ((.15, -.44, 1.44), (.31, .16, 1.48)), ((.17, -.42, 1.30), (.36, .10, 1.27)),
]
# Tail tongues seen from the side: name, middle line from root to tip as (y, z), half widths, half thickness
TAIL = [
    ("Front", [(.93, 1.10), (1.00, 1.28), (.97, 1.52), (1.01, 1.87)], (.08, .14, .11), .12),
    ("Main", [(.92, 1.07), (1.12, 1.25), (1.24, 1.50), (1.27, 1.78), (1.45, 2.12)], (.10, .24, .27, .17), .20),
    ("Upper", [(.95, 1.06), (1.25, 1.18), (1.47, 1.38), (1.58, 1.60), (1.54, 1.86)], (.10, .22, .20, .13), .17),
    ("Back", [(.95, 1.04), (1.30, 1.08), (1.60, 1.16), (1.79, 1.30), (1.82, 1.52)], (.09, .19, .16, .10), .15),
    ("Lower", [(.94, 1.03), (1.22, .97), (1.50, .92), (1.82, 1.02)], (.09, .15, .12), .13),
    ("Under", [(.93, 1.02), (1.08, .91), (1.24, .72)], (.08, .09), .08),
]


def stage3(home, mats):
    neck, root = bpy.data.objects["Ember_Neck"], bpy.data.objects["Ember_TailRoot"]

    def spot(angle):
        for (a, r0, t0), (b, r1, t1) in zip(MANE, MANE[1:]):
            if angle <= b:
                k = (angle - a) / (b - a)
                return Vector(r0).lerp(Vector(r1), k), Vector(t0).lerp(Vector(t1), k)

    crest, side, chest = Piece(), Piece(), Piece()
    for angles, length, width, ahead, cool, hot in LAYERS:
        for angle in angles:
            start, tip = spot(angle)
            turn = math.radians(angle)
            facing = Vector((math.sin(turn), -.6, math.cos(turn)))
            wobble = chance((angle * .01, length, 0), 7)
            if 100 < angle < 150:
                start += Vector((-.05, .07, -.05))  # tucked in, so the cheek fur stays in front
                ahead = 0
            start = start + Vector((0, -ahead * (1 - .5 * angle / 180), 0)) + facing * ahead * .35
            reach = (tip - spot(angle)[0]) * length * (1 + .07 * wobble)
            path = [start + reach * t + facing * (.075 - .035 * max(0, angle - 110) / 70) * lift for t, lift in ((0, 0), (.36, 1), (.70, .75), (1, 0))]
            lock = Piece()
            lock.flame(path, (width * .62, width, width * .68), facing, .055, cool, hot)
            part = crest if angle < 45 else side if angle < 145 else chest
            part.add(lock)
            if 0 < angle < 180 and part is not side:
                part.add(lock.mirrored())
    for start, tip in NAPE:
        start, tip = Vector(start), Vector(tip)
        facing = Vector((start.x * 3, .25, 1))
        path = [start.lerp(tip, t) + facing.normalized() * .06 * lift for t, lift in ((0, 0), (.36, 1), (.70, .75), (1, 0))]
        lock = Piece()
        lock.flame(path, (.12, .185, .12), facing, .055, .04, .92)
        crest.add(lock)
        if start.x:
            crest.add(lock.mirrored())
    # A red sleeve under the locks, so no dark neck shows between them
    sleeve = Piece()
    sleeve.loft([both_sides([(.24, -.24, 1.22), (.29, -.62, 1.16), (.15, -.95, 1.08)]),
                 both_sides([(.23, -.41, 1.48), (.27, -.66, 1.44), (.17, -.97, 1.36)]),
                 both_sides([(.18, -.50, 1.66), (.23, -.70, 1.58), (.16, -.975, 1.50)]),
                 both_sides([(.17, -.49, 1.90), (.20, -.62, 1.84), (.08, -.72, 1.80)])], heat(.08), 0, .05)
    chest.add(sleeve)
    crest.finish(home, "Ember_Mane_Crest", mats["Flame"], (0, -.62, 1.82), neck)
    chest.finish(home, "Ember_Mane_Chest", mats["Flame"], (0, -.88, 1.38), neck)
    for name, piece, m in (("L", side, 1), ("R", side.mirrored(), -1)):
        piece.finish(home, "Ember_Mane_Side" + name, mats["Flame"], (m * .27, -.58, 1.56), neck)

    # Tail: a red heart with smaller flames on both sides, and six big tongues that can each sway
    heart, half = Piece(), Piece()
    heart.flame([(0, .88, 1.06), (0, 1.08, 1.12), (0, 1.32, 1.24), (0, 1.50, 1.42)], (.12, .22, .20), (1, 0, 0), .23, 0, .45, 1)
    for path, widths, hot in (([(.05, .92, 1.08), (.17, 1.08, 1.26), (.21, 1.16, 1.48), (.17, 1.20, 1.74)], (.08, .13, .10), .62),
                              ([(.05, .93, 1.06), (.18, 1.16, 1.14), (.23, 1.36, 1.28), (.20, 1.48, 1.50)], (.08, .13, .10), .66),
                              ([(.05, .92, 1.03), (.16, 1.12, .99), (.20, 1.32, .98), (.18, 1.55, 1.08)], (.07, .11, .09), .62)):
        half.flame(path, widths, (1, 0, 0), .06, .0, hot)
    heart.add(half).add(half.mirrored())
    base = heart.finish(home, "Ember_Tail_Heart", mats["Flame"], (0, .92, 1.06), root)
    for name, line, widths, thick in TAIL:
        tongue = Piece()
        line = [(.92 + (y - .92) * 1.16, 1.05 + (z - 1.05) * 1.07) for y, z in line]
        tongue.flame([(0, y, z) for y, z in line], [w * 1.14 for w in widths], (1, 0, 0), thick, .05, 1, 1)
        tongue.finish(home, "Ember_Tail_" + name, mats["Flame"], (0, *line[0]), base)


# ------------------------------------------------------------------ stage 4: ankle flames
# Each cuff is a ring of leaf-shaped flames. For each one: direction (0 is the front, 90 the outer side, 180 the heel),
# height, half width, and how far the tip leans out. The first six are the big golden ones, the rest the red ones between them.
CUFF = [
    (20, .27, .104, .080), (76, .40, .110, .115), (130, .35, .104, .135), (184, .52, .110, .110), (240, .33, .102, .090), (302, .30, .100, .070),
    (50, .36, .070, .030), (106, .43, .070, .045), (160, .49, .070, .045), (215, .42, .070, .035), (272, .35, .066, .025), (342, .33, .066, .015),
]


def stage4(home, mats):
    for leg, (_, _, ankle) in JOINTS.items():
        cuff = Piece()
        for k, (angle, height, width, lean) in enumerate(CUFF):
            turn, inner = math.radians(angle), k >= 6
            out = Vector((math.sin(turn), -math.cos(turn), 0))
            size = 1.06 if leg == "Hind" else 1
            foot = Vector((ankle[0], ankle[1], .215 + (.03 if inner else 0)))
            near = .105 if inner else .125
            path = [foot + out * (near - .065), foot + out * (near + .030) + Vector((0, 0, height * .33 * size)),
                    foot + out * (near + .030 + lean * .35) + Vector((0, 0, height * .62 * size)), foot + out * (near + lean) + Vector((0, 0, height * size))]
            cuff.flame(path, (width * .62, width, width * .62), out, .034, *((0, .52) if inner else (.12, 1)))
        for side, s in (("L", 1), ("R", -1)):
            piece = cuff if s > 0 else cuff.mirrored()
            piece.finish(home, f"Ember_Cuff_{leg}{side}", mats["Flame"], (s * ankle[0], *ankle[1:]), bpy.data.objects[f"Ember_LowerLeg_{leg}{side}"])


# ------------------------------------------------------------------ backdrop, light and pictures
VIEWS = {  # camera position, what it looks at, lens
    "hero": ((-6.6, -6.2, 1.95), (0, .22, 1.20), 84),
    "front": ((0, -9.5, 1.60), (0, 0, 1.20), 82),
    "side": ((-9.5, .35, 1.50), (0, .35, 1.20), 80),
    "back": ((5.4, 7.6, 2.2), (0, .25, 1.18), 74),
    "ankles": ((-5.0, -4.7, 1.5), (0, 0, .42), 82),
    "face": ((-3.7, -4.35, 1.95), (0, -.86, 1.86), 98),
    "face_front": ((0, -6.5, 1.75), (0, -.9, 1.86), 104),
    "far": ((-12, -13, 9), (0, 0, 1.0), 50),  # about how far away a Roblox player sees it
}


def backdrop(home):
    scene = bpy.context.scene
    floor = bpy.data.meshes.new("Ember_Floor")
    floor.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.get("Ember_Floor") or bpy.data.materials.new("Ember_Floor")
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.clear()
    lit, dark, mix, out = (nodes.new(n) for n in ("ShaderNodeBsdfDiffuse", "ShaderNodeEmission", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    spot, far, fade = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeVectorMath"), nodes.new("ShaderNodeMapRange")
    lit.inputs[0].default_value, dark.inputs[0].default_value = (*srgb("5C4D57"), 1), (*DARK, 1)
    far.operation = 'LENGTH'
    fade.inputs["From Min"].default_value, fade.inputs["From Max"].default_value = 1.6, 6.5  # the floor melts into the backdrop
    for a, b in ((spot.outputs["Position"], far.inputs[0]), (far.outputs["Value"], fade.inputs["Value"]), (fade.outputs[0], mix.inputs[0]),
                 (lit.outputs[0], mix.inputs[1]), (dark.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0])):
        links.new(a, b)
    floor.materials.append(m)
    home.objects.link(bpy.data.objects.new("Ember_Floor", floor))
    world = bpy.data.worlds.get("Ember_Backdrop") or bpy.data.worlds.new("Ember_Backdrop")
    scene.world, world.use_nodes = world, True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    nodes.clear()
    seen, light, ray, mix, out = (nodes.new(n) for n in ("ShaderNodeBackground", "ShaderNodeBackground", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeOutputWorld"))
    seen.inputs[0].default_value, light.inputs[0].default_value, light.inputs[1].default_value = (*DARK, 1), (*srgb("8A8494"), 1), .85
    for a, b in ((ray.outputs["Is Camera Ray"], mix.inputs[0]), (light.outputs[0], mix.inputs[1]), (seen.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0])):
        links.new(a, b)

    def lamp(name, kind, color, power, at, size=.1):
        data = bpy.data.lights.new("Ember_" + name, kind)
        data.color, data.energy = color, power
        if kind == 'SUN':
            data.angle = size
        else:
            data.size = size
        o = bpy.data.objects.new("Ember_" + name, data)
        o.location = at
        o.rotation_euler = (Vector((0, 0, .8)) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
        home.objects.link(o)

    lamp("Key", 'SUN', (1, .95, .92), 3.6, (-5, -4, 7), .12)
    lamp("Fill", 'SUN', (.80, .82, 1), .8, (6, -5, 3), .6)
    lamp("Rim", 'SUN', (1, .42, .16), 3.4, (5, 6.5, 2.6), .1)
    lamp("RimLeft", 'SUN', (1, .38, .14), 1.6, (-7, 6, 2.2), .1)
    # The fire lights up the body around it
    for name, power, at in (("Mane", 9, (0, .28, 1.62)), ("Tail", 9, (0, .98, 1.62)), ("Belly", 5, (0, .05, .40))):
        data = bpy.data.lights.new("Ember_Fire" + name, 'POINT')
        data.color, data.energy, data.shadow_soft_size = (1, .36, .10), power, .25
        o = bpy.data.objects.new("Ember_Fire" + name, data)
        o.location = at
        home.objects.link(o)
    camera = bpy.data.objects.new("Ember_Camera", bpy.data.cameras.new("Ember_Camera"))
    home.objects.link(camera)
    scene.camera = camera
    aim(camera, "hero")
    scene.render.engine = 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'Standard'
    return camera


def aim(camera, name):
    at, look, lens = VIEWS[name]
    camera.location = at
    camera.rotation_euler = (Vector(look) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    camera.data.lens = lens


def pictures(camera, stage, folder):
    scene = bpy.context.scene
    os.makedirs(folder, exist_ok=True)
    for name in VIEWS:
        aim(camera, name)
        scene.render.resolution_x, scene.render.resolution_y = 1100, 900
        scene.render.filepath = os.path.join(folder, f"{LABEL}_{name}.png")
        bpy.ops.render.render(write_still=True)
    aim(camera, "hero")


def main(up_to=UP_TO, folder=None):
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    root = collection("PetA_Emberfox", bpy.context.scene.collection)
    body, scene = collection("Ember_Body", root), collection("Ember_Scene", root)
    face = collection("Ember_Face", root)
    flames = collection("Ember_Flames", root)
    mats = {"Body": material("Ember_Body", .55, shine=.22), "Eyes": material("Ember_Eyes", .35, .40, .30), "Flame": material("Ember_Flame", .7, .38, .05)}
    stage1(body, mats)
    if up_to >= 2:
        stage2(face, mats)
    if up_to >= 3:
        stage3(flames, mats)
    if up_to >= 4:
        stage4(flames, mats)
    camera = backdrop(scene)
    if folder is None and bpy.data.filepath:
        folder = os.path.join(os.path.dirname(bpy.data.filepath), "Pet A Emberfox Previews")
    if folder:
        pictures(camera, up_to, folder)
    counts = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for c in (body, face, flames) for o in c.objects}
    print(f"Emberfox stage {up_to}: {len(counts)} pieces, {sum(counts.values())} triangles")
    return counts


if __name__ == "__main__":
    main()

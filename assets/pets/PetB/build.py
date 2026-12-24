# Pet B, Shadow Trickster: an angular, flat-shaded shadow cat, built the same way as Emberfox.
# Run it from Blender's Scripting tab. It rebuilds only the things named "Shade" and touches nothing else.
# Stages: 1 body, head, legs and paws (done), 2 face and ears (done), 3 spiral tail (done), 4 collar and gemstone (done), 5 markings and magic (done), 6 materials, light and presentation (done).
# The creature faces -Y. Its left is +X.
import math
import os

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

UP_TO = 6
LABEL = f"stage{UP_TO}"  # the first word of the preview picture names


def srgb(text):
    c = [int(text[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)


COAT, PAW, GROOVE = srgb("261C31"), srgb("2F253C"), srgb("0E0914")
MOUTH = os.environ.get("SHADE_MOUTH", "thick")  # "original", "thick" (a thicker line) or "bold" (thicker, on a lighter muzzle, with a bigger smirk)
SMILES = {  # the right half of the mouth: where it runs (across, height) and half its thickness
    "original": ([(.001, 1.440), (.050, 1.418), (.100, 1.430), (.150, 1.472)], [.004, .0055, .0050, .001], .003),
    "thick": ([(.001, 1.440), (.050, 1.418), (.100, 1.430), (.150, 1.472)], [.011, .0125, .0120, .003], .007),
    "bold": ([(.001, 1.440), (.050, 1.414), (.105, 1.426), (.150, 1.470), (.172, 1.512)], [.011, .0130, .0125, .0090, .002], .007),
}
MUZZLE = srgb("5A447A")
INK, NOSE, LASH = srgb("0C0714"), srgb("120B1A"), srgb("7C1838")
VIOLET, BRIGHT, PINK, DEEP, SLIT, SPARK = srgb("7A28E8"), srgb("B45CFF"), srgb("F0A6FF"), srgb("8A2BF0"), srgb("3A0A94"), srgb("FFF0FF")
DARK = srgb("191226")  # the backdrop


# ------------------------------------------------------------------ building blocks
def chance(p, salt=0):
    """A steady "random" number from -1 to 1. Left and right get the same one, so the pet stays symmetrical."""
    v = math.sin(round(abs(p[0]), 3) * 127.1 + round(p[1], 3) * 311.7 + round(p[2], 3) * 74.7 + salt * 19.3) * 43758.5453
    return (v - math.floor(v)) * 2 - 1


def blend(stops):
    """A color ramp: blend([(0, a), (1, b)]) gives a function from 0..1 to a color."""
    def pick(t):
        t = min(max(t, stops[0][0]), stops[-1][0])
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if t <= b:
                k = (t - a) / (b - a)
                return tuple(u + (v - u) * k for u, v in zip(ca, cb))
    return pick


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


def both_sides(points):
    """A half outline from back to front, completed with its mirror image."""
    return [tuple(p) for p in points] + [(-x, y, z) for x, y, z in reversed(points)]


def ridged(points):
    """Like both_sides, for a half outline whose last point lies on the middle line."""
    return [tuple(p) for p in points] + [(-x, y, z) for x, y, z in reversed(points[:-1])]


# ------------------------------------------------------------------ stage 1: body, head, legs and paws
LEG_X = .265
JOINTS = {  # hip or shoulder, knee, ankle
    "Front": ((LEG_X, -.55, 1.06), (LEG_X, -.55, .72), (LEG_X, -.60, .24)),
    "Hind": ((LEG_X, .46, 1.10), (LEG_X, .52, .60), (LEG_X, .70, .24)),
}
HEAD = (0, -.58, 1.46)


def stage1(home, mats):
    body = Piece()
    body.loft([across(.70, .13, 1.25, 1.02, .5, .55), across(.52, .255, 1.345, .90), across(.14, .235, 1.315, .84),
               across(-.30, .280, 1.345, .74), across(-.60, .270, 1.365, .74), across(-.74, .150, 1.12, .81, .5, .5)], COAT)
    torso = body.finish(home, "Shade_Torso", mats["Body"], (0, 0, 1.08))

    def neck_ring(y, z, wide, deep, slope):  # eight corners, higher at the back than at the front
        turn = [math.radians(22.5 + 45 * k) for k in range(8)]
        return [(wide * math.sin(a), y + deep * math.cos(a), z + slope * math.cos(a)) for a in turn]

    neck = Piece()  # it runs down into the chest, so the front is one smooth shape
    neck.loft([neck_ring(-.50, .86, .150, .24, .06), neck_ring(-.53, 1.09, .228, .315, .10), neck_ring(-.56, 1.28, .215, .250, .11), neck_ring(-.60, 1.53, .200, .190, .03)], COAT)
    neck = neck.finish(home, "Shade_Neck", mats["Body"], (0, -.56, 1.24), torso)

    # Head, measured from the concept picture. Outlines from the chin up; each runs from the back of the head round to the nose.
    # The face is almost flat, the jaw is wide and shallow, and the forehead slopes straight up into the ears.
    soft = blend([(0, MUZZLE), (.35, MUZZLE), (1, COAT)])
    lower = COAT if MOUTH != "bold" else lambda q: soft(max((abs(q[0]) - .06) / .16, (q[2] - 1.46) / .10, (q[1] + 1.06) / .15))  # the light muzzle melts into the cheeks
    skull = Piece()
    skull.loft([ridged([(.08, -.50, 1.450), (.18, -.56, 1.430), (.230, -.70, 1.385), (.190, -.88, 1.362), (.100, -.985, 1.355), (0, -1.000, 1.355)]),
                ridged([(.15, -.40, 1.580), (.33, -.50, 1.560), (.375, -.70, 1.500), (.285, -.925, 1.455), (.115, -1.060, 1.445), (0, -1.085, 1.445)]),
                ridged([(.17, -.35, 1.720), (.38, -.45, 1.700), (.445, -.67, 1.660), (.355, -.885, 1.600), (.105, -1.065, 1.580), (0, -1.085, 1.580)]),
                ridged([(.16, -.36, 1.880), (.28, -.44, 1.870), (.375, -.67, 1.850), (.350, -.850, 1.830), (.110, -1.0246, 1.800), (0, -1.0620, 1.800)]),
                ridged([(.13, -.42, 1.980), (.18, -.47, 1.980), (.265, -.64, 1.970), (.240, -.800, 1.955), (.120, -.945, 1.930), (0, -.975, 1.928)]),
                ridged([(.07, -.50, 2.035), (.15, -.53, 2.040), (.190, -.62, 2.040), (.150, -.730, 2.030), (.070, -.815, 2.012), (0, -.835, 2.010)])], lower, 0)
    fur = COAT if MOUTH != "bold" else lambda q: soft(max((q[2] - 1.50) / .15, (q[1] + 1.06) / .10))  # fades into the coat upward and backward
    # The muzzle: short and soft, wide at the mouth, with the nose at its upper front edge
    skull.loft([ridged([(.070, -1.00, 1.360), (.185, -.985, 1.460), (.140, -1.02, 1.560), (.080, -1.035, 1.670), (0, -1.050, 1.710)]),
                ridged([(.045, -1.050, 1.378), (.120, -1.070, 1.455), (.100, -1.088, 1.535), (.058, -1.090, 1.602), (0, -1.098, 1.622)]),
                ridged([(.012, -1.114, 1.462), (.030, -1.122, 1.482), (.052, -1.138, 1.520), (.044, -1.138, 1.549), (0, -1.142, 1.560)])], fur, 0, .05)
    # Cheek fur: each side of the face carries on backward into two thick tufts with violet tips
    edge = [Vector(q) for q in ((.340, -.78, 1.780), (.450, -.50, 1.780), (.540, -.35, 1.775), (.490, -.38, 1.680), (.510, -.38, 1.600), (.330, -.48, 1.475), (.290, -.82, 1.500))]
    outside, inside = Vector((.468, -.655, 1.665)), Vector((.330, -.420, 1.660))
    cheek, fur = Piece(), blend([(0, COAT), (.40, COAT), (.72, VIOLET), (1, BRIGHT)])
    cheek.solid([f for a, b in zip(edge, edge[1:] + edge[:1]) for f in ([a, b, outside], [b, a, inside])], COAT)
    for path, widths in (([(.360, -.70, 1.725), (.465, -.52, 1.725), (.555, -.36, 1.755), (.643, -.20, 1.815)], (.075, .112, .075)),
                         ([(.310, -.74, 1.545), (.420, -.56, 1.560), (.505, -.42, 1.575), (.590, -.27, 1.620)], (.060, .105, .070))):
        root, along = Vector(path[0]), Vector(path[-1]) - Vector(path[0])
        cheek.blade(path, widths, (.80, -.55, 0), .055, lambda q, root=root, along=along: fur((q - root).dot(along) / along.length_squared), .05)
    skull.add(cheek).add(cheek.mirrored())
    skull.finish(home, "Shade_Head", mats["Body"], HEAD, neck)

    x = LEG_X
    # The last outline of the upper leg is also the second outline of the lower leg, so the knee has no seam
    front_knee, hind_knee = around(x, -.55, .72, .112, .138), around(x, .52, .60, .108, .165, tilt=-.065)
    upper = {"Front": [around(x - .09, -.56, 1.25, .085, .14), around(x, -.55, 1.02, .130, .185), front_knee],
             "Hind": [around(x - .10, .47, 1.30, .095, .14), around(x - .005, .45, 1.10, .140, .235, tilt=-.01), around(x + .005, .45, .84, .140, .232, tilt=-.035), hind_knee]}
    lower = {"Front": [around(x, -.55, .80, .088, .108), front_knee, around(x, -.585, .42, .092, .106), around(x, -.60, .13, .098, .110)],
             "Hind": [around(x, .50, .69, .084, .130, tilt=-.055), hind_knee, around(x, .725, .385, .088, .108, tilt=-.030), around(x, .705, .13, .096, .108)]}
    for leg, (hip, knee, ankle) in JOINTS.items():
        a, b, paw = Piece(), Piece(), Piece()
        a.loft(upper[leg], COAT)
        b.loft(lower[leg], COAT)
        y = ankle[1]

        def slice_y(yy, half, top, edge):  # an upright slice through the foot
            return [(x - half * .92, yy, 0), (x - half, yy, edge), (x - half * .62, yy, top), (x + half * .62, yy, top), (x + half, yy, edge), (x + half * .92, yy, 0)]

        paw.loft([slice_y(y + .135, .100, .185, .100), slice_y(y + .02, .138, .225, .120), slice_y(y - .10, .152, .190, .115)], PAW, .003)
        # Three rounded toes, with narrow dark grooves between them
        for middle, half, ahead, outer in ((-.103, .046, 0, -1), (0, .049, .026, 0), (.103, .046, 0, 1)):
            back, front, c = y - .075, y - .262 - ahead, x + middle
            drop = .024 * abs(outer)
            profile = [(back, 0), (back, .188 - drop), (y - .170 - ahead, .182 - drop), (front + .022, .128 - drop * .5), (front, .060), (front + .012, 0)]
            left = [(c - half, yy, zz - (.02 if outer < 0 and zz > .14 else 0)) for yy, zz in profile]
            right = [(c + half, yy, zz - (.02 if outer > 0 and zz > .14 else 0)) for yy, zz in profile]
            paw.loft([left, right], PAW, 0, .07)
        side_view = ((y - .06, .004), (y - .06, .135), (y - .165, .125), (y - .235, .075), (y - .240, .004))
        paw.loft([[(x + s * .112, yy, z) for yy, z in side_view] for s in (-1, 1)], GROOVE, 0, 0)
        for side, s in (("L", 1), ("R", -1)):
            p, q, r = (a, b, paw) if s > 0 else (a.mirrored(), b.mirrored(), paw.mirrored())
            thigh = p.finish(home, f"Shade_UpperLeg_{leg}{side}", mats["Body"], (s * hip[0], *hip[1:]), torso)
            shin = q.finish(home, f"Shade_LowerLeg_{leg}{side}", mats["Body"], (s * knee[0], *knee[1:]), thigh)
            r.finish(home, f"Shade_Paw_{leg}{side}", mats["Body"], (s * ankle[0], *ankle[1:]), shin)


# ------------------------------------------------------------------ stage 2: eyes, nose, mouth and ears
# Eye shapes as (distance from the middle of the face, height), measured from the concept picture. Later ones lie on top.
EYE = [
    (LASH, .002, [(.364, 1.845), (.300, 1.811), (.322, 1.700), (.341, 1.760)]),
    (INK, .004, [(.360, 1.838), (.285, 1.803), (.205, 1.765), (.148, 1.704), (.112, 1.630), (.100, 1.560), (.172, 1.560), (.238, 1.575), (.298, 1.630), (.328, 1.706)]),
    ("iris", .007, [(.314, 1.768), (.252, 1.757), (.190, 1.724), (.145, 1.665), (.120, 1.580), (.174, 1.580), (.232, 1.596), (.284, 1.646)]),
    (DEEP, .009, [(.243, 1.750), (.196, 1.726), (.172, 1.690), (.178, 1.628), (.205, 1.592), (.232, 1.632), (.248, 1.690)]),
    (SLIT, .011, [(.212, 1.728), (.196, 1.690), (.197, 1.645), (.207, 1.606), (.219, 1.645), (.224, 1.690)]),
    (SPARK, .013, [(.262, 1.738), (.240, 1.722), (.258, 1.700), (.279, 1.716)]),
]


def stage2(home, mats):
    head = bpy.data.objects["Shade_Head"]
    joint = Vector(HEAD)
    tree = BVHTree.FromPolygons([v.co + joint for v in head.data.vertices], [tuple(q.vertices) for q in head.data.polygons])

    # Eyes: thin flat shapes stacked on the slanted front of the face
    a, b, c, d = (Vector(q) for q in ((.105, -1.065, 1.580), (.355, -.885, 1.600), (.350, -.850, 1.830), (.110, -1.0246, 1.800)))
    out = (c - a).cross(d - b).normalized()
    out = out if out.y < 0 else -out
    base = max(q.dot(out) for q in (a, b, c, d))  # just clear of the face
    eye, iris = Piece(), blend([(0, PINK), (.45, BRIGHT), (1, VIOLET)])
    for color, lift, shape in EYE:
        spots = [Vector((x, (base - x * out.x - z * out.z) / out.y, z)) for x, z in shape]
        shade = (lambda q: iris((q.z - 1.58) / .19)) if color == "iris" else color
        eye.loft([[q + out * h for q in spots] for h in (-.03, lift)], shade, 0, 0)
    eye.add(eye.mirrored())
    eye.finish(home, "Shade_Eyes", mats["Eyes"], HEAD, head)

    # Nose, and a thin line that curls up into a smirk
    face = Piece()
    face.loft([[(.058, -1.115, 1.566), (-.058, -1.115, 1.566), (-.050, -1.105, 1.525), (0, -1.095, 1.466), (.050, -1.105, 1.525)],
               [(.044, -1.158, 1.556), (-.044, -1.158, 1.556), (-.038, -1.158, 1.530), (0, -1.146, 1.488), (.038, -1.158, 1.530)]], NOSE, 0, .15)

    def on_face(x, z, lift):
        at, normal, _, _ = tree.ray_cast(Vector((x, -3, z)), Vector((0, 1, 0)))
        return at + Vector((0, -lift, 0))

    def line(spots, widths, lift):
        fine = []
        for (p, w), (q, v) in zip(zip(spots, widths), zip(spots[1:], widths[1:])):
            fine += [(p[0] + (q[0] - p[0]) * t / 3, p[1] + (q[1] - p[1]) * t / 3, w + (v - w) * t / 3) for t in range(3)]
        fine.append((*spots[-1], widths[-1]))
        piece = Piece()
        piece.loft([[on_face(x, z + w, lift), on_face(x, z - w, lift), on_face(x, z - w, -.02), on_face(x, z + w, -.02)] for x, z, w in fine], INK, 0, 0)
        return piece

    smile = line(*SMILES[MOUTH])
    face.add(smile).add(smile.mirrored())
    face.finish(home, "Shade_NoseMouth", mats["Body"], HEAD, head)

    # Ears: tall, wide at the base and hollow at the front. The loops start at the tip and run past the inner edge.
    rim = [Vector(q) for q in ((.550, -.43, 2.480), (.150, -.82, 2.000), (.420, -.68, 1.790), (.500, -.42, 1.770), (.585, -.39, 2.000))]
    hole = [Vector(q) for q in ((.505, -.515, 2.310), (.290, -.735, 1.970), (.435, -.625, 1.830), (.485, -.505, 1.850), (.530, -.470, 2.010))]
    back = (rim[1] - rim[0]).cross(rim[3] - rim[0]).normalized()
    back = back if back.y > 0 else -back
    floor = [q + back * .025 for q in hole]
    middle, behind = sum(floor, Vector()) / 5, sum(rim, Vector()) / 5 + back * .15
    ear, shell = Piece(), []
    for k in range(5):
        n = (k + 1) % 5
        shell += [[rim[k], rim[n], hole[n], hole[k]], [hole[k], hole[n], floor[n], floor[k]], [floor[k], floor[n], middle], [rim[n], rim[k], behind]]
    ear.solid(shell, COAT)
    # The glowing inside: a violet lining, with a lighter jagged shape on it
    lining, glow = Piece(), blend([(0, BRIGHT), (.55, VIOLET), (1, DEEP)])

    def sheet(corners, lift, color):
        q = [v - back * lift for v in corners]
        if (q[1] - q[0]).cross(q[2] - q[0]).dot(back) > 0:
            q.reverse()
        lining.faces.append(q)
        lining.colors.append([color(v) for v in q])

    for k in range(5):
        sheet([floor[k], floor[(k + 1) % 5], middle], .006, lambda v: glow((v.z - 1.83) / .48))
    tip, inner, low, side, outer = floor
    top, right, bottom = tip.lerp(middle, .62), inner.lerp(middle, .12), low.lerp(side, .4)
    left, notch = outer.lerp(side, .25).lerp(middle, .15), middle.lerp(inner.lerp(low, .5), .30)
    light = blend([(0, PINK), (1, srgb("D07CFF"))])
    for corners in ((top, right, notch), (top, notch, left), (left, notch, bottom)):
        sheet(corners, .016, lambda v: light((v.z - 1.83) / .30))
    for side_name, m in (("L", 1), ("R", -1)):
        p, q = (ear, lining) if m > 0 else (ear.mirrored(), lining.mirrored())
        spot = (m * .37, -.58, 1.90)
        shell_object = p.finish(home, "Shade_Ear_" + side_name, mats["Body"], spot, head)
        q.finish(home, "Shade_EarLining_" + side_name, mats["Glow"], spot, shell_object)


# ------------------------------------------------------------------ stage 3: the spiral tail
# Everything here was measured on the concept picture's side view, in its pixels (four times enlarged): across, down, half width.
# The last number is half the thickness from left to right. A is the root, B the upright middle and C the spiral.
# Neighboring sections share an outline, so there is no gap where they bend.
CORE = {
    "A": [(870, 760, 60, .12), (830, 772, 78, .15), (740, 805, 76, .155), (640, 810, 76, .16), (555, 780, 84, .165), (490, 725, 94, .17)],
    "B": [(530, 765, 70, .13), (490, 725, 94, .17), (447, 640, 104, .175), (448, 560, 106, .175), (480, 480, 108, .175), (490, 410, 106, .17)],
    "C": [(485, 470, 84, .13), (490, 410, 106, .17), (455, 335, 92, .155), (385, 292, 66, .13), (300, 288, 52, .11), (225, 325, 40, .09), (183, 385, 28, .065), (180, 445, 16, .04), (198, 490, 3, .01)],
}
OUTER = {  # the bright band along the outside, which rolls up into the spiral
    "A": [(985, 640, 6, .05), (900, 665, 22, .12), (800, 693, 45, .17), (700, 690, 52, .19), (632, 655, 54, .20), (602, 585, 57, .20)],
    "B": [(632, 655, 40, .15), (602, 585, 57, .20), (625, 500, 44, .19), (648, 430, 48, .19), (655, 350, 58, .20)],
    "C": [(648, 420, 36, .15), (655, 350, 58, .20), (610, 265, 62, .20), (520, 190, 62, .20), (420, 172, 56, .19), (315, 192, 44, .175), (215, 235, 44, .16), (140, 310, 48, .15),
          (116, 390, 50, .14), (140, 475, 46, .125), (200, 520, 36, .10), (262, 510, 26, .075), (291, 478, 13, .045), (272, 455, 2, .01)],
}
INNER = {  # the thin band along the underside and the inside of the curl
    "A": [(800, 862, 10, .04), (700, 895, 22, .12), (590, 912, 28, .16), (480, 900, 38, .17), (400, 858, 36, .16), (345, 790, 27, .145), (312, 700, 20, .13)],
    "B": [(330, 760, 14, .10), (312, 700, 20, .13), (318, 630, 16, .11), (340, 565, 12, .10), (370, 500, 13, .10), (384, 440, 15, .10)],
    "C": [(378, 480, 9, .07), (384, 440, 15, .10), (350, 385, 18, .11), (290, 365, 18, .10), (235, 390, 19, .09), (210, 440, 15, .065), (224, 482, 5, .02)],
}
# Flame tips: section, path from root to tip, half widths, half thickness, how far to the side, and color from root to tip
TONGUES = [
    ("C", [(530, 175), (470, 95), (385, 55), (285, 72)], (40, 44, 24), .11, 0, .50, .85),
    ("C", [(420, 150), (500, 92), (572, 98)], (40, 26), .12, 0, .50, .75),
    ("B", [(640, 450), (712, 372), (728, 300), (676, 232)], (34, 34, 20), .14, 0, .35, .75),
    ("A", [(810, 700), (715, 650), (680, 588), (678, 512)], (18, 30, 17), .14, 0, .25, .70),
    ("C", [(135, 385), (98, 312), (102, 252), (150, 200)], (24, 30, 15), .10, 0, .70, 1),
    ("A", [(470, 880), (335, 848), (268, 795), (260, 722)], (22, 36, 20), .13, 0, .25, .70),
    # Lighter locks lying on both sides of the bands
    ("A", [(790, 700), (690, 690), (622, 640), (606, 560)], (16, 30, 24), .045, .185, .40, .72),
    ("B", [(610, 560), (628, 480), (655, 400), (650, 300)], (16, 28, 26), .045, .185, .48, .80),
    ("C", [(630, 320), (560, 225), (440, 185), (310, 190)], (20, 34, 28), .045, .185, .55, .95),
    ("C", [(260, 210), (160, 285), (122, 380), (150, 478)], (16, 28, 26), .035, .125, .70, 1),
    ("A", [(690, 893), (570, 906), (450, 888), (362, 812)], (10, 18, 16), .035, .135, .35, .70),
]
OUTER_SIDE = 1
RUMP_TUFT = [(1030, 672), (935, 625), (868, 582), (800, 545)]  # the little flame where the back meets the tail


def tail_spot(across, down, aside=0.0):
    """From the picture to the model. The tail also leans a little to one side and back, so it has shape from behind."""
    y, z = 2.05 - across / 588, 2.449 - down / 588
    lean = .075 * math.sin((z - 1.14) * math.pi / .62) * min(max((y - .72) / .35, 0), 1)
    return Vector((aside + lean, y, z))


def stage3(home, mats):
    torso = bpy.data.objects["Shade_Torso"]
    violet = blend([(0, srgb("4A1496")), (.30, VIOLET), (.62, srgb("9038F4")), (.82, srgb("AE58FF")), (1, srgb("DE94FF"))])
    dark = blend([(0, COAT), (.45, srgb("2C1D42")), (1, srgb("44228A"))])
    reach = {"A": (0, .30), "B": (.30, .55), "C": (.55, 1)}  # where each section sits along the tail

    def ribbon(piece, line, section, ramp, band):
        """A tube along the line. band is 0 for the core, 1 or -1 for a band whose ridge points to that side."""
        spots, rings = [tail_spot(a, d) for a, d, _, _ in line], []
        for k, (spot, (_, _, half, deep)) in enumerate(zip(spots, line)):
            along = spots[min(k + 1, len(spots) - 1)] - spots[max(k - 1, 0)]
            up, side, w = Vector((0, -along.z, along.y)).normalized() * (band or 1), Vector((1, 0, 0)), half / 588
            if band:  # a ridge on the outside; the inner edge reaches a little over the core
                outline = [(0, 1), (1, .15), (.86, -1.15), (-.86, -1.15), (-1, .15)]
            else:
                outline = [(0, 1.05), (1, .45), (1, -.45), (0, -1.05), (-1, -.45), (-1, .45)]
            rings.append([spot + side * a * deep * (1.2 if band else 1) + up * b * w for a, b in outline])
        lo, hi = reach[section]

        def shade(q):
            k = min((min((c - q).length for c in ring), n) for n, ring in enumerate(rings))[1]  # which outline this corner belongs to
            return ramp(lo + (hi - lo) * max(k - (section != "A"), 0) / (len(spots) - 1 - (section != "A")))

        piece.loft(rings, shade, .004, .08)

    def tongue(piece, path, widths, deep, aside, cool, hot):
        spots = [tail_spot(a, d, aside * (.95 + .45 * k / (len(path) - 1))) for k, (a, d) in enumerate(path)]
        root, along = spots[0], spots[-1] - spots[0]
        piece.blade(spots, [w / 588 for w in widths], (1 if aside >= 0 else -1, 0, 0), deep, lambda q: violet(cool + (hot - cool) * (q - root).dot(along) / along.length_squared), .06, 1)

    joints = {"A": tail_spot(830, 772), "B": tail_spot(500, 720), "C": tail_spot(490, 410)}
    parent = torso
    for section in "ABC":
        core, flames = Piece(), Piece()
        ribbon(core, CORE[section], section, dark, 0)
        ribbon(flames, OUTER[section], section, violet, OUTER_SIDE)
        ribbon(flames, INNER[section], section, violet, -OUTER_SIDE)
        for where, path, widths, deep, aside, cool, hot in TONGUES:
            if where == section:
                for m in ((1, -1) if aside else (1,)):
                    tongue(flames, path, widths, deep, m * aside, cool, hot)
        parent = core.finish(home, "Shade_Tail_" + section, mats["Body"], joints[section], parent)
        flames.finish(home, "Shade_TailFlames_" + section, mats["Flame"], joints[section], parent)
    tuft = Piece()
    tongue(tuft, RUMP_TUFT, (14, 34, 24), .13, 0, .15, .65)
    tuft.finish(home, "Shade_RumpTuft", mats["Flame"], tail_spot(985, 640), torso)


# ------------------------------------------------------------------ stage 4: collar, pendant and gemstone
def stage4(home, mats):
    gold = blend([(0, srgb("7A380E")), (.35, srgb("BC6A18")), (.65, srgb("E0922A")), (1, srgb("FFCB6A"))])

    def polish(piece, base=.52):
        """Colors each gold facet by the way it faces, light on top and dark below, with some variation like cut metal."""
        for k, f in enumerate(piece.faces):
            n = (f[1] - f[0]).cross(f[2] - f[0]).normalized()
            piece.colors[k] = gold(base + .42 * n.z + .16 * chance(sum(f, Vector()) / len(f), 5))
        return piece

    # Collar: a beveled band that follows the slanted neck, higher at the nape than at the throat
    def loop(y, z, wide, deep, slope, out):
        turn = [math.radians(11.25 + 22.5 * k) for k in range(16)]
        return [Vector(((wide + out) * math.sin(a), y + (deep + out) * math.cos(a), z + slope * math.cos(a))) for a in turn]

    low, high = (-.557, 1.258, .216, .257, .110), (-.574, 1.372, .210, .228, .082)
    near = [low[k] + (high[k] - low[k]) * .20 for k in range(5)], [low[k] + (high[k] - low[k]) * .80 for k in range(5)]
    rings = [loop(*low, .004), loop(*low, .034), loop(*near[0], .050), loop(*near[1], .050), loop(*high, .034), loop(*high, .004)]
    band, faces = Piece(), []
    for a, b in zip(rings, rings[1:] + rings[:1]):
        faces += [[a[k], b[k], b[(k + 1) % 16], a[(k + 1) % 16]] for k in range(16)]
    band.solid(faces, GROOVE)
    collar = polish(band).finish(home, "Shade_Collar", mats["Gold"], (0, -.565, 1.315), bpy.data.objects["Shade_Neck"])

    # Pendant: a shield-shaped gold frame. The loops run from the top left round to the bottom point.
    top = Vector((0, -.862, 1.315))

    def shield(points, ahead):
        return [top + Vector((x, -ahead + .06 * z, z)) for x, z in points]

    outer = [(-.074, 0), (.074, 0), (.124, -.145), (0, -.350), (-.124, -.145)]
    rim = [(-.066, -.014), (.066, -.014), (.110, -.146), (0, -.328), (-.110, -.146)]
    hole = [(-.049, -.042), (.049, -.042), (.085, -.146), (0, -.285), (-.085, -.146)]
    back, front, inside, floor = shield(outer, -.030), shield(rim, .050), shield(hole, .036), shield(hole, .008)
    edge = shield(outer, .022)
    frame, faces = Piece(), [back, list(reversed(floor))]
    for a, b in ((back, edge), (edge, front), (front, inside), (inside, floor)):
        faces += [[a[(k + 1) % 5], b[(k + 1) % 5], b[k], a[k]] for k in range(5)]
    frame.solid(faces, GROOVE)
    joint = tuple(top + Vector((0, 0, -.02)))
    holder = polish(frame, .60).finish(home, "Shade_Pendant", mats["Gold"], joint, collar)

    # Gemstone: a cut violet crystal with a bright face, a separate object so it can glow or pulse
    girdle, table = shield([(x * .985, -.146 + (z + .146) * .985) for x, z in hole], .020), shield([(x * .46, -.142 + (z + .146) * .46) for x, z in hole], .072)
    gem, base = Piece(), shield(hole, .004)
    cut = [srgb(c) for c in ("C070FF", "A040F4", "7A1FD8", "6416C4", "9A3CF2")]
    for k in range(5):
        n = (k + 1) % 5
        gem.faces.append([girdle[k], girdle[n], table[n], table[k]])
        gem.colors.append(cut[k])
        gem.faces.append([base[k], base[n], girdle[n], girdle[k]])
        gem.colors.append(cut[3])
    middle = sum(table, Vector()) / 5 + Vector((0, -.010, .006))
    for k, c in enumerate(("F6C6FF", "E29CFF", "B45CFF", "C070FF", "FFE6FF")):
        gem.faces.append([table[k], table[(k + 1) % 5], middle])
        gem.colors.append(srgb(c))
    for k, f in enumerate(gem.faces):  # every facet faces outward
        center = sum(f, Vector()) / len(f)
        if (f[1] - f[0]).cross(f[2] - f[0]).dot(center - (top + Vector((0, 0, -.146)))) < 0:
            gem.faces[k] = f[::-1]
    gem.finish(home, "Shade_Gem", mats["Gem"], joint, holder)


# ------------------------------------------------------------------ stage 5: markings, tufts and floating crystals
# Marking outlines traced from the concept picture (four times enlarged): across, down
CRESCENT = [(752, 275), (750, 235), (770, 205), (805, 197), (840, 210), (865, 240), (873, 280), (865, 320), (845, 350), (846, 310), (838, 270), (815, 245), (790, 240), (768, 252)]
FORELEG = [(715, 480), (712, 530), (718, 570), (738, 600), (770, 625), (790, 605), (790, 575), (775, 562), (752, 562), (757, 522), (790, 535), (815, 565),
           (822, 605), (812, 640), (805, 660), (822, 720), (790, 690), (750, 665), (715, 645), (692, 600), (686, 550), (695, 515)]
THIGH = [(378, 222), (360, 255), (358, 285), (375, 315), (380, 345), (360, 385), (330, 405), (290, 408), (258, 392), (248, 430), (240, 470), (215, 497), (178, 508),
         (200, 472), (215, 455), (222, 410), (235, 365), (250, 310), (262, 340), (290, 360), (320, 355), (338, 325), (328, 280), (340, 245)]
HINDLEG = [(125, 538), (133, 575), (130, 612), (106, 645), (100, 685), (86, 655), (62, 635), (62, 570), (82, 500), (84, 560), (88, 600), (104, 612), (116, 590)]
CHEST = [(250, 235), (290, 290), (345, 330), (400, 290), (447, 235), (440, 310), (400, 370), (345, 422), (290, 370), (255, 310)]
CHEST_EDGE = [(251, 268), (290, 322), (345, 368), (400, 322), (444, 268), (440, 310), (400, 370), (345, 422), (290, 370), (255, 310)]
BROW = [[(436, 312), (460, 370), (436, 432), (412, 370)], [(320, 380), (362, 405), (382, 440), (383, 475), (350, 450), (330, 415)], [(552, 380), (510, 405), (490, 440), (489, 475), (522, 450), (542, 415)]]
# Crystals: position, half height, tilt
CRYSTALS = [((-.58, .22, 1.96), .150, 10), ((.52, .10, 1.72), .105, -12), ((-.56, 1.62, .92), .135, 14), ((.56, 1.30, 1.30), .125, -8),
            ((.72, -1.10, .62), .115, -12), ((.68, -.80, 1.22), .150, 9), ((-.60, .10, .42), .095, 16), ((.60, .25, .62), .110, -14)]


def stage5(home, mats):
    paint = lambda low, high: (lambda q: blend([(0, VIOLET), (1, BRIGHT)])((q.z - low) / (high - low)))

    def decal(names, outline, axis, lift, color, sign=1):
        """Fits a flat outline onto the surface of the named parts, seen along one axis (0 from the side, 1 from the front)."""
        u, piece = 1 - axis, Piece()  # the horizontal direction in that view
        for name in names:
            o = bpy.data.objects[name]
            joint = Vector(o["joint"])
            o.data.calc_loop_triangles()
            for t in o.data.loop_triangles:
                a, b, c = (o.data.vertices[i].co + joint for i in t.vertices)
                n = (b - a).cross(c - a).normalized()
                if n[axis] * sign < .12:
                    continue
                turn = 1 if (b[u] - a[u]) * (c.z - a.z) - (b.z - a.z) * (c[u] - a[u]) > 0 else -1
                shape = list(outline)
                for p, q in ((a, b), (b, c), (c, a)):  # keep only what lies inside this facet
                    inside = lambda v: turn * ((q[u] - p[u]) * (v[1] - p.z) - (q.z - p.z) * (v[0] - p[u]))
                    kept = []
                    for v, w in zip(shape, shape[1:] + shape[:1]):
                        dv, dw = inside(v), inside(w)
                        if dv >= 0:
                            kept.append(v)
                        if (dv > 0 and dw < 0) or (dv < 0 and dw > 0):
                            f = dv / (dv - dw)
                            kept.append((v[0] + (w[0] - v[0]) * f, v[1] + (w[1] - v[1]) * f))
                    shape = kept
                clean = [v for v, w in zip(shape, shape[-1:] + shape[:-1]) if abs(v[0] - w[0]) + abs(v[1] - w[1]) > 1e-4]
                if len(clean) < 3 or abs(sum(v[0] * w[1] - w[0] * v[1] for v, w in zip(clean, clean[1:] + clean[:1]))) < 2e-5:
                    continue
                spots = []
                for h, z in clean:
                    q = Vector((0, 0, z))
                    q[u] = h
                    q[axis] = a[axis] - ((h - a[u]) * n[u] + (z - a.z) * n.z) / n[axis] + lift * sign
                    spots.append(q)
                area = sum((v.cross(w) for v, w in zip(spots, spots[1:] + spots[:1])), Vector())
                piece.faces.append(spots if area.dot(n) > 0 else spots[::-1])
                piece.colors.append([color(q) for q in piece.faces[-1]])
        return piece

    # Legs. The middle and stretch fit each outline to our leg, which is a little different from the drawn one.
    def side_view(points, middle, onto, stretch):
        return [(onto + (.8636 - a / 588 - middle) * stretch, 1.497 - d / 588) for a, d in points]

    for name, part, leg, joint, shape in (("Crescent", "UpperLeg", "Front", 0, side_view(CRESCENT, -.49, -.55, 1)), ("Foreleg", "LowerLeg", "Front", 1, side_view(FORELEG, -.31, -.462, .82)),
                                          ("Thigh", "UpperLeg", "Hind", 0, side_view(THIGH, .29, .375, .93)), ("Hindleg", "LowerLeg", "Hind", 1, side_view(HINDLEG, 0, 0, 1))):
        low, high = min(z for _, z in shape), max(z for _, z in shape)
        left = decal([f"Shade_{part}_{leg}L"], shape, 0, .010, paint(low, high))
        for side, m in (("L", 1), ("R", -1)):
            x, y, z = JOINTS[leg][joint]
            (left if m > 0 else left.mirrored()).finish(home, f"Shade_Mark_{name}{side}", mats["Glow"], (m * x, y, z), bpy.data.objects[f"Shade_{part}_{leg}{side}"])

    # Chest patch under the pendant, with a brighter lower edge
    front_view = lambda points: [((a - 345) / 588, 1.497 - d / 588) for a, d in points]
    chest = decal(["Shade_Neck"], front_view(CHEST), 1, .008, lambda q: VIOLET, -1)
    chest.add(decal(["Shade_Neck"], front_view(CHEST_EDGE), 1, .014, lambda q: srgb("9C48F8"), -1))
    neck = bpy.data.objects["Shade_Neck"]
    chest.finish(home, "Shade_Mark_Chest", mats["Glow"], neck["joint"], neck)

    # Three marks on the forehead
    head, brow = bpy.data.objects["Shade_Head"], Piece()
    for shape in BROW:
        brow.add(decal(["Shade_Head"], [((a - 436) / 588, 2.537 - d / 588) for a, d in shape], 1, .010, paint(1.72, 2.0), -1))
    brow.finish(home, "Shade_Mark_Brow", mats["Glow"], HEAD, head)

    # The tuft behind the ears, and small flames along the back
    ramp = blend([(0, srgb("4A1496")), (.35, VIOLET), (.75, srgb("9C44F8")), (1, srgb("C878FF"))])

    def tuft(piece, path, widths, facing, thick):
        root, along = Vector(path[0]), Vector(path[-1]) - Vector(path[0])
        piece.blade(path, widths, facing, thick, lambda q: ramp((q - root).dot(along) / along.length_squared), .06, 1)

    crest, wing, spine = Piece(), Piece(), Piece()
    tuft(crest, [(0, -.52, 1.90), (0, -.42, 2.03), (0, -.33, 2.12), (0, -.21, 2.22)], (.12, .15, .10), (0, -.8, 1), .05)
    tuft(crest, [(0, -.44, 1.72), (0, -.32, 1.82), (0, -.25, 1.93), (0, -.19, 2.05)], (.11, .14, .09), (0, .9, -.6), .05)
    tuft(wing, [(.09, -.48, 1.84), (.14, -.37, 1.96), (.17, -.30, 2.05), (.20, -.20, 2.13)], (.06, .09, .06), (.5, -.7, .6), .04)
    crest.add(wing).add(wing.mirrored()).finish(home, "Shade_Crest", mats["Flame"], (0, -.44, 1.88), head)
    tuft(spine, [(0, -.32, 1.325), (0, -.10, 1.345), (0, .06, 1.400), (0, .20, 1.505)], (.020, .055, .042), (1, 0, 0), .10)
    tuft(spine, [(0, -.10, 1.315), (0, .15, 1.325), (0, .36, 1.350), (0, .52, 1.400)], (.020, .040, .034), (1, 0, 0), .11)
    torso = bpy.data.objects["Shade_Torso"]
    spine.finish(home, "Shade_SpineTuft", mats["Flame"], (0, 0, 1.33), torso)

    # Floating crystals: every one is its own object, so they can bob, spin or be left out
    faces = [srgb(c) for c in ("D890FF", "9A40F0", "7A24DC", "B45CFF", "B866FF", "7420D4", "5C12B4", "9238EC")]
    for number, (at, tall, tilt) in enumerate(CRYSTALS, 1):
        at, lean, gem = Vector(at), math.radians(tilt), Piece()

        def place(x, y, z):
            return at + Vector((x, y * math.cos(lean) - z * math.sin(lean), y * math.sin(lean) + z * math.cos(lean)))

        ring = [place(*q) for q in ((-tall * .30, -tall * .12, -tall * .06), (tall * .12, -tall * .48, tall * .10), (tall * .30, tall * .12, tall * .06), (-tall * .12, tall * .48, -tall * .10))]
        for half, tip in enumerate((place(0, 0, tall), place(0, 0, -tall))):
            for k in range(4):
                f = [ring[k], ring[(k + 1) % 4], tip]
                if (f[1] - f[0]).cross(f[2] - f[0]).dot(sum(f, Vector()) / 3 - at) < 0:
                    f.reverse()
                gem.faces.append(f)
                gem.colors.append(faces[half * 4 + k])
        gem.finish(home, f"Shade_Crystal_{number}", mats["Gem"], tuple(at), torso)


# ------------------------------------------------------------------ backdrop, light and pictures
VIEWS = {  # camera position, what it looks at, lens
    "hero": ((-6.6, -6.2, 1.95), (0, .30, 1.20), 70),
    "front": ((0, -9.5, 1.60), (0, 0, 1.22), 86),
    "side": ((-9.5, .38, 1.50), (0, .38, 1.22), 68),
    "back": ((5.4, 7.6, 2.2), (0, .35, 1.20), 70),
    "face": ((-3.9, -4.2, 2.15), (0, -.62, 1.88), 105),
    "face_side": ((-6.5, -.62, 1.85), (0, -.62, 1.88), 125),
    "face_front": ((0, -7.2, 1.95), (0, -.6, 1.88), 125),
    "paws": ((-4.2, -4.9, 1.5), (0, -.1, .30), 88),
    "collar": ((-3.2, -5.2, 1.75), (0, -.68, 1.25), 125),
    "marks": ((-7.5, -3.6, 1.25), (0, .05, .78), 105),
    "tail": ((-8.5, 1.25, 1.62), (0, 1.25, 1.58), 110),
    "tail_back": ((0, 10, 1.7), (0, 1, 1.45), 96),
}


def halo(scene):
    """A soft violet glow around the bright parts. It is added to the pictures only; it is not part of the model."""
    group = bpy.data.node_groups.get("Shade_Halo") or bpy.data.node_groups.new("Shade_Halo", "CompositorNodeTree")
    group.nodes.clear()
    group.interface.clear()
    group.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    picture, glare, out = (group.nodes.new(n) for n in ("CompositorNodeRLayers", "CompositorNodeGlare", "NodeGroupOutput"))
    for name, value in (("Type", "Bloom"), ("Quality", "High"), ("Threshold", .62), ("Smoothness", .4), ("Strength", .55), ("Size", .55), ("Tint", (.62, .34, 1, 1))):
        glare.inputs[name].default_value = value
    group.links.new(picture.outputs["Image"], glare.inputs["Image"])
    group.links.new(glare.outputs["Image"], out.inputs[0])
    scene.compositing_node_group = group


def backdrop(home):
    scene = bpy.context.scene
    floor = bpy.data.meshes.new("Shade_Floor")
    floor.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.get("Shade_Floor") or bpy.data.materials.new("Shade_Floor")
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.clear()
    lit, dark, mix, out = (nodes.new(n) for n in ("ShaderNodeBsdfDiffuse", "ShaderNodeEmission", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    spot, far, fade = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeVectorMath"), nodes.new("ShaderNodeMapRange")
    lit.inputs[0].default_value, dark.inputs[0].default_value = (*srgb("3A3148"), 1), (*DARK, 1)
    far.operation = 'LENGTH'
    fade.inputs["From Min"].default_value, fade.inputs["From Max"].default_value = 1.6, 6.5  # the floor melts into the backdrop
    for a, b in ((spot.outputs["Position"], far.inputs[0]), (far.outputs["Value"], fade.inputs["Value"]), (fade.outputs[0], mix.inputs[0]),
                 (lit.outputs[0], mix.inputs[1]), (dark.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0])):
        links.new(a, b)
    floor.materials.append(m)
    home.objects.link(bpy.data.objects.new("Shade_Floor", floor))
    world = bpy.data.worlds.get("Shade_Backdrop") or bpy.data.worlds.new("Shade_Backdrop")
    scene.world, world.use_nodes = world, True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    nodes.clear()
    seen, light, ray, mix, out = (nodes.new(n) for n in ("ShaderNodeBackground", "ShaderNodeBackground", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeOutputWorld"))
    seen.inputs[0].default_value, light.inputs[0].default_value, light.inputs[1].default_value = (*DARK, 1), (*srgb("7E74A6"), 1), .95
    for a, b in ((ray.outputs["Is Camera Ray"], mix.inputs[0]), (light.outputs[0], mix.inputs[1]), (seen.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0])):
        links.new(a, b)

    def lamp(name, kind, color, power, at, size=.1):
        data = bpy.data.lights.new("Shade_" + name, kind)
        data.color, data.energy = color, power
        if kind == 'SUN':
            data.angle = size
        else:
            data.size = size
        o = bpy.data.objects.new("Shade_" + name, data)
        o.location = at
        o.rotation_euler = (Vector((0, 0, .8)) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
        home.objects.link(o)

    lamp("Key", 'SUN', (.95, .92, 1), 4.6, (-5, -4, 7), .12)
    lamp("Fill", 'SUN', (.80, .82, 1), .8, (6, -5, 3), .6)
    lamp("Rim", 'SUN', (.36, .14, 1), 7.5, (5, 6.5, 2.6), .1)
    lamp("RimLeft", 'SUN', (.36, .14, 1), 7, (-7, 6, 2.2), .1)
    # The magic lights up the body and the floor around it
    for name, power, at in (("TailLeft", 4, (-.75, 1.15, 1.45)), ("TailRight", 4, (.75, 1.15, 1.45)), ("Belly", 7, (0, .05, .35)), ("Behind", 10, (0, 1.7, .55))):
        data = bpy.data.lights.new("Shade_Magic" + name, 'POINT')
        data.color, data.energy, data.shadow_soft_size = (.42, .16, 1), power, .3
        o = bpy.data.objects.new("Shade_Magic" + name, data)
        o.location = at
        home.objects.link(o)
    halo(scene)
    camera = bpy.data.objects.new("Shade_Camera", bpy.data.cameras.new("Shade_Camera"))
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
    root = collection("PetB_ShadowTrickster", bpy.context.scene.collection)
    body, scene = collection("Shade_Body", root), collection("Shade_Scene", root)
    face, tail, jewels = (collection("Shade_" + n, root) for n in ("Face", "Tail", "Jewels"))
    magic = collection("Shade_Magic", root)
    mats = {"Body": material("Shade_Body", .50, shine=.28), "Eyes": material("Shade_Eyes", .30, .62, .30), "Glow": material("Shade_Glow", .6, .55, .05), "Gold": material("Shade_Gold", .30, .12, .7), "Gem": material("Shade_Gem", .15, .60, .6), "Flame": material("Shade_Flame", .7, .34, .05)}
    stage1(body, mats)
    if up_to >= 2:
        stage2(face, mats)
    if up_to >= 3:
        stage3(tail, mats)
    if up_to >= 4:
        stage4(jewels, mats)
    if up_to >= 5:
        stage5(magic, mats)
    camera = backdrop(scene)
    if folder is None and bpy.data.filepath:
        folder = os.path.join(os.path.dirname(bpy.data.filepath), "Pet B Shadow Trickster Previews")
    if folder:
        pictures(camera, up_to, folder)
    counts = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for c in (body, face, tail, jewels, magic) for o in c.objects}
    print(f"Shadow Trickster stage {up_to}: {len(counts)} pieces, {sum(counts.values())} triangles")
    return counts


if __name__ == "__main__":
    main()

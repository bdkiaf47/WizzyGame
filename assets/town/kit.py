# The beach town's pieces: buildings, walls, props and plants, in the same faceted style as the earth dragon.
# One unit is one stud. Every piece stands on z = 0, and buildings have their front at y = 0, facing -y.
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector as V, Matrix

rnd = random.Random(7)
Z = V((0, 0, 1))

# ---------------------------------------------------------------- colors
# Every color is a vertical fade in one shared texture, from the shadow end to the light end.
FADES = {
    "stone": ["#2f3542", "#586273", "#aab4b8"], "sandstone": ["#80664f", "#bd9d78", "#ead2a6"], "cream": ["#ad9072", "#e3caa0", "#fbeecb"],
    "coral": ["#9c4638", "#d97758", "#f6ad86"], "aqua": ["#37707c", "#68aab0", "#a9dcd6"], "butter": ["#ad7a2c", "#e0ae4c", "#f8db8a"],
    "white": ["#a19c94", "#dcd6c8", "#fffaf0"], "roofred": ["#64201d", "#b03f2d", "#e87a4c"], "roofteal": ["#0d444a", "#1d7774", "#59b9a3"],
    "roofslate": ["#282d44", "#444e70", "#7b8bb0"], "wood": ["#3b241c", "#6b4330", "#a0704a"], "plank": ["#76533a", "#ab855a", "#dcbf8e"],
    "drift": ["#554b44", "#877c6e", "#bdb3a0"], "dark": ["#0b0a0e", "#17141a", "#2a252b"], "iron": ["#1c2027", "#363c47", "#5d6673"],
    "glass": ["#1d4f63", "#3f95a4", "#bdeee6"], "glow": ["#ff9a2a", "#ffc94a", "#fff0a8"], "leaf": ["#1f5a2c", "#4f9a35", "#b7d957"],
    "palm": ["#24603a", "#55a545", "#cfe26a"], "grass": ["#3d7030", "#74a845", "#b4d264"], "moss": ["#2a5a1c", "#76a823", "#d9ea55"],
    "trunk": ["#543524", "#8a6244", "#bb9068"], "sand": ["#c79c62", "#ebcb8f", "#fbe9bf"], "wetsand": ["#8e6b48", "#b58d60", "#d3b080"],
    "sea": ["#0b5a78", "#1b95a6", "#6fd9cf"], "foam": ["#bfeee8", "#e4fbf6", "#ffffff"], "slime": ["#31430f", "#6f8f1c", "#b9d53a"],
    "pave": ["#7a7170", "#a89e95", "#d2c7b3"], "road": ["#55555f", "#7d7a7d", "#a9a297"], "flower": ["#b02a5c", "#ef5f8f", "#ffc0cf"],
    "crystal": ["#026b52", "#12cf80", "#b4ffd6"],
}
SIZE, STRIP = 256, 8
COLUMN = {name: (i + .5) * STRIP / SIZE for i, name in enumerate(FADES)}

def make_material(out, name):
    px = np.zeros((SIZE, SIZE, 3)); t = np.linspace(0, 1, SIZE)
    for i, cs in enumerate(FADES.values()):
        rgb = [[int(c[k:k + 2], 16) / 255 for k in (1, 3, 5)] for c in cs]
        px[:, i * STRIP:(i + 1) * STRIP] = np.stack([np.interp(t, [.02, .5, .98], [c[k] for c in rgb]) for k in range(3)], 1)[:, None]
    tex = bpy.data.images.new(name + "_Color", SIZE, SIZE)
    tex.pixels = np.dstack([px, np.ones((SIZE, SIZE))]).astype(np.float32).ravel()
    tex.filepath_raw = os.path.join(out, name + "_Color.png"); tex.file_format = "PNG"; tex.save(); tex.pack()
    mat = bpy.data.materials.new(name); mat.use_nodes = True; mat.use_backface_culling = True
    nt = mat.node_tree; node = nt.nodes.new("ShaderNodeTexImage"); node.image = tex
    nt.links.new(node.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = .75
    return mat, tex

# ---------------------------------------------------------------- building blocks
class Part:
    def __init__(self, name): self.name, self.v, self.f, self.uv = name, [], [], []
    def add(self, bm, color, fade, vary=.05):
        start = len(self.v); bm.verts.index_update()
        self.v += [v.co.copy() for v in bm.verts]
        for f in bm.faces:
            c = color(f.calc_center_median(), f.normal) if callable(color) else color
            d = rnd.uniform(-vary, vary)
            self.f.append([start + v.index for v in f.verts])
            self.uv.append([(COLUMN[c], min(.98, max(.02, fade(v.co) + d))) for v in f.verts])
        bm.free()
    def mesh(self, mat, pivot=(0, 0, 0)):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([tuple(v - V(pivot)) for v in self.v], [], self.f)
        layer = me.uv_layers.new(name="UVMap")
        for p, us in zip(me.polygons, self.uv):
            for li, u in zip(p.loop_indices, us): layer.data[li].uv = u
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        me.materials.append(mat); me.validate(); me.update()
        return me

def hull(points, merge=3):
    bm = bmesh.new()
    for p in points: bm.verts.new(p)
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[g for g in set(r["geom_interior"] + r["geom_unused"]) if isinstance(g, bmesh.types.BMVert)], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(merge), verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def loft(rings, caps=True):
    bm = bmesh.new(); vs = [[bm.verts.new(p) for p in r] for r in rings]; n = len(rings[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n; q = [a[i], a[j], b[j], b[i]]
            for tri in ([q[0], q[1], q[2]], [q[0], q[2], q[3]]) if i % 2 else ([q[0], q[1], q[3]], [q[1], q[2], q[3]]): bm.faces.new(tri)
    if caps: bm.faces.new(vs[0]); bm.faces.new(vs[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def grade(a, b, lo, hi): return lambda p: lo + (hi - lo) * max(0, min(1, (p.z - a) / max(.001, b - a)))

def obox(P, c, ax, ay, az, color, bev=0, lo=.3, hi=.75, vary=.05, top=1):
    """A box from its middle and three half-axes. bev cuts the edges. top narrows the +az end."""
    c, ax, ay, az = V(c), V(ax), V(ay), V(az); L = [a.length for a in (ax, ay, az)]; pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                k = top if sz > 0 else 1
                for m in ((1, 1, 1),) if not bev else ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
                    s = [1 if m[i] or not bev else max(0, 1 - bev / L[i]) for i in range(3)]
                    pts.append(c + ax * sx * s[0] * k + ay * sy * s[1] * k + az * sz * s[2])
    zs = [p.z for p in pts]
    P.add(hull(pts, .5), color, grade(min(zs), max(zs), lo, hi) if max(zs) - min(zs) > .01 else (lambda p: hi), vary)

def box(P, c, size, color, bev=0, yaw=0, top=1, lo=.3, hi=.75, vary=.05):
    a = math.radians(yaw); x, y = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
    obox(P, c, x * size[0] / 2, y * size[1] / 2, Z * size[2] / 2, color, bev, lo, hi, vary, top)

def beam(P, a, b, w, t, color, bev=0, up=(0, 0, 1), **k):
    a, b = V(a), V(b); d = (b - a) / 2; n = V(up) - d.normalized() * V(up).dot(d.normalized())
    n = n.normalized() if n.length > .01 else V((0, 1, 0)); s = d.normalized().cross(n)
    obox(P, (a + b) / 2, s * w / 2, d, n * t / 2, color, bev, **k)

def ring(c, r, n, z=None, ry=None, spin=0, wob=0):
    return [V((c[0] + math.cos(2 * math.pi * (i + spin) / n) * r * (1 + rnd.uniform(-wob, wob)), c[1] + math.sin(2 * math.pi * (i + spin) / n) * (ry or r) * (1 + rnd.uniform(-wob, wob)), c[2] if z is None else z)) for i in range(n)]

def tube(P, stations, n, color, lo=.2, hi=.8, vary=.06, wob=0, spin=.5):
    """Round shape from (z, radius) pairs around the z axis, or (center, radius) pairs."""
    st = [((0, 0, s[0]) if not hasattr(s[0], "__len__") else s[0], s[1]) for s in stations]
    zs = [c[2] for c, _ in st]
    P.add(loft([ring(c, r, n, spin=spin, wob=wob) for c, r in st]), color, grade(min(zs), max(zs), lo, hi), vary)

def shard(P, base, direction, normal, length, width, thick, color="moss", bend=0, lo=.05, hi=.95):
    base, d, n = V(base), V(direction).normalized(), V(normal); n = (n - d * n.dot(d)).normalized(); s = d.cross(n)
    m = base + d * length * .42 + n * bend * length * .5; lo += rnd.uniform(0, .2)
    P.add(hull([base + s * width * .3, base - s * width * .3, m + s * width * .5, m - s * width * .5, m + n * thick, m - n * thick * .6, base + d * length], 1), color,
          lambda p: lo + (hi - lo) * max(0, min(1, (p - base).dot(d) / length)), .04)

def drape(P, a, b, normal, length, width=1.3, color="moss", every=1.0):
    """A row of hanging leaves from a to b."""
    a, b = V(a), V(b); n = max(2, int((b - a).length / (width * every)))
    for i in range(n):
        k = (i + .5) / n
        shard(P, a.lerp(b, k) + V(normal) * .08 * (i % 2), V((rnd.uniform(-.2, .2), rnd.uniform(-.2, .2), -1)), normal, length * rnd.uniform(.6, 1.15) * (1 - .4 * abs(2 * k - 1)), width, .16, color, .1)

def crystal(P, base, direction, length, radius, sides=5, spin=0):
    base, d = V(base), V(direction).normalized(); n = V((.3, .2, 1)) if abs(d.z) < .9 else V((0, 1, 0)); n = (n - d * n.dot(d)).normalized(); s = d.cross(n); pts = []
    for h, r in ((0, .78), (.6, 1)):
        for i in range(sides):
            a = 2 * math.pi * i / sides + spin
            pts.append(base + d * length * (h + (.05 * math.cos(i * 1.9) if h else 0)) + (n * math.cos(a) + s * math.sin(a)) * radius * r * (1 + .1 * math.sin(i * 2.4 + spin * 5)))
    P.add(hull(pts + [base + d * length + n * radius * .15], 3), "crystal", lambda p: .05 + .95 * max(0, min(1, (p - base).dot(d) / length)), .12)

def cluster(P, base, direction, scale, count=4, spread=.55):
    base, d = V(base), V(direction).normalized(); n = V((0, 1, .2)); n = (n - d * n.dot(d)).normalized(); s = d.cross(n)
    crystal(P, base, d, scale, .2 * scale, 5, rnd.random() * 6)
    for i in range(count):
        a = 2 * math.pi * i / count + rnd.uniform(-.3, .3); o = n * math.cos(a) + s * math.sin(a)
        crystal(P, base + o * .17 * scale, d + o * spread * rnd.uniform(.8, 1.2), scale * rnd.uniform(.45, .72), .125 * scale, 5, a)

def blob(P, c, r, color, n=22, wob=.12, lo=.1, hi=.9, merge=9, flat=None):
    c = V(c); r = r if hasattr(r, "__len__") else (r, r, r); pts = []
    for i in range(n):
        z = 1 - 2 * (i + .5) / n; a = i * 2.39996; q = math.sqrt(1 - z * z); k = 1 + rnd.uniform(-wob, wob)
        p = c + V((math.cos(a) * q * r[0], math.sin(a) * q * r[1], z * r[2])) * k
        if flat is not None: p.z = max(flat, p.z)
        pts.append(p)
    zs = [p.z for p in pts]; P.add(hull(pts, merge), color, grade(min(zs), max(zs), lo, hi), .08)

# ---------------------------------------------------------------- parts of buildings
def walls(P, x0, x1, y0, y1, z0, z1, color, flare=.0, lo=.12, hi=.8):
    """Plaster walls cut into large facets, slightly uneven, as if shaped by hand."""
    rings = []; nx, ny = max(2, round((x1 - x0) / 8)), max(2, round((y1 - y0) / 8)); base = []
    for i in range(nx): base.append((x0 + (x1 - x0) * i / nx, y0))
    for i in range(ny): base.append((x1, y0 + (y1 - y0) * i / ny))
    for i in range(nx): base.append((x1 - (x1 - x0) * i / nx, y1))
    for i in range(ny): base.append((x0, y1 - (y1 - y0) * i / ny))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; steps = max(2, round((z1 - z0) / 7))
    for k in range(steps + 1):
        t = k / steps; g = 1 + flare * t
        rings.append([V((cx + (x - cx) * g + rnd.uniform(-.1, .1), cy + (y - cy) * g + rnd.uniform(-.1, .1), z0 + (z1 - z0) * t)) for x, y in base])
    P.add(loft(rings), color, grade(z0, z1, lo, hi), .06)

def gable(P, cx, cy, z, length, span, height, color, along="x", over=1.8, fill="cream", row=3.4, sag=.7):
    """A steep roof with rows of thick, uneven shingles. `along` is the direction of the ridge."""
    u, w = (V((1, 0, 0)), V((0, 1, 0))) if along == "x" else (V((0, 1, 0)), V((-1, 0, 0)))
    c = V((cx, cy, z)); L, S = length / 2, span / 2
    P.add(hull([c + u * a * L * .985 + w * b * S * .985 for a in (-1, 1) for b in (-1, 1)] + [c + u * a * L * .985 + Z * (height - .5) for a in (-1, 1)], .5), fill, grade(z, z + height, .45, .85), .05)
    slope = V((0, 0, -height)) + w * S; full = slope.length + over; sl = slope.normalized(); rows = max(3, round(full / row)); cols = max(3, round((length + 2 * over) / 3.8))
    for side in (1, -1):
        d = V((sl.x * side, sl.y * side, sl.z)); n = u.cross(d); n = n if n.z > 0 else -n
        for r in range(rows):
            off = .5 * (r % 2); cn = cols + (r % 2)
            for k in range(cn):
                a0 = max(0, (k - off) / cols); a1 = min(1, (k + 1 - off) / cols)
                mid = (a0 + a1) / 2; hw = (a1 - a0) * (L + over) * .97
                top = c + Z * (height + .2 - sag * (1 - (2 * mid - 1) ** 2)) + u * (2 * mid - 1) * (L + over)
                a = full * r / rows; b = full * (r + 1.22) / rows + rnd.uniform(-.25, .25)
                b = min(b, full + .5)
                m = top + d * (a + b) / 2 + n * (.28 + .10 * rnd.random())
                tone = rnd.uniform(.2, .55)
                obox(P, m, u * hw * 1.0, (d + n * .10).normalized() * (b - a) / 2, n * .28, color, 0, tone, tone + .35, .06)
    for k in range(cols):  # ridge caps
        a = (2 * (k + .5) / cols - 1); zz = height + .75 - sag * (1 - a * a)
        obox(P, c + u * a * (L + over) + Z * zz, u * (L + over) / cols * 1.04, w * .85, Z * .42, color, .25, .5, .95)
    for a in (-1, 1):  # boards along the gable ends
        for b in (-1, 1):
            beam(P, c + u * a * (L + over * .75) + Z * (height - .2), c + u * a * (L + over * .75) + w * b * (S + over * .55) + Z * (-height * over * .55 / S - .2), .5, 1.3, "wood", up=u.cross(w * b * S - Z * height))

def cone(P, c, r, h, color, n=8, flare=1.18, tiers=4):
    for i in range(tiers):
        t0, t1 = i / tiers, (i + 1) / tiers; R = lambda t: r * (1 - t) ** 1.0 * (1 + (flare - 1) * (1 - t))
        rings = [ring(c, R(t0) * 1.06, n, c[2] + h * t0, spin=.5), ring(c, R(t0) * 1.02, n, c[2] + h * t0 + .7, spin=.5), ring(c, max(.15, R(t1) * .98), n, c[2] + h * t1 + .1, spin=.5)]
        P.add(loft(rings), color, grade(c[2] + h * t0, c[2] + h * t1, .2, .8), .1)

def window(P, pos, n, w=4.2, h=5.4, shutters="roofteal", flowers=False, lit=False, trim="wood"):
    p, n = V(pos), V(n).normalized(); s = Z.cross(n)
    obox(P, p + n * .06, s * w / 2, n * .22, Z * h / 2, "glow" if lit else "glass", 0, .15, .95, .02)
    for a in (-1, 1): obox(P, p + s * a * w / 2 + n * .3, s * .34, n * .42, Z * (h / 2 + .3), trim, 0)
    obox(P, p + Z * (h / 2 + .25) + n * .35, s * (w / 2 + .75), n * .55, Z * .42, trim)
    obox(P, p - Z * (h / 2 + .2) + n * .55, s * (w / 2 + .7), n * .85, Z * .32, "stone")
    obox(P, p + n * .3, s * .15, n * .2, Z * h / 2, trim); obox(P, p + n * .3 + Z * h * .08, s * w / 2, n * .2, Z * .15, trim)
    if shutters:
        for a in (-1, 1):
            q = s * a * .94 + n * .34; m = p + s * a * (w / 2 + .45) + n * .45 + q.normalized() * w * .24
            obox(P, m, q.normalized() * w * .25, q.normalized().cross(Z) * .16, Z * h * .5, shutters, 0, .3, .8, .08)
            for b in (-.28, .28): obox(P, m + Z * h * b + n * .12, q.normalized() * w * .24, q.normalized().cross(Z) * .2, Z * .2, "wood")
    if flowers:
        q = p - Z * (h / 2 + .9) + n * 1.1
        obox(P, q, s * w * .52, n * .65, Z * .6, "wood", .12)
        for i in range(5):
            b = q + s * w * .46 * (i / 2 - 1) + Z * .7 + n * rnd.uniform(-.2, .3)
            blob(P, b, (.62, .62, .5), "leaf" if i % 2 else "flower", 9, .2, .3, 1)
        drape(P, q + n * .66 - s * w * .4 + Z * .4, q + n * .66 + s * w * .4 + Z * .4, n, 1.6, .7, "leaf")

def door(P, pos, n, w=5, h=8.4, color="roofteal", big=False):
    p, n = V(pos), V(n).normalized(); s = Z.cross(n)
    for i in range(4): obox(P, p + s * w * ((i + .5) / 4 - .5) + Z * h / 2 + n * .1, s * w / 8.3, n * .3, Z * h / 2, color, 0, .2, .75, .12)
    for b in (.22, .78): obox(P, p + Z * h * b + n * .45, s * w / 2, n * .12, Z * .3, "iron")
    blob(P, p + s * w * .34 + Z * h * .46 + n * .6, .3, "glow", 8, 0)
    for a in (-1, 1):
        for k in range(3): obox(P, p + s * a * (w / 2 + .6 + .12 * (k % 2)) + Z * h * (k + .5) / 3 + n * .25, s * (.72 + .12 * (k % 2)), n * .65, Z * h / 6.2, "stone", .2, .25, .75, .1)
    for k in range(5):
        a = (k - 2) / 2; obox(P, p + s * a * (w / 2 + .5) + Z * (h + .8 + .55 * (1 - a * a)) + n * .32, (s - Z * a * .35).normalized() * (w / 2 + 1) * .235, n * (.7 if k != 2 else .95), (Z + s * a * .35).normalized() * (.95 if k != 2 else 1.25), "stone", .18, .3, .8, .1)
    for k in range(2): obox(P, p + n * (1.5 - .8 * k) + Z * (.25 + .5 * k - .1), s * (w / 2 + 1.7 - .5 * k), n * 1.4, Z * .35, "stone", .15, .4, .8, .08)

def lantern(P, p, size=1.0, color="glow"):
    p = V(p); tube(P, [((p.x, p.y, p.z - .9 * size), .42 * size), ((p.x, p.y, p.z + .5 * size), .68 * size)], 6, color, .3, 1, .03)
    tube(P, [((p.x, p.y, p.z + .5 * size), .95 * size), ((p.x, p.y, p.z + 1.25 * size), .12 * size)], 6, "iron"); tube(P, [((p.x, p.y, p.z - 1.2 * size), .3 * size), ((p.x, p.y, p.z - .85 * size), .58 * size)], 6, "iron")

def walllamp(P, pos, n):
    p, n = V(pos), V(n).normalized(); beam(P, p, p + n * 1.7 + Z * .5, .3, .3, "iron"); beam(P, p - Z * 1.2, p + n * 1.2 + Z * .3, .22, .22, "iron"); lantern(P, p + n * 1.7 - Z * .9, .8)

def skirt(P, x0, x1, y0, y1, h=2.4, gap=None):
    """Uneven stones around the foot of a wall. gap leaves room for a door."""
    for a, b, n in (((x0, y0), (x1, y0), (0, -1)), ((x1, y0), (x1, y1), (1, 0)), ((x1, y1), (x0, y1), (0, 1)), ((x0, y1), (x0, y0), (-1, 0))):
        a, b = V((*a, 0)), V((*b, 0)); k = max(2, round((b - a).length / 3.6)); d = (b - a) / k
        for i in range(k):
            m = a + d * (i + .5)
            if n == (0, -1) and gap and abs(m.x - gap[0]) < gap[1]: continue
            hh = h * rnd.uniform(.75, 1.15); obox(P, m + V((*n, 0)) * .1 + Z * (hh / 2 - .5), d * .49, V((*n, 0)) * .6, Z * (hh / 2 + .5), "stone", 0, .2, .7, .1, .9)

def chimney(P, x, y, z, h):
    for k in range(3): box(P, (x, y, z + h * (k + .5) / 3), (2.9 - .2 * (k % 2), 2.9 - .2 * (k % 2), h / 3 + .05), "stone", .25, vary=.1)
    box(P, (x, y, z + h + .3), (3.7, 3.7, .8), "stone", .25, hi=.9); box(P, (x, y, z + h + 1), (1.6, 1.6, 1.2), "roofred", .1)

def timber(P, x0, x1, y0, z0, z1, brace=True):
    y = y0 - .12
    for x in (x0, x1): box(P, (x, y0 + .3, (z0 + z1) / 2), (1.1, 1.1, z1 - z0), "wood")
    for z in (z0, z1): beam(P, (x0 - .5, y, z), (x1 + .5, y, z), .8, 1.0, "wood")
    if brace:
        for a, b in ((x0, 1), (x1, -1)): beam(P, (a + b * .4, y, z1 - 4.6), (a + b * 3.4, y, z1 - .4), .5, .6, "wood")

def awning(P, x0, x1, y, z, depth=5, colors=("coral", "white"), drop=2.2):
    n = max(4, round((x1 - x0) / 2.6)); w = (x1 - x0) / n
    for i in range(n):
        x = x0 + w * (i + .5); c = colors[i % 2]
        beam(P, (x, y, z), (x, y - depth, z - drop), w * .995, .3, c, lo=.45, hi=.85, vary=.02)
        shard(P, (x, y - depth + .02, z - drop + .1), (0, -.1, -1), (0, -1, 0), 1.7, w * 1.35, .14, c, lo=.4, hi=.6)
    for x in (x0 + .4, x1 - .4): beam(P, (x, y - .2, z - drop - 2.4), (x, y - depth + .5, z - drop - .2), .3, .3, "wood")

def hangsign(P, x, y, z, kind):
    beam(P, (x, y, z), (x, y - 4.2, z), .35, .35, "iron"); box(P, (x, y - 2.6, z - 2), (.4, 3, 2.6), "plank", .15)
    for dy in (-1.5, -3.7): beam(P, (x, y + dy, z), (x, y + dy, z - .8), .14, .14, "iron")
    for a in (-1, 1):
        q = V((x + a * .26, y - 2.6, z - 2))
        if kind == "fish": blob(P, q, (.16, .85, .45), "aqua", 14, 0); shard(P, q + V((0, .6, 0)), (0, 1, 0), (a, 0, 0), .7, 1.1, .1, "aqua")
        elif kind == "gem": crystal(P, q - Z * .8, (0, 0, 1), 1.7, .5)
        else: blob(P, q, (.2, .6, .7), "glow", 12, 0)

# ---------------------------------------------------------------- buildings
def house(name, w, d, floors, wall, roof, shutter, ridge="x", rh=11, lit=(), jetty=1.0, doorx=0, flowers=True, chim=True, mossy=0, extra=None):
    P = Part(name); F = 11; hw = w / 2; top = F * floors
    walls(P, -hw, hw, 0, d, -1.5, F, wall if floors == 1 else "sandstone", 0); skirt(P, -hw, hw, 0, d, gap=(doorx, 4.2))
    if floors > 1: walls(P, -hw - .4, hw + .4, -jetty, d + .3, F - .2, top, wall)
    for f in range(1 if floors > 1 else 0, floors): timber(P, -hw - .2, hw + .2, -jetty if f else 0, F * f + .1, F * (f + 1) - .4)
    if floors > 1:
        for i in range(max(3, round(w / 5))): x = -hw + 1 + (w - 2) * i / (max(3, round(w / 5)) - 1); box(P, (x, -jetty + .5, F - .9), (.9, 2.4, .9), "wood")
    door(P, (doorx, -.1, .3), (0, -1, 0), color=shutter); walllamp(P, (doorx + 4.7, -.3, 8.2), (0, -1, 0))
    count = max(2, round(w / 9.5)); xs = [-hw + w * (i + .5) / count for i in range(count)]
    for x in xs:
        if abs(x - doorx) > 5.6: window(P, (x, 0, 5.6), (0, -1, 0), 4.4, 4.8, None, False, "g" in lit)
    for f in range(1, floors):
        for i, x in enumerate(xs): window(P, (x, -jetty, F * f + 5.6), (0, -1, 0), 3.8, 5, shutter, flowers and (i + f) % 2 == 0, (i + f) % 3 == 0)
    for side in (-1, 1):
        for f in range(floors): window(P, (side * (hw + (.4 if f else 0)), d * .5, F * f + 5.8), (side, 0, 0), 3.6, 4.6, None)
    y0 = -jetty if floors > 1 else 0
    if ridge == "x": gable(P, 0, (y0 + d) / 2, top, w + .8, d - y0 + .6, rh, roof, "x", fill=wall)
    else:
        gable(P, 0, (y0 + d) / 2, top, d - y0 + .6, w + .8, rh, roof, "y", fill=wall); window(P, (0, y0 - .2, top + rh * .33), (0, -1, 0), 3, 3.6, None, False, True)
    if chim: chimney(P, hw * .5, d * .68, top + (rh * .35 if ridge == "x" else rh * .3), rh * .85)
    for i in range(mossy):
        x = rnd.uniform(-hw, hw - 4); drape(P, (x, y0 - 1.9, top - .5 if ridge == "x" else F), (x + 5, y0 - 1.9, top - .5 if ridge == "x" else F), (0, -1, 0), 3.2)
    if extra: extra(P)
    return P

def buildings():
    out = []
    out += [house("House_Coral", 24, 20, 2, "coral", "roofteal", "roofteal", doorx=-5.5),
            house("House_Cream", 20, 20, 2, "cream", "roofred", "aqua", "y", 13, doorx=4),
            house("House_Aqua", 24, 20, 2, "aqua", "roofslate", "coral", doorx=5.5, mossy=2),
            house("House_Tall", 19, 20, 3, "butter", "roofteal", "roofred", "y", 14, doorx=-3.5),
            house("House_Tall_White", 19, 20, 3, "white", "roofred", "roofteal", "y", 14, doorx=3.5, mossy=1),
            house("Cottage", 22, 18, 1, "white", "roofslate", "roofred", rh=12, doorx=0, mossy=2, lit="g")]
    def fish(P):
        awning(P, -12.5, 1.5, -.9, 10.4); hangsign(P, 11.5, -1.2, 16, "fish")
        box(P, (-5.5, -3.4, 1.9), (12, 3, 3.8), "plank", .2, vary=.08); box(P, (-5.5, -3.4, 3.95), (12.8, 3.8, .5), "wood", .12)
        for i in range(6): blob(P, (-10.5 + i * 2, -3.4, 4.55), (.8, 1.1, .35), ("aqua", "coral", "white")[i % 3], 12, .05)
    def gems(P):
        awning(P, -1.5, 12.5, -.9, 10.4, colors=("roofteal", "white")); hangsign(P, -11.5, -1.2, 16, "gem")
        box(P, (5.5, -3.2, 1.8), (12, 2.8, 3.6), "stone", .3, vary=.08)
        for i in range(4): cluster(P, (1.3 + i * 2.8, -3.2, 3.5), (rnd.uniform(-.2, .2), 0, 1), 1.9, 3)
    out += [house("Shop_Fish", 27, 20, 2, "white", "roofslate", "aqua", doorx=6.8, extra=fish), house("Shop_Crystal", 27, 20, 2, "aqua", "roofred", "roofslate", doorx=-6.8, extra=gems)]
    def inn(P):
        gable(P, 8, 4, 33, 12, 14, 10, "roofred", "y", fill="cream"); window(P, (8, -2.2, 36.6), (0, -1, 0), 4, 4.4, None, False, True)
        for x in (-15, -4.5): box(P, (x, -7, 5.4), (1.3, 1.3, 10.8), "wood", .2)
        box(P, (-9.7, -4.2, 11), (13, 7.6, .8), "plank", .15)
        for x in range(6): box(P, (-15.6 + x * 2.35, -7.6, 12.7), (.5, .5, 3), "wood")
        beam(P, (-16, -7.6, 14.3), (-3.4, -7.6, 14.3), .8, .6, "wood", .1); drape(P, (-15.6, -8, 11.2), (-4, -8, 11.2), (0, -1, 0), 2.6, color="leaf")
        hangsign(P, 17.6, -1.2, 18, "sun")
    out.append(house("Inn", 37, 24, 3, "cream", "roofred", "roofteal", rh=13, doorx=-9.7, extra=inn))
    # the hall: a wide stone front with a clock tower
    P = Part("Hall")
    walls(P, -19, 19, 0, 24, -1.5, 20, "sandstone"); skirt(P, -19, 19, 0, 24, 3.4, (0, 6)); gable(P, 0, 12, 20, 38, 24, 12, "roofteal", "x", fill="sandstone")
    walls(P, -7.5, 7.5, -4, 11, -1.5, 42, "cream", -.06); skirt(P, -7.5, 7.5, -4, 11, 3.4, (0, 6))
    for s in (-1, 1):
        for k in range(9): box(P, (s * (7.4 - .035 * k * 4), -3.8, 2.6 + k * 4.6), (2.2 - .4 * (k % 2), 1.6, 4.2), "stone", .3, vary=.1)
        for x in (11, 16): window(P, (s * x, 0, 8.5), (0, -1, 0), 3.6, 8, "roofred"); window(P, (s * x, 0, 16), (0, -1, 0), 3.2, 3.6, None, False, True)
    door(P, (0, -4.1, .3), (0, -1, 0), 7, 10.5, "roofred"); window(P, (0, -3.8, 20), (0, -1, 0), 4.6, 6.5, "roofteal", True)
    for z in (15.4, 26.5): beam(P, (-8.2, -4.1, z), (8.2, -4.1, z), 1, 1.1, "stone", .2)
    for ang in (0, 90, 180, 270):
        a = math.radians(ang); n = V((math.sin(a), -math.cos(a), 0)); c = V((0, 3.5, 33.5)) + n * 7.3; s = Z.cross(n)
        for r, t, col in ((4.6, .3, "stone"), (3.8, .5, "white")):
            P.add(hull([c + (s * math.cos(q) + Z * math.sin(q)) * r + n * o for q in [math.pi * 2 * i / 12 for i in range(12)] for o in (-.4, t)], .5), col, grade(28, 39, .4, .85), .02)
        for L, q in ((2.9, .5), (2, 2.4)): beam(P, c + n * .62, c + n * .62 + (s * math.cos(q) + Z * math.sin(q)) * L, .4, .15, "dark", up=n)
        for q in range(12): obox(P, c + n * .55 + (s * math.cos(q * math.pi / 6) + Z * math.sin(q * math.pi / 6)) * 3.3, s * .18, n * .1, Z * .18, "roofred")
    box(P, (0, 3.5, 42.2), (17, 17, 1.6), "stone", .4)
    for x in (-5.6, 5.6):
        for y in (-2.1, 9.1): box(P, (x, y, 46.5), (1.7, 1.7, 7.5), "cream", .2)
    tube(P, [((0, 3.5, 45), 2.6), ((0, 3.5, 46), 2.2), ((0, 3.5, 49), 1.2)], 8, "glow"); box(P, (0, 3.5, 50.6), (15.5, 15.5, 1.2), "wood", .3); cone(P, (0, 3.5, 51), 10, 17, "roofteal", 8); cluster(P, (0, 3.5, 66.5), (0, 0, 1), 5.5, 4, .4)
    out.append(P)
    # the lighthouse: its lamp is a giant crystal
    P = Part("Lighthouse"); R = lambda z: 11.5 - 5 * (z / 62) ** .8; zs = [0, 10, 20, 30, 40, 50, 62]
    for i, (a, b) in enumerate(zip(zs, zs[1:])): tube(P, [(a, R(a)), ((a + b) / 2, R((a + b) / 2)), (b, R(b))], 12, "white" if i % 2 == 0 else "roofred", .3, .8, .07)
    for i in range(14):
        a = 2 * math.pi * i / 14; obox(P, (math.cos(a) * 11.6, math.sin(a) * 11.6, 1.2), V((-math.sin(a), math.cos(a), 0)) * 2.5, V((math.cos(a), math.sin(a), 0)) * 1.2, Z * rnd.uniform(1.8, 2.8), "stone", .4, .2, .75, .1)
    door(P, (0, -11.1, .3), (0, -1, 0), 5.4, 8.6, "roofteal")
    for z, a in ((18, 200), (33, 300), (46, 250), (46, 70), (26, 60)):
        q = math.radians(a); n = V((math.cos(q), math.sin(q), .07)); window(P, n * (R(z) - .1) + Z * z, (n.x, n.y, 0), 2.6, 4, None, False, True)
    tube(P, [(61.5, 7), (63, 10.2), (64.4, 10.2)], 12, "stone")
    for i in range(12):
        a, b = 2 * math.pi * (i + .5) / 12, 2 * math.pi * (i + 1.5) / 12; p, q = V((math.cos(a) * 9.6, math.sin(a) * 9.6, 0)), V((math.cos(b) * 9.6, math.sin(b) * 9.6, 0))
        box(P, p + Z * 66, (.6, .6, 3.4), "iron"); beam(P, p + Z * 67.6, q + Z * 67.6, .5, .5, "iron")
    tube(P, [(64.3, 5), (66, 4.6)], 10, "white"); lamp = Part("Lighthouse_Lamp"); cluster(lamp, (0, 0, 65.5), (0, 0, 1), 11.5, 5, .35)  # it turns, so it is its own piece
    for i in range(6): a = math.pi * i / 3; box(P, (math.cos(a) * 6, math.sin(a) * 6, 70.5), (.8, .8, 12.4), "iron", yaw=math.degrees(a))
    cone(P, (0, 0, 76.5), 8.6, 9, "roofred", 12); tube(P, [(85, .5), (86, 1), (87, .2)], 6, "glow")
    out += [P, lamp]
    return out

# ---------------------------------------------------------------- walls, gates, stairs, pier and the sewer
WALL_H = 14  # the town stands this far above the beach
def stones(P, x0, x1, y, z0, z1, rows, depth=2, skip=None, color="stone"):
    for r in range(rows):
        h = (z1 - z0) / rows; n = max(1, round((x1 - x0) / 5)); off = .5 if r % 2 else 0
        for i in range(n + (1 if off else 0)):
            a = x0 + (x1 - x0) * max(0, i - off) / n; b = x0 + (x1 - x0) * min(n, i + 1 - off) / n; z = z0 + h * (r + .5)
            if skip and skip((a + b) / 2, z, (b - a) / 2): continue
            t = rnd.uniform(-.05, .2); box(P, ((a + b) / 2, y - rnd.uniform(0, .35), z), (b - a - .12, depth, h - .12), color, .28, lo=.15 + t, hi=.5 + t, vary=.06)

def tunnel(P, W, H, D, B, face, top, stone="stone", ribs=(9, 17, 25, 33)):
    """An arched passage that gets darker toward a black end, so players never see what is behind it.
    W: half width. H: height of the straight sides. D: depth. B: floor. face, top: half width and top of the wall around the opening."""
    arch = lambda r, k, y=0, n=10: V((-math.cos(math.pi * k / n) * r, y, B + H + math.sin(math.pi * k / n) * r * .8))
    section = lambda y: [V((-W, y, B))] + [arch(W, k, y) for k in range(11)] + [V((W, y, B))]
    ys = [0] + [y for y in ribs if y < D] + [D]; bm = bmesh.new(); vs = [[bm.verts.new(p) for p in section(y)] for y in ys]
    for a, b in zip(vs, vs[1:]):
        for i in range(12): bm.faces.new([a[i], b[i], b[i + 1], a[i + 1]])
    bm.normal_update()
    if sum((V((0, f.calc_center_median().y, B + 6)) - f.calc_center_median()).dot(f.normal) for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    P.add(bm, stone, lambda p: max(.02, .62 - p.y / D * .62), .05)
    c = V((0, 0, B + H)); bm = bmesh.new(); outer = []  # the wall face around the arch
    for k in range(11):
        d = arch(W, k) - c; t = min(face / abs(d.x) if abs(d.x) > .01 else 99, (top - B - H) / d.z if d.z > .01 else 99); outer.append(c + d * t)
    inner = section(0); outer = [V((-face, 0, B)), *outer, V((face, 0, B))]
    for i in range(12):
        pts = [inner[i], inner[i + 1], outer[i + 1]]
        if abs(abs(outer[i].x) - abs(outer[i + 1].x)) > .01 and abs(outer[i].z - outer[i + 1].z) > .01: pts.append(V((math.copysign(face, outer[i].x + outer[i + 1].x), 0, top)))
        bm.faces.new([bm.verts.new(p) for p in pts + [outer[i]]])
    bm.normal_update()
    for f in bm.faces:
        if f.normal.y > 0: f.normal_flip()
    P.add(bm, "stone", lambda p: .3)
    for y in ys[1:-1]:
        lo, hi = max(.02, .5 - y / D * .6), max(.05, .6 - y / D * .6)
        for k in range(10): beam(P, arch(W - .1, k, y), arch(W - .1, k + 1, y), 1.6, .9, "sandstone", up=(0, 1, 0), lo=lo, hi=hi)
        for s in (-1, 1): box(P, (s * (W - .4), y, B + H / 2), (1, 1.6, H), "sandstone", lo=lo, hi=hi)
    P.add(hull([p + V((0, o, 0)) for p in section(D) for o in (-.1, .4)], .5), "dark", lambda p: .1, 0)
    for s in (-1, 1):
        for k in range(3): box(P, (s * (W + 1.4), -.5, B + (k + .5) * H / 3), (3.2 - .5 * (k % 2), 4.2, H / 3 - .1), "sandstone", .35, vary=.08)
    for k in range(9):
        a = math.pi * (k + .5) / 9; d = V((-math.cos(a), 0, math.sin(a) * .8)).normalized(); q = V((-math.cos(a) * (W + 1.3), -.6, B + H + math.sin(a) * (W + 1.3) * .8)); t = V((0, 1, 0)).cross(d)
        obox(P, q, t * W * .2, V((0, 2.3 if k != 4 else 2.8, 0)), d * (1.55 if k != 4 else 2.1), "sandstone", .3, .3, .8, .1)

def gateway(name, cloth, mossy):
    """The way into a street. The passage is a level transfer: it ends in the dark. Front at y = 0."""
    P = Part(name); tunnel(P, 8, 9, 30, 0, 11, 21, ribs=(8, 16, 24))
    for i in range(6): box(P, (0, i * 5 + 1, -.3), (16, 5.02, .9), "pave", 0, lo=max(.05, .6 - i * .11), hi=max(.05, .7 - i * .12))
    stones(P, -11, 11, 1.6, 18.5, 23, 1, 3); box(P, (0, 1.2, 23.6), (23, 5, 1.3), "sandstone", .35)
    for x in (-8, -2.7, 2.7, 8): box(P, (x, .8, 25.4), (3, 3, 2.6), "stone", .35, vary=.1)
    for s in (-1, 1):
        box(P, (s * 11.2, 16, 11), (1.2, 30, 22), "stone"); X = s * 15.4
        for k in range(6): box(P, (X, 1.5, 2.3 + k * 4.4), (9 - .35 * k - .3 * (k % 2), 9 - .35 * k - .3 * (k % 2), 4.4), "stone", .5, vary=.1)
        box(P, (X, 1.5, 27.4), (9.4, 9.4, 1.5), "sandstone", .4); cone(P, (X, 1.5, 28), 6.6, 11, "roofteal" if mossy else "roofred", 8, 1.15, 3); crystal(P, (X, 1.5, 37.8), (0, 0, 1), 4.5, 1)
        box(P, (X, -3.2, 15), (4, .4, 10), cloth, .1); shard(P, (X, -3.2, 10.2), (0, 0, -1), (0, -1, 0), 2.6, 5.6, .2, cloth); beam(P, (X - 2.8, -3.4, 20.2), (X + 2.8, -3.4, 20.2), .5, .5, "wood")
        crystal(P, (X, -3.4, 13), (0, 0, 1), 4, 1); beam(P, (s * 11.6, -2.6, 12.4), (s * 11.6, -4.6, 12.8), .4, .4, "iron"); lantern(P, (s * 11.6, -4.6, 11.2), 1.3)
        if mossy: drape(P, (X - 4, -3.4, 26.6), (X + 4, -3.4, 26.6), (0, -1, 0), 6, 1.8)
    box(P, (0, 16, 21.5), (22, 28, 1.6), "stone")
    if mossy:
        drape(P, (-10, -1.6, 23), (-1, -1.6, 23), (0, -1, 0), 6.5, 1.8); drape(P, (3, -1.6, 23), (10, -1.6, 23), (0, -1, 0), 5, 1.8); cluster(P, (0, -2.6, 18.4), (0, -.5, 1), 4.4, 5)
    else:
        for i in range(7): a = math.radians(-66 + 22 * i); shard(P, (0, -3.4, 18.6), (math.sin(a), -.15, math.cos(a)), (0, -1, .2), 4.6 - .1 * abs(i - 3) ** 2, 1.7, .5, "coral" if i % 2 else "cream", lo=.4)
    return P

def structures():
    out = []
    P = Part("SeaWall")  # 20 long. The top is level with the town, the foot is on the beach. Front faces -y.
    box(P, (0, 1.4, -7), (20, 1.6, 14.5), "dark"); stones(P, -10, 10, .4, -15, -.9, 4);
    for i in range(4): box(P, (-7.5 + i * 5, .6, -.35), (4.85, 3.6, 1.3), "sandstone", .25, vary=.08)
    drape(P, (-7, -1.2, -.8), (1, -1.2, -.8), (0, -1, 0), 4.5, 1.6); out.append(P)
    P = Part("Railing")  # 10 long
    for x in (-5, 0): box(P, (x, 0, 2), (1.1, 1.1, 4), "sandstone", .2); box(P, (x, 0, 4.2), (1.6, 1.6, .6), "sandstone", .15, hi=.9)
    for z in (1.7, 3.1):
        for x in (-5, 0): beam(P, (x, 0, z), (x + 2.5, 0, z - .35), .35, .35, "plank"); beam(P, (x + 2.5, 0, z - .35), (x + 5, 0, z), .35, .35, "plank")
    out.append(P)
    P = Part("Stairs")  # 26 wide, down to the beach along -y
    n = 14
    for i in range(n): box(P, (0, -1.6 * i - 1, -i - 8), (24, 1.75, 15.9), "sandstone", 0, lo=.72 + rnd.uniform(-.06, .06), hi=.8, vary=.05)
    for s in (-1, 1):
        for i in range(5): box(P, (s * 13.4, -2.4 - i * 4.6, -2.7 * i - 6.2), (2.8, 4.6, 16), "stone", .35, lo=.1, hi=.7, vary=.08); box(P, (s * 13.4, -2.4 - i * 4.6, -2.7 * i + 2.1), (3.4, 4.9, .9), "sandstone", .2)
        box(P, (s * 13.4, 1, 3), (4, 3.6, 6.4), "stone", .4); lantern(P, (s * 13.4, 1, 7.6), 1.3)
    out.append(P)
    # the sewer entrance: a walk-in tunnel through the sea wall. 40 wide, the floor is at beach level (-14).
    P = Part("SewerEntrance"); W, H, D, B = 8, 5, 40, -14
    tunnel(P, W, H, D, B, 11, -.9)
    stones(P, -20, 20, .4, -15, -.9, 5, 2, lambda x, z, hw: abs(x) - hw < W + 1.8)
    for s in (-1, 1): box(P, (s * 15.3, 1.6, -7.3), (9.4, 1.4, 14.2), "dark")
    for i in range(8): box(P, (-17.5 + i * 5, .6, -.35), (4.85, 3.6, 1.3), "sandstone", .25, vary=.08)
    for s in (-1, 1): box(P, (s * 14.5, -1.2, -9), (4.4, 4.6, 12), "stone", .6, top=.8, vary=.1); box(P, (s * 14.5, -1.3, -2.6), (4.6, 4.6, 1.2), "sandstone", .3); lantern(P, (s * 14.5, -1.6, -.4), 1.4, "crystal")
    cluster(P, (0, -3.2, -1.4), (0, -.5, 1), 3.4, 4)
    for s in (-1, 1):  # walkways beside the channel
        for i in range(8): tone = max(.05, .7 - i * .09); box(P, (s * 5.2, -3 + i * 5.6, B + .2), (5.4, 5.62, 1.3), "stone", .15, lo=tone - .1, hi=tone, vary=.04)
    box(P, (0, 17, B - .45), (5.2, 46, 1), "slime", 0, lo=.45, hi=.6)
    for i in range(7 * 9): rnd.random()  # something was removed here. This keeps every later piece the same.
    for s in (-1, 1):  # iron gates, standing open
        h0 = V((s * (W - .3), .5, B + 1)); o = V((s * .28, -1, 0)).normalized()
        for k in range(5): a = h0 + o * (.4 + k * 1.6); beam(P, a, a + Z * (H + 3.4 - abs(k - 0) * .55), .4, .4, "iron", up=o)
        for z in (1, 5, 8): beam(P, h0 + Z * z, h0 + o * 7 + Z * (z - (1.2 if z == 8 else 0)), .5, .5, "iron")
    for x, r in ((-18.4, 1.3), (18.3, 1.1)):  # small drain pipes
        ps = [V((x + math.cos(2 * math.pi * i / 10) * r, 0, -9 + math.sin(2 * math.pi * i / 10) * r)) for i in range(10)]
        P.add(hull([p + V((0, y, 0)) for p in ps for y in (-2.2, 0)], .5), "iron", lambda p: .6); P.add(hull([V((x, 0, -9)) + (p - V((x, 0, -9))) * .75 + V((0, y, 0)) for p in ps for y in (-2.3, -1)], .5), "dark", lambda p: .2, 0)
        shard(P, (x, -2.3, -9.6), (0, -.1, -1), (0, -1, 0), 4.6, 1.3, .2, "slime")
    drape(P, (-7, -3.1, -1), (-2.4, -3.1, -1), (0, -1, 0), 5, 1.6); drape(P, (3, -3.1, -1.2), (9, -3.1, -1.8), (0, -1, 0), 4.4, 1.6)
    for s in (-1, 1): drape(P, (s * 14.5 - 2, -3.7, -2.2), (s * 14.5 + 2, -3.7, -2.2), (0, -1, 0), 3.4, 1.3)
    out.append(P)
    out += [gateway("Gateway_Sea", "coral", False), gateway("Gateway_Moss", "moss", True)]
    P = Part("Flags")  # two poles 60 apart
    for s in (-1, 1): tube(P, [((s * 30, 0, 0), .8), ((s * 30, 0, 22), .5)], 6, "wood"); blob(P, (s * 30, 0, 22.4), .9, "butter", 10, 0); box(P, (s * 30, 0, .6), (2.6, 2.6, 1.6), "stone", .3)
    line = [V((x, 0, 21 - 5.5 * (1 - (x / 30) ** 2))) for x in [-30 + 5 * i for i in range(13)]]
    for i, (a, b) in enumerate(zip(line, line[1:])):
        beam(P, a, b, .3, .3, "plank"); m = (a + b) / 2
        if i % 3 == 1: beam(P, m, m - Z * 1.2, .15, .15, "iron", up=(1, 0, 0)); lantern(P, m - Z * 2.6, 1.1)
        else: shard(P, m, (0, 0, -1), (0, -1, 0), 3.4, 3.6, .12, ("coral", "butter", "aqua", "white")[i % 4], lo=.4, hi=.7)
    out.append(P)
    P = Part("TownWall")  # 24 long
    stones(P, -12, 12, 0, -1, 13, 4, 3.4); box(P, (0, .3, 13.6), (24.2, 4.2, 1.3), "sandstone", .3); drape(P, (-9, -2, 13.2), (3, -2, 13.2), (0, -1, 0), 5, 1.7)
    for x in (-9, -3, 3, 9): box(P, (x, 0, 15.3), (3.2, 3, 2.6), "stone", .35, vary=.1)
    out.append(P)
    P = Part("EndGate")  # 30 wide, closed. Where a street stops for now.
    for s in (-1, 1):
        for k in range(5): box(P, (s * 12, 0, 2 + k * 4.4), (6.4 - .4 * (k % 2), 6.4, 4.4), "stone", .5, vary=.1)
        box(P, (s * 12, 0, 22.6), (7.4, 7.4, 1.4), "sandstone", .35); lantern(P, (s * 12, -4, 13), 1.5); beam(P, (s * 12, -3, 15.2), (s * 12, -4, 15.2), .4, .4, "iron")
    for k in range(7): a = (k - 3) / 3; obox(P, (a * 8.6, 0, 19.4 - 3.2 * a * a), V((1, 0, -.75 * a)).normalized() * 1.6, V((0, 2.6, 0)), V((.75 * a, 0, 1)).normalized() * 1.7, "sandstone", .3, .3, .8, .1)
    for k in range(9): x = -8 + k * 2; box(P, (x, .4, 8.6 - .06 * x * x), (1.9, 1.2, 18.4 - .12 * x * x), "wood", .1, vary=.1)
    for z in (4, 12): beam(P, (-9, -.4, z), (9, -.4, z), 1.2, .5, "iron")
    beam(P, (-6.5, -.9, 8), (6.5, -.9, 8), 1.6, 1.1, "plank", .2); out.append(P)
    P = Part("Pier")  # 12 long, 16 wide. The deck is at z = 0.
    for i in range(6): box(P, (rnd.uniform(-.3, .3), -5 + i * 2, -.3), (16 + rnd.uniform(-.5, .8), 1.85, .7), "plank" if i % 3 else "drift", .08, yaw=rnd.uniform(-.8, .8), lo=.4, hi=.7, vary=.12)
    for s in (-1, 1): beam(P, (s * 5.5, -6, -1.2), (s * 5.5, 6, -1.2), 1, 1.1, "wood"); tube(P, [((s * 7.6, 0, -14), 1), ((s * 7.6, 0, 3), .8)], 7, "trunk"); box(P, (s * 7.6, 0, 3.2), (2, 2, .5), "plank", .15)
    out.append(P)
    return out

# ---------------------------------------------------------------- props and plants
def frond(P, base, yaw, length, droop, width):
    d = V((math.cos(yaw), math.sin(yaw), 0)); s = Z.cross(d); rings = []
    for t, w in ((0, .3), (.25, .9), (.55, 1), (.82, .62), (1, .06)):
        p = V(base) + d * length * t * (1 - .12 * t) + Z * (length * (.42 * t - droop * t * t)); rings.append([p + s * width * w - Z * .5 * w * width, p + Z * .22, p - s * width * w - Z * .5 * w * width, p - Z * .18])
    P.add(loft(rings), "palm", lambda p: .15 + .75 * max(0, min(1, (p - V(base)).length / length)), .07)

def boat(P, L, W, H, color, trim="white"):
    rings = []
    for t in (-1, -.92, -.5, 0, .5, .82, 1):
        w = W * (1 - abs(t) ** 3 * (.95 if t > 0 else .35)); lift = H * (.45 * t * t if t > 0 else .12 * t * t); y = t * L; a = []
        for x, z in ((-1, 1), (-.86, .45), (-.4, .04), (.4, .04), (.86, .45), (1, 1), (.84, 1), (.7, .5), (.32, .2), (-.32, .2), (-.7, .5), (-.84, 1)): a.append(V((x * w, y, z * H + lift)))
        rings.append(a)
    P.add(loft(rings), lambda c, n: "plank" if n.z > .35 and c.z < H * 1.02 else color, grade(0, H * 1.4, .15, .8), .06)
    for y in (-.45, .1): box(P, (0, y * L, H * .72), (W * 1.62, L * .13, .3), "plank", .06)

def props():
    out = []; new = lambda n: out.append(Part(n)) or out[-1]
    P = new("Lamp"); tube(P, [(0, 1.3), (.9, 1.1), (1.2, .55), (12, .38)], 6, "iron"); beam(P, (0, 0, 11.8), (0, -2.4, 12.8), .4, .4, "iron"); beam(P, (0, 0, 10), (0, -1.6, 12.2), .28, .28, "iron"); lantern(P, (0, -2.4, 11.2), 1.35); crystal(P, (0, 0, 11.8), (0, 0, 1), 2, .5)
    P = new("Bench")
    for i in range(3): box(P, (0, -.9 + i * .85, 1.9), (7, .75, .35), "plank", .06, vary=.1)
    for i in range(2): beam(P, (-3.5, 1.25 + i * .15, 2.9 + i), (3.5, 1.25 + i * .15, 2.9 + i), .3, .8, "plank", .06)
    for s in (-1, 1): box(P, (s * 2.8, 0, .9), (.9, 2.6, 1.8), "stone", .2); beam(P, (s * 2.8, 1.2, 1.6), (s * 2.8, 1.6, 4.4), .4, .4, "wood", up=(1, 0, 0))
    P = new("Barrel"); tube(P, [(0, 1.15), (1.6, 1.5), (3.2, 1.15)], 9, "wood")
    for z, r in ((.6, 1.36), (2.6, 1.36)): tube(P, [(z - .18, r), (z + .18, r)], 9, "iron")
    tube(P, [(3.1, .98), (3.3, .98)], 9, "plank")
    P = new("Crate"); box(P, (0, 0, 1.6), (2.9, 2.9, 2.9), "plank")
    for sx in (-1, 1):
        for sy in (-1, 1): box(P, (sx * 1.4, sy * 1.4, 1.6), (.5, .5, 3.2), "wood")
        for z in (.25, 2.95): box(P, (0, sx * 1.42, z), (3.1, .45, .5), "wood"); box(P, (sx * 1.42, 0, z), (.45, 3.1, .5), "wood")
        beam(P, (-1.2, sx * 1.5, .5), (1.2, sx * 1.5, 2.7), .5, .25, "wood", up=(0, 1, 0))
    P = new("Stall")
    for x in (-5, 5):
        for y, z in ((-2.6, 8), (2.6, 9.6)): box(P, (x, y, z / 2), (.6, .6, z), "wood", .08)
    awning(P, -5.8, 5.8, 3.4, 10, 7.6, ("butter", "white"), 2); box(P, (0, -1.6, 1.8), (10, 3, 3.6), "plank", .15, vary=.1); box(P, (0, -1.6, 3.8), (10.8, 3.8, .4), "wood", .08)
    for i, c in enumerate(("roofred", "butter", "leaf", "flower")):
        box(P, (-3.8 + i * 2.5, -1.6, 4.3), (2.2, 2.6, .8), "wood", .06)
        for k in range(5): blob(P, (-4.3 + i * 2.5 + (k % 3) * .5, -2.3 + (k // 2) * .7, 4.9), .45, c, 8, .1, .3, .9)
    P = new("Fountain")
    n = 12
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n; o = V((math.cos(a), math.sin(a), 0)); t = V((-o.y, o.x, 0)); obox(P, o * 13 + Z * 1.4, t * 3.45, o * 1.1, Z * 1.7, "stone", .3, .2, .65, .08); obox(P, o * 13 + Z * 3.2, t * 3.6, o * 1.6, Z * .4, "sandstone", .2)
    tube(P, [(.2, 12.2), (2.2, 12.2)], 12, "sea", .4, .75, .08); tube(P, [(1.5, 4), (3.5, 3), (7, 2.2), (7.6, 5.8), (8.6, 6.4)], 10, "stone", .2, .8); tube(P, [(8.2, 5.6), (8.7, 5.6)], 10, "sea", .5, .85); cluster(P, (0, 0, 8.4), (0, 0, 1), 9.5, 6, .5)
    for i in range(6):
        a = math.pi * i / 3 + .3; o = V((math.cos(a), math.sin(a), 0)); shard(P, o * 6.1 + Z * 8.6, o * .5 - Z, o, 6.6, 1.6, .3, "sea", .25); blob(P, o * 8.8 + Z * 2.2, (1.5, 1.5, .4), "foam", 9)
    P = new("Rowboat"); boat(P, 7, 2.6, 2.6, "roofteal")
    for s in (-1, 1): beam(P, (s * 1, -3.4, 2.2), (s * 1.8, 4, 2.7), .25, .25, "plank"); box(P, (s * 1.85, 4.6, 2.75), (.9, 1.8, .16), "plank")
    P = new("Sailboat"); boat(P, 13, 4.6, 4.6, "coral"); tube(P, [((0, 1.5, 1), .5), ((0, 1.5, 27), .3)], 6, "wood"); beam(P, (0, 1.5, 7.5), (0, -10.5, 8), .5, .5, "wood")
    for i in range(5):
        z0, z1 = 8.2 + i * 3.4, 8.2 + (i + 1) * 3.4; f = lambda z: 1 - (z - 8.2) / 18.2; pts = []
        for z in (z0, z1 - .02): pts += [V((x, 1.1, z)) for x in (-.1, .1)] + [V((.6 + x, 1.1 - 11 * f(z) * .5, z)) for x in (-.1, .1)] + [V((x, 1.1 - 11 * f(z), z)) for x in (-.1, .1)]
        P.add(hull(pts, .5), "white" if i % 2 == 0 else "roofteal", grade(8, 27, .5, .9), .03)
    shard(P, (0, 1.5, 26.6), (0, -1, .1), (1, 0, 0), 3.6, 1.8, .1, "coral"); box(P, (0, 6, 5), (4.6, 4, 2.6), "white", .3)
    P = new("Umbrella"); tube(P, [((0, 0, -1), .25), ((.5, 0, 8.6), .22)], 6, "white")
    for i in range(8):
        a, b = 2 * math.pi * i / 8, 2 * math.pi * (i + 1) / 8; c = V((.5, 0, 9)); q = [c + V((math.cos(t) * 5, math.sin(t) * 5, -2.4)) for t in (a, b)]; m = [c + V((math.cos(t) * 2.8, math.sin(t) * 2.8, -.75)) for t in (a, b)]
        P.add(hull([c, *m, c - Z * .3, *[x - Z * .3 for x in m]], .5), "coral" if i % 2 else "white", lambda p: .8, .04); P.add(hull([*m, *q, *[x - Z * .3 for x in m + q]], .5), "coral" if i % 2 else "white", lambda p: .55, .04)
    P = new("BeachChair")
    for i in range(5): beam(P, (-1.5, -3 + i * 1.05, 1.1), (1.5, -3 + i * 1.05, 1.1), .9, .2, "aqua" if i % 2 else "white")
    for i in range(4): beam(P, (-1.5, 2.1 + i * .55, 1.6 + i * .8), (1.5, 2.1 + i * .55, 1.6 + i * .8), .9, .2, "aqua" if i % 2 else "white", up=(0, -1, .7))
    for s in (-1, 1): beam(P, (s * 1.6, -3.5, .9), (s * 1.6, 2, .9), .25, .3, "wood"); beam(P, (s * 1.6, 1.8, .9), (s * 1.6, 4, 4.5), .25, .3, "wood", up=(1, 0, 0)); box(P, (s * 1.6, -3, .45), (.3, .3, .9), "wood"); box(P, (s * 1.6, 1.6, .45), (.3, .3, .9), "wood")
    P = new("Signpost"); tube(P, [(0, .55), (10, .4)], 6, "trunk"); blob(P, (0, 0, .2), (1.6, 1.4, .9), "stone", 14)
    for z, yaw, c in ((8.6, 0, "plank"), (6.6, 90, "drift"), (4.8, 200, "plank")):
        a = math.radians(yaw); d = V((math.cos(a), math.sin(a), 0)); s = V((-d.y, d.x, 0)); P.add(hull([V((0, 0, z)) + d * x + Z * h + s * t for x, h in ((-1, .75), (-1, -.75), (3.6, .75), (3.6, -.75), (4.8, 0)) for t in (.3, .65)], .5), c, lambda p: .6, .06)
    P = new("Planter"); box(P, (0, 0, 1.1), (6, 2.6, 2.2), "stone", .3);
    for i in range(6): blob(P, (-2.3 + i * .92, rnd.uniform(-.4, .4), 2.7 + rnd.uniform(0, .5)), 1, "leaf" if i % 2 else "flower", 11, .15, .2, .95)
    drape(P, (-2.6, -1.35, 2.2), (2.6, -1.35, 2.2), (0, -1, 0), 1.8, .9, "leaf")
    P = new("Cart"); box(P, (0, 0, 2.7), (4.6, 7, .5), "plank", .1)
    for s in (-1, 1):
        box(P, (s * 2.2, 0, 3.7), (.35, 7, 1.7), "plank", .08); beam(P, (s * 1.6, -3.4, 2.6), (s * 1.2, -8, 1.2), .35, .35, "wood"); c = V((s * 2.8, .8, 2.1)); ps = [c + V((0, math.cos(k * math.pi / 5) * 2.1, math.sin(k * math.pi / 5) * 2.1)) for k in range(10)]
        for a, b in zip(ps, ps[1:] + ps[:1]): beam(P, a, b, .45, .5, "wood", up=(a + b) / 2 - c)
        for k in range(5): beam(P, c, ps[k * 2], .25, .25, "wood", up=(1, 0, 0))
    for i in range(7): blob(P, (rnd.uniform(-1.4, 1.4), rnd.uniform(-2.6, 2.6), 3.6), 1.1, "butter" if i % 2 else "roofred", 12)
    P = new("Anchor"); beam(P, (0, 0, .5), (0, 1.4, 7.5), .7, .7, "iron", .12); beam(P, (-1.9, 1.2, 6.5), (1.9, 1.2, 6.5), .5, .5, "iron")
    for s in (-1, 1): beam(P, (0, 0, .5), (s * 2.6, .3, 1.6), .7, .7, "iron", .1); beam(P, (s * 2.4, .3, 1.4), (s * 3.2, .6, 3.4), .6, .6, "iron"); shard(P, (s * 3, .55, 2.7), (s * -.2, .1, 1), (0, -1, 0), 1.8, 1.8, .3, "iron", lo=.5)
    P = new("NetRack")
    for x in (-4.5, 4.5): beam(P, (x, -1.2, 0), (x, 0, 7), .4, .4, "wood", up=(1, 0, 0)); beam(P, (x, 1.2, 0), (x, 0, 7), .4, .4, "wood", up=(1, 0, 0))
    beam(P, (-5.2, 0, 7), (5.2, 0, 7), .4, .4, "wood")
    for i in range(9): x = -4 + i; beam(P, (x, -.25, 6.8), (x + rnd.uniform(-.3, .3), -.6, 2.4 + .1 * x * x), .13, .13, "aqua", up=(1, 0, 0))
    for z in (3.6, 4.7, 5.8): beam(P, (-4, -.45, z + .7), (0, -.5, z), .13, .13, "aqua"); beam(P, (0, -.5, z), (4, -.45, z + .7), .13, .13, "aqua")
    for x in (-3, 0, 3): blob(P, (x, -.6, 3 + .12 * x * x), .5, "coral", 10, 0)
    P = new("Buoy"); tube(P, [(-1, 1.6), (.8, 1.9), (2, 1.2)], 8, "coral"); tube(P, [(1.9, 1.15), (3.4, .7), (5, .3)], 8, "white"); lantern(P, (0, 0, 6), .7)
    P = new("Sandcastle"); tube(P, [(0, 3), (1.1, 2.6)], 9, "sand")
    for x, y, h in ((-1.4, -.9, 2.6), (1.4, -.9, 2.6), (0, 1.1, 3.6)): tube(P, [((x, y, .8), .85), ((x, y, h), .7), ((x, y, h + .1), .95), ((x, y, h + .5), .95)], 7, "sand", .3, .9); tube(P, [((x, y, h + .5), .75), ((x, y, h + 1.5), .05)], 7, "sand")
    beam(P, (0, 1.1, 4.8), (0, 1.1, 6.4), .1, .1, "wood"); shard(P, (0, 1.1, 6), (1, 0, 0), (0, -1, 0), 1.1, .8, .06, "coral")
    P = new("Shell")
    for i in range(7): a = math.radians(-60 + 20 * i); shard(P, (0, 0, .2), (math.sin(a), math.cos(a) * .6, .75), (0, -1, .4), 1.9 - .06 * abs(i - 3) ** 2, .85, .2, "flower" if i % 2 else "cream", lo=.4)
    P = new("Driftwood")
    for a, b, w in (((-4.8, 0, .5), (-1.4, .4, .75), 1), ((-1.6, .4, .75), (2, 0, .8), 1.25), ((1.8, 0, .8), (4.8, -.8, 1.4), .8), ((1.2, 0, .9), (2.8, 1.9, 2.7), .5), ((-2.4, .3, .8), (-3.2, -1.4, 2), .4)): beam(P, a, b, w, w, "drift", w * .28)
    # plants
    for name, h, lean, seed in (("Palm_Tall", 25, 6, 1), ("Palm_Short", 17, -4.5, 2)):
        P = new(name); st = [((lean * (k / 6) ** 1.8, 0, h * k / 6), 1.25 - .11 * k) for k in range(7)]
        for (a, r), (b, q) in zip(st, st[1:]): tube(P, [(a, r * .92), (((a[0] + b[0]) / 2, 0, (a[2] + b[2]) / 2 + .8), r * 1.12), (((a[0] * .1 + b[0] * .9), 0, b[2] - .05), q * .88)], 7, "trunk", .2, .75)
        tube(P, [(0, 1.9), (1, 1.2)], 7, "trunk"); c = V((lean, 0, h))
        for i in range(9): frond(P, c, 2 * math.pi * i / 9 + seed, 10.5 * rnd.uniform(.88, 1.08), .92 if i % 2 else .62, 1.45)
        for i in range(3): blob(P, c + V((math.cos(i * 2.1) * 1, math.sin(i * 2.1) * 1, -1)), .85, "wood", 10)
    P = new("Tree"); tube(P, [((0, 0, -1), 2), ((0, 0, 1), 1.4), ((.4, 0, 7), 1), ((.2, .3, 12), .9)], 7, "trunk"); beam(P, (.4, 0, 6.5), (3.8, .5, 10.5), .8, .8, "trunk"); beam(P, (.4, 0, 7.5), (-3.2, -.8, 11), .7, .7, "trunk")
    for c, r in (((0, .3, 16), (6, 5.6, 4.8)), ((4.4, .8, 12.8), (4, 4, 3.2)), ((-4, -1, 13), (4.2, 4, 3.3)), ((.6, -3.8, 13.2), (3.8, 3.4, 3)), ((.8, 3.8, 13.4), (3.8, 3.4, 3))): blob(P, c, r, "leaf", 24, .1)
    P = new("Bush")
    for c, r in (((0, 0, 1.4), (2.6, 2.3, 1.9)), ((2.1, .5, 1), (1.6, 1.5, 1.3)), ((-2, -.4, 1), (1.7, 1.5, 1.4))): blob(P, c, r, "leaf", 18, .12, flat=-.3)
    P = new("Flowers")
    for i in range(7): a = i * 2.4; q = V((math.cos(a), math.sin(a), 0)) * (.45 * i ** .7); h = rnd.uniform(1.2, 2); beam(P, q, q * 1.2 + Z * h, .14, .14, "leaf", up=(1, 0, 0)); blob(P, q * 1.2 + Z * h, (.55, .55, .35), ("flower", "butter", "white")[i % 3], 8, .05, .4, .95)
    for i in range(6): a = i * 1.05; shard(P, (0, 0, 0), (math.cos(a), math.sin(a), 1), (math.cos(a), math.sin(a), -1), 1.7, .5, .08, "leaf")
    P = new("Grass")
    for i in range(9): a = i * .7 + .2; o = V((math.cos(a), math.sin(a), 0)); shard(P, o * .4, o * rnd.uniform(.3, .7) + Z, o, rnd.uniform(1.6, 3), .55, .09, "moss", .2)
    for name, r in (("Rock_Small", (2.2, 1.8, 1.5)), ("Rock_Big", (6, 5, 5.5))): P = new(name); blob(P, (0, 0, r[2] * .5), r, "stone", 26, .17, .1, .85, 12, flat=-.4); blob(P, (r[0] * .8, -r[1] * .4, r[2] * .25), [k * .55 for k in r], "stone", 18, .17, .1, .8, 12, flat=-.4)
    P = new("Rock_Tall")
    for c, r in (((0, 0, 9), (8, 7, 13)), ((6, -3, 4), (6, 5, 7)), ((-5.5, 2, 5), (5.5, 5, 8))): blob(P, c, r, "stone", 34, .13, .05, .85, 11, flat=-1)
    blob(P, (0, 0, 20.5), (5, 4.4, 1.8), "grass", 18, .12); drape(P, (-3.6, -4.2, 20), (3.6, -4.2, 20), (0, -1, 0), 5, 1.8)
    P = new("CrystalRock"); blob(P, (0, 0, .6), (2.8, 2.4, 1.6), "stone", 20, .15, flat=-.4); cluster(P, (0, 0, 1.4), (.1, -.1, 1), 5.6, 5, .6); cluster(P, (2, -1, .5), (.8, -.4, 1), 2.6, 3); shard(P, (-1.8, -1.4, 1), (-.6, -.6, -.4), (0, 0, 1), 1.6, 1, .15)
    return out

# ---------------------------------------------------------------- small pieces that move in the game
def moving():
    """The game copies and moves these: see StarterPlayerScripts/World/Motion."""
    before = rnd.getstate(); rnd.seed(11); out = []; new = lambda n: out.append(Part(n)) or out[-1]
    P = new("Fountain_Pool"); bm = bmesh.new(); mid = bm.verts.new((0, 0, .1)); rings = []  # 24 wide. Two of these turn against each other.
    for k, r in enumerate((4, 8, 12)): rings.append([bm.verts.new((math.cos(a) * r, math.sin(a) * r, rnd.uniform(-.17, .17))) for a in (2 * math.pi * (i + k * .5) / 12 for i in range(12))])
    for i in range(12): bm.faces.new((mid, rings[0][i], rings[0][(i + 1) % 12]))
    for a, b in zip(rings, rings[1:]):
        for i in range(12): j = (i + 1) % 12; bm.faces.new((a[i], b[i], a[j])); bm.faces.new((a[j], b[i], b[j]))
    bm.normal_update(); P.add(bm, "sea", lambda p: .72 + p.z, .12)
    P = new("Water_Drop"); P.add(hull([(0, 0, .75), (0, 0, -.55), *ring((0, 0, -.15), .3, 5)], 1), "foam", grade(-.6, .7, .3, .95))
    P = new("Slime_Chip"); P.add(hull([*ring((0, 0, 0), 1, 7, .06, .7, 0, .18), *ring((0, 0, 0), 1.15, 7, -.1, .8, 0, .18)], 1), "slime", lambda p: .93, .05)
    P = new("Slime_Bubble"); blob(P, (0, 0, 0), .5, "slime", 14, .05, .55, .98)
    rnd.setstate(before); return out

def make_all(): return [*buildings(), *structures(), *props(), *moving()]

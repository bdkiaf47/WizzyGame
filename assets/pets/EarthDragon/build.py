# Builds the earth dragon: faceted low-poly parts, one small color texture, preview renders and exports.
# Run: blender --background --factory-startup --python build.py -- <output folder>
import bpy, bmesh, sys, os, math, random
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

NAME = "EarthDragon"
OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
rnd = random.Random(11)
V = Vector

# ---------------------------------------------------------------- colors
# Every color is a vertical fade in one texture: the first color is the root or shadow end, the last is the tip.
FADES = {
    "skin": ["#46362f", "#6d5140", "#8f6b4e"], "belly": ["#b98a5a", "#dcb27a", "#f3d6a0"],
    "stone": ["#42454d", "#6d7076", "#a3a39a"], "foot": ["#3f3d42", "#5f5b5c", "#858079"],
    "crystal": ["#02463a", "#07955c", "#5df0a6"], "moss": ["#2f5a1a", "#7fa526", "#dbe65a"],
    "claw": ["#b99f78", "#e8d5ab", "#fff2d0"], "dark": ["#17141a", "#1e1a20", "#2a252b"],
    "gold": ["#ff9d1e", "#ffcf33", "#ffee6b"], "ring": ["#0c8f66", "#19c587", "#4be8ab"],
    "white": ["#fff6df", "#fffaf0", "#ffffff"],
}
SIZE = 256
STRIP = SIZE // 16
def rgb(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
px = np.zeros((SIZE, SIZE, 3))
t = np.linspace(0, 1, SIZE)
COLUMN = {}
for i, (name, cs) in enumerate(FADES.items()):
    COLUMN[name] = (i + .5) * STRIP / SIZE
    px[:, i * STRIP:(i + 1) * STRIP] = np.stack([np.interp(t, [.02, .5, .98], [rgb(c)[k] for c in cs]) for k in range(3)], 1)[:, None]
tex = bpy.data.images.new(NAME + "_Color", SIZE, SIZE)
tex.pixels = np.dstack([px, np.ones((SIZE, SIZE))]).astype(np.float32).ravel()
tex.filepath_raw = os.path.join(OUT, NAME + "_Color.png"); tex.file_format = "PNG"; tex.save(); tex.pack()

# ---------------------------------------------------------------- building blocks
class Part:
    def __init__(self, name, pivot, shift=0): self.name, self.pivot, self.shift, self.v, self.f, self.uv = name, V(pivot), V((0, shift, 0)), [], [], []
    def add(self, bm, color, fade, vary=.05):
        """color: fade name, or a function of (face center, normal). fade: function of position giving 0..1."""
        start = len(self.v)
        bm.verts.index_update()
        self.v += [v.co.copy() for v in bm.verts]
        for f in bm.faces:
            c = color(f.calc_center_median(), f.normal) if callable(color) else color
            d = rnd.uniform(-vary, vary)
            self.f.append([start + v.index for v in f.verts])
            self.uv.append([(COLUMN[c], min(.98, max(.02, fade(v.co) + d))) for v in f.verts])
        bm.free()

def hull(points, merge=8):
    bm = bmesh.new()
    for p in points: bm.verts.new(p)
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[g for g in set(r["geom_interior"] + r["geom_unused"]) if isinstance(g, bmesh.types.BMVert)], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(merge), verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def loft(rings):
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            q = [a[i], a[j], b[j], b[i]]
            # alternate the diagonal for the hand-cut facet look
            for tri in ([q[0], q[1], q[2]], [q[0], q[2], q[3]]) if i % 2 else ([q[0], q[1], q[3]], [q[1], q[2], q[3]]): bm.faces.new(tri)
    bm.faces.new(vs[0]); bm.faces.new(vs[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def ring(center, along, up, hw, top, bot, n=10, power=.85):
    """An n-sided loop around `center`, facing `along`."""
    along, up = V(along).normalized(), V(up)
    up = (up - along * up.dot(along)).normalized(); side = along.cross(up)
    out = []
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n
        s, c = math.sin(a), math.cos(a)
        s, c = math.copysign(abs(s) ** power, s), math.copysign(abs(c) ** power, c)
        out.append(V(center) + side * s * hw + up * c * (top if c > 0 else bot))
    return out

def frame(direction, normal):
    d = V(direction).normalized(); n = V(normal); n = (n - d * n.dot(d)).normalized()
    return d, n, d.cross(n)

def along(base, d, length, lo=0, hi=1): return lambda p: lo + (hi - lo) * max(0, min(1, (p - V(base)).dot(d) / length))

def shard(part, base, direction, normal, length, width, thick, color="moss", bend=.0, lo=.05, hi=.95):
    """A pointed leaf: narrow root, wide middle, sharp tip, raised ridge."""
    base = V(base); d, n, s = frame(direction, normal)
    m = base + d * length * .42 + n * bend * length * .5
    pts = [base + s * width * .30, base - s * width * .30,
           m + s * width * .5, m - s * width * .5, m + n * thick, m - n * thick * .6, base + d * length]
    part.add(hull(pts, 1), color, along(base, d, length, lo, hi), .04)

def crystal(part, base, direction, length, radius, sides=5, spin=0):
    """A cut gem: straight sides that widen a little, then a sharp off-center point."""
    base = V(base); d, n, s = frame(direction, (.3, .2, 1) if abs(V(direction).normalized().z) < .9 else (0, 1, 0))
    pts = []
    for h, r in ((0, .78), (.60, 1.0)):
        for i in range(sides):
            a = 2 * math.pi * i / sides + spin
            wob = 1 + .10 * math.sin(i * 2.4 + spin * 5)
            pts.append(base + d * length * (h + (.05 * math.cos(i * 1.9) if h else 0)) + (n * math.cos(a) + s * math.sin(a)) * radius * r * wob)
    pts.append(base + d * length + n * radius * .15)
    bm = hull(pts, 3)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.dot(d) < -.95], context="FACES_ONLY")  # the hidden root end
    part.add(bm, "crystal", along(base, d, length, .05, 1), .07)

def cluster(part, base, direction, scale, count=4, spread=.55):
    base = V(base); d, n, s = frame(direction, (0, 1, .2))
    crystal(part, base, d, 1.0 * scale, .20 * scale, 5, rnd.random() * 6)
    for i in range(count):
        a = 2 * math.pi * i / count + rnd.uniform(-.3, .3)
        o = n * math.cos(a) + s * math.sin(a)
        crystal(part, base + o * .17 * scale, d + o * spread * rnd.uniform(.8, 1.2), scale * rnd.uniform(.45, .72), .125 * scale, 5, a)

def plate(part, center, normal, forward, half_l, half_w, thick, color="stone", bulge=.3, sides=6):
    """A stone armor slab: rough outline, cut edge, slightly domed top."""
    c = V(center); f, n, s = frame(forward, normal)
    pts = []
    for i in range(sides):
        a = 2 * math.pi * (i + .5) / sides
        k = rnd.uniform(.92, 1.08)
        o = f * math.cos(a) * half_l * k * 1.12 + s * math.sin(a) * half_w * k * 1.12
        sag = n * -bulge * (math.sin(a) ** 2) * half_w * .5
        pts += [c + o + sag - n * thick, c + o + sag + n * thick * .25, c + o * .74 + sag * .5 + n * thick]
    tone = rnd.uniform(.12, .38)
    part.add(hull(pts, 5), color, lambda p: tone + .55 * max(0, min(1, (p - c).dot(n) / (2 * thick) + .5)), .10)

def prism(part, center, normal, up, outline, out, depth, color, lo=.5, hi=.5):
    """A flat shape set into a surface. outline: (across, up) pairs; `out` is how far it stands proud."""
    c = V(center); n = V(normal).normalized(); u = V(up); u = (u - n * u.dot(n)).normalized(); s = u.cross(n)
    pts = [c + s * a + u * b + n * h for a, b in outline for h in (out, -depth)]
    zs = [b for _, b in outline]
    part.add(hull(pts, 1), color, lambda p: lo + (hi - lo) * ((p - c).dot(u) - min(zs)) / (max(zs) - min(zs)), 0)

# ---------------------------------------------------------------- body
body = Part("Body", (0, -.1, 1.55))
K = .84  # squeezes the body from front to back so it looks stocky
SPINE = [(y * K, *rest) for y, *rest in [  # y, middle height, half width, up, down
    (-1.70, 1.42, .42, .36, .34), (-1.35, 1.50, .82, .66, .58), (-.72, 1.55, 1.10, .86, .80), (.05, 1.58, 1.14, .92, .84),
    (.72, 1.68, 1.04, .86, .84), (1.18, 1.86, .80, .66, .78), (1.50, 2.02, .62, .52, .66)]]
bm = loft([ring((0, y, z), (0, 1, 0), (0, 0, 1), w, u, d) for y, z, w, u, d in SPINE])
body.add(bm, lambda c, n: "belly" if (n.z < -.45 or (c.y > .9 * K and c.z < 1.75 and abs(c.x) < .62)) else "skin", lambda p: .10 + .75 * max(0, min(1, (p.z - .75) / 1.7)))
def back(y):
    for a, b in zip(SPINE, SPINE[1:]):
        if a[0] <= y <= b[0]:
            k = (y - a[0]) / (b[0] - a[0]); return [a[i] * (1 - k) + b[i] * k for i in range(1, 5)]
def skin(y, ang):
    """A point on the body: ang 0 is the spine, 90 degrees is the side."""
    z, w, u, d = back(y); a = math.radians(ang); s, c = math.sin(a), math.cos(a)
    p = V((math.copysign(abs(s) ** .85, s) * w, y, z + math.copysign(abs(c) ** .85, c) * (u if c > 0 else d)))
    return p, V((s / w, 0, c / u)).normalized()

# three bands of overlapping armor, back to front so each tucks under the next
for y, w, l, th in ((-1.22, .46, .40, .15), (-.55, .56, .47, .18), (.20, .60, .50, .20), (.88, .50, .42, .17)):
    for ang in (0, -48, 48):
        p, n = skin(y * K, ang)
        plate(body, p + n * (.05 if ang else .10), n + V((0, -.10, 0)), (0, 1, 0), l * (1 if not ang else .92), w * (.80 if not ang else .74), th * (1 if not ang else .85))
# crystals breaking out between the plates
for y, ang, s, cnt, lean in ((-.90, 0, .82, 4, -.55), (-.16, 0, 1.18, 5, -.38), (.58, 0, .92, 4, -.22), (-.52, 33, .56, 3, -.4), (-.52, -33, .56, 3, -.4), (.24, 40, .60, 3, -.3), (.24, -40, .60, 3, -.3)):
    p, n = skin(y * K, ang)
    cluster(body, p + n * .04, n + V((0, lean, .15)), s, cnt)
# moss hanging over the armor edges
def drape(part, p, n, down, count, length, width, fan=1.0, color="moss"):
    d, n2, s = frame(down, n)
    for i in range(count):
        k = 0 if count == 1 else 2 * i / (count - 1) - 1
        L = length * (1 - .30 * abs(k)) * rnd.uniform(.88, 1.12)
        shard(part, V(p) + s * k * width * .5 + n2 * .03 * (i % 2), d + s * k * .55 * fan, n2, L, width * .42, .07, color, bend=.12)
for sx in (1, -1):
    for y, ang, c, L, w in ((-.90, 58, 5, .62, .72), (.52, 60, 5, .70, .80), (-.18, 66, 4, .54, .58)):
        p, n = skin(y * K, ang * sx)
        drape(body, p + n * .13, n, V((sx * .28, -.10, -1)), c, L, w)
        drape(body, p + n * .19 + V((0, 0, .10)), n, V((sx * .4, .05, -1)), c - 2, L * .62, w * .6)
# a ruff of moss and stone where the neck meets the chest
for i in range(9):
    a = math.radians(-128 + 32 * i)
    o = V((math.sin(a) * .74, 0, -math.cos(a) * .72))
    if o.z > .45: continue
    shard(body, V((0, 1.36 * K, 1.98)) + o * .86, V((o.x * .9, -.18, o.z * .9 - .75)), V((o.x, 1.0, o.z * .5)), .74 if i % 2 else .92, .40, .10, "moss", bend=.10)

# ---------------------------------------------------------------- legs and oversized feet
def leg(name, x, y, hip, thick, foot):
    sx = 1 if x > 0 else -1
    part = Part(name, hip)
    fx, fy = x, y
    knee = V((fx * .98, fy - .03, .78))
    part.add(loft([ring((fx, fy - .06, .36), (0, 0, 1), (0, 1, 0), .40, .42, .40, 8), ring(knee, (0, 0, 1), (0, 1, 0), .46, .48, .46, 8),
                   ring(V(hip) + V((0, 0, -.18)), (sx * -.25, 0, 1), (0, 1, 0), thick, thick * 1.05, thick, 8), ring(V(hip) + V((-sx * .10, 0, .28)), (sx * -.5, 0, 1), (0, 1, 0), thick * .72, thick * .8, thick * .75, 8)]),
             "skin", lambda p: .08 + .55 * max(0, min(1, (p.z - .3) / 1.4)))
    # foot: a heel block and three chunky toes with claws
    def block(cx, w, y0, y1, h0, h1, splay=0):
        pts = []
        for px_, inset in ((-w, 1), (w, 1)):
            for yy, h in ((y0, h0), (y1, h1)):
                X = fx + cx + px_ + splay * (yy - y0)
                pts += [(X, fy + yy, 0), (X, fy + yy, h * .62), (fx + cx + px_ * .66 + splay * (yy - y0), fy + yy * (.96 if yy > 0 else .92), h)]
        ym = y0 + (y1 - y0) * .55
        pts += [(fx + cx - w * .62 + splay * (ym - y0), fy + ym, max(h0, h1) * 1.04), (fx + cx + w * .62 + splay * (ym - y0), fy + ym, max(h0, h1) * 1.04)]
        return hull(pts, 4)
    tone = lambda p: .12 + .80 * max(0, min(1, p.z / .62))
    F = foot
    part.add(block(0, .56 * F, -.56 * F, .20 * F, .50 * F, .60 * F), "foot", tone, .06)
    for cx, l, sp in ((-.40, .70, -.16), (0, .82, 0), (.40, .70, .16)):
        part.add(block(cx * F, .205 * F, .05, l * F, .60 * F, .40 * F, sp), "foot", tone, .08)
        tip = V((fx + cx * F + sp * l * F, fy + l * F - .05, .15 * F))
        part.add(hull([tip + V(o) * F for o in ((-.12, 0, -.13), (.12, 0, -.13), (-.09, 0, .10), (.09, 0, .10), (0, .27, -.13))], 1), "claw", along(tip, V((0, 1, 0)), .27 * F, .2, 1), .02)
    # moss tufts around the ankle, like the flames in the reference
    for i in range(8):
        a = 2 * math.pi * (i + .3) / 8
        o = V((math.sin(a), math.cos(a), 0))
        shard(part, V((fx, fy - .05, .44 * F)) + o * .36, o * .55 + V((0, 0, 1)), o, (.62 if i % 2 else .44) * rnd.uniform(.9, 1.1), .32, .08, "moss", bend=.22)
    # stone guard on the thigh
    n = V((sx, .12, .35)).normalized()
    plate(part, V(hip) + V((sx * thick * .92, .02, .02)), n, (0, .2, 1), .44, .42, .15)
    plate(part, V((fx + sx * .43, fy + .02, .98)), V((sx, .25, .1)), (0, 0, 1), .23, .25, .09)
    return part
legs = [leg("FrontLeftLeg", -1.02, .80, (-.86, .62, 1.42), .60, 1.0), leg("FrontRightLeg", 1.02, .80, (.86, .62, 1.42), .60, 1.0),
        leg("BackLeftLeg", -1.06, -.84, (-.90, -.74, 1.36), .64, 1.0), leg("BackRightLeg", 1.06, -.84, (.90, -.74, 1.36), .64, 1.0)]

# ---------------------------------------------------------------- tail
tail = Part("Tail", (0, -1.55, 1.42), .26)
PATH = [((0, -1.45, 1.44), .50), ((0, -1.95, 1.28), .42), ((0, -2.42, 1.06), .33), ((0, -2.86, .98), .26), ((0, -3.22, 1.12), .24)]
rings = []
for i, (p, r) in enumerate(PATH):
    a, b = V(PATH[max(0, i - 1)][0]), V(PATH[min(len(PATH) - 1, i + 1)][0])
    rings.append(ring(p, a - b, (0, 0, 1), r, r * .95, r * .9, 8))
tail.add(loft(rings), lambda c, n: "belly" if n.z < -.6 else "skin", lambda p: .10 + .6 * max(0, min(1, (p.z - .6) / 1.2)))
for i, (y, z, s) in enumerate(((-1.80, 1.72, .40), (-2.26, 1.48, .33), (-2.70, 1.26, .27))):
    plate(tail, (0, y, z), (0, -.42 + .1 * i, 1), (0, 1, .4 - .1 * i), s * .82, s * 1.05, .12)
    crystal(tail, (0, y - .16, z + .02), (0, -.6, 1), s * 1.25, s * .30, 5, i)
# a rock club with crystals at the end
c = V((0, -3.42, 1.20))
tail.add(hull([c + V((rnd.uniform(.85, 1.1) * math.sin(a) * math.sin(b) * .46, rnd.uniform(.85, 1.1) * math.cos(b) * .46, rnd.uniform(.85, 1.1) * math.cos(a) * math.sin(b) * .42)) for b in (.35, 1.05, 1.75, 2.5) for a in [k * math.pi / 3 + b for k in range(6)]], 9), "stone", lambda p: .15 + .75 * max(0, min(1, (p.z - .75) / .9)), .10)
cluster(tail, c + V((0, -.16, .20)), (0, -.62, 1), 1.12, 5, .62)
for sx in (1, -1): crystal(tail, c + V((sx * .30, -.10, .02)), (sx, -.45, .25), .62, .15, 5, sx)
for i in range(6):
    a = 2 * math.pi * i / 6
    o = V((math.sin(a), 0, math.cos(a)))
    shard(tail, V((0, -3.08, 1.08)) + o * .22, V((o.x * .6, -1, o.z * .6)), o, .50, .28, .07, "moss", bend=.2)

# ---------------------------------------------------------------- head
head = Part("Head", (0, 1.35, 2.15), -.22)
SKULL = [  # y, middle height, half width, up, down
    (1.12, 2.36, .58, .46, .44), (1.42, 2.42, .92, .74, .62), (1.92, 2.44, 1.02, .82, .68), (2.36, 2.38, .90, .70, .64),
    (2.66, 2.24, .70, .42, .52), (3.00, 2.18, .62, .36, .46), (3.20, 2.14, .46, .24, .34)]
bm = loft([ring((0, y, z), (0, 1, 0), (0, 0, 1), w, u, d, 10, .8) for y, z, w, u, d in SKULL])
bvh = BVHTree.FromBMesh(bm)
head.add(bm, lambda c, n: "belly" if (c.z < 2.12 and c.y > 1.5) else "skin", lambda p: .22 + .70 * max(0, min(1, (p.z - 1.7) / 1.5)), .05)
# forehead, brow and snout armor
plate(head, (0, 1.86, 3.22), (0, .08, 1), (0, 1, 0), .50, .44, .13)
plate(head, (0, 2.42, 3.02), (0, .62, 1), (0, 1, -.6), .34, .36, .12)
plate(head, (0, 2.92, 2.56), (0, .22, 1), (0, 1, -.2), .30, .34, .10)
for sx in (1, -1):
    # eyes: layered flat shapes, as in the reference, but calmer
    E, N = V((sx * .885, 2.40, 2.49)), V((sx * .72, .68, .10)).normalized()
    f = -sx  # outline runs toward the nose in +across
    def eye(k, dx=0, dz=0): return [(f * (a * k + dx), b * k + dz) for a, b in ((-.36, .10), (-.20, .25), (.08, .24), (.29, .04), (.24, -.17), (-.02, -.25), (-.26, -.15))]
    prism(head, E, N, (0, 0, 1), eye(1.20), .035, .34, "ring", .1, .9)
    prism(head, E, N, (0, 0, 1), eye(1.02), .050, .1, "dark")
    prism(head, E, N, (0, 0, 1), eye(.84), .062, .1, "gold", 1, .25)
    prism(head, E, N, (0, 0, 1), [(f * a, b) for a, b in ((.03, .185), (.15, .10), (.15, -.10), (.03, -.185), (-.07, -.08), (-.07, .10))], .072, .1, "ring", .9, .0)
    prism(head, E, N, (0, 0, 1), [(f * a, b) for a, b in ((.04, .15), (.095, 0), (.04, -.15), (-.015, 0))], .082, .1, "dark")
    prism(head, E, N, (0, 0, 1), [(f * a, b) for a, b in ((-.05, .13), (.02, .10), (-.01, .035), (-.08, .06))], .092, .1, "white")
    # heavy stone brow
    plate(head, E - N * .05 + V((-sx * .03, 0, .35)), N + V((0, 0, .9)), V((-sx * .75, .72, -.16)), .44, .17, .12, bulge=.1)
    # cheek spikes sweeping back
    for (y, z), d, L, w in (((2.02, 2.14), (sx * .62, -1, .16), .92, .36), ((2.06, 1.96), (sx * .52, -1, -.16), .74, .32), ((2.14, 1.82), (sx * .34, -.9, -.46), .56, .28)):
        shard(head, (sx * .82 * (1 if z > 2 else .86), y, z), d, (sx, .5, .1), L, w, .13, "belly", bend=.06, lo=.25, hi=1)
    # nostrils and fangs
    prism(head, (sx * .20, 3.175, 2.30), (sx * .35, 1, .45), (0, 0, 1), [(-.07, -.03), (.02, .05), (.07, .02), (.03, -.05)], .03, .1, "dark")
    # crystal horns with a stone socket
    H = V((sx * .56, 1.66, 3.00))
    plate(head, H, (sx * .5, -.35, 1), (0, 1, .3), .28, .27, .15)
    crystal(head, H + V((0, 0, .02)), (sx * .52, -.62, 1), 1.18, .20, 5, sx * .6)
    crystal(head, H + V((sx * .17, -.12, -.05)), (sx * 1.0, -.62, .55), .66, .14, 5, sx)
    crystal(head, H + V((-sx * .10, .22, .04)), (sx * .22, -.10, 1), .48, .11, 5, sx * 2)
    # moss over the temples
    drape(head, (sx * .90, 1.56, 2.78), (sx, 0, .5), (sx * .25, -.35, -1), 4, .66, .56)
# the snout's corner at mouth height, so the mouth can bend exactly there
y, z, w, u, d = SKULL[-1]
loop = ring((0, y, z), (0, 1, 0), (0, 0, 1), w, u, d, 10, .8)
MZ = 1.99
corner = max(a.x + (b.x - a.x) * (MZ - a.z) / (b.z - a.z) for a, b in zip(loop, loop[1:] + loop[:1]) if (a.z - MZ) * (b.z - MZ) < 0)
# mouth: one thin dark line around the snout that turns up at the corners
half = [((0, 1, 0), 3.2, 1.975, 0), ((0, 1, 0), 3.2, 1.985, .24), None, ((1, .1, 0), 2.98, 2.0, 0), ((1, 0, 0), 2.66, 1.99, 0), ((1, 0, 0), 2.38, 2.05, 0), ((1, 0, 0), 2.12, 2.20, 0)]
thin = [.026, .026, .026, .028, .030, .030, .010]
rows = []
for sx, k in [(-1, i) for i in range(6, 0, -1)] + [(1, i) for i in range(7)]:
    if half[k] is None:
        rows.append([V((sx * (corner + dd), 3.2 + dd, MZ + dz)) for dz, dd in ((.027, .024), (-.027, .024), (-.027, -.06), (.027, -.06))]); continue
    d, y, z, x = half[k]
    o = V((d[0] * sx, d[1], 0)).normalized()
    aim = V((x * sx, y, z))
    rows.append([bvh.ray_cast(aim + V((0, 0, dz)) + o * 3, -o)[0] + o * dd for dz, dd in ((thin[k], .022), (-thin[k], .022), (-thin[k], -.06), (thin[k], -.06))])
head.add(loft(rows), "dark", lambda p: .5, 0)
for sx in (1, -1):  # little fangs poking up from the lower jaw
    hit = bvh.ray_cast(V((sx * 3, 2.84, 1.97)), V((-sx, 0, 0)))[0]
    head.add(hull([hit + V(o) for o in ((sx * .05, -.08, -.02), (sx * .05, .08, -.02), (-.05 * sx, 0, -.02), (sx * .03, 0, .19))], 1), "claw", lambda p: .3 + .6 * max(0, min(1, (p.z - 1.94) / .2)), 0)
crystal(head, (0, 2.98, 2.62), (0, -.25, 1), .50, .13, 5, 1)
drape(head, (0, 1.66, 3.34), (0, .5, 1), (0, 1, -.30), 5, .58, .62)
drape(head, (0, 1.50, 3.32), (0, -.5, 1), (0, -1, -.25), 4, .56, .60)

# ---------------------------------------------------------------- objects
mat = bpy.data.materials.new(NAME); mat.use_nodes = True; mat.use_backface_culling = True
nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = tex; nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = .62
objects = []
for part in [body, head, tail, *legs]:
    me = bpy.data.meshes.new(part.name)
    me.from_pydata([tuple(v - part.pivot) for v in part.v], [], part.f)
    layer = me.uv_layers.new(name="UVMap")
    for p, us in zip(me.polygons, part.uv):
        for li, u in zip(p.loop_indices, us): layer.data[li].uv = u
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.materials.append(mat); me.validate(); me.update()
    ob = bpy.data.objects.new(part.name, me); ob.location = part.pivot + part.shift; scene.collection.objects.link(ob); objects.append(ob)
bpy.context.view_layer.update()
for ob in objects[1:]:
    ob.parent = objects[0]; ob.matrix_parent_inverse = objects[0].matrix_world.inverted()
tris = {o.name: len(o.data.polygons) for o in objects}
print("TRIANGLES", tris, "total", sum(tris.values()))
co = [o.matrix_world @ v.co for o in objects for v in o.data.vertices]
print("BOUNDS", [(round(min(c[i] for c in co), 2), round(max(c[i] for c in co), 2)) for i in range(3)])

# ---------------------------------------------------------------- preview, lit like the reference
def light(name, loc, energy, size, color):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.size = size; l.color = color
    o = bpy.data.objects.new(name, l); o.location = loc
    o.rotation_euler = (V((0, 0, 1.5)) - V(loc)).to_track_quat("-Z", "Y").to_euler(); scene.collection.objects.link(o)
light("Key", (5, 5, 8), 1150, 4, (1, .95, .88)); light("Front", (2, 9, 3), 330, 5, (1, .96, .92)); light("Fill", (8, -3, 2.5), 260, 5, (.85, .9, 1)); light("Rim", (-6, -4, 5), 650, 3, (.8, 1, .9))
w = bpy.data.worlds.new("W"); scene.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.055, .05, .065, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 3.2
wn = w.node_tree; seen = wn.nodes.new("ShaderNodeBackground"); seen.inputs[0].default_value = (.024, .021, .028, 1)
mixer = wn.nodes.new("ShaderNodeMixShader"); ray = wn.nodes.new("ShaderNodeLightPath")
wn.links.new(ray.outputs["Is Camera Ray"], mixer.inputs[0]); wn.links.new(wn.nodes["Background"].outputs[0], mixer.inputs[1])
wn.links.new(seen.outputs[0], mixer.inputs[2]); wn.links.new(mixer.outputs[0], wn.nodes["World Output"].inputs[0])
fl = bpy.data.meshes.new("Floor"); fl.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)])
fm = bpy.data.materials.new("Floor"); fm.use_nodes = True; fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.085, .072, .085, 1); fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1; fm.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0; fl.materials.append(fm)
floor = bpy.data.objects.new("Floor", fl); scene.collection.objects.link(floor)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = "BLENDER_EEVEE"; scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = 1200, 980
def shot(name, az, el, target=(0, -.2, 1.62), dist=11.6, lens=50):
    a, e = math.radians(az), math.radians(el)
    d = V((-math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = V(target) + d * dist; cam.data.lens = lens
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, name); bpy.ops.render.render(write_still=True)
shot("preview.png", -48, 9)
if "--all" in sys.argv:
    shot("front.png", 0, 6); shot("side.png", -90, 5); shot("back.png", 140, 28); shot("face.png", -30, 6, (0, 1.8, 2.4), 6.5)
for o in [floor]: bpy.data.objects.remove(o)
scene.render.filepath = "//"; tex.filepath_raw = "//" + NAME + "_Color.png"
bpy.ops.object.select_all(action="DESELECT")
for ob in objects: ob.select_set(True)
bpy.context.view_layer.objects.active = objects[0]
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, NAME + ".glb"), use_selection=True, export_format="GLB")
# Written this way so the file holds only the scene, with no window layout or personal folders
bpy.data.libraries.write(os.path.join(OUT, NAME + ".blend"), {scene}, path_remap="RELATIVE", fake_user=True, compress=False)
print("DONE")

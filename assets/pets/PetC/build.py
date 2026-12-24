# Builds the Pet C fish: low-poly meshes, one painted texture, preview renders and exports.
# Run: blender --background --factory-startup --python build.py -- <output folder>
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def col(h): return np.array([int(h[i:i+2], 16) / 255 for i in (1, 3, 5)])
def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a * (1 - t[..., None]) + b * t[..., None]

# ---------------------------------------------------------------- body shape
# The nose points to +Y so it faces forward (-Z) in Roblox. (y, top, bottom, half width)
SECTIONS = [
    (1.24, -.14, -.14, 0), (1.18, .14, -.42, .30), (1.02, .48, -.72, .60), (.70, .80, -.94, .84),
    (.28, .96, -.99, .94), (-.14, 1.01, -.95, .94), (-.56, .95, -.80, .83), (-.98, .80, -.54, .62),
    (-1.40, .62, -.21, .37), (-1.78, .50, .06, .19), (-2.10, .47, .13, .12)]
HALF = 8
def ring(s):
    y, top, bot, hw = s
    mid = (top + bot) / 2 - .06 * (top - bot) / 2
    pts = []
    for i in range(HALF + 1):
        a = math.pi * i / HALF
        c, sn = math.cos(a), math.sin(a)
        z = mid + (top - mid) * c if c > 0 else mid + (mid - bot) * c
        pts.append((hw * abs(sn) ** .92, y, z))
    return pts
RINGS = np.array([ring(s) for s in SECTIONS])              # sections, angle, xyz (+X half)

SIZE, SS = 1024, 2
PX = SIZE * SS
BODY_H = .70                                                # the body uses the top 70% of the texture
arc = [0]
for a, b in zip(SECTIONS, SECTIONS[1:]):
    d = math.hypot(a[0] - b[0], ((a[1] - a[2]) - (b[1] - b[2])) / 2)
    arc.append(arc[-1] + d * (1.7 if a[0] > .3 else 1))
VS = [.004 + .992 * a / arc[-1] for a in arc]
def body_uv(s, i): return VS[s], 1 - (.004 + (BODY_H - .012) * i / HALF)

def make(name, verts, faces, uvs, flat=.55, smooth_mesh=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    layer = me.uv_layers.new(name="UVMap")
    for p, fuv in zip(me.polygons, uvs):
        for li, uv in zip(p.loop_indices, fuv): layer.data[li].uv = uv
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    me.validate(); me.update()
    if smooth_mesh:                                        # blend flat and smooth shading for soft facets
        for p in me.polygons: p.use_smooth = True
        me.update()
        vn = [v.normal.copy() for v in me.vertices]
        ns = [None] * len(me.loops)
        for p in me.polygons:
            for li in p.loop_indices:
                ns[li] = (p.normal * flat + vn[me.loops[li].vertex_index] * (1 - flat)).normalized()
        me.normals_split_custom_set(ns)
    return ob

verts, index = [], {}
def vid(s, i, side):
    i2, sd = i, side
    if i in (0, HALF): sd = 1
    if s == 0: i2, sd = 0, 1
    k = (s, i2, sd)
    if k not in index:
        p = RINGS[s, i]; index[k] = len(verts); verts.append((p[0] * sd if i not in (0, HALF) else 0, p[1], p[2]))
    return index[k]
faces, uvs = [], []
for side in (1, -1):
    for s in range(len(SECTIONS) - 1):
        for i in range(HALF):
            if s == 0:
                tris = [((0, i), (1, i), (1, i + 1))]
            else:
                tris = [((s, i), (s + 1, i), (s + 1, i + 1)), ((s, i), (s + 1, i + 1), (s, i + 1))]
            for t in tris:
                f = [vid(a, b, side) for a, b in t]
                u = [body_uv(a, b) for a, b in t]
                if s == 0: u[0] = (VS[0], (body_uv(0, i)[1] + body_uv(0, i + 1)[1]) / 2)
                if side == -1: f.reverse(); u.reverse()
                faces.append(f); uvs.append(u)
last = len(SECTIONS) - 1
cap = [vid(last, i, 1) for i in range(HALF + 1)] + [vid(last, i, -1) for i in range(HALF - 1, 0, -1)]
faces.append(cap); uvs.append([body_uv(last, 4)] * len(cap))
body = make("Body", verts, faces, uvs)
# make sure normals point outward
import bmesh
def outward(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data); v = bm.calc_volume(signed=True); bm.free(); return v
print("body volume", outward(body))
bvh = BVHTree.FromPolygons([Vector(v) for v in verts], [f for f in faces])

# ---------------------------------------------------------------- painting
def surface(p, d=None):
    h = bvh.find_nearest(Vector(p)); n = h[1]
    if n.dot(h[0]) < 0: n = -n
    return h[0], n
EYE, EN = surface((.55, .98, .13))
EN = Vector((.62, .76, .14)).normalized()
EU = Vector((0, 0, 1)); EU = (EU - EN * EU.dot(EN)).normalized()
EA = EU.cross(EN).normalized()                             # points toward the tail
if EA.y > 0: EA = -EA
print("eye", EYE, "outer dir", EA)

SPOTS = [(-.04, .50, .17), (-.42, .50, .075), (.24, .30, .10), (-.20, .10, .085), (-.55, .18, .11), (-.72, .32, .075),
         (-.62, -.18, .15), (-.93, .22, .07), (-.90, .02, .06), (-.16, -.12, .10), (-1.22, .36, .085), (-1.10, .02, .05)]
def paint_body(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    c = mix(col("#c81f55"), col("#f0507f"), smooth(-.35, .75, z + .12 * y))
    c = mix(c, col("#c9255a"), smooth(-.7, -2.0, y) * .75)
    c = mix(c, col("#ff7fa6"), smooth(.75, 1.02, z) * .35)
    face = np.sqrt((x * .85) ** 2 + ((y - 1.15) * .95) ** 2 + ((z + .12) * 1.0) ** 2)
    c = mix(c, col("#fbb396"), smooth(1.25, .42, face))
    for sy, sz, r in SPOTS:
        d = np.sqrt((y - sy) ** 2 + ((z - sz) * .85) ** 2)
        c = mix(c, col("#ffb3bd"), smooth(r + .008, r - .008, d) * .72)
    belly = -.30 + .10 * np.clip(-y, -1, 2) - .05 * smooth(.5, 1.2, y)
    b = mix(col("#f6bd97"), col("#e79f86"), smooth(-.2, -1.0, y))
    c = mix(c, b, smooth(.02, -.02, z - belly) * smooth(-1.5, -.7, y))
    # cheeks
    d = np.sqrt((y - .72) ** 2 + (z + .16) ** 2 + (x - .72) ** 2)
    c = mix(c, col("#ff8d96"), smooth(.34, .05, d) * .45)
    # eye, in a flat plane facing out of the cheek
    R = P - np.array(EYE)
    a, b_, dep = R @ np.array(EA), R @ np.array(EU), R @ np.array(EN)
    near = np.abs(dep) < .35
    W = .235
    k = np.clip(1 - (a / W) ** 2, 0, 1)
    up = .155 * k ** .55 + .045 * a / W
    lo = -.140 * k ** .75 + .045 * a / W
    inside = near & (np.abs(a) < W)
    def m(v, e=.006): return smooth(-e, e, v)
    white = inside * m(np.minimum(up - b_, b_ - lo))
    e = np.broadcast_to(col("#fff4ee"), c.shape).copy()
    e = mix(e, col("#d9b6c0"), smooth(.02, .14, b_) * .7)
    ir = np.sqrt((a + .015) ** 2 + (b_ - .005) ** 2)
    iris = mix(col("#ff9a3c"), col("#c94a1c"), smooth(-.10, .13, b_))
    iris = mix(iris, col("#7a2a1c"), smooth(.115, .136, ir))
    e = mix(e, iris, m(.138 - ir))
    e = mix(e, col("#3a1a26"), m(.076 - ir))
    e = mix(e, col("#ffffff"), m(.034 - np.sqrt((a - .040) ** 2 + (b_ - .062) ** 2)))
    e = mix(e, col("#ffd9a8"), m(.017 - np.sqrt((a + .065) ** 2 + (b_ + .055) ** 2)) * .8)
    c = mix(c, e, white)
    lash = near * m(np.minimum(b_ - up + .012, up + .040 + .035 * smooth(-.2, .25, a) - b_)) * (np.abs(a) < W)
    # wing at the outer corner
    wa = (a - .18) / .15
    wing = near * (wa > 0) * (wa < 1) * m(.044 * (1 - wa) - np.abs(b_ - (.078 + .075 * wa)))
    low = near * (np.abs(a) < W) * m(.009 - np.abs(b_ - lo)) * .75
    c = mix(c, col("#4b3040"), np.clip(np.maximum(np.maximum(lash, wing), low), 0, 1))
    # mouth
    front = y > .8
    mx, mz = np.abs(x), z + .235
    H = .27; q = np.clip(1 - (mx / H) ** 2, 0, 1)
    line = .085 * (mx / H) ** 2 - .02
    top = line + .078 * q ** .8 * (1 - .40 * np.exp(-(mx / .045) ** 2))
    bot = line - .112 * q ** .9
    lips = front * (mx < H) * m(np.minimum(top - mz, mz - bot), .005)
    lc = mix(col("#d44f74"), col("#f08499"), smooth(-.02, -.07, mz))
    c = mix(c, lc, lips)
    c = mix(c, col("#ffc2cc"), lips * smooth(.03, .012, np.sqrt((mx - .06) ** 2 * .5 + (mz + .062) ** 2)) * .5)
    c = mix(c, col("#6d1f3c"), front * (mx < H * .92) * m(.008 - np.abs(mz - line), .004))
    return np.clip(c, 0, 1)

img = np.ones((PX, PX, 3)) * col("#d8305f")               # row 0 = bottom
gx = (np.arange(PX) + .5) / PX
for s in range(len(SECTIONS) - 1):
    c0, c1 = VS[s], VS[s + 1]
    xs = np.where((gx >= c0 - (.01 if s == 0 else 0)) & (gx <= c1 + (.01 if s == last - 1 else 0)))[0]
    for i in range(HALF):
        v0, v1 = body_uv(s, i)[1], body_uv(s, i + 1)[1]
        ys = np.where((gx <= v0 + (.01 if i == 0 else 0)) & (gx >= v1 - (.008 if i == HALF - 1 else 0)))[0]
        U, V = np.meshgrid((gx[xs] - c0) / (c1 - c0), (v0 - gx[ys]) / (v0 - v1))
        A, B, C, D = RINGS[s, i], RINGS[s + 1, i], RINGS[s + 1, i + 1], RINGS[s, i + 1]
        U3, V3 = U[..., None], V[..., None]
        if s == 0:  # triangle: nose, B, C with the nose UV in the middle of the cell
            wC = V3 - .5 * (1 - U3); wB = U3 - wC
            P = A * (1 - U3) + B * wB + C * wC
        else:
            P = np.where(U3 >= V3, A * (1 - U3) + B * (U3 - V3) + C * V3, A * (1 - V3) + D * (V3 - U3) + C * U3)
        img[np.ix_(ys, xs)] = paint_body(P)

# fins share one strip: across = fold, up = root to tip
FIN0, FIN1 = .012, .285
RAYS = 12
ys = np.where(gx < 1 - BODY_H - .003)[0]
U, V = np.meshgrid(gx, np.clip((gx[ys] - FIN0) / (FIN1 - FIN0), 0, 1))
f = mix(col("#c4104f"), col("#dc4c40"), smooth(.22, .60, V))
f = mix(f, col("#e3a878"), smooth(.48, .95, V))
fold = np.abs(((U * RAYS) % 2) - 1)
f = mix(f, col("#a83028"), (1 - smooth(0, .55, fold)) * .30 * smooth(.02, .3, V))
f = mix(f, col("#ffe0b8"), smooth(.75, 1, fold) * .28 * smooth(.1, .6, V))
img[ys] = np.clip(f, 0, 1)
BROW_UV = (.985, .30)
px = img.reshape(SIZE, SS, SIZE, SS, 3).mean((1, 3))
by, bx = int(.291 * SIZE), 0
px[int(.2885 * SIZE):int(.2965 * SIZE)] = col("#e2743f")   # brow color strip
tex = bpy.data.images.new("PetC_Color", SIZE, SIZE)
tex.pixels = np.dstack([px, np.ones((SIZE, SIZE))]).astype(np.float32).ravel()
tex.filepath_raw = os.path.join(OUT, "PetC_Color.png"); tex.file_format = "PNG"; tex.save(); tex.pack()

# ---------------------------------------------------------------- fins
def fan(name, rays, normal, thick=.045, pleat=.055, pivot=None):
    """rays: [(root, outer)], a folded fan with a thin rim."""
    n = Vector(normal).normalized(); vs, fs, us = [], [], []
    N = len(rays)
    ids = {}
    for i, (r, o) in enumerate(rays):
        r, o = Vector(r), Vector(o)
        for j, t in enumerate((0, .5, 1)):
            z = (pleat if i % 2 else -pleat) * (.25 + .75 * t)
            for sd in (1, -1):
                ids[i, j, sd] = len(vs)
                vs.append(r.lerp(o, t) + n * (z + sd * thick * (1 - .72 * t)))
    def uv(i, j): return ((i + .0) / RAYS * 1.0 if N <= RAYS + 1 else i / (N - 1), FIN0 + (FIN1 - FIN0) * j / 2)
    def add(f, u):
        fs.append(f); us.append(u)
    for i in range(N - 1):
        for j in range(2):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            add([ids[a, b, 1] for a, b in q], [uv(a, b) for a, b in q])
            q.reverse(); add([ids[a, b, -1] for a, b in q], [uv(a, b) for a, b in q])
        add([ids[i, 2, 1], ids[i + 1, 2, 1], ids[i + 1, 2, -1], ids[i, 2, -1]], [uv(i, 2), uv(i + 1, 2)] * 2)
        add([ids[i, 0, -1], ids[i + 1, 0, -1], ids[i + 1, 0, 1], ids[i, 0, 1]], [uv(i, 0), uv(i + 1, 0)] * 2)
    for i, flip in ((0, False), (N - 1, True)):
        for j in range(2):
            q = [ids[i, j, 1], ids[i, j + 1, 1], ids[i, j + 1, -1], ids[i, j, -1]]; u = [uv(i, j), uv(i, j + 1), uv(i, j + 1), uv(i, j)]
            if flip: q.reverse(); u.reverse()
            add(q, u)
    bm = bmesh.new(); me = bpy.data.meshes.new("t"); me.from_pydata([tuple(v) for v in vs], [], fs); bm.from_mesh(me)
    if bm.calc_volume(signed=True) < 0:
        fs = [f[::-1] for f in fs]; us = [u[::-1] for u in us]
    bm.free()
    p = Vector(pivot) if pivot else Vector((0, 0, 0))
    ob = make(name, [v - p for v in vs], fs, us, flat=1.0); ob.location = p
    return ob

def side(y, z): return (0, y, z)
dorsal = fan("DorsalFin", [
    (side(.46, .84), side(.50, 1.42)), (side(.34, .86), side(.30, 1.78)), (side(.20, .90), side(-.02, 2.00)),
    (side(.06, .92), side(-.44, 2.10)), (side(-.10, .93), side(-.42, 1.80)), (side(-.24, .92), side(-.86, 1.62)),
    (side(-.38, .90), side(-.84, 1.38)), (side(-.52, .88), side(-1.12, 1.26)), (side(-.66, .84), side(-1.08, 1.10)),
    (side(-.80, .80), side(-1.30, 1.04)), (side(-.92, .74), side(-1.18, .80))], (1, 0, 0), pivot=(0, -.2, .9))
tail = fan("TailFin", [
    (side(-1.90, .49), side(-2.40, 1.20)), (side(-1.98, .46), side(-2.86, 1.62)), (side(-2.0, .42), side(-3.72, 1.86)),
    (side(-2.0, .38), side(-3.36, 1.22)), (side(-2.02, .34), side(-3.52, 1.02)), (side(-2.02, .30), side(-3.02, .36)),
    (side(-2.02, .26), side(-3.38, -.12)), (side(-2.0, .22), side(-3.26, -.30)), (side(-2.0, .18), side(-3.48, -.84)),
    (side(-1.98, .15), side(-2.84, -.66)), (side(-1.90, .11), side(-2.38, -.28))], (1, 0, 0), pivot=(0, -2.0, .3))
PEC = [((.80, -.30, -.22), (1.50, -1.20, -.22)), ((.82, -.24, -.25), (1.60, -1.00, -.38)), ((.83, -.18, -.28), (1.96, -1.04, -.58)),
       ((.84, -.12, -.31), (1.88, -.74, -.66)), ((.84, -.06, -.34), (2.10, -.62, -.90)), ((.83, 0, -.37), (1.90, -.36, -.88)),
       ((.82, .06, -.40), (1.92, -.10, -1.04)), ((.80, .12, -.43), (1.60, .08, -.96)), ((.78, .16, -.46), (1.22, .16, -.78))]
pecs = []
for nm, sx in (("LeftFin", -1), ("RightFin", 1)):
    rays = [((r[0] * sx, r[1], r[2]), (o[0] * sx, o[1], o[2])) for r, o in PEC]
    pecs.append(fan(nm, rays, (-.50 * sx, .35, .79), pivot=(.80 * sx, -.07, -.33)))

# ---------------------------------------------------------------- brows
bv, bf, bu = [], [], []
for sx in (1, -1):
    prof = [(-.15, .235, .024), (-.05, .285, .040), (.08, .290, .038), (.17, .250, .020)]
    start = len(bv)
    for a, b_, h in prof:
        for db in (-h, h):
            base = EYE + EA * a + EU * (b_ + db)
            hit = bvh.ray_cast(base + EN * 1.0, -EN)
            p, n = hit[0], EN
            for lift in (-.05, .035):
                q = p + n * lift; bv.append((q.x * sx, q.y, q.z))
    def I(i, d, l): return start + i * 4 + d * 2 + l
    quads = []
    for i in range(3):
        quads += [(I(i,0,1),I(i+1,0,1),I(i+1,1,1),I(i,1,1)), (I(i,0,0),I(i+1,0,0),I(i+1,0,1),I(i,0,1)), (I(i,1,1),I(i+1,1,1),I(i+1,1,0),I(i,1,0))]
    quads += [(I(0,0,0),I(0,0,1),I(0,1,1),I(0,1,0)), (I(3,1,0),I(3,1,1),I(3,0,1),I(3,0,0))]
    ctr = sum((Vector(v) for v in bv[start:]), Vector()) / 16
    for q in quads:
        a, b_, c_ = (Vector(bv[k]) for k in q[:3])
        fc = sum((Vector(bv[k]) for k in q), Vector()) / 4
        if (b_ - a).cross(c_ - a).dot(fc - ctr) < 0: q = q[::-1]
        bf.append(q); bu.append([(.5, .2925)] * 4)
brows = make("Brows", bv, bf, bu, flat=.8)

# ---------------------------------------------------------------- material, hierarchy
mat = bpy.data.materials.new("PetC"); mat.use_nodes = True; mat.use_backface_culling = True
nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = tex; nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = .55
parts = [body, dorsal, tail, *pecs, brows]
for ob in parts:
    ob.data.materials.append(mat)
    if ob is not body: ob.parent = body
tris = {ob.name: sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in parts}
print("TRIANGLES", tris, "total", sum(tris.values()))

# ---------------------------------------------------------------- preview
def light(name, loc, energy, size, color):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.size = size; l.color = color
    o = bpy.data.objects.new(name, l); o.location = loc
    o.rotation_euler = (Vector((0, -.4, .2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); scene.collection.objects.link(o)
light("Front", (-1.5, 7, 1.5), 170, 5, (1, .95, .92)); light("Key", (-3.5, 3.5, 6), 480, 4, (1, .96, .92)); light("Fill", (-6, -2, 1.5), 170, 5, (1, .85, .95)); light("Rim", (5, -3, 4), 520, 3, (1, .75, .95))
w = bpy.data.worlds.new("W"); scene.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.29, .23, .37, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = "BLENDER_EEVEE"
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = 1056, 939
def shot(name, az, el, target=(0, -.75, .28), dist=10.5, lens=50):
    a, e = math.radians(az), math.radians(el)
    d = Vector((-math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = Vector(target) + d * dist; cam.data.lens = lens
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, name); bpy.ops.render.render(write_still=True)
shot("hero.png", 41, 7, (-.12, -.62, .24), 10.2)
shot("front.png", 0, 5, (0, 0, .2)); shot("side.png", 90, 3); shot("back.png", 215, 20)
scene.render.filepath = "//"; tex.filepath_raw = "//PetC_Color.png"
# Written this way so the file holds only the scene, with no window layout or personal folders
bpy.data.libraries.write(os.path.join(OUT, "PetC.blend"), {scene}, path_remap="RELATIVE", fake_user=True, compress=False)
bpy.ops.object.select_all(action="DESELECT")
for ob in parts: ob.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "PetC.glb"), use_selection=True, export_format="GLB")
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "PetC.fbx"), use_selection=True, path_mode="COPY", embed_textures=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_anim=False)
print("DONE")

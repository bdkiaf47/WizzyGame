# Builds the sewer under the beach town. Its layout is a smaller, simplified take on the Varrock Sewers.
# Run: blender --background --factory-startup --python build.py -- <output folder> [--pictures]
# Rooms have a floor where monsters roam, with a raised sidewalk all the way around. Tunnels join the rooms, with water down
# the middle and a sidewalk on both sides. Nobody can be attacked on a sidewalk, and they all connect.
import bpy, bmesh, sys, os, math, random
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "town")]
from mathutils import Vector as V
bpy.ops.wm.read_factory_settings(use_empty=True)
import kit, pieces
from kit import Part, box, beam, hull
from pieces import HIGH, HALF, SIDE, UP
OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1]); os.makedirs(OUT, exist_ok=True)
rnd = random.Random(5); mat, tex = kit.make_material(OUT, "Sewer")
PIECES = {p.name: p.mesh(mat) for p in pieces.make()}
FLOOR, WATER = -.4, -.3

# ---------------------------------------------------------------- the map: rooms are x0, x1, y0, y1
ROOMS = {"Hall": (420, 700, 0, 90), "Drain": (760, 880, -15, 105), "Pool": (820, 910, 155, 245), "Crypt": (670, 770, 245, 335), "Haunt": (540, 630, 340, 430), "Cage": (400, 490, 320, 410),
         "Bones": (250, 340, 320, 410), "Webs": (335, 425, 150, 240), "Wash": (250, 340, 20, 110), "Nest": (-70, 100, 130, 260), "Moss": (-110, -10, 300, 400),
         "Turn1": (600, 640, 180, 220), "Turn2": (700, 740, 180, 220), "Turn3": (700, 740, 365, 405), "Turn4": (845, 885, 365, 405), "Turn5": (275, 315, 175, 215)}
# tunnels: from room, to room, and the middle of the tunnel across its length
LINKS = [("Hall", "Drain", 45), ("Hall", "Turn1", 620), ("Turn1", "Turn2", 200), ("Turn2", "Pool", 200), ("Turn2", "Crypt", 720), ("Crypt", "Turn3", 720), ("Haunt", "Turn3", 385), ("Turn3", "Turn4", 385), ("Pool", "Turn4", 865),
         ("Cage", "Haunt", 365), ("Hall", "Cage", 460), ("Bones", "Cage", 365), ("Turn5", "Bones", 295), ("Turn5", "Webs", 195), ("Wash", "Turn5", 295), ("Nest", "Turn5", 195), ("Nest", "Moss", -35)]
EXIT = 560  # the way back to the town, in the south wall of the hall
# monsters: the loop each one walks, and the line its fights happen on
MONSTERS = [("Hall", [(446, 28), (526, 26), (528, 66), (448, 64)], ((460, 48), (520, 48))), ("Hall", [(594, 26), (674, 28), (672, 64), (596, 66)], ((600, 48), (660, 48))),
            ("Drain", [(790, 14), (850, 14), (850, 78), (790, 78)], ((800, 48), (840, 48))), ("Pool", [(843, 178), (887, 180), (885, 222), (845, 220)], ((859, 203), (871, 203))),
            ("Crypt", [(698, 268), (742, 270), (740, 312), (700, 310)], ((709, 293), (731, 293))), ("Haunt", [(563, 363), (607, 365), (605, 407), (565, 405)], ((579, 388), (591, 388))),
            ("Cage", [(423, 343), (467, 345), (465, 387), (425, 385)], ((439, 368), (451, 368))), ("Bones", [(273, 343), (317, 345), (315, 387), (275, 385)], ((289, 368), (301, 368))),
            ("Webs", [(358, 173), (402, 175), (400, 217), (360, 215)], ((374, 198), (386, 198))), ("Wash", [(273, 43), (317, 45), (315, 87), (275, 85)], ((289, 68), (301, 68))),
            ("Nest", [(-48, 158), (-14, 156), (-14, 232), (-46, 234)], ((-31, 195), (-20, 195))), ("Nest", [(38, 158), (76, 160), (74, 232), (40, 230)], ((40, 195), (61, 195))),
            ("Moss", [(-84, 326), (-36, 328), (-38, 372), (-82, 370)], ((-71, 350), (-49, 350)))]
# the way the water runs, from tunnel to tunnel
FLOWS = [[(460, 340), (460, 60), (500, 44), (560, 50), (640, 42), (700, 45), (790, 45), (826, 40)], [(620, 200), (620, 58)], [(620, 200), (820, 200), (862, 186)], [(585, 385), (865, 385), (865, 215)],
         [(720, 262), (720, 200)], [(720, 318), (720, 385)], [(560, 365), (490, 365), (440, 360), (400, 365), (320, 365)], [(295, 340), (295, 195), (100, 195), (15, 190)], [(400, 195), (295, 195), (295, 70), (312, 44)], [(-35, 330), (-35, 260), (-10, 215), (10, 192)]]
POOLS = [(445, 50, 14), (820, 42, 26), (866, 186, 19), (12, 190, 25), (313, 46, 15), (-60, 366, 15)]
SMALL = lambda n: n.startswith("Turn")

class put_list(list):
    def __call__(self, piece, x, y, z=0, yaw=0, size=1): assert piece in PIECES, piece; self.append((piece, (x, y, z), yaw, size if isinstance(size, tuple) else (size,) * 3))
put = put_list(); ground, floors, safe, walls, solid, lamps = [], [], [], [], {}, []
inside = lambda x, y, r, m=0: r[0] - m <= x <= r[1] + m and r[2] - m <= y <= r[3] + m

# ---------------------------------------------------------------- tunnels
OPEN = {n: {s: [] for s in "NSEW"} for n in ROOMS}; TUNNELS = []
for a, b, at in LINKS:
    A, B = ROOMS[a], ROOMS[b]
    if A[1] <= B[0]: r, along, sides = (A[1], B[0], at - HALF, at + HALF), "x", "EW"
    elif A[3] <= B[2]: r, along, sides = (at - HALF, at + HALF, A[3], B[2]), "y", "NS"
    else: raise ValueError((a, b))
    for R in (A, B): lo, hi = (R[2], R[3]) if along == "x" else (R[0], R[1]); assert lo <= at - HALF and hi >= at + HALF, (a, b, "the tunnel misses the room")
    OPEN[a][sides[0]].append(at); OPEN[b][sides[1]].append(at); TUNNELS.append(r); long = r[1] - r[0] if along == "x" else r[3] - r[2]; n = max(1, round(long / 20)); s = long / n / 20
    for i in range(n):
        t = (i + .5) * long / n; x, y = (r[0] + t, at) if along == "x" else (at, r[2] + t); put(rnd.choice(("Sewer_Tunnel", "Sewer_TunnelB")), x, y, 0, 90 if along == "x" else 0, (1, s, 1))
        if i % 2 == (0 if n < 3 else 1): w = 1 if i % 4 < 2 else -1; q = (x, y + w * HALF, 0 if w > 0 else 180) if along == "x" else (x + w * HALF, y, -90 if w > 0 else 90); lamps.append((q[0], q[1], q[2]))
    floors.append((*[r[k] for k in (0, 2, 1, 3)], -.2))
    for w in (-1, 1):
        q = (r[0], r[1], at + w * 15 - 5, at + w * 15 + 5) if along == "x" else (at + w * 15 - 5, at + w * 15 + 5, r[2], r[3]); safe.append(q)
        walls.append(((r[0], at + w * (HALF + .5)), (r[1], at + w * (HALF + .5))) if along == "x" else ((at + w * (HALF + .5), r[2]), (at + w * (HALF + .5), r[3])))
OPEN["Hall"]["S"].append(EXIT)
for i, p in enumerate(TUNNELS):  # nothing may overlap
    for q in TUNNELS[i + 1:] + list(ROOMS.values()): assert p[1] <= q[0] or q[1] <= p[0] or p[3] <= q[2] or q[3] <= p[2], (p, q)

# ---------------------------------------------------------------- rooms
def cuts(a, b, step): n = max(1, round((b - a) / step)); return [a + (b - a) * i / n for i in range(n + 1)]
noise = lambda x, y: math.sin(x * .061 + 1.3) * math.cos(y * .073 - .7) + .5 * math.sin(x * .13 + y * .11)
GREEN = {"Moss": -.35, "Nest": .55}  # lower is mossier
for name, (x0, x1, y0, y1) in ROOMS.items():
    G = Part("Sewer_Ground_" + name); xs, ys = cuts(x0 + SIDE, x1 - SIDE, 6), cuts(y0 + SIDE, y1 - SIDE, 6); bm = bmesh.new(); grid = {}
    for i, x in enumerate(xs):
        for j, y in enumerate(ys): e = i in (0, len(xs) - 1) or j in (0, len(ys) - 1); grid[i, j] = bm.verts.new((x + (0 if e else rnd.uniform(-.7, .7)), y + (0 if e else rnd.uniform(-.7, .7)), FLOOR))
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1): bm.faces.new([grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]])
    bm.normal_update(); G.add(bm, lambda c, n: "moss" if noise(c.x, c.y) > GREEN.get(name, .8) else "road", lambda p: .4, .16)
    for _ in range(round((x1 - x0) * (y1 - y0) / 420)): pieces.stain(G, (rnd.uniform(x0 + 16, x1 - 16), rnd.uniform(y0 + 16, y1 - 16), FLOOR), rnd.uniform(1.5, 4), rnd.uniform(1.5, 3.4), rnd.choice(("moss", "wood", "slime", "sandstone")), (0, 0, 1), rnd.uniform(.25, .6), .06)  # muck
    for _ in range(0 if SMALL(name) else round((x1 - x0) / 45)):  # drains
        gx, gy = rnd.uniform(x0 + 18, x1 - 18), rnd.uniform(y0 + 18, y1 - 18); box(G, (gx, gy, FLOOR), (6, 6, .16), "iron", lo=.3, hi=.5); [box(G, (gx - 2 + i, gy, FLOOR + .1), (.55, 4.6, .06), "dark") for i in range(5)]
    ring = [(x0, x1, y0, y0 + SIDE), (x0, x1, y1 - SIDE, y1), (x0, x0 + SIDE, y0 + SIDE, y1 - SIDE), (x1 - SIDE, x1, y0 + SIDE, y1 - SIDE)]; safe += ring; floors.append((x0, y0, x1, y1, -.2))
    def bridge(side, a, b):  # is this part of the sidewalk where water comes through?
        return any(a < at + 9.9 and b > at - 9.9 for at in OPEN[name][side] if not (name == "Hall" and side == "S"))
    for side, (a0, a1, b0, b1) in zip("SNWE", ring):
        flat = side in "SN"; lo, hi = (a0, a1) if flat else (b0, b1); marks = sorted({lo, hi, *[v for at in OPEN[name][side] for v in (at - 10, at + 10) if lo < v < hi]})
        for m0, m1 in zip(marks, marks[1:]):
            over = bridge(side, m0, m1); cs = cuts(m0, m1, 2.5 if over else 6)
            for c0, c1 in zip(cs, cs[1:]):
                if over: size, z, col, t = .7, UP - .35, "plank", rnd.uniform(.3, .5)
                else: size, z, col, t = UP + 1, UP / 2 - .5, "pave", rnd.uniform(.36, .54)
                edge = 1.3 if not over else 0; inner = {"S": (b0, b1 - edge), "N": (b0 + edge, b1), "W": (a0, a1 - edge), "E": (a0 + edge, a1)}[side]; ps = cuts(*inner, 10 if over else 4.6)
                for p0, p1 in zip(ps, ps[1:]):
                    w, d, x, y = c1 - c0 - .1, p1 - p0 - .1, (c0 + c1) / 2, (p0 + p1) / 2
                    box(G, (x, y, z) if flat else (y, x, z), (w, d, size) if flat else (d, w, size), col, lo=t, hi=t + .07, vary=.04)
            e = {"S": b1, "N": b0, "W": a1, "E": a0}[side]; k = -1 if side in "SW" else 1
            if over:  # beams under the planks
                for o in (1.2, 8.8): c = e + k * o; mid = (m0 + m1) / 2; box(G, (mid, c, UP - 1) if flat else (c, mid, UP - 1), (m1 - m0, .8, .7) if flat else (.8, m1 - m0, .7), "wood")
            else:
                for c0, c1 in zip(cuts(m0, m1, 10), cuts(m0, m1, 10)[1:]): c = e + k * .65; mid = (c0 + c1) / 2; box(G, (mid, c, UP / 2 - .42) if flat else (c, mid, UP / 2 - .42), (c1 - c0 - .1, 1.3, UP + 1.16) if flat else (1.3, c1 - c0 - .1, UP + 1.16), "sandstone", lo=.3, hi=.72)
    ground.append(G); solid[G.name] = "none"
    # walls, with an opening at every tunnel
    for side, (line, lo, hi, yaw) in {"N": (y1, x0, x1, 0), "S": (y0, x0, x1, 180), "E": (x1, y0, y1, -90), "W": (x0, y0, y1, 90)}.items():
        at_wall = lambda t: (t, line) if side in "NS" else (line, t); start = lo; out = .5 if side in "NE" else -.5
        for at in sorted(OPEN[name][side]) + [None]:
            end = at - HALF if at is not None else hi
            if end - start > .5:
                n = max(1, round((end - start) / 20)); w = (end - start) / n
                for i in range(n): put(rnd.choices(("Sewer_Wall", "Sewer_WallOoze", "Sewer_WallRust"), (3, 4 if name in ("Moss", "Wash", "Drain") else 2, 2 if not SMALL(name) else 0))[0], *at_wall(start + w * (i + .5)), 0, yaw, (w / 20, 1, 1))
                p, q = at_wall(start), at_wall(end); walls.append(((p[0], p[1] + out), (q[0], q[1] + out)) if side in "NS" else ((p[0] + out, p[1]), (q[0] + out, q[1])))
                if not SMALL(name):
                    k = max(1, round((end - start) / 50))
                    for i in range(k): lamps.append((*at_wall(start + (end - start) * (i + .5) / k), yaw))
            if at is not None: put("Sewer_Exit" if (name, side) == ("Hall", "S") else "Sewer_Portal", *at_wall(at), 0, yaw); start = at + HALF
    if not SMALL(name):
        for x, y in ((x0 + 1.6, y0 + 1.6), (x1 - 1.6, y0 + 1.6), (x0 + 1.6, y1 - 1.6), (x1 - 1.6, y1 - 1.6)): put("Sewer_Pillar", x, y)
    # roof: dark stone with heavy beams, and a shaft up to a grate in the street above
    R = Part("Sewer_Roof_" + name); cx, cy, h = (x0 + x1) / 2, (y0 + y1) / 2, 6 if SMALL(name) else 9; wells = [(cx, cy)] if x1 - x0 < 200 else [(cx - 70, cy), (cx + 70, cy)]
    for i, (p, q) in enumerate(((x0 - 2, wells[0][0] - h), *[(a[0] + h, b[0] - h) for a, b in zip(wells, wells[1:])], (wells[-1][0] + h, x1 + 2))): box(R, ((p + q) / 2, cy, HIGH + 1), (q - p, y1 - y0 + 4, 2), "stone", lo=.1, hi=.14)
    for wx, wy in wells:
        for s in (-1, 1): L = (y1 - y0 + 4) / 2 - h; box(R, (wx, wy + s * (h + L / 2), HIGH + 1), (2 * h, L, 2), "stone", lo=.1, hi=.14); box(R, (wx + s * (h + .7), wy, HIGH + 6), (1.4, 2 * h + 2.8, 14), "stone", lo=.2, hi=.6); box(R, (wx, wy + s * (h + .7), HIGH + 6), (2 * h, 1.4, 14), "stone", lo=.2, hi=.6)
        box(R, (wx, wy, HIGH + 13.4), (2 * h + 2, 2 * h + 2, .6), "foam", lo=.6, hi=.8)
        for i in range(5): o = h * (i - 2) / 2.5; box(R, (wx + o, wy, HIGH + 10), (.8, 2 * h, .8), "iron"); box(R, (wx, wy + o, HIGH + 10), (2 * h, .8, .8), "iron")
    if not SMALL(name):
        for along, a, b, c, d in (("x", x0, x1, y0, y1), ("y", y0, y1, x0, x1)):
            for v in cuts(a, b, 30)[1:-1]:
                mid = wells[0][0] if along == "x" else cy
                if any(abs(v - (w[0] if along == "x" else w[1])) < h for w in wells):
                    continue
                box(R, (v, (c + d) / 2, HIGH - .9) if along == "x" else ((c + d) / 2, v, HIGH - 1.1), (2.6, d - c, 2.2) if along == "x" else (d - c, 2.6, 1.8), "sandstone", lo=.08, hi=.2)
    ground.append(R); solid[R.name] = "Box"; ROOMS[name] = (x0, x1, y0, y1)
WELLS = [((x0 + x1) / 2 + o, (y0 + y1) / 2, 4 if SMALL(n) else 7) for n, (x0, x1, y0, y1) in ROOMS.items() for o in ((0,) if x1 - x0 < 200 else (-70, 70))]

# ---------------------------------------------------------------- water
in_tunnel = lambda x, y: any(inside(x, y, r, 11) for r in TUNNELS) or any(SMALL(n) and inside(x, y, r) for n, r in ROOMS.items())
streams = []
for k, line in enumerate(FLOWS):
    P = Part(f"Sewer_Stream{k + 1}"); z = WATER + .015 * k; pts = []
    for a, b in zip(line, line[1:]): n = max(1, round(math.dist(a, b) / 8)); pts += [V((*a, 0)).lerp(V((*b, 0)), i / n) for i in range(n)]
    pts.append(V((*line[-1], 0))); rows = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); s = V((d.y, -d.x, 0)); wide = in_tunnel(p.x, p.y); w = 10 if wide else 6.5 + 1.2 * math.sin(i * 1.7); j = 0 if wide else rnd.uniform(-.8, .8)
        rows.append([p + s * (w * t + (j if abs(t) == 1 else 0)) + V((0, 0, z)) for t in (-1, -.35 + rnd.uniform(-.3, .3), .35 + rnd.uniform(-.3, .3), 1)])
    bm = bmesh.new(); vs = [[bm.verts.new(p) for p in r] for r in rows]
    for a, b in zip(vs, vs[1:]):
        for i in range(3): bm.faces.new([a[i], a[i + 1], b[i + 1]]); bm.faces.new([a[i], b[i + 1], b[i]])
    bm.normal_update(); [f.normal_flip() for f in bm.faces if f.normal.z < 0]; edges = bm.copy(); edges.faces.ensure_lookup_table(); bm.faces.ensure_lookup_table()  # scum along both sides
    bmesh.ops.delete(bm, geom=[f for i, f in enumerate(bm.faces) if i // 2 % 3 != 1], context="FACES"); bmesh.ops.delete(edges, geom=[f for i, f in enumerate(edges.faces) if i // 2 % 3 == 1], context="FACES")
    P.add(bm, "slime", lambda p: .42, .12); P.add(edges, "slime", lambda p: .2, .1); ground.append(P); solid[P.name] = "none"; streams.append((P.name, [(*q, z) for q in line]))
P = Part("Sewer_Pools")
for k, (x, y, r) in enumerate(POOLS):
    for q, c, dz in ((1.14, "moss", .005), (1, "slime", .17)):
        bm = bmesh.new(); m = bm.verts.new((x, y, WATER + dz)); ring = [bm.verts.new((x + math.cos(a) * r * q * (1 + .1 * math.sin(3 * a + k)), y + math.sin(a) * r * q * (.86 + .08 * math.cos(2 * a)), WATER + dz)) for a in [2 * math.pi * i / 14 for i in range(14)]]
        for i in range(14): bm.faces.new((m, ring[i], ring[(i + 1) % 14]))
        bm.normal_update(); P.add(bm, c, lambda p: .5 if c == "slime" else .25, .1)
ground.append(P); solid[P.name] = "none"

# ---------------------------------------------------------------- what stands in the rooms
def corner(room, which, d=5):
    """A place on the floor in a corner of a room: SW, SE, NW or NE."""
    x0, x1, y0, y1 = ROOMS[room]; return (x0 + SIDE + d if "W" in which else x1 - SIDE - d), (y0 + SIDE + d if "S" in which else y1 - SIDE - d)
def web(room, which):
    x0, x1, y0, y1 = ROOMS[room]; put("Sewer_Web", x1 if "E" in which else x0, y1 if "N" in which else y0, 0, {"NE": 0, "NW": 90, "SW": 180, "SE": 270}[which])
def stuff(room, **what):
    for which, names in what.items():
        x, y = corner(room, which); sx, sy = (1 if "W" in which else -1), (1 if "S" in which else -1)
        for i, n in enumerate(names.split()): put(n, x + (i == 1) * 5 * sx, y + (i == 2) * 5 * sy, FLOOR if n != "Sewer_Coffin" else FLOOR + .1, rnd.uniform(0, 360) if n != "Sewer_Cage" else 0)
stuff("Hall", SE="Sewer_Drum Sewer_Trash", NE="Sewer_Rubble Sewer_Trash", NW="Sewer_Sludge", SW="Sewer_Trash Sewer_Drum Sewer_Bones")
stuff("Drain", SW="Sewer_Rubble Sewer_Bones", SE="Sewer_Sludge Sewer_Drum", NE="Sewer_Bones Sewer_Trash", NW="Sewer_Fungus Sewer_Sludge")
stuff("Pool", SW="Sewer_Fungus", NE="Sewer_Trash", NW="Sewer_Sludge", SE="Sewer_Drum"); stuff("Haunt", SW="Sewer_Bones", SE="Sewer_Rubble", NW="Sewer_Fungus", NE="Sewer_Bones")
stuff("Cage", NW="Sewer_Cage", SE="Sewer_Drum Sewer_Trash", NE="Sewer_Bones", SW="Sewer_Rubble"); stuff("Bones", NW="Sewer_Bones Sewer_Bones", NE="Sewer_Bones", SW="Sewer_Rubble", SE="Sewer_Bones Sewer_Fungus")
stuff("Webs", NE="Sewer_Eggs", SE="Sewer_Bones", NW="Sewer_Trash", SW="Sewer_Eggs"); stuff("Wash", SW="Sewer_Trash", NW="Sewer_Fungus", NE="Sewer_Drum Sewer_Trash", SE="Sewer_Sludge")
stuff("Nest", NE="Sewer_Eggs Sewer_Eggs", SE="Sewer_Eggs Sewer_Bones", SW="Sewer_Eggs Sewer_Eggs Sewer_Bones", NW="Sewer_Bones Sewer_Sludge")
stuff("Moss", SW="Sewer_Fungus Sewer_Fungus", NW="Sewer_Sludge Sewer_Fungus", NE="Sewer_Fungus Sewer_Bones", SE="Sewer_Trash Sewer_Fungus Sewer_Drum")
for n, (x0, x1, y0, y1) in ROOMS.items():  # ooze from the roof, near the walls so it never hides a fight
    for _ in range(0 if SMALL(n) else round((x1 - x0 + y1 - y0) / 30)): put("Sewer_Drip", rnd.uniform(x0 + 8, x1 - 8), rnd.choice((y0 + 14, y1 - rnd.uniform(8, 18))), HIGH, 30 * rnd.randrange(12), round(rnd.uniform(.7, 1.1), 1))
for x, y in ((686, 263), (754, 263), (686, 318), (754, 318)): put("Sewer_Coffin", x, y, FLOOR + .1, 0 if x < 720 else 180)
for r, c in (("Webs", "NE"), ("Webs", "NW"), ("Webs", "SE"), ("Nest", "NE"), ("Nest", "SE"), ("Nest", "SW"), ("Crypt", "NW"), ("Haunt", "NE"), ("Bones", "SW")): web(r, c)
for r, side, t in (("Hall", "W", 45), ("Drain", "E", 45), ("Pool", "E", 200), ("Wash", "E", 65), ("Nest", "W", 195), ("Drain", "N", 820)):  # pipes that pour water
    x0, x1, y0, y1 = ROOMS[r]; X, Y, yaw = {"W": (x0, t, 90), "E": (x1, t, -90), "N": (t, y1, 0)}[side]
    near = min((i for i, p in enumerate(put) if p[0].startswith("Sewer_Wall") and p[2] == yaw), key=lambda i: math.dist(put[i][1][:2], (X, Y))); assert math.dist(put[near][1][:2], (X, Y)) < 21, r; put[near] = ("Sewer_WallPipe", *put[near][1:])
    q = put[near][1]; lamps = [l for l in lamps if math.dist(l[:2], q[:2]) > 6]
for x, y, yaw in lamps: put("Sewer_Lamp", x, y, 0, yaw)

# ---------------------------------------------------------------- checks
safe.append((EXIT - 8, EXIT + 8, -34, 0)); walls += [((EXIT + s * 8.5, -34), (EXIT + s * 8.5, 0)) for s in (-1, 1)] + [((EXIT - 9, -33.5), (EXIT + 9, -33.5))]
walls += [((EXIT + s * 8, -.5), (EXIT + s * 20, -.5)) for s in (-1, 1)]
TRANSFER = (EXIT, -24, UP, 180)
reach, todo = {len(safe) - 1}, [len(safe) - 1]
while todo:
    p = safe[todo.pop()]
    for i, q in enumerate(safe):
        w, d = min(p[1], q[1]) - max(p[0], q[0]), min(p[3], q[3]) - max(p[2], q[2])
        if i not in reach and w >= 0 and d >= 0 and max(w, d) >= 6: reach.add(i); todo.append(i)
assert len(reach) == len(safe), "the sidewalks do not all connect"
for i, (room, loop, line) in enumerate(MONSTERS):
    x0, x1, y0, y1 = ROOMS[room]; f = (x0 + SIDE, x1 - SIDE, y0 + SIDE, y1 - SIDE)
    for x, y in line: assert f[0] <= x - 28.5 and x + 28.5 <= f[1] and f[2] <= y - 28.5 and y + 28.5 <= f[3], (room, "a fight does not fit"); assert y - 42 > y0 + 2.5, (room, "no room for the fight camera")
    for x, y in loop: assert inside(x, y, f, -8), (room, "a monster leaves the floor")
    for other in MONSTERS[i + 1:]: assert min(math.dist(a, b) for a in line for b in other[2]) >= 57, "fights touch"
    a, b = V(line[0]), V(line[1])
    for p, at, _, size in put:
        if p in ("Sewer_Tunnel", "Sewer_TunnelB", "Sewer_Web", "Sewer_Drip") or not inside(*at[:2], f): continue
        q = V(at[:2]); t = max(0, min(1, (q - a).dot(b - a) / (b - a).length_squared)); wide = max(PIECES[p].vertices, key=lambda v: v.co.xy.length).co.xy.length * size[0]; assert (q - a.lerp(b, t)).length > 28.5 + min(wide, 5) - 1, (room, p, "stands in a fight", (q - a.lerp(b, t)).length, wide)
print("MAP ok: rooms", len(ROOMS), "tunnels", len(TUNNELS), "monsters", len(MONSTERS), "sidewalks", len(safe), "lamps", len(lamps))

# ---------------------------------------------------------------- objects
sc = bpy.context.scene; sc.name = "Sewer"; cols = {}
for c in ("Ground", "Pieces", "Roofs"): cols[c] = bpy.data.collections.new(c); sc.collection.children.link(cols[c])
gobs = []
for P in ground: o = bpy.data.objects.new(P.name, P.mesh(mat)); cols["Roofs" if "Roof" in P.name else "Ground"].objects.link(o); gobs.append(o)
for p, at, yaw, size in put: o = bpy.data.objects.new(p, PIECES[p]); o.location = at; o.rotation_euler.z = math.radians(yaw); o.scale = size; cols["Pieces"].objects.link(o)
stock = bpy.data.scenes.new("New pieces"); sobs = []
for i, (n, me) in enumerate(PIECES.items()): o = bpy.data.objects.new(n + "_Piece", me); o.location = (i % 5 * 50, -(i // 5) * 50, 0); stock.collection.objects.link(o); sobs.append(o)
tri = {n: len(m.polygons) for n, m in PIECES.items()}
print("PIECES", {n: tri[n] for n in PIECES}); print("GROUND", {o.name: len(o.data.polygons) for o in gobs}); print("TOTAL", len(put), "pieces,", sum(tri[p[0]] for p in put) + sum(len(o.data.polygons) for o in gobs), "triangles")

# ---------------------------------------------------------------- the layout file for the game
def num(v): t = f"{v:.1f}".removesuffix(".0"); return "0" if t == "-0" else t
def bounds(vs): lo, hi = [min(v[k] for v in vs) for k in range(3)], [max(v[k] for v in vs) for k in range(3)]; return [round((a + b) / 2, 3) for a, b in zip(lo, hi)] + [round(b - a, 3) for a, b in zip(lo, hi)]
nums = lambda vs: "{ " + ", ".join(f"{v:g}" for v in vs) + " }"; many = lambda rows: "{ " + ", ".join(nums(r) for r in rows) + " }"
for n in PIECES: solid[n] = {"Sewer_Wall": "Box", "Sewer_WallOoze": "Box", "Sewer_WallRust": "Box", "Sewer_Drip": "none", "Sludge_Chip": "none", "Sludge_Bubble": "none", "Sewer_Trash": "Hull", "Sewer_Drum": "Hull", "Sewer_Sludge": "Hull", "Sewer_Pillar": "Box", "Sewer_Lamp": "none", "Sewer_Web": "none", "Sewer_Eggs": "Hull", "Sewer_Bones": "Hull", "Sewer_Coffin": "Hull", "Sewer_Cage": "Box", "Sewer_Rubble": "Hull", "Sewer_Fungus": "Hull"}.get(n, "PreciseConvexDecomposition")
out = ["-- Where everything in the sewer goes. Made by assets/sewer/build.py: change that and run it again, not this file.", "-- Numbers are Blender studs: x right, y forward, z up. World/Areas turns them into places in Roblox.", "return {", "\t-- each mesh: its middle and its size", "\tMeshes = {"]
out += [f"\t\t{n} = {nums(bounds([v.co for v in m.vertices]))}," for n, m in [*PIECES.items(), *[(o.name, o.data) for o in gobs]]]
out += ["\t},", "\t-- how solid each mesh is; none can be walked through", "\tSolid = {"] + [f'\t\t{k} = "{" ".join(n for n, s in solid.items() if s == k)}",' for k in sorted(set(solid.values()))] + ["\t},", "\tAreas = {", "\t\tSewer = {", "\t\t\tunderground = true,"]
out += ["\t\t\tground = { " + ", ".join(f'"{P.name}"' for P in ground) + " },", f'\t\t\ttransfers = {{ {{ to = "Town", {", ".join(f"{v:g}" for v in TRANSFER)} }} }},', "\t\t\t-- flat floors, from x, y to x, y, and a height", f"\t\t\tfloors = {many(floors)},", "\t\t\t-- the sidewalks, from x, y to x, y, and how high they are. Nobody can be attacked here.", f"\t\t\tsafeHeight = {UP},", f"\t\t\tsafe = {many([(a, c, b, d) for a, b, c, d in safe])},"]
out += ["\t\t\t-- invisible walls, from x, y to x, y", f"\t\t\twalls = {many([(*a, *b) for a, b in walls])},", "\t\t\t-- light falling through the grates: x, y, how wide", f"\t\t\tshafts = {many(WELLS)},", "\t\t\t-- the way each stream runs: x, y, z", "\t\t\tflows = {"] + [f"\t\t\t\t{n} = {many(f)}," for n, f in streams] + ["\t\t\t},"]
out += ["\t\t\t-- monsters: the loop each one walks, and the line its fights happen on", "\t\t\tmonsters = {"] + [f"\t\t\t\t{{ loop = {nums([v for p in l for v in p])}, fights = {nums([v for p in f for v in p])} }}," for _, l, f in MONSTERS] + ["\t\t\t},", "\t\t\t-- x y z yaw scale (or three scales: along, across, up)", "\t\t\tpieces = {"]; rows = {}
for p, at, yaw, size in put:
    f = [num(v) for v in at] + [str(round(yaw) % 360)] + ([f"{size[0]:g}"] if len(set(size)) == 1 else [f"{v:.4g}" for v in size])
    if f[-1] == "1" and len(f) == 5: f.pop()
    while len(f) > 2 and f[-1] == "0": f.pop()
    rows.setdefault(p, []).append(" ".join(f))
out += [f'\t\t\t\t{p} = "{",".join(r)}",' for p, r in rows.items()] + ["\t\t\t},", "\t\t},", "\t},", "}"]
open(os.path.join(OUT, "SewerLayout.luau"), "w", newline="\n").write("\n".join(out) + "\n")

# ---------------------------------------------------------------- exports
def export(scene, obs, name, home=False):
    bpy.context.window.scene = scene; bpy.ops.object.select_all(action="DESELECT"); old = [o.location.copy() for o in obs]
    for o in obs:
        o.select_set(True)
        if home: o.location = (0, 0, 0)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name), use_selection=True, export_format="GLB", use_active_scene=True)
    for o, l in zip(obs, old): o.location = l
export(stock, sobs, "Sewer_Pieces.glb", True); export(sc, gobs, "Sewer_Ground.glb")

# ---------------------------------------------------------------- pictures
bpy.context.window.scene = sc; sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sun.data.energy = 2.2; sun.rotation_euler = (.5, .3, 0); sc.collection.objects.link(sun); stock.collection.objects.link(sun)
w = bpy.data.worlds.new("Dark"); w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); sc.world = stock.world = w
for s in (sc, stock): s.render.engine = "BLENDER_EEVEE"; s.view_settings.view_transform = "Standard"; s.render.resolution_x, s.render.resolution_y = 1600, 900; c = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")); c.data.clip_end = 4000; s.collection.objects.link(c); s.camera = c
def shoot(s, file, at, to, fov=70, top=False):
    c = s.camera; c.data.angle = math.radians(fov); c.location = at; c.rotation_euler = (V(to) - V(at)).to_track_quat("-Z", "Y").to_euler(); cols["Roofs"].hide_render = top; sun.hide_render = not top
    for o in cols["Pieces"].objects:
        if o.data.name.startswith("Sewer_Tunnel"): o.hide_render = False
    bg.inputs[0].default_value = (.5, .6, .8, 1) if top else (.25, .32, .4, 1); bg.inputs[1].default_value = .8 if top else .5
    s.render.filepath = os.path.join(OUT, file + ".png"); bpy.ops.render.render(write_still=True, scene=s.name)
if "--pictures" in sys.argv:
    shoot(stock, "pieces", (100, -190, 120), (100, -55, 5), 60, True); shoot(sc, "above", (400, -260, 760), (400, 190, 0), 62, True)
    glow = bpy.data.lights.new("Lamp", "POINT"); glow.color = (.95, 1, .42); glow.energy = 9000; glow.shadow_soft_size = 1; glow.use_shadow = False
    for x, y, yaw in lamps: a = math.radians(yaw); o = bpy.data.objects.new("Glow", glow); o.location = (x + math.sin(a) * 4, y - math.cos(a) * 4, 9); sc.collection.objects.link(o)
    for f, at, to in (("in_hall", (540, 8, 9), (640, 60, 8)), ("in_tunnel", (460, 100, 8), (460, 300, 7)), ("in_crypt", (676, 250, 12), (745, 325, 4)), ("in_nest", (92, 150, 12), (-30, 215, 5)), ("in_moss", (-18, 306, 11), (-95, 380, 5)), ("fight", (585, 346, 22), (585, 379, 0))): shoot(sc, f, at, to, 75)
print("DONE")

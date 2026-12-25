# Builds the beach town and its two streets from the pieces in kit.py.
# Run: blender --background --factory-startup --python build.py -- <output folder> [--pictures]
# The town and each street are separate areas. Players travel between them through level transfers, so the areas never touch.
import bpy, bmesh, sys, os, math, random
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from mathutils import Vector as V
bpy.ops.wm.read_factory_settings(use_empty=True)
import kit
from kit import Part, box, blob, hull
OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1]); os.makedirs(OUT, exist_ok=True)
NAME, SEA, BEACH = "BeachTown", -17.5, -14
rnd = random.Random(3)
mat, tex = kit.make_material(OUT, NAME)
PIECES = {}
for p in kit.make_all(): PIECES[p.name] = p.mesh(mat)

# ---------------------------------------------------------------- helpers
class Area:
    def __init__(self, name): self.name, self.pieces, self.ground, self.transfers, self.routes, self.fights, self.floors, self.walls, self.road, self.height = name, [], [], [], [], [], [], [], [], lambda x, y: 0
    def put(self, piece, x, y, z=None, yaw=0, size=1):
        assert piece in PIECES, piece
        self.pieces.append((piece, (x, y, self.height(x, y) if z is None else z), yaw, size if isinstance(size, tuple) else (size,) * 3))
    def transfer(self, name, to, x, y, z, yaw, w=15, h=13, d=5): self.transfers.append(dict(name=name, to=to, position=(x, y, z), yaw=yaw, size=(w, d, h)))

def noise(x, y, s=1): return math.sin(x * .061 * s + 1.3) * math.cos(y * .053 * s - .7) + .5 * math.sin(x * .13 * s + y * .11 * s)
def cuts(a, b, step, fixed=()):
    """Grid lines from a to b that also pass exactly through the fixed values."""
    pts = sorted({a, b, *[f for f in fixed if a < f < b]}); out = [a]
    for p, q in zip(pts, pts[1:]): n = max(1, round((q - p) / step)); out += [p + (q - p) * (i + 1) / n for i in range(n)]
    return out
inside = lambda x, y, r: r[0] < x < r[1] and r[2] < y < r[3]
def far(x, y, rects): return min(math.hypot(max(r[0] - x, 0, x - r[1]), max(r[2] - y, 0, y - r[3])) for r in rects)

def sheet(area, name, xs, ys, height, color, tone, keep=lambda x, y: True, wobble=0, vary=.06, tiles=False):
    """A piece of ground from grid lines."""
    P = Part(name); bm = bmesh.new(); grid = {}
    def vert(i, j):
        if (i, j) not in grid:
            x, y = xs[i], ys[j]; edge = i in (0, len(xs) - 1) or j in (0, len(ys) - 1)
            if wobble and not edge: x += rnd.uniform(-wobble, wobble); y += rnd.uniform(-wobble, wobble)
            grid[i, j] = bm.verts.new((x, y, height(x, y)))
        return grid[i, j]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            if keep((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2):
                q = [vert(i, j), vert(i + 1, j), vert(i + 1, j + 1), vert(i, j + 1)]
                if tiles: bm.faces.new(q)
                elif (i + j) % 2: bm.faces.new(q[:3]); bm.faces.new([q[0], q[2], q[3]])
                else: bm.faces.new([q[0], q[1], q[3]]); bm.faces.new(q[1:])
    bm.normal_update(); P.add(bm, color, tone, vary); area.ground.append(P); return P

def paving(area, name, rect, color, step=5, z=0, tone=.6, keep=lambda x, y: True):
    x0, x1, y0, y1 = rect
    sheet(area, name, cuts(x0, x1, step), cuts(y0, y1, step), lambda x, y: z, color, lambda p: tone, keep, .45, .13, True)
    box(area.ground[-1], ((x0 + x1) / 2, (y0 + y1) / 2, z - 1), (x1 - x0, y1 - y0, 1.5), "stone")  # a thick base, so it is solid in Roblox

def sidewalk(area, name, rects):
    for k, (x0, x1, y0, y1) in enumerate(rects):  # raised slabs with a curb
        P = Part(f"{name}{k + 1}"); area.ground.append(P)
        for x, x2 in zip(cuts(x0, x1, 6), cuts(x0, x1, 6)[1:]):
            for y, y2 in zip(cuts(y0, y1, 6), cuts(y0, y1, 6)[1:]):
                t = rnd.uniform(.4, .65); box(P, ((x + x2) / 2, (y + y2) / 2, -.2), (x2 - x - .08, y2 - y - .08, 1.6), "pave", 0, lo=t, hi=t + .06, vary=.02, top=.985)

def land(area, bounds, paved, flat=25, high=34, floor=None):
    """Grass that rises into hills away from the paved ground, so players cannot see past the edge."""
    x0, x1, y0, y1 = bounds
    def h(x, y):
        d = far(x, y, paved); t = max(0, min(1, (d - flat) / 75)); t = t * t * (3 - 2 * t)
        if floor is not None: t *= max(0, min(1, (y - floor) / 45))
        return -.12 + t * (high + 9 * noise(x, y, .8)) + (min(1, d / 12) * .35 * noise(x, y, 3) if d > 1 else 0)
    area.height = h
    xs = cuts(x0, x1, 13, [r[i] for r in paved for i in (0, 1)]); ys = cuts(y0, y1, 13, [r[i] for r in paved for i in (2, 3)])
    sheet(area, area.name.replace(' ', '') + "_Grass", xs, ys, h, "grass", lambda p: .32 + .012 * p.z + .1 * noise(p.x, p.y, 2), lambda x, y: not any(inside(x, y, r) for r in paved), 0, .08)

def trees(area, bounds, paved, count, near=30):
    done = []
    for _ in range(count * 30):
        x, y = rnd.uniform(bounds[0] + 8, bounds[1] - 8), rnd.uniform(bounds[2] + 8, bounds[3] - 8)
        if far(x, y, paved) < near or any(math.hypot(x - a, y - b) < 13 for a, b in done): continue
        done.append((x, y)); area.put("Tree", x, y, area.height(x, y) - .6, rnd.uniform(0, 360), rnd.uniform(.85, 1.45))
        if len(done) >= count: break

WIDTH = {n: 24 for n in ("House_Coral", "House_Aqua", "Cottage")}; WIDTH.update(House_Cream=22, House_Tall=21, House_Tall_White=21, Shop_Fish=29, Shop_Crystal=29, Inn=39, Hall=40)
WIDTH.update(House_Coral=26, House_Aqua=26)
def row(area, start, end, names, yaw, line, z=.6, fill=("Bush", "Barrel", "Crate")):
    """Buildings side by side along a street, sharing the spare room between them."""
    total, use = abs(end - start), []; i = 0
    while sum(WIDTH[n] for n in use) + WIDTH[names[i % len(names)]] <= total: use.append(names[i % len(names)]); i += 1
    gap = (total - sum(WIDTH[n] for n in use)) / len(use); at = start; way = 1 if end > start else -1
    r = math.radians(yaw); back = V((-math.sin(r), math.cos(r), 0))
    for n in use:
        at += way * (WIDTH[n] + gap) / 2; c = (at, line) if yaw in (0, 180) else (line, at)
        area.put(n, *c, z, yaw); at += way * (WIDTH[n] + gap) / 2
        if gap > 2 and n != use[-1]: q = V(((at, line) if yaw in (0, 180) else (line, at)) + (0,)) + back * 4; area.put(rnd.choice(fill), q.x, q.y, 0, rnd.uniform(0, 360), min(1.3, gap / 4 + .5))

REPEAT = 240  # the sea repeats every this many studs along x, so it can drift forever in the game. The Motion script uses it too.
def sea(area, bounds):
    """A sheet of water. The game shows two of them drifting past each other, so the higher one makes the waves."""
    x0, x1, y0, y1 = bounds; n, m = round((x1 - x0) / 24), round((y1 - y0) / 24)
    for _ in range(2 * (n - 1) * (m - 1)): rnd.random()  # the sea used to take these. This keeps everything after it in place.
    for _ in range(2 * n * m): kit.rnd.random()
    own = random.Random(5); cols = REPEAT // 24; start = math.floor((x0 - REPEAT / 2) / 24); end = math.ceil((x1 + REPEAT / 2) / 24); ys = cuts(y0, y1, 24)
    bend = [[(own.uniform(-6, 6), own.uniform(-6, 6), own.uniform(-.75, .75)) for _ in ys] for _ in range(cols)]; tones = [[own.uniform(-.07, .07) for _ in range(2 * len(ys))] for _ in range(cols)]
    P = Part(area.name.replace(" ", "") + "_Sea"); grid = {}
    for i in range(start, end + 1):
        for j, y in enumerate(ys): dx, dy, z = bend[i % cols][j]; grid[i, j] = len(P.v); P.v.append(V((i * 24 + dx, y + dy, SEA + z)))
    for i in range(start, end):
        for j in range(len(ys) - 1):
            q = [grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]]
            for k, t in enumerate(([q[0], q[1], q[2]], [q[0], q[2], q[3]]) if (i + j) % 2 else ([q[0], q[1], q[3]], [q[1], q[2], q[3]])):
                P.f.append(t); P.uv.append([(kit.COLUMN["sea"], min(.98, max(.02, .55 + .28 * (P.v[v].z - SEA) + max(-.35, min(.2, (P.v[v].y + 170) / 600)) + tones[i % cols][2 * j + k]))) for v in t])
    area.ground.append(P)

# ================================================================ the town
town = Area("Town"); PLAZA = (-95, 95, -70, 80); BOUNDS = (-225, 225, -70, 235)
GROUNDS = [PLAZA, (-11.8, 11.8, 80, 111), (95, 126, -6.8, 16.8)]  # the plaza and the two passages
land(town, BOUNDS, GROUNDS, floor=-70)
def plaza_color(c, n):
    r = math.hypot(c.x, c.y - 5)
    if 20 < r < 25 or 42 < r < 46: return "sandstone"
    if abs(c.x) > 88 or c.y > 73 or c.y < -63: return "stone" if (abs(c.x) > 91 or c.y > 76 or c.y < -66) else "sandstone"
    return "pave" if abs(c.x) < 8 or abs(c.y - 5) < 8 or r < 20 else "road"
paving(town, "Town_Plaza", PLAZA, plaza_color)
# gateways to the streets, and the buildings around the plaza
town.put("Gateway_Sea", 95, 5, 0, -90); town.transfer("To Street 1", "Street 1", 95 + 19, 5, 0, -90)
town.put("Gateway_Moss", 0, 80, 0, 0); town.transfer("To Street 2", "Street 2", 0, 80 + 19, 0, 0)
town.put("Hall", -46, 86, 0); town.put("House_Coral", -80, 81, 0); town.put("Inn", 46, 81, 0); town.put("House_Tall_White", 78, 81, 0)
for n, y in (("House_Cream", 60), ("Shop_Crystal", 33), ("House_Tall", 6), ("House_Aqua", -20), ("Shop_Fish", -49)): town.put(n, -96, y, 0, 90)
for n, y in (("House_Aqua", 62), ("House_Cream", 37), ("Cottage", -28), ("House_Coral", -54)): town.put(n, 96, y, 0, -90)
for x, y, yaw in ((-97, 80, 45), (97, 82, -45), (-66, 88, 0), (22.5, 86, 0), (-22.5, 86, 0), (66.5, 86, 0)): town.put("Bush", x, y, 0, yaw, 1.4)
# plaza life
town.put("Fountain", 0, 5, 0)
for i in range(8):
    a = math.radians(22.5 + 45 * i); x, y = math.cos(a) * 33, 5 + math.sin(a) * 33
    town.put("Lamp" if i % 2 else "Planter", x, y, 0, math.degrees(a) - 90)
for a in (45, 135, 225, 315): q = math.radians(a); town.put("Bench", math.cos(q) * 22, 5 + math.sin(q) * 22, 0, a + 90)
for x, y, yaw in ((-52, -34, 160), (-68, -20, 110), (54, -36, 200)): town.put("Stall", x, y, 0, yaw)
town.put("Cart", 66, -22, 0, 35); town.put("Signpost", 22, -52, 0); town.put("Flags", -58, 52, 0, 0); town.put("Flags", 58, 52, 0, 0)
for x, y, p in ((-84, -58, "Palm_Tall"), (-30, -58, "Palm_Short"), (32, -57, "Palm_Tall"), (84, -58, "Palm_Short"), (-86, 72, "Palm_Tall"), (86, 74, "Palm_Tall"), (24, 66, "Palm_Short"), (-24, 66, "Palm_Tall")): town.put(p, x, y, 0, rnd.uniform(0, 360)); town.put("Flowers", x + 2.4, y - 1.5, 0); town.put("Grass", x - 2, y + 1.6, 0)
for x, y, p in ((-86, -38, "Barrel"), (-83, -35, "Barrel"), (-86, -33.5, "Crate"), (86, -40, "Crate"), (85, -44, "Barrel"), (30, 72, "Barrel"), (64, 74, "Crate"), (86, 48, "Planter"), (-86, 47, "Planter"), (-86, 19, "Planter")): town.put(p, x, y, 0, 90 if p == "Planter" else rnd.uniform(0, 90))
# sea wall, stairs and the sewer entrance
SEWER = -55
town.put("SewerEntrance", SEWER, -70, 0); town.transfer("To the sewer", "Sewer", SEWER, -70 + 27, BEACH, 0, 15, 10)
town.put("Stairs", 0, -70, 0)
for x in [-85 - 20 * i for i in range(8)] + [-25] + [25 + 20 * i for i in range(11)]: town.put("SeaWall", x, -70, 0)
for i in range(10):
    for s in (-1, 1): town.put("Railing", s * (20 + 10 * i) , -68.6, 0)
# the beach
def beach(x, y):
    t = max(0, min(1, (-92 - y) / 100)); return BEACH - 9 * t * t * (3 - 2 * t) - max(0, -192 - y) * .06 + (.5 * noise(x, y, 2.2) * min(1, max(0, -80 - y) / 25))
sheet(town, "Town_Beach", cuts(-225, 225, 12), cuts(-300, -70, 11), beach, lambda c, n: "wetsand" if c.z < -16.6 else "sand", lambda p: .55 + .05 * noise(p.x, p.y, 3), wobble=2.2, vary=.07)
sea(town, (-520, 520, -640, -118))
FOAM = [Part("Town_Foam1"), Part("Town_Foam2")]  # two lines of foam that roll in where the water meets the sand
def shore(x):
    lo, hi = -230, -90
    for _ in range(30): m = (lo + hi) / 2; lo, hi = (m, hi) if beach(x, m) < SEA + .1 else (lo, m)
    return lo
xs = cuts(-222, 222, 7)
for i, (a, b) in enumerate(zip(xs, xs[1:])):
    for k, w in ((0, 3.4), (9, 1.6)):
        if k and i % 3 == 0: continue
        ya, yb = shore(a) - k, shore(b) - k; wa, wb = [w * (1 + .5 * math.sin(t * .8)) for t in (i, i + 1)]; z = SEA + .5
        FOAM[1 if k else 0].add(hull([(a, ya + wa / 2, z), (b, yb + wb / 2, z), (a, ya - wa / 2, z - .1), (b, yb - wb / 2, z - .1), (a, ya, z + .2), (b, yb, z + .2)], .5), "foam", lambda p: .7, .1)
# green water running from the sewer to the sea
P = Part("Town_Slime"); town.flow = [(SEWER, -34, BEACH + .05), (SEWER, -72, BEACH + .05)]  # the way it runs, for the Motion script
y = -74
while y > shore(SEWER) - 6:
    x = SEWER + 5 * math.sin((y + 74) * .05); x2 = SEWER + 5 * math.sin((y + 68) * .05); z, z2 = beach(x, y) + .3, beach(x2, y - 6) + .3
    x2 = SEWER + 5 * math.sin((y - 6 + 74) * .05); w = 2.7 + .4 * math.sin(y)
    town.flow += [(x, y, z)]
    P.add(hull([(x - w, y, z), (x + w, y, z), (x2 - w, y - 6.2, z2), (x2 + w, y - 6.2, z2), (x, y, z - 1), (x2, y - 6, z2 - 1)], .5), "slime", lambda p: .6, .08)
    if int(-y) % 4 < 3:
        for s in (-1, 1): town.put("Rock_Small", x + s * (w + 1.6), y + rnd.uniform(-2, 2), beach(x, y) - .4, rnd.uniform(0, 360), rnd.uniform(.5, .9))
    y -= 6
town.ground += [*FOAM, P]
for i in range(11): town.put("Pier", 0, -106 - 12 * i, BEACH + .3)
for x, y, yaw in ((13, -206, 6), (-14, -186, 178)): town.put("Sailboat" if x > 0 else "Rowboat", x + (5 if x > 0 else 0), y, SEA - .6, yaw)
town.put("Lamp", 7, -228, BEACH + .3, 180); town.put("Barrel", -5.5, -231, BEACH + .3); town.put("Crate", -5, -226, BEACH + .3, 20)
for x, y, yaw in ((60, -112, 20), (92, -104, -15), (-118, -110, 10)):
    town.put("Umbrella", x, y, None, yaw); z = beach(x, y); town.pieces[-1] = ("Umbrella", (x, y, z), yaw, (1, 1, 1))
    for s in (-1, 1): town.put("BeachChair", x + s * 4, y - 2, beach(x + s * 4, y - 2) + .1, 180 + s * 8)
for p, x, y, yaw, s in (("Rowboat", 32, -126, 70, 1), ("Rowboat", -92, -128, -40, 1), ("Sandcastle", 74, -121, 0, 1), ("Driftwood", -28, -122, 25, 1), ("Driftwood", 118, -118, -30, 1.2), ("NetRack", -24, -88, 0, 1), ("Anchor", 24, -86, -20, 1.2), ("Shell", 48, -124, 40, 1), ("Shell", -78, -126, 200, 1.2), ("Shell", 20, -120, 90, .8), ("Barrel", -32, -84, 0, 1), ("Crate", -16, -96, 30, 1), ("Signpost", -32, -96, 90, 1), ("CrystalRock", -82, -86, 0, 1)): town.put(p, x, y, beach(x, y) - (.1 if p != "Anchor" else .4), yaw, s)
for x, y, p, s in ((-120, -84, "Palm_Tall", 1), (-138, -92, "Palm_Short", 1.1), (48, -84, "Palm_Short", 1), (104, -85, "Palm_Tall", 1.1), (118, -90, "Palm_Short", 1), (-158, -88, "Palm_Tall", 1.15), (160, -90, "Palm_Tall", 1.1)): town.put(p, x, y, beach(x, y) - .4, rnd.uniform(0, 360), s); town.put("Grass", x + 2, y + 1, beach(x + 2, y + 1), 0, 1.2)
for x, y in ((60, -205), (-60, -215), (30, -260), (-20, -270)): town.put("Buoy", x, y, SEA, 0, 1.2)
# the lighthouse on its rock
P = Part("Town_LighthouseRock"); LX, LY = 142, -168
for c, r, col in (((LX, LY, -17), (31, 27, 9), "stone"), ((LX, LY, -9.4), (25, 21.5, 2.2), "grass"), ((LX - 22, LY + 16, -17), (13, 11, 5), "stone")): blob(P, c, r, col, 46, .07, .1, .8, 9)
town.ground.append(P); town.put("Lighthouse", LX, LY, -8, -35, .95); town.put("Lighthouse_Lamp", LX, LY, -8, -35, .95)
for i, (x, y) in enumerate(((LX - 29, LY + 24), (LX - 24, LY + 18.5), (LX - 19, LY + 13.5))): town.put("Rock_Small", x, y, -17.4 + i * 2.2, 30 * i, (1.7, 1.7, 1.5))
for x, y, s in ((LX + 26, LY - 16, 1.2), (LX - 20, LY - 22, 1), (LX + 8, LY - 28, .9)): town.put("Rock_Big", x, y, SEA - 1, rnd.uniform(0, 360), s)
town.put("Bush", LX + 14, LY + 7, -8); town.put("Flowers", LX - 4, LY - 17, -7.8)
# cliffs that close the beach at both ends, and rocks out at sea
for s in (-1, 1):
    for i in range(7): town.put("Rock_Tall", s * (206 + 5 * (i % 2)), -76 - 20 * i, -20, rnd.uniform(0, 360), rnd.uniform(1.4, 2) - .1 * i)
for x, y, s in ((-150, -250, 1.5), (-120, -300, 1), (90, -330, 1.7), (190, -290, 1.3)): town.put("Rock_Tall", x, y, SEA - 3, rnd.uniform(0, 360), s)
trees(town, BOUNDS, GROUNDS, 75)
for s in (-1, 1):
    for i in range(5): town.put("Tree", s * (126 + 19 * i), -52 + 6 * (i % 2), None, 70 * i, 1 + .08 * i); town.put("Bush", s * (120 + 17 * i), -63, None, 50 * i, 1.4)

# ================================================================ the streets
# The road is 58 wide because a fight circle is 57 across. Nothing stands on the road.
ROAD, WALK = 29, 12; E = ROAD + WALK
def ends(area, x, y, yaw, w=E):
    """Walls beside a gateway, closing the end of a street."""
    r = math.radians(yaw); side = V((math.cos(r), math.sin(r), 0))
    for s in (-1, 1): q = V((x, y, 0)) + side * s * (20 + (w - 20) / 2); area.put("TownWall", q.x, q.y, 0, yaw, ((w - 19) / 24, 1, 1.15))
def endgate(area, x, y, yaw):
    r = math.radians(yaw); side = V((math.cos(r), math.sin(r), 0)); area.put("EndGate", x, y, 0, yaw)
    for s in (-1, 1): q = V((x, y, 0)) + side * s * (15 + (E - 15) / 2); area.put("TownWall", q.x, q.y, 0, yaw, ((E - 14) / 24, 1, 1.15))

one = Area("Street 1"); L = 330; one.road = [(0, L, -ROAD, ROAD)]; paved = [(0, L, -E, E), (-31, 0, -11.8, 11.8)]
B1 = (-120, L + 120, -E, 190); land(one, B1, paved, floor=-E)
paving(one, "Street1_Road", (0, L, -ROAD, ROAD), lambda c, n: "sandstone" if abs(abs(c.y) - 26.5) < 2.4 else ("wetsand" if noise(c.x, c.y, 1.3) > 1.12 else "road"))
sidewalk(one, "Street1_Sidewalk", [(0, L, ROAD, E), (0, L, -E, -ROAD)])
one.put("Gateway_Sea", 0, 0, 0, 90); ends(one, 0, 0, 90); one.transfer("To the town", "Town", -19, 0, 0, 90); endgate(one, L, 0, -90)
row(one, 5, L - 5, ["Shop_Fish", "House_Tall", "House_Coral", "Cottage", "House_Tall_White", "House_Aqua", "Inn", "House_Cream", "House_Tall", "Shop_Crystal", "Cottage", "House_Coral", "House_Tall_White"], 0, E)
for i in range(29): one.put("SeaWall", -115 + 20 * i, -E, 0)
DOCK = 165
for i in range(33):
    if abs(5 + 10 * i - DOCK) > 9: one.put("Railing", 5 + 10 * i, -E + 1.4, .6)
for i in range(5): one.put("Pier", DOCK, -E - 7 - 12 * i, .3, 0, (1, 1, 1.45))
sea(one, (-420, L + 420, -520, -E + 1))
for x, y, p, yaw in ((DOCK + 16, -86, "Sailboat", 10), (DOCK - 14, -74, "Rowboat", 175), (60, -92, "Sailboat", -70), (255, -80, "Rowboat", 60), (285, -120, "Sailboat", 100)): one.put(p, x, y, SEA - .6, yaw)
for x, y in ((30, -120), (120, -150), (230, -140), (310, -100)): one.put("Buoy", x, y, SEA, 0, 1.2)
for x, y, s in ((-30, -70, 1.4), (-70, -95, 1.8), (L + 30, -72, 1.5), (L + 75, -100, 1.9), (110, -230, 1.6), (40, -260, 1.1), (270, -250, 1.8)): one.put("Rock_Tall", x, y, SEA - 3, rnd.uniform(0, 360), s)
for i in range(8): one.put("Lamp", 22 + 41 * i, ROAD + 2, .6, 0); one.put("Lamp", 42 + 38 * i, -ROAD - 2.2, .6, 180)
for x, p, yaw in ((14, "NetRack", 0), (30, "Barrel", 0), (33.5, "Barrel", 0), (32, "Crate", 20), (64, "Bench", 180), (90, "Anchor", 0), (100, "Crate", 0), (103.5, "Crate", 30), (124, "Bench", 180), (145, "Barrel", 0), (148.5, "Crate", 15), (190, "NetRack", 0), (212, "Bench", 180), (238, "Barrel", 0), (242, "Barrel", 0), (262, "Stall", 180), (290, "Bench", 180), (312, "Crate", 40), (316, "Barrel", 0)): one.put(p, x, -E + (6.5 if p != "Stall" else 6), .6, yaw)
for x, p in ((48, "Barrel"), (86, "Crate"), (128, "Planter"), (180, "Barrel"), (222, "Planter"), (268, "Crate"), (300, "Planter")): one.put(p, x, E - 3.2, .6, 0)
one.routes = [[(35, 12), (100, 14), (105, -12), (40, -14)], [(130, 14), (205, 12), (200, -14), (135, -12)], [(230, 12), (298, 14), (295, -13), (235, -14)]]
trees(one, B1, paved, 70, 34)

two = Area("Street 2"); A, C = 171, 229; END = 270  # an L: north, then east
two.road = [(-ROAD, ROAD, 0, C), (ROAD, END, A, C)]
YARD = A - WALK - 7  # room for the fight camera, which looks from this side
paved2 = [(-E, E, 0, YARD), (-E, END, YARD, C + WALK), (-11.8, 11.8, -31, 0)]
B2 = (-150, END + 110, -110, 350); land(two, B2, paved2)
def old_road(c, n): return "moss" if noise(c.x, c.y, 1.4) > 1.12 else ("grass" if noise(c.x, c.y, 1.4) > .98 else "road")
paving(two, "Street2_RoadA", two.road[0], old_road); paving(two, "Street2_RoadB", two.road[1], old_road)
sidewalk(two, "Street2_Sidewalk", [(-E, -ROAD, 0, C + WALK), (ROAD, E, 0, YARD), (ROAD, END, YARD, A), (-ROAD, END, C, C + WALK)])
two.put("Gateway_Moss", 0, 0, 0, 180); ends(two, 0, 0, 180); two.transfer("To the town", "Town", 0, -19, 0, 180); endgate(two, END, 200, -90)
names2 = ["Cottage", "House_Tall", "House_Aqua", "House_Cream", "Shop_Crystal", "House_Tall_White", "House_Coral"]; soft = ("Bush", "CrystalRock", "Bush")
row(two, 5, C + 8, names2, 90, -E, fill=soft); row(two, 5, YARD - 2, names2[3:] + names2[:3], -90, E, fill=soft)
row(two, -E + 6, END - 5, ["House_Tall_White", "Cottage", "Inn", "House_Aqua", "House_Tall", "House_Cream", "House_Coral"], 0, C + WALK, fill=soft); row(two, E + 26, END - 5, names2[2:], 180, YARD, fill=soft)
for i in range(5): two.put("Lamp", -ROAD - 2, 24 + 44 * i, .6, 90); two.put("Lamp", ROAD + 2, 20 + 40 * i, .6, -90) if i < 4 else None
for i in range(5): two.put("Lamp", 60 + 46 * i, A - 2, .6, 180); two.put("Lamp", 20 + 50 * i, C + 2, .6, 0)
for i, (x, y) in enumerate(((-34, 12), (-34, 58), (-34, 104), (-34, 150), (-34, 214), (35, 38), (35, 82), (35, 128), (44, 234), (92, 235), (145, 234), (198, 235), (250, 234), (84, 164), (130, 163), (176, 164), (224, 163), (258, 164))):
    p = ("CrystalRock", "Bush", "Rock_Small", "Planter", "CrystalRock", "Barrel")[i % 6]; two.put(p, x, y, .5, (90 if abs(x) < 40 else 0) if p == "Planter" else rnd.uniform(0, 360), .9)
    two.put("Grass", x + 2.6, y + 2.2, .5, 40 * i, 1.2); two.put("Flowers", x - 2.4, y - 2.4, .5, 0) if i % 2 else None
two.routes = [[(-13, 40), (12, 45), (13, 105), (-12, 100)], [(-14, 135), (12, 140), (60, 187), (55, 213), (-12, 212)], [(95, 188), (170, 187), (168, 213), (98, 212)], [(200, 187), (245, 188), (243, 213), (202, 212)]]
trees(two, B2, paved2, 85, 34)
AREAS = [town, one, two]
# Each monster fights somewhere on its own line, so a fight circle always fits on the road and two fights never touch.
one.fights = [((35, 0), (85, 0)), ((143, 0), (193, 0)), ((251, 0), (296, 0))]
two.fights = [((0, 45), (0, 85)), ((0, 143), (0, 180)), ((100, 200), (150, 200)), ((208, 200), (241, 200))]
# Flat floors just under the ground, since the grass has no solid shape in Roblox. The piers
# get one too, with its height, so nobody trips on the gaps between planks.
town.floors = [(-106, -70, 106, 92), (-8, -232, 8, -100, -13.6)]; one.floors = [(0, -42, L, 48), (157, -102, 173, -42, .4)]; two.floors = [(-48, 0, 48, 248), (48, 145, END, 248)]
# Invisible walls: from, to. They run through the middle of the buildings and around the passages.
def fence(area, *points): area.walls += list(zip(points, points[1:]))
fence(town, (-125, -70), (-106, -70), (-106, 92), (-12.5, 92), (-12.5, 111), (12.5, 111), (12.5, 92), (106, 92), (106, 17.5), (126, 17.5), (126, -7.5), (106, -7.5), (106, -70), (125, -70))
fence(town, (-195, -70), (-195, -160), (-9, -160), (-9, -232), (9, -232), (9, -160), (195, -160), (195, -70)); fence(town, (-195, -70), (-125, -70)); fence(town, (125, -70), (195, -70))
fence(one, (-31, -12.5), (0, -12.5), (0, -42), (DOCK - 9, -42), (DOCK - 9, -103), (DOCK + 9, -103), (DOCK + 9, -42), (L, -42), (L, 48), (0, 48), (0, 12.5), (-31, 12.5), (-31, -12.5))
fence(two, (-12.5, -31), (-12.5, 0), (-48, 0), (-48, C + 19), (END, C + 19), (END, YARD - 7), (48, YARD - 7), (48, 0), (12.5, 0), (12.5, -31), (-12.5, -31))

# ---------------------------------------------------------------- checks
for a in AREAS:
    for p, (x, y, z), _, _ in a.pieces: assert not any(inside(x, y, (r[0] + .1, r[1] - .1, r[2] + .1, r[3] - .1)) for r in a.road), f"{p} stands on the road in {a.name}"
    for i, (p, q) in enumerate(a.fights):
        for x, y in (p, q): assert all(any(inside(x + 28.5 * math.cos(k), y + 28.5 * math.sin(k), (r[0] - .1, r[1] + .1, r[2], r[3])) for r in a.road) for k in range(63)), (a.name, "a fight does not fit", x, y)
        for u, v in a.fights[i + 1:]: assert min(math.dist(m, n) for m in (p, q) for n in (u, v)) >= 57, (a.name, "fights touch")
    for loop in a.routes:
        for x, y in loop: assert any(inside(x, y, (r[0] - 20, r[1] + 20, r[2] + 10, r[3] - 10)) or inside(x, y, r) for r in a.road), (a.name, x, y)

# ---------------------------------------------------------------- objects: one scene for each area, and one with every piece
def scene_for(name): return bpy.data.scenes.new(name)
bpy.context.scene.name = "old"; scenes = {}; ground = []
for i, a in enumerate(AREAS):
    sc = scenes[a.name] = scene_for(f"{i + 1} {a.name}"); cols = {}
    for c in ("Ground", "Pieces", "Level transfers", "Monster routes"): cols[c] = bpy.data.collections.new(f"{a.name} {c}"); sc.collection.children.link(cols[c])
    for P in a.ground: ob = bpy.data.objects.new(P.name, P.mesh(mat)); cols["Ground"].objects.link(ob); ground.append(ob)
    for p, at, yaw, size in a.pieces: ob = bpy.data.objects.new(p, PIECES[p]); ob.location = at; ob.rotation_euler.z = math.radians(yaw); ob.scale = size; cols["Pieces"].objects.link(ob)
    for t in a.transfers:
        ob = bpy.data.objects.new(t["name"], None); ob.empty_display_type = "CUBE"; ob.empty_display_size = .5; ob.location = V(t["position"]) + V((0, 0, t["size"][2] / 2)); ob.scale = t["size"]; ob.rotation_euler.z = math.radians(t["yaw"]); cols["Level transfers"].objects.link(ob)
    for k, loop in enumerate(a.routes):
        cu = bpy.data.curves.new(f"Route {k + 1}", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("POLY"); sp.points.add(len(loop) - 1); sp.use_cyclic_u = True
        for pt, (x, y) in zip(sp.points, loop): pt.co = (x, y, 1, 1)
        cols["Monster routes"].objects.link(bpy.data.objects.new(f"{a.name} route {k + 1}", cu))
sc = scenes["Pieces"] = scene_for("4 Pieces"); x = y = deep = 0; stock = []
for n, me in PIECES.items():
    ob = bpy.data.objects.new(n + "_Piece", me); w, d = ob.dimensions.x, ob.dimensions.y
    if x + w > 260: x, y, deep = 0, y - deep - 12, 0
    ob.location = (x + w / 2, y, 0); x += w + 8; deep = max(deep, d); sc.collection.objects.link(ob); stock.append(ob)
bpy.data.scenes.remove(bpy.data.scenes["old"])

def walk_check(a):
    """Walks a 5-stud player from 40 studs in front of every transfer into it: no walls, no low roof, no big steps."""
    sc = scenes[a.name]; bpy.context.window.scene = sc; dg = bpy.context.evaluated_depsgraph_get()
    for t in a.transfers:
        r = math.radians(t["yaw"]); ahead, side = V((-math.sin(r), math.cos(r), 0)), V((math.cos(r), math.sin(r), 0)); goal = V(t["position"])
        for lane in (-4.5, 0, 4.5):
            last = None
            for k in range(41):
                p = goal + side * lane - ahead * (40 - k); hit, at, *_ = sc.ray_cast(dg, p + V((0, 0, 6)), (0, 0, -1), distance=12)
                assert hit, (a.name, t["name"], "no floor", lane, k)
                assert last is None or abs(at.z - last.z) < 2, (a.name, t["name"], "step", lane, k, at.z, last.z)
                assert not sc.ray_cast(dg, at + V((0, 0, .5)), (0, 0, 1), distance=6.5)[0], (a.name, t["name"], "low roof", lane, k)
                if last: assert not sc.ray_cast(dg, last + V((0, 0, 3)), ahead, distance=2)[0], (a.name, t["name"], "blocked", lane, k)
                last = at.copy()
        hit = sc.ray_cast(dg, goal + V((0, 0, 5)), ahead, distance=40); assert hit[0], (a.name, t["name"], "the end is open")
        print("WALK", a.name, "->", t["to"], "ok")
for a in AREAS: walk_check(a)
tri = {n: len(m.polygons) for n, m in PIECES.items()}
for a in AREAS: print("AREA", a.name, "pieces", len(a.pieces), "triangles", sum(tri[p[0]] for p in a.pieces) + sum(len(f) - 2 for P in a.ground for f in P.f))
print("PIECES", len(tri), "largest", sorted(tri.items(), key=lambda t: -t[1])[:5], "ground", {o.name: len(o.data.polygons) for o in ground})
def num(v): t = f"{v:.1f}".rstrip("0").rstrip(".").replace("-0.", "-.").removeprefix("0") if abs(v) < 1 else f"{v:.1f}".removesuffix(".0"); return t if t not in ("", "-", "-0") else "0"
def bounds(verts):
    lo, hi = [min(v[k] for v in verts) for k in range(3)], [max(v[k] for v in verts) for k in range(3)]
    return [round((a + b) / 2, 3) for a, b in zip(lo, hi)] + [round(b - a, 3) for a, b in zip(lo, hi)]
short = lambda ps: "{ " + ", ".join("{ " + ", ".join(f"{v:g}" for p in pair for v in p) + " }" for pair in ps) + " }"
out = ["-- Where everything in the town and streets goes. Made by assets/town/build.py: change that and run it again, not this file.",
    "-- Numbers are Blender studs: x right, y forward, z up. World/Areas turns them into places in Roblox.", "return {",
    "\t-- each mesh: its middle and its size", "\tMeshes = {"]
out += [f"\t\t{n} = {{ {', '.join(f'{v:g}' for v in bounds([v.co for v in m.vertices]))} }}," for n, m in [*PIECES.items(), *[(o.name, o.data) for o in ground]]]
out += ["\t},", "\tAreas = {"]
for a in AREAS:
    out += [f'\t\t["{a.name}"] = {{', "\t\t\tground = { " + ", ".join(f'"{P.name}"' for P in a.ground) + " },", "\t\t\t-- name, where it leads, x, y, z, yaw", "\t\t\ttransfers = {"]
    out += [f'\t\t\t\t{{ to = "{t["to"]}", {", ".join(f"{v:g}" for v in (*t["position"], t["yaw"]))} }},' for t in a.transfers]
    out += ["\t\t\t},", "\t\t\t-- flat floors, from x, y to x, y, and sometimes a height", "\t\t\tfloors = { " + ", ".join("{ " + ", ".join(f"{v:g}" for v in f) + " }" for f in a.floors) + " },", "\t\t\t-- invisible walls, from x, y to x, y", f"\t\t\twalls = {short(a.walls)},"]
    if hasattr(a, "flow"): out += ["\t\t\t-- the way the sewer water runs: x, y, z", "\t\t\tflow = { " + ", ".join("{ " + ", ".join(f"{v:.4g}" for v in p) + " }" for p in a.flow) + " },"]
    if a.routes:
        out += ["\t\t\t-- monsters: the loop each one walks, and the line its fights happen on", "\t\t\tmonsters = {"]
        out += [f"\t\t\t\t{{ loop = {{ {', '.join(f'{v:g}' for p in loop for v in p)} }}, fights = {{ {', '.join(f'{v:g}' for p in f for v in p)} }} }}," for loop, f in zip(a.routes, a.fights)]; out += ["\t\t\t},"]
    out += ["\t\t\t-- x y z yaw scale (or three scales: along, across, up)", "\t\t\tpieces = {"]; rows = {}
    for p, at, yaw, size in a.pieces:
        f = [num(v) for v in at] + [str(round(yaw) % 360)] + ([f"{size[0]:.2f}".rstrip("0").rstrip(".")] if len(set(size)) == 1 else [f"{v:.2f}".rstrip("0").rstrip(".") for v in size])
        if f[-1] == "1" and len(f) == 5: f.pop()
        while len(f) > 2 and f[-1] == "0": f.pop()
        rows.setdefault(p, []).append(" ".join(f))
    out += [f'\t\t\t\t{p} = "{",".join(r)}",' for p, r in rows.items()] + ["\t\t\t},", "\t\t},"]
out += ["\t},", "}"]
open(os.path.join(OUT, "TownLayout.luau"), "w", newline="\n").write("\n".join(out) + "\n")

# ---------------------------------------------------------------- exports
def export(sc, obs, name, home=False):
    bpy.context.window.scene = sc; bpy.ops.object.select_all(action="DESELECT"); old = [o.location.copy() for o in obs]
    for o in obs:
        o.select_set(True)
        if home: o.location = (0, 0, 0)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name), use_selection=True, export_format="GLB", use_active_scene=True)
    for o, l in zip(obs, old): o.location = l
# What moves in the game, and what it was cut out of, is in a file of its own.
MOVING = ("Fountain", "SewerEntrance", "Lighthouse", "Lighthouse_Lamp", "Fountain_Pool", "Water_Drop", "Slime_Chip", "Slime_Bubble", "Town_Sea", "Street1_Sea", "Town_Foam1", "Town_Foam2", "Town_Slime")
moves = lambda o: o.name.removesuffix("_Piece") in MOVING
sc = scene_for("Moving")
movers = [o for o in stock + ground if moves(o)]
for o in movers: sc.collection.objects.link(o)
export(sc, movers, NAME + "_Moving.glb", True)
bpy.context.window.scene = scenes["Town"]; bpy.data.scenes.remove(sc)
export(scenes["Pieces"], [o for o in stock if not moves(o)], NAME + "_Pieces.glb", True)
for a in AREAS: export(scenes[a.name], [o for o in ground if o.name in [P.name for P in a.ground] and not moves(o)], f"{NAME}_Ground_{a.name.replace(' ', '')}.glb")

# ---------------------------------------------------------------- light and pictures
sun = bpy.data.lights.new("Sun", "SUN"); sun.energy = 3.6; sun.angle = .02; sun.color = (1, .92, .8)
w = bpy.data.worlds.new("Sky"); w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (.42, .68, .95, 1); bg.inputs[1].default_value = .8
for sc in scenes.values():
    sc.world = w; s = bpy.data.objects.new("Sun", sun); s.rotation_euler = (math.radians(46), 0, math.radians(38)); sc.collection.objects.link(s)
    sc.render.engine = "BLENDER_EEVEE"; sc.view_settings.view_transform = "Standard"; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    c = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")); c.data.clip_end = 4000; sc.collection.objects.link(c); sc.camera = c
def look(sc, at, to, fov=60): c = sc.camera; c.data.angle = math.radians(fov); c.location = at; c.rotation_euler = (V(to) - V(at)).to_track_quat("-Z", "Y").to_euler()
VIEWS = {"Town": [("town", (-40, -370, 165), (14, -40, 0), 50), ("town_plaza", (6, -66, 9), (-6, 60, 14), 75), ("town_gateway1", (46, 2, 8), (95, 5, 14), 70), ("town_gateway2", (2, 32, 8), (0, 80, 15), 70), ("town_pier", (4, -222, -4), (30, -70, 12), 80), ("town_beach", (-10, -150, 2), (-60, -60, -4), 70), ("sewer", (-46, -108, -8), (-55, -66, -8), 55)],
         "Street 1": [("street1", (-40, -190, 120), (165, 20, 0), 60), ("street1_walk", (18, -10, 9), (200, 12, 9), 75), ("street1_back", (60, 6, 9), (0, 0, 12), 70)],
         "Street 2": [("street2", (-60, -120, 210), (75, 130, 0), 62), ("street2_walk", (4, 14, 9), (-2, 200, 10), 75), ("street2_corner", (-20, 190, 9), (200, 202, 10), 75)], "Pieces": [("pieces", (130, -330, 170), (130, -95, 0), 50)]}
look(scenes["Town"], *VIEWS["Town"][0][1:])
if "--pictures" in sys.argv:
    extra = []
    def stand_in(sc, x, y, z, purple=False, yaw=0):  # a 5-stud person or a purple monster, for scale only
        P = Part("StandIn")
        if purple: blob(P, (0, 0, 2.4), (2.3, 2.1, 2.6), "roofslate", 26, .03); blob(P, (0, -.2, 5.4), 1.4, "roofslate", 20, .03); [blob(P, (s * .5, -1.5, 5.6), .3, "glow", 8, 0) for s in (-1, 1)]
        else: [box(P, (s * .5, 0, 1), (.95, 1, 2), "roofslate", .08) for s in (-1, 1)]; box(P, (0, 0, 3), (2, 1, 2), "roofred", .1); [box(P, (s * 1.5, 0, 3), (.95, 1, 2), "cream", .1) for s in (-1, 1)]; box(P, (0, 0, 4.6), (1.2, 1.2, 1.2), "cream", .2)
        o = bpy.data.objects.new("StandIn", P.mesh(mat)); o.location = (x, y, z); o.rotation_euler.z = math.radians(yaw); sc.collection.objects.link(o); extra.append(o)
    stand_in(scenes["Town"], -4, -40, 0, yaw=180); stand_in(scenes["Town"], 62, 2, 0, yaw=90); stand_in(scenes["Town"], -51, -86, -14, yaw=180); stand_in(scenes["Street 1"], 44, 0, 0, yaw=90); stand_in(scenes["Street 2"], 0, 38, 0, yaw=180)
    for a in (one, two):
        for loop in a.routes: [stand_in(scenes[a.name], x, y, 0, True, rnd.uniform(0, 360)) for x, y in loop[::2]]
    only = [v for v in sys.argv if v.startswith("--only=")]; only = only[0][7:].split(",") if only else None
    for n, views in VIEWS.items():
        for file, at, to, fov in views:
            if only and file not in only: continue
            sc = scenes[n]; look(sc, at, to, fov); sc.render.filepath = os.path.join(OUT, file + ".png"); bpy.ops.render.render(write_still=True, scene=sc.name)
    for o in extra: bpy.data.objects.remove(o)
    for n in VIEWS: look(scenes[n], *VIEWS[n][0][1:])
for sc in scenes.values(): sc.render.filepath = "//"
tex.filepath_raw = "//" + NAME + "_Color.png"
bpy.data.libraries.write(os.path.join(OUT, NAME + ".blend"), set(scenes.values()), path_remap="RELATIVE", fake_user=True, compress=True)
print("DONE")

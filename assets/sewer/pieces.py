# The sewer's own pieces: the same faceted style as the beach town, but filthy. No town piece is used down here.
# Only the building blocks (box, beam, blob and so on) come from ../town/kit.py.
# One unit is one stud. Wall pieces have their front at y = 0, facing -y into the room.
import math
from mathutils import Vector as V
import kit
from kit import Part, box, beam, blob, hull, tube, shard, drape, cluster, crystal, lantern, obox, tunnel, Z
rnd = kit.rnd

# The sewer's own colors. They reuse the names in the town's kit, so the building blocks work the same.
kit.FADES.update({
    "stone": ["#171b17", "#434837", "#7d7c5c"], "sandstone": ["#2a241a", "#5e5237", "#968558"], "pave": ["#45423a", "#857d64", "#b9af8c"], "road": ["#1f1d18", "#413a2d", "#695d45"],
    "iron": ["#24130f", "#74381d", "#c56f35"], "slime": ["#2a3606", "#7c8d0e", "#d6e238"], "moss": ["#1a2714", "#435722", "#8b9a3c"], "plank": ["#231a13", "#51402d", "#806c4e"], "wood": ["#1a120d", "#3d2c1e", "#655039"],
    "coral": ["#5e2230", "#b05a66", "#eda9a2"], "cream": ["#82713f", "#c9b87e", "#efe3b4"], "white": ["#6f6d58", "#b5b194", "#e6e2c8"], "glow": ["#a8a518", "#e4e848", "#fbffb4"],
    "flower": ["#3a1b45", "#87478c", "#dc9ccf"], "aqua": ["#22393a", "#46716c", "#83aa98"], "roofred": ["#3d1512", "#84352a", "#c06a4c"], "foam": ["#7f8f6a", "#b9c69a", "#e6efc8"],
})

HIGH = 30         # room walls
HALF = 20         # half the width of a tunnel, wall to wall
SIDE, UP = 10, 1.2  # how wide and how high the sidewalks are
SPRING, RISE = 12, 8  # where a tunnel's arch starts, and how much higher its middle is

def courses(P, x0, x1, z0, z1, rows, per, thick=2, face=0, dark=.1):
    """Rows of flat-cut stones. No beveled edges, because there are hundreds of these."""
    h, w = (z1 - z0) / rows, (x1 - x0) / per
    for r in range(rows):
        off = .5 * (r % 2)
        for i in range(per + (r % 2)):
            a, b = x0 + w * max(0, i - off), x0 + w * min(per, i + 1 - off); t = rnd.uniform(-.06, .12) + (z0 + h * r) / 100
            d = rnd.uniform(0, .5); box(P, ((a + b) / 2, face + thick / 2 + d / 2, z0 + h * (r + .5)), (b - a - .14, thick - d, h - .14), "dark" if r and rnd.random() < .05 else "stone", lo=dark + t, hi=dark + .28 + t, vary=.04)

arch = lambda k, y=0, n=8, r=0: V((-math.cos(math.pi * k / n) * (HALF + r), y, SPRING + math.sin(math.pi * k / n) * (RISE + r)))

def ooze(P, a, b, count, length, width=1.6, out=(0, -1, 0), color="slime"):
    """Thick drips hanging from a to b, each with a fat drop at the end."""
    a, b, n = V(a), V(b), V(out); s = (b - a).normalized(); wide = (b - a).length / count
    for i in range(count):
        p = a.lerp(b, (i + rnd.uniform(.1, .9)) / count); L, w = length * (.22 + .95 * rnd.random() ** 1.7), width * rnd.uniform(.55, 1.3); t = rnd.uniform(-.1, .1)
        fade = lambda q, z=p.z, L=L, t=t: .16 + t + .66 * max(0, min(1, (z - q.z) / L))
        blob(P, p + n * .1, (min(wide * .75, w * 2.4), .7, w * rnd.uniform(.5, .9)), color, 11, .14, .12, .4)  # the clump it hangs from
        P.add(hull([p + s * x * w + n * y + Z * z for x, y, z in ((-.8, 0, 0), (.8, 0, 0), (0, .6, 0), (-.34, .45, -L * .22), (.34, .45, -L * .22), (-.34, 0, -L * .22), (.34, 0, -L * .22), (-.17, .2, -L), (.17, .2, -L), (0, .42, -L))], 1), color, fade, .05)
        if L > 2: blob(P, p + n * .3 - Z * L, (w * .36, .4, w * .6), color, 9, .08, .5, .98)

def stain(P, c, w, h, color="moss", out=(0, -1, 0), tone=.3, thick=.16):
    """A flat, ragged patch of mold or muck on a wall or floor."""
    c, n = V(c), V(out); s = Z.cross(n).normalized() if abs(n.z) < .9 else V((1, 0, 0)); u = n.cross(s); pts = []
    for i in range(9): a = 2 * math.pi * i / 9; r = rnd.uniform(.7, 1.15); q = c + s * math.cos(a) * w * r + u * math.sin(a) * h * r; pts += [q, q * .12 + c * .88 + n * thick + (q - c) * .7]
    P.add(hull(pts, 2), color, lambda p: tone, .06)

def pipe(P, a, b, r, joints=2):
    a, b = V(a), V(b); d = b - a; s = d.normalized(); u = Z.cross(s) if abs(s.z) < .9 else V((1, 0, 0)); u = u.normalized(); w = s.cross(u)
    ringed = lambda t, q: [a + d * t + (u * math.cos(k * math.pi / 3) + w * math.sin(k * math.pi / 3)) * q for k in range(6)]
    P.add(hull(ringed(0, r) + ringed(1, r), .5), "iron", kit.grade(min(a.z, b.z) - r, max(a.z, b.z) + r, .15, .7), .08)
    for i in range(joints): t = (i + .5) / joints; e = .35 / d.length; P.add(hull(ringed(t - e, r * 1.3) + ringed(t + e, r * 1.3), .5), "iron", kit.grade(min(a.z, b.z) - r, max(a.z, b.z) + r, .1, .5), .08)

def wall(name, mossy=False, pipe_=False, rusty=False):
    P = Part(name)  # 20 long
    box(P, (0, 2.2, HIGH / 2), (20, 1.2, HIGH), "dark"); courses(P, -10, 10, 0, HIGH - 2, 6, 4)
    box(P, (0, .7, HIGH - 1), (20, 3.4, 2), "sandstone", lo=.15, hi=.4); box(P, (0, .6, 1.9), (20, 2, 1.6), "sandstone", lo=.1, hi=.35)
    stain(P, (rnd.uniform(-6, 6), -.05, 4.4), 4.5, 2.6); stain(P, (rnd.uniform(-7, 7), 0, rnd.uniform(12, 22)), 2.6, 3.4, "road", tone=.12)
    ooze(P, (-9, -.9, 28), (9, -.9, 28), 9 if mossy else 2, 13 if mossy else 7, 1.7)
    if mossy: ooze(P, (-7, -.1, 13), (5, -.1, 13), 3, 8, 1.3); blob(P, (-3, -.6, .8), (6, 1.8, 1.3), "slime", 16, .15, .3, .85); blob(P, (5, -.4, .6), (3, 1.3, .9), "slime", 12, .15, .3, .8)
    if rusty:
        pipe(P, (-10, -1.3, 20), (10, -1.3, 20), 1.25); pipe(P, (-10, -1, 16.6), (10, -1, 16.6), .7, 3); pipe(P, (4, -1, 0), (4, -1, 16.6), .7, 2); ooze(P, (-5, -1.6, 18.9), (-1, -1.6, 18.9), 2, 9, 1.1); blob(P, (-3, -1.2, .4), (2.6, 1.7, .7), "slime", 12, .12, .4, .9)
    if pipe_:  # a wide, rusty pipe pouring sludge
        ps = [V((math.cos(math.pi * i / 5) * 3.6, 0, 15 + math.sin(math.pi * i / 5) * 3.6)) for i in range(10)]; c = V((0, 0, 15))
        P.add(hull([p + V((0, y, 0)) for p in ps for y in (-2.6, 1)], .5), "iron", lambda p: .55); P.add(hull([c + (p - c) * 1.18 + V((0, y, 0)) for p in ps for y in (-2.9, -2)], .5), "iron", lambda p: .8)
        P.add(hull([c + (p - c) * .8 + V((0, y, 0)) for p in ps for y in (-3, -2)], .5), "dark", lambda p: .1, 0)
        P.add(hull([V((x, y, z)) for x in (-2.2, 2.2) for y, z in ((-2.9, 13.4), (-3.1, 12.4), (-4, 1), (-3, 1))], .5), "slime", kit.grade(1, 13, .55, .9)); blob(P, (0, -3.2, 1.2), (4.6, 2.6, 1), "slime", 16, .15, .5, .95); ooze(P, (-3, -2.9, 12), (3, -2.9, 12), 4, 6, 1); blob(P, (1.4, -3.3, 13), (.9, .7, .6), "coral", 9, .1)
    return P

def make():
    rnd.seed(21); out = [wall("Sewer_Wall"), wall("Sewer_WallOoze", True), wall("Sewer_WallPipe", False, True), wall("Sewer_WallRust", False, False, True)]
    new = lambda n: out.append(Part(n)) or out[-1]
    for kind in ("Sewer_Tunnel", "Sewer_TunnelB"):  # 20 long, along y: both walls, the sidewalks and the arch. Water runs down the middle.
        P = new(kind); B = kind[-1] == "B"
        for s in (-1, 1):
            box(P, (s * (HALF + 1.6), 0, SPRING / 2), (1.2, 20, SPRING), "dark")
            for r in range(3):
                n = 3 + r % 2
                for i in range(n): t = rnd.uniform(-.05, .1) + r * .03; d = rnd.uniform(0, .4); box(P, (s * (HALF + .6 + d / 2), -10 + 20 * (i + .5) / n, 2 + 4 * r), (1.4 - d, 20 / n - .14, 3.86), "stone", lo=.08 + t, hi=.36 + t, vary=.04)
            for i in range(4): t = rnd.uniform(.38, .55); box(P, (s * 15.6, -7.5 + 5 * i, UP / 2 - .5), (8.7, 4.9, UP + 1), "pave", lo=t, hi=t + .06, vary=.03)
            for i in range(2): box(P, (s * 10.6, -5 + 10 * i, UP / 2 - .5), (1.3, 9.9, UP + 1.16), "sandstone", lo=.3, hi=.72)
        for k in range(8):
            t = .36 - .2 * math.sin(math.pi * (k + .5) / 8) + rnd.uniform(-.03, .03)
            for y in (-10, 0): P.add(hull([arch(j, y + o, 8, r) for j in (k, k + 1) for o in (.05, 9.95) for r in (0, 1.4)], .5), "stone", lambda p: t + .02 * (y < 0), .05)
            beam(P, arch(k, -9, 8, -.2), arch(k + 1, -9, 8, -.2), 1.9, 1.3, "sandstone", up=(0, 1, 0), lo=.25, hi=.5)
        for s in (-1, 1): box(P, (s * (HALF - .3), -9, SPRING / 2 + .5), (1.4, 2, SPRING - 1), "sandstone", lo=.15, hi=.5)
        for s in (-1, 1): stain(P, (s * (HALF - .1), 3, 3.4), 4.6, 2.2, out=(-s, 0, 0)); stain(P, (s * 9.95, rnd.uniform(-4, 4), .1), 7, .8, out=(-s, 0, 0)); ooze(P, (s * (HALF - 1), 7, 13.4), (s * (HALF - 1), -4, 13.4), 3, 6, 1.2, (-s, 0, 0))
        stain(P, (14.6, -3, UP - .02), 2.6, 1.8, "road", (0, 0, 1), .2, .08); stain(P, (-15.6, 5, UP - .02), 2, 2.4, "moss", (0, 0, 1), .35, .08)
        pipe(P, (-17.4, -10, 14.6), (-17.4, 10, 14.6), .8, 2); ooze(P, (-9, -8, 18.4), (3, -8, 18.4), 3, 5, 1.1); ooze(P, (17, -4, 14.6), (17, 6, 14.6), 2, 4, 1, (-1, 0, 0)) if B else ooze(P, (2, 2, 19), (11, 2, 18), 2, 3, 1)
    P = new("Sewer_Portal")  # where a tunnel opens into a room. 40 wide, open below the arch.
    for k in range(8):
        a, b = arch(k), arch(k + 1); t = rnd.uniform(.2, .32); P.add(hull([V((p.x, y, z)) for p in (a, b) for y in (0, 2.6) for z in (p.z, HIGH - 2)], .5), "stone", kit.grade(SPRING, HIGH, t, t + .14), .03)
    box(P, (0, .7, HIGH - 1), (40, 3.4, 2), "sandstone", lo=.15, hi=.4)
    for k in range(9):
        a = math.pi * (k + .5) / 9; d = V((-math.cos(a), 0, math.sin(a) * .6)).normalized(); q = V((-math.cos(a) * (HALF + .9), -.5, SPRING + math.sin(a) * (RISE + 1.1))); t = V((0, 1, 0)).cross(d)
        obox(P, q, t * (3.9 if 0 < k < 8 else 3), V((0, 1.5 if k != 4 else 2, 0)), d * (1.2 if k != 4 else 2), "sandstone", 0, .35, .75, .1)
    for s in (-1, 1):
        for k in range(3): box(P, (s * (HALF + 1.2), -.4, 2 + 4 * k), (2.6 - .4 * (k % 2), 2.8, 3.9), "sandstone", lo=.2, hi=.65, vary=.08)
    ooze(P, (-19, -1, 28), (19, -1, 28), 8, 8, 1.8); ooze(P, (-9, -1.7, 19.6), (9, -1.7, 19.6), 6, 4.4, 1.2); stain(P, (-14, 0, 22), 4, 3); stain(P, (13, 0, 24), 3.4, 2.6)
    P = new("Sewer_Exit")  # the way back to the town: a level transfer that ends in the dark. 40 wide, 30 high.
    tunnel(P, 8, 7, 34, UP, HALF, HIGH, ribs=(9, 17, 25))
    for i in range(7): box(P, (0, i * 5 + 2, UP - .5), (16, 5.02, 1), "pave", 0, lo=max(.04, .55 - i * .1), hi=max(.04, .62 - i * .1))
    for s in (-1, 1): box(P, (s * 14, -1, 9), (3.4, 3, 18), "sandstone", .5, lo=.2, hi=.65, vary=.08); lantern(P, (s * 14, -3.4, 14), 1.5); beam(P, (s * 14, -2, 16.4), (s * 14, -3.6, 16.2), .4, .4, "iron")
    box(P, (0, .7, HIGH - 1), (40, 3.4, 2), "sandstone", lo=.15, hi=.4)
    ooze(P, (-19, -1, 28), (19, -1, 28), 9, 9, 1.8); ooze(P, (-6, -2, 15.6), (6, -2, 15.6), 4, 3, 1); stain(P, (-15, 0, 22), 3.6, 3)
    P = new("Sewer_Pillar")  # stands in the corners of rooms
    for k in range(6): box(P, (0, 0, 2.5 + 5 * k), (4.4 - .5 * (k % 2), 4.4 - .5 * (k % 2), 4.9), "stone" if k % 3 else "sandstone", .4, lo=.15, hi=.5, vary=.08)
    ooze(P, (-2, -2.3, 24), (2, -2.3, 24), 2, 12, 1.2); ooze(P, (2.3, -2, 19), (2.3, 2, 19), 2, 9, 1.1, (1, 0, 0)); ooze(P, (-2.3, 2, 21), (-2.3, -2, 21), 2, 9, 1.1, (-1, 0, 0)); blob(P, (0, 0, .3), (3.6, 3.6, 1.1), "slime", 18, .14, .3, .8)
    P = new("Sewer_Lamp")  # on a wall, 9 studs up
    box(P, (0, -.3, 10), (1.6, .8, 3.4), "iron", .15); beam(P, (0, -.4, 11.2), (0, -2.6, 11.4), .45, .45, "iron"); lantern(P, (0, -2.6, 9.6), 1.35)
    P = new("Sewer_Web")  # spun across a corner. It reaches along -x and -y.
    for r in range(5):
        a, b = V((-4 - 3.2 * r, 0, 27 - 3.6 * r)), V((0, -4 - 3.2 * r, 27 - 3.6 * r)); m = (a + b) / 2 * .72; m.z = a.z - 1.4 - .5 * r
        beam(P, a, m, .26, .26, "white", lo=.6, hi=.9); beam(P, m, b, .26, .26, "white", lo=.6, hi=.9)
    for t in (0, .25, .5, .75, 1): e = V((-17, 0, 12)).lerp(V((0, -17, 12)), t); e *= 1 - .35 * math.sin(math.pi * t); e.z = 12 - 3 * math.sin(math.pi * t); beam(P, (0, 0, 29), e, .3, .3, "white", lo=.6, hi=.9)
    blob(P, (-4.6, -4.6, 15), (1.3, 1.3, 2.4), "white", 16, .1, .3, .8)
    P = new("Sewer_Eggs")  # wet, veiny egg sacs
    for x, y, r in ((0, 0, 2.4), (3.1, .8, 1.7), (-2.8, 1.2, 1.8), (.8, -2.8, 1.5), (-2, -2.2, 1.2)): blob(P, (x, y, r * .8), (r, r, r * 1.2), "coral", 18, .06, .1, .95); blob(P, (x * 1.05, y * 1.05 - r * .75, r), (r * .4, r * .3, r * .5), "dark", 9, .05); beam(P, (x, y, r * .4), (x * 1.9, y * 1.9 - .4, -.2), .25, .25, "white")
    blob(P, (0, 0, 0), (5.2, 4.6, .6), "slime", 18, .15, .2, .7)
    P = new("Sewer_Bones"); blob(P, (0, .2, 0), (3, 2.4, .9), "cream", 16, .2, .1, .5)
    for i in range(7): a = i * 1.7; q = V((math.cos(a) * 1.9, math.sin(a) * 1.5, .7 + .12 * i)); d = V((math.cos(a * 2.3), math.sin(a * 2.3), .15)) * 1.5; beam(P, q - d, q + d, .42, .42, "cream", lo=.5, hi=.9); [blob(P, q + d * s, .42, "cream", 8, 0, .6, .95) for s in (-1, 1)]
    for x, y, z in ((.5, -.8, 1.7), (-1.6, .5, 1.5)):  # round skulls with big eyes, to match the monsters
        blob(P, (x, y, z), (.95, .9, .9), "white", 16, .04, .4, .95); box(P, (x, y - .5, z - .75), (1, .8, .6), "white", .1); [blob(P, (x + s * .36, y - .78, z), (.26, .16, .3), "dark", 8, 0) for s in (-1, 1)]
    P = new("Sewer_Coffin")  # 10 long, a stone coffin with its lid pushed aside
    box(P, (0, 0, .4), (5.6, 10.6, 1), "sandstone", .2); box(P, (0, 0, 2.2), (4.6, 9.4, 2.8), "stone", .3, vary=.08); box(P, (0, 0, 3.62), (3.4, 8.2, .1), "dark"); box(P, (1.1, .4, 4.2), (4.9, 9.8, 1), "stone", .3, yaw=9, lo=.5, hi=.8); blob(P, (1.6, 2.6, 4.7), (1.9, 2.4, .5), "slime", 14, .15, .4, .9); ooze(P, (3.6, 1.6, 4.6), (3.6, 4.4, 4.6), 2, 3, .8, (1, 0, 0))
    for i in range(3): beam(P, (-2.3 - .3 * i, -2 + .5 * i, 3.7), (-2.9, -2.1 + .6 * i, 2.5), .26, .26, "cream", up=(0, 1, 0))  # bony fingers over the edge
    P = new("Sewer_Cage")  # 11 wide, its door hanging open
    for z in (.4, 11.6): box(P, (0, 0, z), (11, 11, .8), "iron", .15)
    for s in (-1, 1):
        for i in range(6):
            x = -5 + 2 * i; beam(P, (x, s * 5, .6), (x, s * 5, 11.4), .5, .5, "iron", up=(1, 0, 0)) if s > 0 or i in (0, 5) else None; beam(P, (s * 5, x, .6), (s * 5, x, 11.4), .5, .5, "iron", up=(1, 0, 0))
    h = V((-5, -5, 0)); o = V((-.35, -1, 0)).normalized(); [beam(P, h + o * (.4 + 2 * k) + Z, h + o * (.4 + 2 * k) + Z * 11, .45, .45, "iron", up=o) for k in range(5)]; [beam(P, h + Z * z, h + o * 8.8 + Z * z, .5, .5, "iron") for z in (1.4, 10.6)]
    beam(P, (0, 0, 12), (0, 0, 17), .7, .7, "iron", up=(1, 0, 0)); blob(P, (0, 1, 1.1), (3.4, 2.6, .5), "road", 14, .2, .1, .5); ooze(P, (-4, -5.4, 11.3), (4, -5.4, 11.3), 4, 4, 1)
    P = new("Sewer_Fungus")  # swollen, warty mushrooms
    for x, y, h, r in ((0, 0, 5.4, 2.7), (2.8, 1, 3.4, 1.8), (-2.3, 1.2, 3, 1.6), (1, -2.4, 2, 1.2), (-1.6, -1.8, 1.5, .9)):
        tube(P, [((x, y, -.2), r * .4), ((x * 1.05, y * 1.05, h * .5), r * .2), ((x * 1.05, y * 1.05, h), r * .3)], 6, "cream"); blob(P, (x * 1.05, y * 1.05, h), (r, r, r * .62), "flower", 20, .07, .15, .85, flat=h - .25)
        for i in range(4): a = i * 1.7 + x; blob(P, (x * 1.05 + math.cos(a) * r * .55, y * 1.05 + math.sin(a) * r * .55, h + r * .45), r * .17, "slime", 7, 0, .7, .98)
    blob(P, (0, 0, 0), (4.4, 3.8, .5), "moss", 16, .15)
    P = new("Sewer_Rubble")
    for i in range(7): a = i * 2.4; r = .7 + .75 * math.sqrt(i); box(P, (math.cos(a) * r, math.sin(a) * r, .7 + (1.1 if i == 0 else 0)), (rnd.uniform(1.5, 2.6), rnd.uniform(1.4, 2.2), 1.6), "stone" if i % 3 else "sandstone", .2, yaw=i * 37, lo=.2, hi=.6, vary=.1)
    blob(P, (.3, 0, 2.5), (1.6, 1.4, .5), "slime", 12, .15, .4, .9); ooze(P, (-1, -1.1, 2.5), (1.6, -1.1, 2.5), 2, 1.8, .8)
    P = new("Sewer_Trash")  # rotten sacks, a fish skeleton, a bottle, a broken pot and a rag
    for c, r in (((0, .8, 1.5), (2.4, 2, 2)), ((2.4, 1, 1), (1.6, 1.5, 1.5)), ((-2.2, .4, 1), (1.7, 1.6, 1.4))): blob(P, c, r, "wood" if c[0] <= 0 else "road", 20, .14, .15, .9); blob(P, (c[0], c[1], c[2] + r[2]), .5, "plank", 8, .1)
    beam(P, (-2.6, -1.8, .7), (1, -2.2, .9), .24, .24, "cream", lo=.6, hi=.9); [beam(P, (-2 + .6 * i, -1.9 - .05 * i, .1), (-2 + .6 * i, -1.9 - .05 * i, 1.6), .16, .16, "cream", up=(1, 0, 0), lo=.6, hi=.9) for i in range(5)]
    P.add(hull([(1, -2.8, .4), (1, -1.6, .4), (1, -2.2, 1.7), (2.6, -2.3, .7), (1.8, -2.7, .4), (1.8, -1.8, .4)], 1), "cream", lambda p: .7); blob(P, (1.7, -2.75, 1), .24, "dark", 7, 0); shard(P, (-2.5, -1.8, .7), (-1, 0, .3), (0, -1, 0), 1.3, 1.6, .15, "cream", lo=.5)
    beam(P, (3, -1.2, .5), (4.4, -.2, .5), .9, .9, "aqua", .25); beam(P, (4.4, -.2, .5), (5, .2, .5), .4, .4, "aqua"); shard(P, (.6, -.9, 2.4), (.2, -.5, -1), (0, -1, .3), 2.4, 1.6, .2, "roofred")
    blob(P, (0, 0, 0), (4.6, 3.4, .5), "slime", 16, .16, .2, .6)
    P = new("Sewer_Drum")  # a rusty barrel, split open and leaking
    tube(P, [(0, 1.7), (2.4, 1.8), (4.8, 1.7)], 9, "iron", .1, .7)
    for z in (.3, 1.7, 3.2, 4.6): tube(P, [(z - .16, 1.95), (z + .16, 1.95)], 9, "iron", .05, .3)
    blob(P, (0, 0, 4.8), (1.6, 1.6, .5), "slime", 14, .1, .5, .95); ooze(P, (-1.2, -1.75, 4.8), (1.2, -1.75, 4.8), 3, 4, .9); blob(P, (.6, -2.2, .1), (3.4, 2.4, .5), "slime", 16, .16, .4, .9)
    P = new("Sewer_Sludge")  # a heap of something, with bubbles and an eyeball
    for c, r in (((0, 0, .8), (4, 3.4, 2.2)), ((1, .6, 2.4), (2.2, 2, 1.8)), ((-2.8, -1, .5), (2, 1.8, 1.2)), ((3, -1.2, .4), (1.8, 1.6, 1))): blob(P, c, r, "slime", 22, .1, .05, .9, flat=-.1)
    for x, y, z, r in ((-1.4, -2, 2.1, .6), (2.4, -1, 2.2, .45), (-2.8, -1.8, 1.5, .4), (.2, .4, 4.1, .5)): blob(P, (x, y, z), r, "slime", 12, .03, .7, .98)
    blob(P, (.9, -1.5, 3), .75, "white", 14, .02, .5, .98); blob(P, (.95, -2.1, 3.05), (.36, .2, .36), "roofred", 9, 0); blob(P, (.95, -2.26, 3.05), (.18, .12, .18), "dark", 7, 0)
    beam(P, (-1.8, -1.6, 1.4), (-3, -3.2, 2.4), .34, .34, "cream", lo=.5, hi=.9); blob(P, (-3, -3.2, 2.4), .42, "cream", 8, 0)
    P = new("Sewer_Drip")  # hangs from the roof. The top is at z = 0.
    ooze(P, (-3, 0, 0), (3, 0, 0), 4, 7, 1.3); ooze(P, (0, -2, 0), (0, 2, 0), 3, 6, 1.2, (1, 0, 0)); blob(P, (0, 0, .1), (4, 3, .7), "slime", 16, .15, .2, .6)
    P = new("Sludge_Chip"); P.add(hull([*kit.ring((0, 0, 0), 1, 7, .06, .7, 0, .22), *kit.ring((0, 0, 0), 1.15, 7, -.1, .8, 0, .22)], 1), "slime", lambda p: .9, .06)  # these two move on the water
    P = new("Sludge_Bubble"); blob(P, (0, 0, 0), .55, "slime", 14, .05, .55, .98)
    return out

"""Build the Lutherkirche in Fellbach from its OpenStreetMap outline; façades and heights follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, masonry, mat, outward, settle, start, turned, turning, walls

start('Lutherkirche Fellbach')

TOWER = [mat('Brown tower sandstone', (.36, .255, .17), .92), mat('Dark tower sandstone', (.27, .185, .125), .92),
         mat('Tan tower sandstone', (.46, .345, .23), .92), mat('Reddish tower sandstone', (.38, .215, .16), .92)]
CHOIR = [mat('Pale choir sandstone', (.62, .54, .42), .92), mat('Red choir sandstone', (.40, .225, .17), .92),
         mat('Cream choir sandstone', (.70, .63, .51), .92), mat('Rose choir sandstone', (.50, .33, .26), .92)]
RENDER = mat('Cream render', (.80, .76, .66), .9)
QUOIN = mat('Tan quoins', (.50, .39, .26), .92)
TILE = mat('Red-brown tiles', (.33, .135, .09), .9)
ROW = mat('Tile rows', (.24, .10, .07), .92)
GLASS = mat('Church windows', (.05, .065, .08), .25, .3)
TRACERY = mat('Window tracery', (.64, .57, .45), .9)
EDGE = mat('Dark eaves', (.09, .06, .045), .9)
COPPER = mat('Grey-green copper', (.17, .24, .21), .7, .2)
DIAL = mat('Green clock face', (.03, .14, .11), .6)
GOLD = mat('Gilt clock hands', (.70, .55, .22), .4, .5)
DOOR = mat('Red-brown doors', (.24, .10, .07), .85)
DARK = mat('Dark openings', (.035, .035, .035), .95)
STEP = mat('Stone steps', (.42, .39, .35), .95)
DEEP = -3

# OSM way 47449412, © OpenStreetMap contributors (ODbL), metres around 48.80874, 9.27628


def gothic(w, u, half, z0, spring, lights=3, frame=.22):
    "pointed window with stone frame, mullions and simple tracery"
    def outline(h, z, s, o):
        r = 2 * h
        right = [(u + h - r + r * math.cos(a), s + r * math.sin(a)) for a in (math.pi / 3 * k / 5 for k in range(6))]
        return [w.p(u - h, z, o), *[w.p(a, b, o) for a, b in right], *[w.p(2 * u - a, b, o) for a, b in right[-2::-1]]] and \
            [w.p(u - h, z, o), w.p(u + h, z, o), *[w.p(a, b, o) for a, b in right], *[w.p(2 * u - a, b, o) for a, b in right[-2::-1]]]
    face(w.g, TRACERY, *outline(half + frame, z0 - frame, spring, .05))
    face(w.g, GLASS, *outline(half, z0, spring, .08))
    for k in range(1, lights):
        a = u - half + 2 * half * k / lights
        w.box(TRACERY, a - .05, a + .05, z0, spring + half * .75, .08, .15)
    for z in [z0 + (spring - z0) * k / 4 for k in (1, 2, 3)]:
        w.box(EDGE, u - half, u + half, z - .02, z + .02, .08, .11)
    w.box(TRACERY, u - half, u + half, spring - .05, spring + .06, .08, .15)
    c = [w.p(u + .42 * half * math.cos(a), spring + half * .85 + .42 * half * math.sin(a), .16) for a in (math.pi * k / 6 for k in range(12))]
    for a, b in zip(c, c[1:] + c[:1]):
        beam(w.g, TRACERY, a, b, .08)


def quoins(w, u, s, z0, z1, m=QUOIN):
    "alternating long and short corner stones; s points into the wall"
    n = round((z1 - z0) / .5)
    for k in range(n):
        a, b = sorted((u, u + s * (.85 if k % 2 else .5)))
        w.face(m, a, b, z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n, .02)


# ---- nave ------------------------------------------------------------------------------------------------------------------------
N, EAVE, RIDGE = 'Nave', 7.6, 16.6
X0, X1, S0, S1 = -15.5, 9.3, -8.65, 7.45
MID = (S0 + S1) / 2
nave = walls(N, [(X0, S0), (X1, S0), (X1, S1), (X0, S1)])
for i, w in enumerate(nave):
    w.face(RENDER, 0, w.L, DEEP, EAVE)
    w.face(QUOIN, 0, w.L, DEEP, .5, .04)
    quoins(w, 0, 1, .5, EAVE - .2)
    quoins(w, w.L, -1, .5, EAVE - .2)
half = (S1 - S0) / 2
face(N, RENDER, nave[3].p(0, EAVE), nave[3].p(nave[3].L, EAVE), nave[3].p(half, RIDGE))
for w in (nave[0], nave[2]):
    for k in range(5):
        u = 2.9 + 4.75 * k
        w.box(QUOIN, u - .72, u + .72, 2.3, 6.5, 0, .05)
        w.face(GLASS, u - .55, u + .55, 2.5, 6.3, .07)
        w.box(TRACERY, u - .04, u + .04, 2.5, 6.3, .07, .12)
        for z in (3.45, 4.4, 5.35):
            w.box(TRACERY, u - .55, u + .55, z - .03, z + .03, .07, .11)
    u = 5.3
    w.box(QUOIN, u - .85, u + .85, 0, 2.05, 0, .06)
    w.face(DOOR, u - .65, u + .65, 0, 1.9, .08)
OV, HIP = .5, 6.0
e = EAVE - .35
a, b, c, d = (X0 - .15, S0 - OV, e), (X1 + OV, S0 - OV, e), (X1 + OV, S1 + OV, e), (X0 - .15, S1 + OV, e)
r0, r1 = (X0 - .15, MID, RIDGE), (X1 - HIP + 3, MID, RIDGE)
for q in ((a, b, r1, r0), (c, d, r0, r1), (b, c, r1)):
    face(N, TILE, *q)
for p, q, t0, t1 in ((a, b, r0, r1), (d, c, r0, r1)):
    for k in range(1, 14):
        t = k / 14
        s, f = V(p).lerp(V(t0), t), V(q).lerp(V(t1), t)
        beam(N, ROW, s, f, .05)
for p, q in ((a, b), (b, c), (c, d)):
    beam(N, EDGE, p, q, .22, .26)
face(N, EDGE, *[(x, y, z - .05) for x, y, z in (d, c, b, a)])
beam(N, ROW, r0, r1, .25)
for x, s in ((-9, -1), (-1, -1), (-9, 1), (-1, 1)):                  # small dormers
    y, z = MID + s * 5.0, RIDGE - (RIDGE - e) * 5.0 / (half + OV)
    q = [(x - .5, y + s * .5, z - .5), (x + .5, y + s * .5, z - .5), (x + .5, y + s * .5, z + .45), (x - .5, y + s * .5, z + .45)]
    face(N, DARK, *(q if s < 0 else q[::-1]))
    face(N, TILE, *[(x + a_, y + s * b_, z + c_) for a_, b_, c_ in ((-.7, .7, .45), (.7, .7, .45), (.7, -.7, .85), (-.7, -.7, .85))[::-1 if s > 0 else 1]])

# ---- choir with buttresses -------------------------------------------------------------------------------------------------------------
C, CE, CR = 'Choir', 10.2, 17.8
CY = -.65
ring = [(9.3, -5.2), (18.4, -5.2), (21.4, -2.4), (21.4, 1.1), (18.4, 3.9), (9.3, 3.9)]
sides = walls(C, ring)
for i, w in enumerate(sides[:5]):
    masonry(w, CHOIR, 0, w.L, 0, CE, course=.5, seed=40 + i, shares=(.36, .58, .82))
    w.face(CHOIR[1], 0, w.L, DEEP, 0)
    w.box(TRACERY, 0, w.L, 2.5, 2.7, 0, .14)
    w.box(TRACERY, 0, w.L, CE - .3, CE, 0, .16)
gothic(sides[0], 3.2, .85, 3.4, 7.0)
gothic(sides[0], 6.9, .85, 3.4, 7.0)
for w in sides[1:4]:
    gothic(w, w.L / 2, .8, 3.4, 7.0)
gothic(sides[4], 2.2, .85, 3.4, 7.0)
sides[3].box(TRACERY, .7, 1.9, 0, 2.2, 0, .05)
sides[3].face(DOOR, .8, 1.8, 0, 2.05, .07)
centre = V((14, CY))
for x, y, reach in ((13.9, -5.2, None), (18.4, -5.2, 1), (21.4, -2.4, 1), (21.4, 1.1, 1), (18.4, 3.9, 1)):
    n = V((0, -1)) if reach is None else (V((x, y)) - V((16.6, CY))).normalized()
    t = V((-n.y, n.x)) * .42
    p = V((x, y)) - n * .2
    for depth, z0, z1 in ((1.25, DEEP, 5.0), (.8, 5.0, 8.4)):
        o = p + n * (depth + .2)
        poly = turned([tuple(q) for q in (p - t, o - t, o + t, p + t)])
        for i, w in enumerate(walls(C, poly)):
            masonry(w, CHOIR, 0, w.L, max(z0, 0), z1, course=.5, seed=60 + i + x, shares=(.36, .58, .82))
            if z0 < 0:
                w.face(CHOIR[1], 0, w.L, z0, 0)
        i0, i1 = p + n * (.1 if z1 > 6 else .75), z1 + .75
        inner = (*(p + n * .2), z1 - .5)
        outward(C, TRACERY, inner, *[(*q, z) for q, z in ((o - t, z1), (o + t, z1), (i0 + t, i1), (i0 - t, i1))])
        for s in (-1, 1):
            outward(C, CHOIR[0], inner, (*(o + t * s), z1), (*(i0 + t * s), z1), (*(i0 + t * s), i1))
eave = [(8.0, -5.8), (18.7, -5.8), (22.0, -2.7), (22.0, 1.4), (18.7, 4.5), (8.0, 4.5)]
apex, start_ = (17.0, CY, CR), (6.0, CY, CR)
z = CE - .15
for q in (((*eave[0], z), (*eave[1], z), apex, start_), ((*eave[1], z), (*eave[2], z), apex), ((*eave[2], z), (*eave[3], z), apex),
          ((*eave[3], z), (*eave[4], z), apex), ((*eave[4], z), (*eave[5], z), start_, apex)):
    face(C, TILE, *q)
    for k in range(1, 13):
        t = k / 13
        end = q[3] if len(q) == 4 else q[2]
        beam(C, ROW, V(q[0]).lerp(V(end), t), V(q[1]).lerp(V(q[2]), t), .05)
for p, q in zip(eave[:5], eave[1:]):
    beam(C, EDGE, (*p, z), (*q, z), .2, .22)
flat(C, EDGE, eave, z - .06)
face(C, RENDER, (*eave[5], z), (*eave[0], z), start_)             # rises above the nave roof
beam(C, ROW, start_, apex, .25)
for p in eave[1:5]:
    beam(C, ROW, (*p, z), apex, .16)
for x, y in ((19.4, CY),):                            # shuttered dormer above the apse
    zz = 13.4
    face(C, DARK, (x + .55, y - .6, zz), (x + .55, y + .6, zz), (x + .55, y + .6, zz + 1.4), (x + .55, y - .6, zz + 1.4))
    for s in (-1, 1):
        q = [(x + .55, y + s * .6, zz), (x - 1.0, y + s * .6, zz + 1.4), (x + .55, y + s * .6, zz + 1.4)]
        face(C, TILE, *q[::s])
    face(C, TILE, (x + .8, y - .8, zz + 1.35), (x + .8, y + .8, zz + 1.35), (x - 1.5, y + .8, zz + 1.9), (x - 1.5, y - .8, zz + 1.9))

# ---- sacristy on the north side ---------------------------------------------------------------------------------------------------------------
P = 'Sacristy'
for i, w in enumerate(walls(P, [(9.2, 3.8), (16.9, 3.8), (16.9, 9.3), (9.2, 9.3)])):
    masonry(w, CHOIR, 0, w.L, 0, 5.2, course=.5, seed=80 + i, shares=(.36, .58, .82))
    w.face(CHOIR[1], 0, w.L, DEEP, 0)
    if i in (1, 2):
        gothic(w, w.L * .35, .5, 1.6, 3.2, 2)
        gothic(w, w.L * .75, .5, 1.6, 3.2, 2)
q = [(8.8, 9.75, 5.0), (17.35, 9.75, 5.0), (17.35, 3.8, 8.7), (8.8, 3.8, 8.7)]
face(P, TILE, *q[::-1])
face(P, CHOIR[0], (16.9, 3.9, 5.2), (16.9, 9.3, 5.2), (16.9, 3.9, 8.5))
beam(P, EDGE, q[0], q[1], .2, .22)
beam(P, EDGE, q[1], q[2], .12, .2)

# ---- tower with pinnacled gables to the west and east ----------------------------------------------------------------------------------------------
T, BASE, STAGE, TOP, PEAK = 'Tower', 7.4, 15.6, 24.2, 30.6
x0, x1, y0, y1 = -22.2, -15.0, -3.95, 3.3
tower = walls(T, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
for i, w in enumerate(tower):
    w.face(QUOIN, 0, w.L, DEEP, .5, .04)
    w.face(RENDER, 0, w.L, 0, BASE)
    quoins(w, 0, 1, .5, BASE - .3)
    quoins(w, w.L, -1, .5, BASE - .3)
    w.box(TRACERY, -.12, w.L + .12, BASE - .3, BASE, 0, .14)
    masonry(w, TOWER, 0, w.L, BASE, TOP, course=.52, seed=90 + i)
    for z in (11.4, STAGE):
        w.box(TOWER[2], -.1, w.L + .1, z, z + .25, 0, .12)
    w.box(TRACERY, -.18, w.L + .18, TOP - .3, TOP, 0, .2)
    gothic(w, w.L * .5, .72, 17.2, 19.4, 2)
    u, z, r = w.L - 1.45, 21.9, 1.3                                  # clocks in the upper corner
    w.box(TRACERY, u - r - .1, u + r + .1, z - r - .1, z + r + .1, 0, .08)
    w.face(DIAL, u - r, u + r, z - r, z + r, .1)
    for k in range(12):
        a = math.pi * k / 6
        p, q = (w.p(u + s * math.cos(a), z + s * math.sin(a), .13) for s in (.88, 1.15))
        beam(T, GOLD, p, q, .1, .03)
    for a, s in ((.7, .95), (2.4, .65)):
        beam(T, GOLD, w.p(u, z, .15), w.p(u + s * math.cos(a), z + s * math.sin(a), .15), .11, .03)
    for z in (9.2, 13.2):
        w.face(DARK, w.L / 2 - .12, w.L / 2 + .12, z, z + 1.2, .03)
h = (y1 - y0) / 2
gable = lambda u: PEAK - (PEAK - TOP) * abs(u - h) / h
for i in (1, 3):
    w = tower[i]
    masonry(w, [TOWER[2], TOWER[0], QUOIN, TOWER[2]], 0, w.L, TOP, PEAK, gable, .52, 97 + i)
    back = Wall(T, w.p(w.L, 0, -.5)[:2], w.p(0, 0, -.5)[:2])
    face(T, TOWER[0], back.p(0, TOP), back.p(w.L, TOP), back.p(h, PEAK))
    for u, z in ((h - .9, TOP + 1.2), (h + .9, TOP + 1.2), (h, TOP + 3.2)):
        w.box(TRACERY, u - .3, u + .3, z - .1, z + .95, 0, .05)
        w.face(DARK, u - .2, u + .2, z, z + .85, .07)
    for s in (-1, 1):
        for k in range(5):
            u = h + s * h * (1 - k / 5)
            x, y, _ = w.p(min(max(u, .22), w.L - .22), 0, -.25)
            zz = TOP + (PEAK - TOP) * k / 5
            for ww in walls(T, [(x - .2, y - .2), (x + .2, y - .2), (x + .2, y + .2), (x - .2, y + .2)]):
                ww.face(TRACERY, 0, ww.L, zz - .2, zz + 1.35)
                face(T, TRACERY, ww.p(-.06, zz + 1.35, .06), ww.p(ww.L + .06, zz + 1.35, .06), (x, y, zz + 2.15))
        p, q = w.p(h + s * h, TOP, -.25), w.p(h, PEAK, -.25)
        beam(T, TRACERY, p, q, .55, .2)
for q in (((x0 + .4, y0 - .3, TOP - .1), (x1 - .4, y0 - .3, TOP - .1), (x1 - .4, (y0 + y1) / 2, PEAK - .2), (x0 + .4, (y0 + y1) / 2, PEAK - .2)),
          ((x1 - .4, y1 + .3, TOP - .1), (x0 + .4, y1 + .3, TOP - .1), (x0 + .4, (y0 + y1) / 2, PEAK - .2), (x1 - .4, (y0 + y1) / 2, PEAK - .2))):
    face(T, TILE, *q)
    for k in range(1, 11):
        beam(T, ROW, V(q[0]).lerp(V(q[3]), k / 11), V(q[1]).lerp(V(q[2]), k / 11), .05)
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
L = 'Lantern'
turning(L, COPPER, cx, cy, [(1.45, PEAK - 1.9), (1.45, PEAK + .4), (1.25, PEAK + .5)], 8, False)
turning(L, DARK, cx, cy, [(.7, PEAK + .4), (.7, PEAK + 2.7)], 8, False)
for k in range(8):
    a = math.pi * k / 4
    beam(L, COPPER, (cx + 1.1 * math.cos(a), cy + 1.1 * math.sin(a), PEAK + .4), (cx + 1.1 * math.cos(a), cy + 1.1 * math.sin(a), PEAK + 2.7), .2)
turning(L, COPPER, cx, cy, [(1.2, PEAK + 2.6), (1.5, PEAK + 2.7), (1.45, PEAK + 3.0), (1.2, PEAK + 3.7), (.75, PEAK + 4.4), (.3, PEAK + 5.0), (.13, PEAK + 6.2),
                            (.28, PEAK + 6.5), (.08, PEAK + 6.8), (0, PEAK + 8.4)], 8, False)
turning(L, GOLD, cx, cy, [(0, PEAK + 8.3), (.2, PEAK + 8.5), (0, PEAK + 8.7)], 8)
beam(L, GOLD, (cx, cy, PEAK + 8.7), (cx, cy, PEAK + 9.6), .07)
beam(L, GOLD, (cx, cy - .4, PEAK + 9.2), (cx, cy + .4, PEAK + 9.2), .09)
for k in range(4):                                                    # west steps
    w = Wall('Tower', (x0, y1), (x0, y0))
    w.box(STEP, w.L / 2 - 2.4, w.L / 2 + 2.4, -.8, .5 - .15 * k, .35 * k, .35 * (k + 1))
w.box(QUOIN, w.L / 2 - 1.15, w.L / 2 + 1.15, .5, 3.5, 0, .07)
w.face(DOOR, w.L / 2 - .9, w.L / 2 + .9, .5, 3.25, .09)

XS = list(range(-60, 61, 20))
Z0 = 288.4
ROWS = [[z - Z0 for z in r] for r in (
    (289.8, 289.6, 289.4, 289.4, 289.4, 289.4, 289.4), (289.2, 289.0, 288.9, 288.9, 288.9, 288.9, 288.8), (288.5, 288.5, 288.5, 288.5, 288.5, 288.4, 288.3),
    (287.8, 288.0, 288.0, 288.1, 288.1, 288.0, 287.8), (287.3, 287.5, 287.7, 287.7, 287.8, 287.7, 287.5), (286.9, 287.2, 287.5, 287.6, 287.8, 287.7, 287.5),
    (286.8, 287.1, 287.4, 287.7, 288.0, 288.1, 287.7))]
settle(XS, XS, ROWS)
finish('lutherkirche-fellbach', '48.80874, 9.27628; x east, y north, z = 0 at 288.4 m above sea level',
       'Outline © OpenStreetMap contributors (ODbL); façades and heights after photographs',
       (('1 From the stop', (30, 44, 4), (-4, 0, 13), 26), ('2 Choir', (46, -24, 3), (8, -1, 11), 28),
        ('3 Tower', (-52, -22, 3), (-12, 0, 17), 26), ('4 South side', (0, -62, 9), (-2, 0, 13), 28),
        ('5 From above', (38, -40, 44), (-2, 0, 9), 34), ('6 Gable', (-50, 14, 30), (-18, 0, 27), 48)),
       ground=(.24, .25, .19), sun=(50, -35), relief=(XS, XS, ROWS))

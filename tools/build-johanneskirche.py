"""Build the Johanneskirche am Feuersee from its OpenStreetMap outline; heights and façades follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, grid, mat, outward, pick, settle, start, turned, turning, walls

start('Johanneskirche am Feuersee')

STONE = mat('Schilfsandstein', (.43, .325, .19), .92)
DARK = mat('Weathered sandstone', (.27, .205, .125), .95)
TRIM = mat('Dressed stone', (.49, .385, .24), .88)
TILES = mat('Red roof tiles', (.36, .10, .05), .9)
COPPER = mat('Green copper', (.20, .36, .30), .7, .1)
GLASS = mat('Church glass', (.055, .075, .10), .15, .3)
BAR = mat('Stone tracery', (.38, .30, .185), .9)
DOOR = mat('Red-brown doors', (.17, .05, .03), .7)
CLOCK = mat('Clock face', (.09, .08, .06), .5)
GOLD = mat('Gilding', (.65, .42, .08), .35, .7)

# OSM way 24475575 and its building parts, © OpenStreetMap contributors (ODbL), metres around 48.7733299, 9.1645932,
# turned onto the church's own axes: x from the tower to the choir, y towards the east side.
O, X, Y = V((-9.1, 15.05)), V((.4357, -.9001)), V((.9001, .4357))
P = lambda x, y: tuple(O + X * x + Y * y)
Q = lambda x, y, z: (*P(x, y), z)
AISLE, CLEAR, RIDGE = 13.6, 20.6, 28.0


def outline(half, z0, spring):
    "two arcs, each struck from the opposite springing point"
    side = [(2 * half * math.cos(t) - half, 2 * half * math.sin(t)) for t in (0, .26, .52, .78)]
    return [(-half, z0), (half, z0)] + [(x, spring + y) for x, y in side] + [(0, spring + half * math.sqrt(3))] + [(-x, spring + y) for x, y in side[::-1]]


def pointed(w, u, half, z0, spring, o=.05, lights=2, fill=None, frame=TRIM):
    "pointed-arch opening with mullions and a ring of tracery"
    face(w.g, frame, *[w.p(u + x, z, o) for x, z in outline(half + .22, z0 - .18, spring)])
    face(w.g, fill or GLASS, *[w.p(u + x, z, o + .03) for x, z in outline(half, z0, spring)])
    if fill:
        return
    for k in range(1, lights):
        x = -half + 2 * half * k / lights
        w.box(BAR, u + x - .06, u + x + .06, z0, spring + half * .35, o + .02, o + .12)
    for k in range(1, int((spring - z0) / 2) + 1):
        w.face(BAR, u - half, u + half, z0 + 2 * k - .03, z0 + 2 * k + .03, o + .05)
    r, c = half * .42, spring + half * .72
    for k in range(10):    # open ring
        a, b = math.pi * k / 5, math.pi * (k + 1) / 5
        face(w.g, BAR, *[w.p(u + q * math.cos(t), c + q * math.sin(t), o + .07) for q, t in ((r, a), (r, b), (r * .72, b), (r * .72, a))])


def spire(g, x, y, z, w, shaft, tip, m=STONE):
    "pinnacle: shaft, small gables, pyramid and finial"
    poly = [P(x + a * w / 2, y + b * w / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for wall in walls(g, poly):
        wall.face(m, 0, wall.L, z, z + shaft)
        face(g, TRIM, wall.p(-.06, z + shaft, .07), wall.p(wall.L + .06, z + shaft, .07), wall.p(wall.L / 2, z + shaft + w * 1.1, .02))
        face(g, m, wall.p(0, z + shaft), wall.p(wall.L, z + shaft), Q(x, y, z + shaft + tip))
    turning(g, TRIM, *P(x, y), [(0, z + shaft + tip * .8), (w * .28, z + shaft + tip * .87), (0, z + shaft + tip * .96), (w * .12, z + shaft + tip + .1), (0, z + shaft + tip + .3)], 6)


def pier(g, x, y, dx, dy, top, depth=1.15, width=.95, tip=2.6):
    "stepped buttress leaning on the wall at x, y and carrying a pinnacle"
    n = V((dx, dy)).normalized()
    t = V((-n.y, n.x)) * width / 2
    a, b = V(P(*(V((x, y)) + t))), V(P(*(V((x, y)) - t)))
    w = Wall(g, a, b)
    if w.n.dot(V(P(x + n.x, y + n.y)) - V(P(x, y))) < 0:
        w = Wall(g, b, a)
    steps = ((-3, 4.6, depth), (4.6, top * .72, depth * .82), (top * .72, top, depth * .6))
    for i, (z0, z1, d) in enumerate(steps):
        w.box(STONE, 0, w.L, z0, z1, -.1, d)
        if i < 2:
            d2 = steps[i + 1][2]
            face(g, TRIM, w.p(-.05, z1, d + .06), w.p(w.L + .05, z1, d + .06), w.p(w.L + .05, z1 + .7, d2), w.p(-.05, z1 + .7, d2))
    c = V((x, y)) + n * depth * .32
    spire(g, c.x, c.y, top, .62, 1.0, tip)


def body(w, m, z0, z1, amount=.10):
    "ashlar wall with a few darker blocks, plinth and cornice"
    w.face(m, 0, w.L, z0, z1)
    for i in range(int(w.L / 1.5)):
        for j in range(int((z1 - z0) / .75)):
            if pick(w.a.x + i, w.a.y + j, z0, 3) < amount:
                w.face(DARK if pick(i, j, w.L) < .6 else TRIM, i * 1.5, i * 1.5 + 1.1, z0 + j * .75, z0 + j * .75 + .5, .015)
    w.box(TRIM, 0, w.L, z1 - .35, z1, 0, .28)


def base(w):
    w.box(DARK, 0, w.L, -3, .9, 0, .14)
    w.box(TRIM, 0, w.L, 5.3, 5.55, 0, .12)


def parapet(w, z, h=1.0, m=TRIM):
    "pierced stone balustrade"
    w.box(m, 0, w.L, z, z + .14, -.05, .18)
    w.box(m, 0, w.L, z + h - .16, z + h, -.05, .16)
    n = max(2, round(w.L / .7))
    for k in range(n + 1):
        u = min(max(w.L * k / n, .08), w.L - .08)
        w.box(m, u - .07, u + .07, z + .14, z + h - .16, 0, .12)


def gable(w, z, rise, m=STONE, crockets=True):
    "steep gable with coping and a cross flower"
    face(w.g, m, w.p(0, z), w.p(w.L, z), w.p(w.L / 2, z + rise))
    face(w.g, m, w.p(w.L, z, -.5), w.p(0, z, -.5), w.p(w.L / 2, z + rise, -.5))
    for a, b in ((0, w.L / 2), (w.L, w.L / 2)):
        beam(w.g, TRIM, w.p(a, z, -.2), w.p(b, z + rise, -.2), .75, .3)
        if crockets:
            for k in range(1, 7):
                q = V(w.p(a + (b - a) * k / 7, z + rise * k / 7, -.2))
                beam(w.g, TRIM, q, q + V((0, 0, .55)), .26)
    top = w.p(w.L / 2, z + rise, -.2)
    beam(w.g, TRIM, top, (top[0], top[1], top[2] + 1.5), .22)
    a, b = w.p(w.L / 2 - .4, z + rise + 1, -.2), w.p(w.L / 2 + .4, z + rise + 1, -.2)
    beam(w.g, TRIM, a, b, .2)


def portal(w, u, half, spring, rise):
    "gabled doorway with stepped mouldings"
    for k, m in ((2, TRIM), (1, DARK), (0, TRIM)):
        face(w.g, m, *[w.p(u + x, z, .12 + .05 * (3 - k)) for x, z in outline(half + .18 * k, 0, spring)])
    face(w.g, DOOR, *[w.p(u + x, z, .3) for x, z in outline(half - .1, .3, spring)])
    w.box(TRIM, u - .05, u + .05, .3, spring + half * 1.4, .28, .36)
    top = spring + half * 1.75
    for s in (-1, 1):
        beam(w.g, TRIM, w.p(u + s * (half + .7), spring + .2, .32), w.p(u, top + rise, .32), .34, .3)
        w.box(STONE, u + s * (half + .7) - .22, u + s * (half + .7) + .22, -1, spring + .9, 0, .5)
    face(w.g, STONE, w.p(u - half - .7, spring + .2, .1), w.p(u + half + .7, spring + .2, .1), w.p(u, top + rise, .1))
    beam(w.g, TRIM, w.p(u, top + rise - .1, .32), w.p(u, top + rise + .9, .32), .16)


# ---- nave: aisles, side blocks, clerestory and the red roof -------------------------------------------------
N, S, R = 'Nave', 'Side blocks', 'Roofs'
for s in (-1, 1):
    W = lambda g, x0, y0, x1, y1: Wall(g, *((P(x1, s * y1), P(x0, s * y0)) if s > 0 else (P(x0, s * y0), P(x1, s * y1))))
    at = lambda w, x0, x: (w.L - (x - x0)) if s > 0 else x - x0
    aisle = W(N, -.2, 8.4, 12.1, 8.4)
    body(aisle, STONE, -3, AISLE)
    base(aisle)
    for x in (2.2, 6.0, 9.9):
        pointed(aisle, at(aisle, -.2, x), .75, 1.7, 3.4)
        pointed(aisle, at(aisle, -.2, x), 1.05, 6.6, 10.0, lights=3)
    for x in (.2, 4.1, 7.9, 11.7):
        pier(N, x, s * 8.4, 0, s, AISLE + .4)
    choir_aisle = W(N, 29.4, 8.4, 34.4, 8.4)
    body(choir_aisle, STONE, -3, AISLE)
    base(choir_aisle)
    pointed(choir_aisle, at(choir_aisle, 29.4, 31.9), .75, 1.7, 3.4)
    pointed(choir_aisle, at(choir_aisle, 29.4, 31.9), 1.05, 6.6, 10.0, lights=3)
    # side block between the aisles, three bays, with the high cross gable in the middle
    long = W(S, 12.1, 12.5, 29.4, 12.5)
    body(long, STONE, -3, AISLE)
    base(long)
    for x in (14.7, 26.8):
        u = at(long, 12.1, x)
        pointed(long, u, .85, 1.7, 3.4)
        pointed(long, u, 1.3, 6.4, 10.2, lights=3)
    front = W(S, 17.4, 12.55, 24.2, 12.55)
    body(front, STONE, AISLE - .4, 18.6)
    gable(front, 18.6, 9.2)
    pointed(front, front.L / 2, 1.9, 7.0, 13.4, .09, lights=4)
    face(S, GLASS, *[front.p(front.L / 2 + .75 * math.cos(math.pi * k / 6), 20.9 + .75 * math.sin(math.pi * k / 6), .05) for k in range(12)])
    portal(front, front.L / 2, 1.05, 2.5, 1.6)
    for x in (12.5, 17.0, 24.6, 29.0):
        pier(S, x, s * 12.5, 0, s, 18.6 if 16 < x < 26 else AISLE + .4, tip=3.4 if 16 < x < 26 else 2.6)
    for x, d in ((12.1, -1), (29.4, 1)):
        end = Wall(S, *((P(x, s * 8.3), P(x, s * 12.5)) if s * d > 0 else (P(x, s * 12.5), P(x, s * 8.3))))
        body(end, STONE, -3, AISLE)
        base(end)
        pointed(end, end.L / 2, .9, 6.6, 10.0)
        pier(S, x, s * 12.1, d, 0, AISLE + .4)
    # gable cheeks and the cross roof running into the main roof
    for x, d in ((17.4, -1), (24.2, 1)):
        cheek = Wall(S, *((P(x, s * 5), P(x, s * 12.5)) if s * d > 0 else (P(x, s * 12.5), P(x, s * 5))))
        cheek.face(STONE, 0, cheek.L, AISLE, 18.6)
    for x, d in ((17.2, 1), (24.4, -1)):
        outward(R, TILES, Q(20.8, s * 8, 15), Q(x, s * 12.4, 18.5), Q(x, 0, 18.5), Q(20.8, 0, 27.7), Q(20.8, s * 12.4, 27.7))
    # lean-to roofs of aisles and side blocks
    for x0, x1, y in ((-.2, 12.1, 8.55), (12.1, 17.4, 12.65), (24.2, 29.4, 12.65), (29.4, 34.4, 8.55)):
        rise = 15.9 if y < 9 else 17.6
        outward(R, COPPER if y > 9 else TILES, Q((x0 + x1) / 2, 0, 8), Q(x0, s * y, AISLE + .02), Q(x1, s * y, AISLE + .02), Q(x1, s * 5.15, rise), Q(x0, s * 5.15, rise))
    for x, d in ((12.1, -1), (29.4, 1)):
        outward(S, STONE, Q(20.8, s * 9, 14), Q(x, s * 5.15, AISLE), Q(x, s * 12.5, AISLE), Q(x, s * 5.15, 17.6))
    # clerestory
    high = W(N, 3, 5.17, 34.4, 5.17)
    body(high, STONE, AISLE, CLEAR)
    for x in (5.4, 9.2, 13.0, 15.9, 25.8, 28.7, 32.2):
        pointed(high, at(high, 3, x), .95, 17.9, 18.4, lights=2)
    for x in (3.5, 7.3, 11.1, 14.5, 27.2, 30.5):
        spire(N, x, s * 5.35, CLEAR - .4, .5, 1.0, 1.8)
    outward(R, TILES, Q(18, 0, 15), Q(3, s * 5.5, CLEAR), Q(34.4, s * 5.5, CLEAR), Q(34.4, 0, RIDGE), Q(3, 0, RIDGE))
# ends of the nave and of the lean-to roofs
outward(N, STONE, Q(18, 0, 15), Q(3, -5.17, 10), Q(3, 5.17, 10), Q(3, 5.17, CLEAR), Q(3, 0, RIDGE), Q(3, -5.17, CLEAR))
for s in (-1, 1):
    outward(N, STONE, Q(18, s * 7, 12), Q(-.2, s * 4.2, 10), Q(-.2, s * 8.4, 10), Q(-.2, s * 8.4, AISLE), Q(-.2, s * 4.2, 16.2))
    outward(N, STONE, Q(0, s * 5, 12), Q(-.2, s * 5.17, AISLE), Q(3, s * 5.17, AISLE), Q(3, s * 5.17, CLEAR), Q(-.2, s * 5.17, 15.9))
    outward(N, STONE, Q(18, s * 7, 12), Q(34.4, s * 5.1, 10), Q(34.4, s * 8.4, 10), Q(34.4, s * 8.4, AISLE), Q(34.4, s * 5.1, 15.9))
beam(R, TRIM, Q(3.5, 0, RIDGE), Q(34.2, 0, RIDGE), .3)
# gable over the choir arch, with its rose
east = Wall(N, P(34.4, -5.17), P(34.4, 5.17))
if east.n.dot(X) < 0:
    east = Wall(N, P(34.4, 5.17), P(34.4, -5.17))
east.face(STONE, 0, east.L, AISLE, CLEAR)
gable(east, CLEAR, RIDGE - CLEAR + .7)
c = [(east.L / 2 + 1.15 * math.cos(math.pi * k / 8), CLEAR + 2.9 + 1.15 * math.sin(math.pi * k / 8)) for k in range(16)]
face(N, TRIM, *[east.p(u + (u - east.L / 2) * .2, z + (z - CLEAR - 2.9) * .2, .06) for u, z in c])
face(N, GLASS, *[east.p(u, z, .09) for u, z in c])
for k in range(4):
    a = math.pi * k / 4
    beam(N, BAR, *[east.p(east.L / 2 + q * 1.15 * math.cos(a), CLEAR + 2.9 + q * 1.15 * math.sin(a), .12) for q in (-1, 1)], .1)

# ---- choir: ring of chapels, high polygon and flying buttresses ----------------------------------------------
C = 'Choir'
CX, STEP = 35.3, math.pi / 7
corner = lambda k, r: (CX + r * math.cos(k * STEP), -.2 + r * math.sin(k * STEP))
low = [(34.4, -8.4)] + [corner(k, 8.1) for k in (-3, -2, -1, 0, 1, 2, 3)] + [(34.4, 8.4)]
high = [(34.4, -5.1)] + [corner(k, 5.0) for k in (-3, -2, -1, 0, 1, 2, 3)] + [(34.4, 5.1)]
for i, (a, b) in enumerate(zip(low, low[1:])):
    w = Wall(C, P(*a), P(*b))
    body(w, STONE, -3, 12.0)
    base(w)
    if w.L > 2:
        pointed(w, w.L / 2, .75, 1.7, 3.5)
        pointed(w, w.L / 2, .95, 6.4, 9.2, lights=2)
        parapet(w, 12.0, .9)
for i, (a, b) in enumerate(zip(high, high[1:])):
    w = Wall(C, P(*a), P(*b))
    body(w, STONE, 12, 19.4)
    if w.L > 1.5:
        pointed(w, w.L / 2, .72, 14.4, 17.2, lights=2)
        parapet(w, 19.4, .8)
for (a, b), (d, e) in zip(zip(low, low[1:]), zip(high, high[1:])):
    face(R, COPPER, Q(*a, 12.05), Q(*b, 12.05), Q(*e, 14.0), Q(*d, 14.0))
for a, b in zip(high, high[1:]):
    face(R, COPPER, Q(*a, 19.45), Q(*b, 19.45), Q(34.4, 0, 22.6))
for k in range(-3, 4):
    n = (math.cos(k * STEP), math.sin(k * STEP))
    pier(C, *corner(k, 8.1), *n, 15.2, depth=1.5, tip=3.2)
    spire(C, *corner(k, 5.1), 19.2, .5, 1.1, 1.9)
    arc = [(5.0 + 3.6 * q, 17.8 - 3.1 * (q ** 1.8)) for q in (0, .2, .4, .6, .8, 1)]
    for (r0, z0), (r1, z1) in zip(arc, arc[1:]):
        beam(C, STONE, Q(*corner(k, r0), z0), Q(*corner(k, r1), z1), .42, .5)
    beam(C, TRIM, Q(*corner(k, 5.0), 18.6), Q(*corner(k, 8.7), 15.6), .4, .3)
for s in (-1, 1):   # stair turrets beside the choir
    cx, cy = 34.9, s * 8.9
    poly = [P(cx + 1.05 * math.cos(math.pi * k / 4), cy + 1.05 * math.sin(math.pi * k / 4)) for k in range(8)]
    for i, w in enumerate(walls(C, poly)):
        w.face(STONE, 0, w.L, -3, 16.2)
        w.box(TRIM, 0, w.L, 15.9, 16.2, 0, .14)
        for z in (4, 8.5, 12.5):
            if i % 2:
                w.face(GLASS, w.L / 2 - .12, w.L / 2 + .12, z, z + 1.1, .03)
        face(C, STONE, w.p(-.1, 16.2, .1), w.p(w.L + .1, 16.2, .1), Q(cx, cy, 20.2))

# ---- entrance front and its round stair towers ----------------------------------------------------------------
F = 'Entrance front'
for y0, y1 in ((-9.6, -4.4), (4.4, 9.6)):
    w = Wall(F, P(-5.6, y1), P(-5.6, y0))
    body(w, STONE, -3, 14.2)
    base(w)
    portal(w, w.L / 2, .85, 2.6, 1.2)
    pointed(w, w.L / 2, 1.05, 7.6, 10.4, lights=2)
    parapet(w, 14.2)
    q = (y0 + y1) / 2
    for a, b in ((-5.6, -2.9), (-.2, -2.9)):
        outward(F, COPPER, Q(-2.9, q, 10), Q(a, y0, 14.25), Q(a, y1, 14.25), Q(b, y1, 16.8), Q(b, y0, 16.8))
    for y, d in ((y0, -1), (y1, 1)):
        outward(F, STONE, Q(-2.9, q, 10), Q(-5.6, y, 14.2), Q(-.2, y, 14.2), Q(-2.9, y, 16.8))
        outward(F, STONE, Q(-2.9, q, 8), Q(-5.6, y, 0), Q(-.2, y, 0), Q(-.2, y, 14.2), Q(-5.6, y, 14.2))
    back = Wall(F, P(-.2, y0), P(-.2, y1))
    back.face(STONE, 0, back.L, 8, 14.25)
for s in (-1, 1):
    cx, cy = -3.1, s * 10.6
    ring = [P(cx + 2.55 * math.cos(math.pi * (k + .5) / 5), cy + 2.55 * math.sin(math.pi * (k + .5) / 5)) for k in range(10)]
    for i, w in enumerate(walls(F, ring)):
        body(w, STONE, -3, 13.4, .07)
        base(w)
        pointed(w, w.L / 2, .34, 2 + (i % 5) * .55, 3.6 + (i % 5) * .55, lights=1)
        pointed(w, w.L / 2, .34, 7.4 + (i % 5) * .55, 9.2 + (i % 5) * .55, lights=1)
        parapet(w, 13.4)
        face(F, COPPER, w.p(0, 13.5), w.p(w.L, 13.5), Q(cx, cy, 16.6))
    turning(F, GOLD, *P(cx, cy), [(0, 16.5), (.16, 16.8), (0, 17.1)], 8)

# ---- tower without its spire, as it has stood since the war ---------------------------------------------------
T = 'Tower'
square = [P(-3.9, -4.2), P(4.3, -4.2), P(4.3, 4.2), P(-3.9, 4.2)]
for w in walls(T, square):
    west = w.n.dot(X) < -.9
    if west:      # the tower front stands flush with the entrance front
        w = Wall(T, V(w.a) - X * 1.75, V(w.a) - X * 1.75 + w.d * w.L)
        for y in (-4.2, 4.2):
            outward(T, STONE, Q(0, 0, 10), Q(-5.65, y, -3), Q(-3.9, y, -3), Q(-3.9, y, 22.6), Q(-5.65, y, 22.6))
        face(T, TRIM, Q(-5.65, -4.2, 22.6), Q(-3.9, -4.2, 22.6), Q(-3.9, 4.2, 22.6), Q(-5.65, 4.2, 22.6))
    body(w, STONE, -3, 22.6)
    if west:
        base(w)
        portal(w, w.L / 2, 1.55, 3.6, 2.6)
        for k, m in ((2, TRIM), (1, DARK)):
            face(T, m, *[w.p(w.L / 2 + x, z, .05 + .03 * (2 - k)) for x, z in outline(2.35 + .25 * k, 11.0, 17.2)])
        pointed(w, w.L / 2, 2.2, 11.4, 17.2, .13, lights=4)
        for u in (.35, w.L - .35):
            w.box(STONE, u - .6, u + .6, -3, 8, 0, 1.2)
            w.box(STONE, u - .55, u + .55, 8, 16, 0, .9)
            w.box(STONE, u - .5, u + .5, 16, 22, 0, .6)
    parapet(w, 22.6, 1.1)
clock = [P(-3.5 if a < 0 else 3.7, b * 3.65) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
flat(T, DARK, turned(square), 22.7)
sides = walls(T, clock)
for i, w in enumerate(sides):     # clock storey, its corners cut back into the octagon
    face(T, STONE, w.p(0, 22.7), w.p(w.L, 22.7), w.p(w.L, 26.5), w.p(w.L - 2.1, 32.2, -.05), w.p(2.1, 32.2, -.05), w.p(0, 26.5))
    pointed(w, w.L / 2, 1.0, 23.6, 24.4, .05, lights=2)
    for r, m, o in ((1.32, TRIM, .10), (1.12, CLOCK, .13)):
        face(T, m, *[w.p(w.L / 2 + r * math.cos(math.pi * k / 10), 28.9 + r * math.sin(math.pi * k / 10), o) for k in range(20)])
    for k in range(12):
        a = math.pi * k / 6
        beam(T, GOLD, *[w.p(w.L / 2 + r * math.cos(a), 28.9 + r * math.sin(a), .16) for r in (.82, 1.04)], .09)
    for a, r in ((1.2, .85), (2.7, .6)):
        beam(T, GOLD, w.p(w.L / 2, 28.9, .18), w.p(w.L / 2 + r * math.cos(a), 28.9 + r * math.sin(a), .18), .09)
    for a, b in ((-1.7, 0), (1.7, 0)):
        beam(T, TRIM, w.p(w.L / 2 + a, 30.2, .15), w.p(w.L / 2 + b, 33.0, .15), .26)
    n = sides[(i + 1) % 4]     # sloping facet on the corner between two faces
    outward(T, STONE, Q(0, 0, 29), w.p(w.L, 26.5), n.p(2.1, 32.2, -.05), w.p(w.L - 2.1, 32.2, -.05))
for a in (-1, 1):
    for b in (-1, 1):
        spire(T, a * 3.6 + .15, b * 3.75, 22.6, 1.0, 6.2, 5.2)
RO = 3.72
octo = lambda r, k: (.15 + r * math.cos(math.pi * (k + .5) / 4), r * math.sin(math.pi * (k + .5) / 4))
for k in range(8):
    w = Wall(T, P(*octo(RO, k)), P(*octo(RO, k + 1)))
    w.face(STONE, 0, w.L, 31.6, 34.0)
    w.box(TRIM, 0, w.L, 33.8, 34.1, -.1, .16)
    # open belfry: slender piers with tall pointed arches, sky between them
    half, z0, spring, head = w.L / 2 - .48, 34.1, 40.2, 42.9
    for u0, u1 in ((0, .48), (w.L - .48, w.L)):
        w.box(STONE, u0, u1, z0, head, -.55, 0)
    arc = outline(half, z0, spring)[2:]
    for (x0, a0), (x1, a1) in zip(arc, arc[1:]):
        for o, flip in ((0, 1), (-.55, -1)):
            face(T, STONE, *[w.p(w.L / 2 + x, z, o) for x, z in ((x1, a1), (x0, a0), (x0, head), (x1, head))][::flip])
        face(T, STONE, *[w.p(w.L / 2 + x, z, o) for x, z, o in ((x0, a0, 0), (x1, a1, 0), (x1, a1, -.55), (x0, a0, -.55))])
    w.box(BAR, w.L / 2 - .07, w.L / 2 + .07, z0, spring + half, -.35, -.2)
    w.box(BAR, .48, w.L - .48, 37.1, 37.3, -.35, -.2)
    parapet(w, z0, 1.0)
    w.box(TRIM, -.1, w.L + .1, head, head + .45, -.6, .3)
    parapet(Wall(T, P(*octo(RO + .2, k)), P(*octo(RO + .2, k + 1))), head + .45, 1.55)
    spire(T, *octo(RO + .1, k), 33.6, .5, 7.2, 1.9)
flat(T, DARK, turned([P(*octo(RO - .1, k)) for k in range(8)]), 34.05)
flat(T, COPPER, turned([P(*octo(RO + .1, k)) for k in range(8)]), 43.0)
under = turned([P(*octo(RO - .5, k)) for k in range(8)])[::-1]
face(T, DARK, *[(*p, 42.85) for p in under])
turning(T, DARK, *P(.15, 0), [(0, 35.2), (1.15, 35.3), (.95, 35.7), (.7, 36.6), (.35, 37.0), (0, 37.1)], 14)     # bell
beam(T, DARK, Q(-3.2, 0, 37.3), Q(3.5, 0, 37.3), .3)

T0 = 277.6
RELIEF = ([-60, -40, -20, 0, 20, 40, 60], [-60, -40, -20, 0, 20, 40, 60], [[z - T0 for z in r] for r in (
    (278.9, 278.3, 277.7, 277.3, 276.8, 276.6, 276.7), (279.0, 278.5, 277.9, 277.5, 276.9, 276.6, 276.6),
    (279.0, 278.5, 277.9, 277.6, 276.9, 276.6, 276.5), (278.9, 278.4, 277.9, 277.6, 277.0, 276.7, 276.6),
    (278.6, 278.2, 277.8, 277.6, 277.1, 277.0, 276.9), (278.5, 278.1, 277.7, 277.5, 277.2, 277.1, 277.1),
    (278.2, 277.8, 277.5, 277.4, 277.2, 277.2, 277.4))])
settle(*RELIEF)
finish('johanneskirche', '48.7733299, 9.1645932; x east, y north, z = 0 at 277.6 m above sea level',
       'Outline © OpenStreetMap contributors (ODbL); heights and façades after photographs, belfry about 45 m high',
       (('1 Across the lake', (74, -38, 3), (2, 0, 16), 30), ('2 Tower front', (-34, 72, 3), (-9, 15, 21), 30),
        ('3 Choir', (32, -72, 14), (2, -6, 14), 34), ('4 From above', (-70, -45, 62), (0, 0, 14), 34)),
       ground=(.14, .19, .08), sun=(50, 115), relief=RELIEF)

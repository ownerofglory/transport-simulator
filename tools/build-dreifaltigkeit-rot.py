"""Build the church Zur Heiligen Dreifaltigkeit in Stuttgart-Rot from its OpenStreetMap outline; façades and heights follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, masonry, mat, pick, settle, start, walls

start('Heilige Dreifaltigkeit Stuttgart-Rot')

STONES = [mat('Red sandstone', (.43, .20, .145), .92), mat('Brown sandstone', (.34, .165, .12), .92),
          mat('Pink sandstone', (.52, .29, .22), .92), mat('Yellow sandstone', (.58, .43, .26), .92)]
RENDER = mat('Cream render', (.78, .74, .62), .9)
WHITE = mat('White concrete', (.76, .75, .71), .8)
TILE = mat('Dark brown tiles', (.13, .09, .075), .9)
RED = mat('Red tiles', (.42, .15, .085), .88)
COPPER = mat('Green copper roof', (.22, .40, .35), .75, .1)
DARK = mat('Dark metal edge', (.045, .045, .045), .6, .3)
GLASS = mat('Church windows', (.05, .065, .08), .25, .3)
WOOD = mat('Dark timber doors', (.10, .06, .042), .8)
SIDING = mat('Green-brown boards', (.17, .16, .095), .9)
LOUVRE = mat('Belfry louvres', (.20, .19, .165), .85)
STEP = mat('Red paving steps', (.36, .19, .15), .95)
MOSAIC = [STONES[0], STONES[1], STONES[2], mat('Grey mosaic stone', (.42, .40, .36), .9), mat('Pale mosaic stone', (.62, .56, .46), .9), DARK]

# OSM way 146717470, © OpenStreetMap contributors (ODbL), metres around 48.83239, 9.19136, on the axes of the nave
C, S = math.cos(math.radians(2.6)), math.sin(math.radians(2.6))
P = lambda x, y: (C * x - S * y, S * x + C * y)
Q = lambda x, y, z: (*P(x, y), z)
box4 = lambda x0, x1, y0, y1: [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)]     # sides: south, east, north, west
DEEP, EAVE, RIDGE = -3, 13.8, 17.2


def stones(w, u0, u1, z0, z1, top=None, course=.62, seed=1):
    masonry(w, STONES, u0, u1, z0, z1, top, course, seed)


# ---- nave ------------------------------------------------------------------------------------------------------------------------
N = 'Nave'
south, east, north, west = walls(N, box4(-31.8, 10.2, 2.1, 17.9))
gable = lambda u: RIDGE - (RIDGE - EAVE) * abs(u - 7.9) / 7.9
for k, w in enumerate((east, west)):
    stones(w, 0, w.L, 0, RIDGE, gable, seed=3 + k)
    for m in (STONES[1],):
        w.face(m, 0, w.L, DEEP, 0)
for w in (south, north):
    w.face(STONES[1], 0, w.L, DEEP, 0)
stones(south, 0, 1.4, 0, EAVE, seed=5)
south.face(RENDER, 1.4, south.L - 5.2, 0, EAVE)
south.face(GLASS, south.L - 5.2, south.L - .8, 6, EAVE - .5, -.25)      # tall chancel light beside the tower
south.face(RENDER, south.L - 5.2, south.L - .8, 0, 6)
south.face(RENDER, south.L - 5.2, south.L - .8, EAVE - .5, EAVE)
south.face(RENDER, south.L - .8, south.L, 0, EAVE)
for u in (south.L - 5.2, south.L - 4.1, south.L - 3.0, south.L - 1.9, south.L - .8):
    south.box(WHITE, u - .07, u + .07, 6, EAVE - .5, -.25, .04)
south.shelf(WHITE, south.L - 5.2, south.L - .8, 6, -.25, 0, True)
north.face(RENDER, 1.4, north.L - 1.4, 0, EAVE)
stones(north, 0, 1.4, 0, EAVE, seed=6)
stones(north, north.L - 1.4, north.L, 0, EAVE, seed=8)
for k in range(9):
    u = 5 + 4 * k
    north.box(WHITE, u - .85, u + .85, 7.4, 12.4, 0, .07)
    north.face(GLASS, u - .7, u + .7, 7.55, 12.25, .08)
    for z in (8.7, 9.9, 11.1):
        north.box(WHITE, u - .7, u + .7, z - .04, z + .04, .08, .12)
for k in range(4):                                                      # strips of glass in the west gable, on the side of the tower
    u = 9.6 + 1.0 * k
    west.face(GLASS, u, u + .8, 1.2, gable(u + .8) - .9, .05)
    west.box(WHITE, u - .1, u, 1.2, gable(u) - .3, .02, .16)
    for z in (3.2, 5.2, 7.2, 9.2, 11.2):
        west.box(DARK, u, u + .8, z - .03, z + .03, .05, .09)
west.box(WHITE, 13.5, 13.6, 1.2, gable(13.6) - .3, .02, .16)
x0, x1, OV = -32.4, 10.7, .55
drop = OV * (RIDGE - EAVE) / 7.9
for y, s in ((2.1 - OV, 1), (17.9 + OV, -1)):
    a, b, c, d = Q(x0, y, EAVE - drop + .25), Q(x1, y, EAVE - drop + .25), Q(x1, 10, RIDGE + .25), Q(x0, 10, RIDGE + .25)
    face(N, TILE, *((a, b, c, d) if s > 0 else (d, c, b, a)))
    lower = [(*p[:2], p[2] - .22) for p in (a, b, c, d)]
    face(N, DARK, *(lower[::-1] if s > 0 else lower))
    beam(N, DARK, Q(x0, y, EAVE - drop + .15), Q(x1, y, EAVE - drop + .15), .2)
    for x in (x0, x1):
        beam(N, DARK, Q(x, y, EAVE - drop + .14), Q(x, 10, RIDGE + .14), .12, .3)
    for k in range(1, 12):                                             # rows of tiles
        t = k / 12
        yy, z = y + (10 - y) * t, EAVE - drop + .27 + (RIDGE - EAVE + drop) * t
        face(N, DARK, *[Q(*q) for q in ((x0, yy - .03, z), (x1, yy - .03, z), (x1, yy + .03, z + .01), (x0, yy + .03, z + .01))])


def inside(q, poly):
    r = False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > q[1]) != (by > q[1]) and q[0] < (bx - ax) * (q[1] - ay) / (by - ay) + ax:
            r = not r
    return r


def mosaic(u, z, scale, *shapes, cell=.2):
    "figures of coloured stone laid into the render"
    for n, shape in enumerate(shapes):
        xs, ys = [p[0] * scale for p in shape], [p[1] * scale for p in shape]
        poly = list(zip(xs, ys))
        for j in range(int(min(ys) / cell) - 1, int(max(ys) / cell) + 2):
            for i in range(int(min(xs) / cell) - 1, int(max(xs) / cell) + 2):
                a, b = (i + .5 * (j % 2)) * cell, j * cell
                if inside((a + cell / 2, b + cell / 2), poly):
                    m = MOSAIC[int(pick(i, j, n, u) * 5.6)]
                    south.face(m, u + a + .015, u + a + cell - .015, z + b + .015, z + b + cell - .015, .03)


disc = lambda x, y, r: [(x + r * math.cos(a * math.pi / 5), y + r * math.sin(a * math.pi / 5)) for a in range(10)]
robe = [(-.75, 0), (-.65, 2.2), (-1.0, 3.2), (-.5, 4.1), (.4, 4.1), (.75, 3.2), (1.35, 3.9), (1.5, 3.6), (.8, 2.4), (.6, 0)]
mosaic(5.2, 6.7, 1, robe, disc(-.05, 4.6, .55))
mosaic(8.0, 6.5, 1, [(-x, y) for x, y in robe], disc(.05, 4.5, .55))
mosaic(6.6, 6.7, 1, disc(0, 5.4, .72))
mosaic(15.6, 5.9, .62, robe, disc(-.05, 4.65, .6), cell=.15)
mosaic(20.2, 10.2, .9, [(-1.8, .2), (-.9, 1.5), (.4, 1.9), (2.6, 1.6), (1.5, 1.1), (2.9, .5), (1.0, .5), (.1, -.2), (-.6, .5)], disc(-.7, 2.0, .45),
       [(-1.9, -1.0), (-1.6, -1.0), (-1.6, .7), (-1.9, .7)], [(-2.4, 0), (-1.1, 0), (-1.1, .35), (-2.4, .35)], cell=.17)

# ---- low aisle with the entrance ------------------------------------------------------------------------------------------------------
A = 'Aisle and entrance'
front, _, _, end = walls(A, box4(-28.3, 6.2, -4.05, 2.1))
for w, a, b in ((front, 0, 2.2), (front, 8.6, front.L), (end, 0, end.L)):
    stones(w, a, b, 0, 4.3, seed=11 + a)
for w in (front, end):
    w.face(STONES[1], 0, w.L, DEEP, 0)
front.face(WOOD, 2.2, 8.6, 0, 3.9, -1.6)
front.face(STONES[2], 2.2, 8.6, 3.9, 4.3)
front.shelf(DARK, 2.2, 8.6, 3.9, -1.6, 0)
front.shelf(STEP, 2.2, 8.6, .02, -1.6, 0, True)
for u, s in ((2.2, 1), (8.6, -1)):
    q = [front.p(u, 0, 0), front.p(u, 0, -1.6), front.p(u, 3.9, -1.6), front.p(u, 3.9, 0)]
    face(A, STONES[1], *q[::s])
for k in range(4):                                                     # glazed double doors
    a = 2.55 + 1.5 * k
    for j in range(5):
        front.face(GLASS, a + .12, a + 1.28, .5 + .64 * j, .98 + .64 * j, -1.56)
    front.box(DARK, a - .06, a + .02, 0, 3.7, -1.6, -1.5)
front.box(STEP, 1.8, 9.0, -.4, .02, 0, .9)
for k in range(7):
    u = 11.2 + 3.35 * k
    front.box(WHITE, u - .5, u + .5, 1.45, 3.05, 0, .06)
    front.face(GLASS, u - .4, u + .4, 1.55, 2.95, .07)
face(A, COPPER, Q(-28.9, -4.7, 4.5), Q(6.6, -4.7, 4.5), Q(6.6, 2.1, 5.3), Q(-28.9, 2.1, 5.3))
face(A, DARK, Q(-28.9, -4.7, 4.3), Q(-28.9, 2.1, 4.3), Q(6.6, 2.1, 4.3), Q(6.6, -4.7, 4.3))
for a, b in (((-28.9, -4.7, 4.4), (6.6, -4.7, 4.4)), ((-28.9, -4.7, 4.4), (-28.9, 2.1, 5.2)), ((6.6, -4.7, 4.4), (6.6, 2.1, 5.2))):
    beam(A, DARK, Q(*a), Q(*b), .12, .24)
face(A, DARK, Q(-28.9, 2.1, 4.3), Q(-28.9, -4.7, 4.3), Q(-28.9, -4.7, 4.5), Q(-28.9, 2.1, 5.3))
for k in range(1, 18):                                                 # standing seams
    x = -28.9 + 35.5 * k / 18
    beam(A, COPPER, Q(x, -4.7, 4.53), Q(x, 2.1, 5.33), .07)

# ---- bell tower: stone on two sides, a white panel with belfry and clock on the others -------------------------------------------------------
T, TOP = 'Bell tower', 34.0
sides = walls(T, box4(2.2, 7.6, -17.4, -12.3))
for k, w in enumerate(sides):
    w.face(STONES[1], 0, w.L, DEEP, 0)
    if k in (0, 2):
        stones(w, 0, w.L, 0, TOP, course=.55, seed=20 + k)
        for u in (w.L / 2 - .3, w.L / 2 + .3):
            w.face(DARK, u - .07, u + .07, 25.5, 32, .03)
        continue
    a, b = 1.45, w.L - 1.45
    stones(w, 0, a, 0, TOP, course=.55, seed=20 + k)
    stones(w, b, w.L, 0, TOP, course=.55, seed=30 + k)
    w.face(RENDER, a, b, 0, 23.6, -.35)
    w.face(LOUVRE, a, b, 23.6, TOP - .4, -.35)
    for u, s in ((a, 1), (b, -1)):
        q = [w.p(u, 0, 0), w.p(u, 0, -.35), w.p(u, TOP, -.35), w.p(u, TOP, 0)]
        face(T, STONES[1], *q[::s])
    for u0, u1, z0, z1 in ((a, a + .16, 23.4, TOP - .3), (b - .16, b, 23.4, TOP - .3), (a, b, 23.4, 23.62), (a, b, TOP - .5, TOP - .3)):
        w.box(WHITE, u0, u1, z0, z1, -.35, .1)
    for j in range(17):
        z = 24.1 + .55 * j
        w.box(LOUVRE, a + .16, b - .16, z, z + .1, -.35, -.18)
    w.face(DARK, w.L / 2 - .45, w.L / 2 + .45, 26.0, 30.4, -.16)
    for h in range(12):                                                # clock without a dial
        d = math.pi * h / 6
        c, s = math.cos(d), math.sin(d)
        p = lambda r, t: w.p(w.L / 2 + r * c - t * s, 20.6 + r * s + t * c, -.3)
        face(T, DARK, p(.72, -.05), p(1.02, -.05), p(1.02, .05), p(.72, .05))
    for d, r in ((.55, .85), (3.65, .62)):
        c, s = math.cos(d), math.sin(d)
        p = lambda q, t: w.p(w.L / 2 + q * c - t * s, 20.6 + q * s + t * c, -.28)
        face(T, DARK, p(-.1, -.045), p(r, -.045), p(r, .045), p(-.1, .045))
flat(T, DARK, box4(2.2, 7.6, -17.4, -12.3), TOP - .35)
for w in (sides[0], sides[2]):
    w.box(DARK, -.05, w.L + .05, TOP - .02, TOP + .1, -1.4, .06)
beam(T, WHITE, Q(4.9, -14.85, TOP - .4), Q(4.9, -14.85, TOP + 2.7), .2)
beam(T, WHITE, Q(4.9, -15.75, TOP + 1.75), Q(4.9, -13.95, TOP + 1.75), .2)

# ---- parish rooms -------------------------------------------------------------------------------------------------------------------------
H = 'Parish rooms'


def room(x0, x1, y0, y1, z, wall, base=0.0):
    ws = walls(H, box4(x0, x1, y0, y1))
    for w in ws:
        w.face(STONES[1], 0, w.L, DEEP, .8)
        w.face(wall, 0, w.L, .8, z)
        n = int(w.L / 2.6)
        for k in range(n):
            u = w.L * (k + .5) / n
            w.box(WHITE, u - .75, u + .75, z - 2.0, z - .6, 0, .06)
            w.face(GLASS, u - .67, u - .04, z - 1.92, z - .68, .07)
            w.face(GLASS, u + .04, u + .67, z - 1.92, z - .68, .07)
    return ws


room(8.0, 29.1, -14.1, -4.1, 3.3, SIDING)
for a, b, zb, m in (((7.6, -14.7), (29.6, -4.0), 5.6, RED),):
    z = 3.25
    face(H, m, Q(a[0], a[1], z), Q(b[0], a[1], z), Q(b[0], b[1], zb), Q(a[0], b[1], zb))
    face(H, DARK, Q(a[0], a[1], z - .12), Q(a[0], b[1], z - .12), Q(b[0], b[1], z - .12), Q(b[0], a[1], z - .12))
    for x, s in ((8.0, 1), (29.1, -1)):
        q = [Q(x, -14.1, 3.2), Q(x, -4.1, 3.2), Q(x, -4.1, zb - .05), Q(x, -14.1, 3.3)]
        face(H, SIDING, *q[::-s])
    for k in range(1, 9):
        t = k / 9
        y, zz = a[1] + (b[1] - a[1]) * t, z + (zb - z) * t + .02
        face(H, STONES[0], Q(a[0], y - .04, zz - .01), Q(b[0], y - .04, zz - .01), Q(b[0], y + .04, zz + .01), Q(a[0], y + .04, zz + .01))
    beam(H, DARK, Q(a[0], a[1], z), Q(b[0], a[1], z), .16)
room(15.1, 32.2, -4.1, 6.7, 5.7, RENDER)
for y, s in ((-4.7, 1), (7.3, -1)):
    a, b, c, d = Q(14.7, y, 5.6), Q(32.7, y, 5.6), Q(32.7, 1.3, 8.4), Q(14.7, 1.3, 8.4)
    face(H, TILE, *((a, b, c, d) if s > 0 else (d, c, b, a)))
    low = [(*p[:2], p[2] - .15) for p in (a, b, c, d)]
    face(H, DARK, *(low[::-1] if s > 0 else low))
    beam(H, DARK, Q(14.7, y, 5.55), Q(32.7, y, 5.55), .16)
face(H, RENDER, Q(15.1, 6.7, 5.7), Q(15.1, -4.1, 5.7), Q(15.1, 1.3, 8.2))
face(H, RENDER, Q(32.2, -4.1, 5.7), Q(32.2, 6.7, 5.7), Q(32.2, 1.3, 8.2))
room(6.2, 15.1, -4.1, 2.1, 4.2, RENDER)
flat(H, DARK, box4(6.2, 15.3, -4.3, 2.1), 4.25)
for w in walls(H, box4(6.2, 15.3, -4.3, 2.1)):
    w.box(DARK, 0, w.L, 4.05, 4.3, -.1, .08)

XS = list(range(-60, 61, 20))
Z0 = 283.9
ROWS = [[z - Z0 for z in r] for r in (
    (285.1, 285.4, 285.4, 285.1, 284.8, 284.9, 285.3), (284.6, 284.9, 284.9, 284.7, 284.4, 284.4, 284.8),
    (284.2, 284.5, 284.5, 284.2, 284.0, 284.0, 284.2), (283.6, 283.9, 283.9, 283.7, 283.5, 283.5, 283.7),
    (283.0, 283.2, 283.2, 283.1, 283.0, 283.0, 283.1), (282.2, 282.4, 282.5, 282.5, 282.4, 282.4, 282.5),
    (281.5, 281.6, 281.7, 281.8, 281.9, 281.9, 281.8))]
settle(XS, XS, ROWS)
finish('dreifaltigkeit-rot', '48.83239, 9.19136; x east, y north, z = 0 at 283.9 m above sea level',
       'Outline © OpenStreetMap contributors (ODbL); façades and heights after photographs',
       (('1 From the stop', (-48, -72, 3), (-6, 0, 14), 26), ('2 Entrance', (-36, -24, 2.2), (-14, 2, 6.5), 24),
        ('3 Tower', (-26, -52, 3), (4, -14, 20), 34), ('4 West gable', (-72, 14, 4), (0, 4, 12), 32),
        ('5 From above', (48, -58, 46), (0, 0, 6), 32), ('6 North side', (-10, 74, 14), (-4, 0, 9), 28)),
       ground=(.22, .25, .17), sun=(50, -28), relief=(XS, XS, ROWS))

"""Build the Lutherkirche in Bad Cannstatt (1900) from its OpenStreetMap outline; heights and façades follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, grid, hip, mat, outward, settle, start, turned, turning, walls

start('Lutherkirche Bad Cannstatt')

BRICK = mat('Yellow-orange brick', (.47, .245, .115), .92)
COURSE = mat('Darker brick courses', (.35, .17, .085), .94)
STONE = mat('Sandstone trim', (.40, .31, .19), .9)
BASE = mat('Rough sandstone base', (.27, .21, .14), .95)
WHITE = mat('White niches', (.66, .62, .52), .88)
TILES = mat('Red-brown tiles', (.155, .062, .045), .9)
DARKTILE = mat('Dark tiles', (.075, .058, .052), .9)
SLATE = mat('Slate spire', (.052, .058, .07), .6, .15)
GLASS = mat('Church glass', (.04, .055, .075), .15, .3)
DOOR = mat('Dark doors', (.085, .045, .025), .8)
LOUVRE = mat('Sound louvres', (.055, .035, .025), .9)
CLOCK = mat('White clock face', (.68, .65, .57), .6)
GOLD = mat('Gilding', (.62, .40, .08), .35, .7)
IRON = mat('Black iron', (.03, .03, .035), .5, .5)

# OSM ways 109928073, 108046119 and 1322132886, © OpenStreetMap contributors (ODbL), metres around 48.80426, 9.22396,
# turned onto the church's own axes: x from the front to the choir, y from the street-corner turret to the tower side.
O, X, Y = V((-16.4, 11.9)), V((.28, -.96)), V((.96, .28))
P = lambda x, y: tuple(O + X * x + Y * y)
Q = lambda x, y, z: (*P(x, y), z)
MIDY, WIDE, EAVE, RIDGE, END = 8.35, 16.7, 13.0, 23.4, 35.4
DEEP = -3


def outline(half, z0, spring):
    "two arcs, each struck from the opposite springing point"
    side = [(2 * half * math.cos(t) - half, 2 * half * math.sin(t)) for t in (0, .26, .52, .78)]
    return [(-half, z0), (half, z0)] + [(x, spring + y) for x, y in side] + [(0, spring + half * math.sqrt(3))] + [(-x, spring + y) for x, y in side[::-1]]


def rounded(half, z0, spring, n=10):
    return [(-half, z0), (half, z0)] + [(half * math.cos(math.pi * k / n), spring + half * math.sin(math.pi * k / n)) for k in range(n + 1)]


def opening(w, u, half, z0, spring, shape=outline, fill=GLASS, o=.02, trim=.22, lights=2):
    face(w.g, STONE, *[w.p(u + x, z, o + .03) for x, z in shape(half + trim, z0 - trim, spring)])
    face(w.g, fill, *[w.p(u + x, z, o + .06) for x, z in shape(half, z0, spring)])
    if fill is GLASS:
        for k in range(1, lights):
            x = -half + 2 * half * k / lights
            w.box(STONE, u + x - .06, u + x + .06, z0, spring + half * .5, o + .05, o + .13)
        if spring - z0 > 3:
            for k in range(1, int((spring - z0) / 1.6)):
                w.face(IRON, u - half, u + half, z0 + 1.6 * k - .02, z0 + 1.6 * k + .02, o + .075)


def brick(w, z0, z1):
    w.face(BRICK, 0, w.L, z0, z1)
    for k in range(int((z1 - z0) / 1.5)):
        w.face(COURSE, 0, w.L, z0 + 1.5 * k + .7, z0 + 1.5 * k + .78, .012)


def foot(w):
    w.box(BASE, 0, w.L, DEEP, 1.1, 0, .16)


def disc(w, u, z, r, o, m, n=20):
    face(w.g, m, *[w.p(u + r * math.cos(2 * math.pi * k / n), z + r * math.sin(2 * math.pi * k / n), o) for k in range(n)])


def rose(w, u, z, r):
    disc(w, u, z, r + .35, .06, STONE, 28)
    disc(w, u, z, r, .09, GLASS, 28)
    for k in range(10):
        a, b = math.pi * k / 5, math.pi * (k + .5) / 5
        beam(w.g, STONE, w.p(u + .5 * math.cos(a), z + .5 * math.sin(a), .14), w.p(u + r * math.cos(a), z + r * math.sin(a), .14), .13, .1)
        ring = [(u + r * .78 * math.cos(b) + r * .2 * math.cos(t), z + r * .78 * math.sin(b) + r * .2 * math.sin(t)) for t in (0, 1.57, 3.14, 4.71)]
        for (x0, z0), (x1, z1) in zip(ring, ring[1:] + ring[:1]):
            beam(w.g, STONE, w.p(x0, z0, .13), w.p(x1, z1, .13), .07, .06)
    for k in range(12):
        a, b = math.pi * k / 6, math.pi * (k + 1) / 6
        beam(w.g, STONE, w.p(u + .5 * math.cos(a), z + .5 * math.sin(a), .14), w.p(u + .5 * math.cos(b), z + .5 * math.sin(b), .14), .12, .1)


def cross(x, y, z, h=1.1, g='Finials'):
    beam(g, STONE, Q(x, y, z - .2), Q(x, y, z + h), .16)
    beam(g, STONE, Q(x - .28, y, z + h * .65), Q(x + .28, y, z + h * .65), .16)
    beam(g, STONE, Q(x, y - .28, z + h * .65), Q(x, y + .28, z + h * .65), .16)


def buttress(g, x, y, dx, dy, top, wide=1.0, deep=1.0, cap=True):
    "stepped brick pier with sloping stone weatherings"
    t = (-dy, dx)
    a, b = P(x - t[0] * wide / 2, y - t[1] * wide / 2), P(x + t[0] * wide / 2, y + t[1] * wide / 2)
    w = Wall(g, a, b)
    if w.n.dot(X * dx + Y * dy) < 0:
        w = Wall(g, b, a)
    steps = [(DEEP, 1.1, deep + .15, BASE), (1.1, top * .55, deep, BRICK), (top * .55, top, deep * .62, BRICK)]
    for i, (z0, z1, d, m) in enumerate(steps):
        w.box(m, 0, w.L, z0, z1, -.1, d)
        d2 = steps[i + 1][2] if i < 2 else 0
        rise = .15 if i == 0 else .8
        face(g, STONE, w.p(-.06, z1, d + .08), w.p(w.L + .06, z1, d + .08), w.p(w.L + .06, z1 + rise, d2), w.p(-.06, z1 + rise, d2))
        for u, way in ((-.06, 1), (w.L + .06, -1)):
            face(g, STONE, *[w.p(u, z1, d2), w.p(u, z1, d + .08), w.p(u, z1 + rise, d2)][::way])


def pinnacle(x, y, z, wide, shaft, tip, g='Finials'):
    poly = [P(x + a * wide / 2, y + b * wide / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for w in walls(g, poly):
        w.face(BRICK, 0, w.L, z, z + shaft)
        face(g, STONE, w.p(-.08, z + shaft, .08), w.p(w.L + .08, z + shaft, .08), w.p(w.L / 2, z + shaft + wide, .06))
        face(g, STONE, w.p(0, z + shaft), w.p(w.L, z + shaft), Q(x, y, z + shaft + tip))
    cross(x, y, z + shaft + tip - .1, .8)


# ---- nave with its street front -------------------------------------------------------------------------------------------------------
N = 'Nave'
front = Wall(N, P(0, WIDE), P(0, 0))
y = lambda v: WIDE - v
brick(front, DEEP, EAVE)
foot(front)
apex = RIDGE + .5
face(N, BRICK, front.p(0, EAVE), front.p(WIDE, EAVE), front.p(WIDE / 2, apex))
rose(front, WIDE / 2, 13.2, 2.35)
for k in range(-6, 7):                       # tall white niches that follow the gable
    u = WIDE / 2 + k * 1.02
    top = apex - abs(u - WIDE / 2) * (apex - EAVE) / (WIDE / 2) - 1.7
    low = 16.4 if abs(k) < 3 else max(EAVE - 1.5, 13.4)
    if top - low > .7:
        face(N, WHITE, *[front.p(u + x, z, .05) for x, z in rounded(.3, low, top - .3, 6)])
for a, b in ((-.4, WIDE / 2), (WIDE + .4, WIDE / 2)):
    beam(N, STONE, front.p(a, EAVE - .2, -.1), front.p(b, apex + .35, -.1), .8, .35)
cross(.2, MIDY, apex + .4, 1.5)
for v in (3.4, 13.4):
    opening(front, y(v), .32, 9.2, 10.6, fill=GLASS, lights=1, trim=.15)
    opening(front, y(v), .3, 4.8, 6.0, fill=GLASS, lights=1, trim=.15)
front.box(STONE, 0, WIDE, 8.0, 8.25, 0, .16)
# main portal with its gable
for k, m in ((3, STONE), (2, BRICK), (1, STONE)):
    face(N, m, *[front.p(y(MIDY) + x, z, .5 + .04 * (3 - k)) for x, z in outline(1.35 + .3 * k, 0, 2.7)])
face(N, DOOR, *[front.p(y(MIDY) + x, z, .66) for x, z in outline(1.35, .2, 2.7)])
c = y(MIDY)
front.box(BRICK, c - 2.9, c - 2.25, DEEP, 4.6, 0, .8)
front.box(BRICK, c + 2.25, c + 2.9, DEEP, 4.6, 0, .8)
face(N, BRICK, front.p(c - 2.6, DEEP, .48), front.p(c + 2.6, DEEP, .48), front.p(c + 2.6, 4.6, .48), front.p(c, 9.2, .48), front.p(c - 2.6, 4.6, .48))
for s in (-1, 1):
    beam(N, STONE, front.p(c + s * 2.9, 4.4, .4), front.p(c, 9.6, .4), .75, .3)
    p = front.p(c + s * 2.57, 0, .4)
    turning(N, STONE, p[0], p[1], [(.38, 4.6), (.38, 5.4), (0, 7.3)], 6, False)
disc(front, c, 6.6, .55, .55, STONE, 12)
disc(front, c, 6.6, .38, .58, COURSE, 12)
beam(N, STONE, front.p(c, 9.4, .4), front.p(c, 10.6, .4), .16)
beam(N, STONE, front.p(c - .3, 10.1, .4), front.p(c + .3, 10.1, .4), .14)
buttress(N, 0, 2.2, -1, 0, 12.4, 1.0, 1.6)
buttress(N, 0, 12.1, -1, 0, 7.6, .8, .7)
buttress(N, 0, 4.8, -1, 0, 7.6, .8, .7)
pinnacle(.7, .7, EAVE - .2, 1.2, 2.8, 3.6)
# side towards the turret: six bays of tall windows under a small arcade
west = Wall(N, P(0, 0), P(END, 0))
brick(west, DEEP, EAVE)
foot(west)
west.box(STONE, 0, END, EAVE - .35, EAVE, 0, .4)
for k in range(int(END / .8)):
    west.box(STONE, .2 + .8 * k, .5 + .8 * k, EAVE - .8, EAVE - .35, 0, .22)
piers = (11.25, 15.35, 19.2, 23.25, 27.5, 31.35)
for x in piers:
    buttress(N, x, 0, 0, -1, 10.6, 1.0, .95)
for a, b in zip((8.2, *piers), (*piers, END + .4)):
    m = (a + b) / 2
    opening(west, m, .95, 5.0, 9.0, lights=2)
    for d in (-.7, .7):
        opening(west, m + d, .32, 1.8, 2.9, rounded, lights=1, trim=.14)
# roof, dark towards the street front and red-brown on the other side
Rf = 'Roofs'
mid = Q(18, MIDY, EAVE)
over = .55
slope = (RIDGE - EAVE) / MIDY
for s, m in ((-1, DARKTILE), (1, TILES)):
    e = MIDY + s * (MIDY + over)
    outward(Rf, m, mid, Q(.3, e, EAVE - over * slope + .25), Q(END - .3, e, EAVE - over * slope + .25), Q(END - .3, MIDY, RIDGE + .25), Q(.3, MIDY, RIDGE + .25))
    for k in range(1, 9):
        t = k / 9
        v, z = e + (MIDY - e) * t, EAVE - over * slope + .25 + (RIDGE - EAVE + over * slope) * t
        beam(Rf, SLATE if s < 0 else DARKTILE, Q(.3, v, z + .02), Q(END - .3, v, z + .02), .07, .05)
beam(Rf, STONE, Q(.3, MIDY, RIDGE + .3), Q(END - .3, MIDY, RIDGE + .3), .3, .25)
east = Wall(N, P(END, WIDE), P(7.6, WIDE))
brick(east, 6, EAVE)
rear = Wall(N, P(END, 0), P(END, WIDE))
brick(rear, DEEP, EAVE)
foot(rear)
face(N, BRICK, rear.p(0, EAVE), rear.p(WIDE, EAVE), rear.p(WIDE / 2, apex))
for a in (-.4, WIDE + .4):
    beam(N, STONE, rear.p(a, EAVE - .2, -.1), rear.p(WIDE / 2, apex + .35, -.1), .8, .35)
for d in (-2.2, -.9, .9, 2.2):
    opening(rear, WIDE / 2 + d, .22, 18.2, 19.4, rounded, LOUVRE, lights=1, trim=.1)
cross(END - .2, MIDY, apex + .4, 1.3)
for v in (.7, WIDE - .7):
    pinnacle(END - .7, v, EAVE - .2, 1.1, 2.6, 3.2)

# ---- round stair turret beside the front --------------------------------------------------------------------------------------------------
T = 'Stair turret'
cx, cy, r = 5.15, .9, 2.5
ring = [P(cx + r * math.cos(math.pi * (k + .5) / 4), cy + r * math.sin(math.pi * (k + .5) / 4)) for k in range(8)]
for w in walls(T, ring):
    brick(w, DEEP, 15.4)
    foot(w)
    w.box(STONE, 0, w.L, 11.9, 12.15, 0, .14)
    w.box(STONE, 0, w.L, 15.1, 15.45, 0, .3)
    opening(w, w.L / 2, .5, 12.6, 13.9, rounded, lights=1, trim=.16)
    opening(w, w.L / 2, .2, 5, 6.2, rounded, lights=1, trim=.1)
q = P(cx, cy)
turning(T, SLATE, *q, [(3.0, 15.35), (2.3, 16.6), (1.2, 20), (.12, 24)], 8, False)
turning(T, STONE, *q, [(.12, 23.8), (.24, 24.2), (.05, 24.6), (.03, 25.6)], 6)

# ---- aisle beside the tower: a gable over every bay -------------------------------------------------------------------------------------------
A = 'Gabled aisle'
Y1, LOW, TIP = 24.3, 9.8, 14.4
marks = (7.6, 11.35, 15.35, 19.4, 23.5, 27.55, 31.1)
for a, b in zip(marks, marks[1:]):
    w = Wall(A, P(b, Y1), P(a, Y1))
    brick(w, DEEP, LOW)
    foot(w)
    face(A, BRICK, w.p(0, LOW), w.p(w.L, LOW), w.p(w.L / 2, TIP))
    for u in (-.1, w.L + .1):
        beam(A, STONE, w.p(u, LOW - .1, -.05), w.p(w.L / 2, TIP + .3, -.05), .55, .28)
    cross((a + b) / 2, Y1 - .1, TIP + .3, 1.0)
    opening(w, w.L / 2, .95, 5.4, 9.2, lights=2)
    for d in (-.7, .7):
        opening(w, w.L / 2 + d, .32, 1.8, 2.9, rounded, lights=1, trim=.14)
    m, back = (a + b) / 2, 15.2
    for e in (a, b):
        outward(Rf, TILES, Q(m, 20, LOW - 3), Q(e, Y1 + .1, LOW + .1), Q(e, WIDE, LOW + .1), Q(m, back, TIP + .15), Q(m, Y1 + .1, TIP + .15))
for x in marks[1:]:
    buttress(A, x, Y1, 0, 1, 9.4, 1.0, 1.1 if x in (15.35, 23.5) else .8)
w = Wall(A, P(31.1, WIDE), P(31.1, Y1))
brick(w, DEEP, LOW)

# ---- choir -------------------------------------------------------------------------------------------------------------------------------------------
C = 'Choir'
c0, c1, cw, ce = 38.6, 3.4, 10.0, 16.0
poly = [P(END, 3.4), P(c0, 3.4), P(c0, 14.5), P(END, 14.5)]
for w in walls(C, turned(poly)):
    brick(w, DEEP, cw)
    foot(w)
end = Wall(C, P(c0, 3.4), P(c0, 14.5))
face(C, BRICK, end.p(0, cw), end.p(end.L, cw), end.p(end.L / 2, ce))
for u in (-.3, end.L + .3):
    beam(C, STONE, end.p(u, cw - .2, -.05), end.p(end.L / 2, ce + .3, -.05), .65, .3)
opening(end, end.L / 2, 1.9, 4.2, 6.6, rounded, lights=4, trim=.3)
for d in (-.9, 0, .9):
    opening(end, end.L / 2 + d, .25, 11.4, 12.8 + (.6 if d == 0 else 0), lights=1, trim=.12)
for v in (3.0, 14.9):
    outward(Rf, DARKTILE, Q(37, 8.95, cw - 3), Q(END - .2, v, cw - .3), Q(c0 - .1, v, cw - .3), Q(c0 - .1, 8.95, ce + .15), Q(END - .2, 8.95, ce + .15))

# ---- sacristy and parish rooms -------------------------------------------------------------------------------------------------------------------------
S = 'Parish rooms'
room = turned([P(31.1, 14.5), P(45.0, 14.6), P(45.0, 18.1), P(47.2, 20.0), P(47.2, 23.3), P(45.0, 25.5), P(31.1, 25.4)])
for w in walls(S, room):
    brick(w, DEEP, 6.4)
    foot(w)
    w.box(STONE, 0, w.L, 6.1, 6.45, 0, .3)
    n = int(w.L / 2.6)
    for k in range(n):
        for z in (1.6, 4.2):
            opening(w, w.L * (k + .5) / n, .45, z, z + .9, rounded, lights=2, trim=.14)
hip(Rf, TILES, [P(30.8, 14.0), P(47.0, 14.0), P(47.0, 26.0), P(30.8, 26.0)], 6.4, 11.0)

# ---- tower --------------------------------------------------------------------------------------------------------------------------------------------------
W = 'Tower'
x0, x1, y0, y1 = 0, 7.6, 16.7, 24.3
mx, my = 3.8, 20.5
sq = lambda h: [P(mx - h, my - h), P(mx + h, my - h), P(mx + h, my + h), P(mx - h, my + h)]
BAL, BELL = 26.4, 31.2
for i, w in enumerate(walls(W, sq(3.8))):
    brick(w, DEEP, 14)
    foot(w)
    w.box(STONE, 0, w.L, 13.8, 14.1, 0, .2)
for i, w in enumerate(walls(W, sq(3.6))):          # sides: turret side, choir side, outer side, front
    brick(w, 14, BELL)
    c = w.L / 2
    for z in (17, 21.8):
        opening(w, c, .26, z, z + 1.4, lights=1, trim=.14)
    # balcony, twin sound openings, clock gable
    w.box(STONE, .5, w.L - .5, BAL - .5, BAL, 0, .75)
    for k in range(7):
        w.box(STONE, .7 + (w.L - 1.7) * k / 6, 1.0 + (w.L - 1.7) * k / 6, BAL - 1.0, BAL - .5, 0, .5)
    w.box(STONE, .5, w.L - .5, BAL + .75, BAL + .95, .55, .75)
    for k in range(9):
        u = .55 + (w.L - 1.3) * k / 8
        w.box(STONE, u, u + .2, BAL, BAL + .75, .57, .72)
    for d in (-1.15, 1.15):
        face(W, WHITE, *[w.p(c + d + x, z, .04) for x, z in rounded(1.12, BAL + .2, BAL + 2.9)])
        opening(w, c + d, .85, BAL + .2, BAL + 2.9, rounded, LOUVRE, o=.05, trim=.12)
    w.box(STONE, c - .16, c + .16, BAL, BAL + 3.0, 0, .3)
    g0, peak = BELL - .8, 38.6
    face(W, BRICK, w.p(-.25, g0, .12), w.p(w.L + .25, g0, .12), w.p(c, peak, .12))
    face(W, WHITE, w.p(c - 2.75, g0 + .7, .15), w.p(c + 2.75, g0 + .7, .15), w.p(c, peak - 1.3, .15))
    for d in (-2.1, -1.5, 1.5, 2.1):
        h = (peak - 2 - g0) * (1 - abs(d) / 3.4)
        w.face(BRICK, c + d - .13, c + d + .13, g0 + .7, g0 + .7 + h, .17)
    w.face(BRICK, c - .5, c + .5, peak - 4.4, peak - 2.6, .17)
    disc(w, c, g0 + 2.5, 1.5, .2, STONE)
    disc(w, c, g0 + 2.5, 1.3, .24, CLOCK)
    for k in range(12):
        a = math.pi * k / 6
        beam(W, IRON, w.p(c + 1.0 * math.cos(a), g0 + 2.5 + math.sin(a), .27), w.p(c + 1.2 * math.cos(a), g0 + 2.5 + 1.2 * math.sin(a), .27), .1, .04)
    beam(W, IRON, w.p(c, g0 + 2.5, .29), w.p(c - .5, g0 + 3.1, .29), .13, .04)
    beam(W, IRON, w.p(c, g0 + 2.5, .3), w.p(c + .35, g0 + 1.6, .3), .1, .04)
    for u in (-.55, w.L + .55):
        beam(W, STONE, w.p(u, g0 - .2, 0), w.p(c, peak + .3, 0), .5, .3)
    p = V(w.p(c, peak, .05))
    beam(W, STONE, p, p + V((0, 0, 1.4)), .16)
    inner = V((*P(mx, my), peak))                  # small roof behind the gable
    for u in (-.3, w.L + .3):
        outward(W, SLATE, (*P(mx, my), 28), w.p(u, g0, 0), w.p(c, peak, 0), inner)
    for u in (0, w.L):                             # beasts at the corners
        q = V(w.p(u, BELL - .7, 0))
        beam(W, STONE, q, q + V((*w.n, 0)) * 1.3 + V((0, 0, .15)), .3, .35)
outer, face_ = walls(W, sq(3.8))[2], walls(W, sq(3.8))[3]
for w, door in ((outer, False), (face_, True)):
    c = w.L / 2
    opening(w, c, .55, 8.0, 10.2, lights=2, trim=.25)
    if door:
        for k, m in ((2, STONE), (1, COURSE)):
            face(W, m, *[w.p(c + x, z, .05 * (3 - k) + .15) for x, z in outline(1.15 + .25 * k, 0, 2.6)])
        face(W, DOOR, *[w.p(c + x, z, .28) for x, z in outline(1.15, .2, 2.6)])
        disc(w, c - 1.7, 6.0, .4, .06, STONE, 12)
        disc(w, c + 1.7, 6.0, .4, .06, STONE, 12)
    else:
        opening(w, c, .55, 2.4, 4.4, lights=2, trim=.25)
for x, v, dx, dy in ((x0, 17.35, -1, 0), (x0, 23.6, -1, 0), (.65, y1, 0, 1), (6.95, y1, 0, 1)):
    buttress(W, x, v, dx, dy, 12.6, 1.3, 1.15)
# four slate turrets and the broken spire
for sx in (-1, 1):
    for sy in (-1, 1):
        q = P(mx + sx * 3.05, my + sy * 3.05)
        turning(W, BRICK, *q, [(.62, BELL - 1), (.62, 34.0), (.8, 34.2)], 8, False)
        turning(W, SLATE, *q, [(.85, 34.2), (.5, 37), (.04, 42.6)], 8, False)
        turning(W, STONE, *q, [(.04, 42.3), (.14, 42.7), (.02, 43.4)], 6)
q = P(mx, my)
turning(W, SLATE, *q, [(3.5, 32.5), (2.95, 36), (1.25, 48.2)], 8, False)
turning(W, LOUVRE, *q, [(1.0, 48.2), (1.0, 49.0)], 8, False)
for k in range(8):
    a = math.pi * k / 4
    p = (q[0] + 1.15 * math.cos(a), q[1] + 1.15 * math.sin(a))
    beam(W, SLATE, (*p, 48.1), (*p, 49.1), .18)
turning(W, SLATE, *q, [(1.3, 48.95), (1.55, 49.0), (1.0, 50.4), (.13, 56.4)], 8, False)
turning(W, STONE, *q, [(.13, 56.2), (.36, 56.6), (.13, 57.0), (.05, 57.2)], 8)
beam(W, IRON, (*q, 57), (*q, 59.4), .07)
beam(W, IRON, Q(mx, my - .5, 58.2), Q(mx, my + .5, 58.2), .06)
beam(W, GOLD, Q(mx, my - .35, 59.5), Q(mx, my + .25, 59.6), .06, .3)
beam(W, GOLD, Q(mx, my + .2, 59.55), Q(mx, my + .4, 59.95), .06, .2)

T0 = 230.3
XS = list(range(-60, 61, 20))
ROWS = [[z - T0 for z in r] for r in (
    (230.6, 230.6, 230.6, 230.3, 230.1, 230.2, 230.4), (230.0, 230.3, 230.4, 230.4, 230.3, 230.3, 230.4),
    (229.6, 230.1, 230.3, 230.3, 230.3, 230.4, 230.5), (229.1, 229.8, 230.2, 230.3, 230.4, 230.5, 230.7),
    (228.7, 229.5, 230.0, 230.2, 230.4, 230.6, 230.9), (228.3, 229.3, 229.8, 230.1, 230.3, 230.7, 231.2),
    (228.1, 229.1, 229.7, 230.0, 230.2, 230.7, 231.3))]
settle(XS, XS, ROWS)
finish('lutherkirche', '48.80426, 9.22396; x east, y north, z = 0 at 230.3 m above sea level',
       'Outline and tower height © OpenStreetMap contributors (ODbL); façades after photographs',
       (('1 From the track', Q(-34, -8, 2), Q(4, 13, 20), 24), ('2 Front', Q(-36, 24, 2), Q(4, 14, 17), 24),
        ('3 Turret side', Q(-10, -40, 10), Q(17, 5, 11), 26), ('4 Aisle gables', Q(20, 62, 14), Q(18, 14, 12), 28),
        ('5 Choir', Q(75, -12, 16), Q(28, 12, 12), 28), ('6 Tower top', Q(-24, 0, 36), Q(3.8, 20.5, 38), 34)),
       ground=(.17, .20, .09), sun=(50, -10), relief=(XS, XS, ROWS))

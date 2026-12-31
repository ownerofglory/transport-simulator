"""Build the Matthäuskirche in Heslach (Conrad Dollinger, 1881) from its OpenStreetMap outline; heights and façades follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, mat, outward, settle, start, turned, turning, walls

start('Matthäuskirche Heslach')

STONE = mat('Yellow sandstone', (.42, .335, .215), .93)
WARM = mat('Warmer sandstone', (.36, .275, .17), .94)
JOINT = mat('Stone courses', (.30, .235, .15), .95)
TRIM = mat('Light mouldings', (.50, .42, .29), .9)
OLD = mat('Weathered stone', (.20, .17, .12), .95)
BASE = mat('Mossy plinth', (.21, .19, .13), .96)
SLATE = mat('Blue-grey slate', (.085, .095, .115), .75, .1)
COURSE = mat('Slate courses', (.058, .065, .08), .8)
ZINC = mat('Zinc gutters', (.27, .33, .38), .55, .4)
GLASS = mat('Leaded church glass', (.045, .06, .065), .2, .3)
DARK = mat('Dark openings', (.02, .02, .02), .95)
DOOR = mat('Dark oak doors', (.045, .03, .03), .7)
DIAL = mat('Black clock face', (.03, .03, .035), .5)
GOLD = mat('Gilding', (.62, .43, .11), .35, .7)

# OSM way 159038667 and its building parts, © OpenStreetMap contributors (ODbL), metres around 48.76204, 9.1607, turned
# onto the church's axes: x from the tower through the nave to the choir, y towards the square on the north-west side.
O, X = V((-20.1, -9.45)), V((.90996, .41469))
Y = V((-X.y, X.x))
P = lambda x, y: tuple(O + X * x + Y * y)
Q = lambda x, y, z: (*P(x, y), z)
box4 = lambda x0, x1, y0, y1: [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)]    # sides: south-east, choir, north-west, tower
DEEP = -5


def ring(half, z0, spring, n=12):
    return [(-half, z0), (half, z0)] + [(half * math.cos(math.pi * k / n), spring + half * math.sin(math.pi * k / n)) for k in range(n + 1)]


def disc(w, u, z, r, o, m, n=20):
    face(w.g, m, *[w.p(u + r * math.cos(2 * math.pi * k / n), z + r * math.sin(2 * math.pi * k / n), o) for k in range(n)])


def arched(w, u, half, z0, spring, fill=GLASS, trim=.25, lights=2, o=0):
    "round-arched window; two lights carry a small round one, as in the photographs"
    face(w.g, TRIM, *[w.p(u + x, z, o + .05) for x, z in ring(half + trim, z0 - .15, spring)])
    face(w.g, fill, *[w.p(u + x, z, o + .08) for x, z in ring(half, z0, spring)])
    w.box(TRIM, u - half - trim - .1, u + half + trim + .1, z0 - .35, z0 - .1, 0, o + .22)
    if lights == 2 and fill is GLASS:
        w.box(TRIM, u - .07, u + .07, z0, spring - .1, o + .08, o + .16)
        for s in (-1, 1):
            for k in range(6):
                a, b = math.pi * k / 6, math.pi * (k + 1) / 6
                c, r = u + s * half / 2, half / 2
                beam(w.g, TRIM, w.p(c + r * math.cos(a), spring - .15 + r * math.sin(a), o + .12), w.p(c + r * math.cos(b), spring - .15 + r * math.sin(b), o + .12), .11, .08)
        for k in range(8):
            a, b = math.pi * k / 4, math.pi * (k + 1) / 4
            r, z = half * .34, spring + half * .55
            beam(w.g, TRIM, w.p(u + r * math.cos(a), z + r * math.sin(a), o + .12), w.p(u + r * math.cos(b), z + r * math.sin(b), o + .12), .1, .08)


def courses(w, z0, z1, step=.62):
    for k in range(1, int((z1 - z0) / step)):
        w.face(JOINT, 0, w.L, z0 + step * k - .018, z0 + step * k + .018, .012)


def frieze(w, z, u0=0, u1=None, o=0):
    "row of small round arches below a cornice"
    u1 = w.L if u1 is None else u1
    n = max(2, round((u1 - u0) / .75))
    w.box(TRIM, u0, u1, z - .16, z, 0, o + .22)
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        w.box(TRIM, max(u0, u - .11), min(u1, u + .11), z - .62, z - .16, 0, o + .15)


def buttress(w, u, half, d, top, z0=DEEP, mid=None):
    "stepped pier with sloping tops"
    for a, b, e in ((z0, mid or top, d), *([(mid, top, d * .6)] if mid else [])):
        w.box(STONE, u - half, u + half, a, b, 0, e)
        inner = 0 if b == top else d * .6
        face(w.g, OLD, w.p(u - half, b, e), w.p(u + half, b, e), w.p(u + half, b + .7, inner), w.p(u - half, b + .7, inner))
        for s in (-1, 1):
            q = (w.p(u + s * half, b, inner), w.p(u + s * half, b, e), w.p(u + s * half, b + .7, inner))
            face(w.g, STONE, *q[::-s])
    w.box(BASE, u - half - .12, u + half + .12, z0, 1.3, 0, d + .14)


def body(g, poly, top, skip=(), plinth=True):
    ws = walls(g, poly)
    for i, w in enumerate(ws):
        if i in skip:
            continue
        w.face(STONE, 0, w.L, DEEP if plinth else 6, top)
        courses(w, 1.3 if plinth else 8, top - .6)
        if plinth:
            w.box(BASE, -.1, w.L + .1, DEEP, 1.2, 0, .14)
            w.box(TRIM, -.12, w.L + .12, 1.2, 1.36, 0, .2)
        frieze(w, top - .12)
        w.box(ZINC, -.3, w.L + .3, top - .12, top + .06, 0, .42)
    return ws


def slope(g, *pts, rows=8):
    "slate surface with courses: two points at the eaves, then the upper edge back again"
    a, b, c, d = (V(p) for p in pts)
    n = (b - a).cross(c - b)
    lift = n.normalized() * .035
    face(g, SLATE, a, b, *((c, d) if (c - d).length > .02 else (c,)))
    for k in range(1, rows):
        p, q = a.lerp(d, k / rows) + lift, b.lerp(c, k / rows) + lift
        if (p - q).length > .3:
            beam(g, COURSE, p, q, .06, .04)


def gable(w, z0, z1, m=STONE):
    face(w.g, m, w.p(0, z0), w.p(w.L, z0), w.p(w.L / 2, z1))
    for s in (0, 1):
        a, b = w.p(w.L * s, z0, .12), w.p(w.L / 2, z1 + .1, .12)
        beam(w.g, TRIM, a, b, .5, .35)
        for k in range(1, 9):                          # stepped arches under the slope
            q = V(a).lerp(V(b), k / 9)
            beam(w.g, TRIM, q - V((0, 0, .25)), q - V((0, 0, .85)), .2, .16)


def turret(g, x, y, z0, z1, tip, r=1.15):
    "octagonal stair turret with small arches and a stone cone"
    m = P(x, y)
    turning(g, STONE, *m, [(r + .15, DEEP), (r + .15, 1.3), (r, 1.4), (r, z0)], 8, False)
    turning(g, TRIM, *m, [(r + .22, z0), (r + .22, z0 + .25), (r * .92, z0 + .35)], 8, False)
    turning(g, STONE, *m, [(r * .92, z0), (r * .92, z1)], 8, False)
    turning(g, TRIM, *m, [(r * .95, z1 - .1), (r + .3, z1 + .15), (r + .3, z1 + .4)], 8, False)
    turning(g, OLD, *m, [(r + .15, z1 + .4), (.2, tip - .9), (.38, tip - .75), (.38, tip - .35), (.12, tip - .2), (0, tip)], 8, False)
    for k in range(8):
        a = math.pi * (k + .5) / 4
        d = V((math.cos(a), math.sin(a)))
        s = V((-d.y, d.x)) * .3
        q = V(m) + d * (r * .92 * math.cos(math.pi / 8) + .01)
        e = Wall(g, q - s, q + s)
        face(g, DARK, *[e.p(.3 + u, z, .03) for u, z in ring(.2, z0 + .7, z1 - .75, 6)])
        for h in (z0 * .45, z0 * .75):
            if k % 2:
                f = V(m) + d * (r * math.cos(math.pi / 8) + .01)
                e2 = Wall(g, f - s, f + s)
                e2.face(DARK, .18, .42, h, h + 1.1, .02)


# ---- nave with lower aisles ------------------------------------------------------------------------------------------------------------------
N, AISLE, CLEAR, RIDGE = 'Nave', 10.8, 15.2, 20.3
aisle = body(N, box4(2.1, 16.4, -9.7, 9.5), AISLE, skip=(1,))
for i, w in ((0, aisle[0]), (2, aisle[2])):
    at = (lambda x: x - 2.1) if i == 0 else (lambda x: 16.4 - x)
    for x in (7.35, 11.9):
        buttress(w, at(x), .52, 1.35, 9.0, mid=5.2)
    for x in (5.0, 9.6, 14.1):
        arched(w, at(x), .72, 5.4, 8.3)
        arched(w, at(x), .42, 2.4, 3.6, lights=1, trim=.15)
    w.box(TRIM, 0, w.L, 4.6, 4.78, 0, .12)
hi = body(N, box4(2.1, 40, -5.6, 5.5), CLEAR, plinth=False)
for i, w in ((0, hi[0]), (2, hi[2])):
    at = (lambda x: x - 2.1) if i == 0 else (lambda x: 40 - x)
    for x in (5.0, 9.6, 14.1):
        for d in (-.45, .45):
            arched(w, at(x) + d, .3, 13.0, 13.9, DARK, .1, 1)
for s, y0, y1 in ((-1, -10.1, -5.6), (1, 9.9, 5.5)):
    q = [Q(2.1, y0, AISLE + .05), Q(16.4, y0, AISLE + .05), Q(16.4, y1, 12.6), Q(2.1, y1, 12.6)]
    slope(N, *(q if s < 0 else (q[1], q[0], q[3], q[2])), rows=5)
for s, y0, y1 in ((-1, -9.7, -5.6), (1, 9.5, 5.5)):
    for x in (2.12, 16.38):
        outward(N, STONE, Q(9, 7 * s, 11), Q(x, y0, AISLE), Q(x, y1, AISLE), Q(x, y1, 12.55))
for w in (aisle[3],):                                  # side portals left and right of the tower
    for u in (3.35, w.L - 3.35):
        for r, m, o in ((.55, TRIM, .3), (.3, WARM, .36), (0, DOOR, .42)):
            face(N, m, *[w.p(u + x, z, o) for x, z in ring(.85 + r, .2, 3.0)])
        face(N, STONE, w.p(u - 1.9, 4.1, .28), w.p(u + 1.9, 4.1, .28), w.p(u, 5.9, .28))
        for s in (-1, 1):
            beam(N, ZINC, w.p(u + s * 2.0, 4.1, .2), w.p(u, 6.0, .2), .16, .5)
        arched(w, u, .72, 6.4, 9.0)
        w.box(OLD, u - 2.4, u + 2.4, AISLE + .1, AISLE + 1.0, -.2, .05)

# ---- transept, the lower bays beside it and the choir ------------------------------------------------------------------------------------------
T, WING, HIGH, TIP = 'Transept', 13.4, 17.0, 21.5
wing = body(T, box4(16.0, 36, -14.1, 13.9), WING)
for i, w in ((0, wing[0]), (2, wing[2])):
    at = (lambda x: x - 16) if i == 0 else (lambda x: 36 - x)
    for x in (16.6, 34.3):
        buttress(w, at(x) if 1 < at(x) < w.L - 1 else min(max(at(x), .6), w.L - .6), .55, 1.35, 10.6, mid=6.2)
    for x in (18.4, 32.4):
        arched(w, at(x), .72, 6.6, 10.4)
        arched(w, at(x), .5, 2.4, 4.0, lights=1)
    w.box(TRIM, 0, w.L, 5.5, 5.7, 0, .14)
for i in (1, 3):
    w = wing[i]
    for u in (2.2, w.L - 2.2):
        arched(w, u, .6, 6.6, 10.2)
cross = walls(T, box4(19.9, 30.8, -14.6, 14.4))
for i, w in enumerate(cross):
    w.face(STONE, 0, w.L, DEEP if i % 2 == 0 else 12, HIGH)
    if i % 2:
        w.box(ZINC, -.3, w.L + .3, HIGH - .12, HIGH + .06, 0, .45)
        for u in (3.4, w.L - 3.4):
            arched(w, u, .32, 14.4, 15.4, DARK, .1, 1)
            arched(w, u + .85, .32, 14.4, 15.4, DARK, .1, 1)
        continue
    c = w.L / 2
    courses(w, 1.3, HIGH - .4)
    for u in (.6, w.L - .6):
        buttress(w, u, .6, 1.3, 14.2, mid=7.2)
    w.box(BASE, 0, w.L, DEEP, 1.2, 0, .14)
    w.box(TRIM, 0, w.L, 5.5, 5.7, 0, .16)
    w.box(TRIM, -.3, w.L + .3, HIGH - .3, HIGH, 0, .4)
    gable(w, HIGH, TIP)
    for d in (-.75, 0, .75):
        arched(w, c + d, .24, HIGH + .3, HIGH + 1.2 + (.35 if d == 0 else 0), DARK, .1, 1)
    disc(w, c, 12.7, 2.75, .06, WARM, 28)                 # rose window
    disc(w, c, 12.7, 2.4, .1, TRIM, 28)
    disc(w, c, 12.7, 2.05, .13, GLASS, 28)
    for k in range(12):
        a = math.pi * k / 6
        e = lambda r, t: w.p(c + r * math.cos(t), 12.7 + r * math.sin(t), .18)
        beam(T, TRIM, e(.4, a), e(1.45, a), .12, .08)
        pts = [e(1.45, a), e(1.85, a + math.pi / 12), e(1.45, a + math.pi / 6)]
        for p, q in zip(pts, pts[1:]):
            beam(T, TRIM, p, q, .12, .08)
        b = a + math.pi / 6
        beam(T, TRIM, e(.42, a), e(.42, b), .14, .08)
    for k in range(4):
        arched(w, c + (k - 1.5) * 1.25, .4, 7.2, 8.9, trim=.14, lights=1)
    w.box(WARM, c - 2.35, c + 2.35, DEEP, 4.0, 0, 1.2)       # gabled portal
    face(T, WARM, w.p(c - 2.35, 4.0, 1.2), w.p(c + 2.35, 4.0, 1.2), w.p(c, 6.9, 1.2))
    for s in (-1, 1):
        a, b, d, e = w.p(c + s * 2.6, 3.85, 1.4), w.p(c, 7.05, 1.4), w.p(c, 7.05, 0), w.p(c + s * 2.6, 3.85, 0)
        outward(T, ZINC, w.p(c, 4, .7), a, b, d, e)
        beam(T, TRIM, w.p(c + s * 2.5, 3.95, 1.25), w.p(c, 6.95, 1.25), .3, .2)
    for r, m, o in ((.65, TRIM, 1.24), (.4, WARM, 1.28), (.2, TRIM, 1.32), (0, GLASS, 1.35)):
        face(T, m, *[w.p(c + x, z, o) for x, z in ring(.95 + r, .5, 3.1)])
    w.face(DOOR, c - .85, c + .85, .5, 3.0, 1.38)
    for k in range(4):
        w.box(BASE, c - 1.7 - .25 * k, c + 1.7 + .25 * k, -2, .42 - .16 * k, 1.2, 1.7 + .32 * k)
for s in (-1, 1):                                       # transept roof, one half per side
    y = 14.9 * s
    a, b, r0, r1 = (19.5, y), (31.2, y), (25.35, y), (25.35, 0)
    for x in (19.5, 31.2):
        q = [Q(x, y, HIGH + .02), Q(x, 0, HIGH + .02), Q(25.35, 0, TIP + .15), Q(25.35, y, TIP + .15)]
        up = V(q[1]) - V(q[0])
        n = up.cross(V(q[2]) - V(q[1]))
        slope(T, *(q if n.z > 0 else (q[1], q[0], q[3], q[2])), rows=8)
beam(T, ZINC, Q(25.35, -14.9, TIP + .2), Q(25.35, 14.9, TIP + .2), .25, .2)
for s in (-1, 1):                                       # nave roof and lean-to roofs of the bays
    y = 6.0 * s
    q = [Q(2.1, y, CLEAR + .05), Q(40, y, CLEAR + .05), Q(40, 0, RIDGE), Q(2.1, 0, RIDGE)]
    slope(T, *(q if s < 0 else (q[1], q[0], q[3], q[2])), rows=8)
    y0, y1 = 14.4 * s, 4.6 * s
    for x0, x1 in ((15.6, 20), (30.7, 36.4)):
        q = [Q(x0, y0, WING + .05), Q(x1, y0, WING + .05), Q(x1, y1, 16.6), Q(x0, y1, 16.6)]
        slope(T, *(q if s < 0 else (q[1], q[0], q[3], q[2])), rows=8)
        for x in (x0 + .4, x1 - .4):
            outward(T, STONE, Q((x0 + x1) / 2, 8 * s, 14), Q(x, y0, WING), Q(x, y1, WING), Q(x, y1, 16.6))
for x in (2.12, 39.98):                                # gable ends of the nave
    outward(T, STONE, Q(20, 0, 16), Q(x, -5.6, CLEAR), Q(x, 5.5, CLEAR), Q(x, 0, RIDGE - .1))
beam(T, ZINC, Q(2.1, 0, RIDGE + .05), Q(43.5, 0, RIDGE + .05), .25, .2)

D = 'Crossing tower'
oct8 = turned([P(x, y) for x, y in ((22.9, 5.4), (27.7, 5.3), (30.8, 2.2), (30.8, -2.3), (28.0, -5.3), (23.2, -5.2), (20.1, -2.1), (19.9, 1.9))])
for w in walls(D, oct8):
    w.face(STONE, 0, w.L, 15, 23.2)
    courses(w, 19.5, 22.8)
    w.box(TRIM, -.05, w.L + .05, 20.0, 20.2, 0, .18)
    frieze(w, 23.1)
    w.box(ZINC, -.2, w.L + .2, 23.1, 23.3, 0, .5)
    for d in (-.42, .42):
        arched(w, w.L / 2 + d, .3, 20.6, 21.7, DARK, .1, 1)
m = V(P(25.35, .03))
eaves = [m + (V(p) - m) * 1.09 for p in oct8]
for a, b in zip(eaves, eaves[1:] + eaves[:1]):
    slope(D, (*a, 23.3), (*b, 23.3), (*m, 28.6), (*m, 28.6), rows=8)
    beam(D, ZINC, (*a, 23.32), (*m, 28.6), .12, .1)
turning(D, GOLD, *m, [(.09, 28.4), (.09, 29.0), (.22, 29.2), (.06, 29.45), (.05, 29.5)], 8)
beam(D, GOLD, (*m, 29.4), (*m, 30.6), .08)
beam(D, GOLD, (*(m - Y * .35), 30.2), (*(m + Y * .35), 30.2), .08)

C = 'Choir'
apse = turned([P(x, y) for x, y in ((39.9, -5.6), (43.7, -5.5), (46.9, -4.0), (48.3, -1.1), (48.3, 1.1), (47.1, 4.0), (43.7, 5.5), (39.9, 5.5))])
cm = V(P(42.6, 0))
for w in walls(C, apse):
    mid = V((w.p(w.L / 2, 0)[0], w.p(w.L / 2, 0)[1]))
    if (mid - O).dot(X) < 40:
        continue
    w.face(STONE, 0, w.L, DEEP, 14.4)
    courses(w, 1.3, 11)
    w.box(BASE, -.1, w.L + .1, DEEP, 1.2, 0, .16)
    w.box(TRIM, -.1, w.L + .1, 4.4, 4.6, 0, .16)
    arched(w, w.L / 2, .55, 5.6, 9.3)
    w.box(TRIM, -.1, w.L + .1, 11.1, 11.3, 0, .25)
    for k in range(3):                                 # dwarf gallery below the eaves
        arched(w, w.L * (k + .5) / 3, .28, 11.7, 12.8, DARK, .08, 1)
    frieze(w, 14.2)
    w.box(ZINC, -.25, w.L + .25, 14.25, 14.45, 0, .45)
    w.box(STONE, -.4, .4, DEEP, 9.6, -.2, .75)
    face(C, OLD, w.p(-.4, 9.6, .75), w.p(.4, 9.6, .75), w.p(.4, 10.6, -.1), w.p(-.4, 10.6, -.1))
edge = [cm + (V(p) - cm) * 1.09 for p in apse]
for a, b in zip(edge, edge[1:] + edge[:1]):
    slope(C, (*a, 14.45), (*b, 14.45), (*cm, RIDGE), (*cm, RIDGE), rows=8)
turning(C, OLD, *cm, [(.15, RIDGE - .1), (.12, RIDGE + .5), (.3, RIDGE + .8), (0, RIDGE + 1.1)], 8)
V_ = 'Vestries'
for s in (-1, 1):
    poly = turned([P(x, y * s) for x, y in ((36, 13), (38.4, 10.6), (41.2, 9.7), (43.4, 9.2), (44.5, 7.9), (44.4, 6.3), (43.6, 5.3), (36, 5.3))])
    for w in walls(V_, poly):
        w.face(STONE, 0, w.L, DEEP, 6.0)
        courses(w, 1.3, 5.4)
        w.box(BASE, -.1, w.L + .1, DEEP, 1.2, 0, .14)
        frieze(w, 5.9)
        w.box(ZINC, -.2, w.L + .2, 5.9, 6.08, 0, .35)
        if w.L > 1.6:
            arched(w, w.L / 2, .4, 2.4, 3.8, lights=1)
    c = V(P(39, 6.2 * s))
    q = [c + (V(p) - c) * 1.05 for p in poly]
    for a, b in zip(q, q[1:] + q[:1]):
        slope(V_, (*a, 6.08), (*b, 6.08), (*c, 9.4), (*c, 9.4), rows=5)

# ---- turrets --------------------------------------------------------------------------------------------------------------------------------------
U = 'Stair turrets'
for x, y, z0, z1, tip in ((2.75, 9.35, 11.4, 14.6, 20.4), (2.75, -9.55, 11.4, 14.6, 20.4), (35.6, 12.6, 13.6, 16.8, 21.6), (35.6, -12.8, 13.6, 16.8, 21.6)):
    turret(U, x, y, z0, z1, tip)

# ---- tower ------------------------------------------------------------------------------------------------------------------------------------------
W = 'Tower'
x0, x1, h = -2.9, 3.0, 3.15
GAL, CORNICE, SPIRE = 18.6, 39.6, 60.4
low = walls(W, box4(x0 - .15, x1, -h - .1, h + .1))
for i, w in enumerate(low):
    c = w.L / 2
    w.face(STONE, 0, w.L, DEEP, GAL)
    courses(w, 1.3, GAL - .5)
    w.box(BASE, -.1, w.L + .1, DEEP, 1.2, 0, .14)
    for u in (.65, w.L - .65):
        buttress(w, u, .62, 1.35 if i != 1 else .3, 14.6, mid=7.6)
    w.box(TRIM, -.1, w.L + .1, 13.7, 13.9, 0, .16)
    frieze(w, GAL)
    w.box(TRIM, -.7, w.L + .7, GAL, GAL + .28, -.2, .75)
    if i == 1:
        continue
    for d in (-.42, .42):
        arched(w, c + d, .28, 15.2, 16.5, DARK, .1, 1)
    arched(w, c, 1.0, 9.0, 11.6)
    if i != 3:
        arched(w, c, .5, 3.0, 4.6, lights=1)
w = low[3]                                             # main portal
c = w.L / 2
w.box(WARM, c - 2.3, c + 2.3, DEEP, 4.4, 0, 1.75)
face(W, WARM, w.p(c - 2.3, 4.4, 1.75), w.p(c + 2.3, 4.4, 1.75), w.p(c, 8.0, 1.75))
for s in (-1, 1):
    a, b, d, e = w.p(c + s * 2.55, 4.2, 1.9), w.p(c, 8.15, 1.9), w.p(c, 8.15, 0), w.p(c + s * 2.55, 4.2, 0)
    outward(W, OLD, w.p(c, 4.5, .9), a, b, d, e)
    beam(W, TRIM, w.p(c + s * 2.45, 4.35, 1.8), w.p(c, 8.05, 1.8), .32, .2)
    for k in range(1, 5):
        q = V(w.p(c + s * 2.3, 4.4, 1.8)).lerp(V(w.p(c, 8.0, 1.8)), k / 5)
        beam(W, TRIM, q - V((0, 0, .2)), q - V((0, 0, .8)), .2, .12)
for r, m_, o in ((.8, TRIM, 1.8), (.55, WARM, 1.84), (.3, TRIM, 1.88), (.05, GLASS, 1.92)):
    face(W, m_, *[w.p(c + x, z, o) for x, z in ring(1.1 + r, .35, 3.2)])
w.face(DOOR, c - 1.0, c + 1.0, .35, 3.1, 1.95)
w.box(TRIM, c - .06, c + .06, .35, 3.2, 1.95, 2.0)
for k in range(3):
    w.box(BASE, c - 1.9 - .25 * k, c + 1.9 + .25 * k, -2, .28 - .16 * k, 1.75, 2.3 + .32 * k)
for w in walls(W, box4(x0 - .75, x1 + .6, -h - .7, h + .7)):   # gallery with balusters between corner piers
    w.box(TRIM, 0, w.L, GAL + 1.05, GAL + 1.25, -.28, 0)
    for k in range(int(w.L / .4)):
        w.box(TRIM, .2 + .4 * k, .36 + .4 * k, GAL + .28, GAL + 1.05, -.2, -.06)
    w.box(STONE, -.1, .75, GAL + .2, GAL + 2.1, -.75, .1)
    face(W, OLD, w.p(-.1, GAL + 2.1, .1), w.p(.75, GAL + 2.1, .1), w.p(.33, GAL + 2.9, -.33))
flat(W, OLD, box4(x0 - .75, x1 + .6, -h - .7, h + .7), GAL + .29)
s0 = box4(x0 + .1, x1 - .1, -h + .15, h - .15)
for i, w in enumerate(walls(W, s0)):
    c = w.L / 2
    w.face(STONE, 0, w.L, GAL, CORNICE)
    courses(w, GAL + .4, CORNICE - .8)
    for u in (.45, w.L - .45):
        w.box(WARM, u - .45, u + .45, GAL, CORNICE - .7, 0, .2)
    arched(w, c, .33, 19.4, 20.4, DARK, .12, 1)
    for z in (21.2, 25.9, 33.9):
        w.box(TRIM, -.25, w.L + .25, z, z + .28, 0, .36)
    disc(w, c, 23.7, 1.42, .08, TRIM, 28)
    disc(w, c, 23.7, 1.25, .12, DIAL, 28)
    for k in range(12):
        a = math.pi * k / 6
        e = lambda r: w.p(c + r * math.cos(a), 23.7 + r * math.sin(a), .15)
        beam(W, GOLD, e(.88), e(1.14), .2 if k % 3 == 0 else .1, .04)
    beam(W, GOLD, w.p(c, 23.7, .18), w.p(c + .75, 24.35, .18), .1, .04)
    beam(W, GOLD, w.p(c, 23.7, .17), w.p(c - .45, 23.3, .17), .13, .04)
    frieze(w, 33.8, .9, w.L - .9, .08)
    for d in (-.82, .82):                              # tall bell openings with a central shaft
        arched(w, c + d, .6, 27.2, 31.4, DARK, .2, 1)
        w.box(OLD, c + d - .5, c + d + .5, 27.3, 28.2, .08, .16)
        for k in range(6):
            w.box(OLD, c + d - .55, c + d + .55, 28.7 + .5 * k, 28.8 + .5 * k, .08, .15)
    turning(W, TRIM, *w.p(c, 0, .16)[:2], [(.2, 27), (.13, 27.3), (.13, 30.9), (.24, 31.3), (.24, 31.45)], 8)
    for d in (-.72, .72):
        arched(w, c + d, .48, 34.9, 36.7, DARK, .15, 1)
    frieze(w, CORNICE - .1, .0, w.L, .08)
    w.box(TRIM, -.45, w.L + .45, CORNICE - .1, CORNICE + .25, 0, .55)
flat(W, OLD, box4(x0 - .3, x1 + .3, -h - .25, h + .25), CORNICE + .26)

# ---- stone spire ----------------------------------------------------------------------------------------------------------------------------------
Sp = 'Spire'
m = P((x0 + x1) / 2, 0)
turning(Sp, OLD, *m, [(2.85, CORNICE + .2), (2.75, CORNICE + 3.2), (2.35, CORNICE + 4.4), (1.62, 50.2), (1.85, 50.4), (1.85, 50.7), (1.5, 50.9),
                      (.95, 55.4), (1.18, 55.6), (1.18, 55.9), (.85, 56.1), (.36, SPIRE - .7)], 8, False)
turning(Sp, OLD, *m, [(.36, SPIRE - .75), (.75, SPIRE - .3), (.75, SPIRE + .15), (.3, SPIRE + .4), (.3, SPIRE + .9), (0, SPIRE + 1.2)], 8, False)
beam(Sp, GOLD, (*m, SPIRE + 1), (*m, SPIRE + 2.4), .07)
for w in walls(Sp, box4(x0 + .25, x1 - .25, -h + .25, h - .25)):
    c = w.L / 2
    e = Wall(Sp, w.p(c - 1.1, 0)[:2], w.p(c + 1.1, 0)[:2])      # gabled opening on every side
    e.box(STONE, 0, 2.2, CORNICE + .25, CORNICE + 3.0, -1.1, 0)
    face(Sp, STONE, e.p(0, CORNICE + 3), e.p(2.2, CORNICE + 3), e.p(1.1, CORNICE + 4.9))
    for s in (0, 2.2):
        a, b, d, f = e.p(s, CORNICE + 2.9, .12), e.p(1.1, CORNICE + 5.0, .12), e.p(1.1, CORNICE + 5.0, -1.5), e.p(s, CORNICE + 2.9, -1.0)
        outward(Sp, OLD, e.p(1.1, CORNICE + 3, -.6), a, b, d, f)
        beam(Sp, TRIM, e.p(s, CORNICE + 2.95, .05), e.p(1.1, CORNICE + 4.95, .05), .2, .18)
    arched(e, 1.1, .5, CORNICE + .9, CORNICE + 2.4, DARK, .15, 1)
    q = w.p(.35, 0, -.35)[:2]                             # corner pinnacle
    turning(Sp, STONE, *q, [(.5, CORNICE + .2), (.5, CORNICE + 3.1), (.62, CORNICE + 3.2), (.62, CORNICE + 3.4), (.14, CORNICE + 5.1), (.28, CORNICE + 5.3), (0, CORNICE + 5.6)], 8, False)

T0 = 276.2
XS = list(range(-60, 61, 20))
ROWS = [[z - T0 for z in r] for r in (
    (275.9, 276.2, 277.0, 278.3, 279.4, 280.3, 281.1), (275.2, 275.5, 276.3, 277.5, 278.6, 279.5, 280.3),
    (274.8, 274.9, 275.7, 276.9, 278.0, 278.9, 279.7), (274.5, 274.5, 275.2, 276.3, 277.4, 278.3, 279.2),
    (274.3, 274.2, 274.8, 275.8, 276.8, 277.7, 278.6), (274.2, 274.0, 274.5, 275.3, 276.2, 277.0, 278.0),
    (274.3, 274.0, 274.3, 274.9, 275.6, 276.3, 277.1))]
settle(XS, XS, ROWS)
finish('matthaeuskirche', '48.76204, 9.1607; x east, y north, z = 0 at 276.2 m above sea level',
       'Outline © OpenStreetMap contributors (ODbL); heights and façades after photographs',
       (('1 From the square', Q(-20, 72, 3), Q(14, 0, 21), 20), ('2 Tower front', Q(-62, 4, 3), Q(0, 0, 24), 24),
        ('3 Transept', Q(24, 52, 3), Q(24, 10, 10), 26), ('4 Choir', Q(96, -22, 8), Q(30, 0, 18), 26),
        ('5 From above', Q(-32, 62, 52), Q(18, 0, 13), 30), ('6 Tower top', Q(-34, 26, 44), Q(0, 0, 44), 38)),
       ground=(.22, .22, .17), sun=(48, 165), relief=(XS, XS, ROWS))

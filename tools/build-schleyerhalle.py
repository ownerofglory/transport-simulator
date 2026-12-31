"""Build the Hanns-Martin-Schleyer-Halle and the Porsche-Arena from OpenStreetMap outlines and photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, grid, letters, mat, settle, start, turned, walls

start('Schleyer-Halle and Porsche-Arena')

METAL = mat('Pale metal panels', (.50, .49, .45), .55, .25)
SHEET = mat('Pale folded roof', (.62, .61, .57), .55, .2)
SHADE = mat('Shaded folds', (.44, .43, .40), .6, .2)
RIB = mat('Grey-green ribs', (.30, .36, .34), .6, .2)
CONCRETE = mat('Concrete', (.36, .35, .33), .92)
DARK = mat('Dark grey panels', (.115, .115, .13), .5, .35)
JOINT = mat('Panel joints', (.05, .05, .06), .7)
GLASS = mat('Foyer glass', (.045, .065, .075), .12, .4)
FRAME = mat('Glazing bars', (.22, .23, .24), .5, .5)
SILVER = mat('Silver swoosh', (.50, .50, .51), .3, .7)
STREAK = mat('Grey streaks', (.24, .24, .26), .4, .5)
RED = mat('Red letters', (.62, .02, .03), .45)
WHITE = mat('White letters', (.80, .80, .80), .5)
ROOF = mat('Low flat roofs', (.31, .31, .30), .92)
GRASS = mat('Grass bank', (.17, .20, .07), .97)
STEP = mat('Stair concrete', (.47, .46, .43), .92)

# Outlines © OpenStreetMap contributors (ODbL), metres east/north of 48.7938, 9.2275 (ways 24169069, 1076312036,
# 1069797443, 25954883, 24174993, 935879081).
T0 = 225.0
XS, YS = list(range(-200, 141, 20)), list(range(-160, 141, 20))
DATA = '''227.6 226.9 225.8 224.5 223.2 222.4 222.1 221.9 221.9 222.2 222.5 222.7 222.7 222.6 222.3 221.6 221.0 221.0
227.1 226.5 225.7 224.6 223.7 223.1 222.8 222.7 222.8 223.1 223.4 223.4 223.3 223.0 222.4 221.6 220.8 220.8
226.2 225.7 225.2 224.6 224.1 223.7 223.6 223.6 223.8 224.1 224.4 224.3 224.0 223.5 222.7 221.6 220.7 220.6
225.1 224.8 224.7 224.5 224.4 224.5 224.5 224.7 224.9 225.2 225.4 225.3 224.8 224.1 223.0 221.8 220.6 220.4
224.0 224.0 224.1 224.4 224.7 225.0 225.3 225.6 225.9 226.2 226.3 226.1 225.4 224.5 223.3 221.9 220.7 220.4
223.1 223.2 223.5 224.1 224.8 225.4 225.9 226.4 226.7 226.8 226.9 226.5 225.7 224.8 223.6 222.2 221.0 220.6
222.2 222.3 222.8 223.7 224.7 225.5 226.4 227.1 227.4 227.4 227.1 226.6 225.8 224.9 223.8 222.5 221.5 221.1
221.3 221.4 222.1 223.2 224.4 225.6 226.8 227.8 228.1 227.8 227.2 226.5 225.7 224.9 223.9 223.0 222.1 221.7
220.5 220.7 221.4 222.7 224.1 225.5 227.0 228.3 228.6 228.0 227.1 226.3 225.6 224.8 224.1 223.4 222.8 222.4
219.9 220.1 220.9 222.2 223.7 225.2 226.9 228.3 228.5 227.7 226.7 225.8 225.2 224.7 224.1 223.7 223.3 222.9
219.7 219.9 220.6 221.9 223.3 224.7 226.3 227.6 227.8 226.9 225.8 225.1 224.6 224.4 224.1 223.8 223.6 223.3
219.7 219.9 220.5 221.6 222.8 223.9 225.2 226.2 226.3 225.4 224.4 223.9 223.9 224.0 224.0 223.9 223.8 223.6
220.0 220.1 220.6 221.3 222.2 223.0 223.8 224.5 224.4 223.6 222.8 222.6 222.9 223.5 223.8 223.9 223.9 223.8
220.3 220.3 220.7 221.2 221.7 222.2 222.7 222.9 222.8 222.1 221.4 221.4 222.1 223.0 223.6 223.9 224.0 224.0
220.6 220.7 220.9 221.2 221.5 221.7 221.9 221.9 221.7 221.1 220.5 220.7 221.5 222.6 223.3 223.7 224.0 224.0
221.2 221.3 221.4 221.4 221.4 221.4 221.4 221.4 221.1 220.6 220.1 220.3 221.2 222.2 223.0 223.5 223.8 223.9'''
ROWS = [[float(z) - T0 for z in r.split()] for r in DATA.splitlines()]


def panels(w, m, z0, z1, wide, high, o=.02):
    "joints between cladding panels"
    n = max(1, round(w.L / wide))
    for k in range(1, n):
        w.face(m, w.L * k / n - .03, w.L * k / n + .03, z0, z1, o)
    for k in range(1, max(1, round((z1 - z0) / high))):
        w.face(m, 0, w.L, z0 + high * k - .025, z0 + high * k + .025, o)


def glazing(w, u0, u1, z0, z1, o=0, wide=2.4):
    w.face(GLASS, u0, u1, z0, z1, o)
    n = max(1, round((u1 - u0) / wide))
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        w.box(FRAME, max(u0, u - .06), min(u1, u + .06), z0, z1, o, o + .14)
    for z in (z0 + (z1 - z0) * .5, z1 - .1):
        w.box(FRAME, u0, u1, z - .05, z + .05, o, o + .1)


# ---- Schleyer-Halle: ribbed ring, sloping panels and the folded roof ----------------------------------------------
G = 'Schleyer-Halle'
OUTER = turned([(-100.0, 65.4), (-96.7, 68.5), (-78.3, 85.2), (-76.6, 84.9), (-45.8, 79.7), (-44.1, 79.4), (4.7, 39.3),
                (7.8, 31.0), (17.3, 5.8), (1.9, -18.4), (-19.8, -38.8), (-49.1, -34.0), (-54.9, -33.1), (-67.2, -23.0),
                (-103.0, 6.4), (-103.9, 8.6), (-115.0, 38.2), (-115.4, 39.5)])
INNER = turned([(-105.0, 44.1), (-80.6, 73.5), (-50.8, 68.9), (-3.0, 29.8), (7.2, 1.8), (-16.7, -27.6), (-45.4, -22.7), (-94.8, 17.5)])
EDGE, NECK, EAVE = 8.6, 16.4, 18.6
MID = V((-49, 23))


def nearest(p):
    "closest point of the inner outline"
    best = None
    for a, b in zip(INNER, INNER[1:] + INNER[:1]):
        a, b = V(a), V(b)
        t = min(max((V(p) - a).dot(b - a) / (b - a).length_squared, 0), 1)
        q = a.lerp(b, t)
        if best is None or (q - V(p)).length < (best - V(p)).length:
            best = q
    return best


# even points around the ring, so that ribs and panels line up
around = []
for a, b in zip(OUTER, OUTER[1:] + OUTER[:1]):
    n = max(1, round(math.dist(a, b) / 9.5))
    around += [V(a).lerp(V(b), k / n) for k in range(n)]
joints = []
for p in around:
    if not joints or (p - joints[-1]).length > 3:
        joints.append(p)
heads = [nearest(p) for p in joints]
for i, p in enumerate(joints):
    q = joints[(i + 1) % len(joints)]
    a, b = heads[i], heads[(i + 1) % len(joints)]
    w = Wall(G, p, q)
    w.face(CONCRETE, 0, w.L, -8, 1.0, .02)
    w.face(METAL, 0, w.L, 1.0, EDGE)
    w.box(RIB, 0, w.L, EDGE - .5, EDGE, 0, .22)
    if i % 3 == 1:
        glazing(w, .8, w.L - .8, 1.2, 4.6, .05)
    face(G, METAL, (*p, EDGE), (*q, EDGE), (*b, NECK), (*a, NECK))
    if (b - a).length < .1:
        a, b = a.lerp(p, .01), b.lerp(q, .01)
    if i % 4 == 2:      # roof lights in the sloping panels
        c = [(V((*p, EDGE)).lerp(V((*a, NECK)), t), V((*q, EDGE)).lerp(V((*b, NECK)), t)) for t in (.45, .72)]
        up = V((0, 0, .08))
        face(G, GLASS, c[0][0].lerp(c[0][1], .3) + up, c[0][0].lerp(c[0][1], .7) + up, c[1][0].lerp(c[1][1], .7) + up, c[1][0].lerp(c[1][1], .3) + up)
    n = (V(p) - MID).normalized() * .35
    beam(G, RIB, (*(p + n), EDGE - .1), (*(a + n * .3), NECK + .2), .75, .9)
    beam(G, RIB, (*(p + n), -8), (*(p + n), EDGE + .1), .75, .7)

# folded roof: ridges across the hall, cut to the inner outline
R = 'Folded roof'
ALONG = V((math.cos(math.radians(10.5)), -math.sin(math.radians(10.5))))   # direction of the ridges
ACROSS = V((-ALONG.y, ALONG.x))
span = [V(p).dot(ACROSS) for p in INNER]
WAVES = 11
HALF = (max(span) - min(span)) / WAVES / 2


def clip(poly, lo, hi):
    "part of a convex outline between two lines along the ridges"
    for sign, limit in ((1, lo), (-1, -hi)):
        out = []
        for a, b in zip(poly, poly[1:] + poly[:1]):
            da, db = sign * a.dot(ACROSS) - limit, sign * b.dot(ACROSS) - limit
            if da >= 0:
                out.append(a)
            if da * db < 0:
                out.append(a.lerp(b, da / (da - db)))
        poly = out
    return poly


for k in range(2 * WAVES):
    lo, hi = min(span) + HALF * k, min(span) + HALF * (k + 1)
    height = lambda p: EAVE + 4.2 * ((p.dot(ACROSS) - lo) / HALF if k % 2 == 0 else 1 - (p.dot(ACROSS) - lo) / HALF)
    poly = clip([V(p) for p in INNER], lo, hi)
    poly = [p for i, p in enumerate(poly) if (p - poly[i - 1]).length > .01]
    if len(poly) < 3:
        continue
    face(R, SHEET if k % 2 else SHADE, *[(*p, height(p)) for p in poly])
    for a, b in zip(poly, poly[1:] + poly[:1]):       # gable ends of the folds
        if abs(a.dot(ACROSS) - b.dot(ACROSS)) < .01 and .01 < (a.dot(ACROSS) - min(span)) < max(span) - min(span) - .01:
            continue
        face(R, METAL, (*a, NECK - .1), (*b, NECK - .1), (*b, height(b)), (*a, height(a)))
    ridge = [p for p in poly if abs(p.dot(ACROSS) - (hi if k % 2 == 0 else lo)) < .02]
    if len(ridge) == 2 and k % 2 == 0:
        beam(R, RIB, (*ridge[0], EAVE + 4.22), (*ridge[1], EAVE + 4.22), .35, .18)

# ---- lower wings around the hall ------------------------------------------------------------------------------------
L = 'Low wings'
for poly, top, glazed in (
        ([(-187.9, 73.1), (-173.7, 94.7), (-131.2, 86.9), (-126.8, 80.6), (-148.0, 47.7)], 9.5, True),
        ([(-148.0, 47.7), (-126.8, 80.6), (-124.5, 84.1), (-102.9, 80.1), (-96.6, 78.8), (-101.2, 73.3), (-96.7, 68.5), (-100.0, 65.4),
          (-115.4, 39.5), (-115.0, 38.2), (-120.6, 36.3), (-112.3, 13.1), (-137.0, 29.2), (-153.2, 39.7)], 5.5, True),
        ([(-26.8, 70.6), (-15.9, 79.5), (-4.9, 77.7), (-3.6, 79.5), (28.8, 74.3), (33.9, 69.8), (16.2, 48.3), (19.7, 45.4),
          (12.0, 36.1), (7.8, 31.0), (4.7, 39.3), (7.7, 43.0)], 6.5, True),
        ([(7.8, 31.0), (12.0, 36.1), (27.5, 23.3), (22.3, 14.3), (17.3, 5.8)], 6.0, True),
        ([(-49.1, -34.0), (-52.3, -38.1), (-34.1, -52.2), (-26.3, -44.8), (-19.8, -38.8)], 5.2, False)):
    poly = turned(poly)
    for w in walls(L, poly):
        w.face(CONCRETE, 0, w.L, -8, .5)
        w.face(METAL, 0, w.L, .5, top)
        w.box(RIB, 0, w.L, top - .45, top + .05, -.3, .15)
        if glazed and w.L > 12:
            glazing(w, 1, w.L - 1, .8, top - 1.4, .04)
    flat(L, ROOF, poly, top)

# ---- Porsche-Arena: dark cladding above a glazed foyer, with a shallow curved hall roof -------------------------------
A = 'Porsche-Arena'
BODY = turned([(-26.3, -44.8), (1.9, -18.4), (17.3, 5.8), (22.3, 14.3), (122.5, -68.6), (73.9, -127.1)])
FOYER, TOP = 5.2, 14.0
inset = 3.0
ws = walls(A, BODY)
for w in ws:
    outer = w.n.dot(V((-1, 1)).normalized()) < .5        # the hall covers the north-west side
    w.face(CONCRETE, 0, w.L, -8, .3)
    w.face(DARK, 0, w.L, FOYER if outer else 0, TOP)
    panels(w, JOINT, FOYER, TOP, 3.0, 1.75)
    w.box(DARK, 0, w.L, TOP, TOP + .3, -.5, .12)
    if outer:
        w.shelf(JOINT, 0, w.L, FOYER, -inset, 0)
        w.shelf(STEP, 0, w.L, .3, -inset, 0, up=True)
        glazing(w, 0, w.L, .3, FOYER, -inset, 3.0)
        for k in range(1, int(w.L / 9)):
            u = k * 9
            w.box(CONCRETE, u - .25, u + .25, .3, FOYER, -.9, -.4)
        for u0, u1 in ((w.L * .42, w.L * .80),):         # ribbon window in the cladding
            w.box(FRAME, u0, u1, FOYER + 2.1, FOYER + 3.2, 0, .1)
            w.face(GLASS, u0 + .2, u1 - .2, FOYER + 2.25, FOYER + 3.05, .13)
flat(A, ROOF, BODY, TOP)
hall = [V(p) for p in ((5.2, -65.3), (68.7, -117.2), (111.2, -65.2), (47.7, -13.3))]
long, wide = hall[1] - hall[0], hall[3] - hall[0]
arc = lambda t: 18.0 + 3.6 * (1 - (2 * t - 1) ** 2)
steps = [k / 14 for k in range(15)]
grid(A, SHEET, [[(*(hall[0] + long * s + wide * t), arc(t)) for s in (0, .25, .5, .75, 1)] for t in steps], False)
for k in range(1, 12):
    q = hall[0] + long * k / 12
    for a, b in zip(steps, steps[1:]):
        beam(A, SHADE, (*(q + wide * a), arc(a) + .04), (*(q + wide * b), arc(b) + .04), .3, .22)
for w in walls(A, turned([tuple(p) for p in hall])):
    if abs(w.d.dot(long.normalized())) > .9:
        w.face(METAL, 0, w.L, TOP, 18.0)
        w.box(SHADE, 0, w.L, 17.6, 18.0, 0, .5)
    else:
        w.face(METAL, 0, w.L, TOP, 18.0)
        for a, b in zip(steps, steps[1:]):
            face(A, METAL, w.p(w.L * a, 18.0), w.p(w.L * b, 18.0), w.p(w.L * b, arc(b)), w.p(w.L * a, arc(a)))


def sign(w, u):
    "red letters on the roof edge above the silver swoosh"
    n = 26
    line = lambda t: (u - 17 + 34 * t, FOYER + 6.9 - 4.1 * t)
    for m, k0, k1, o in ((SILVER, 0, 1, .16), (STREAK, .16, .26, .19), (STREAK, .42, .52, .19), (STREAK, .68, .78, .19)):
        rows = []
        for k in (k0, k1):
            rows.append([])
            for i in range(n + 1):
                t = i / n
                h = 3.7 * t ** .55 * (1 - t ** 5) ** .5
                x, z = line(t)
                rows[-1].append(w.p(x, z + (k - .35) * h, o))
        grid(A, m, rows, False)
    w.box(FRAME, u - 12.2, u + 2.2, FOYER + 1.2, FOYER + 3.3, 0, .3)
    w.face(JOINT, u - 12, u + 2, FOYER + 1.35, FOYER + 3.15, .33)
    letters(A, WHITE, 'Arena', 2.9, lambda x, y: w.p(u + 10.5 + x + y * .3, FOYER + 3.1 + y, .42), .95)
    for o in (.55, .15):
        letters(A, RED, 'PORSCHE', 4.6, lambda x, y: w.p(u - 1 + x * 1.35, TOP + 2.35 + y, o), 1.05)
    for x in range(-15, 15, 4):
        beam(A, FRAME, w.p(u + x, TOP, .1), w.p(u + x, TOP + 3.6, .1), .12)
    w.box(FRAME, u - 16, u + 14, TOP + .55, TOP + .67, -.02, .1)


south = max(ws, key=lambda w: w.n.dot(V((-.64, -.77))))
north = max(ws, key=lambda w: w.n.dot(V((.64, .77))))
sign(south, 24)
sign(north, 24)

# grass bank with five flights of steps below the south-west front
B = 'Grass bank'
low = -2.2
a, b = 40.0, south.L - 4
deep = 9.5
face(B, GRASS, south.p(a, low - .4, deep), south.p(b, low - .4, deep), south.p(b, .3, 1.8), south.p(a, .3, 1.8))
south.shelf(STEP, a, b, .3, 0, 1.8, up=True)
for u in (a, b):
    way = 1 if u == a else -1
    south.box(CONCRETE, u - .3, u + .3, -8, .9, 0, 2.2)
    face(B, CONCRETE, *[south.p(u, z, o) for z, o in ((-8, 0), (-8, deep), (low, deep), (.3, 1.8), (.3, 0))][::way])
south.g = B
for k in range(5):
    u = a + 5 + (b - a - 10) * k / 4
    for j in range(12):
        south.box(STEP, u - 1.3, u + 1.3, .3 + (low - .5) * j / 11 - .45, .3 + (low - .5) * j / 11, 1.8 + 7.7 * j / 12, 1.8 + 7.7 * (j + 1) / 12)
    for s in (-1.35, 1.35):
        beam(B, FRAME, south.p(u + s, 1.25, 1.8), south.p(u + s, low + .8, deep), .07)
        for j in range(5):
            t = j / 4
            beam(B, FRAME, south.p(u + s, .3 + (low - .4) * t, 1.8 + 7.7 * t), south.p(u + s, 1.25 + (low - .45) * t, 1.8 + 7.7 * t), .06)

# The height data rises to 228 m inside the hall, which really stands level, so the ground is cut down there.
ROWS = [[min(z, -.05) for z in r] for r in ROWS]
settle(XS, YS, ROWS)
finish('schleyerhalle', '48.7938, 9.2275; x east, y north, z = 0 at 225.0 m above sea level',
       'Outlines © OpenStreetMap contributors (ODbL); heights and façades after photographs',
       (('1 Both halls from the west', (-190, -150, 34), (-20, -10, 6), 30), ('2 Porsche-Arena front', (-42, -122, 5), (16, -72, 8), 26),
        ('3 Schleyer-Halle', (-150, -60, 18), (-45, 25, 10), 32), ('4 From above', (-60, -210, 170), (-10, -5, 0), 30),
        ('5 From the north-east', (110, 120, 40), (0, -5, 6), 28)),
       ground=(.20, .21, .17), sun=(48, -60), relief=(XS, YS, ROWS))

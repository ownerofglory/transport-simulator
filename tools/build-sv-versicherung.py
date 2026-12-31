"""Build the SV SparkassenVersicherung headquarters at Löwentor from its OpenStreetMap outline; one photograph and aerial views guide the façades."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, mat, pick, start, turned, turning, walls

start('SparkassenVersicherung Löwentor')

GLASS = mat('Office glazing', (.11, .15, .175), .15, .3)
BRIGHT = mat('Sky-lit glazing', (.23, .30, .34), .15, .3)
LAMELLA = mat('Grey glass lamellas', (.30, .345, .355), .3, .3)
WHITE = mat('White steel edges', (.72, .73, .72), .5, .2)
OCHRE = mat('Ochre shutters', (.52, .30, .09), .7)
CONCRETE = mat('Exposed concrete', (.47, .46, .43), .92)
PARAPET = mat('Pale balcony parapets', (.60, .59, .56), .9)
WINDOW = mat('Dark strip windows', (.055, .065, .075), .25, .3)
BLACK = mat('Black attic cladding', (.045, .048, .052), .7, .2)
ROOF = mat('Gravel roof', (.34, .33, .30), .95)
SOLAR = mat('Solar panels', (.04, .06, .12), .25, .4)
STEEL = mat('Steel columns', (.55, .57, .57), .5, .4)
PLINTH = mat('Garden walls', (.44, .42, .38), .95)

XS = list(range(-120, 121, 40))
Z0 = 281.5
ROWS = [[z - Z0 for z in r] for r in (
    (275.5, 275.5, 275.5, 274.8, 273.2, 270.7, 266.8), (278.7, 278.9, 279.3, 278.7, 276.8, 273.7, 269.4), (283.1, 282.1, 282.0, 281.4, 279.3, 276.0, 271.9),
    (288.6, 286.6, 285.6, 284.5, 282.2, 278.9, 274.7), (296.7, 293.4, 290.9, 288.6, 286.1, 283.6, 281.0), (305.9, 301.6, 297.6, 294.0, 291.3, 289.0, 287.1),
    (316.2, 311.6, 307.3, 302.9, 299.3, 296.2, 293.0))]


def ground(x, y):
    i, j = min(max((x + 120) / 40, 0), 5.999), min(max((y + 120) / 40, 0), 5.999)
    a, b, u, v = int(i), int(j), i % 1, j % 1
    return (ROWS[b][a] * (1 - u) + ROWS[b][a + 1] * u) * (1 - v) + (ROWS[b + 1][a] * (1 - u) + ROWS[b + 1][a + 1] * u) * v


# The site climbs 15 m from the tracks to the vineyard. The app's ground hides nothing, so every bay starts just below the slope.
def bays(w, width):
    n = max(1, round(w.L / width))
    for k in range(n):
        u0, u1 = w.L * k / n, w.L * (k + 1) / n
        x, y, _ = w.p((u0 + u1) / 2, 0)
        yield k, u0, u1, min(ground(*w.p(u, 0)[:2]) for u in (u0, u1)) - .7, ground(x, y)


def base(w, m, u0, u1, foot, first):
    if foot < first:
        w.face(m, u0, u1, foot, first)


NEW, OLD = 3.65, 3.4


def ledge(w, m, u0, u1, z0, z1, out):
    w.face(m, u0, u1, z0, z1, out)
    w.shelf(m, u0, u1, z0, 0, out)
    w.shelf(m, u0, u1, z1, 0, out, True)


def glazed(group, poly, floors, z0=0, open_=None):
    "new building: bands of glass, grey lamellas and ochre shutters behind white edges; open_ names walls that stand on columns"
    top = z0 + NEW * floors
    for i, w in enumerate(walls(group, poly)):
        for k, u0, u1, foot, level in bays(w, 3.2):
            free = open_ and i in open_
            first = max(z0, foot)
            if not free:
                base(w, CONCRETE, u0, u1, foot, z0)
            for f in range(1 if free else 0, floors):
                z = z0 + NEW * f
                if z + NEW < level:
                    continue
                lo = max(z, first)
                w.face(LAMELLA, u0, u1, lo, max(z + 1.0, lo))
                if z + 1.0 > lo:
                    for j in range(3):
                        w.face(WHITE, u0, u1, z + .22 + .3 * j, z + .28 + .3 * j, .04)
                a = max(z + 1.0, lo)
                if a < z + 3.0:
                    m = (u0 + u1) / 2
                    w.face(BRIGHT if pick(k, f, i) > .72 else GLASS, u0, m, a, z + 3.0)
                    w.face(BRIGHT if pick(k, f, i, 3) > .72 else GLASS, m, u1, a, z + 3.0)
                    if pick(k, f, i, 9) > .35:
                        w.face(OCHRE, u0 + .12, u0 + .55, a, z + 3.0, .03)
                    w.face(WHITE, m - .035, m + .035, a, z + 3.0, .04)
                w.face(LAMELLA, u0, u1, max(z + 3.0, lo), z + NEW)
                ledge(w, WHITE, u0, u1, z + NEW - .16, z + NEW, .5)
        w.box(WHITE, 0, w.L, top, top + .55, -.2, .55)
    flat(group, ROOF, poly, top + .05)
    if open_:
        face(group, CONCRETE, *[(*p, z0 + NEW) for p in poly[::-1]])
    return top


def banded(group, poly, floors, z0=0, attic=True):
    "older building: projecting concrete parapets in front of dark window strips"
    top = z0 + OLD * floors
    for i, w in enumerate(walls(group, poly)):
        for k, u0, u1, foot, level in bays(w, 4.4):
            base(w, CONCRETE, u0, u1, foot, z0)
            for f in range(floors):
                z = z0 + OLD * f
                if z + OLD < level:
                    continue
                lo = max(z, foot)
                w.face(CONCRETE, u0, u1, lo, max(z + .9, lo))
                a = max(z + .9, lo)
                w.face(WINDOW, u0, u1, a, z + 2.75)
                w.face(CONCRETE, u0, u1, z + 2.75, z + OLD)
                if a < z + 2.0:
                    for d in (0, .5):
                        u = u0 + (u1 - u0) * d
                        w.face(PARAPET if d == 0 else BLACK, u - .08, u + .08, a, z + 2.75, .05)
                    ledge(w, PARAPET, u0 - (.5 if u0 < .1 else 0), u1 + (.5 if u1 > w.L - .1 else 0), z - .15, z + .85, .95)
        w.box(PARAPET, 0, w.L, top - .2, top + .8, -.2, .95)
    flat(group, ROOF, poly, top + .3)
    if attic:
        c = sum((V(p) for p in poly), V((0, 0))) / len(poly)
        ring = [tuple(V(p).lerp(c, .3)) for p in poly]
        for w in walls(group, ring):
            w.face(BLACK, 0, w.L, top, top + 3.0)
            for j in range(1, int(w.L / 1.2)):
                w.box(BLACK, 1.2 * j - .04, 1.2 * j + .04, top + .3, top + 3.0, 0, .08)
        flat(group, ROOF, ring, top + 3.0)
    return top


# OSM way 45817055, © OpenStreetMap contributors (ODbL), metres around 48.80991, 9.19161; split into its wings after aerial views
E_ = 'East wing'
east = [(68.5, -13.1), (80.0, -9.3), (51.1, 16.6), (64.4, 53.7), (64.7, 60.8), (55.0, 57.5), (56.5, 67.8), (40.1, 61.5), (35.8, 42.4), (33.7, 12.6), (52.2, -1.2)]
top = glazed(E_, east, 8, 0, open_={0, 1, 10})
for t in (.12, .4, .68, .95):                                             # the south-east arm stands on columns
    for a, b in (((69.2, -11.2), (52.4, .8)), ((77.6, -8.8), (54.2, 12.2))):
        p = V(a).lerp(V(b), t)
        turning(E_, STEEL, p.x, p.y, [(.42, ground(p.x, p.y) - .7), (.42, NEW)], 10)
for a, b in ((east[0], east[1]), (east[6], east[7])):   # white blades close the ends of the arms
    w = Wall(E_, a, b)
    g = min(ground(*a), ground(*b)) - .7
    w.box(WHITE, 0, .7, g, top + .55, -.3, .5)
    w.box(WHITE, w.L - .7, w.L, g, top + .55, -.3, .5)
W_ = 'Middle wing'
middle = [(-16.0, -5.2), (33.7, 12.6), (35.8, 42.4), (6.9, 32.0), (-26.0, 20.5)]
glazed(W_, middle, 7)

O1, O2, O3 = 'West block', 'South block', 'Stair block'
banded(O1, [(-98.7, -36.3), (-95.0, -40.5), (-78.4, -34.7), (-66.0, -28.0), (-62.1, -6.3), (-78.6, 9.1), (-90.8, 4.8)], 6)
banded(O2, [(-78.4, -34.7), (-68.2, -44.0), (-42.8, -67.2), (-36.9, -65.0), (-33.0, -47.6), (11.0, -31.6), (13.3, -25.1), (0.0, -15.3), (-16.0, -5.2),
            (-26.0, -15.0), (-57.2, -13.0), (-66.0, -24.0)], 5, 0, attic=False)
hexagon = [(-54, -24), (-40, -40), (-20, -32), (-14, -20), (-26, -16), (-50, -17)]
for w in walls(O2, hexagon):
    w.face(BLACK, 0, w.L, OLD * 5, OLD * 5 + 3.2)
    for j in range(1, int(w.L / 1.2)):
        w.box(BLACK, 1.2 * j - .04, 1.2 * j + .04, OLD * 5 + .3, OLD * 5 + 3.2, 0, .08)
flat(O2, ROOF, hexagon, OLD * 5 + 3.2)
banded(O3, [(-45.0, 14.0), (-38.0, 9.0), (-30.0, 13.0), (-30.0, 23.0), (-38.0, 25.6), (-45.0, 21.5)], 7, attic=False)


def panels(group, a, b, depth, rows, z, turn=0):
    "rows of solar panels between two points"
    a, b = V(a), V(b)
    d = (b - a) / rows
    n = V((-d.y, d.x)).normalized() * depth / 2
    for k in range(rows):
        p, q = a + d * (k + .15), a + d * (k + .7)
        c = [(*(p - n), z + .2), (*(q - n), z + .75), (*(q + n), z + .75), (*(p + n), z + .2)]
        face(group, SOLAR, *(c if (V(c[1]) - V(c[0])).cross(V(c[2]) - V(c[1])).z > 0 else c[::-1]))


R1, R2 = NEW * 8, NEW * 7
panels(E_, (71, -7), (47, 14), 7, 11, R1)
panels(E_, (45, 19), (56, 54), 8, 13, R1)
panels(W_, (-16, 9), (8, 18), 10, 9, R2)
panels(O1, (-86, -25), (-77, -6), 9, 8, OLD * 6 + 3)
for group, poly, z0, h in ((E_, [(42, 24), (49, 26), (47, 34), (40, 32)], R1, 3.0), (W_, [(10, 13), (32, 21), (31, 28), (9, 20)], R2, 2.6)):   # plant on the roofs
    for w in walls(group, turned(poly)):
        w.face(LAMELLA, 0, w.L, z0, z0 + h)
        for j in range(1, int(h / .4)):
            w.box(WHITE, 0, w.L, z0 + .4 * j - .04, z0 + .4 * j + .04, 0, .06)
    flat(group, ROOF, turned(poly), z0 + h)
C = 'Entrance canopy'
canopy = turned([(6, 2.0), (27, 9.4), (21, -8.5)])
for w in walls(C, canopy):
    w.box(WHITE, 0, w.L, 4.3, 4.7, -.2, .1)
flat(C, BRIGHT, canopy, 4.65)
face(C, WHITE, *[(*p, 4.35) for p in canopy[::-1]])
for x, y in ((20.6, -6), (11, 1), (24, 5)):
    turning(C, STEEL, x, y, [(.14, ground(x, y) - .7), (.14, 4.35)], 8)

T = 'Garden terrace'                                                    # low wing below the east garden, only its walls look out of the slope
terrace = [(51.1, 16.6), (98.9, 32.3), (94.2, 47.1), (86.6, 60.8), (64.4, 53.7)]
for w in walls(T, terrace)[:3]:
    for k, u0, u1, foot, level in bays(w, 4):
        if foot < 3.4:
            w.face(PLINTH, u0, u1, foot, 3.4)
            if foot < .4:
                w.face(WINDOW, u0 + .3, u1 - .3, max(foot + 1.6, .2), 2.6, .04)
            w.box(WHITE, u0, u1, 3.2, 3.5, -.2, .15)
flat(T, mat('Planted roof', (.20, .26, .10), .95), terrace, 3.4)

finish('sv-versicherung', '48.80991, 9.19161; x east, y north, z = 0 at 281.5 m above sea level',
       'Outline © OpenStreetMap contributors (ODbL); façades after one photograph and aerial views',
       (('1 From the U12', (-30, -130, 2), (-10, -10, 12), 24), ('2 Forecourt', (42, -46, 0), (14, 8, 12), 20),
        ('3 East end', (128, -50, 0), (50, 15, 12), 28), ('4 From above', (20, -170, 120), (-6, 0, 6), 32),
        ('5 West block', (-150, -70, 6), (-60, -20, 9), 28), ('6 Vineyard side', (10, 130, 45), (0, 10, 12), 26)),
       ground=(.19, .25, .12), sun=(48, -30), relief=(XS, XS, ROWS))

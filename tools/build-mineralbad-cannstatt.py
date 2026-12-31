"""Build the MineralBad Cannstatt from its OpenStreetMap outline; the glass hall follows photographs, the rest is simplified."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, letters, mat, settle, start, turned, turning, walls

start('MineralBad Cannstatt')

WHITE = mat('White render', (.70, .69, .66), .9)
STONE = mat('Yellow travertine base', (.50, .39, .22), .92)
JOINT = mat('Travertine joints', (.36, .28, .16), .95)
STEEL = mat('Light steel frame', (.55, .57, .58), .45, .5)
GLASS = mat('Green pool glass', (.10, .16, .155), .12, .3)
PANE = mat('Lighter panes', (.17, .25, .24), .12, .3)
DARK = mat('Dark windows', (.05, .065, .07), .2, .3)
ROOF = mat('Gravel roof', (.24, .235, .22), .96)
METAL = mat('Metal roof', (.38, .41, .42), .5, .4)
EDGE = mat('Dark roof edge', (.07, .075, .08), .7)
TEAL = mat('Teal billboard', (.02, .30, .33), .7)
AQUA = mat('Bright water print', (.24, .55, .58), .7)
FRAME = mat('Billboard frame', (.36, .33, .29), .85)
SIGN = mat('White letters', (.82, .82, .80), .6)

# OSM way 14614902, © OpenStreetMap contributors (ODbL), metres around 48.80956, 9.22293; x east, y north.
OUT = turned([(19.1, 64.9), (34.0, 56.4), (28.6, 47.0), (24.5, 49.3), (19.6, 40.6), (25.6, 37.2), (24.2, 33.7), (26.4, 32.4), (25.5, 24.3), (19.5, 25.5),
              (16.2, 19.7), (22.2, 16.3), (21.1, 4.6), (16.4, 5.1), (15.6, -5.0), (19.8, -5.4), (19.0, -12.9), (16.1, -15.3), (15.1, -19.1), (12.2, -21.1),
              (9.1, -20.9), (2.0, -26.4), (8.0, -48.2), (25.2, -46.9), (26.7, -52.5), (-15.6, -64.2), (-19.2, -51.0), (-28.5, -53.4), (-21.9, -41.3),
              (-27.8, -19.9), (-30.0, -18.6), (-24.7, -9.2), (8.9, 50.3), (14.9, 57.7), (12.9, 59.5)])
A, B = V((-33.3, -16.8)), V((8.0, 56.3))                # the glass front towards the tram stop
D = (B - A).normalized()
IN = V((D.y, -D.x))
DEEP, WING, HIGH, BASE = -4, 5.6, 10.2, .9


def glazed(w, u0, u1, z0, top, wide=1.25, high=1.15, o=.02, lit=0):
    "glass wall with a steel grid; top(u) gives the height"
    n = max(1, round((u1 - u0) / wide))
    us = [u0 + (u1 - u0) * k / n for k in range(n + 1)]
    for k, (a, b) in enumerate(zip(us, us[1:])):
        z, j = z0, 0
        while z < max(top(a), top(b)) - .02:
            q = [(a, z), (b, z), (b, min(z + high, top(b))), (a, min(z + high, top(a)))]
            q = [p for i, p in enumerate(q) if i < 2 or p[1] > z]
            if z < min(top(a), top(b)) and len(q) > 2:
                face(w.g, PANE if (k * 7 + j * 5 + lit) % 6 == 0 else GLASS, *[w.p(u, h, o) for u, h in q])
            z, j = z + high, j + 1
    for u in us:
        w.box(STEEL, u - .05, u + .05, z0, top(u), o, o + .13)
    j = 0
    while z0 + high * j < max(top(u0), top(u1)):
        z = z0 + high * j
        ok = [u for u in us if top(u) >= z - .01]
        if len(ok) > 1:
            w.box(STEEL, min(ok), max(ok), z - .04, z + .04, o, o + .1)
        j += 1


# ---- white wings around the pools ------------------------------------------------------------------------------------------------------------------------
W = 'White wings'
for i, w in enumerate(walls(W, OUT)):
    middle = V(w.p(w.L / 2, 0)[:2])
    w.face(WHITE, 0, w.L, BASE, WING)
    w.face(STONE, 0, w.L, DEEP, BASE + .02, .06)
    w.shelf(STONE, 0, w.L, BASE + .02, 0, .06, up=True)
    for k in range(1, int(w.L / 1.6) + 1):
        w.face(JOINT, min(w.L, 1.6 * k) - .03, min(w.L, 1.6 * k), 0, BASE, .07)
    w.box(EDGE, -.06, w.L + .06, WING - .1, WING + .28, -.25, .08)
    if (middle - A).dot(IN) < 3 and (middle - A).dot(D) > 0:
        continue                                       # behind the glass hall
    tram = w.n.x < -.8 and w.L > 15
    if tram:                                           # billboard and tall windows beside the glass hall
        u = w.L - 8.2
        w.box(FRAME, u - 4.1, u + 4.1, 1.35, 5.15, 0, .22)
        w.face(TEAL, u - 3.8, u + 3.8, 1.6, 4.9, .24)
        w.face(AQUA, u - 3.8, u + 3.8, 3.55, 4.9, .25)
        beam(W, SIGN, w.p(u + .4, 4.1, .27), w.p(u + 2.6, 4.35, .27), .5, .03)
        letters(W, SIGN, 'MeerGefühl', 1.0, lambda x, y: w.p(u - .4 + x, 3.0 + y, .27))
        letters(W, SIGN, 'MINERALBAD CANNSTATT', .42, lambda x, y: w.p(u + x, 2.1 + y, .27))
        for v in (w.L - 2.4, 3.0, 7.0):
            glazed(w, v - 1.1, v + 1.1, BASE, lambda u: 4.4, .75, .9)
    elif w.L > 7:
        n = round(w.L / 4.5)
        for k in range(n):
            u = w.L * (k + .5) / n
            glazed(w, u - 1.4, u + 1.4, BASE + .5, lambda u: 4.5, 1.0, 1.1)
flat(W, ROOF, OUT, WING)
for poly, z in (([(-8, -58), (18, -51), (17, -47.5), (3, -48.5), (-1, -34), (-14, -38)], 8.4), ([(4, -14), (13, -15), (14, 14), (12, 30), (6, 20)], 8.8), ([(15, 38), (22, 50), (18, 58), (11, 46)], 8.2)):
    poly = turned(poly)
    for w in walls(W, poly):                           # upper storeys with window bands
        w.face(WHITE, 0, w.L, WING - .1, z)
        w.box(EDGE, -.06, w.L + .06, z - .1, z + .25, -.25, .1)
        if w.L > 4:
            w.face(DARK, .5, w.L - .5, WING + .9, z - .7, .03)
            for k in range(int(w.L / 1.6)):
                u = .5 + (w.L - 1) * k / int(w.L / 1.6)
                w.box(WHITE, u - .05, u + .05, WING + .9, z - .7, .03, .1)
    flat(W, ROOF, poly, z)

# ---- tall glass hall with its sharp prow --------------------------------------------------------------------------------------------------------------------
H = 'Glass hall'
WIDE = 14.0
tip, end = tuple(A), tuple(B)
back0, back1 = tuple(A + IN * WIDE), tuple(B + IN * WIDE)
south, long = Wall(H, tip, back0), Wall(H, end, tip)
fall = lambda u: HIGH - (HIGH - WING - .2) * u / WIDE
glazed(south, .05, WIDE, BASE, fall, 1.0, 1.0, lit=1)
glazed(long, .05, long.L - .05, BASE, lambda u: HIGH - .12, 1.25, 1.15)
north = Wall(H, back1, end)
glazed(north, .05, WIDE, BASE, lambda u: fall(WIDE - u), 1.0, 1.0)
for w in (south, long, north):
    w.box(STONE, 0, w.L, DEEP, BASE, 0, .25)
    for k in range(1, int(w.L / 1.6)):
        w.face(JOINT, 1.6 * k - .03, 1.6 * k, 0, BASE - .05, .262)
over = .55
r = [(*(A - IN * over - D * over), HIGH + .17), (*(A + IN * WIDE - D * over), WING + .2), (*(B + IN * WIDE + D * over), WING + .2), (*(B - IN * over + D * over), HIGH + .17)]
face(H, METAL, *r)
face(H, WHITE, *[(x, y, z - .3) for x, y, z in r[::-1]])
for a, b in zip(r, r[1:] + r[:1]):
    face(H, EDGE, (a[0], a[1], a[2] - .3), (b[0], b[1], b[2] - .3), b, a)
a, b, c, d = (V(p) for p in r)
for k in range(1, 60):                                 # standing seams, and rooflights in every fourth field
    t = k / 60
    beam(H, STEEL, a.lerp(d, t) + V((0, 0, .03)), b.lerp(c, t) + V((0, 0, .03)), .06, .06)
    if k % 5 == 2:
        p = lambda u, v: a.lerp(d, u).lerp(b.lerp(c, u), v) + V((0, 0, .08))
        face(H, PANE, p(t + .001, .25), p(t + .001, .7), p(t + .0155, .7), p(t + .0155, .25))
for w, u in ((south, .0), (long, long.L)):             # steel post at the prow
    w.box(STEEL, u - .14, u + .14, BASE, HIGH, -.1, .2)
for k in range(5):                                     # tubular trusses that carry the roof beyond the glass
    u = WIDE * (.42 + .13 * k)
    beam(H, STEEL, south.p(u, fall(u) + .1, .9), south.p(u + 1.8, max(fall(u + 1.8), WING) + 1.3, .9), .14)
    beam(H, STEEL, south.p(u + 1.8, fall(u + 1.8) + .1, .9), south.p(u + 1.8, max(fall(u + 1.8), WING) + 1.3, .9), .12)
beam(H, STEEL, south.p(WIDE * .3, fall(WIDE * .3) + .4, .9), south.p(WIDE + 1.4, WING + 1.5, .9), .16)
C = 'Round towers'
for x, y in ((-25.7, -3.9), (-18.2, 9.4), (-10.5, 23.0), (-2.9, 36.6)):   # half-round bays along the glass front
    turning(C, STONE, x, y, [(2.05, DEEP), (2.05, BASE)], 24)
    turning(C, WHITE, x, y, [(1.95, BASE - .05), (1.95, HIGH + .5)], 24)
    turning(C, EDGE, x, y, [(1.95, HIGH + .4), (2.08, HIGH + .45), (2.08, HIGH + .75), (0, HIGH + .76)], 24, False)

T0 = 222.6
XS = list(range(-80, 81, 20))
ROWS = [[z - T0 for z in r] for r in (
    (222.1, 222.0, 221.8, 222.2, 223.5, 225.3, 227.9, 231.6, 236.3), (222.3, 222.1, 221.8, 222.2, 223.5, 225.4, 228.2, 232.2, 237.2),
    (222.6, 222.4, 222.0, 222.3, 223.6, 225.6, 228.4, 232.5, 237.7), (222.9, 222.7, 222.3, 222.5, 223.8, 225.8, 228.6, 232.7, 237.8),
    (223.2, 223.1, 222.5, 222.8, 224.1, 226.0, 228.8, 232.7, 237.7), (223.4, 223.3, 222.7, 222.9, 224.1, 226.1, 228.8, 232.5, 237.2),
    (223.1, 223.1, 222.5, 222.8, 224.0, 225.8, 228.3, 231.8, 236.2), (222.5, 222.5, 222.1, 222.4, 223.5, 225.2, 227.5, 230.6, 234.5),
    (221.6, 221.7, 221.5, 221.9, 222.9, 224.4, 226.3, 229.0, 232.4))]
settle(XS, XS, ROWS)
finish('mineralbad-cannstatt', '48.80956, 9.22293; x east, y north, z = 0 at 222.6 m above sea level',
       'Outline © OpenStreetMap contributors (ODbL); glass hall after photographs, other parts simplified',
       (('1 From the track', (-66, -36, 3), (-22, -14, 5), 24), ('2 Glass prow', (-58, -44, 2), (-27, -22, 5), 32),
        ('3 Glass front', (-84, 50, 4), (-14, 16, 5), 26), ('4 Park side', (72, 10, 26), (8, 0, 4), 28),
        ('5 From above', (-85, -35, 62), (-2, 0, 2), 30), ('6 South wing', (-45, -92, 14), (-6, -42, 4), 28)),
       ground=(.22, .24, .14), sun=(50, -70), relief=(XS, XS, ROWS))

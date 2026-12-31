"""Build the Mineralbad Leuze with Otto Herbert Hajek's sculptures from its OpenStreetMap outline; façades follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, letters, mat, settle, start, turned, turning, walls

start('Mineralbad Leuze')

BLUE = mat('Leuze blue', (.035, .25, .62), .45)
SKY = mat('Light blue panels', (.13, .47, .74), .45)
GLASS = mat('Blue-grey glazing', (.075, .12, .16), .15, .3)
SLOPE = mat('Sloping glazing', (.05, .10, .20), .15, .4)
STEEL = mat('Brushed steel', (.56, .575, .59), .35, .6)
SEAM = mat('Steel joints', (.30, .31, .325), .5, .4)
BLACK = mat('Black lines', (.025, .025, .028), .7)
RED = mat('Hajek red', (.56, .035, .045), .5)
YELLOW = mat('Hajek yellow', (.86, .60, .02), .5)
ORANGE = mat('Hajek orange', (.76, .235, .07), .6)
WHITE = mat('White walls', (.78, .775, .75), .9)
CREAM = mat('Cream plaster', (.61, .55, .45), .92)
GREEN = mat('Grass roof', (.15, .23, .075), .97)
EARTH = mat('Dry grass roof', (.265, .235, .13), .97)
GRAVEL = mat('Gravel roof', (.42, .40, .36), .95)
TRAVERTINE = mat('Travertine', (.62, .52, .37), .9)
WATER = mat('Mineral water', (.045, .42, .47), .12, .1)
RIM = mat('Pool edge', (.74, .73, .69), .85)
PAVING = mat('Pool paving', (.50, .47, .42), .93)

# OSM way 111828152 and its parts, © OpenStreetMap contributors (ODbL), metres around 48.79865, 9.2106
DEEP, H = -7, 4.5


def ring(x, y, r, n=16, a0=0):
    return [(x + r * math.cos(a0 + 2 * math.pi * k / n), y + r * math.sin(a0 + 2 * math.pi * k / n)) for k in range(n)]


def glazed(group, poly, top, skip=(), step=1.9):
    "glass front between blue steel, with a sloping strip of glass below the blue fascia"
    for i, w in enumerate(walls(group, poly)):
        if i in skip:
            continue
        w.face(BLUE, 0, w.L, DEEP, .35)
        w.face(GLASS, 0, w.L, .35, top - 1.55)
        face(group, SLOPE, w.p(0, top - 1.55, .75), w.p(w.L, top - 1.55, .75), w.p(w.L, top - .5, .05), w.p(0, top - .5, .05))
        w.shelf(BLUE, 0, w.L, top - 1.55, 0, .75)
        w.box(SKY, -.03, w.L + .03, top - 1.66, top - 1.5, .6, .82)
        w.box(BLUE, -.03, w.L + .03, top - .55, top + .15, -.15, .22)
        w.box(SKY, 0, w.L, 2.05, 2.15, 0, .06)
        n = max(1, round(w.L / step))
        for k in range(n + 1):
            u = min(max(w.L * k / n, .05), w.L - .05)
            w.box(SKY, u - .05, u + .05, .35, top - 1.55, 0, .09)
            beam(group, SKY, w.p(u, top - 1.5, .78), w.p(u, top - .5, .08), .09)


# ---- low halls around the round pool court ----------------------------------------------------------------------------------------------------------------
B = 'Bath halls'
halls = [(1.1, 11.8), (4.2, 10.9), (8.5, 5.2), (14.7, 6.7), (21.3, -1.8), (30.5, 5.0), (46.3, -11.5), (64.1, 5.5), (75.0, -5.8), (57.2, -22.9), (48.4, -13.7),
         (45.6, -13.7), (43.5, -11.9), (40.5, -10.1), (38.0, -9.1), (35.4, -8.4), (32.6, -8.0), (29.9, -8.0), (27.2, -8.4), (24.5, -9.1), (22.0, -10.2),
         (19.6, -11.6), (17.5, -13.2), (15.6, -15.2), (13.9, -17.4), (12.6, -19.8), (11.6, -22.3), (10.9, -25.0), (10.6, -27.7), (10.6, -30.5), (11.0, -33.2),
         (11.8, -35.8), (12.8, -37.9), (14.3, -40.7), (16.0, -42.8), (4.4, -51.5), (0.6, -53.4), (-12.1, -62.8), (-28.7, -33.9), (-27.0, -23.6), (-29.0, -23.4),
         (-28.2, -18.0), (-28.5, -9.1), (-29.2, -5.0), (-30.5, -0.4), (-24.4, 2.7), (-23.3, 12.7), (-20.9, 12.5), (-7.1, 23.0)]
halls = halls[::-1] if turned(halls) != halls else halls
side = {frozenset(q): i for i, q in enumerate(zip(halls, halls[1:] + halls[:1]))}
hidden = {side[frozenset(q)] for q in (((30.5, 5.0), (46.3, -11.5)), ((46.3, -11.5), (64.1, 5.5)), ((75.0, -5.8), (64.1, 5.5)), ((-7.1, 23.0), (1.1, 11.8)))}
glazed(B, halls, H, hidden)
flat(B, GREEN, halls, H)
lobby = [(-28.0, -22.5), (-14.6, -24.0), (-12.6, -13.8), (-8.0, -9.8), (-4.2, -2.9), (-17.9, 7.4), (-23.5, 3.4), (-29.8, -.8), (-28.4, -5.0), (-27.6, -9.1)]
flat(B, EARTH, turned(lobby), H + .06)
for w in walls(B, turned(lobby)):
    w.box(SKY, 0, w.L, H, H + .32, -.12, .12)
for x, y in ((-5.0, -14.0), (-6.7, -19.7), (-7.5, -25.9), (-7.4, -32.1), (-6.3, -38.2), (-4.3, -44.0)):   # white tent-like roof lights
    turning(B, WHITE, x, y, [(1.45, H), (1.45, H + .25), (.12, H + 1.75), (0, H + 1.8)], 8, False)
court = (28.6, -26.9)
walk = [p for p in halls if math.dist(p, court) < 20.5]
for a, b in zip(walk, walk[1:]):                                          # steel walkway along the roof edge
    p, q = (V(x) + (V(x) - V(court)).normalized() * 1.1 for x in (a, b))
    beam(B, STEEL, (*p, H + 1.0), (*q, H + 1.0), .06)
    beam(B, STEEL, (*p, H), (*p, H + 1.0), .05)

# ---- pools ---------------------------------------------------------------------------------------------------------------------------------------------------
O = 'Pools'


def pool(poly, z=.42):
    poly = turned(poly)
    c = sum((V(p) for p in poly), V((0, 0))) / len(poly)
    for w in walls(O, poly):
        w.face(RIM, 0, w.L, DEEP, z)
        w.shelf(RIM, 0, w.L, z, -.45, 0, True)
        w.face(RIM, w.L, 0, z - .12, z, -.45)
    flat(O, WATER, poly, z - .1)


flat(O, PAVING, ring(28.6, -26.9, 18.2, 40), .12)
pool([(20.6, -24), (21.3, -20.6), (24.2, -18), (28, -17.4), (31.2, -18.8), (33.6, -21.6), (36.8, -22.8), (37.6, -26.4), (35.4, -29.8), (31.6, -31.4), (28.6, -34.4),
      (24.6, -33.8), (22.4, -30.6), (20.3, -28)])
turning(O, STEEL, 27, -25, [(.12, .3), (.12, 2.6), (1.3, 2.9), (1.3, 3.0), (0, 3.05)], 14, False)
pool([(65.1, -23.1), (73.4, -32.4), (62.6, -44.3), (57.6, -48.7), (54.5, -48.4), (48.1, -41.0), (48.5, -37.8), (53.0, -37.1), (63.8, -26.8)])
pool([(67.7, -20.6), (72.0, -25.1), (72.8, -20.9), (75.7, -19.0), (79.1, -19.7), (81.0, -23.0), (80.4, -25.7), (87.1, -33.3), (86.8, -36.4), (71.7, -50.5), (68.4, -50.3),
      (63.4, -45.0), (74.3, -33.4)])

# ---- drums and the steel chimney ----------------------------------------------------------------------------------------------------------------------------------
D = 'Drums'


def drum(x, y, r, z0, z1, peak, louvres=0, cap=SKY):
    for k, w in enumerate(walls(D, ring(x, y, r, 12, math.pi / 12))):
        w.face(SKY if k % 2 else BLUE, 0, w.L, z0, z1)
        w.box(BLACK, w.L - .03, w.L, max(z0, 0), z1, 0, .02)
        for j in range(louvres):
            w.box(BLUE, 0, w.L, z1 - .3 - .3 * j, z1 - .14 - .3 * j, 0, .16)
        face(D, cap, w.p(0, z1), w.p(w.L, z1), (x, y, peak))
        beam(D, BLUE, w.p(0, z1, 0), (x, y, peak), .07)


drum(-25.0, -8.0, 3.2, DEEP, 9.0, 10.6, 6)
for k, w in enumerate(walls(D, ring(-27.0, -14.8, 3.5, 10))):               # round bay with a ribbon of glass
    w.face(BLUE, 0, w.L, DEEP, 2.5)
    face(D, SLOPE, w.p(.04, 2.5), w.p(w.L - .04, 2.5), w.p(w.L - .16, 3.9, -.5), w.p(.16, 3.9, -.5))
    beam(D, SKY, w.p(0, 2.5), w.p(.1, 3.9, -.5), .14)
    w.box(SKY, 0, w.L, 2.4, 2.55, 0, .06)
    w.box(BLUE, .05, w.L - .05, 3.9, H + .4, -.8, -.42)
flat(D, SKY, ring(-27.0, -14.8, 3.0, 10), H + .4)
turning(D, STEEL, -26.7, -14.7, [(2.0, H + .4), (1.85, H + .95), (1.4, H + 1.4), (.75, H + 1.7), (0, H + 1.8)], 18)
drum(-22.0, 4.6, 2.1, DEEP, 5.2, 6.3)
X = 'Steel chimney'
foot, d = V((-24.55, -2.6)), V((-.19, -.98)).normalized()
n = V((-d.y, d.x))


def slab(m, profile, half, shift=0):
    "side profile of (along, height) points extruded across the chimney"
    p = lambda s, z, o: (*(foot + d * s + n * o), z)
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(profile, profile[1:] + profile[:1]))
    profile = profile if area > 0 else profile[::-1]
    face(X, m, *[p(s, z, shift - half) for s, z in profile])
    face(X, m, *[p(s, z, shift + half) for s, z in profile[::-1]])
    for a, b in zip(profile, profile[1:] + profile[:1]):
        face(X, m, p(*a, shift - half), p(*a, shift + half), p(*b, shift + half), p(*b, shift - half))


slab(STEEL, [(-1.2, 4.6), (2.0, 6.6), (6.6, 10.6), (7.6, 9.8), (7.6, 13.0), (3.6, 13.0)], .95)
for z in (6.4, 8.2, 10.0, 11.6):
    s0 = -1.2 + 4.8 * (z - 4.6) / 8.4
    for o in (-.98, .98):
        beam(X, SEAM, (*(foot + d * (s0 + .1) + n * o), z), (*(foot + d * min(7.5, 2.0 + (z - 6.6) * 1.15 if z > 6.6 else 2.0) + n * o), z), .05, .03)
UP = V((*(d * .62), .785))                                                   # three square flues lean towards the park
for k in range(3):
    a = V((*(foot + d * (4.0 + 1.5 * k)), 12.6))
    beam(X, STEEL, a, a + UP * (5.2 + .3 * k), 1.15, 1.15)
    tip = a + UP * (5.2 + .3 * k)
    beam(X, BLACK, tip, tip + UP * .02, .95, .95)
for j in range(6):                                                           # sharp cooling fins across the flues
    c = V((*(foot + d * 5.4), 13.1)) + UP * .62 * j
    beam(X, SEAM, c - V((*d, 0)) * 2.7, c + V((*d, 0)) * 2.9, 1.75, .09)

# ---- entrance --------------------------------------------------------------------------------------------------------------------------------------------------
E = 'Entrance'
a, b = V((-24.4, 2.7)), V((-30.5, -.4))
w = Wall(E, a, b)
u0, u1 = .8, w.L - .6
for u in (u0, u1):
    for o in (1.4, 3.6, 5.6):
        w.box(SKY, u - .09, u + .09, -.6, 3.1, o - .09, o + .09)
w.box(SKY, u0 - .3, u1 + .3, 3.1, 3.5, 0, 5.9)
w.box(BLUE, u0 + .2, u1 - .2, 2.5, 3.1, 5.4, 5.6)
letters(E, WHITE, 'LEUZE', .62, lambda x, y: w.p((u0 + u1) / 2 + x, 2.8 + y, 5.64), 1.25)
for k in range(5):                                                            # curved glass over the canopy
    t0, t1 = math.pi * k / 5, math.pi * (k + 1) / 5
    m = (u0 + u1) / 2
    r = (u1 - u0) / 2 + .2
    q = [w.p(m - r * math.cos(t), 3.5 + .9 * math.sin(t), o) for t, o in ((t0, 5.8), (t1, 5.8), (t1, .1), (t0, .1))]
    face(E, SLOPE, *q)
    beam(E, SKY, q[0], q[3], .08)

# ---- buildings by the bridge with Hajek's painted walls ------------------------------------------------------------------------------------------------------------------
N = 'Bridge buildings'


def paint(w, u0, u1, z0, z1, seed):
    "colour fields and black lines in Hajek's angular manner"
    c, h = (u0 + u1) / 2, (z1 - z0) / 2
    zc = z0 + h
    s = min(h, (u1 - u0) / 5)
    flip = -1 if seed % 2 else 1
    q = lambda x, y, o: w.p(c + flip * x * s, zc + y * s, o)
    for i, (m, pts) in enumerate(((SKY, ((-2, .2), (-.6, .2), (0, .9), (-2, .9))), (YELLOW, ((-1.7, -.35), (-1.2, -.35), (0, .85), (-.5, .85))),
                                  (ORANGE, ((-2.1, -.9), (-1.2, -.9), (-.7, -.35), (-2.1, -.35))), (SKY, ((-.6, -.9), (-.1, -.9), (.6, -.1), (.1, -.1))),
                                  (ORANGE, ((.8, -.8), (1.4, -.8), (2.1, 0), (1.5, 0))))):
        p = [q(x, y, .03 + .004 * i) for x, y in pts]
        face(w.g, m, *(p if flip > 0 else p[::-1]))
    for i, (p, r) in enumerate((((-2.1, -.95), (-.2, .92)), ((-2.1, -.35), (.4, -.35)), ((.4, -.35), (1.1, .35)), ((1.1, .35), (.2, .95)), ((1.1, .9), (2.1, -.1)),
                                ((2.1, -.1), (1.0, -.1)), ((1.0, -.1), (.3, -.9)), ((-.9, -.95), (-.3, -.35)), ((-2.1, .2), (-.9, .2)))):
        beam(w.g, BLACK, q(*p, .06), q(*r, .06), .13, .05)


def block(poly, top, wall, floors, blank=(), trim=BLUE, roof=GRAVEL, painted=()):
    for i, w in enumerate(walls(N, poly)):
        w.face(wall, 0, w.L, DEEP, top)
        w.box(trim, -.06, w.L + .06, top - .1, top + .75, -.2, .16)
        if i in painted:
            paint(w, .4, w.L - .4, .2 if floors > 1 else -2.4, top - .4, i)
        if i in blank or w.L < 3:
            continue
        for z in floors if isinstance(floors, tuple) else range(floors):
            z = z * 3.4
            w.box(trim, .6, w.L - .6, z + .55, z + 1.15, 0, .05)
            w.face(GLASS, .6, w.L - .6, z + 1.15, z + 2.65, .04)
            for k in range(int(w.L / 1.6) + 1):
                u = .6 + (w.L - 1.2) * k / int(w.L / 1.6)
                w.box(WHITE, u - .05, u + .05, z + 1.15, z + 2.65, .04, .1)
    flat(N, roof, poly, top + .1)


block(turned([(2.7, 30.9), (24.2, 47.0), (33.0, 36.2), (11.6, 19.8)]), 10.6, WHITE, 3)
block(turned([(-7.1, 23.0), (-19.1, 39.7), (-15.3, 42.3), (-17.0, 44.8), (-10.5, 49.4), (2.7, 30.9), (11.6, 19.8), (1.1, 11.8)]), 7.2, CREAM, 2, roof=EARTH)
up = Wall(N, (-19.1, 39.7), (-7.1, 23.0))
up.box(CREAM, .5, 12.5, .1, 6.9, 0, .22)
face_ = Wall(N, up.p(.5, 0, .22)[:2], up.p(12.5, 0, .22)[:2])
paint(face_, .3, face_.L - .3, .5, 6.6, 0)
for x, y, r in ((13, 32, 1.1), (19, 37, 1.4), (24, 38, 1.0)):                 # plant on the white block
    turning(N, STEEL, x, y, [(r, 10.7), (r, 12.4), (0, 12.6)], 12, False)

L = 'Riverside'
river = turned([(30.5, 5.0), (46.3, -11.5), (64.1, 5.5), (47.3, 23.1), (29.1, 6.4)])
for w in walls(L, river):
    w.face(WHITE, 0, w.L, DEEP, H)
    w.box(BLUE, -.05, w.L + .05, H - .1, H + .6, -.2, .16)
    if w.n.dot(V((1, 1))) > .9:
        paint(w, .5, w.L * .5, -2.6, H - .4, 0)
        paint(w, w.L * .5, w.L - .5, -2.6, H - .4, 1)
    elif w.L > 10 and w.n.dot(V((-1, 1))) > .9:
        w.box(BLUE, .8, w.L - .8, .8, 1.4, 0, .05)
        w.face(GLASS, .8, w.L - .8, 1.4, 3.2, .04)
flat(L, GREEN, river, H + .1)
hut = turned([(40.8, 5.0), (47.8, 11.8), (55.7, 3.5), (48.7, -3.2)])
for w in walls(L, hut):
    w.face(STEEL, 0, w.L, H, H + 3.4)
    w.box(SEAM, -.1, w.L + .1, H + 3.2, H + 3.5, -.2, .15)
    for k in range(1, int(w.L / 1.4)):
        w.box(SEAM, 1.4 * k - .03, 1.4 * k + .03, H, H + 3.2, 0, .04)
flat(L, GRAVEL, hut, H + 3.45)
w = Wall(L, (75.0, -5.8), (64.1, 5.5))
w.face(WHITE, 0, w.L, DEEP, H)
w.box(BLUE, -.05, w.L + .05, H - .1, H + .6, -.2, .16)
paint(w, .5, w.L - .5, -2.6, H - .4, 1)

# ---- sculpture on the forecourt -------------------------------------------------------------------------------------------------------------------------------------------
Y, SX, SY = 'Hajek sculpture', -45.0, -11.0
for r, z in ((3.6, .16), (2.7, .32), (1.9, .48)):
    turning(Y, TRAVERTINE, SX, SY, [(r, -2), (r, z), (0, z)], 14, False)
for a in range(0, 360, 45):                                                      # travertine benches
    if a in (45, 180):
        continue
    x, y = SX + 5.6 * math.cos(math.radians(a)), SY + 5.6 * math.sin(math.radians(a))
    t = V((-math.sin(math.radians(a)), math.cos(math.radians(a)), 0)) * (1.2 + .5 * (a % 90 == 0))
    beam(Y, TRAVERTINE, V((x, y, .1)) - t, V((x, y, .1)) + t, .85, 1.3)
beam(Y, RED, (SX, SY, .3), (SX, SY, 2.6), .62)
for a in (20, 110):                                                              # two nested diamonds crossing at right angles
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    q = lambda r, z: (SX + r * c, SY + r * s, z)
    for r, half, mid, m, t in ((2.55, 2.75, 4.7, RED, .72), (1.55, 1.7, 4.75, BLUE, .3), (1.05, 1.2, 4.75, RED, .5)):
        pts = [q(0, mid - half), q(r, mid), q(0, mid + half), q(-r, mid)]
        for p, e in zip(pts, pts[1:] + pts[:1]):
            v = (V(e) - V(p)).normalized() * t * .35
            beam(Y, m, V(p) - v, V(e) + v, t, t)
    for e in (-1, 1):                                                              # arms drop from the shafts to embrace the diamonds
        beam(Y, RED, q(e * .42, 8.0), q(e * 2.95, 4.9), .62)
        beam(Y, RED, q(e * .42, 7.75), q(e * .42, 10.4), .62)
for a, m, r in ((200, YELLOW, 2.0), (228, BLUE, 2.5), (252, ORANGE, 2.0), (276, BLUE, 2.5)):
    beam(Y, m, (SX, SY, 3.3), (SX + r * math.cos(math.radians(a)), SY + r * math.sin(math.radians(a)), .25), .42)

XS, YS = list(range(-60, 101, 20)), list(range(-80, 61, 20))
Z0 = 222.8
ROWS = [[z - Z0 for z in r] for r in (
    (223.8, 223.3, 223.2, 223.4, 223.6, 223.9, 224.2, 224.4, 224.7), (223.5, 223.0, 222.8, 222.8, 223.0, 223.1, 223.2, 224.5, 221.7), (223.3, 222.8,
    222.6, 222.6, 222.5, 223.0, 223.7, 222.9, 218.8), (223.3, 222.9, 222.7, 222.5, 222.5, 222.5, 223.5, 219.9, 217.5), (223.3, 223.0, 222.8, 222.4,
    223.2, 220.7, 219.5, 218.4, 217.7), (223.3, 223.1, 223.1, 223.0, 222.2, 218.7, 217.1, 218.0, 218.1), (223.0, 222.7, 222.6, 222.9, 219.5, 217.7,
    217.9, 218.0, 218.0), (222.2, 222.3, 220.4, 219.8, 218.2, 217.7, 218.2, 218.0, 218.0))]
settle(XS, YS, [[z - 1.6 for z in r] for r in ROWS])               # the app's ground ends in a step at the river
finish('mineralbad-leuze', '48.79865, 9.2106; x east, y north, z = 0 at 222.8 m above sea level',
       'Outline © OpenStreetMap contributors (ODbL); façades after photographs; sculptures and wall paintings by Otto Herbert Hajek',
       (('1 Forecourt', (-66, -20, 3), (-30, -7, 6), 26), ('2 From the bridge', (-20, 92, 14), (4, 10, 3), 28),
        ('3 Pool court', (48, -66, 9), (14, -14, 2), 26), ('4 From above', (-70, -100, 80), (12, -8, 0), 32),
        ('5 River side', (110, 60, 12), (40, 8, 1), 30), ('6 Chimney', (-52, -8, 5), (-24, -7, 9), 34)),
       ground=(.22, .26, .15), sun=(48, -50), relief=(XS, YS, ROWS))

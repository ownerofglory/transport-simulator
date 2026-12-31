"""Build the Züblin-Haus in Stuttgart-Möhringen (Gottfried Böhm, 1984) from its OpenStreetMap outline; the façades follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, letters, mat, pick, settle, start, turning, walls

start('Züblin-Haus Möhringen')

PINK = mat('Pink precast concrete', (.55, .335, .285), .88)
RED = mat('Dark red precast columns', (.38, .19, .155), .88)
PALE = mat('Pale concrete lintels', (.60, .47, .41), .88)
SHADE = mat('Shaded concrete', (.16, .095, .085), .9)
GLASS = mat('Office windows', (.10, .13, .155), .2, .3)
BLUE = mat('Blue-grey window frames', (.12, .19, .25), .5, .2)
HALL = [mat('Hall glazing', (.27, .35, .385), .15, .3), mat('Hall glazing in shade', (.20, .27, .305), .15, .3)]
STEEL = mat('Light steel frames', (.60, .63, .62), .5, .4)
METAL = mat('Grey metal roof', (.36, .39, .40), .6, .4)
ROOF = mat('Pinkish gravel roof', (.33, .26, .23), .95)
PORTAL = mat('Blue entrance portal', (.035, .07, .22), .4, .2)
PAVE = mat('Forecourt paving', (.36, .31, .27), .95)
SIGN = mat('Sign red', (.45, .03, .035), .5)
BLIND = mat('White blinds', (.68, .67, .63), .8)

# OSM ways 30686798 and 386272864–386272866, © OpenStreetMap contributors (ODbL), metres around 48.72778, 9.13255, turned onto the
# axes of the glass hall: s across it towards the east, t along it towards the north
O, S_ = V((8.95, -.26)), V((.9972, -.0746))
T_ = V((-S_.y, S_.x))
P = lambda s, t: tuple(O + S_ * s + T_ * t)
Q = lambda s, t, z: (*P(s, t), z)
box4 = lambda s0, s1, t0, t1: [P(s0, t0), P(s1, t0), P(s1, t1), P(s0, t1)]      # sides: south, east, north, west
IN, OUT, HALF, END = 11.15, 26.0, 30.6, 46.6
STOREY, DEEP = 3.32, -4


def pier(w, u, z1, wide=.95):
    "double column with a bracket on every floor"
    for d in (-wide / 2, wide / 2):
        w.box(RED, u + d - .2, u + d + .2, DEEP, z1, 0, .42)
    for k in range(1, int(z1 / STOREY) + 1):
        z = STOREY * k
        w.box(RED, u - wide / 2 - .42, u + wide / 2 + .42, z - .62, z - .12, 0, .55)


def bay(w, a, b, floors, n, z0=0):
    "one bay between columns: a window band with cut-off upper corners on each floor"
    for k in range(floors):
        z = z0 + STOREY * k
        lo, hi = z + (.95 if k else .5), z + 2.75
        if n > 1:
            w.face(SHADE, a, b, lo, hi, .02)
        w.box(PALE, a, b, hi, hi + .3, 0, .14)
        w.box(PINK, a + .05, b - .05, z - .2 if k else z, lo - .06, 0, .22)
        m = (b - a) / n
        for j in range(n):
            u0, u1 = a + m * j + .1, a + m * (j + 1) - .1
            if n == 1:                                    # the end walls have single windows
                u0, u1 = (a + b) / 2 - .85, (a + b) / 2 + .85
            c = .24
            face(w.g, BLUE, w.p(u0, lo, .05), w.p(u1, lo, .05), w.p(u1, hi - c, .05), w.p(u1 - c, hi, .05), w.p(u0 + c, hi, .05), w.p(u0, hi - c, .05))
            pane = BLIND if pick(k, j, a, w.a.x) > .93 else GLASS
            face(w.g, pane, w.p(u0 + .09, lo + .09, .07), w.p(u1 - .09, lo + .09, .07), w.p(u1 - .09, hi - c - .05, .07),
                 w.p(u1 - c - .04, hi - .09, .07), w.p(u0 + c + .04, hi - .09, .07), w.p(u0 + .09, hi - c - .05, .07))


def front(w, floors, bays, n, a=0, b=None, top=None):
    b = w.L if b is None else b
    top = top or STOREY * floors + .5
    w.face(PINK, a, b, DEEP, top)
    m = (b - a) / bays
    for k in range(bays):
        bay(w, a + m * k + .72, a + m * (k + 1) - .72, floors, n)
    for k in range(bays + 1):
        u = min(max(a + m * k, a + .72), b - .72)
        pier(w, u, STOREY * floors)
    w.box(PALE, a, b, top - .28, top, -.3, .3)


def stair(group, s, t, z1, cap=2.4, r=2.55, glass=False):
    "round stair tower with a window strip on every floor and a pointed glass cap"
    x, y = P(s, t)
    turning(group, HALL[1] if glass else RED, x, y, [(r, DEEP), (r, z1)], 16, smooth=False)
    turning(group, STEEL if glass else PINK, x, y, [(r + .02, z1 - .02), (r + .15, z1), (r + .15, z1 + .3), (1.5, z1 + cap * .5)], 16, smooth=False)
    turning(group, STEEL, x, y, [(1.5, z1 + cap * .5), (0, z1 + cap * 1.25)], 8, smooth=False)
    for k in range(int((z1 - .4) / STOREY)):
        z = STOREY * k
        for j in range(16):
            a0, a1 = 2 * math.pi * j / 16, 2 * math.pi * (j + 1) / 16
            p = lambda a, z, o: (x + (r + o) * math.cos(a), y + (r + o) * math.sin(a), z)
            if glass:
                face(group, STEEL, p(a0, z + 3.2, .04), p(a1, z + 3.2, .04), p(a1, z + 3.32, .04), p(a0, z + 3.32, .04))
            else:
                face(group, PINK, p(a0, z + 2.75, .1), p(a1, z + 2.75, .1), p(a1, z + 4.0, .1), p(a0, z + 4.0, .1))
                d = (a1 - a0) * .14
                face(group, GLASS, p(a0 + d, z + .95, .03), p(a1 - d, z + .95, .03), p(a1 - d, z + 2.7, .03), p(a0 + d, z + 2.7, .03))
    if glass:
        for j in range(16):
            a = 2 * math.pi * j / 16
            beam(group, STEEL, (x + r * math.cos(a), y + r * math.sin(a), 0), (x + r * math.cos(a), y + r * math.sin(a), z1), .1)


# ---- two office wings with stepped ends ------------------------------------------------------------------------------------------------------
TOP, STEP6 = STOREY * 7 + .5, STOREY * 6 + .5
for name, s0, s1, outer in (('East wing', IN, OUT, 1), ('West wing', -OUT, -IN, 3)):
    main, inner = walls(name, box4(s0, s1, -HALF - 8, HALF + 8)), 4 - outer
    w = main[outer]
    m = 8.0
    for a, b, bays in ((0, 8, 1), (8, 8 + HALF, 4), (8 + HALF, 8 + 2 * HALF, 4), (8 + 2 * HALF, w.L, 1)):
        front(w, 7, bays, 4, a, b, TOP)
    w = main[inner]                                       # towards the hall: only the ends stand free
    w.face(PINK, 8, w.L - 8, DEEP, TOP)
    for a, b in ((0, 8), (w.L - 8, w.L)):
        front(w, 7, 1, 4, a, b, TOP)
    for w in (main[0], main[2]):
        front(w, 7, 3, 1, top=TOP)
    flat(name, ROOF, box4(s0, s1, -HALF - 8, HALF + 8), TOP - .25)
    for sign in (-1, 1):                                  # lower end block, one storey less and a little narrower
        t0, t1 = sorted((sign * (HALF + 8), sign * END))
        a, b = (s0 + .5, s1 - .9) if outer == 1 else (s0 + .9, s1 - .5)
        for i, w in enumerate(walls(name, box4(a, b, t0, t1))):
            if i == (2 if sign < 0 else 0):
                continue
            front(w, 6, 3 if i in (0, 2) else 1, 1 if i in (0, 2) else 4, top=STEP6)
        flat(name, ROOF, box4(a, b, t0, t1), STEP6 - .25)
    a, b = (s0 + 3, s1 - 2.6) if outer == 1 else (s0 + 2.6, s1 - 3)    # set-back metal attic between the stair towers
    for w in walls(name, box4(a, b, -HALF + 3, HALF - 3)):
        w.face(METAL, 0, w.L, TOP - .3, TOP + 2.1)
        n = round(w.L / 2.4)
        for k in range(n):
            w.face(GLASS, w.L * (k + .1) / n, w.L * (k + .9) / n, TOP + .7, TOP + 1.7, .03)
        w.box(STEEL, 0, w.L, TOP + 2.0, TOP + 2.25, -.2, .25)
    flat(name, METAL, box4(a, b, -HALF + 3, HALF - 3), TOP + 2.12)
    for t in (-HALF + 4.5, 0, HALF - 4.5):                 # little glazed roof lanterns
        c = (a + b) / 2
        q, tip = [Q(x, y, TOP + 2.1) for x, y in ((c - 2, t - 2.4), (c + 2, t - 2.4), (c + 2, t + 2.4), (c - 2, t + 2.4))], Q(c, t, TOP + 4.0)
        for i in range(4):
            face(name, HALL[0], q[i], q[(i + 1) % 4], tip)
            beam(name, STEEL, q[i], tip, .1)
            beam(name, STEEL, q[i], q[(i + 1) % 4], .12)
    for t in (-HALF, 0, HALF):
        stair(name, (s1 if outer == 1 else s0) + (.35 if outer == 1 else -.35), t, TOP + 1.6)

# ---- glass hall ----------------------------------------------------------------------------------------------------------------------------------
G, EAVE, RIDGE, WIDE = 'Glass hall', TOP + .5, 33.0, 13.2
rows, bays = 7, 20
for sign in (-1, 1):
    at = lambda i, j: Q(sign * WIDE * (1 - i / rows), -HALF + 2 * HALF * j / bays, EAVE + (RIDGE - EAVE) * i / rows)
    for i in range(rows):
        for j in range(bays):
            q = (at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j))
            face(G, HALL[(i + j) % 2 if pick(i, j, sign) > .5 else 0], *(q if sign > 0 else q[::-1]))
    for j in range(bays + 1):
        beam(G, STEEL, at(0, j), at(rows, j), .2 if j % 4 == 0 else .09, .4 if j % 4 == 0 else .12)
    for i in range(rows + (sign > 0)):
        beam(G, STEEL, at(i, 0), at(i, bays), .3 if i in (0, rows) else .08)
    w = walls(G, box4(-WIDE, WIDE, -HALF, HALF))[1 if sign > 0 else 3]
    w.face(METAL, 0, w.L, TOP - .3, EAVE)
for sign, (a, b) in ((-1, (-IN, IN)), (1, (IN, -IN))):         # end walls: panes, floors of the bridges behind them and a glazed lift bay
    w = Wall(G, P(a, sign * HALF), P(b, sign * HALF))
    n = 14
    h = lambda u: EAVE + (RIDGE - EAVE) * (1 - abs(u - IN) / WIDE)
    for k in range(n):
        u0, u1 = w.L * k / n, w.L * (k + 1) / n
        for j in range(7):
            w.face(HALL[1] if pick(k, j, sign) > .35 else HALL[0], u0, u1, STOREY * j, STOREY * (j + 1))
            if j:
                w.box(PALE, u0, u1, STOREY * j - .16, STOREY * j + .16, 0, .02)
        face(G, HALL[0], w.p(u0, STOREY * 7), w.p(u1, STOREY * 7), w.p(u1, h(u1)), w.p(u0, h(u0)))
    for k in range(n + 1):
        u = w.L * k / n
        w.box(STEEL, u - .05, u + .05, DEEP, h(u), 0, .14)
    for j in range(1, 15):
        z = STOREY * j / 2
        w.box(STEEL, 0, w.L, z - .035, z + .035, .02, .11)
    for z in (26.0, 28.0, 30.0, 31.6):
        d = WIDE * (1 - (z - EAVE) / (RIDGE - EAVE))
        w.box(STEEL, max(0, IN - d), min(w.L, IN + d), z - .035, z + .035, .02, .11)
    w.face(PINK, 0, w.L, DEEP, .4, .16)
    for z0 in (EAVE,):                                        # verge over the wings
        for s in (-1, 1):
            q = [Q(s * IN, sign * HALF, TOP - .3), Q(s * WIDE, sign * HALF, TOP - .3), Q(s * WIDE, sign * HALF, EAVE), Q(s * IN, sign * HALF, h(0))]
            face(G, HALL[0], *(q if s * sign < 0 else q[::-1]))
    stair(G, 0, sign * (HALF + .4), TOP + .4, 2.6, 2.2, glass=True)

# ---- entrance and forecourt with two gatehouses on the west side ----------------------------------------------------------------------------------
F = 'Forecourt'
x, y = P(-OUT - .35, 0)
for j in range(16):
    a0, a1 = 2 * math.pi * j / 16, 2 * math.pi * (j + 1) / 16
    p = lambda a, z, o: (x + (2.55 + o) * math.cos(a), y + (2.55 + o) * math.sin(a), z)
    face(F, PORTAL, p(a0, .1, .35), p(a1, .1, .35), p(a1, 4.4, .35), p(a0, 4.4, .35))
    face(F, SHADE, p(a0, 4.4, .1), p(a0, 4.4, .35), p(a1, 4.4, .35), p(a1, 4.4, .1))
    d = (a1 - a0) * .12
    face(F, GLASS, p(a0 + d, .15, .39), p(a1 - d, .15, .39), p(a1 - d, 2.6, .39), p(a0 + d, 2.6, .39))
    face(F, BLIND, p(a0, 2.75, .4), p(a1, 2.75, .4), p(a1, 2.9, .4), p(a0, 2.9, .4))
yard = box4(-37.5, -OUT, -7.4, 7.6)
flat(F, PAVE, yard, .05)
for i in (0, 2, 3):
    walls(F, yard)[i].face(PINK, 0, walls(F, yard)[i].L, DEEP, .05)
for s0, s1, t0, t1 in ((-47.6, -36.9, 9.3, 21.9), (-47.6, -36.9, -16.6, -5.3)):
    poly = box4(s0 + .6, s1 - .6, t0, t1)
    for i, w in enumerate(walls(F, poly)):
        w.face(PINK, 0, w.L, DEEP, 6.5)
        for z in (0, 3.05, 6.05):
            w.box(PALE, -.05, w.L + .05, z - .05, z + .4, 0, .12)
        for u in (.25, w.L - .25):
            w.box(PALE, u - .25, u + .25, 0, 6.1, 0, .1)
        for z in (.95, 4.1):
            for u in (w.L * .25, w.L * .75):
                w.box(BLUE, u - .75, u + .75, z, z + 1.5, 0, .08)
                w.face(BLIND if pick(u, z, i, t0) > .6 else GLASS, u - .65, u + .65, z + .1, z + 1.4, .1)
        if i in (1, 3):                                       # rounded bay in the middle of the long sides
            c = V(w.p(w.L / 2, 0))
            r = 1.75
            turning(F, PINK, c.x, c.y, [(r, DEEP), (r, 6.5)], 14, smooth=False)
            turning(F, PALE, c.x, c.y, [(r + .1, 6.05), (r + .1, 6.5), (0, 6.5)], 14, smooth=False)
            turning(F, PALE, c.x, c.y, [(r + .06, 3.0), (r + .06, 3.4)], 14, smooth=False)
            for z in (.7, 3.75):
                for k in range(-1, 2):
                    a = math.atan2(w.n.y, w.n.x) + .75 * k
                    q = V((c.x, c.y)) + V((math.cos(a), math.sin(a))) * (r + .05)
                    d = V((-math.sin(a), math.cos(a))) * .36
                    face(F, GLASS if k else BLIND, (*(q - d), z), (*(q + d), z), (*(q + d), z + 2.0), (*(q - d), z + 2.0))
    flat(F, METAL, poly, 6.45)
    c = [(poly[i][0] + poly[(i + 2) % 4][0]) / 2 for i in (0,)][0], (poly[0][1] + poly[2][1]) / 2
    q = [(c[0] + dx, c[1] + dy, 6.5) for dx, dy in ((-1.6, -1.6), (1.6, -1.6), (1.6, 1.6), (-1.6, 1.6))]
    for i in range(4):
        face(F, HALL[0], q[i], q[(i + 1) % 4], (*c, 7.9))
        beam(F, STEEL, q[i], (*c, 7.9), .08)

XS = list(range(-80, 81, 20))
Z0 = 431.2
ROWS = [[z - Z0 for z in r] for r in (
    (429.5, 429.5, 429.5, 429.5, 429.5, 429.4, 429.2, 429.0, 428.6), (430.5, 430.5, 430.5, 430.5, 430.4, 430.3, 430.0, 429.7, 429.3),
    (431.1, 431.1, 431.1, 431.1, 431.0, 430.8, 430.5, 430.2, 429.7), (431.5, 431.5, 431.5, 431.4, 431.3, 431.1, 430.8, 430.4, 430.0),
    (431.6, 431.8, 431.7, 431.6, 431.4, 431.1, 430.8, 430.5, 430.0), (431.7, 431.9, 431.8, 431.6, 431.4, 431.1, 430.8, 430.4, 430.1),
    (431.7, 431.9, 431.8, 431.5, 431.2, 430.9, 430.6, 430.3, 430.0), (431.4, 431.6, 431.5, 431.2, 430.9, 430.6, 430.3, 430.1, 429.8),
    (431.0, 431.1, 431.0, 430.7, 430.4, 430.1, 429.9, 429.7, 429.5))]
settle(XS, XS, ROWS)
finish('zueblin-haus', '48.72778, 9.13255; x east, y north, z = 0 at 431.2 m above sea level',
       'Outline © OpenStreetMap contributors (ODbL); façades after photographs, ridge height after Structurae',
       (('1 South-west corner', (-66, -96, 4), (4, -8, 13), 26), ('2 Main entrance', (-78, 6, 5), (-17, 1, 11), 26),
        ('3 South end', (10, -120, 6), (8, -30, 14), 28), ('4 From above', (95, -110, 78), (6, -2, 10), 34),
        ('5 Entrance tower', (-46, 2, 2.2), (-17, 1.6, 11), 24), ('6 East side', (88, 52, 8), (24, 2, 12), 28)),
       ground=(.26, .26, .22), sun=(48, -40), relief=(XS, XS, ROWS))

"""Build the Wagenhallen, the former railway workshops at Innerer Nordbahnhof, from OpenStreetMap outlines; façades and rooflights follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, gabled, letters, low_arch, mat, settle, start, walls

start('Wagenhallen')
RED = mat('Weathered red brick', (.285, .125, .075), .94)
PALE = mat('Pale brick', (.40, .275, .165), .94)
GREY = mat('Grey painted brick', (.44, .41, .37), .94)
MIXED = mat('Recycled brick', (.34, .195, .14), .94)
DARK = mat('Dark brick trim', (.19, .075, .045), .94)
BASE = mat('Stone footing', (.33, .25, .20), .95)
ROOF = mat('Standing seam roof', (.20, .215, .225), .55, .45)
SEAM = mat('Roof seams', (.29, .305, .315), .55, .45)
LIGHT = mat('Rooflight glass', (.62, .69, .72), .25, .1)
FRAME = mat('Dark steel frames', (.045, .048, .05), .55, .4)
GLASS = mat('Dark glazing', (.055, .08, .09), .12, .3)
WOOD = mat('Larch doors', (.36, .135, .05), .8)
GREEN = mat('Green roof', (.17, .20, .08), .97)
YARD = mat('Gravel yard', (.47, .42, .33), .96)
ROAD = mat('Asphalt apron', (.17, .17, .17), .95)
GRASS = mat('Grass bank', (.10, .16, .05), .97)
PALEST = mat('Pale paving strips', (.62, .59, .53), .94)
ORANGE = mat('Orange lettering', (.72, .16, .03), .6)
RUST = mat('Weathering steel', (.20, .065, .03), .8, .2)

# OSM ways 80178010 and 465874278, © OpenStreetMap contributors (ODbL), metres around 48.799756, 9.185723; u runs along the halls to the north-east, v towards the railway
P = lambda u, v: (.6435 * u - .7654 * v, .7654 * u + .6435 * v)
DEEP, EAVE = -9, 5.7


def side(g, a, b):
    return Wall(g, P(*a), P(*b))


def gate(w, u, half=2.0, spring=3.5, rise=1.1, leaf=2.9, base=0, m=DARK, door=FRAME):
    "wide opening under a segmental arch: metal or timber leaves below, glass above"
    low_arch(w, m, u, half + .35, base, spring + .25, rise + .12, .04)
    low_arch(w, GLASS, u, half, base, spring, rise, .07)
    if leaf:
        w.face(door, u - half, u + half, base, base + leaf, .10)
    for k in range(5):
        x = u - half + 2 * half * k / 4
        w.face(FRAME, x - .045, x + .045, base, spring + (rise * .6 if 0 < k < 4 else 0), .12)
    for z in (base + leaf, spring + .1) if leaf else (base + 1.2, base + 2.3, spring + .05):
        w.face(FRAME, u - half, u + half, z - .05, z + .05, .125)


def lintels(w, z, u0=0, u1=None, m=DARK):
    "row of small brick brackets under the eaves"
    u1 = w.L if u1 is None else u1
    n = round((u1 - u0) / .75)
    for k in range(n):
        u = u0 + (k + .5) * (u1 - u0) / n
        w.box(m, u - .16, u + .16, z - .32, z, 0, .16)
    w.box(m, u0, u1, z, z + .22, 0, .24)


def hall(g, u0, u1, v0, v1, wall, ridge=None):
    "hall with a shallow roof; short glass gables ride across it like tents"
    ridge = ridge or EAVE + (v1 - v0) * .235
    ws = gabled(g, wall, ROOF, [P(u0, v1), P(u0, v0), P(u1, v0), P(u1, v1)], EAVE, ridge, 0, 0)
    for w in ws:
        w.face(BASE, 0, w.L, DEEP, 0)
        w.box(BASE, 0, w.L, 0, .55, 0, .08)
    mid, half = (v0 + v1) / 2, (v1 - v0) / 2
    n = round((u1 - u0 - 5) / 6.4)
    for k in range(n):
        u = u0 + 4.6 + (u1 - u0 - 9.2) * k / (n - 1)
        for s in (-1, 1):
            q = lambda t, du, up: (*P(u + du, mid + s * half * (1 - t)), EAVE + (ridge - EAVE) * t + up)
            a, b, c, d = q(.16, -1.35, .05), q(.16, 1.35, .05), q(1, 1.35, .05), q(1, -1.35, .05)
            r0, r1 = q(.24, 0, 1.15), q(1, 0, 1.15)
            for f in ((a, b, r0), (b, c, r1, r0), (d, a, r0, r1)):
                face(g, LIGHT, *(f if s < 0 else f[::-1]))
            for t in (.38, .58, .78):                                            # glazing bars, proud of the glass
                for e in (-1, 1):
                    p = [q(t - .006, e * 1.37, .08), q(t + .006, e * 1.37, .08), q(t + .006, 0, 1.2), q(t - .006, 0, 1.2)]
                    face(g, SEAM, *(p if (e > 0) == (s < 0) else p[::-1]))
    for k in range(int((u1 - u0) / 2.13)):                                        # seams between the rooflights
        u = u0 + 1.4 + k * 2.13
        if min(abs(u - (u0 + 4.6 + (u1 - u0 - 9.2) * j / (n - 1))) for j in range(n)) < 1.45:
            continue
        for s in (-1, 1):
            p = [(*P(u + e, mid + s * half * (1 - t)), EAVE + (ridge - EAVE) * t + .05) for e, t in ((-.05, 0), (.05, 0), (.05, 1), (-.05, 1))]
            face(g, SEAM, *(p if s < 0 else p[::-1]))
    return ws, ridge


def gable(w, ridge, trim=DARK, doors=(), windows=True, upper=None, leaf=0):
    "brick gable: coping, block on the ridge, stepped corbels, arched openings"
    m = w.L / 2
    if upper:
        w.face(upper, .02, w.L - .02, 3.9, EAVE, .02)
        face(w.g, upper, w.p(.02, EAVE, .02), w.p(w.L - .02, EAVE, .02), w.p(m, ridge - .02, .02))
    for a in (0, w.L):
        beam(w.g, trim, w.p(a, EAVE + .15, -.1), w.p(m, ridge + .15, -.1), .5, .3)
        for k in range(9):                                                        # corbels climb with the roof
            t = .12 + k * .078
            u = a + (m - a) * t
            z = EAVE + (ridge - EAVE) * t - .75
            w.box(trim, u - .33, u + .33, z, z + .24, 0, .15)
    w.box(trim, m - .6, m + .6, ridge - .4, ridge + .6, -.3, .2)
    w.box(trim, 0, w.L, EAVE - .15, EAVE + .1, 0, .14)
    for u in (m - w.L * .19, m + w.L * .19):
        w.box(upper or trim, u - .3, u + .3, .5, EAVE + (ridge - EAVE) * .55, 0, .1)
    for u in doors:
        gate(w, u, 1.15, 3.1, .55, leaf, m=trim)
    if windows:
        for u in (m - .85, m + .85):
            low_arch(w, trim, u, .72, EAVE + .35, EAVE + 1.95, .33, .05)
            low_arch(w, GLASS, u, .55, EAVE + .5, EAVE + 1.85, .28, .08)
            w.face(FRAME, u - .04, u + .04, EAVE + .5, EAVE + 2.05, .1)
            w.face(FRAME, u - .55, u + .55, EAVE + 1.2, EAVE + 1.28, .1)


# ---- four halls side by side --------------------------------------------------------------------------------------------------------------------------------
A, B, C, D = 'North hall', 'Second hall', 'Third hall', 'South hall'
(sw, court, ne, rail), top = hall(A, -71.4, 77.3, 0, 20.05, RED)
gable(sw, top, RED, (sw.L * .2, sw.L * .45, sw.L * .58, sw.L * .82), upper=GREY)
gable(ne, top, DARK, (ne.L * .22, ne.L * .5, ne.L * .78), leaf=2.4)
for k in range(4):                                                             # gates to the court
    u = 3.1 + k * 5.15
    gate(court, u)
    court.box(BASE, u - 2.85, u - 2.3, 0, 1.0, 0, .22)
lintels(court, EAVE - .45, 0, 21.7)
for k in range(4):
    gate(court, court.L - 3.1 - k * 5.0, 1.6, 3.2, .8)
lintels(court, EAVE - .45, court.L - 21.4, court.L)
(sw, _, ne, _), top = hall(B, -49.7, 55.9, -18.2, -.03, PALE)
gable(sw, top, RED, (sw.L * .2, sw.L * .5, sw.L * .8))
gable(ne, top, DARK, (ne.L * .22, ne.L * .5, ne.L * .78))
letters(B, ORANGE, 'Halle', 1.25, lambda x, y: sw.p(sw.L * .17 + x, 4.75 + y, .12))
for g, v0, v1 in ((C, -35.9, -18.23), (D, -53.6, -35.93)):
    (_, south, ne, _), top = hall(g, -30.6, 55.9, v0, v1, RED if g == C else PALE)
    gable(ne, top, DARK, (ne.L * .22, ne.L * .5, ne.L * .78))
bays = 17                                                                      # studio doors between brick piers
for k in range(bays):
    u = (k + .5) * south.L / bays
    south.face(WOOD, u - 1.85, u + 1.85, 0, 3.0, .10)
    south.face(GLASS, u - 1.85, u + 1.85, 3.0, 4.9, .06)
    for x in (-1.85, -.62, .62, 1.85):
        south.face(FRAME, u + x - .05, u + x + .05, 3.0, 4.9, .09)
    for z in (3.0, 3.95, 4.9):
        south.face(FRAME, u - 1.85, u + 1.85, z - .06, z + .06, .095)
    south.face(FRAME, u - .03, u + .03, .05, 3.0, .115)
for k in range(bays + 1):
    u = min(max(k * south.L / bays, .5), south.L - .5)
    south.box(PALE, u - .5, u + .5, 0, 5.1, 0, .35)
south.box(PALE, 0, south.L, 5.1, EAVE + .15, 0, .45)

# ---- lean-to along the railway ------------------------------------------------------------------------------------------------------------------------------
R = 'Lean-to'
outer = side(R, (55.4, 28.15), (-71.4, 28.15))
outer.face(BASE, 0, outer.L, DEEP, 0)
outer.face(RED, 0, outer.L, 0, 3.9)
face(R, ROOF, outer.p(-.2, 3.85, .35), outer.p(outer.L + .2, 3.85, .35), outer.p(outer.L + .2, EAVE + .2, -8.1), outer.p(-.2, EAVE + .2, -8.1))
outer.box(DARK, 0, outer.L, 3.45, 3.85, 0, .3)
for a, b, low in (((55.4, 20.05), (55.4, 28.15), 1), ((-71.4, 28.15), (-71.4, 20.05), 0)):
    w = side(R, a, b)
    w.face(BASE, 0, w.L, DEEP, 0)
    face(R, RED, w.p(0, 0), w.p(w.L, 0), w.p(w.L, 3.85 if low else EAVE + .15), w.p(0, EAVE + .15 if low else 3.85))
    gate(w, w.L / 2, 1.2, 2.2, .4, 0)
for k in range(27):
    u = (k + .5) * outer.L / 27
    low_arch(outer, DARK, u, .78, .75, 2.55, .32, .05)
    low_arch(outer, GLASS, u, .6, .95, 2.5, .28, .08)
    outer.face(FRAME, u - .035, u + .035, .95, 2.75, .1)
    outer.face(FRAME, u - .6, u + .6, 1.9, 1.97, .1)
    if k % 3 == 0:
        outer.box(FRAME, u + 2.2, u + 2.34, 0, 3.6, .02, .16)                     # downpipe
    if k % 3 == 1:                                                              # skylights in the lean-to roof
        q = lambda x, t, up: outer.p(u + x, 3.85 + (EAVE - 3.65) * t + up, .35 - 8.45 * t)
        for z0, m, e in ((.10, FRAME, .85), (.14, LIGHT, .7)):
            face(R, m, q(-e, .42, z0), q(e, .42, z0), q(e, .66, z0), q(-e, .66, z0))

# ---- glazed front building towards the court ----------------------------------------------------------------------------------------------------------------
F = 'Court building'
ring = [P(-37.2, -53.6), P(-30.6, -53.6), P(-30.6, -18.23), P(-37.2, -18.23)]
flat(F, ROOF, ring, 7.5)
for i, w in enumerate(walls(F, ring)):
    w.face(BASE, 0, w.L, DEEP, 0)
    w.face(PALE, 0, w.L, 0, 7.5 if i == 1 else 4.0)
    w.box(FRAME, 0, w.L, 7.2, 7.75, -.2, .12)
    if i == 1:
        continue
    w.face(GLASS, 0, w.L, 4.0, 7.2, .02)
    n = round(w.L / 1.75)
    for k in range(n + 1):
        w.box(FRAME, k * w.L / n - .05, k * w.L / n + .05, 4.0, 7.2, 0, .14)
    for z in (4.0, 5.6):
        w.box(FRAME, 0, w.L, z - .08, z + .08, 0, .16)
    if i == 3:
        for k in range(9):
            u = 2.1 + k * (w.L - 4.2) / 8
            w.box(FRAME, u - .6, u + .6, 0, 2.35, 0, .06)

# ---- artists' studios of 2019: two storeys of recycled brick ------------------------------------------------------------------------------------------------
S = 'New studios'
ring = [P(62.2, -54.3), P(76.6, -54.3), P(76.6, -18.2), P(62.2, -18.2)]
flat(S, GREEN, ring, 7.3)
for i, w in enumerate(walls(S, ring)):
    w.face(BASE, 0, w.L, DEEP, 0)
    w.face(MIXED, 0, w.L, 0, 7.6)
    w.face(FRAME, w.L, 0, 7.2, 7.75, -.3)
    w.box(FRAME, 0, w.L, 7.5, 7.75, -.3, .1)
    n = 9 if i % 2 else 3
    for k in range(n):
        u = (k + .5) * w.L / n + (.9 if n == 3 else 0)
        for z0, z1 in ((.15, 3.0), (3.9, 6.9)):
            half = 1.0 if n == 9 else .8
            w.face(FRAME, u - half - .1, u + half + .1, z0, z1, .03)
            w.face(GLASS, u - half, u + half, z0 + .1, z1 - .1, .06)
            w.face(FRAME, u - .05, u + .05, z0, z1, .08)

# ---- level yard and the court with its steel strips -----------------------------------------------------------------------------------------------------------
Y = 'Yard'
for m, z, o in ((YARD, .02, [(-71.4, -40), (-37.2, -40), (-37.2, -18.2), (-49.7, -18.2), (-49.7, 0), (-71.4, 0)]),
                (ROAD, .02, [(-37.2, -61), (84, -61), (84, -.2), (55.9, -.2), (55.9, -53.6), (-37.2, -53.6)])):
    ring = [P(*p) for p in o]
    flat(Y, m, ring, z)
for k in range(3):
    c = [P(u, v) for u, v in ((-68, -3.2 - k * 2.6), (-50.5, -3.2 - k * 2.6), (-50.5, -2.2 - k * 2.6), (-68, -2.2 - k * 2.6))]
    flat(Y, PALEST, c, .05)
edge = [(-71.4, 0), (-71.4, -40), (-37.2, -40), (-37.2, -61), (84, -61), (84, -.2), (77.3, -.2)]  # a grass bank levels the yard out to the natural ground
foot = [(-78, 0), (-78, -47), (-44, -47), (-44, -69), (92, -69), (92, 6), (77.3, 6)]
for a, b, c, d in zip(edge, edge[1:], foot, foot[1:]):
    n = max(1, round(math.dist(a, b) / 12))
    at = lambda p, q, t: P(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    for k in range(n):
        s, t = k / n, (k + 1) / n
        p = (*at(c, d, s), DEEP), (*at(c, d, t), DEEP), (*at(a, b, t), .02), (*at(a, b, s), .02)
        face(Y, GRASS, *p[:3])
        face(Y, GRASS, p[0], p[2], p[3])
planter = [P(-62, -17), P(-55, -17), P(-55, -13), P(-62, -13)]
for w in walls(Y, planter):
    w.box(RUST, 0, w.L, .02, .6, -.12, 0)
flat(Y, YARD, planter, .5)

XS = list(range(-100, 101, 20))
ROWS = [[3.8, 2.3, 1.6, 0.3, -0.7, -1.2, -2, -2.4, -3, -3.4, -3.5], [3.8, 2.1, 1.3, -0.1, -1.1, -1.5, -2.3, -2.7, -3.3, -3.6, -3.6],
        [4.3, 2.5, 1.5, 0, -1.1, -1.6, -2.4, -2.8, -3.4, -3.8, -3.9], [4.8, 2.9, 1.9, 0.3, -0.9, -1.4, -2.3, -2.7, -3.4, -3.9, -4],
        [6, 4.1, 3, 1.1, -0.2, -0.7, -1.8, -2.3, -3.2, -4, -4.2], [7.1, 5.2, 4, 2.1, 0.6, 0, -1.2, -1.8, -3, -4, -4.4], [7.6, 5.7, 4.5, 2.5, 1, 0.4, -0.9, -1.6, -2.8, -3.9, -4.4],
        [8.3, 6.6, 5.6, 3.7, 2.1, 1.3, -0.2, -1, -2.4, -3.7, -4.2], [8.6, 7.1, 6.1, 4.3, 2.6, 1.8, 0.2, -0.7, -2.2, -3.6, -4.1],
        [9.2, 7.9, 7.1, 5.5, 3.7, 2.8, 1, 0, -1.8, -3.3, -3.8], [9.9, 8.6, 7.8, 6.2, 4.4, 3.5, 1.6, 0.6, -1.3, -2.8, -3.4]]  # sampled from the ground in the app
ZERO = .6                                                                      # the halls stand on one level cut into the slope
ROWS = [[z - ZERO for z in r] for r in ROWS]
settle(XS, XS, ROWS)
finish('wagenhallen', (48.799756, 9.185723), 'OSM ways 80178010 and 465874278 © OpenStreetMap contributors, ODbL', [
    ('1 Court', (*P(-78, -30), 5), (*P(-48, -4), 5), 24), ('2 Gates', (*P(-66, -16), 2), (*P(-55, 1), 4), 24), ('3 Studio doors', (*P(-20, -72), 4), (*P(20, -50), 4), 26),
    ('4 From above', (*P(-95, -110), 95), (*P(5, -14), 0), 32), ('5 New studios', (*P(96, -72), 5), (*P(66, -40), 4), 26), ('6 Railway side', (*P(-60, 75), 22), (*P(0, 20), 3), 26)],
    ground=(.17, .19, .10), relief=(XS, XS, ROWS))

"""Build the Berger Kirche from its OpenStreetMap outline; heights follow the elevations of 1862 by its architect Gaab, the roof later photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, grid, lancet, masonry, mat, outward, pointed, settle, start, turning, walls

start('Berger Kirche')

STONE = [mat('Cream sandstone', (.66, .57, .40), .92), mat('Honey sandstone', (.60, .505, .34), .92),
         mat('Pale sandstone', (.72, .64, .48), .92), mat('Grey sandstone', (.55, .485, .37), .92)]
TRIM = mat('Carved sandstone', (.70, .62, .47), .9)
SPIRE = mat('Weathered spire stone', (.40, .35, .275), .93)
TILE = mat('Red tiles', (.36, .135, .085), .9)
ROW = mat('Tile rows', (.27, .10, .065), .92)
GLASS = mat('Church windows', (.05, .065, .085), .25, .3)
EDGE = mat('Dark metal', (.07, .07, .07), .8)
DOOR = mat('Grey doors', (.13, .13, .135), .8)
DIAL = mat('Clock face', (.75, .71, .60), .6)
GOLD = mat('Gilt clock hands', (.62, .47, .17), .4, .5)
DARK = mat('Dark openings', (.035, .033, .03), .95)
STEP = mat('Stone steps', (.42, .39, .34), .95)
DEEP = -4

# OSM way 105249887, © OpenStreetMap contributors (ODbL), metres around 48.79662, 9.21069; u runs along the nave, v to its left
C, S = math.cos(math.radians(9.9)), math.sin(math.radians(9.9))


def P(u, v, *z):
    v += .25
    return (u * C - v * S, u * S + v * C, *z)


def plan(*pts):
    return [P(*p) for p in pts]


def shell(group, poly, z1, seed, skip=(), course=.5):
    out = walls(group, poly)
    for i, w in enumerate(out):
        if i not in skip:
            masonry(w, STONE, 0, w.L, 0, z1, course=course, seed=seed + i, shares=(.5, .72, .92))
            w.face(STONE[3], 0, w.L, DEEP, 0)
    return out


def pinnacle(group, u, v, z0, z1, r, m=TRIM):
    "square shaft with a steep pyramid and a knob"
    q = plan((u - r, v - r), (u + r, v - r), (u + r, v + r), (u - r, v + r))
    neck = z0 + (z1 - z0) * .5
    for w in walls(group, q):
        w.face(m, 0, w.L, z0, neck)
        face(group, m, w.p(-r * .25, neck, r * .25), w.p(w.L + r * .25, neck, r * .25), P(u, v, z1))
    turning(group, m, *P(u, v), [(0, z1 - .3), (r * .55, z1 - .12), (0, z1 + .1)], 6)


def buttress(group, u, v, du, dv, steps, half=.42):
    "stepped buttress on the wall point u, v leaning outwards along du, dv; steps are (depth, foot, top)"
    n = V((du, dv)).normalized()
    t = V((-n.y, n.x)) * half
    p = V((u, v)) - n * .15
    for depth, z0, z1 in steps:
        o = p + n * (depth + .15)
        ring = plan(tuple(p - t), tuple(o - t), tuple(o + t), tuple(p + t))
        if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1])) < 0:
            ring = ring[::-1]
        for i, w in enumerate(walls(group, ring)):
            masonry(w, STONE, 0, w.L, max(z0, 0), z1, course=.5, seed=int(u * 7 + i), shares=(.5, .72, .92))
            if z0 < 0:
                w.face(STONE[3], 0, w.L, z0, 0)
        i0, i1 = p + n * .1, z1 + depth * .9
        inner = P(*(p + n * .1), z1 - .5)
        outward(group, TRIM, inner, *(P(*q, z) for q, z in ((o - t, z1), (o + t, z1), (i0 + t, i1), (i0 - t, i1))))
        for s in (-1, 1):
            outward(group, STONE[0], inner, P(*(o + t * s), z1), P(*(i0 + t * s), z1), P(*(i0 + t * s), i1))


def rose(w, u, z, r, spokes=8):
    ring = lambda q, o, n=20: [w.p(u + q * math.cos(2 * math.pi * k / n), z + q * math.sin(2 * math.pi * k / n), o) for k in range(n)]
    face(w.g, TRIM, *ring(r + .3, .05))
    face(w.g, GLASS, *ring(r, .08))
    for k in range(spokes):
        a = 2 * math.pi * k / spokes
        beam(w.g, TRIM, w.p(u + .3 * math.cos(a), z + .3 * math.sin(a), .12), w.p(u + r * math.cos(a), z + r * math.sin(a), .12), .08)
        a += math.pi / spokes
        c = [w.p(u + .72 * r * math.cos(a) + .22 * r * math.cos(b), z + .72 * r * math.sin(a) + .22 * r * math.sin(b), .13)
             for b in (math.pi * j / 3 for j in range(6))]
        for p, q in zip(c, c[1:] + c[:1]):
            beam(w.g, TRIM, p, q, .06)
    for p, q in zip(ring(.3, .12, 8), ring(.3, .12, 8)[1:] + ring(.3, .12, 8)[:1]):
        beam(w.g, TRIM, p, q, .08)


def portal(w, u, half, spring, peak):
    "doorway in stepped mouldings below a steep gablet with crockets"
    for k in range(3):
        lancet(w, (TRIM, STONE[3], TRIM)[k], u, half + .5 - .17 * k, 0, spring, .1 + .02 * k)
    lancet(w, DOOR, u, half, 0, spring, .17)
    w.box(TRIM, u - half, u + half, spring - .1, spring + .08, .17, .25)
    w.box(EDGE, u - .03, u + .03, 0, spring - .1, .17, .2)
    lancet(w, GLASS, u, half * .82, spring + .15, spring + .2, .18)
    for s in (-1, 1):
        foot = w.p(u + s * (half + .75), spring + .5, .25)
        beam(w.g, TRIM, foot, w.p(u, peak, .25), .2, .3)
        for k in range(1, 5):
            q = V(foot).lerp(V(w.p(u, peak, .25)), k / 5)
            turning(w.g, TRIM, q.x, q.y, [(0, q.z), (.16, q.z + .16), (0, q.z + .34)], 5)
        w.box(TRIM, u + s * (half + .75) - .16, u + s * (half + .75) + .16, 0, spring + .9, 0, .36)
        x, y, _ = w.p(u + s * (half + .75), 0, .18)
        turning(w.g, TRIM, x, y, [(.22, spring + .9), (0, spring + 2.1)], 4, False)
    q = w.p(u, peak, .25)
    turning(w.g, TRIM, q[0], q[1], [(0, peak), (.26, peak + .3), (.08, peak + .5), (.2, peak + .7), (0, peak + .9)], 6)


# ---- nave --------------------------------------------------------------------------------------------------------------------------------
N, EAVE, RIDGE = 'Nave', 10.5, 18.0
U0, U1, H = -10.8, 16.7, 7.05
nave = shell(N, plan((U0, -H), (U1, -H), (U1, H), (U0, H)), EAVE, 1)
slope = lambda u: EAVE + (RIDGE - EAVE) * (1 - abs(u - H) / H)
for w in (nave[1], nave[3]):
    masonry(w, STONE, 0, w.L, EAVE, RIDGE, slope, .5, 9, (.5, .72, .92))
    for s in (-1, 1):
        beam(N, TRIM, w.p(H + s * (H + .25), EAVE - .1, -.1), w.p(H, RIDGE + .25, -.1), .5, .3)
for w in nave:
    w.box(TRIM, -.1, w.L + .1, 2.9, 3.1, 0, .12)
    w.box(STONE[3], -.08, w.L + .08, 0, .5, 0, .1)
BAY = (U1 - U0) / 5
for w in (nave[0], nave[2]):
    w.box(TRIM, 0, w.L, EAVE - .35, EAVE, 0, .22)
    for k in range(round(w.L / .7)):                                 # small arches below the eaves
        w.box(TRIM, .15 + .7 * k, .5 + .7 * k, EAVE - .7, EAVE - .35, 0, .12)
    for k in range(5):
        u = BAY * (k + .5)
        if k == 2:
            portal(w, u, .95, 2.2, 6.2)
            rose(w, u, 7.9, 1.0)
        else:
            pointed(w, GLASS, TRIM, EDGE, u, .72, 3.6, 7.3)
for k in range(1, 5):
    for s in (-1, 1):
        buttress(N, U0 + BAY * k, s * H, 0, s, ((1.0, DEEP, 6.4), (.6, 6.4, 8.9)))
for u, du in ((U0, -1), (U1, 1)):
    for s in (-1, 1):
        buttress(N, u, s * H, du, s, ((1.1, DEEP, 6.4), (.7, 6.4, 9.2)))
        pinnacle(N, u - du * .3, s * (H - .2), EAVE - .2, 14.2, .32)
w = nave[3]                                                          # west front beside the tower
for u in (2.25, 2 * H - 2.25):
    pointed(w, GLASS, TRIM, EDGE, u, .75, 3.6, 7.3)
    for k in range(-2, 3):
        a = u + .55 * k
        if slope(a) - EAVE > 1.2:
            w.box(TRIM, a - .06, a + .06, EAVE + .2, slope(a) - .5, 0, .1)
OV = .45
low = EAVE - OV * (RIDGE - EAVE) / H + .15
for s in (-1, 1):
    a, b = P(U0 + .2, s * (H + OV), low), P(U1 - .2, s * (H + OV), low)
    r0, r1 = P(U0 + .2, 0, RIDGE + .15), P(U1 - .2, 0, RIDGE + .15)
    face(N, TILE, *((a, b, r1, r0) if s < 0 else (b, a, r0, r1)))
    for k in range(1, 15):
        beam(N, ROW, V(a).lerp(V(r0), k / 15), V(b).lerp(V(r1), k / 15), .05)
    beam(N, EDGE, a, b, .16, .18)
    for x in (-6.2, -1.2, 6.5, 12):                                  # little triangular dormers
        t = .42
        y, z = s * (H + OV) * (1 - t), low + (RIDGE + .15 - low) * t
        top = P(x, y, z + .75)
        back = P(x, y - s * .72, z + .75)
        face(N, DARK, *((P(x - .7, y, z), P(x + .7, y, z), top) if s < 0 else (P(x + .7, y, z), P(x - .7, y, z), top)))
        for e in (-1, 1):
            q = (P(x + e * .85, y + s * .1, z - .05), P(x, y + s * .1, z + .85), back)
            face(N, TILE, *(q if e * s > 0 else q[::-1]))
beam(N, ROW, P(U0, 0, RIDGE + .2), P(U1, 0, RIDGE + .2), .25)
pinnacle(N, U1 - .1, 0, RIDGE, RIDGE + 2.6, .22)

# ---- choir ----------------------------------------------------------------------------------------------------------------------------------
K = 'Choir'
apse = [(U1 - .1, -4.5), (U1 + .3, -4.5), (19.3, -1.8), (19.3, 1.8), (U1 + .3, 4.5), (U1 - .1, 4.5)]
sides = shell(K, plan(*apse), EAVE, 20, skip=(5,))
for w in sides[1:4]:
    w.box(TRIM, 0, w.L, 2.9, 3.1, 0, .12)
    w.box(TRIM, 0, w.L, EAVE - .35, EAVE, 0, .2)
    pointed(w, GLASS, TRIM, EDGE, w.L / 2, .7, 3.6, 7.3)
for u, v, du, dv in ((U1 + .3, -4.5, .4, -1), (19.3, -1.8, 1, -.45), (19.3, 1.8, 1, .45), (U1 + .3, 4.5, .4, 1)):
    buttress(K, u, v, du, dv, ((.75, DEEP, 6.4), (.45, 6.4, 8.9)), .36)
tip = P(U1 - .1, 0, 15.2)
rim = [(U1 - .1, -4.9), (U1 + .45, -4.9), (19.75, -2.0), (19.75, 2.0), (U1 + .45, 4.9), (U1 - .1, 4.9)]
for a, b in zip(rim, rim[1:]):
    a, b = P(*a, EAVE - .15), P(*b, EAVE - .15)
    face(K, TILE, a, b, tip)
    beam(K, EDGE, a, b, .16, .18)
    for k in range(1, 10):
        beam(K, ROW, V(a).lerp(V(tip), k / 10), V(b).lerp(V(tip), k / 10), .05)
w = nave[1]
rose(w, H, 16.3, .45, 6)

# ---- tower ------------------------------------------------------------------------------------------------------------------------------------
T, CU, R, SQ = 'Tower', -13.35, 2.55, 20.0
tower = shell(T, plan((CU - R, -R), (CU + R, -R), (CU + R, R), (CU - R, R)), SQ, 30)
for i, w in enumerate(tower):
    w.box(STONE[3], -.08, w.L + .08, 0, .5, 0, .1)
    for z in (6.0, 10.4, 16.2, SQ - .35):
        w.box(TRIM, -.12, w.L + .12, z, z + .3, 0, .16)
    if i != 1:
        portal(w, R, 1.05, 2.5, 6.6)
        for k in range(7):                                             # frieze below the bell storey
            w.box(TRIM, .35 + .65 * k, .6 + .65 * k, SQ - 1.0, SQ - .35, 0, .1)
    if i in (0, 2):
        rose(w, R, 13.0, .95)
    elif i == 3:
        pointed(w, GLASS, TRIM, EDGE, R, .95, 8.0, 13.2)
    c = [w.p(R + 1.0 * math.cos(math.pi * k / 10), 18.0 + 1.0 * math.sin(math.pi * k / 10), .1) for k in range(20)]
    face(T, DIAL, *c)
    for p, q in zip(c, c[1:] + c[:1]):
        beam(T, TRIM, p, q, .12)
    for k in range(12):
        a = math.pi * k / 6
        beam(T, EDGE, *(w.p(R + s * math.cos(a), 18.0 + s * math.sin(a), .12) for s in (.72, .9)), .06, .03)
    for a, s in ((.55, .8), (2.3, .55)):
        beam(T, GOLD, w.p(R, 18.0, .14), w.p(R + s * math.cos(a), 18.0 + s * math.sin(a), .14), .08, .03)
for du in (-1, 1):
    for dv in (-1, 1):
        if du < 0:
            buttress(T, CU + du * R, dv * R, du, dv, ((1.0, DEEP, 7.5), (.65, 7.5, 13.2)))
        pinnacle(T, CU + du * (R - .3), dv * (R - .3), SQ, 24.6, .36, SPIRE)
B, BELL, FOOT, TIP = 'Bell storey', SQ, 27.4, 38.6
RO = 2.4
corner = lambda k, r, z: P(CU + r * math.cos(math.pi * (k + .5) / 4), r * math.sin(math.pi * (k + .5) / 4), z)
for k in range(8):
    w = Wall(B, corner(k - 1, RO, 0)[:2], corner(k, RO, 0)[:2])
    masonry(w, [STONE[3], STONE[1], SPIRE, SPIRE], 0, w.L, BELL, FOOT, course=.5, seed=50 + k)
    h = w.L / 2
    lancet(w, TRIM, h, .66, BELL + 1.0, BELL + 4.6, .05)
    lancet(w, DARK, h, .52, BELL + 1.1, BELL + 4.6, .08)
    w.box(TRIM, h - .05, h + .05, BELL + 1.1, BELL + 5.2, .08, .15)
    for j in range(7):                                                # sound louvres
        w.box(SPIRE, h - .52, h + .52, BELL + 1.4 + .5 * j, BELL + 1.5 + .5 * j, .08, .14)
    face(B, SPIRE, w.p(0, FOOT - 1.2, .12), w.p(w.L, FOOT - 1.2, .12), w.p(h, FOOT + 1.7, .02))
    for s in (0, w.L):
        beam(B, SPIRE, w.p(s, FOOT - 1.2, .14), w.p(h, FOOT + 1.8, .06), .16)
    q = corner(k, RO + .05, 0)
    turning(B, SPIRE, q[0], q[1], [(.24, BELL), (.24, FOOT - .6), (.32, FOOT - .5), (0, FOOT + 1.6)], 6, False)
flat(B, STONE[3], plan((CU - R, -R), (CU + R, -R), (CU + R, R), (CU - R, R)), SQ)
rad = lambda z: 2.2 * (TIP - z) / (TIP - FOOT) + .12
F = 'Openwork spire'
for k in range(8):
    beam(F, SPIRE, corner(k, rad(FOOT), FOOT), corner(k, rad(TIP), TIP), .26)
    for j in range(1, 14):                                            # crockets on the ribs
        z = FOOT + (TIP - FOOT) * j / 14
        x, y, _ = corner(k, rad(z) + .14, z)
        turning(F, SPIRE, x, y, [(0, z - .12), (.17, z + .06), (0, z + .26)], 4, False)
levels = [FOOT + (TIP - FOOT) * (1 - (1 - j / 9) ** 1.12) for j in range(10)]
for a, b in zip(levels, levels[1:]):
    for k in range(8):
        beam(F, SPIRE, corner(k - 1, rad(a), a), corner(k, rad(a), a), .17)
        if rad(a) > .7:                                               # tracery between the ribs
            m = [V(corner(k - 1, rad(z), z)).lerp(V(corner(k, rad(z), z)), .5) for z in (a, b)]
            l, r = (V(corner(k - 1, rad((a + b) / 2), (a + b) / 2)), V(corner(k, rad((a + b) / 2), (a + b) / 2)))
            for p, q in ((m[0], l), (l, m[1]), (m[1], r), (r, m[0])):
                beam(F, SPIRE, p, q, .1)
x, y, _ = P(CU, 0, 0)
turning(F, SPIRE, x, y, [(.12, TIP - .3), (.5, TIP + .1), (.16, TIP + .4), (.42, TIP + .8), (.1, TIP + 1.1), (.08, TIP + 1.6)], 8, False)
beam(F, SPIRE, (x, y, TIP + 1.4), (x, y, TIP + 2.9), .14)
beam(F, SPIRE, P(CU, -.5, TIP + 2.3), P(CU, .5, TIP + 2.3), .14)
w = tower[3]
for k in range(3):
    w.box(STEP, R - 2.2, R + 2.2, -1.2, .02 - .16 * k, .35 * k, .35 * (k + 1))

XS = list(range(-60, 61, 20))
Z0 = 234.5
ROWS = [[z - Z0 for z in r] for r in (
    (238.0, 237.7, 237.1, 236.3, 234.8, 232.3, 229.2), (237.3, 237.3, 236.8, 235.9, 234.4, 232.1, 229.1), (236.3, 236.5, 236.0, 235.2, 233.8, 231.7,
    229.0), (234.8, 235.0, 234.7, 234.0, 232.8, 231.0, 228.8), (232.6, 232.8, 232.6, 232.2, 231.4, 230.1, 228.4), (230.1, 230.2, 230.2, 230.1, 229.7,
    229.0, 228.0), (227.8, 227.7, 227.9, 228.1, 228.2, 227.9, 227.5))]
settle(XS, XS, ROWS)


def ground(x, y):
    i, j = (x + 60) / 20, (y + 60) / 20
    a, b, u, v = int(i), int(j), i % 1, j % 1
    return (ROWS[b][a] * (1 - u) + ROWS[b][a + 1] * u) * (1 - v) + (ROWS[b + 1][a] * (1 - u) + ROWS[b + 1][a + 1] * u) * v


# The map's land cover has a hole around the church that shows the base ground 11 m below, so the church brings its hilltop.
LAWN = mat('Churchyard lawn', (.10, .21, .075), .97)
rim = [(math.cos(math.pi * k / 16), math.sin(math.pi * k / 16)) for k in range(33)]
top = [[P(1 + 24 * t * c, 17 * t * s) for c, s in rim] for t in (.02, .3, .55, .8, 1)]
rows = [[(x, y, ground(x, y) - .3) for x, y in r] for r in top]
rows.append([P(1 + 27.5 * c, 20.5 * s, -12.5) for c, s in rim])
grid('Churchyard', LAWN, rows, flip=True)
finish('berger-kirche', '48.79662, 9.21069; x east, y north, z = 0 at 234.5 m above sea level',
       'Outline © OpenStreetMap contributors (ODbL); heights after the elevations by Ludwig Friedrich Gaab, 1862, façades after photographs',
       (('1 South side', (10, -56, 6), (-1, 0, 16), 26), ('2 Tower', (-56, -26, 3), (-6, -1, 18), 25),
        ('3 Choir', (56, 26, 0), (4, 0, 15), 26), ('4 Spire', (-46, -30, 34), (-13, -2, 30), 48),
        ('5 From above', (30, -46, 42), (-1, 0, 11), 32), ('6 Portal', (-2, -26, 4), (2, -4, 5.5), 28)),
       ground=(.17, .22, .10), sun=(50, -28), relief=(XS, XS, ROWS))

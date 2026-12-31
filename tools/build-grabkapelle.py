"""Build the Grabkapelle auf dem Württemberg from its OpenStreetMap outline; heights and façades follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, grid, mat, outward, pick, settle, start, turned, turning, walls

start('Grabkapelle auf dem Württemberg')

STONE = mat('Golden sandstone', (.47, .36, .215), .9)
DARK = mat('Darker sandstone', (.31, .225, .13), .93)
TRIM = mat('Dressed sandstone', (.53, .42, .265), .86)
COPPER = mat('Green copper', (.24, .45, .39), .65, .1)
SEAM = mat('Copper seams', (.16, .31, .27), .7, .1)
BRONZE = mat('Green bronze', (.07, .17, .135), .55, .3)
GLASS = mat('Barred windows', (.05, .08, .095), .3, .2)
GOLD = mat('Gilded cross', (.80, .54, .11), .25, .85)
GRAVEL = mat('Pale gravel', (.40, .36, .29), .98)
LAWN = mat('Hill lawn', (.10, .19, .045), .98)
HEDGE = mat('Clipped hedge', (.045, .095, .025), .98)
SHADE = mat('Niches and soffits', (.24, .175, .105), .95)

# OSM way 77096076, © OpenStreetMap contributors (ODbL), metres around 48.7820408, 9.2687406. The rotunda has a
# radius of 9 m; four porticoes 8.6 m wide reach 12 m from the middle, turned 19.7° from east.
TURN = math.radians(19.7)
R, HALF, REACH = 9.0, 4.28, 12.0
FLOOR, CAP, EAVE = 1.05, 8.35, 9.75
RISE = .16
TERRACE = FLOOR - 12 * RISE


def ax(k):
    a = TURN + k * math.pi / 2
    return V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))


def at(k, r, t, z):
    "point r metres out along portico k and t metres to its left"
    d, n = ax(k)
    return (*(d * r + n * t), z)


def ring(r, z, a0=0.0, a1=2 * math.pi, n=96):
    return [(r * math.cos(a0 + (a1 - a0) * i / n), r * math.sin(a0 + (a1 - a0) * i / n), z) for i in range(n + 1)]


def lathe(g, m, profile, n=96, smooth=False):
    "outer skin from bottom to top"
    grid(g, m, [ring(r, z, n=n) for r, z in profile], smooth)


# ---- rotunda -----------------------------------------------------------------------------------------------------
B = 'Rotunda'
lathe(B, DARK, [(R + .5, -2), (R + .5, .55)])
lathe(B, TRIM, [(R + .5, .55), (R + .28, .75), (R + .28, FLOOR), (R, FLOOR + .1)])
lathe(B, STONE, [(R, FLOOR), (R, 8.45)])
lathe(B, TRIM, [(R, 8.45), (R + .1, 8.5), (R + .1, 8.85), (R + .04, 8.9), (R + .04, 9.3), (R + .5, 9.5), (R + .55, 9.75), (R - .35, 9.95)])
lathe(B, STONE, [(R - .5, 9.9), (R - .5, 12.0)])
lathe(B, TRIM, [(R - .5, 12.0), (R - .15, 12.2), (R - .15, 12.4), (R - .6, 12.5)])
lathe(B, DARK, [(R - .6, 12.5), (6.2, 13.25)])
for j in range(12):           # courses of blocks in slightly different stone
    z = FLOOR + .1 + j * .61
    for i in range(44):
        q = pick(i, j, 7)
        if q < .3:
            a = 2 * math.pi * (i + (j % 2) / 2) / 44
            p = ring(R + .012, z + .02, a, a + 2 * math.pi / 44 * .94, 3), ring(R + .012, z + .58, a, a + 2 * math.pi / 44 * .94, 3)
            grid(B, DARK if q < .16 else TRIM, p, False)
for j in range(3):
    for i in range(40):
        if pick(i, j, 11) < .3:
            a = 2 * math.pi * (i + (j % 2) / 2) / 40
            grid(B, DARK, [ring(R - .488, 10 + j * .66, a, a + .147, 3), ring(R - .488, 10.6 + j * .66, a, a + .147, 3)], False)

# ---- dome with its gilded cross -------------------------------------------------------------------------------------
D = 'Dome'
lathe(D, COPPER, [(6.35, 13.1), (6.35, 13.45), (5.95, 13.5)])
RS = 6.9                      # shallow dome, struck from below its rim
zc = 13.5 - math.sqrt(RS ** 2 - 5.95 ** 2)
top = math.asin(5.95 / RS)
prof = [(RS * math.sin(t), zc + RS * math.cos(t)) for t in [top - (top - .1) * k / 12 for k in range(13)]]
lathe(D, COPPER, prof, 64, True)
for k in range(32):
    a = 2 * math.pi * k / 32
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        beam(D, SEAM, (r0 * math.cos(a), r0 * math.sin(a), z0 + .02), (r1 * math.cos(a), r1 * math.sin(a), z1 + .02), .07, .06)
for t in (top * .78, top * .45):
    lathe(D, SEAM, [(RS * 1.004 * math.sin(q), zc + RS * 1.004 * math.cos(q)) for q in (t + .006, t - .006)], 64)
peak = prof[-1][1]
turning(D, SEAM, 0, 0, [(.8, peak - .05), (.72, peak + .2), (.3, peak + .35), (.22, peak + .75)], 20)
turning(D, GOLD, 0, 0, [(0, peak + .6)] + [(.5 * math.sin(t), peak + 1.15 - .5 * math.cos(t)) for t in [math.pi * k / 9 for k in range(1, 9)]] + [(0, peak + 1.65)], 20)
d, n = ax(2)
beam(D, GOLD, (0, 0, peak + 1.6), (0, 0, peak + 4.0), .2, .2)
beam(D, GOLD, (*(n * -.75), peak + 3.15), (*(n * .75), peak + 3.15), .2, .2)

# ---- four Ionic porticoes -------------------------------------------------------------------------------------------
G = 'Porticoes'


def column(x, y, d, n):
    z0, z1 = FLOOR, CAP
    turning(G, TRIM, x, y, [(.56, z0), (.56, z0 + .14), (.5, z0 + .16), (.55, z0 + .25), (.5, z0 + .34), (.44, z0 + .38)], 20)
    turning(G, STONE, x, y, [(.44 - .065 * t ** 1.6, z0 + .38 + (z1 - z0 - .95) * t) for t in [k / 8 for k in range(9)]], 20)
    for k in range(1, 5):      # joints of the drums
        t = k / 5
        turning(G, DARK, x, y, [(.445 - .065 * t ** 1.6, z0 + .38 + (z1 - z0 - .95) * t - .015), (.445 - .065 * t ** 1.6, z0 + .38 + (z1 - z0 - .95) * t + .015)], 20)
    turning(G, TRIM, x, y, [(.375, z1 - .57), (.47, z1 - .42), (.47, z1 - .3)], 20)
    c = V((x, y))
    for s in (-1, 1):          # volutes, front to back
        m = c + n * s * .43
        for a, b in ((-.42, .42),):
            p, q = m + d * a, m + d * b
            rows = [[(*(e + n * .2 * math.cos(t)), z1 - .34 + .2 * math.sin(t)) for t in [2 * math.pi * k / 12 for k in range(13)]] for e in (p, q)]
            grid(G, TRIM, rows, True)
            for e, way in ((p, -1), (q, 1)):
                face(G, TRIM, *[(*(e + n * .2 * math.cos(2 * math.pi * k / 12)), z1 - .34 + .2 * math.sin(2 * math.pi * k / 12)) for k in range(12)][::way])
    box(c - d * .46 - n * .5, c + d * .46 + n * .5, d, n, z1 - .18, z1)


def box(a, b, d, n, z0, z1, m=None):
    "block between two opposite corners, along d and n"
    e = b - a
    p = [a, a + d * e.dot(d), b, a + n * e.dot(n)]
    p = turned([tuple(q) for q in p])
    for w in walls(G, p):
        w.face(m or TRIM, 0, w.L, z0, z1)
    face(G, m or TRIM, *[(*q, z1) for q in p])
    face(G, m or TRIM, *[(*q, z0) for q in p[::-1]])


for k in range(4):
    d, n = ax(k)
    # platform with steps between the end blocks
    box(d * 7.2 - n * (HALF + .15), d * (REACH + .25) + n * (HALF + .15), d, n, -2, .72, DARK)
    box(d * 7.2 - n * HALF, d * (REACH + .15) + n * HALF, d, n, .7, FLOOR)
    for j in range(11):
        box(d * (REACH + .1) - n * 4.1, d * (REACH + .45 + .34 * j) + n * 4.1, d, n, -2, FLOOR - RISE * (j + 1), TRIM)
    for s in (-1, 1):
        box(d * (REACH + .1) + n * s * 4.1, d * 16.4 + n * s * 4.75, d, n, -2, FLOOR - .08, STONE)
        box(d * (REACH + .1) + n * s * 4.05, d * 16.48 + n * s * 4.8, d, n, FLOOR - .08, FLOOR + .06, TRIM)
    for t in (-3.72, -1.24, 1.24, 3.72):
        column(*(d * 11.35 + n * t), d, n)
    for s in (-1, 1):
        column(*(d * 9.45 + n * s * 3.72), d, n)
        box(d * 7.6 + n * s * 3.3, d * 8.62 + n * s * 4.14, d, n, FLOOR, CAP)       # wall pilasters
    # architrave, frieze and cornice
    for z0, z1, o in ((CAP, CAP + .42, 0), (CAP + .42, CAP + .5, .08), (CAP + .5, 9.3, .02)):
        for s in (-1, 1):
            box(d * 7.6 + n * s * (3.3 if s > 0 else 3.3), d * (11.8 + o) + n * s * (4.14 + o), d, n, z0, z1, STONE if z0 == CAP + .5 else TRIM)
        box(d * 10.93 - n * (4.14 + o), d * (11.8 + o) + n * (4.14 + o), d, n, z0, z1, STONE if z0 == CAP + .5 else TRIM)
    face(G, SHADE, *[at(k, r, t, CAP + .3) for r, t in ((7.8, -3.4), (7.8, 3.4), (11, 3.4), (11, -3.4))])   # ceiling
    box(d * 7.6 - n * 4.62, d * 12.28 + n * 4.62, d, n, 9.3, EAVE)
    # pediment with wreath and garlands
    ridge = EAVE + 2.05
    face(G, STONE, at(k, 11.75, -4.1, EAVE), at(k, 11.75, 4.1, EAVE), at(k, 11.75, 0, ridge - .3))
    for s in (-1, 1):
        beam(G, TRIM, at(k, 12.0, s * 4.6, EAVE + .1), at(k, 12.0, 0, ridge), .62, .3)
        outward(G, COPPER, at(k, 9, 0, 8), at(k, 5.5, s * 4.7, EAVE + .12), at(k, 12.2, s * 4.7, EAVE + .12), at(k, 12.2, 0, ridge + .2), at(k, 5.5, 0, ridge + .2))
        for j in range(8):
            q = 6.2 + j * .8
            beam(G, SEAM, at(k, q, s * 4.7, EAVE + .15), at(k, q, 0, ridge + .23), .07, .05)
        for j in range(5):
            beam(G, TRIM, at(k, 11.82, s * (.75 + j * .42), EAVE + .62 - .1 * math.sin(j * 1.6)), at(k, 11.82, s * (1.17 + j * .42), EAVE + .62 - .1 * math.sin((j + 1) * 1.6) - .04 * j), .24, .16)
    for j in range(12):
        a, b = math.pi * j / 6, math.pi * (j + 1) / 6
        beam(G, TRIM, at(k, 11.84, .45 * math.cos(a), EAVE + .82 + .45 * math.sin(a)), at(k, 11.84, .45 * math.cos(b), EAVE + .82 + .45 * math.sin(b)), .17, .14)
    # dentils under the cornice
    for j in range(23):
        t = -4.18 + 8.36 * j / 22
        beam(G, TRIM, at(k, 12.02, t, 9.13), at(k, 12.02, t, 9.3), .2, .22)
    # doorway behind the columns, between two niches
    w = Wall(G, at(k, 8.98, -3.2, 0)[:2], at(k, 8.98, 3.2, 0)[:2])
    box(d * 8.0 - n * 3.35, d * 8.98 + n * 3.35, d, n, FLOOR, CAP + .3, STONE)
    u = w.L / 2
    w.box(TRIM, u - 1.12, u + 1.12, FLOOR, 5.15, 0, .12)
    w.box(TRIM, u - 1.35, u + 1.35, 5.15, 5.5, 0, .3)
    w.face(BRONZE, u - .82, u + .82, FLOOR, 4.85, .14)
    for s in (-1, 1):
        for z in (FLOOR + .3, FLOOR + 1.55, FLOOR + 2.8):
            w.box(COPPER, u + s * .41 - .27, u + s * .41 + .27, z, z + .9, .14, .18)
        c = u + s * 2.35
        pts = [w.p(c - .42, 2.2, .04), w.p(c + .42, 2.2, .04)] + [w.p(c + .42 * math.cos(math.pi * i / 10), 4.3 + .42 * math.sin(math.pi * i / 10), .04) for i in range(11)]
        face(G, SHADE, *pts)
    w.box(TRIM, u - 1.7, u + 1.7, 6.3, 6.42, 0, .06)
    # barred window in the round wall between two porticoes
    e = V((math.cos(TURN + (k + .5) * math.pi / 2), math.sin(TURN + (k + .5) * math.pi / 2)))
    t = V((-e.y, e.x))
    w = Wall(B, e * (R + .02) - t * 1.1, e * (R + .02) + t * 1.1)
    w.box(TRIM, .15, 2.05, 1.95, 5.0, -.4, .06)
    w.face(GLASS, .4, 1.8, 2.2, 4.75, .08)
    for i in range(1, 4):
        w.box(BRONZE, .4 + .35 * i - .03, .4 + .35 * i + .03, 2.2, 4.75, .08, .13)
    for i in range(1, 6):
        w.box(BRONZE, .4, 1.8, 2.2 + .425 * i - .025, 2.2 + .425 * i + .025, .08, .13)

xs = [-60, -40, -20, 0, 20, 40, 60]
RELIEF = (xs, xs, [[z - 394.9 for z in r] for r in (
    (376.9, 384.3, 387.6, 391.3, 392.5, 392.5, 386.8), (379.4, 386.5, 389.6, 393.3, 394.6, 394.8, 389.0),
    (380.3, 387.1, 390.1, 393.9, 395.2, 395.5, 389.9), (381.4, 387.6, 390.4, 394.2, 395.7, 396.4, 391.2),
    (381.0, 386.5, 389.1, 392.9, 394.5, 395.6, 391.0), (379.6, 384.8, 387.3, 391.1, 392.8, 394.0, 389.9),
    (373.8, 378.4, 380.6, 384.3, 386.0, 387.7, 385.1))])


def ground(x, y):
    i, j = min(max((x + 60) / 20, 0), 5.999), min(max((y + 60) / 20, 0), 5.999)
    a, b, u, v = int(i), int(j), i % 1, j % 1
    q = RELIEF[2]
    return (q[b][a] * (1 - u) + q[b][a + 1] * u) * (1 - v) + (q[b + 1][a] * (1 - u) + q[b + 1][a + 1] * u) * v


# ---- level hilltop with its ring of hedge, and the lawn falling away outside ----------------------------------------
G = H = 'Hilltop'
AXIS = TURN + math.pi              # the great stairs leave towards the west-south-west
polar = lambda r, a, z: (r * math.cos(a), r * math.sin(a), z)
turn = [2 * math.pi * k / 72 for k in range(73)]
grid(H, GRAVEL, [[polar(r, a, TERRACE) for a in turn] for r in (19.9, 8.5)], False)


def rim(r):
    "angles around the hill at radius r, leaving out the 19.8 m wide stairs"
    gap = math.asin(9.9 / r)
    return [AXIS + gap + (2 * math.pi - 2 * gap) * k / 60 for k in range(61)]


inner, outer, crown = 20.6, 21.9, TERRACE + 1.25
grid(H, LAWN, [[polar(r, a, TERRACE + .01) for a in rim(r)] for r in (inner, 19.8)], False)
grid(H, HEDGE, [[polar(r, a, z) for a in rim(r)] for r, z in ((outer, TERRACE - .1), (outer, crown), (inner, crown), (inner, TERRACE - .1))], False)
for a, way in ((0, 1), (-1, -1)):
    face(H, HEDGE, *[polar(r, rim(r)[a], z) for r, z in ((inner, TERRACE), (outer, TERRACE), (outer, crown), (inner, crown))][::way])
rows = []
for t in (1, .75, .5, .25, 0):
    r = outer - .1 + 13 * t
    ease = t * t * (3 - 2 * t)
    rows.append([polar(r, a, TERRACE * (1 - ease) + (ground(r * math.cos(a), r * math.sin(a)) - .1) * ease) for a in rim(r)])
grid(H, LAWN, rows, True)

# ---- three stairways side by side in two flights, with the green fire bowls -------------------------------------------
G = 'Stairs'
d, n = ax(2)
box(d * 16.6 - n * 9.9, d * 21.5 + n * 9.9, d, n, TERRACE - 2, TERRACE + .01, STONE)
z = TERRACE
for r0, r1 in ((21.5, 27.4), (27.4, 32.2)):
    for j in range(10):
        box(d * (r0 + .34 * j) - n * 9.3, d * (r0 + .34 * (j + 1)) + n * 9.3, d, n, z - 4, z - RISE * (j + 1), TRIM)
    box(d * (r0 + 3.4) - n * 9.9, d * r1 + n * 9.9, d, n, z - 4, z - 10 * RISE, STONE)
    for t in (-9.3, -3.75, 3.75, 9.3):
        wide = .62
        box(d * r0 + n * (t - wide), d * (r0 + 3.5) + n * (t + wide), d, n, z - 4, z - .75, STONE)
        box(d * (r0 - .1) + n * (t - .72), d * (r0 + 1.35) + n * (t + .72), d, n, z - 4, z + .95, STONE)
        box(d * (r0 - .18) + n * (t - .8), d * (r0 + 1.43) + n * (t + .8), d, n, z + .95, z + 1.12, TRIM)
        if abs(t) > 5:
            continue
        c, q = d * (r0 + .62) + n * t, z + 1.12
        turning(H, BRONZE, *c, [(.58, q), (.58, q + .1), (.5, q + .14), (0, q + .15)], 14)
        for i in range(3):
            a = TURN + 2 * math.pi * i / 3
            beam(H, BRONZE, (c.x + .42 * math.cos(a), c.y + .42 * math.sin(a), q + .1), (c.x + .5 * math.cos(a), c.y + .5 * math.sin(a), q + 1.75), .11)
        turning(H, BRONZE, *c, [(.1, q + .1), (.1, q + 1.5), (.4, q + 1.68), (.68, q + 1.9), (.74, q + 2.05), (.62, q + 2.05), (0, q + 1.85)], 16)
    z -= 10 * RISE

settle(*RELIEF)

def below(x, y):
    r = math.hypot(x, y)
    return min(ground(x, y), TERRACE - .3) if r < 22 else ground(x, y) - (.5 if r < 29 else 0)


fine = list(range(-60, 61, 4))
PREVIEW = (fine, fine, [[below(x, y) for x in fine] for y in fine])
finish('grabkapelle', '48.7820408, 9.2687406; x east, y north, z = 0 at 394.9 m above sea level',
       'Outline © OpenStreetMap contributors (ODbL); heights, columns and stairs after photographs',
       (('1 From the stairs', (-52, -2, -1), (0, 0, 4.5), 32), ('2 From the slope', (10, -48, 2), (0, 0, 6), 34),
        ('3 Portico', (-24, 6, 3.5), (-8, -2, 5.5), 28), ('5 Steps', (-19, 3, 6), (-15, -7, -.8), 30), ('4 From above', (-52, -34, 36), (-4, 0, 1), 32)),
       ground=(.13, .22, .06), sun=(52, -60),
       # the coarse height grid misses the level hilltop, so the preview ground stays below the model
       relief=PREVIEW)

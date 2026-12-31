"""Build the StadtPalais, the former Wilhelmspalais, from its OpenStreetMap outline; façades and heights follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, arcade, beam, face, finish, flat, letters, mat, settle, start, turned, turning, walls

start('StadtPalais Stuttgart')

WHITE = mat('White render', (.80, .795, .765), .9)
STONE = mat('Yellow-grey sandstone', (.585, .51, .375), .92)
PALE = mat('Pale sandstone', (.66, .59, .455), .92)
SHADE = mat('Shaded sandstone', (.43, .37, .27), .93)
GLASS = mat('Windows', (.07, .10, .125), .2, .3)
FRAME = mat('Dark window frames', (.05, .05, .05), .6)
SLATE = mat('Dark slate', (.105, .11, .125), .75)
SEAM = mat('Slate ridges', (.16, .17, .185), .7)
COPPER = mat('Green copper gutter', (.22, .37, .32), .7)
GRAVEL = mat('Gravel roof', (.36, .34, .29), .95)
DARK = mat('Dark hall', (.045, .04, .035), .9)
IRON = mat('Sign letters', (.05, .045, .04), .6)
STEP = mat('Stone steps', (.50, .46, .38), .95)
BUSH = mat('Clipped box', (.05, .11, .035), .95)

# OSM way 9837954, © OpenStreetMap contributors (ODbL), metres around 48.77608, 9.1841.
# s runs along the front from left to right as seen from Charlottenplatz, t into the building.
M, D, E = V((-12.85, 3.75)), V((-.419, -.908)), V((.908, -.419))
DEEP, HALL, TOP = -4, 6.1, 13.9
BACK, REAR = 18.3, 35.35


def P(s, t, *z):
    q = M + D * s + E * t
    return (q.x, q.y, *z)


def plan(*pts):
    return [P(*p) for p in pts]


def window(w, u, z0, z1, half, o=0, hood=True):
    w.box(STONE, u - half - .24, u + half + .24, z0 - .16, z1 + .22, o, o + .09)
    w.face(GLASS, u - half, u + half, z0, z1, o + .11)
    w.box(FRAME, u - .035, u + .035, z0, z1, o + .11, o + .15)
    if z1 - z0 > 1.6:
        w.box(FRAME, u - half, u + half, z0 + (z1 - z0) * .68, z0 + (z1 - z0) * .68 + .06, o + .11, o + .15)
        w.box(PALE, u - half - .3, u + half + .3, z0 - .3, z0 - .14, o, o + .2)
    if hood:
        w.box(PALE, u - half - .42, u + half + .42, z1 + .42, z1 + .6, o, o + .34)
        w.box(STONE, u - half - .24, u + half + .24, z1 + .2, z1 + .42, o, o + .14)


def bands(w, u0, u1, o=0):
    "plinth, storey bands and the main cornice with its dentils"
    w.box(STONE, u0, u1, DEEP, .15, o - .05, o + .14)
    w.box(PALE, u0, u1, .15, .32, o - .05, o + .2)
    w.box(STONE, u0, u1, 5.35, HALL + .3, o - .05, o + .1)
    w.box(PALE, u0, u1, 5.9, 6.15, o - .05, o + .3)
    w.box(PALE, u0, u1, 7.0, 7.16, o - .05, o + .13)
    w.box(STONE, u0, u1, 12.75, TOP, o - .05, o + .1)
    w.box(PALE, u0, u1, 13.55, TOP, o - .05, o + .62)
    for k in range(int((u1 - u0) / .62)):
        w.box(PALE, u0 + .15 + .62 * k, u0 + .42 + .62 * k, 13.28, 13.55, o + .1, o + .42)


def corner_strips(w):
    for u0, u1 in ((0, .75), (w.L - .75, w.L)):
        w.box(STONE, u0, u1, .3, 5.4, 0, .07)
        w.box(STONE, u0, u1, 7.1, 12.8, 0, .07)


def axis(w, u, o=0, ground=True):
    if ground:
        window(w, u, 1.35, 4.05, .66, o)
    window(w, u, 7.75, 10.1, .62, o)
    window(w, u, 11.25, 12.2, .55, o, hood=False)


def column(group, x, y, z0, z1, r, volutes=None):
    "tapered column; volutes gives the façade direction for an Ionic capital"
    turning(group, PALE, x, y, [(r * 1.4, z0), (r * 1.4, z0 + .14), (r * 1.12, z0 + .26), (r, z0 + .34), (r * .97, z0 + (z1 - z0) * .4), (r * .84, z1 - .42),
                                (r * 1.05, z1 - .34), (r * 1.25, z1 - .2)], 14)
    for a in ([volutes, volutes] if volutes else []):
        for s in (-1, 1):
            c = V((x, y)) + a * s * r * 1.15
            n = V((-a.y, a.x)) * r * 1.2
            beam(group, PALE, (*(c - n), z1 - .3), (*(c + n), z1 - .3), .22)
        break
    a = volutes or D
    b = V((-a.y, a.x))
    q = [V((x, y)) + a * i * r * 1.4 + b * j * r * 1.4 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    q = turned([tuple(p) for p in q])
    for w in walls(group, q):
        w.face(PALE, 0, w.L, z1 - .2, z1)


def balustrade(w, u0, u1, z, o):
    w.box(PALE, u0, u1, z, z + .18, o - .3, o)
    w.box(PALE, u0, u1, z + .85, z + 1.05, o - .32, o + .03)
    n = max(2, round((u1 - u0) / 3.2))
    for k in range(n + 1):
        u = u0 + (u1 - u0 - .4) * k / n
        w.box(PALE, u, u + .4, z + .18, z + .85, o - .34, o + .02)
        if k < n:
            step = (u1 - u0 - .4) / n
            m = int((step - .5) / .3)
            for j in range(m):
                x, y, _ = w.p(u + .55 + (step - .7) * (j + .5) / m, 0, o - .15)
                turning(w.g, PALE, x, y, [(.06, z + .18), (.11, z + .42), (.05, z + .68), (.09, z + .85)], 5)


# ---- front block -----------------------------------------------------------------------------------------------------------------------------
F, HS, RS = 'Front block', 26.4, 8.9
front = walls(F, plan((-HS, 0), (HS, 0), (HS, BACK), (-HS, BACK)))
WINGS = [RS + (HS - RS) * (k + .55) / 4.1 for k in range(4)]
for i, w in enumerate(front):
    if i == 2:                                                        # the rear block hides the middle of this wall
        parts = ((0, HS - 16), (HS + 16, 2 * HS))
    elif i == 0:
        parts = ((0, HS - RS), (HS + RS, 2 * HS))
    else:
        parts = ((0, w.L),)
    for u0, u1 in parts:
        w.face(WHITE, u0, u1, DEEP, TOP)
        bands(w, u0 - (.1 if u0 == 0 else 0), u1 + (.1 if u1 == w.L else 0))
    corner_strips(w)
for s in WINGS:
    for u in (HS - s, HS + s):
        axis(front[0], u)
        front[0].box(FRAME, u - .5, u + .5, -1.35, -.55, .1, .17)      # basement windows
for w in (front[1], front[3]):
    for k in range(5):
        axis(w, 1.9 + (w.L - 3.8) * k / 4)
for u in (2.4, 6.6, 2 * HS - 6.6, 2 * HS - 2.4):
    axis(front[2], u)

# ---- raised middle of the front: loggia between Ionic columns ------------------------------------------------------------------------------------------
G, OUT = 'Middle front', 1.0
mid = Wall(G, P(-RS, -OUT), P(RS, -OUT))
for a, b in ((P(-RS, 0), P(-RS, -OUT)), (P(RS, -OUT), P(RS, 0))):
    w = Wall(G, a, b)
    w.face(STONE, 0, w.L, DEEP, TOP + 1.9)
    w.box(PALE, 0, w.L, 13.55, TOP, 0, .5)
LOG = 5.35                                                             # half width of the loggia
for u0, u1 in ((0, RS - LOG), (RS + LOG, 2 * RS)):
    mid.face(WHITE, u0, u1, HALL, 12.75)
    axis(mid, (u0 + u1) / 2, ground=False)
    for u in (u0, u1 - .62):
        mid.box(PALE, u, u + .62, 7.1, 12.75, 0, .2)
        mid.box(PALE, u - .08, u + .7, 12.35, 12.75, 0, .3)
mid.face(WHITE, RS - LOG, RS + LOG, HALL, 12.75, -1.9)
mid.shelf(SHADE, RS - LOG, RS + LOG, 12.75, -1.9, 0)
mid.shelf(STEP, RS - LOG, RS + LOG, HALL + .35, -1.9, 0, True)
mid.face(STONE, RS - LOG, RS + LOG, HALL, HALL + .35)
for u, s in ((RS - LOG, 1), (RS + LOG, -1)):
    q = (mid.p(u, HALL, 0), mid.p(u, HALL, -1.9), mid.p(u, 12.75, -1.9), mid.p(u, 12.75, 0))
    face(G, STONE, *q[::s])
for k in (-1, 0, 1):
    axis(mid, RS + k * 2 * LOG / 3, -1.9, ground=False)
for k in (-1.5, -.5, .5, 1.5):
    x, y, _ = mid.p(RS + k * 2 * (LOG - .45) / 3, 0, -.38)
    column(G, x, y, HALL + .35, 12.75, .33, D)
mid.face(STONE, 0, 2 * RS, 12.75, TOP)
mid.box(PALE, -.5, 2 * RS + .5, 13.55, TOP, -.1, .62)
for k in range(28):
    mid.box(PALE, .15 + .63 * k, .42 + .63 * k, 13.28, 13.55, 0, .42)
mid.box(STONE, 0, 2 * RS, TOP, TOP + 1.75, -1.4, 0)
mid.box(PALE, -.15, 2 * RS + .15, TOP + 1.75, TOP + 1.95, -1.55, .18)
letters(G, IRON, 'STADT · PALAIS', 1.25, lambda x, y: mid.p(RS + x, TOP + .9 + y, .05), 1.75)

# ---- portico ---------------------------------------------------------------------------------------------------------------------------------------------
Q, PO = 'Portico', 5.2
port = walls(Q, plan((-RS, -PO), (RS, -PO), (RS, -OUT), (-RS, -OUT)))
w = port[0]
OPEN = 4.7
for u0, u1 in ((0, RS - OPEN), (RS + OPEN, 2 * RS)):
    w.face(STONE, u0, u1, DEEP, HALL)
    c = (u0 + u1) / 2
    w.box(PALE, c - .62, c + .62, 1.0, 3.75, 0, .1)
    w.face(DARK, c - .45, c + .45, 1.15, 3.6, .12)
    w.box(PALE, c - .62, c + .62, 4.25, 5.1, 0, .07)
    for u in (u0, u1 - .55):
        w.box(PALE, u, u + .55, .1, 5.2, 0, .16)
w.face(STONE, RS - OPEN, RS + OPEN, 5.2, HALL)
w.face(STONE, RS - OPEN, RS + OPEN, DEEP, .05)
w.shelf(STEP, RS - OPEN, RS + OPEN, .05, -(PO - OUT), 0, True)
w.shelf(SHADE, RS - OPEN, RS + OPEN, 5.2, -(PO - OUT), 0)
for row, o in ((4, -.55), (4, -2.6)):
    for k in range(row):
        x, y, _ = w.p(RS + (k - 1.5) * 2.75, 0, o)
        column(Q, x, y, .05, 5.2, .42)
for side in (port[1], port[3]):
    side.face(STONE, 0, side.L, DEEP, .05)
    arcade(side, STONE, [side.L / 2], 1.15, .05, 3.3, HALL, 0, 0, side.L, 12, .5)
    side.box(PALE, 0, side.L, 3.2, 3.4, 0, .1)
    side.face(DARK, side.L / 2 - 1.2, side.L / 2 + 1.2, .05, 4.6, -1.3)
for u0, u1 in ((RS - OPEN - .02, RS - OPEN), (RS + OPEN, RS + OPEN + .02)):  # cheeks of the open hall
    s = 1 if u0 < RS else -1
    u = u1 if s > 0 else u0
    q = (w.p(u, .05, 0), w.p(u, .05, -(PO - OUT)), w.p(u, 5.2, -(PO - OUT)), w.p(u, 5.2, 0))
    face(Q, SHADE, *q[::s])
mid.face(SHADE, 0, 2 * RS, .05, HALL, .02)
for k in (-1, 0, 1):
    mid.face(DARK, RS + 2.75 * k - .85, RS + 2.75 * k + .85, .05, 3.9, .05)
    mid.box(PALE, RS + 2.75 * k - 1.0, RS + 2.75 * k + 1.0, 3.9, 4.15, 0, .14)
for i in (0, 1, 3):
    p = port[i]
    p.box(PALE, -.3, p.L + .3, 5.75, HALL, -.1, .4)
    balustrade(p, 0, p.L, HALL, 0)
flat(Q, STEP, plan((-RS, -PO), (RS, -PO), (RS, -OUT), (-RS, -OUT)), HALL + .02)
for k in range(12):                                                    # flight of steps down to the lawn
    w.box(STEP, RS - 4.1, RS + 4.1, -2.9, -.02 - .17 * k, .33 * k, .33 * (k + 1))
for s in (-1, 1):
    a, b = sorted((RS + s * 4.1, RS + s * 5.7))
    w.box(STONE, a, b, -3.2, .25, 0, 2.6)
    w.box(PALE, a - .08, b + .08, .25, .45, -.05, 2.7)
    x, y, _ = w.p((a + b) / 2, 0, 1.6)
    turning(Q, PALE, x, y, [(.35, .45), (.55, 1.0), (.6, 1.1)], 10)
    turning(Q, BUSH, x, y, [(0, .95), (.5, 1.15), (.6, 1.5), (.42, 1.9), (0, 2.05)], 10)

# ---- rear block with its own loggia --------------------------------------------------------------------------------------------------------------------------------
R, HR = 'Rear block', 16.0
rear = walls(R, plan((HR, BACK), (HR, REAR), (-HR, REAR), (-HR, BACK)))[:3]
for i in (0, 2):
    w = rear[i]
    w.face(WHITE, 0, w.L, DEEP, TOP)
    bands(w, 0, w.L)
    corner_strips(w)
    for k in range(5):
        axis(w, 2.0 + (w.L - 4.0) * k / 4)
w = rear[1]
LR = 4.6
for u0, u1 in ((0, HR - LR), (HR + LR, 2 * HR)):
    w.face(WHITE, u0, u1, DEEP, TOP)
    bands(w, u0, u1)
    for k in range(3):
        axis(w, u0 + (u1 - u0) * (k + .5) / 3)
corner_strips(w)
for z0, z1 in ((.3, 5.35), (6.5, 12.75)):
    w.face(GLASS, HR - LR, HR + LR, z0, z1, -1.8)
    for k in range(7):
        u = HR - LR + 2 * LR * k / 6
        w.box(FRAME, u - .05, u + .05, z0, z1, -1.8, -1.72)
    w.shelf(STEP, HR - LR, HR + LR, z0, -1.8, 0, True)
    w.shelf(SHADE, HR - LR, HR + LR, z1, -1.8, 0)
    for u, s in ((HR - LR, 1), (HR + LR, -1)):
        q = (w.p(u, z0, 0), w.p(u, z0, -1.8), w.p(u, z1, -1.8), w.p(u, z1, 0))
        face(R, WHITE, *q[::s])
        w.box(PALE, u - .4, u + .4, z0, z1, 0, .14)
    for k in (-.5, .5):
        x, y, _ = w.p(HR + k * 2 * LR / 3, 0, -.45)
        column(R, x, y, z0, z1, .36, D if z0 > 6 else None)
w.face(STONE, HR - LR, HR + LR, DEEP, .3)
w.face(STONE, HR - LR, HR + LR, 5.35, 6.5)
w.face(STONE, HR - LR, HR + LR, 12.75, TOP)
w.box(PALE, HR - LR, HR + LR, 5.9, 6.15, 0, .3)
w.box(PALE, HR - LR, HR + LR, 13.55, TOP, 0, .62)
balustrade(w, HR - LR, HR + LR, 6.5, -.1)

# ---- roofs --------------------------------------------------------------------------------------------------------------------------------------------------
O, OV = 'Roofs', .6
RIDGE, Z = 18.6, TOP + .02


def slope(*pts):
    a, b, c = (V(p) for p in pts[:3])
    pts = pts if (b - a).cross(c - a).z > 0 else pts[::-1]
    face(O, SLATE, *pts)


mt = BACK / 2
e, f = HS + OV, mt + OV
r = HS - mt
corners = [P(-e, -OV, Z), P(e, -OV, Z), P(e, BACK + OV, Z), P(-e, BACK + OV, Z)]
r0, r1 = P(-r, mt, RIDGE), P(r, mt, RIDGE)
for q in ((corners[0], corners[1], r1, r0), (corners[2], corners[3], r0, r1), (corners[1], corners[2], r1), (corners[3], corners[0], r0)):
    slope(*q)
for a, b in ((corners[0], r0), (corners[3], r0), (corners[1], r1), (corners[2], r1), (r0, r1)):
    beam(O, SEAM, a, b, .22)
zf = 17.6                                                              # cut-off rear roof with its flat skylight deck
meet = BACK - 7.5                                                      # runs on below the front roof
flat_ = plan((-8.2, meet), (8.2, meet), (8.2, REAR - 8), (-8.2, REAR - 8))
rim = [P(-HR - OV, meet, Z), P(HR + OV, meet, Z), P(HR + OV, REAR + OV, Z), P(-HR - OV, REAR + OV, Z)]
deck = [(*p, zf) for p in flat_]
for i, j in ((1, 2), (2, 3), (3, 0)):
    slope(rim[i], rim[j], deck[j], deck[i])
    if j:
        beam(O, SEAM, rim[j], deck[j], .22)
flat(O, GRAVEL, flat_, zf + .02)
for i in range(3):
    for j in range(3):
        x, y = P(-5 + 5 * i, BACK + 3.4 + 1.9 * j)
        turning(O, PALE, x, y, [(.75, zf), (.75, zf + .35), (0, zf + .95)], 4, False)
for s in (-1, 1):                                                      # round lanterns behind the sign
    x, y = P(s * 5.2, mt - 2.2)
    turning(O, SLATE, x, y, [(1.1, 16.6), (1.1, 18.7), (1.25, 18.75), (1.25, 18.9), (0, 19.0)], 16, False)
for a, b in ((corners[0], corners[1]), (corners[1], corners[2]), (corners[3], corners[0]), (rim[1], rim[2]), (rim[2], rim[3]), (rim[3], rim[0])):
    a, b = V(a), V(b)
    if (a, b) == (V(rim[1]), V(rim[2])):
        a = V(P(HR + OV, BACK + OV, Z))
    if (a, b) == (V(rim[3]), V(rim[0])):
        b = V(P(-HR - OV, BACK + OV, Z))
    beam(O, COPPER, a, b, .2, .16)

XS = list(range(-60, 61, 20))
Z0 = 253.2
ROWS = [[z - Z0 for z in r] for r in (
    (253.2, 254.0, 254.4, 254.7, 255.4, 256.5, 257.8), (252.1, 253.0, 253.5, 254.0, 254.7, 255.9, 257.2), (251.0, 251.8, 252.4, 253.1, 254.0, 255.2,
    256.5), (249.9, 250.5, 251.3, 252.3, 253.3, 254.5, 255.7), (248.7, 249.2, 250.2, 251.4, 252.6, 253.7, 254.9), (247.8, 248.1, 249.2, 250.6, 251.9,
    253.1, 254.1), (247.3, 247.5, 248.6, 250.1, 251.3, 252.5, 253.5))]
settle(XS, XS, ROWS)
finish('stadtpalais', '48.77608, 9.1841; x east, y north, z = 0 at 253.2 m above sea level',
       'Outline © OpenStreetMap contributors (ODbL); façades and heights after photographs',
       (('1 Front', (-76, 32, 3), (-10, 4, 7), 30), ('2 Portico', (-46, 2, 2), (-15, 2, 7), 30),
        ('3 Rear loggia', (62, -44, 6), (12, -6, 7), 28), ('4 From above', (-60, 40, 48), (0, 0, 7), 32),
        ('5 Rear from above', (62, -30, 42), (6, 0, 7), 32), ('6 End wall', (-34, -62, 4), (-10, -8, 7), 30)),
       ground=(.17, .22, .10), sun=(48, -60), relief=(XS, XS, ROWS))

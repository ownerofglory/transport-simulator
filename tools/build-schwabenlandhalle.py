"""Build the Schwabenlandhalle in Fellbach from its OpenStreetMap outline; storeys, roofs and façades follow photographs."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, letters, mat, settle, start, turned, walls

start('Schwabenlandhalle Fellbach')

STONE = mat('Pale stone slabs', (.50, .45, .37), .9)
JOINT = mat('Slab joints', (.36, .32, .26), .95)
CONCRETE = mat('Washed concrete', (.40, .375, .33), .93)
SHADE = mat('Shaded concrete', (.22, .205, .18), .95)
COPPER = mat('Verdigris copper', (.105, .215, .175), .7, .25)
SEAM = mat('Copper seams', (.065, .145, .118), .75, .2)
FELT = mat('Dark flat roofs', (.085, .082, .08), .97)
GLASS = mat('Dark window bands', (.045, .06, .07), .15, .3)
WARM = mat('Foyer glass', (.19, .11, .05), .3, .2)
SKY = mat('Sloping skylights', (.30, .38, .43), .2, .3)
BAR = mat('Bronze window bars', (.05, .045, .04), .5, .5)
SIGN = mat('Dark lettering', (.05, .05, .05), .6)
FLOWER = mat('Red window boxes', (.42, .04, .05), .9)
GREEN = mat('Planting', (.07, .14, .04), .95)

# OSM way 27122060, © OpenStreetMap contributors (ODbL), metres around 48.80836, 9.2724; x east, y north.
OUT = turned([(-35.8, -29.7), (-7.6, -25.1), (-.3, -35.7), (-.1, -40.6), (30.8, -37.7), (37.6, -37.0), (39.7, -32.9), (32.4, -24.8), (35.5, 5.1),
              (43.6, 15.1), (43.4, 18.4), (48.1, 23.7), (48.1, 26.0), (42.1, 30.7), (40.3, 30.5), (38.6, 32.3), (40.5, 34.1), (37.7, 36.5),
              (24.3, 34.5), (19.2, 41.7), (-12.9, 38.2), (-16.2, 30.8), (-27.0, 31.8), (-47.5, -17.6)])
DEEP = -4


def inset(poly, d):
    "outline moved inwards by d; one distance, or one for every side"
    n = len(poly)
    d = d if isinstance(d, (list, tuple)) else [d] * n
    lines = []
    for i in range(n):
        w = Wall('', poly[i], poly[(i + 1) % n])
        lines.append((w.a - w.n * d[i], w.d))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        c = r.x * s.y - r.y * s.x
        out.append(tuple(q) if abs(c) < 1e-3 else tuple(p + r * (((q - p).x * s.y - (q - p).y * s.x) / c)))
    return out


def skirt(g, poly, z0, z1, d, out=.7, glaze=()):
    "sloping copper edge with standing seams; it starts out metres in front of the wall and ends d metres behind it"
    lo, hi = inset(poly, -out), inset(poly, d)
    n = len(poly)
    for i in range(n):
        a, b, c, e = (*lo[i], z0), (*lo[(i + 1) % n], z0), (*hi[(i + 1) % n], z1), (*hi[i], z1)
        face(g, COPPER, a, b, c, e)
        w = Wall(g, lo[i], lo[(i + 1) % n])
        face(g, SEAM, w.p(0, z0 - .28), w.p(w.L, z0 - .28), w.p(w.L, z0), w.p(0, z0))
        w2 = Wall(g, poly[i], poly[(i + 1) % n])
        face(g, SHADE, (*lo[i], z0 - .28), (*poly[i], z0 - .28), (*poly[(i + 1) % n], z0 - .28), (*lo[(i + 1) % n], z0 - .28))
        k = max(2, round(w.L / .9))
        for j in range(k + 1):
            t = j / k
            p, q = V(a).lerp(V(b), t), V(e).lerp(V(c), t)
            up = V((w.n.x * .04, w.n.y * .04, .04))
            beam(g, SEAM, p + up, q + up, .06, .07)
        if i in glaze and w2.L > 5:                    # skylights lying in the copper slope
            for j in range(int(w2.L / 1.3)):
                u0, u1 = (.5 + (w2.L - 1) * (j + t) / int(w2.L / 1.3) for t in (.06, .94))
                pt = lambda u, t: V(a).lerp(V(b), u / w2.L).lerp(V(e).lerp(V(c), u / w2.L), t) + V((w.n.x * .09, w.n.y * .09, .09))
                face(g, SKY, pt(u0, .12), pt(u1, .12), pt(u1, .8), pt(u0, .8))
    flat(g, FELT, hi, z1 - .03)
    for i in range(n):
        w = Wall(g, hi[i], hi[(i + 1) % n])
        w.box(SEAM, 0, w.L, z1 - .05, z1 + .12, -.2, .05)


def band(w, u0, u1, z0, z1, step=1.5, m=GLASS, o=.03, transom=None):
    "strip of windows between slim bars"
    if u1 - u0 < .8:
        return
    w.face(m, u0, u1, z0, z1, o)
    n = max(1, round((u1 - u0) / step))
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        w.box(BAR, u - .05, u + .05, z0, z1, o, o + .1)
    for z in (z0 + .05, z1 - .05, *([transom] if transom else [])):
        w.box(BAR, u0, u1, z - .05, z + .05, o, o + .09)


def slabs(w, z0, z1, wide=1.5, high=1.1):
    for k in range(1, int((z1 - z0) / high) + 1):
        w.face(JOINT, 0, w.L, z0 + high * k - .02, z0 + high * k + .02, .012)
    for k in range(1, int(w.L / wide)):
        u = w.L * k / int(w.L / wide)
        w.face(JOINT, u - .02, u + .02, z0, z1, .012)


def dentils(w, z, o):
    "beam ends below the eaves"
    for k in range(int(w.L / 1.6)):
        u = w.L * (k + .5) / int(w.L / 1.6)
        w.box(CONCRETE, u - .14, u + .14, z - .45, z, 0, o)


# ---- main floor above a set-back ground floor ----------------------------------------------------------------------------------------------
M, EAVE = 'Main floor', 6.5
for w in walls(M, OUT):
    c = w.L / 2
    plaza = w.n.x > .5 and w.a.y < 16 and w.a.y > -34 and w.L > 10
    if plaza:                                          # foyers above the plaza: glass, terrace and planted parapet
        w.face(SHADE, 0, w.L, DEEP, 3.3)
        band(w, .4, w.L - .4, .1, 2.9, 1.9, GLASS, .04, 2.2)
        w.face(CONCRETE, 0, w.L, 3.3, EAVE)
        band(w, .3, w.L - .3, 3.75, 6.1, 1.9, WARM, .04, 4.6)
        w.box(CONCRETE, 0, w.L, 2.95, 3.4, 0, 2.6)
        w.box(CONCRETE, 0, w.L, 3.4, 4.1, 2.25, 2.7)
        dentils(w, 2.95, 2.5)
        for k in range(int(w.L / 1.1)):
            u = w.L * (k + .5) / int(w.L / 1.1)
            w.box(GREEN if k % 3 == 0 else FLOWER, u - .5, u + .5, 3.95, 4.3, 2.3, 2.85)
        for k in range(int(w.L / 6) + 1):
            u = .4 + (w.L - .8) * k / int(w.L / 6)
            w.box(CONCRETE, u - .3, u + .3, DEEP, 2.95, 1.6, 2.2)
            w.box(CONCRETE, u - .28, u + .28, 3.4, EAVE, 0, .35)
    elif w.n.y < -.3:                                  # garden side: restaurant and foyers
        w.face(CONCRETE, 0, w.L, DEEP, EAVE)
        band(w, .8, w.L - .8, .5, 2.7, 1.9)
        band(w, .8, w.L - .8, 3.8, 6.0, 1.9, WARM)
        w.box(CONCRETE, 0, w.L, 3.0, 3.5, 0, 1.2)
        dentils(w, 3.0, 1.1)
    else:                                              # street and hall ends: stone with window strips
        w.face(STONE, 0, w.L, DEEP, EAVE)
        slabs(w, .2, EAVE - .4)
        if w.n.x > -.6 and w.L > 5:
            band(w, .8, w.L - .8, .7, 2.3, 1.7)
            band(w, .8, w.L - .8, 4.0, 5.7, 1.7)
            w.box(CONCRETE, .2, w.L - .2, 3.5, 3.95, 0, .3)
skirt(M, OUT, EAVE, 7.5, 1.0, .75)
street = [w for w in walls('Sign', OUT) if w.n.y > .8]
w = max((w for w in street if w.a.x > 25), key=lambda w: w.L)
w.box(CONCRETE, w.L - 9.6, w.L - .5, 2.55, 3.45, .3, .6)
letters('Sign', SIGN, 'Schwabenlandhalle', .85, lambda x, y: w.p(w.L - 5.05 + x, 3.02 + y, .62))

# ---- three storeys along the street ----------------------------------------------------------------------------------------------------------
U = 'Street wing'
wing = turned([(19.2, 41.7), (-12.9, 38.2), (-16.2, 30.8), (-27.0, 31.8), (-31.5, 21.0), (17, 21), (21.2, 38.9)])
for w in walls(U, wing):
    w.face(STONE, 0, w.L, EAVE - .2, 9.8)
    slabs(w, EAVE, 9.7)
    if w.n.y > .5 or w.n.x > .7:
        band(w, .6, w.L - .6, 7.5, 9.0, 1.7)
        w.box(CONCRETE, 0, w.L, 9.2, 9.6, 0, .25)
        for k in range(1, int(w.L / 5.2)):
            u = w.L * k / int(w.L / 5.2)
            w.box(STONE, u - .3, u + .3, 7.4, 9.2, 0, .22)
w = max((w for w in walls(U, wing) if w.n.y > .9 and w.L > 20), key=lambda w: w.L)
w.face(STONE, 0, w.L, DEEP, EAVE, .1)                   # front of the wing runs down to the street
band(w, 1, w.L - 1, .5, 2.3, 1.9, GLASS, .14)
band(w, 1, w.L - 1, 4.2, 5.9, 1.7, GLASS, .14)
w.box(CONCRETE, 0, w.L, 2.9, 3.6, 0, .55)
for k in range(9):
    w.box(FLOWER if k % 2 else GREEN, 1.5 + 3.4 * k, 3.6 + 3.4 * k, 3.5, 3.75, .2, .5)
skirt(U, wing, 9.8, 11.3, 1.9, .55)

# ---- stepped roofs over foyer and hall ------------------------------------------------------------------------------------------------------------
F = 'Foyer roof'
foyer = turned([(24.5, -14), (25.5, 7), (14, 17), (-32, 17), (-37, -14), (-6, -17)])
for w in walls(F, foyer):
    w.face(CONCRETE, 0, w.L, 7.3, 9.0)
    if w.n.x > .3 or w.n.y < -.5:
        band(w, .3, w.L - .3, 7.6, 8.7, 1.4, SKY)
skirt(F, foyer, 9.0, 10.1, 1.5, .45)
H = 'Great hall'
hall = turned([(12, -9), (15, 1), (9, 21), (-6, 25.5), (-27, 25), (-36, 5), (-33, -11)])
for w in walls(H, hall):
    w.face(CONCRETE, 0, w.L, 9.8, 12.0)
    band(w, .4, w.L - .4, 10.5, 11.7, 1.4, SKY if w.n.x > .2 else GLASS)
skirt(H, hall, 12.0, 14.0, 2.6, .5)

# ---- stage house at the western end ----------------------------------------------------------------------------------------------------------------
S = 'Stage house'
# its stone wall stands in front of the eaves of the main floor
stage = turned([(-30.6, 25.5), (-27.4, 23.6), (-22.6, 11.5), (-28.4, -9.5), (-44.95, -9.5)])
for w in walls(S, stage):
    w.face(STONE, 0, w.L, DEEP, 11.6)
    slabs(w, .2, 11.4)
west = max(walls(S, stage), key=lambda w: -w.n.x)
u = west.L * .62
west.face(SIGN, u - 2.2, u + 2.2, .9, 4.6, .05)
west.box(COPPER, u - 2.7, u + 2.7, 4.7, 5.9, 0, 1.4)
letters(S, STONE, 'Bühne', 1.1, lambda x, y: west.p(u + x, 2.0 + y, .08))
west.box(CONCRETE, u - 2.8, u + 2.8, DEEP, .85, 0, 1.6)
skirt(S, stage, 11.6, 16.2, 2.1, .35)

# ---- copper lanterns on the low roofs ------------------------------------------------------------------------------------------------------------------
L = 'Roof lanterns'
for (x, y), size, turn in (((27.5, 17.5), 7.5, .7), ((33, 27.5), 6, .9), ((14, -27), 7, -.3), ((26, -30), 6, .1)):
    d = V((1, turn)).normalized()
    s = V((-d.y, d.x))
    o = V((x, y))
    p = lambda a, b: tuple(o + d * a + s * b)
    q = [p(-size / 2, -size * .55), p(size / 2, -size * .42), p(size / 2, size * .42), p(-size / 2, size * .55)]
    top = [p(-size / 2 + .8, -size * .36), p(size * .12, -size * .27), p(size * .12, size * .27), p(-size / 2 + .8, size * .36)]
    for i in range(4):
        j = (i + 1) % 4
        a, b, c, e = ((*q[i], 7.4), (*q[j], 7.4), (*top[j], 10.2), (*top[i], 10.2))
        face(L, COPPER, a, b, c, e)
        w = Wall(L, q[i], q[j])
        for k in range(1, 7):
            if i != 1:
                beam(L, SEAM, V(a).lerp(V(b), k / 7) + V((0, 0, .04)), V(e).lerp(V(c), k / 7) + V((0, 0, .04)), .06, .06)
        if i == 1:
            for k in range(4):
                lift = V((w.n.x * .07, w.n.y * .07, .07))
                pt = lambda u, t: V(a).lerp(V(b), u).lerp(V(e).lerp(V(c), u), t) + lift
                face(L, SKY, pt((k + .08) / 4, .12), pt((k + .92) / 4, .12), pt((k + .92) / 4, .88), pt((k + .08) / 4, .88))
    flat(L, COPPER, top, 10.2)

T0 = 290.6
XS = list(range(-80, 81, 20))
ROWS = [[z - T0 for z in r] for r in (
    (292.7, 292.3, 292.1, 292.0, 292.0, 292.0, 292.0, 292.0, 292.1), (292.4, 292.1, 291.9, 291.8, 291.8, 291.8, 291.8, 291.8, 291.9),
    (292.2, 291.9, 291.7, 291.6, 291.6, 291.6, 291.6, 291.6, 291.6), (291.9, 291.6, 291.4, 291.3, 291.3, 291.3, 291.3, 291.2, 291.2),
    (291.6, 291.2, 291.0, 290.9, 290.9, 290.9, 290.9, 290.8, 290.7), (291.2, 290.8, 290.6, 290.6, 290.6, 290.5, 290.4, 290.2, 290.1),
    (290.7, 290.4, 290.2, 290.1, 290.1, 290.0, 289.9, 289.6, 289.4), (290.3, 290.0, 289.7, 289.7, 289.7, 289.6, 289.4, 289.1, 288.8),
    (290.0, 289.6, 289.3, 289.2, 289.3, 289.2, 288.9, 288.7, 288.4))]
settle(XS, XS, ROWS)
finish('schwabenlandhalle', '48.80836, 9.2724; x east, y north, z = 0 at 290.6 m above sea level',
       'Outline © OpenStreetMap contributors (ODbL); storeys, roofs and façades after photographs',
       (('1 From the track', (62, 78, 2), (6, 26, 5), 24), ('2 From the plaza', (78, -42, 3), (22, -2, 6), 26),
        ('3 Street wing', (-18, 76, 3), (-2, 34, 6), 26), ('4 Stage house', (-88, 24, 5), (-34, 6, 7), 28),
        ('5 From above', (95, -30, 55), (4, 2, 4), 28), ('6 From the garden', (-15, -92, 28), (0, -8, 5), 28)),
       ground=(.25, .25, .23), sun=(50, 100), relief=(XS, XS, ROWS))

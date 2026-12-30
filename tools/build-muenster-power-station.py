"""Build the Münster power station from OpenStreetMap outlines; heights and façades follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, grid, letters, mat, plinth, start, turned, walls

start('Münster power station')

# Outlines © OpenStreetMap contributors (ODbL), by way number, metres east/north of 48.8135, 9.2190.
P = {
    26724264: [(-39.5, 200.4), (-47.3, 195.6), (-54.4, 207.0), (-27.2, 223.9), (-11.8, 233.5), (-5.1, 222.8), (-11.0, 219.1), (16.9, 174.3), (-12.1, 156.1)],
    144441071: [(-16.4, 31.2), (-2.4, 40.0), (-6.0, 45.6), (-20.1, 36.7), (-52.8, 88.9), (-38.5, 97.9), (-47.7, 112.6), (-40.8, 116.9), (-31.6, 102.2), (-15.7, 112.1), (17.0, 59.9), (-0.4, 49.1), (0.8, 47.1), (4.6, 49.5), (6.9, 45.8), (21.4, 54.9), (52.3, 5.5), (48.8, -3.7), (24.8, -18.7), (14.5, -18.1)],
    144441072: [(72.0, 196.0), (64.0, 208.8), (84.1, 221.4), (80.8, 226.7), (101.4, 239.7), (107.1, 230.6), (108.2, 231.3), (123.2, 207.4), (128.4, 210.7), (145.1, 184.2), (149.1, 177.8), (127.3, 164.1), (116.0, 157.0), (115.0, 156.4), (96.7, 144.9), (89.0, 157.1), (94.4, 160.5)],
    144441073: [(-14.5, -18.5), (0.2, -42.4), (7.0, -38.1), (11.9, -46.0), (-14.0, -62.0), (-11.8, -65.5), (-26.0, -74.3), (-39.8, -52.0), (-44.0, -51.1), (-42.4, -44.4), (-45.6, -39.3), (-41.1, -36.6), (-39.9, -30.9), (-33.9, -32.1), (-25.6, -27.0), (-26.4, -25.8)],
    144441074: [(60.4, 123.2), (61.8, 120.9), (66.7, 124.0), (68.3, 121.5), (74.4, 125.3), (78.4, 119.0), (95.6, 129.8), (91.3, 136.7), (97.7, 140.8), (87.9, 156.4), (71.3, 146.0), (68.7, 150.1), (61.2, 145.3), (62.7, 142.9), (57.4, 139.5), (52.2, 136.2)],
    144441075: [(78.8, 338.2), (103.9, 354.1), (138.5, 301.5), (140.5, 291.7), (143.1, 287.6), (146.5, 283.3), (154.8, 277.6), (158.7, 275.2), (103.3, 243.1), (99.2, 244.3), (99.1, 249.9), (109.5, 255.1), (109.4, 261.8), (106.8, 270.6), (101.6, 279.6), (98.3, 284.0), (92.4, 291.8), (90.3, 297.6), (88.5, 302.6), (89.0, 312.1), (89.2, 320.8)],
    144441076: [(-14.5, 133.8), (13.0, 90.1), (22.3, 96.0), (20.8, 98.3), (60.4, 123.2), (52.2, 136.2), (57.4, 139.5), (62.7, 142.9), (61.2, 145.3), (68.7, 150.1), (71.3, 146.0), (87.9, 156.4), (89.0, 157.1), (94.4, 160.5), (72.0, 196.0), (58.5, 187.5), (56.3, 191.1), (39.1, 180.3), (35.5, 186.0), (16.9, 174.3), (-12.1, 156.1), (-0.5, 137.7), (-3.3, 136.0), (-5.5, 139.5)],
    144441078: [(-69.0, -6.3), (-49.7, 10.3), (-43.8, 3.5), (-63.2, -13.2)],
    144441081: [(31.4, 87.4), (52.2, 54.3), (41.3, 47.4), (20.5, 80.6)],
    144441087: [(56.8, 53.7), (69.4, 41.4), (63.5, 31.0), (59.9, 34.0), (50.6, 47.2)],
    697827230: [(44.3, 93.5), (52.0, 81.3), (75.1, 95.8), (67.4, 108.1)],
    1478692254: [(-37.3, 128.8), (-33.0, 121.8), (-40.8, 116.9), (-47.7, 112.6), (-49.7, 111.3), (-54.0, 118.3)],
    1478692255: [(-22.5, 111.1), (-33.2, 128.2), (-27.6, 131.6), (-16.9, 114.5)],
}
# Ground above 225 m, every 40 m from x = -80 eastwards and y = 320 southwards (Terrarium tiles). The site drops 17 m to the Neckar.
XS, YS = list(range(-80, 241, 40)), list(range(320, -61, -40))
GROUND = [
    [18.2, 13.6, 8.0, 5.1, 5.8, 9.5, 9.3, 2.4, -2.8], [18.2, 13.4, 8.0, 5.5, 6.8, 8.5, 7.7, 3.0, -.5],
    [16.6, 12.4, 8.3, 6.6, 7.6, 7.7, 6.5, 3.9, 1.3], [11.4, 9.1, 8.7, 8.4, 7.6, 6.9, 6.0, 4.6, 3.8],
    [5.3, 4.8, 8.1, 9.3, 6.7, 5.6, 5.0, 6.5, -7.2], [-.1, -.1, 3.9, 5.7, 3.9, 2.6, 1.3, -6.4, -9.1],
    [-5.1, -5.3, -2.5, -.4, 0, -1.4, -8.2, -8.9, -9.0], [-7.9, -8.1, -6.4, -4.5, -3.0, -3.1, -8.7, -8.9, -8.6],
    [-8.4, -8.5, -7.7, -6.5, -5.2, -7.8, -9.0, -9.1, -7.3], [-8.5, -8.4, -8.3, -7.6, -5.8, -9.2, -8.9, -8.9, -6.9]]


def ground(x, y):
    i, j = min(max((x + 80) / 40, 0), 7.99), min(max((320 - y) / 40, 0), 8.99)
    a, b, u, v = int(i), int(j), i % 1, j % 1
    return ((GROUND[b][a] * (1 - u) + GROUND[b][a + 1] * u) * (1 - v)
            + (GROUND[b + 1][a] * (1 - u) + GROUND[b + 1][a + 1] * u) * v)


SILVER = mat('Silver cladding', (.52, .53, .53), .45, .35)
HOOD = mat('Beige-grey boiler hoods', (.47, .455, .42), .55, .2)
TURQ = mat('Turquoise cladding', (.10, .33, .335), .6, .1)
TURQ2 = mat('Pale turquoise glass', (.21, .42, .41), .25, .2)
WHITE = mat('White cladding', (.72, .73, .73), .6)
BRICK = mat('Red brick halls', (.30, .115, .075), .9)
CONCRETE = mat('Concrete', (.45, .45, .43), .9)
BAND = mat('Darker chimney bands', (.30, .305, .30), .9)
FLUE = mat('Greenish flue', (.33, .42, .36), .7, .2)
BLACK = mat('Black stacks', (.022, .021, .021), .6, .3)
STEEL = mat('Dark steelwork', (.075, .085, .09), .6, .4)
DUCT = mat('Bright ducts', (.56, .57, .57), .35, .6)
SEAM = mat('Cladding joints', (.27, .28, .28), .8)
DARK = mat('Dark openings', (.022, .028, .034), .3, .2)
ROOF = mat('Flat roofs', (.29, .285, .27), .95)
BLUE = mat('Navy sign', (.006, .028, .13), .5)
LETTER = mat('White lettering', (.85, .85, .84), .5)
A, C = V((.849, .528)), V((-.528, .849))     # the site's axes: towards the Neckar and up the valley


def rect(x, y, w, d):
    m = V((x, y))
    return [tuple(m + A * (w / 2 * s) + C * (d / 2 * t)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def block(g, poly, h, m, z=None, foot=True, seam=5.0, roof=ROOF, windows=None):
    "clad volume on the ground at its middle; returns its floor and roof height"
    poly = turned(poly)
    if z is None:
        z = ground(sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))
    for w in walls(g, poly):
        w.face(m, 0, w.L, z, z + h)
        k = seam
        while seam and k < h - 1:
            w.face(SEAM, 0, w.L, z + k, z + k + .07, .03)
            k += seam
        for k in range(1, int(w.L / 6)):
            w.face(SEAM, w.L * k / int(w.L / 6) - .035, w.L * k / int(w.L / 6) + .035, z, z + h, .03)
        if windows and w.L > 8:
            for z0, z1 in windows:
                w.face(DARK, 1, w.L - 1, z + z0, z + z1, .06)
                for k in range(1, int(w.L / 3)):
                    w.face(m, w.L * k / int(w.L / 3) - .12, w.L * k / int(w.L / 3) + .12, z + z0, z + z1, .1)
        w.face(m, 0, w.L, z + h, z + h + .7)
        face(g, m, w.p(w.L, z + h), w.p(0, z + h), w.p(0, z + h + .7), w.p(w.L, z + h + .7))
    flat(g, roof, poly, z + h)
    if foot:
        for w in walls(g, poly):
            w.face(CONCRETE, 0, w.L, z - 10, z)
    return z, z + h


def hood(g, x, y, w, d, z, h, m=HOOD):
    "boiler hood with folded edges"
    rings = [[(*p, z + h * t) for p in rect(x, y, w - i, d - j)] for t, i, j in ((0, 3.5, 3.5), (.13, 0, 0), (.74, 0, 0), (1, w * .2, d * .34))]
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(4):
            n = (k + 1) % 4
            face(g, m, r0[k], r0[n], r1[n], r1[k])
            for t in range(1, 6):
                p, q = V(r0[k]).lerp(V(r0[n]), t / 6), V(r1[k]).lerp(V(r1[n]), t / 6)
                beam(g, SEAM, p, q, .1)
    face(g, m, *rings[-1])
    face(g, STEEL, *rings[0][::-1])


def pipe(g, m, stations, n=16, lid=True):
    "round shape from (x, y, z, radius) stations"
    axis = (V(stations[-1][:3]) - V(stations[0][:3])).normalized()
    side = axis.cross(V((0, 0, 1)) if abs(axis.z) < .9 else V((0, 1, 0))).normalized()
    up = axis.cross(side)
    rows = [[V(s[:3]) + (side * math.cos(2 * math.pi * k / n) + up * math.sin(2 * math.pi * k / n)) * s[3] for k in range(n + 1)] for s in stations]
    grid(g, m, rows)
    if lid:
        face(g, DARK, *rows[-1][:-1])


# --- chimney, 180 m ------------------------------------------------------------------------------
G = 'Chimney'
cx, cy = 55.6, 206.4
z = ground(cx, cy)
radius = lambda h: 6.9 - 2.9 * min(h, 156) / 156 if h > 10 else 7.4 - .068 * h
bands = [(0, 38, 0), (38, 47, 1), (47, 62, 0), (62, 74, 1), (74, 86, 0), (86, 97, 1), (97, 112, 0), (112, 118, 1), (118, 156, 0)]
for h0, h1, dark in bands:
    pipe(G, BAND if dark else CONCRETE, [(cx, cy, z + h0, radius(h0)), (cx, cy, z + h1, radius(h1))], 24, False)
pipe(G, CONCRETE, [(cx, cy, z - 10, 7.4), (cx, cy, z, 7.4)], 24, False)
pipe(G, FLUE, [(cx, cy, z + 156, 3.4), (cx, cy, z + 180, 3.1)], 24)
for k in range(12):                                # ribs around the upper flue
    a = 2 * math.pi * k / 12
    x, y = cx + 4.1 * math.cos(a), cy + 4.1 * math.sin(a)
    beam(G, CONCRETE, (x, y, z + 143), (x, y, z + 157), .55)
for h, r in ((157, 5.2), (120, 5.4), (179.4, 3.5)):
    pipe(G, STEEL, [(cx, cy, z + h, r), (cx, cy, z + h + .35, r)], 24, False)
    for t in range(24):
        a, b = 2 * math.pi * t / 24, 2 * math.pi * (t + 1) / 24
        for up in (.7, 1.3):
            beam(G, STEEL, (cx + r * math.cos(a), cy + r * math.sin(a), z + h + up), (cx + r * math.cos(b), cy + r * math.sin(b), z + h + up), .08)
        face(G, STEEL, (cx + 3 * math.cos(a), cy + 3 * math.sin(a), z + h + .3), (cx + r * math.cos(a), cy + r * math.sin(a), z + h + .3),
             (cx + r * math.cos(b), cy + r * math.sin(b), z + h + .3), (cx + 3 * math.cos(b), cy + 3 * math.sin(b), z + h + .3))
for k in range(8):
    a = 2 * math.pi * k / 8
    r = radius(36) + .05
    d, s = V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))
    face(G, DARK, *[(cx + d.x * r + s.x * i, cy + d.y * r + s.y * i, z + j) for i, j in ((-.5, 33), (.5, 33), (.5, 37), (-.5, 37))])

# --- waste incineration and coal boilers beside the chimney --------------------------------------------
G = 'Boiler houses'
block(G, P[144441076], 13, BRICK, windows=((2.5, 6), (8.5, 11.5)))
z, top = block(G, P[144441072], 20, SILVER, windows=((15, 17.5),))
_, up = block(G, rect(92, 212, 30, 26), 22, SILVER, z=top, foot=False)
hood(G, 92, 212, 32, 28, up, 13, SILVER)
z, top = block(G, P[144441074], 24, SILVER, windows=((12, 14),))
hood(G, 74, 136, 30, 24, top, 15, SILVER)
for x, y, r, h, m in ((69, 178, 8.2, 45, SILVER), (50, 167, 5.2, 34, TURQ2), (39, 160, 4.2, 26, SILVER)):   # silos
    z = ground(x, y)
    pipe(G, m, [(x, y, z - 5, r), (x, y, z + h, r)], 28, False)
    pipe(G, m, [(x, y, z + h, r), (x, y, z + h + 1.6, r * .5), (x, y, z + h + 2, .1)], 28, False)
    for k in range(1, 6):
        pipe(G, SEAM, [(x, y, z + h * k / 6, r + .05), (x, y, z + h * k / 6 + .12, r + .05)], 28, False)

z, top = block(G, rect(113, 128.6, 24.4, 23.6), 36, SILVER, windows=((21, 22.4), (30.5, 34)))   # block with the EnBW sign
_, up = block(G, rect(113.5, 129, 21.5, 20.5), 17, SILVER, z=top, foot=False)
for front in (-C, A):
    u = .7
    w = max(walls(G, turned(rect(113.5, 129, 21.5, 20.5))), key=lambda w: w.n.dot(front))
    w.box(BLUE, w.L * u - 5.5, w.L * u + 5.5, up - 6, up - .6, 0, .5)
    letters(G, LETTER, 'EnBW', 3.6, lambda x, y: w.p(w.L * u + x, up - 3.3 + y, .56), 1.05)
for k in (-6, 0, 6):
    x, y = V((113.5, 129)) + A * k
    pipe(G, DUCT, [(x, y, up, 1.1), (x, y, up + 4, 1.1)], 12)

# --- turquoise blocks beside the viaduct -------------------------------------------------------------------
G = 'Turquoise blocks'
def bays(poly, z, u0, u1):
    "leaning glass bays at the foot of the front towards the Neckar"
    w = max(walls(G, turned(poly)), key=lambda w: w.n.dot(A))
    n = round(w.L * (u1 - u0) / 1.6)
    at = lambda k: w.L * (u0 + (u1 - u0) * k / n)
    for k in range(n):
        face(G, TURQ2, w.p(at(k), z - 10, 6), w.p(at(k + 1), z - 10, 6), w.p(at(k + 1), z + 17, 0), w.p(at(k), z + 17, 0))
        beam(G, TURQ, w.p(at(k), z - 10, 6.1), w.p(at(k), z + 17, .1), .25)
    for k in (0, n):
        face(G, TURQ, w.p(at(k), z - 10, 6), w.p(at(k), z + 17, 0), w.p(at(k), z - 10, 0))


# The stepped outline 144441070: a pair of boilers in front, a third one set back beside the viaduct.
pair, third = rect(171.8, 211.9, 48.6, 40.6), rect(137.6, 232.9, 52, 28)
z, top = block(G, pair, 33, TURQ, windows=((29.5, 32.6),))
for k in (-1, 1):
    x, y = V((171.8, 211.9)) + C * (10.2 * k)
    hood(G, x, y, 49, 20.3, top, 22)
bays(pair, z, .5, 1)
_, up = block(G, third, 33, TURQ, z=z, windows=((29.5, 32.6),))
hood(G, 149.5, 239.6, 28.5, 25, up, 22)
bays(third, z, .1, .9)
z, top = block(G, rect(130, 175, 25, 22), 25, TURQ)       # smaller block with its round hopper
hood(G, 133, 176.5, 24, 19, top, 16)
x, y = V((133, 176.5)) + A * 14
pipe(G, DUCT, [(x, y, z - 8, 1.5), (x, y, z + 14, 1.5), (x, y, z + 24.5, 5.5)], 16, False)
block(G, P[144441075], 11, TURQ2, windows=((6, 9.5),))
for a, b, h, r in (((62, 204), (92, 200), 30, 2.4), ((113, 144), (127, 176), 22, 2.2), ((118, 186), (62, 208), 24, 2.6), ((100, 128), (74, 128), 20, 1.8)):
    za = ground(*b) + h                                # flue gas ducts on trestles
    pipe(G, DUCT, [(*a, za, r), (*b, za, r)], 14, False)
    for t in (.25, .75):
        x, y = V(a).lerp(V(b), t)
        for s in (-1.6, 1.6):
            beam(G, STEEL, (x + s, y, ground(x, y) - 4), (x + s, y, za - r * .8), .35)

# --- low buildings along the tram line -------------------------------------------------------------------------
G = 'Low buildings'
wave = turned(P[26724264])
z = ground(-23, 203) - 1
for w in walls(G, wave):                                # wall with a wavy top
    n = max(1, round(w.L / 3))
    crest = lambda u: z + 11 + 3.2 * math.sin((w.p(u, 0)[0] * .5 + w.p(u, 0)[1] * .8) * .06)
    for k in range(n):
        u0, u1 = w.L * k / n, w.L * (k + 1) / n
        face(G, TURQ2, w.p(u0, z - 8), w.p(u1, z - 8), w.p(u1, crest(u1)), w.p(u0, crest(u0)))
flat(G, ROOF, wave, z + 7.8)
w = max(walls(G, wave), key=lambda w: w.L * (w.n.x < 0))
letters(G, BLUE, 'EnBW', 3.4, lambda x, y: w.p(w.L / 2 + x, z + 8 + y, .1), 1.05)
for key, h, m in ((144441073, 9, WHITE), (144441081, 14, SILVER), (144441087, 7, WHITE), (144441078, 6, BRICK), (1478692254, 6, WHITE), (1478692255, 7, WHITE)):
    block(G, P[key], h, m, windows=((3, 5),))

# --- old gas turbines with the black stacks -------------------------------------------------------------------------
G = 'Black stacks'
z, top = block(G, P[697827230], 11, SILVER)
for x, y in ((59.1, 89.4), (63, 91.5), (59.1, 93.8)):
    pipe(G, BLACK, [(x, y, top + 12, 1.95), (x, y, z + 75, 1.95)], 18)
    pipe(G, STEEL, [(x, y, z + 73.6, 2.3), (x, y, z + 74, 2.3)], 18, False)
    pipe(G, DUCT, [(x, y, top, 2.6), (x, y, top + 6, 2.6), (x, y, top + 12, 1.9)], 14, False)
m = V((60.4, 91.6))
posts = [m + A * i + C * j for i, j in ((-7, -5), (0, -5), (7, -5), (7, 5), (0, 5), (-7, 5))]
for p in posts:
    beam(G, STEEL, (*p, top), (*p, top + 14), .5)
for h in (4, 9, 14):
    for p, q in zip(posts, posts[1:] + posts[:1]):
        beam(G, STEEL, (*p, top + h), (*q, top + h), .4)
for p, q in zip(posts, posts[1:] + posts[:1]):
    beam(G, STEEL, (*p, top + 4), (*q, top + 14), .2)

# --- new gas-fired plant -------------------------------------------------------------------------------------------------
G = 'New plant'
z = ground(0, 45) - .5
block(G, rect(18, 18.4, 44.6, 58.2), 31, WHITE, z=z, seam=6, windows=((2, 6),))
block(G, rect(-17.9, 74.4, 44, 61.6), 15, WHITE, z=z, seam=5, windows=((8, 10),))
block(G, rect(-39.4, 107.2, 8, 17), 9, SILVER, z=z)
for k in (-9, 8):                                         # heat recovery boilers
    x, y = V((14, 12)) + C * k
    pipe(G, STEEL, [(x, y, z + 31, 4.4), (x, y, z + 35, 4.4)], 8)
    pipe(G, DUCT, [(x, y, z + 35, 2.9), (x, y, z + 64, 2.9)], 20)
    for h in (47, 55, 63):
        pipe(G, DUCT, [(x, y, z + h, 3.6), (x, y, z + h + 1, 3.6)], 20, False)
    for a in range(8):
        t = 2 * math.pi * a / 8
        beam(G, STEEL, (x + 4.2 * math.cos(t), y + 4.2 * math.sin(t), z + 35), (x + 3 * math.cos(t), y + 3 * math.sin(t), z + 42), .3)
for k in (0, 12, 24):                                     # hot water boilers
    x, y = V((-4, 58)) + C * k
    pipe(G, DUCT, [(x, y, z + 15, 1.7), (x, y, z + 62, 1.7)], 16)
    pipe(G, STEEL, [(x, y, z + 58, 2.1), (x, y, z + 58.4, 2.1)], 16, False)
block(G, rect(-10, 69, 9, 10), 17, SILVER, z=z + 15, foot=False)
for k in range(5):
    x, y = V((-30, 66)) + C * (k * 9 - 14)
    block(G, rect(x, y, 6, 5), 2.6, DUCT, z=z + 15, foot=False, seam=0)

finish('muenster-power-station', '48.8135, 9.2190; x east, y north, z = 0 at 225 m above sea level',
       'Outlines, chimney and stack heights © OpenStreetMap contributors (ODbL); other heights and façades estimated from photographs',
       (('1 From the vineyards', (-260, 60, 60), (40, 120, 45), 28), ('2 From the Neckar', (370, 150, 9), (112, 165, 48), 26),
        ('3 From the air', (260, -210, 190), (60, 120, 20), 34), ('4 New plant', (-130, -40, -4), (10, 60, 28), 24)),
       ground=(.17, .21, .12), relief=([-500, *XS, 700], [800, *YS, -500], [[r[0], *r, r[-1]] for r in (GROUND[0], *GROUND, GROUND[-1])]))

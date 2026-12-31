"""Build the Liederhalle and its congress centre from OpenStreetMap outlines and photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, letters, mat, outward, pick, settle, start, turned, walls

start('Liederhalle Stuttgart')

CONCRETE = mat('Board-marked concrete', (.40, .345, .265), .93)
GROOVE = mat('Concrete joints', (.27, .23, .175), .95)
PALE = mat('Pale concrete strips', (.52, .47, .38), .9)
MORTAR = mat('Pale mortar', (.50, .50, .46), .9)
SLATE = mat('Grey quartzite', (.25, .27, .27), .75)
LIGHT = mat('Light quartzite', (.38, .40, .39), .7)
NIGHT = mat('Dark slate', (.075, .08, .085), .7)
OCHRE = mat('Brown quartzite', (.135, .105, .07), .8)
WINE = mat('Red porphyry', (.10, .045, .05), .8)
BLUE = mat('Blue mosaic', (.12, .17, .45), .5)
YELLOW = mat('Yellow mosaic', (.55, .44, .13), .5)
BRICK = mat('Red-brown clinker', (.115, .052, .04), .9)
SEAM = mat('Clinker courses', (.065, .032, .027), .95)
GLASS = mat('Dark glass', (.03, .045, .05), .12, .4)
FRAME = mat('Dark window frames', (.09, .10, .10), .5, .4)
EDGE = mat('White roof edge', (.62, .64, .64), .6)
SOFFIT = mat('Grey canopy underside', (.33, .35, .35), .8)
GRAVEL = mat('Gravel roofs', (.24, .225, .195), .97)
TEAL = mat('Teal doors', (.09, .23, .22), .5)
SKYBLUE = mat('Blue steel frames', (.12, .33, .52), .5, .2)
RENDER = mat('White congress centre', (.63, .64, .67), .8)
LEAD = mat('Dark sheet roof', (.07, .085, .08), .6, .3)
LANTERN = mat('Lantern glazing', (.10, .19, .19), .15, .4)
SIGN = mat('Metal letters', (.66, .67, .67), .4, .5)
ART = mat('White relief', (.62, .62, .58), .8)

# OSM ways 9720623, 25342665, 135904973, 135904974, 353900928 to 353900933 and 1392633972, © OpenStreetMap
# contributors (ODbL), metres east/north of 48.77923, 9.1695.
BEETHOVEN = turned([(23.7, -11.3), (30.0, -7.9), (38.9, -2.8), (46.3, 2.3), (35.9, 20.4), (34.7, 23.2), (31.6, 22.4), (29.4, 22.0), (26.7, 21.7),
    (24.0, 21.8), (21.6, 22.0), (19.1, 22.4), (16.2, 23.3), (13.6, 24.2), (11.6, 25.3), (9.8, 26.3), (7.9, 27.7), (6.3, 29.0), (4.7, 30.5),
    (3.1, 32.1), (-6.5, 28.3), (-8.2, 27.4), (-10.1, 26.3), (-12.1, 24.8), (-14.3, 22.9), (-16.3, 20.9), (-17.8, 19.2), (-19.3, 17.2),
    (-20.4, 15.3), (-21.2, 13.5), (-22.0, 11.4), (-22.7, 9.2), (-23.2, 6.6), (-23.3, 4.1), (-23.2, 1.6), (-22.8, -.4), (-22.1, -2.7),
    (-21.3, -4.9), (-20.2, -6.9), (-18.8, -9.0), (-16.8, -11.2), (-14.9, -12.9), (-13.0, -14.1), (-10.5, -15.3), (-7.6, -16.5),
    (-5.9, -17.0), (-3.8, -17.4), (-.6, -17.8), (2.4, -17.9), (5.2, -17.6), (7.3, -17.2), (9.7, -16.7), (11.8, -16.1), (15.6, -14.9), (18.5, -13.7)])
MOZART = turned([(-22.2, -56.5), (-20.7, -45.0), (-19.3, -31.8), (-29.2, -27.2), (-37.4, -22.5), (-41.1, -26.1), (-55.1, -40.9), (-44.3, -60.0)])
SILCHER = turned([(-56.1, 2.8), (-37.2, 12.6), (-44.8, 27.5), (-67.1, 17.5), (-59.3, 1.2)])
FOYER = turned([(-41.1, -26.1), (-54.7, .4), (-56.1, 2.8), (-37.2, 12.6), (-41.1, 20.3), (-37.5, 22.3), (-24.1, 29.2), (-19.2, 31.8), (-11.5, 35.5),
    (-6.5, 28.3), (18.5, -13.7), (23.7, -11.3), (28.1, -22.3), (22.3, -25.0), (23.4, -26.8), (21.2, -28.0), (6.9, -35.0), (3.1, -34.4),
    (-11.9, -42.2), (-16.6, -44.7), (-19.4, -46.1), (-20.7, -45.0), (-19.3, -31.8), (-29.2, -27.2), (-37.4, -22.5)])
DEEP = -8


def cut(poly, u0, u1, z0, z1):
    "part of a stone inside the wall"
    for axis, sign, limit in ((0, 1, u0), (0, -1, -u1), (1, 1, z0), (1, -1, -z1)):
        out = []
        for a, b in zip(poly, poly[1:] + poly[:1]):
            da, db = sign * a[axis] - limit, sign * b[axis] - limit
            if da >= 0:
                out.append(a)
            if da * db < 0:
                t = da / (da - db)
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        poly = out
    return poly


T0 = 265.0
XS = list(range(-100, 101, 20))
DATA = '''266.8 267.1 267.5 267.9 268.3 268.5 268.6 268.7 269.0 269.5 269.9
266.3 266.5 266.8 267.1 267.3 267.3 267.1 267.0 267.2 267.6 267.9
266.0 266.1 266.2 266.2 266.2 265.9 265.5 265.1 265.1 265.3 265.6
265.7 265.7 265.7 265.6 265.3 264.8 264.1 263.5 263.3 263.3 263.5
265.6 265.5 265.4 265.1 264.7 264.1 263.2 262.5 262.1 261.9 261.9
265.6 265.6 265.3 264.9 264.4 263.7 262.9 262.0 261.4 261.0 260.7
265.8 265.7 265.4 265.0 264.4 263.7 262.9 262.1 261.3 260.5 259.9
266.0 265.9 265.6 265.1 264.5 263.8 263.1 262.2 261.3 260.2 259.2
266.2 266.0 265.6 265.1 264.4 263.7 263.1 262.2 261.2 259.9 258.7
266.1 266.0 265.6 264.9 264.2 263.6 262.9 262.1 261.0 259.6 258.4
265.9 265.9 265.4 264.7 263.9 263.2 262.6 261.8 260.8 259.5 258.3'''
ROWS = [[float(z) - T0 for z in r.split()] for r in DATA.splitlines()]


def terrain(x, y):
    "ground height from the 20 m grid"
    i, j = (min(max(v / 20 + 5, 0), 9.999) for v in (x, y))
    a, b, u, v = int(i), int(j), i % 1, j % 1
    return (ROWS[b][a] * (1 - u) + ROWS[b][a + 1] * u) * (1 - v) + (ROWS[b + 1][a] * (1 - u) + ROWS[b + 1][a + 1] * u) * v


def buried(w, part):
    "cut a slab along a straight line just below the ground"
    foot = w.p(0, 0), w.p(w.L, 0)
    a, b = (terrain(q[0], q[1]) - .6 for q in foot)
    over = lambda q: q[1] - a - (b - a) * q[0] / w.L
    out = []
    for q, r in zip(part, part[1:] + part[:1]):
        f, g = over(q), over(r)
        if f >= 0:
            out.append(q)
        if f * g < 0:
            out.append((q[0] + (r[0] - q[0]) * f / (f - g), q[1] + (r[1] - q[1]) * f / (f - g)))
    return out


def stones(w, u0, u1, z0, z1, angle, palette, seed, size=1.15):
    "irregular slabs laid in slanting courses on pale mortar"
    c, s = math.cos(angle), math.sin(angle)
    reach = w.L + z1
    y, row = -reach, 0
    while y < reach:
        h = size * (.55 + .75 * pick(row, seed, 2))
        x, k = -reach + pick(row, seed) * size, 0
        while x < reach:
            l = size * (.7 + 1.7 * pick(row, k, seed))
            lean = (pick(k, row, seed, 7) - .5) * .5
            quad = [(x + .035, y + .035), (x + l - .035, y + .035), (x + l - .035 + lean, y + h - .035), (x + .035 + lean, y + h - .035)]
            mid = (x + l / 2) * c - (y + h / 2) * s, (x + l / 2) * s + (y + h / 2) * c
            if u0 - 3 < mid[0] < u1 + 3 and z0 - 3 < mid[1] < z1 + 3:
                part = buried(w, cut([(a * c - b * s, a * s + b * c) for a, b in quad], u0, u1, z0, z1))
                if len(part) > 2:
                    q = pick(row, k, seed, 3)
                    face(w.g, palette[int(q * len(palette))], *[w.p(a, b, .03) for a, b in part])
            x += l
            k += 1
        y += h
        row += 1


def bars(w, u0, u1, z0, z1, wide, o=.02, rows=()):
    w.face(GLASS, u0, u1, z0, z1, o)
    n = max(1, round((u1 - u0) / wide))
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        w.box(FRAME, max(u0, u - .05), min(u1, u + .05), z0, z1, o, o + .1)
    for z in (z0 + .05, z1 - .05, *rows):
        w.box(FRAME, u0, u1, z - .05, z + .05, o, o + .09)


# ---- Beethovensaal: the curved concrete hall ---------------------------------------------------------------------------------
G, TOP = 'Beethovensaal', 14.6
mid = sum((V(p) for p in BEETHOVEN), V((0, 0))) / len(BEETHOVEN)
for i, w in enumerate(walls(G, BEETHOVEN)):
    w.face(CONCRETE, 0, w.L, DEEP, TOP)
    straight = w.L > 6
    n = max(1, round(w.L / 1.25))
    for k in range(n):                                   # shuttering joints and paler strips
        u = w.L * k / n
        w.face(GROOVE, u, u + .05, -4, TOP, .015)
        if pick(i, k) < .22:
            z = 6 + 6 * pick(k, i, 2)
            w.face(PALE, u + .1, u + min(.5, w.L / n), z, min(TOP, z + 2.6), .02)
    for z in (4.6, 7.2, 9.8, 12.4):
        w.face(GROOVE, 0, w.L, z, z + .05, .016)
    # mosaic band leaning outwards below the roof edge
    lean = [w.p(0, TOP), w.p(w.L, TOP), w.p(w.L, TOP + 1.1, -.45), w.p(0, TOP + 1.1, -.45)]
    face(G, MORTAR, *lean)
    m = max(1, round(w.L / .8))
    for k in range(m):
        a, b = (k + .06) / m, (k + .94) / m
        q = pick(i, k, 9)
        p = [V(w.p(w.L * u, TOP + 1.1 * t, -.45 * t + .02)) for u, t in ((a, .06), (b, .06), (b, .94), (a, .94))]
        face(G, (LIGHT, PALE, SLATE, OCHRE, LIGHT, BLUE)[int(q * 6)], *p)
    if straight and w.n.x > .5:                          # rows of small square windows on the street side
        for r in range(9):
            for k in range(int(w.L / 1.5)):
                if pick(r, k, 4) < .8:
                    u = .8 + 1.5 * k + (r % 2) * .4
                    if u + .5 < w.L:
                        w.face(GLASS, u, u + .5, 1.0 + 1.35 * r, 1.5 + 1.35 * r, .02)
hollow = [w for w in walls(G, BEETHOVEN) if w.n.y > .6 and w.a.x > 3]
for i, w in enumerate(hollow):                           # scattered blocks on the hollow wall, rising to one side
    for r in range(8):
        for k in range(int(w.L / .7)):
            u = .3 + .7 * k
            level = 3.0 + 9 * (1 - i / len(hollow))
            if abs(3 + 1.2 * r - level) < 2.4 and pick(i, k, r, 6) < .45 and u + .3 < w.L:
                w.box(NIGHT, u, u + .22, 3 + 1.2 * r, 3.2 + 1.2 * r, 0, .25)
inner = [tuple(V(p) + (mid - V(p)).normalized() * .45) for p in BEETHOVEN]
flat(G, GRAVEL, BEETHOVEN, TOP + .6)
for w in walls(G, inner[::-1]):
    w.face(EDGE, 0, w.L, TOP + .6, TOP + 1.1)
for x, y in ((-8, 6), (6, -4), (14, 9), (0, 16), (26, 6)):
    for w in walls(G, turned([(x, y), (x + 3, y + 1), (x + 2.5, y + 2.6), (x - .5, y + 1.6)])):
        w.face(EDGE, 0, w.L, TOP + .6, TOP + 1.5)
    flat(G, LANTERN, turned([(x, y), (x + 3, y + 1), (x + 2.5, y + 2.6), (x - .5, y + 1.6)]), TOP + 1.5)

# ---- Mozartsaal: five-sided hall clad in stone mosaic ---------------------------------------------------------------------------
G, H = 'Mozartsaal', 12.0
LOOKS = {'west': (.42, (LIGHT, LIGHT, SLATE, SLATE, LIGHT, SLATE, OCHRE, LIGHT)), 'south': (.05, (NIGHT, NIGHT, SLATE, OCHRE, WINE, NIGHT, SLATE, OCHRE)),
         'east': (0, (LIGHT, LIGHT, SLATE, LIGHT, LIGHT, OCHRE, YELLOW, LIGHT)), 'north': (-.3, (SLATE, LIGHT, SLATE, NIGHT))}
ring = MOZART
for i, w in enumerate(walls(G, ring)):
    w.face(MORTAR, 0, w.L, DEEP, H)
    side = 'west' if w.n.x < -.5 and w.n.y > -.2 else 'south' if w.n.y < -.4 or w.n.x < -.5 else 'east' if w.n.x > .6 else 'north'
    angle, palette = LOOKS[side]
    stones(w, .04, w.L - .04, -3.5, H - .03, angle, palette, 11 + i)
    lean = lambda u, t, o=0: w.p(u, H + 1.0 * t, -.55 * t + o)
    face(G, MORTAR, lean(0, 0), lean(w.L, 0), lean(w.L, 1), lean(0, 1))
    n = max(1, round(w.L / 1.1))
    for k in range(n):
        a, b = w.L * (k + .04) / n, w.L * (k + .96) / n
        face(G, palette[int(pick(i, k, 8) * len(palette))], lean(a, .05, .02), lean(b, .05, .02), lean(b, .95, .02), lean(a, .95, .02))
    if side == 'east' and w.L > 9:                        # blue and yellow picture by Blasius Spreng
        for k in range(46):
            u, z = w.L * (.32 + .62 * pick(k, i, 1)), 2.2 + 9 * pick(k, i, 2)
            a, b = .25 + .7 * pick(k, 3), .25 + 1.1 * pick(k, 4)
            w.face((BLUE, YELLOW, BLUE, WINE, MORTAR)[k % 5], u, min(w.L - .1, u + a), z, min(H - .1, z + b), .045 + .0004 * k)
        w.face(WINE, w.L * .36, w.L * .36 + .9, 0, H - 3, .075)
    if w.L > 17:
        m = w.L * (.62 if side == 'west' else .2)
        w.box(FRAME, m, m + 1.8, 0, 2.7, 0, .09)
        w.face(TEAL if side == 'west' else NIGHT, m + .1, m + 1.7, .05, 2.6, .1)
    if side == 'west':                                    # upright blue mosaic strip by the corner
        for k in range(20):
            w.face(BLUE if k % 3 else ART, 1.6 + .25 * (k % 2), 2.3 + .2 * (k % 2), .3 + .57 * k, .8 + .57 * k, .06)
flat(G, GRAVEL, ring, H + .7)
centre = sum((V(p) for p in ring), V((0, 0))) / len(ring)
for w in walls(G, [tuple(V(p) + (centre - V(p)).normalized() * .6) for p in ring][::-1]):
    w.face(EDGE, 0, w.L, H + .7, H + 1.0)

# ---- Silchersaal: brick hall with a white relief -----------------------------------------------------------------------------------
G = 'Silchersaal'
for i, w in enumerate(walls(G, SILCHER)):
    w.face(BRICK, 0, w.L, DEEP, 6.6)
    for k in range(18):
        w.face(SEAM, 0, w.L, .3 + .35 * k, .34 + .35 * k, .012)
    w.box(EDGE, -.15, w.L + .15, 6.6, 6.95, -.4, .3)
    if w.n.x < -.5 and w.L > 9:
        w.box(ART, w.L * .5 - 1, w.L * .5 + 1, 2.0, 5.4, 0, .12)
        for k in range(9):
            u, z = w.L * .5 - .9 + 1.2 * pick(k, 5), 2.2 + .33 * k
            w.box(NIGHT, u, u + .6, z, z + .14, .12, .16)
flat(G, GRAVEL, SILCHER, 6.75)

# ---- foyers between the halls ---------------------------------------------------------------------------------------------------------
G, F = 'Foyers', 5.4
halls = [[V(p) for p in h] for h in (BEETHOVEN, MOZART, SILCHER)]
touching = lambda a, b: any(all(min((q - p).length for q in h) < .2 for p in (a, b)) for h in halls)
for w in walls(G, FOYER):
    a, b = w.a, w.a + w.d * w.L
    if touching(a, b) or (w.L > 40):
        continue
    w.face(BRICK, 0, w.L, DEEP, F)
    for k in range(14):
        w.face(SEAM, 0, w.L, .3 + .35 * k, .34 + .35 * k, .012)
    entrance = w.n.x < -.6 and w.L > 25
    south = w.n.y < -.6 and w.L > 10
    w.box(EDGE, -.1, w.L + .1, F, F + .3, -.4, 1.6 if south else .3)
    if entrance:
        for k in range(3):                               # three groups of doors
            u = 6.2 + 6.6 * k
            bars(w, u, u + 5.8, .1, 3.9, .97, .03, (2.5,))
            w.face(SIGN, u + 1.6, u + 4.2, 2.8, 3.3, .16)
        bars(w, 1.0, 5.4, .1, 2.6, 1.1, .03)
        for u in (1.1, 2.2, 3.3, 4.4):
            w.face(TEAL, u + .08, u + .95, .2, 2.5, .06)
    elif south:                                           # restaurant front with two rows of windows
        bars(w, .6, w.L * .72, .2, 3.0, 1.9, .03)
        bars(w, .6, w.L * .72, 3.4, 4.9, 1.9, .03)
        w.box(SOFFIT, .2, w.L * .74, 3.05, 3.25, 0, 1.0)
    elif w.L > 7:
        bars(w, 1, w.L - 1, 2.2, 4.4, 1.6, .03)
flat(G, GRAVEL, FOYER, F + .15)
west_front, sign = sorted((w for w in walls(G, FOYER) if w.n.y < -.6 and w.L > 10 and w.a.y < -30), key=lambda w: w.a.x)
letters(G, SIGN, 'LIEDERHALLE', 1.5, lambda x, y: sign.p(sign.L * .52 + x, F + 1.15 + y, 1.45), 1.05)
sign2 = west_front
letters(G, SIGN, 'KULTUR- UND', .75, lambda x, y: sign2.p(sign2.L * .6 + x, F + 1.5 + y, 1.45), 1.05)
letters(G, SIGN, 'KONGRESSZENTRUM', .75, lambda x, y: sign2.p(sign2.L * .6 + x, F + .7 + y, 1.45), 1.05)
for s, half, tall in ((sign, 6.5, 1.0), (sign2, 5, 1.6)):
    c = s.L * (.52 if s is sign else .6)
    for z in (F + .45, F + tall):
        s.box(FRAME, c - half, c + half, z - .03, z + .03, 1.36, 1.41)
# sweeping canopy over the west entrance
C = 'Entrance canopy'
top = [(-41.4, -25.6, 4.2), (-50.5, -19.6, 4.5), (-59.0, -13.3, 5.0), (-60.9, -11.4, 5.15), (-60.6, -9.6, 5.2), (-55.4, .8, 5.0)]
flatz = lambda d: [(x, y, z + d) for x, y, z in top]
face(C, GRAVEL, *(flatz(.35) if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(top, top[1:] + top[:1])) > 0 else flatz(.35)[::-1]))
up = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(top, top[1:] + top[:1])) > 0
face(C, SOFFIT, *(flatz(0)[::-1] if up else flatz(0)))
m = V((-52, -11, 4.8))
for a, b in zip(top, top[1:] + top[:1]):
    outward(C, EDGE, m, a, b, (b[0], b[1], b[2] + .35), (a[0], a[1], a[2] + .35))
for x, y, z in ((-49.5, -18.8, 4.5), (-57.4, -12.4, 4.95), (-56.6, -5.0, 5.0)):
    beam(C, EDGE, (x, y, -1), (x, y, z), .2, .3)

# ---- glazed restaurant pavilion towards the street ----------------------------------------------------------------------------------------
G = 'Pavilion'
PAV = turned([(38.9, -2.8), (30.0, -7.9), (32.4, -12.6), (39.6, -8.8), (43.4, -15.6), (58.7, -10.9), (56.3, -3.2), (48.7, -5.7), (42.1, -8.6)])
for w in walls(G, PAV):
    w.face(CONCRETE, 0, w.L, DEEP, -.6)
    bars(w, 0, w.L, -.6, 4.6, 1.25, 0, (1.0, 2.6))
    w.box(EDGE, 0, w.L, 4.6, 4.95, -.3, .25)
flat(G, GRAVEL, PAV, 4.8)

# ---- congress centre of 1991 with the Hegelsaal ---------------------------------------------------------------------------------------------
K, E = 'Congress centre', 9.6
KKL = turned([(-68.2, 79.6), (-72.8, 73.5), (-68.7, 68.8), (-60.0, 51.2), (-46.7, 44.9), (-44.4, 40.0), (-12.8, 54.1), (-5.6, 55.5), (-4.5, 61.8),
    (-4.5, 75.6), (.1, 85.4), (-10.5, 91.3), (-15.1, 88.8), (-24.0, 89.4), (-47.5, 115.7), (-55.8, 111.3), (-62.4, 112.0), (-79.2, 111.2),
    (-86.2, 96.2), (-79.5, 91.4), (-80.6, 89.3)])
for i, w in enumerate(walls(K, KKL)):
    w.face(SOFFIT, 0, w.L, DEEP, 2.4)
    w.box(RENDER, 0, w.L, 2.4, E, -.3, .35)
    w.box(EDGE, 0, w.L, E, E + .3, -.3, .4)
    if w.L > 5:
        bars(w, .8, w.L - .8, -1.4, 2.2, 1.8, .03)
    if w.L > 12 and w.n.y < .3:                           # groups of windows on the south front
        for k in range(int((w.L - 6) / 2.6)):
            if k % 4 != 3:
                for z in (3.9, 6.6):
                    w.box(FRAME, 3 + 2.6 * k, 4.3 + 2.6 * k, z, z + 1.7, .35, .4)
                    w.face(GLASS, 3.12 + 2.6 * k, 4.18 + 2.6 * k, z + .1, z + 1.6, .42)
flat(K, GRAVEL, KKL, E + .1)
HALL = [V(p) for p in turned([(-38.6, 52.5), (-24.2, 64.3), (-24.5, 82.8), (-39.2, 94.2), (-57.2, 89.8), (-65.0, 73.0), (-56.7, 56.4)])]
hub = sum(HALL, V((0, 0))) / len(HALL)
level = lambda t, z: [(*(hub + (p - hub) * t), z) for p in HALL]
steps = [(1.12, E, LANTERN), (1.0, E + 1.5, RENDER), (1.0, E + 2.4, LEAD), (.5, E + 6.2, FRAME), (.47, E + 6.6, LANTERN), (.24, E + 10.4, LEAD), (.24, E + 10.9, LEAD)]
for (t0, z0, m), (t1, z1, _) in zip(steps, steps[1:]):
    a, b = level(t0, z0), level(t1, z1)
    for i in range(len(a)):
        j = (i + 1) % len(a)
        outward(K, m, (*hub, z0 - 6), a[i], a[j], b[j], b[i])
        if m in (LANTERN, LEAD) and z1 - z0 > 1:
            n = 9 if m is LANTERN else 6
            for k in range(n + 1):
                beam(K, FRAME if m is LANTERN else NIGHT, V(a[i]).lerp(V(a[j]), k / n), V(b[i]).lerp(V(b[j]), k / n), .1, .1)
            for t in ((.25, .5, .75) if m is LANTERN else ()):
                beam(K, FRAME, V(a[i]).lerp(V(b[i]), t), V(a[j]).lerp(V(b[j]), t), .1, .1)
face(K, LEAD, *level(.24, E + 10.9))
porch = turned([(-6, 59.5), (4.6, 58.6), (8.2, 81.4), (-3, 83)])
for w in walls(K, porch):
    w.face(EDGE, 0, w.L, 1.9, 2.4)
flat(K, LANTERN, porch, 2.4)
face(K, SOFFIT, *[(*p, 1.9) for p in porch[::-1]])
for x, y in ((3.6, 60), (5.2, 70), (6.8, 80)):
    beam(K, FRAME, (x, y, -5), (x, y, 5.2), .22)
    beam(K, FRAME, (x, y, 5.1), (-3, y + .5, 2.5), .1)

# ---- covered walk with its blue frames on the north-east side ----------------------------------------------------------------------------------
N = 'Covered walk'
outer = [(50.8, 41.4), (44.4, 33.2 + 5.6), (38.0, 36.2), (31.6, 34.0), (24.6, 34.6), (17.9, 37.2), (12.6, 41.2), (11.1, 47.0)]
inside = [(52.1, 37.0), (44.4, 33.2), (38.0, 30.9), (31.6, 30.0), (24.6, 30.4), (17.9, 32.7), (12.6, 37.0), (7.4, 45.1)]
for i in range(len(outer) - 1):
    q = turned([outer[i], outer[i + 1], inside[i + 1], inside[i]])
    flat(N, GRAVEL, q, .75)
    face(N, SOFFIT, *[(*p, .5) for p in q[::-1]])
    for w in walls(N, q):
        w.face(FRAME, 0, w.L, .5, .75)
for (a, b), (c, d) in zip(outer, inside):
    foot, head = V((a, b, -7)), V((a, b, 2.6))
    beam(N, SKYBLUE, foot, head, .2)
    beam(N, SKYBLUE, (a, b, 2.5), (c, d, 1.6), .12)
    beam(N, SKYBLUE, (a, b, 1.5), (c, d, 1.5), .12)
    beam(N, SKYBLUE, (c, d, 1.6), (c, d, .7), .1)
    beam(N, SKYBLUE, (a, b, 1.5), ((a + c) / 2, (b + d) / 2, 2.05), .08)

settle(XS, XS, ROWS)
finish('liederhalle', '48.77923, 9.1695; x east, y north, z = 0 at 265.0 m above sea level',
       'Outlines © OpenStreetMap contributors (ODbL); heights, façades and mosaics after photographs',
       (('1 From Berliner Platz', (-98, -62, 7), (-35, -18, 4), 26), ('2 Mozartsaal from the track', (-22, -88, 5), (-22, -40, 5), 24),
        ('3 South front', (45, -62, 5), (0, -25, 5), 28), ('4 From above', (-70, -120, 85), (-15, 15, 0), 28),
        ('5 From the north-east', (85, 75, 20), (10, 15, 4), 28), ('6 West entrance', (-85, -14, 2.2), (-45, -8, 5), 24)),
       ground=(.27, .26, .24), sun=(46, -150 + 90), relief=(XS, XS, ROWS))

"""Build the Neues Schloss from its OpenStreetMap outline; heights and façades follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, settle, arcade, arch, beam, face, finish, flat, hip, mat, pick, start, turning, walls

start('Neues Schloss')

STONE = mat('Weathered yellow sandstone', (.36, .27, .155), .9)
TRIM = mat('Pale sandstone trim', (.45, .35, .215), .85)
PLASTER = mat('Apricot plaster', (.63, .35, .19), .9)
JOINT = mat('Shaded joints', (.20, .15, .09), .95)
SLATE = mat('Slate mansard roofs', (.075, .08, .09), .65)
COPPER = mat('Green copper', (.17, .29, .24), .7, .2)
GLASS = mat('Window glass', (.07, .10, .13), .1, .3)
WHITE = mat('White window frames', (.76, .75, .71), .6)
IRON = mat('Dark ironwork', (.04, .045, .045), .5, .5)
FIGURE = mat('Stone figures', (.27, .215, .14), .95)

# OSM way 246115202, © OpenStreetMap contributors (ODbL), east/north of 48.7775, 9.18, turned onto the palace's own
# axes: t runs from the courtyard to the garden, s along the garden front. The plan is symmetrical about s = 0.
O, T, N = V((152.8, 44.85)), V((.911, -.412)), V((.412, .911))
P = lambda t, s: tuple(O + T * t + N * s)
EAVES, BREAK, STRING = 14.0, 17.9, 6.6      # main cornice, top of the steep slates or of the third floor, string course

# Corner, then how the side after it is built: M steep slates with dormers, H a full third floor; r pilasters and bare
# stone towards the courtyard and the city, p plaster panels towards the garden; the number of windows.
HALF = [((0, 7.1), 'Hp', 5), ((0, 31.6), 'Mp', 0), ((-3.7, 31.6), 'Mp', 5), ((-3.7, 53.8), 'Mp', 0), ((0, 53.8), 'Mp', 6),
        ((0, 83.5), 'Mp', 5), ((-19, 83.5), 'Mp', 4), ((-19, 64), 'Hp', 6), ((-47, 64), 'Hp', 1), ((-47, 70), 'Hp', 3),
        ((-62.5, 70), 'Hp', 1), ((-62.5, 64), 'Hp', 2), ((-70, 64), 'Mp', 5), ((-91, 64), 'Mp', 4), ((-91, 83.4), 'Mp', 4),
        ((-109.8, 83.4), 'Mr', 2), ((-109.8, 72.4), 'Hr', 0), ((-110.6, 72.4), 'Hr', 3), ((-110.6, 55.4), 'Hr', 0),
        ((-109.8, 55.4), 'Mr', 2), ((-109.8, 44.4), 'Mr', 9), ((-70, 44.4), 'Hr', 11), ((-22, 44.4), 'Hr', 0),
        ((-19.1, 41.5), 'Hr', 7), ((-19.1, 10.1), 'Hr', 0), ((-20.4, 7.6), 'Hr', 0), ((-22.5, 7), 'Hr', 3)]
corners, sides = [], []
for (c, style, n) in HALF:
    corners.append(c)
    sides.append((style, n))
for k in range(len(HALF) - 1, -1, -1):                # mirrored half; a side belongs to the corner before it
    (t, s) = HALF[k][0]
    corners.append((t, -s))
    sides.append((HALF[k - 1][1], HALF[k - 1][2]) if k else ('Hp', 0))
garden = [((10.7, -7.1), 'Hp', 3), ((10.7, 7.1), 'Hp', 2)]
sides[-1] = ('Hp', 2)
for c, style, n in garden:
    corners.append(c)
    sides.append((style, n))
ring = [P(*c) for c in corners]
count = len(ring)
G = 'Façades'


def strip(w, m, u0, u1, z0, z1, o):
    "flat pilaster: front and both returns"
    w.face(m, u0, u1, z0, z1, o)
    face(w.g, m, w.p(u0, z0), w.p(u0, z0, o), w.p(u0, z1, o), w.p(u0, z1))
    face(w.g, m, w.p(u1, z0, o), w.p(u1, z0), w.p(u1, z1), w.p(u1, z1, o))


def window(w, u, z0, spring, half, o=0, door=False):
    "arched window with stone surround, keystone and white bars"
    arch(w, TRIM, u, half + .24, z0 - .1, spring, o + .07, 6)
    arch(w, WHITE, u, half, z0, spring, o + .1, 6)
    for s in (-1, 1):
        w.face(GLASS, u + s * half / 2 - half * .4, u + s * half / 2 + half * .4, z0 + .12, spring - .62, o + .12)
        w.face(GLASS, u + s * half / 2 - half * .4, u + s * half / 2 + half * .4, spring - .5, spring + half * .45, o + .12)
    w.box(FIGURE, u - .32, u + .32, spring + half + .1, spring + half + .55, o, o + .2)
    if not door:
        strip(w, TRIM, u - half - .3, u + half + .3, z0 - .28, z0 - .08, o + .18)


def third(w, u):
    w.face(TRIM, u - .85, u + .85, EAVES + 1.0, EAVES + 3.1, .06)
    w.face(WHITE, u - .62, u + .62, EAVES + 1.2, EAVES + 2.9, .09)
    for s in (-.3, .3):
        w.face(GLASS, u + s - .25, u + s + .25, EAVES + 1.3, EAVES + 2.8, .11)


def dormer(w, u):
    w.box(TRIM, u - .72, u + .72, EAVES + .7, EAVES + 2.75, -1.6, -.2)
    for m, half, o in ((TRIM, .72, -.2), (WHITE, .5, -.17)):
        arch(w, m, u, half, EAVES + .9, EAVES + 2.45, o, 6)
    for k in range(5):                                # rounded lead cover
        a, b = math.pi * k / 5, math.pi * (k + 1) / 5
        q = [w.p(u - .85 * math.cos(c), EAVES + 2.5 + .75 * math.sin(c), o) for c, o in ((a, -.1), (b, -.1), (b, -1.6), (a, -1.6))]
        face(w.g, SLATE, *q)
    arch(w, TRIM, u, .72, EAVES + 2.4, EAVES + 2.45, -.19, 6)
    for s in (-.23, .23):
        w.face(GLASS, u + s - .19, u + s + .19, EAVES + 1.0, EAVES + 2.65, -.14)


def figure(x, y, z, k=1.0):
    turning('Figures', FIGURE, x, y, [(.5 * k, z), (.42 * k, z + .3 * k), (.26 * k, z + 1.1 * k), (.42 * k, z + 1.75 * k),
                                      (.13 * k, z + 2.0 * k), (.2 * k, z + 2.25 * k), (.02, z + 2.5 * k)], 7)
    beam('Figures', FIGURE, (x, y, z + 1.7 * k), (x + N.x * .75 * k, y + N.y * .75 * k, z + (1.2 + pick(x, y)) * k), .17 * k)


def parapet(w, u0, u1, n):
    w.box(TRIM, u0, u1, BREAK - .1, BREAK + .25, -.4, .45)
    w.box(STONE, u0, u1, BREAK + .25, BREAK + 1.6, -.45, 0)
    w.box(TRIM, u0, u1, BREAK + 1.6, BREAK + 1.8, -.5, .1)
    for k in range(n):
        u, h = u0 + (u1 - u0) * (k + .5) / n, min(1.1, (u1 - u0) / n * .3)
        w.face(JOINT, u - h, u + h, BREAK + .45, BREAK + 1.5, .02)
        for i in range(5):
            c = u - h + 2 * h * (i + .5) / 5
            w.face(TRIM, c - h * .11, c + h * .11, BREAK + .45, BREAK + 1.5, .05)


def shifted(i):
    "corner i at the top of the steep slates, seen from the side before and the side after it"
    before, after = W[i - 1], W[i]
    a, b = (1.5 if sides[j][0][0] == 'M' else 0 for j in (i - 1, i))
    v = V(ring[i])
    det = before.n.x * after.n.y - before.n.y * after.n.x
    if abs(det) < .05:
        return v - before.n * a, v - after.n * b
    x = (-a * after.n.y + b * before.n.y) / det
    y = (-b * before.n.x + a * after.n.x) / det
    return (v + V((x, y)),) * 2


W = [Wall(G, ring[i], ring[(i + 1) % count]) for i in range(count)]
tops = [shifted(i) for i in range(count)]
for i, w in enumerate(W):
    (style, n), L = sides[i], w.L
    high, rich = style[0] == 'H', style[1] == 'r'
    w.face(STONE, -.12, L + .12, -6, .9, .12)
    w.shelf(STONE, -.12, L + .12, .9, 0, .12, up=True)
    w.face(STONE if rich else PLASTER, 0, L, .9, EAVES)
    for z0, z1, o in ((STRING - .1, STRING + .3, .28), (EAVES - .75, EAVES - .55, .1), (EAVES - .3, EAVES, .55)):
        w.box(TRIM, -o * .8, L + o * .8, z0, z1, 0, o)
    if L > 3:
        for u, s in ((.05, 1), (L - .05, -1)):       # corner piers with their joints
            a, b = sorted((u, u + s * .95))
            for z0, z1 in ((.9, STRING - .1), (STRING + .3, EAVES - .75)):
                strip(w, STONE, a, b, z0, z1, .1)
            for k in range(9):
                w.face(JOINT, a, b, 1.6 + k * .62, 1.65 + k * .62, .115)
    pitch = L / n if n else 0
    for k in range(n):
        u = pitch * (k + .5)
        window(w, u, 1.25, 4.35, .68)
        window(w, u, STRING + .75, STRING + 4.7, .72)
        w.box(IRON, u - .85, u + .85, STRING + .6, STRING + 1.35, .14, .3) if rich else None
        if not rich:                                  # stone frames between plaster fields
            for s in (-1, 1):
                w.face(TRIM, u + s * pitch * .4 - .14, u + s * pitch * .4 + .14, .9, EAVES - .75, .04)
        if k and rich:                                # paired pilasters
            for s in (-.42, .42):
                x = pitch * k + s
                strip(w, TRIM, x - .24, x + .24, STRING + .3, EAVES - .75, .16)
                strip(w, FIGURE, x - .3, x + .3, EAVES - 1.2, EAVES - .8, .24)
                strip(w, STONE, x - .3, x + .3, .9, STRING - .1, .1)
        if high:
            third(w, u)
            if k and rich:
                strip(w, TRIM, pitch * k - .5, pitch * k + .5, EAVES + .1, BREAK - .1, .12)
        else:
            dormer(w, u)
            if k % 2:
                w.box(TRIM, u - pitch / 2 - .45, u - pitch / 2 + .45, BREAK + .1, BREAK + 1.5, -4.2, -2.4)
                arch(w, GLASS, u - pitch / 2, .27, BREAK + .75, BREAK + .85, -2.37, 8)
    a, b = tops[i][1], tops[(i + 1) % count][0]
    up = lambda p, z: (p[0], p[1], z)
    if high:
        w.face(STONE if rich else PLASTER, 0, L, EAVES, BREAK)
        parapet(w, 0, L, n)
        for u, before in ((0, True), (L, False)):     # end of a third floor above lower neighbours
            j = i if before else (i + 1) % count
            other = sides[i - 1 if before else j][0][0]
            if other == 'M':
                q = [w.p(u, EAVES), w.p(u, BREAK), w.p(u, BREAK, -1.6)]
                face(G, STONE, *(q if before else q[::-1]))
        if rich and n > 2 and L < 60:
            for k in range(0, n + 1, 1 if n < 5 else 2):
                x, y, _ = w.p(pitch * k + (.5 if k == 0 else -.5 if k == n else 0), 0, -.2)
                figure(x, y, BREAK + 1.8)
    else:
        face(G, SLATE, w.p(0, EAVES), w.p(L, EAVES), up(b, BREAK), up(a, BREAK))
        if (V(b) - V(a)).length > .5:
            beam(G, COPPER, up(a, BREAK), up(b, BREAK), .3, .2)

G = 'Roofs'
flat(G, SLATE, [tuple(q) for pair in tops for q in (pair if (pair[0] - pair[1]).length > .01 else pair[:1])], BREAK)


def roof(t0, t1, s0, s1, rise=.4):
    hip(G, SLATE, [P(t0, s0), P(t1, s0), P(t1, s1), P(t0, s1)], BREAK, BREAK + min(t1 - t0, s1 - s0) / 2 * rise)


roof(-17.4, -1.6, -31, 31, .46)
roof(-17.4, -5.3, -75, 75, .6)
for k in (-1, 1):
    side = lambda a, b: sorted((k * a, k * b))
    roof(-17.4, -1.6, *side(55.4, 81.9), .46)
    roof(-108.3, -8, *side(46, 62.4), .45)
    roof(-108.3, -92.5, *side(46, 81.8), .47)
    roof(-61.5, -48, *side(50, 69), .45)
roof(-8, 9.7, -6.1, 6.1, .6)

# --- middle of the courtyard front: pediment, square dome and columned porch ----------------------------
G = 'Centre'
w = Wall(G, P(-22.5, 7), P(-22.5, -7))
mid = w.L / 2


def pediment(w, half, z, rise, o0, o1):
    a, b, c = w.p(mid - half, z, o1), w.p(mid + half, z, o1), w.p(mid, z + rise, o1)
    face(w.g, STONE, a, b, c)
    for i in range(-3, 4):
        h = rise * (.72 - abs(i) * .17)
        w.box(FIGURE, mid + i * half * .16 - .35, mid + i * half * .16 + .35, z + .15, z + .15 + h, o1 + .02, o1 + .3)
    for s in (-1, 1):
        beam(w.g, TRIM, w.p(mid + s * (half + .3), z + .1, o1 + .15), w.p(mid, z + rise + .2, o1 + .15), .6, .35)
        q = [w.p(mid + s * half, z, o0), w.p(mid + s * half, z, o1), w.p(mid, z + rise, o1), w.p(mid, z + rise, o0)]
        face(w.g, SLATE, *q[::-s])
    w.shelf(TRIM, mid - half, mid + half, z, 0, o1)


pediment(w, 6.6, BREAK + .3, 2.5, -4, .6)
base, high = BREAK + 1.4, BREAK + 8.0
rows = [(6.0, base), (5.95, base + 1.4), (5.6, base + 2.9), (4.8, base + 4.3), (3.5, base + 5.3), (2.8, base + 5.6)]
c = V(P(-15.5, 0))
at = lambda r, k: tuple(c + T * (r * (1, 1, -1, -1)[k % 4]) + N * (r * (-1, 1, 1, -1)[k % 4]))
for (r0, z0), (r1, z1) in zip([(6.0, BREAK), *rows], rows):
    for k in range(4):
        face(G, SLATE, (*at(r0, k), z0), (*at(r0, k + 1), z0), (*at(r1, k + 1), z1), (*at(r1, k), z1))
        beam(G, COPPER, (*at(r0, k), z0), (*at(r1, k), z1), .3)
flat(G, COPPER, [at(3.1, k) for k in range(4)], base + 5.75)
for d in walls(G, [at(3.1, k) for k in range(4)]):
    d.box(COPPER, 0, d.L, base + 5.4, base + 5.75, -.3, 0)
    d.box(COPPER, 0, d.L, base + 6.6, base + 6.7, -.1, 0)
    for k in range(9):
        d.box(COPPER, d.L * k / 8 - .04, d.L * k / 8 + .04, base + 5.75, base + 6.6, -.08, 0)
for d in walls(G, [at(6.0, k) for k in range(4)]):          # oval windows of the dome
    d.box(TRIM, d.L / 2 - 1, d.L / 2 + 1, base + .5, base + 2.9, -1.2, .35)
    arch(d, GLASS, d.L / 2, .55, base + 1.5, base + 1.7, .38, 10)
turning(G, WHITE, c.x, c.y, [(.09, base + 5.7), (.06, base + 13.5), (.01, base + 13.6)], 6)
q = [P(-22.5, 6.7), P(-29.8, 6.7), P(-29.8, -6.7), P(-22.5, -6.7)]
for i, (a, b) in enumerate(zip(q, q[1:])):                  # porch
    p = Wall(G, a, b)
    n = 3 if i == 1 else 1
    p.box(STONE, 0, p.L, STRING - 1.0, STRING + .3, -.9, .15)
    p.box(TRIM, -.3, p.L + .3, STRING, STRING + .3, -.9, .4)
    p.shelf(JOINT, 0, p.L, STRING - .6, -7.2 if i == 1 else -.9, 0)
    p.box(STONE, 0, p.L, -3, .3, -1.2, .4)
    for k in range(n + 1):
        for s in ((-.55, .55) if 0 < k < n else (.4, 1.5) if k == 0 else (-1.5, -.4)):
            x, y, _ = p.p(p.L * k / n + s, 0, -.45)
            turning(G, TRIM, x, y, [(.46, .3), (.42, .6), (.42, 2.4), (.34, STRING - 1.4), (.46, STRING - 1.05), (.46, STRING - 1)], 10)
    p.box(TRIM, 0, p.L, STRING + 1.2, STRING + 1.35, -.35, .05)
    for k in range(n * 8 + 1):
        p.box(TRIM, p.L * k / (n * 8) - .08, p.L * k / (n * 8) + .08, STRING + .3, STRING + 1.2, -.25, -.05)
flat(G, STONE, [P(-29.8, -6.7), P(-22.5, -6.7), P(-22.5, 6.7), P(-29.8, 6.7)], STRING + .31)
for s in (-1, 1):
    x, y = P(-31.5, s * 6.2)
    turning(G, STONE, x, y, [(1.0, -2), (1.0, 1.3), (.01, 1.3)], 4, False)
    figure(x, y, 1.3, .9)
w = Wall(G, P(10.7, -7.1), P(10.7, 7.1))                    # garden pavilion
mid = w.L / 2
pediment(w, 5.6, BREAK + 1.8, 2.0, -5, .1)

# --- balconies on columns before the two pavilions towards the city ----------------------------------------
G = 'City pavilions'
for s in (-1, 1):
    w = Wall(G, P(-110.6, 72.4 * s if s > 0 else -55.4), P(-110.6, 55.4 * s if s > 0 else -72.4))
    w.box(TRIM, 0, w.L, STRING - .5, STRING + .3, 0, 1.7)
    w.box(STONE, 0, w.L, -3, .35, 0, 2.2)
    for k in range(4):
        u = 1.1 + (w.L - 2.2) * k / 3
        for d in (-.55, .55):
            x, y, _ = w.p(u + d, 0, 1.15)
            turning(G, TRIM, x, y, [(.45, .35), (.4, .7), (.4, 2.5), (.33, STRING - .9), (.45, STRING - .5)], 10)
    w.box(IRON, 0, w.L, STRING + 1.25, STRING + 1.32, 1.55, 1.65)
    for k in range(25):
        w.box(IRON, w.L * k / 24 - .025, w.L * k / 24 + .025, STRING + .3, STRING + 1.25, 1.57, 1.63)

# Ground every 25 m (Terrarium tiles); z = 0 lies 248.6 m above sea level.
settle(range(0, 201, 25), range(175, -51, -25),
       [[-0.3, -1.2, -1.6, -2.0, -2.4, -2.8, -3.1, -3.4, -3.4],
        [-0.9, -1.6, -1.7, -1.8, -1.9, -2.1, -2.4, -2.8, -2.9],
        [-1.5, -1.9, -1.6, -1.3, -1.1, -1.0, -1.1, -1.6, -1.7],
        [-2.0, -2.2, -1.4, -0.8, -0.2, 0.2, 0.1, -0.3, -0.5],
        [-2.1, -2.1, -1.2, -0.3, 0.4, 0.9, 0.9, 0.5, 0.1],
        [-1.8, -1.7, -0.8, 0.0, 0.6, 0.9, 0.9, 0.5, 0.1],
        [-1.1, -1.0, -0.3, 0.3, 0.5, 0.5, 0.3, -0.1, -0.4],
        [-0.4, -0.3, 0.2, 0.5, 0.4, 0.2, -0.1, -0.5, -0.8],
        [0.4, 0.4, 0.6, 0.7, 0.5, 0.1, -0.3, -0.7, -1.0],
        [1.4, 1.3, 1.2, 1.0, 0.7, 0.3, -0.1, -0.5, -0.9]])
finish('neues-schloss', '48.7775, 9.18; x east, y north, z = 0 at the courtyard paving',
       'Outline © OpenStreetMap contributors (ODbL); heights and façades estimated from photographs',
       (('1 Courtyard', (*P(-150, -14), 2.2), (*P(-20, 0), 8.5), 24), ('2 From the air', (*P(-210, -120), 95), (*P(-45, 0), 5), 32),
        ('3 City pavilion', (*P(-142, 40), 2.2), (*P(-110, 62), 10), 26), ('4 Garden side', (*P(62, 92), 8), (*P(-10, 22), 9), 26)))

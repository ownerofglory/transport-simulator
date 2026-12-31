"""Build the historic Wilhelma buildings from OpenStreetMap outlines; heights and façades follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, settle, arcade, arch, beam, face, finish, flat, hip, letters, mat, start, turned, turning, walls

start('Wilhelma')

CREAM = mat('Cream theatre plaster', (.66, .61, .46), .9)
TRIM = mat('Pale stone trim', (.72, .69, .58), .85)
JOINT = mat('Ashlar joints', (.45, .41, .30), .95)
TILES = mat('Red roof tiles', (.33, .085, .045), .9)
IRON = mat('Green ironwork', (.12, .24, .19), .6, .2)
DOOR = mat('Olive doors', (.115, .13, .065), .8)
GLASS = mat('Window glass', (.06, .10, .13), .1, .3)
BEIGE = mat('Beige sandstone bands', (.56, .46, .32), .9)
RED = mat('Red sandstone bands', (.35, .175, .13), .9)
CARVED = mat('Carved Moorish ornament', (.41, .33, .22), .95)
BLUE = mat('Light blue ironwork', (.21, .36, .43), .55, .2)
PANE = mat('Greenhouse glass', (.30, .39, .41), .12, .2)
BARS = mat('Grey glazing bars', (.36, .40, .41), .5, .4)
GREENBAR = mat('Dark green glasshouse frames', (.045, .10, .075), .6, .2)
BASE = mat('Stone bases', (.34, .30, .23), .95)
COPPER = mat('Green copper roofs', (.17, .29, .24), .7, .2)
LEAD = mat('Ribbed dark domes', (.16, .125, .10), .6, .3)
GOLD = mat('Gilding', (.62, .40, .08), .35, .7)
TERRA = mat('Orange terracotta panels', (.52, .13, .04), .85)
OLIVE = mat('Pavilion green', (.20, .27, .10), .6, .1)
OCHRE = mat('Pavilion ochre panels', (.55, .42, .19), .8)
SHADE = mat('Shaded interior', (.10, .075, .055), .9)

# Outlines © OpenStreetMap contributors (ODbL), metres east/north of 48.803, 9.205.
# Ground above 220 m every 40 m (Terrarium tiles); the garden climbs 20 m to the Belvedere.
XS, YS = list(range(-80, 361, 40)), list(range(480, 79, -40))
GROUND = [
    [21.0, 16.8, 12.0, 8.8, 6.8, 5.2, 4.7, 4.8, 5.2, 4.9, 4.2, 4.1], [21.3, 16.5, 11.4, 7.9, 5.8, 4.7, 4.8, 5.4, 5.7, 5.0, 4.0, 3.9],
    [21.4, 16.1, 10.8, 7.0, 4.7, 4.5, 5.2, 6.1, 6.1, 4.9, 3.5, 3.4], [22.0, 15.9, 10.0, 6.0, 3.9, 4.3, 5.3, 6.2, 5.8, 4.4, 2.8, 2.7],
    [22.9, 15.8, 9.1, 5.0, 3.2, 4.1, 5.3, 6.0, 5.1, 3.5, 2.0, 1.8], [24.4, 16.7, 9.3, 4.8, 2.8, 3.6, 4.7, 5.3, 4.3, 2.6, 1.1, .7],
    [26.6, 18.7, 10.7, 5.4, 2.7, 3.0, 3.7, 4.1, 3.3, 1.8, .1, -.4], [28.2, 20.8, 12.8, 6.8, 3.1, 2.6, 2.9, 3.1, 2.4, 1.0, -.4, -2.2],
    [29.1, 23.1, 16.0, 9.4, 4.4, 2.8, 2.3, 2.2, 1.5, .8, -1.7, -1.9], [29.9, 25.5, 19.7, 12.6, 6.4, 3.5, 2.2, 1.5, .9, -1.9, -2.1, -2.0],
    [30.8, 27.6, 23.7, 17.0, 9.8, 5.2, 2.9, 1.5, .5, -2.1, -2.0, -2.0]]
N, U = V((.926, -.377)), V((.377, .926))     # the Moorish garden's axis towards the Neckar, and across it


def ground(x, y):
    i, j = min(max((x + 80) / 40, 0), 10.99), min(max((480 - y) / 40, 0), 9.99)
    a, b, u, v = int(i), int(j), i % 1, j % 1
    return ((GROUND[b][a] * (1 - u) + GROUND[b][a + 1] * u) * (1 - v) + (GROUND[b + 1][a] * (1 - u) + GROUND[b + 1][a + 1] * u) * v)


def level(poly):
    return ground(sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))


def facing(ws, d):
    return max(ws, key=lambda w: w.n.dot(V(d)))


def footing(g, poly, z, m=BASE, depth=5):
    for w in walls(g, turned(poly)):
        w.face(m, 0, w.L, z - depth, z)


def striped(w, u0, u1, z0, z1, o=0, step=.42):
    "beige and red courses"
    k, z = 0, z0
    while z < z1 - .01:
        t = min(z1, z + step * (1.25 if k % 2 == 0 else .75))
        w.face(RED if k % 2 else BEIGE, u0, u1, z, t, o)
        k, z = k + 1, t


def bay(w, u0, u1, z0, z1, o):
    "striped projection with its returns"
    striped(w, u0, u1, z0, z1, o)
    for u, s in ((u0, 1), (u1, -1)):
        q = (w.p(u, z0, 0), w.p(u, z0, o), w.p(u, z1, o), w.p(u, z1, 0))
        face(w.g, BEIGE, *q[::s])
    w.shelf(BEIGE, u0, u1, z1, 0, o, up=True)


def moorish(w, u, half, z0, spring, o=0, m=GLASS, frame=CARVED):
    "horseshoe window in a carved field"
    top = spring + half * 1.6
    w.face(frame, u - half * 1.35, u + half * 1.35, spring - half * .5, top, o + .03)
    arch(w, frame, u, half * 1.2, z0, spring, o + .05, bulge=1.1)
    arch(w, m, u, half, z0, spring, o + .07, bulge=1.1)
    w.face(BLUE, u - .04, u + .04, z0, spring + half, o + .09)
    w.face(BLUE, u - half, u + half, spring - .05, spring + .05, o + .09)


# --- Wilhelma theatre at Rosensteinbrücke -----------------------------------------------------------
G = 'Theatre'
front = turned([(318.1, 251.3), (328.8, 241.4), (341.4, 254.9), (330.8, 264.8)])
rear = turned([(301.8, 259.9), (314.8, 247.7), (333.8, 268.1), (320.7, 280.2)])
z = ground(334, 247) + .1
EAVES = 12.0
for poly in (front, rear):
    footing(G, poly, z)
    for w in walls(G, poly):
        w.face(CREAM, 0, w.L, z, z + EAVES)
        for k in range(1, 12):
            w.face(JOINT, 0, w.L, z + k * .5, z + k * .5 + .035, .02)
        w.box(TRIM, -.1, w.L + .1, z + 6.0, z + 6.4, 0, .18)
        w.box(TRIM, 0, w.L, z, z + .5, 0, .15)
        for u in (.55, w.L - .55):
            w.box(TRIM, u - .45, u + .45, z + 6.4, z + 10.9, 0, .12)
        w.box(TRIM, -.15, w.L + .15, z + 10.9, z + 11.3, 0, .2)
        w.box(TRIM, -.6, w.L + .6, z + 11.7, z + EAVES, -.3, .6)
        w.face(TRIM, 0, w.L, z + EAVES, z + EAVES + .3, .1)
        n = max(2, round(w.L / 3))                          # iron balustrade
        for k in range(n + 1):
            beam(G, IRON, w.p(w.L * k / n, z + EAVES), w.p(w.L * k / n, z + EAVES + 1.25), .1)
        for h in (.45, 1.2):
            beam(G, IRON, w.p(0, z + EAVES + h), w.p(w.L, z + EAVES + h), .08)
        for k in range(n):
            a, b = w.L * k / n, w.L * (k + 1) / n
            beam(G, IRON, w.p(a, z + EAVES + .45), w.p(b, z + EAVES + 1.2), .06)
            beam(G, IRON, w.p(a, z + EAVES + 1.2), w.p(b, z + EAVES + .45), .06)
    flat(G, TRIM, poly, z + EAVES + .02)
    c = sum((V(p) for p in poly), V((0, 0))) / 4
    hip(G, TILES, [tuple(V(p) + (c - V(p)).normalized() * 1.2) for p in poly], z + EAVES, z + EAVES + (6.0 if poly is front else 5.6), 6.5)
c = sum((V(p) for p in front), V((0, 0))) / 4
sq = lambda r: [(c.x + r * math.cos(a), c.y + r * math.sin(a)) for a in (math.pi / 4 - .82 + math.pi / 2 * k for k in range(4))]
for w in walls(G, turned(sq(1.3))):                          # ventilation turret
    w.face(TRIM, 0, w.L, z + 16.5, z + 18.9)
    w.box(TRIM, -.2, w.L + .2, z + 18.7, z + 18.9, 0, .2)
hip(G, IRON, sq(1.6), z + 18.9, z + 19.6)
for poly in (front, rear):                                   # side windows
    for w in walls(G, poly):
        if w.n.dot(V((.73, -.69))) > .9:
            continue
        for k in range(max(1, int(w.L / 4))):
            u = w.L * (k + .5) / max(1, int(w.L / 4))
            for z0, z1 in ((2.6, 4.3), (7.4, 9.6)):
                w.box(TRIM, u - .75, u + .75, z + z0 - .2, z + z1 + .25, 0, .1)
                w.face(GLASS, u - .5, u + .5, z + z0, z + z1, .12)
w = facing(walls(G, front), (.73, -.69))
mid = w.L / 2
for k in (-1, 0, 1):
    u = mid + 3.2 * k
    arch(w, TRIM, u, 1.5, z + 7.1, z + 9.3, .14)
    arch(w, DOOR, u, 1.28, z + 7.1, z + 9.3, .16)
    for s in (-.62, .62):
        w.face(GLASS, u + s - .52, u + s + .52, z + 7.3, z + 9.1, .18)
    arch(w, GLASS, u, 1.1, z + 9.35, z + 9.4, .18)
    for t in range(1, 6):
        a = math.pi * t / 6
        beam(G, DOOR, w.p(u, z + 9.4, .2), w.p(u + 1.1 * math.cos(a), z + 9.4 + 1.1 * math.sin(a), .2), .06)
    arch(w, DOOR, u * .96 + mid * .04 + k * .3, 1.2, z, z + 3.2, .16)
for s in (-1, 1):                                            # statues in their niches
    u = mid + s * 7.0
    w.box(TRIM, u - 1.05, u + 1.05, z + 6.9, z + 9.8, 0, .1)
    w.face(SHADE, u - .65, u + .65, z + 7.1, z + 9.3, .12)
    face(G, TRIM, w.p(u - 1.2, z + 9.8, .3), w.p(u + 1.2, z + 9.8, .3), w.p(u, z + 10.35, .3))
    x, y, _ = w.p(u, 0, .3)
    turning(G, TRIM, x, y, [(.34, z + 7.1), (.26, z + 7.4), (.2, z + 8.1), (.3, z + 8.55), (.1, z + 8.75), (.15, z + 8.95), (.02, z + 9.15)], 8)
porch = Wall(G, w.p(mid - 6.1, 0, 3.5)[:2], w.p(mid + 6.1, 0, 3.5)[:2])
arcade(porch, TRIM, [2.5, 6.1, 9.7], 1.35, z, z + 3.3, z + 5.7, 0, 0, 12.2, thick=.6)
for s, a, b in ((0, w.p(mid - 6.1, 0)[:2], w.p(mid - 6.1, 0, 3.5)[:2]), (1, w.p(mid + 6.1, 0, 3.5)[:2], w.p(mid + 6.1, 0)[:2])):
    side = Wall(G, a, b)
    arcade(side, TRIM, [1.75], 1.0, z, z + 3.3, z + 5.7, 0, 0, 3.5, thick=.5)
    side.box(TRIM, -.2, 3.7, z + 5.7, z + 6.0, 0, .25)
    side.box(IRON, 0, 3.5, z + 6.95, z + 7.05, -.1, .1)
    side.box(IRON, 0, 3.5, z + 6.15, z + 6.9, -.03, .03)
porch.box(TRIM, -.25, 12.45, z + 5.7, z + 6.0, -3.5, .25)
porch.shelf(SHADE, 0, 12.2, z + 5.6, -3.5, 0)
porch.box(IRON, 0, 12.2, z + 6.15, z + 6.9, -.03, .03)
porch.box(IRON, 0, 12.2, z + 6.95, z + 7.05, -.1, .1)
for k in range(5):
    porch.box(COPPER, k * 3.05 - .2, k * 3.05 + .2, z + 6, z + 7.15, -.2, .2)
for k in range(24):
    porch.box(GOLD, .5 * k + .2, .5 * k + .36, z + 6.45, z + 6.6, .03, .05)

# --- ticket pavilion and terracotta wall at the main entrance -------------------------------------------
G = 'Entrance pavilion'
px, py = 222.6, 128.3
z = ground(px, py) + .5
octagon = lambda r: [(px + r * math.cos(a), py + r * math.sin(a)) for a in (-math.pi / 4 + math.pi / 8 * (2 * k + 1) for k in range(8))]
flat(G, BASE, octagon(8.4), z - .3)
flat(G, BASE, octagon(7.4), z)
for r, t in ((8.4, z - .3), (7.4, z)):
    for w in walls(G, octagon(r)):
        w.face(BASE, 0, w.L, t - 4.5, t)
for w in walls(G, octagon(6.6)):                              # iron arcade round the kiosk
    L, sign = w.L, w.n.dot(V((.707, -.707))) > .95
    arcade(w, OLIVE, [L * (k + .5) / 3 for k in range(3)], L / 6 - .09, z, z + 2.9, z + 3.95, 0, 0, L, 8)
    w.box(OCHRE, 0, L, z + 3.95, z + 4.5, -.1, .06)
    w.box(OLIVE, -.1, L + .1, z + 4.5, z + 4.75, -.2, .25)
    w.box(GOLD, 0, L, z + 4.08, z + 4.16, .06, .09)
    w.box(OLIVE, -.16, .16, z, z + 4.5, -.16, .16)
    w.shelf(SHADE, 0, L, z + 3.9, -2, 0)
    if sign:
        w.box(SHADE, L / 2 - 1.1, L / 2 + 1.1, z + 2.55, z + 3.0, .05, .12)
        letters(G, TRIM, 'WILHELMA', .4, lambda x, y: w.p(L / 2 + x, z + 2.78 + y, .15), 1.0)
for w in walls(G, octagon(4.5)):
    w.face(RED, 0, w.L, z, z + 1)
    w.face(OCHRE, 0, w.L, z + 1, z + 4)
    arch(w, SHADE, w.L / 2, .95, z + .9, z + 2.5, .03)
    for s in (-1, 1):
        w.face(OLIVE, w.L / 2 + s * 1.35 - .2, w.L / 2 + s * 1.35 + .2, z + 1, z + 3.4, .03)
low, high = octagon(6.95), octagon(3.2)
for k in range(8):
    n = (k + 1) % 8
    face(G, COPPER, (*low[k], z + 4.75), (*low[n], z + 4.75), (*high[n], z + 5.4), (*high[k], z + 5.4))
for w in walls(G, high):                                      # lantern
    w.face(OCHRE, 0, w.L, z + 5.3, z + 7.4)
    for k in range(3):
        u = w.L * (k + .5) / 3
        w.face(GLASS, u - .29, u + .29, z + 5.75, z + 7.0, .03)
        w.face(TRIM, u - .02, u + .02, z + 5.75, z + 7.0, .05)
    w.box(OLIVE, -.15, w.L + .15, z + 7.35, z + 7.5, -.2, .3)
top = octagon(3.5)
for k in range(8):
    face(G, COPPER, (*top[k], z + 7.5), (*top[(k + 1) % 8], z + 7.5), (px, py, z + 8.0))
turning(G, GOLD, px, py, [(.1, z + 7.95), (.22, z + 8.2), (.08, z + 8.4), (.15, z + 8.55), (.01, z + 8.9)], 8)

G = 'Terracotta wall'
line = [(294.2, 208.4), (281.4, 194.7), (261.6, 173.4), (238.4, 148.3), (228.6, 137.6)]
for a, b in zip(line, line[1:]):
    w = Wall(G, b, a)
    n = max(1, round(w.L / 4.2))
    for k in range(n):
        u0, u1 = w.L * k / n, w.L * (k + 1) / n
        x, y, _ = w.p((u0 + u1) / 2, 0)
        z = ground(x, y)
        w.box(BASE, u0, u1, z - 4.5, z + .5, -.3, .3)
        w.box(BEIGE, u0, u1, z + .5, z + 3.2, -.25, .2)
        w.box(BEIGE, u0 - .25, u0 + .25, z + .5, z + 3.35, -.32, .32)
        w.box(BASE, u0 - .1, u1 + .1, z + 3.2, z + 3.4, -.35, .35)
        w.box(TERRA, u0 + .4, u1 - .4, z + .7, z + 3.0, .2, .24)
        c = (u0 + u1) / 2
        for r, o in ((.95, .27), (.55, .3)):
            w.box(TERRA, c - r, c + r, z + 1.85 - r, z + 1.85 + r, .2, o)

# --- greenhouse rows -----------------------------------------------------------------------------------------
G = 'Greenhouses'


def glasshouse(poly, eave, ridge, spans=1, m=GREENBAR, sill=.9):
    "gabled glass halls side by side; the ridges run along the longer side, or across it with several spans"
    q = [V(p) for p in turned(poly)]
    if ((q[1] - q[0]).length < (q[2] - q[1]).length) == (spans > 0):
        q = q[1:] + q[:1]
    count = abs(spans)
    z = level(poly)
    footing(G, poly, z)
    for k in range(count):
        s, t = k / count, (k + 1) / count
        a, b, c, d = q[0].lerp(q[3], s), q[1].lerp(q[2], s), q[1].lerp(q[2], t), q[0].lerp(q[3], t)
        g0, g1 = (a + d) / 2, (b + c) / 2
        P = lambda p, h: (p.x, p.y, z + h)
        face(G, PANE, P(a, eave), P(b, eave), P(g1, ridge), P(g0, ridge))
        face(G, PANE, P(c, eave), P(d, eave), P(g0, ridge), P(g1, ridge))
        face(G, PANE, P(b, eave), P(c, eave), P(g1, ridge))
        face(G, PANE, P(d, eave), P(a, eave), P(g0, ridge))
        n = max(3, round((b - a).length / 2.4))
        for i in range(n + 1):
            f = i / n
            for e, h in ((a, b), (d, c)):
                beam(G, m, P(e.lerp(h, f), eave + .03), P(g0.lerp(g1, f), ridge + .03), .09)
        beam(G, m, P(g0, ridge + .08), P(g1, ridge + .08), .22)
        for e, h in ((a, b), (d, c)):
            beam(G, m, P(e, eave), P(h, eave), .2)
    for w in walls(G, turned(poly)):
        w.face(BASE, 0, w.L, z, z + sill)
        w.face(PANE, 0, w.L, z + sill, z + eave)
        n = max(2, round(w.L / 2.4))
        for i in range(n + 1):
            w.box(m, w.L * i / n - .05, w.L * i / n + .05, z + sill, z + eave, 0, .08)
        w.box(m, 0, w.L, z + eave * .72, z + eave * .72 + .08, 0, .07)


glasshouse([(210.8, 145.3), (149.2, 202.6), (144.4, 197.5), (206.0, 140.2)], 2.3, 4.3)
glasshouse([(123.7, 226.5), (59.6, 286.1), (54.8, 281.0), (118.9, 221.3)], 2.3, 4.3)
glasshouse([(153.8, 207.7), (128.3, 231.4), (114.1, 216.1), (139.6, 192.4)], 5.6, 8.0, -4)
glasshouse([(109.9, 215.9), (100.9, 206.9), (142.6, 168.5), (151.1, 177.7)], 2.8, 5.4, 2)
glasshouse([(209.4, 134.2), (194.5, 118.6), (143.7, 166.7), (159.5, 183.4)], 3.0, 5.4, 3)
glasshouse([(101.7, 234.4), (68.7, 264.8), (56.1, 251.6), (87.5, 218.7)], 3.0, 5.2, 3)
glasshouse([(53.5, 181.4), (83.4, 153.2), (114.1, 187.0), (84.4, 214.2)], 3.6, 5.8, 5)
glasshouse([(103.7, 161.3), (112.3, 153.0), (130.0, 172.5), (121.1, 180.5)], 3.0, 5.0)
R, F = V((.732, -.681)), V((.681, .732))
for x, y in ((179.3, 172.6), (90.8, 254.9)):                  # corner pavilions with tent roof and lantern
    q = [tuple(V((x, y)) + R * i + F * j) for i, j in ((-4.3, -4.3), (4.3, -4.3), (4.3, 4.3), (-4.3, 4.3))]
    z = ground(x, y)
    footing(G, q, z)
    for w in walls(G, turned(q)):
        w.face(PANE, 0, w.L, z, z + 4.1)
        for k in range(8):
            w.box(BARS, w.L * k / 7 - .06, w.L * k / 7 + .06, z, z + 4.1, 0, .1)
        w.box(BARS, 0, w.L, z + 2.6, z + 2.7, 0, .1)
        w.box(BARS, -.3, w.L + .3, z + 4.0, z + 4.2, -.1, .35)
    hip(G, LEAD, [tuple(V((x, y)) + (V(p) - V((x, y))) * 1.07) for p in q], z + 4.2, z + 6.6)
    s = [tuple(V((x, y)) + (V(p) - V((x, y))) * .24) for p in q]
    for w in walls(G, turned(s)):
        w.face(BARS, 0, w.L, z + 5.6, z + 7.2)
        w.face(SHADE, .25, w.L - .25, z + 6.4, z + 7.05, .03)
    hip(G, LEAD, [tuple(V((x, y)) + (V(p) - V((x, y))) * 1.25) for p in s], z + 7.2, z + 7.8)

# --- Moorish country house with its iron and glass wings ------------------------------------------------------
G = 'Moorish country house'
body = turned([(-14.2, 394.8), (6.9, 386.8), (16.8, 411.5), (-4.0, 420.4)])
z = ground(14, 399) + .4
for w in walls(G, body):
    w.face(BASE, 0, w.L, z - 6, z)
    striped(w, 0, w.L, z, z + 6.9)
    w.box(BEIGE, -.2, w.L + .2, z + 6.9, z + 7.3, -.3, .3)
    if w.n.dot(N) < .9:
        for k in range(5):
            u = w.L * (k + .5) / 5
            moorish(w, u, .5, z + 1.4, z + 3.2)
            for s in (-.4, .4):
                arch(w, GLASS, u + s, .27, z + 5.0, z + 5.7, .04)
w = facing(walls(G, body), N)
mid = w.L / 2
for s in (-1, 1):
    u = mid + s * 9.45
    bay(w, u - 3.95, u + 3.95, z, z + 6.7, .9)
    w.box(BEIGE, u - 4.2, u + 4.2, z + 6.7, z + 7.15, -.3, 1.2)
    w.box(CARVED, u - 1.6, u + 1.6, z + 2.6, z + 4.5, .9, .95)
    for k in (-.72, .72):
        moorish(w, u + k, .5, z + 1.2, z + 3.5, .95, BLUE)
bay(w, mid - 5.5, mid + 5.5, z, z + 8.0, .3)
for u in (mid - 5.5, mid + 5.5):
    face(G, BEIGE, *[w.p(u, a, b) for a, b in ((z + 6.9, -1.5), (z + 6.9, .3), (z + 8.2, .3), (z + 8.2, -1.5))][::1 if u < mid else -1])
w.box(BEIGE, mid - 5.9, mid + 5.9, z + 7.9, z + 8.4, -1.5, .7)
for k in (-1, 0, 1):
    moorish(w, mid + 2.65 * k, .68, z + (0 if k == 0 else .9), z + 3.3, .3, BLUE)
    for i in (-1, 0, 1):
        arch(w, CARVED, mid + 2.65 * k + .72 * i, .32, z + 5.0, z + 6.1, .33)
        arch(w, BLUE, mid + 2.65 * k + .72 * i, .24, z + 5.05, z + 6.1, .36)
flat(G, BEIGE, body, z + 7.0)
q = [V(p) for p in body]
c = sum(q, V((0, 0))) / 4
hip(G, PANE, [tuple(p + (c - p).normalized() * 1.5) for p in q], z + 7.1, z + 11.6, 5.5, BARS, 1.3)
for k in range(9):                                              # stair to the lawn
    w.box(BASE, mid - 6, mid + 6, z - 6, z - .17 * k, 1.2 + .42 * k, 1.62 + .42 * k)
for s in (-1, 1):                                               # gilded candelabra
    x, y, _ = w.p(mid + s * 6.6, 0, 3)
    turning(G, BASE, x, y, [(.7, z - 5), (.7, z + .3), (.01, z + .3)], 8, False)
    turning(G, GOLD, x, y, [(.2, z + .3), (.1, z + .7), (.08, z + 5.2), (.3, z + 5.4), (.1, z + 5.6), (.3, z + 6.0), (.3, z + 6.5), (.02, z + 7.1)], 8)
    for i in range(4):
        a = math.pi / 2 * i + .4
        turning(G, GOLD, x + .75 * math.cos(a), y + .75 * math.sin(a), [(.02, z + 5.3), (.2, z + 5.6), (.2, z + 6.0), (.02, z + 6.4)], 6)
        beam(G, GOLD, (x, y, z + 5.2), (x + .75 * math.cos(a), y + .75 * math.sin(a), z + 5.35), .08)
for wing in ([(-2.2, 370.0), (4.9, 387.6), (-3.0, 390.8), (-10.1, 373.2)], [(14.8, 412.3), (23.0, 432.8), (14.8, 435.9), (6.6, 415.4)]):
    wing = turned(wing)
    for w in walls(G, wing):
        w.face(BASE, 0, w.L, z - 6, z + .5)
        w.face(PANE, 0, w.L, z + .5, z + 5.0, -.06)
        n = max(3, round(w.L / 2.5))
        arcade(w, BLUE, [w.L * (k + .5) / n for k in range(n)], w.L / n / 2 - .1, z + .5, z + 3.3, z + 5.0, 0, 0, w.L, 8)
        for k in range(n):
            for s in (.33, .67):
                w.face(BLUE, w.L * (k + s) / n - .025, w.L * (k + s) / n + .025, z + .5, z + 3.9, -.03)
        w.box(BLUE, -.1, w.L + .1, z + 5.0, z + 5.25, -.2, .25)
    hip(G, PANE, wing, z + 5.2, z + 6.8, 3.5, BARS, 1.3)
for house in ([(-3.9, 357.4), (.7, 368.8), (-10.8, 373.6), (-15.5, 362.0)], [(25.2, 431.9), (29.7, 442.9), (17.6, 447.7), (13.1, 436.6)]):
    house = turned(house)
    for w in walls(G, house):
        w.face(BASE, 0, w.L, z - 6, z + .5)
        w.face(PANE, 0, w.L, z + .5, z + 5.4, -.06)
        arcade(w, BLUE, [w.L * (k + .5) / 5 for k in range(5)], w.L / 10 - .1, z + .5, z + 3.6, z + 5.4, 0, 0, w.L, 8)
        for k in range(5):
            w.face(BLUE, w.L * (k + .5) / 5 - .03, w.L * (k + .5) / 5 + .03, z + .5, z + 4.5, -.03)
        w.box(BLUE, -.1, w.L + .1, z + 5.4, z + 5.7, -.2, .3)
    c = sum((V(p) for p in house), V((0, 0))) / 4
    hip(G, PANE, house, z + 5.6, z + 7.4, None, BARS, 1.5)
    turning(G, PANE, c.x, c.y, [(3.4, z + 5.9), (3.4, z + 7.9)], 16, False)
    turning(G, BLUE, c.x, c.y, [(3.5, z + 7.8), (3.6, z + 7.9), (3.5, z + 8.05)], 16, False)
    dome = [(3.4 * math.cos(t * math.pi / 12), z + 8.0 + 2.3 * math.sin(t * math.pi / 12)) for t in range(7)]
    turning(G, PANE, c.x, c.y, [(max(r, .05), h) for r, h in dome], 16)
    for k in range(16):
        a = 2 * math.pi * k / 16
        for (r0, h0), (r1, h1) in zip([(3.44, z + 5.9), *dome], dome):
            if r0 - r1 > .001 or h1 - h0 > .5:
                beam(G, BLUE, (c.x + (r0 + .04) * math.cos(a), c.y + (r0 + .04) * math.sin(a), h0), (c.x + (r1 + .04) * math.cos(a), c.y + (r1 + .04) * math.sin(a), h1), .07)
    turning(G, BLUE, c.x, c.y, [(.25, z + 10.2), (.12, z + 10.6), (.2, z + 10.8), (.01, z + 11.3)], 8)

# --- Damascene hall ------------------------------------------------------------------------------------------------
G = 'Damascene hall'
hall = turned([(218.8, 309.7), (223.4, 307.8), (227.8, 319.0), (223.2, 320.8)])
o = V((221.0, 315.25))
centre = turned([tuple(o + N * i + U * j) for i, j in ((-.35, -2.75), (8.2, -2.75), (8.2, 2.75), (-.35, 2.75))])
z = ground(222, 315)
for poly, h in ((hall, 6.8), (centre, 11.1)):
    for w in walls(G, poly):
        w.face(BASE, 0, w.L, z - 4, z)
        striped(w, 0, w.L, z, z + h, step=.46)
        w.box(COPPER, -.4, w.L + .4, z + h, z + h + .3, -.2, .4)
        n = round(w.L / .5)
        for k in range(n + 1):                                    # cresting
            w.box(COPPER, w.L * k / n - .07, w.L * k / n + .07, z + h + .3, z + h + .62, .3, .38)
    q = [V(p) for p in poly]
    c = sum(q, V((0, 0))) / 4
    hip(G, COPPER, [tuple(p + (p - c).normalized() * .4) for p in q], z + h + .3, z + h + 1.0)
for d in (-N, N):
    w = facing(walls(G, centre), d)
    m = w.L / 2
    w.box(CARVED, m - 2.1, m + 2.1, z + 2.2, z + 6.0, 0, .06)
    w.box(CARVED, m - 2.0, m + 2.0, z + 6.2, z + 6.75, 0, .06)
    arch(w, CARVED, m, 2.0, z, z + 3.3, .1, 14, 1.08)
    arch(w, GLASS, m, 1.6, z, z + 3.3, .13, 14, 1.08)
    w.box(GOLD, m - 1.6, m + 1.6, z + 2.75, z + 3.0, .13, .17)
    for k in (-.8, 0, .8):
        w.face(SHADE, m + k - .04, m + k + .04, z, z + 2.75, .15)
    w.box(CARVED, m - 1.3, m + 1.3, z + 7.9, z + 10.2, 0, .06)
    for k in (-.78, 0, .78):
        arch(w, TRIM, m + k, .3, z + 8.1, z + 9.35, .08)
for w in walls(G, hall):
    for u in ((1.55, w.L - 1.55) if w.L > 6 else (w.L / 2,)):
        w.box(CARVED, u - .65, u + .65, z + 4.5, z + 5.8, 0, .05)
        for k in (-.3, .3):
            arch(w, GLASS, u + k, .2, z + 4.65, z + 5.35, .07)
x, y = o + N * 3.9
turning(G, COPPER, x, y, [(.45, z + 11.9), (.2, z + 12.4), (.3, z + 12.7), (.08, z + 13.0), (.05, z + 14.4)], 8)
ring = [V((x, y, z + 14.1)) + V((*(U * (.32 * math.cos(a))), .32 * math.sin(a))) for a in (math.pi * (.75 + 1.5 * k / 8) + math.pi * .75 for k in range(9))]
for a, b in zip(ring, ring[1:]):
    beam(G, GOLD, a, b, .09)

# --- Belvedere at the top of the garden --------------------------------------------------------------------------------
G = 'Belvedere'
bx, by = -60.3, 429.4
z = ground(bx, by)
turning(G, BASE, bx, by, [(4.6, z - 4), (4.6, z)], 24, False)
flat(G, BASE, [(bx + 4.6 * math.cos(k * math.pi / 12), by + 4.6 * math.sin(k * math.pi / 12)) for k in range(24)], z)
bands = lambda r, h: [(z + h * k / 7, z + h * (k + 1) / 7) for k in range(7)]
for ax, ay in ((-59.1, 431.4), (-61.0, 427.4), (-62.2, 430.2)):    # round side rooms
    for k, (a, b) in enumerate(bands(1.85, 2.8)):
        turning(G, RED if k % 2 else BEIGE, ax, ay, [(1.85, a), (1.85, b)], 20)
    turning(G, LEAD, ax, ay, [(1.85, z + 2.72), (2.3, z + 2.75), (2.3, z + 2.9), (1.75, z + 3.1)] + [(1.7 * math.cos(t), z + 3.1 + 1.25 * math.sin(t)) for t in (.3, .6, .9, 1.2, 1.55)], 20)
    d = (V((ax, ay)) - V((bx, by))).normalized()
    for turn in (-.7, .1, .9):
        e = V((d.x * math.cos(turn) - d.y * math.sin(turn), d.x * math.sin(turn) + d.y * math.cos(turn)))
        c = V((ax, ay)) + e * 1.9
        s = V((-e.y, e.x)) * .36
        face(G, GLASS, *[(c.x + s.x * math.cos(t) , c.y + s.y * math.cos(t), z + 1.75 + .36 * math.sin(t)) for t in (2 * math.pi * k / 12 for k in range(12))])
for a, b, m in ((0, 1, BEIGE), (1, 1.5, RED), (1.5, 2.6, BEIGE), (2.6, 3.0, RED), (3.0, 5.2, CARVED)):
    turning(G, m, bx, by, [(1.98, z + a), (1.98, z + b)], 8, False)
turning(G, GOLD, bx, by, [(2.0, z + 5.15), (2.25, z + 5.3), (2.25, z + 5.5), (1.9, z + 5.55)], 16, False)
turning(G, LEAD, bx, by, [(1.98, z + 5.5), (2.06, z + 5.9), (1.95, z + 6.4), (1.6, z + 6.95), (1.0, z + 7.4), (.3, z + 7.62), (.05, z + 7.68)], 16)
turning(G, GOLD, bx, by, [(.12, z + 7.6), (.05, z + 7.9), (.14, z + 8.1), (.03, z + 8.3), (.01, z + 8.9)], 8)
w = Wall(G, V((bx, by)) + N * 2.45 - U * 1.6, V((bx, by)) + N * 2.45 + U * 1.6)
striped(w, 0, 3.2, z, z + 2.2)
w.face(CARVED, 0, 3.2, z + 2.2, z + 4.6)
for u, s in ((0, 1), (3.2, -1)):
    face(G, BEIGE, *[w.p(u, a, b) for a, b in ((z, -1.6), (z, 0), (z + 4.6, 0), (z + 4.6, -1.6))][::s])
    x, y, _ = w.p(u, 0, 0)
    turning(G, BEIGE, x, y, [(.32, z), (.3, z + 2.3), (.24, z + 2.4), (.24, z + 4.4), (.3, z + 4.5), (.02, z + 5.1)], 8)
w.shelf(LEAD, 0, 3.2, z + 4.6, -1.6, .1, up=True)
arch(w, RED, 1.6, 1.15, z, z + 2.3, .03, 14, 1.08)
arch(w, GLASS, 1.6, .95, z, z + 2.3, .06, 14, 1.08)
w.face(TRIM, .7, 2.5, z, z + 2.0, .08)
for u in (1.13, 2.07):
    w.face(GLASS, u - .33, u + .33, z + .65, z + 1.85, .1)
for u in (1.42, 1.78):
    arch(w, GLASS, u, .13, z + 3.75, z + 4.15, .03)
for k in range(8):                                                    # steps down towards the terraces
    w.box(BASE, .2, 3.0, z - 4, z - .17 * k, .1 + .36 * k, .46 + .36 * k)

settle(XS, YS, GROUND)
finish('wilhelma', '48.803, 9.205; x east, y north, z = 0 at 220 m above sea level',
       'Outlines © OpenStreetMap contributors (ODbL); heights and façades estimated from photographs',
       (('1 Theatre', (357, 232, 1.7), (328, 256, 7), 26), ('2 Entrance', (247, 104, 2.6), (221, 133, 4), 26),
        ('3 Moorish country house', (62, 372, 9), (6, 400, 12), 26), ('4 Damascene hall', (194, 326, 7.5), (223, 314.5, 12), 28),
        ('5 Belvedere', (-41, 421.5, 18), (-61, 429.7, 22), 34), ('6 From the air', (330, 90, 100), (110, 250, 5), 30)),
       ground=(.13, .20, .07), relief=(XS, YS, GROUND))

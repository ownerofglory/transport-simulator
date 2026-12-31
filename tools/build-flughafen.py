"""Build the terminals of Stuttgart Airport from OpenStreetMap outlines and photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, grid, letters, mat, outward, settle, start, turned, turning, walls

start('Stuttgart Airport terminals')

WHITE = mat('White concrete', (.62, .61, .57), .85)
PALE = mat('Pale metal', (.55, .56, .56), .5, .3)
ROOF = mat('Grey metal roof', (.23, .245, .26), .5, .4)
SEAM = mat('Roof lights', (.40, .47, .50), .25, .3)
STEEL = mat('Grey steel', (.30, .31, .325), .5, .5)
TREE = mat('Steel trees', (.45, .455, .46), .45, .5)
GRID = mat('White façade grid', (.68, .69, .69), .5, .3)
GLASS = mat('Dark glass', (.045, .07, .085), .1, .4)
CONCRETE = mat('Grey concrete', (.32, .315, .30), .93)
FLOOR = mat('Hall floor', (.36, .35, .33), .6)
LEVELS = mat('Hall levels', (.52, .50, .46), .8)
DARK = mat('Flat roofs', (.26, .26, .25), .95)
SIGN = mat('Signs', (.02, .03, .05), .5)
BLUE = mat('Blue letters', (.03, .10, .33), .5)

# OSM ways 5646686, 5646691, 8038824, 47205583 and 157028807, © OpenStreetMap contributors (ODbL), metres around
# 48.6908, 9.1925, turned onto the airport's own axes: x along the apron from west to east, y from the apron to the road.
A = math.radians(15.9)
O, X, Y = V((-89.4, -184.5)), V((math.cos(A), math.sin(A))), V((-math.sin(A), math.cos(A)))
P = lambda x, y: tuple(O + X * x + Y * y)
Q = lambda x, y, z: (*P(x, y), z)
rect = lambda x0, x1, y0, y1: [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)]     # sides: south, east, north, west


def block(g, x0, x1, y0, y1, top, m, bottom=-9, roof=DARK):
    ws = walls(g, rect(x0, x1, y0, y1))
    for w in ws:
        w.face(m, 0, w.L, bottom, top)
        w.box(m, 0, w.L, top, top + .5, -.4, .05)
    flat(g, roof, rect(x0, x1, y0, y1), top)
    return ws


def band(w, u0, u1, z0, z1, wide=2.0, o=.04):
    w.face(GLASS, u0, u1, z0, z1, o)
    n = max(1, round((u1 - u0) / wide))
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        w.box(GRID, max(u0, u - .05), min(u1, u + .05), z0, z1, o, o + .1)


# ---- terminals 1 and 3: sloping roofs carried by steel trees ----------------------------------------------------------------
DECK = 5.4


def terminal(g, x0, x1, y0, y1, nx, ny, name):
    "open glass hall; the roof climbs from the road at y1 to the apron side at y0"
    low, high, over = 13.5, 28.5, 7.0
    top = lambda y: high + (low - high) * (y - y0) / (y1 - y0)
    for i, w in enumerate(walls(g, rect(x0, x1, y0, y1))):
        w.face(CONCRETE, 0, w.L, -9, DECK)
        w.box(WHITE, 0, w.L, DECK - .7, DECK, 0, .25)
        if i != 2:
            band(w, 1, w.L - 1, 1.2, 3.9, 3)
    flat(g, FLOOR, rect(x0, x1, y0, y1), DECK)
    # façade grid without panes, so that the trees show
    for i, w in enumerate(walls(g, rect(x0, x1, y0, y1))):
        z = [lambda u: high, lambda u: top(y0 + u), lambda u: low, lambda u: top(y1 - u)][i]
        n = round(w.L / 3.4)
        for k in range(n + 1):
            u = w.L * k / n
            strong = k % 4 == 0
            beam(g, STEEL if strong else GRID, w.p(u, DECK), w.p(u, z(u) - .3), .32 if strong else .13, .4 if strong else .16)
        for j in range(1, 11):
            h = DECK + 2.3 * j
            if i in (0, 2):
                if h < z(0) - .4:
                    beam(g, GRID, w.p(0, h, .05), w.p(w.L, h, .05), .12, .12)
            else:                                 # rows end at the slope
                reach = (high - h) / (high - low) * w.L
                if reach > 1:
                    a, b = (0, min(w.L, reach)) if i == 1 else (max(0, w.L - reach), w.L)
                    beam(g, GRID, w.p(a, h, .05), w.p(b, h, .05), .12, .12)
        if i == 0:                                # dense sun blinds above the apron
            for j in range(16):
                h = 14.5 + .8 * j
                if h < high - .8:
                    beam(g, GRID, w.p(0, h, 1.1), w.p(w.L, h, 1.1), .09, .3)
            for k in range(0, n + 1, 2):
                beam(g, STEEL, w.p(w.L * k / n, 14, 1.1), w.p(w.L * k / n, high - .4, 1.1), .16)
    # roof in fields with roof lights between them
    dx, dy = (x1 - x0 + 4) / nx, (y1 - y0 + over + 3) / ny
    for i in range(nx):
        for j in range(ny):
            a0, a1 = x0 - 2 + dx * i + .55, x0 - 2 + dx * (i + 1) - .55
            b0, b1 = y0 - 3 + dy * j + .55, y0 - 3 + dy * (j + 1) - .55
            slab = lambda z: [Q(a0, b0, top(b0) + z), Q(a1, b0, top(b0) + z), Q(a1, b1, top(b1) + z), Q(a0, b1, top(b1) + z)]
            up, down = slab(.35), slab(-.35)
            face(g, ROOF, *up)
            face(g, PALE, *down[::-1])
            for k in range(4):
                face(g, STEEL, down[k], down[(k + 1) % 4], up[(k + 1) % 4], up[k])
            for k in range(1, 6):                 # standing seams
                x = a0 + (a1 - a0) * k / 6
                beam(g, STEEL, Q(x, b0, top(b0) + .37), Q(x, b1, top(b1) + .37), .09, .08)
    ya, yb = y0 - 3, y1 + over
    face(g, SEAM, Q(x0 - 1.8, ya + .2, top(ya) + .1), Q(x1 + 1.8, ya + .2, top(ya) + .1), Q(x1 + 1.8, yb - .2, top(yb) + .1), Q(x0 - 1.8, yb - .2, top(yb) + .1))
    face(g, SEAM, *[Q(x, y, top(y) - .1) for x, y in ((x0 - 1.8, yb - .2), (x1 + 1.8, yb - .2), (x1 + 1.8, ya + .2), (x0 - 1.8, ya + .2))])
    # trees: four trunk tubes, four boughs, then three rounds of branches
    for i in range(nx):
        for j in range(ny):
            cx, cy = x0 - 2 + dx * (i + .5), y0 - 3 + dy * (j + .5)
            if cy > y1 - 2:
                cy = y1 - 2
            head = top(cy) - DECK
            fork = DECK + max(1.5, head * .42)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    foot, knee = Q(cx + sx * .45, cy + sy * .45, DECK), Q(cx + sx * .55, cy + sy * .55, fork)
                    beam(g, TREE, foot, knee, .4)
                    bx, by = cx + sx * dx * .25, cy + sy * dy * .25
                    mid = fork + (top(by) - fork) * .55
                    k1 = Q(cx + sx * dx * .15, cy + sy * dy * .15, mid)
                    beam(g, TREE, knee, k1, .3)
                    for tx in (-1, 1):
                        for ty in (-1, 1):
                            ex, ey = bx + tx * dx * .125, by + ty * dy * .125
                            beam(g, TREE, k1, Q(ex, ey, top(ey) - .4), .15)
    # stepped levels inside, rising with the roof
    for k, (a, b, h) in enumerate(((0, .17, 14.0), (.17, .30, 10.8), (.30, .42, 7.9))):
        ya, yb = y0 + 1.5 + (y1 - y0) * a, y0 + 1.5 + (y1 - y0) * b
        for w in walls(g, rect(x0 + 5, x1 - 5, ya, yb)):
            w.face(LEVELS, 0, w.L, DECK, h)
            w.face(GLASS, 1, w.L - 1, h - 2.6, h - .7, .03)
        flat(g, FLOOR, rect(x0 + 5, x1 - 5, ya, yb), h)
    # kerb-side canopy sign
    n = walls(g, rect(x0, x1, y0, y1))[2]
    n.box(SIGN, n.L / 2 - 7, n.L / 2 + 7, 9.6, 11.4, .3, .6)
    letters(g, WHITE, name, 1.5, lambda x, y: n.p(n.L / 2 + x, 10.5 + y, .66))


terminal('Terminal 1', 96.5, 180.7, 34.0, 111.6, 4, 3, 'Terminal 1')
terminal('Terminal 3', 246.4, 357.4, 47.0, 111.7, 5, 3, 'Terminal 3')

# ---- white concourse along the apron -----------------------------------------------------------------------------------------
G = 'Concourse'
x0, x1, depth, top = 0.0, 361.2, 27.3, 12.8
for i, w in enumerate(walls(G, rect(x0, x1, 0, depth))):
    w.face(CONCRETE, 0, w.L, -9, 4.4)
    if i in (1, 3):
        w.face(WHITE, 0, w.L, 4.4, top)
        band(w, 2, w.L - 2, 6.6, 9.4)
        continue
    n = round(w.L / 7.2)
    s = w.L / n
    w.box(WHITE, 0, w.L, 4.4, 5.6, 0, .9)
    w.box(WHITE, 0, w.L, 11.4, top, -.5, .9)
    w.face(GLASS, 0, w.L, 5.6, 11.4)
    for k in range(n + 1):                        # slanting piers between the window cells
        u = min(max(s * k, .45), w.L - .45)
        for a, b, z0, z1 in ((.9, .5, 5.6, 8.4), (.5, .9, 8.4, 11.4)):
            c = [w.p(u + d, z, o) for z, o in ((z0, a), (z1, b)) for d in (-.45, .45)]
            back = [w.p(u + d, z, 0) for z in (z0, z1) for d in (-.45, .45)]
            face(G, WHITE, c[0], c[1], c[3], c[2])
            face(G, WHITE, back[0], c[0], c[2], back[2])
            face(G, WHITE, c[1], back[1], back[3], c[3])
    w.box(WHITE, 0, w.L, 8.2, 8.7, 0, .55)
    for k in range(n):
        for t in (1 / 3, 2 / 3):
            w.box(GRID, s * (k + t) - .05, s * (k + t) + .05, 5.6, 11.4, 0, .15)
        if i == 0 and k % 2 == 0:                 # stores below the gallery
            w.face(GLASS, s * k + 1.2, s * k + 6, .6, 3.4, .04)
flat(G, DARK, rect(x0, x1, 0, depth), top)
s = walls(G, rect(x0, x1, 0, depth))[0]
letters(G, BLUE, 'STUTTGART', 1.7, lambda x, y: s.p(142 + x, 12.1 + y, .96), 1.1)
for k in range(24):                               # roof lights and plant
    x = 8 + 14.8 * k
    for w in walls(G, rect(x, x + 6, 10, 15)):
        w.face(PALE, 0, w.L, top, top + 1.4)
    flat(G, SEAM, rect(x, x + 6, 10, 15), top + 1.4)
# lounge with its slanting glass in front of terminal 3
G = 'Apron lounge'
for i, w in enumerate(walls(G, rect(240.6, 361.2, -15.3, .2))):
    w.face(CONCRETE, 0, w.L, -9, 5.2)
    if i == 2:
        continue
    lean = 2.2 if i == 0 else 0
    n = round(w.L / 3)
    face(G, GLASS, w.p(0, 5.2, lean), w.p(w.L, 5.2, lean), w.p(w.L, 11), w.p(0, 11))
    if lean:
        w.shelf(CONCRETE, 0, w.L, 5.2, 0, lean)
        for u, way in ((0, 1), (w.L, -1)):
            face(G, GLASS, *[w.p(u, 5.2, 0), w.p(u, 5.2, lean), w.p(u, 11, 0)][::way])
    for k in range(n + 1):
        beam(G, STEEL, w.p(w.L * k / n, 5.2, lean + .05), w.p(w.L * k / n, 11, .05), .14)
    for t in (.33, .66):
        beam(G, GRID, w.p(0, 5.2 + 5.8 * t, lean * (1 - t) + .06), w.p(w.L, 5.2 + 5.8 * t, lean * (1 - t) + .06), .1)
roof = [Q(238.6, -19, 12.6), Q(363.2, -19, 12.6), Q(363.2, 1.5, 11.6), Q(238.6, 1.5, 11.6)]
face(G, ROOF, *roof)
face(G, PALE, *[(a, b, c - .5) for a, b, c in roof[::-1]])
for a, b in zip(roof, roof[1:] + roof[:1]):
    face(G, STEEL, (a[0], a[1], a[2] - .5), (b[0], b[1], b[2] - .5), b, a)

# ---- glass passenger bridges -----------------------------------------------------------------------------------------------------
G = 'Passenger bridges'
for x, y, out, turn in ((36, 0, 30, -14), (86, 0, 30, -14), (136, 0, 30, -14), (186, 0, 30, -14), (258, -17, 28, 0), (302, -17, 28, 0), (344, -17, 28, 16)):
    a, k, e = V((x, y - .5)), V((x, y - out)), V((x + turn, y - out - 14))
    for p, q in ((a, k), (k, e)):
        d = (q - p).normalized()
        n = V((-d.y, d.x)) * 1.7
        c = [P(*(p + n)), P(*(p - n)), P(*(q - n)), P(*(q + n))]
        c = turned(c)
        for w in walls(G, c):
            w.face(GLASS, 0, w.L, 6.0, 8.6)
            w.box(PALE, 0, w.L, 5.6, 6.1, 0, .08)
            w.box(PALE, 0, w.L, 8.5, 8.9, 0, .08)
            m = max(1, round(w.L / 3))
            for i in range(m):
                beam(G, PALE, w.p(w.L * i / m, 6.0 if i % 2 else 8.6, .06), w.p(w.L * (i + 1) / m, 8.6 if i % 2 else 6.0, .06), .12)
        flat(G, PALE, c, 8.9)
        face(G, PALE, *[(*v, 5.6) for v in c[::-1]])
    for q in (k, e):
        turning(G, STEEL, *P(*q), [(.45, -3), (.45, 5.7)], 10)
    turning(G, PALE, *P(*k), [(2.4, 5.5), (2.4, 9.1), (0, 9.4)], 16)

# ---- terminals 2, 4 and 0 and the link between them --------------------------------------------------------------------------------
G = 'Terminal 2'
ws = block(G, 195.7, 236.0, 30.2, 81.7, 12.6, PALE)
for i in (0, 2):
    band(ws[i], 1, ws[i].L - 1, 6.4, 11.2)
    band(ws[i], 1, ws[i].L - 1, 1.0, 4.6)
for k in range(4):
    for w in walls(G, rect(199, 233, 34 + 11 * k, 39 + 11 * k)):
        w.face(PALE, 0, w.L, 12.6, 14)
    flat(G, SEAM, rect(199, 233, 34 + 11 * k, 39 + 11 * k), 14)
G = 'Road front'
w = block(G, 180.7, 246.4, 81.7, 111.6, 10.4, PALE)[2]
band(w, 0, w.L, 1.0, 9.4, 2.4)
for x0, x1 in ((180.7, 246.4),):
    c = rect(x0, x1, 108, 118.5)
    for q in walls(G, c):
        q.face(STEEL, 0, q.L, 10.6, 11.2)
    flat(G, ROOF, c, 11.2)
    face(G, PALE, *[(*p, 10.6) for p in c[::-1]])
    for k in range(9):
        beam(G, STEEL, Q(x0 + 4 + 7.2 * k, 117.2, -6), Q(x0 + 4 + 7.2 * k, 117.2, 10.6), .3)
G = 'Terminal 0'
ws = block(G, 30.8, 63.8, 47.7, 77.3, 9.0, PALE)
for w in ws:
    band(w, 1, w.L - 1, 1.0, 3.8)
    band(w, 1, w.L - 1, 5.2, 8.0)
block(G, 10.6, 93.2, 27.3, 34, 8.6, CONCRETE)
G = 'Terminal 4'
block(G, 384.3, 417.7, 5.3, 30.7, 8.0, WHITE)
block(G, 417.7, 500.7, 5.3, 34.8, 7.2, CONCRETE)
x0, x1, y0, y1 = 413.7, 503.4, 46.2, 108.9
block(G, 424.3, 483.3, 34.8, 46.2, 9.5, WHITE)
rise = lambda y: 17.5 + 5.0 * (1 - (y - y0) / (y1 - y0))
for i, w in enumerate(walls(G, rect(x0, x1, y0, y1))):
    h = [rise(y0), None, rise(y1), None][i]
    a, b = [(h, h), (rise(y0), rise(y1)), (h, h), (rise(y1), rise(y0))][i]
    w.face(CONCRETE, 0, w.L, -9, 1)
    face(G, WHITE, w.p(0, 1), w.p(w.L, 1), w.p(w.L, b), w.p(0, a))
    band(w, 2, w.L - 2, 2.0, 7.0, 2.4)
    if i in (0, 2):
        band(w, 2, w.L - 2, 11.5, 15.5, 2.4)
        for k in range(8):
            u = w.L * (k + .5) / 8
            w.box(PALE, u - .3, u + .3, 1, a, 0, .7)
for k in range(6):                                # stepped white roof fields
    a, b = y0 - 1 + (y1 - y0 + 2) * k / 6, y0 - 1 + (y1 - y0 + 2) * (k + 1) / 6
    z = [rise(a) + .55, rise(b) + .05]
    c = [Q(x0 - 1, a, z[0]), Q(x1 + 1, a, z[0]), Q(x1 + 1, b, z[1]), Q(x0 - 1, b, z[1])]
    face(G, WHITE, *c)
    for p, q in zip(c, c[1:] + c[:1]):
        face(G, PALE, (p[0], p[1], p[2] - .7), (q[0], q[1], q[2] - .7), q, p)
G = 'Terminal links'
block(G, 361.2, 384.3, .2, 45.3, 8.2, WHITE)
ws = block(G, 380.2, 413.7, 30.7, 45.3, 8.6, PALE)
block(G, 93.2, 96.6, 34, 60, 9, PALE)
block(G, 236.0, 246.4, 27.3, 60.9, 11, PALE)

T0 = 402.8
XS, YS = list(range(-120, 441, 40)), list(range(-220, 61, 40))
ROWS = [[z - T0 for z in r] for r in (
    (401.8, 402.2, 402.6, 402.9, 403.7, 404.1, 402.5, 400.9, 399.5, 398.5, 397.8, 397.5, 397.1, 397.2, 397.8),
    (402.8, 403.1, 403.6, 403.9, 404.6, 404.8, 403.2, 401.4, 399.8, 398.6, 398.4, 398.8, 398.9, 398.6, 398.2),
    (403.8, 403.8, 404.2, 405.0, 406.3, 406.9, 405.5, 403.3, 400.9, 398.6, 397.9, 398.2, 398.6, 398.2, 397.4),
    (404.5, 404.1, 404.4, 405.5, 407.0, 407.8, 406.7, 404.4, 401.5, 398.7, 397.7, 397.8, 398.3, 397.8, 396.7),
    (404.6, 403.8, 403.7, 404.3, 405.3, 405.9, 405.2, 403.4, 401.1, 399.1, 398.3, 398.3, 398.7, 397.9, 396.5),
    (404.6, 403.5, 402.9, 403.0, 403.2, 403.3, 403.1, 402.1, 400.6, 399.6, 399.2, 399.2, 399.2, 398.2, 396.4),
    (404.9, 404.0, 403.3, 402.8, 402.7, 402.7, 402.7, 402.0, 401.0, 400.6, 400.4, 400.2, 399.4, 398.0, 396.2),
    (405.2, 404.9, 404.3, 403.4, 403.1, 403.1, 403.1, 402.5, 401.9, 401.7, 401.6, 401.2, 399.5, 397.6, 395.9))]
settle(XS, YS, ROWS)
finish('flughafen-terminals', '48.6908, 9.1925; x east, y north, z = 0 at 402.8 m above sea level',
       'Outlines © OpenStreetMap contributors (ODbL); heights and façades after photographs',
       (('1 From the apron', Q(20, -110, 14), Q(170, 30, 10), 30), ('2 Terminal 1 from the road', Q(60, 160, 22), Q(150, 80, 12), 28),
        ('3 Under the roof', Q(82, 128, 9), Q(130, 80, 15), 24), ('4 From above', Q(250, -230, 170), Q(240, 45, 0), 30),
        ('5 From the north-east', Q(470, 220, 60), Q(290, 60, 6), 30), ('6 Concourse', Q(158, -40, 4), Q(120, 10, 12), 26)),
       ground=(.24, .24, .23), sun=(50, -30), relief=(XS, YS, [[min(z, .1) for z in r] for r in ROWS]))

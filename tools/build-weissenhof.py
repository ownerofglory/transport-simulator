"""Build the surviving 1927 houses of the Weissenhof estate from OpenStreetMap outlines and photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, grid, mat, settle, start, turned, turning, walls

start('Weissenhof estate')

WHITE = mat('White render', (.70, .69, .65), .88)
CREAM = mat('Cream render', (.68, .60, .42), .9)
ROSE = mat('Pale pink render', (.66, .50, .43), .9)
SALMON = mat('Salmon render', (.66, .40, .26), .9)
BLUE = mat('Blue render', (.13, .24, .56), .88)
OFF = mat('Warm white render', (.72, .67, .60), .9)
GLASS = mat('Window glass', (.05, .07, .09), .12, .4)
FRAME = mat('Dark window frames', (.035, .045, .055), .5, .3)
LIGHT = mat('White window frames', (.74, .74, .71), .6)
COPING = mat('Roof edges', (.33, .34, .34), .6, .3)
ROOF = mat('Flat roofs', (.30, .29, .27), .95)
STEEL = mat('Blue steel posts', (.045, .10, .27), .5, .3)
RAIL = mat('Railings', (.30, .32, .33), .5, .5)
CLAY = mat('Terracotta walls', (.30, .07, .035), .9)
ORANGE = mat('Orange soffits', (.62, .13, .035), .85)
DOOR = mat('Grey doors', (.17, .19, .21), .6)
STEP = mat('Concrete steps', (.40, .39, .36), .95)

# Outlines © OpenStreetMap contributors (ODbL), metres east/north of 48.8005532, 9.1772977.
T0 = 335.4
XS = list(range(-140, 141, 20))
RELIEF = (XS, XS, [[z - T0 for z in r] for r in (
    (340.1, 338.9, 338.1, 336.2, 335.1, 332.8, 330.1, 328.6, 325.6, 324.1, 320.9, 319.4, 315.4, 310.9, 308.7),
    (339.9, 338.7, 338.0, 336.4, 335.5, 333.6, 331.2, 329.9, 327.1, 325.7, 322.6, 321.1, 317.1, 312.3, 310.1),
    (339.7, 338.5, 337.9, 336.7, 336.2, 335.0, 333.2, 332.1, 329.9, 328.5, 325.6, 324.1, 320.0, 315.0, 312.6),
    (339.5, 338.3, 337.8, 336.9, 336.5, 335.5, 334.1, 333.1, 331.1, 329.8, 326.9, 325.4, 321.3, 316.3, 313.8),
    (339.0, 338.1, 337.6, 337.0, 336.8, 336.2, 335.1, 334.3, 332.7, 331.5, 328.8, 327.3, 323.3, 318.3, 315.9),
    (338.5, 337.9, 337.5, 337.0, 336.8, 336.3, 335.5, 335.0, 333.6, 332.6, 330.0, 328.6, 324.7, 320.0, 317.7),
    (338.2, 337.7, 337.5, 337.0, 336.8, 336.4, 335.6, 335.2, 334.0, 333.0, 330.5, 329.1, 325.4, 320.9, 318.6),
    (337.6, 337.4, 337.2, 336.9, 336.7, 336.2, 335.7, 335.4, 334.5, 333.6, 331.3, 330.0, 326.6, 322.4, 320.4),
    (337.3, 337.1, 337.0, 336.7, 336.5, 336.1, 335.6, 335.4, 334.5, 333.7, 331.6, 330.4, 327.2, 323.2, 321.2),
    (336.6, 336.4, 336.2, 336.0, 335.8, 335.5, 335.1, 334.9, 334.2, 333.6, 331.8, 330.8, 328.2, 324.8, 323.1),
    (336.3, 336.0, 335.8, 335.6, 335.5, 335.2, 334.9, 334.6, 334.0, 333.4, 331.9, 331.0, 328.6, 325.6, 324.0),
    (335.6, 335.1, 334.8, 334.6, 334.5, 334.3, 334.0, 333.8, 333.3, 332.9, 331.8, 331.2, 329.5, 327.2, 325.9),
    (334.7, 334.0, 333.6, 333.3, 333.2, 333.0, 332.6, 332.3, 331.8, 331.5, 331.0, 330.7, 329.5, 327.9, 326.9),
    (334.2, 333.4, 333.0, 332.6, 332.4, 332.1, 331.6, 331.2, 330.7, 330.5, 330.1, 329.9, 329.1, 327.8, 327.0),
    (332.9, 332.0, 331.5, 330.7, 330.4, 329.6, 328.7, 328.1, 327.4, 327.3, 327.4, 327.5, 327.3, 326.8, 326.4))])


def ground(x, y):
    i, j = (x + 140) / 20, (y + 140) / 20
    a, b, u, v = int(i), int(j), i % 1, j % 1
    q = RELIEF[2]
    return (q[b][a] * (1 - u) + q[b][a + 1] * u) * (1 - v) + (q[b + 1][a] * (1 - u) + q[b + 1][a + 1] * u) * v


def side(ws, x, y):
    "longest wall facing the direction x, y"
    d = V((x, y)).normalized()
    return max((w for w in ws if w.n.dot(d) > .8), key=lambda w: w.L)


def window(w, u0, u1, z0, z1, n=1, o=0, m=FRAME, bar=None):
    "ribbon of n casements in a thin frame"
    w.box(m, u0, u1, z0, z1, o - .02, o + .05)
    k = (u1 - u0) / n
    for i in range(n):
        a, b = u0 + k * i + .07, u0 + k * (i + 1) - .07
        w.face(GLASS, a, b, z0 + .07, z1 - .07, o + .07)
        if bar:
            w.box(m, a, b, z0 + (z1 - z0) * bar - .03, z0 + (z1 - z0) * bar + .03, o + .05, o + .09)
    w.box(COPING, u0 - .05, u1 + .05, z0 - .08, z0, o, o + .14)


def door(w, u, z, wide=.95, high=2.1, m=DOOR, canopy=1.0):
    w.box(LIGHT, u - wide / 2 - .08, u + wide / 2 + .08, z, z + high + .08, -.02, .05)
    w.face(m, u - wide / 2, u + wide / 2, z, z + high, .07)
    if canopy:
        w.box(LIGHT, u - .95, u + .95, z + high + .25, z + high + .42, 0, canopy)


def rail(g, a, b, z, h=.95, m=RAIL, wires=3):
    a, b = V(a), V(b)
    n = max(1, round((b - a).length / 1.6))
    for k in range(n + 1):
        q = a.lerp(b, k / n)
        beam(g, m, (*q, z), (*q, z + h), .045)
    for k in range(1, wires + 1):
        beam(g, m, (*a, z + h * k / wires), (*b, z + h * k / wires), .04)


def block(g, poly, z0, z1, m, edge=COPING, bottom=None):
    "plain rendered block with a flat roof behind a thin edge; z0 is the ground level"
    poly = turned(poly)
    ws = walls(g, poly)
    for w in ws:
        w.face(m, 0, w.L, z0 - 6 if bottom is None else bottom, z1)
        w.box(edge, -.05, w.L + .05, z1 - .02, z1 + .1, -.25, .06)
    flat(g, ROOF, poly, z1 + .02)
    if bottom is not None:
        for q in (poly,):
            face(g, m, *[(*p, bottom) for p in q[::-1]])
    return ws


# ---- Mies van der Rohe: the long apartment block, Am Weißenhof 14-20 ------------------------------------------------
G = 'Mies block'
W0, W1, E0, E1 = V((-26.5, -36.5)), V((-16.7, 31.0)), V((-17.6, -37.7)), V((-8.0, 29.7))
Z, TOP = .25, 12.7
ws = block(G, [E0, E1, W1, W0], Z, TOP, OFF)
west, east = side(ws, -1, .14), side(ws, 1, -.14)
cuts = [0, 15.9, 34.0, 52.1, west.L]          # sections as mapped, from north to south
for s0, s1 in zip(cuts, cuts[1:]):
    mid = (s0 + s1) / 2
    door(west, mid, Z, 1.0, 2.3, FRAME, canopy=0)
    west.box(OFF, mid - 1.5, mid + 1.5, Z + 2.55, Z + 2.75, 0, 1.25)
    west.box(STEP, mid - 1.1, mid + 1.1, Z - 1, Z + .02, 0, 1.3)
    for f in range(3):                        # tall staircase windows with their little railings
        z = Z + 3.0 + 2.95 * f
        window(west, mid - .75, mid + .75, z, z + 2.3, 2, bar=.3)
        for h in (.25, .6, .95):
            west.box(FRAME, mid - 1.0, mid + 1.0, z + h - .02, z + h + .02, .32, .36)
        for u in (mid - 1.0, mid + 1.0):
            west.box(FRAME, u - .02, u + .02, z + .2, z + 1.0, 0, .36)
    for d in (-1, 1):
        span = abs((s0 if d < 0 else s1) - mid)
        a, b = 1.95, span - .35
        parts = [(a, a + .62, 1)]
        k = (b - .62 - .3 - (a + .62 + .3) + .3) / 3
        parts += [(a + .92 + k * i, a + .92 + k * (i + 1) - .3, 3) for i in range(3)] + [(b - .62, b, 1)]
        for p, q, n in parts:
            u0, u1 = sorted((mid + d * p, mid + d * q))
            window(west, u0, u1, Z + .75, Z + 1.2, 1)
            for f in range(3):
                window(west, u0, u1, Z + 2.65 + 2.95 * f, Z + 4.25 + 2.95 * f, n)
            window(west, u0, u1, Z + 11.35, Z + 11.95, n)
for i, (s0, s1) in enumerate(zip(cuts, cuts[1:])):   # garden side: balconies and roof terraces
    s0, s1 = east.L - s1, east.L - s0
    mid = (s0 + s1) / 2
    for f in range(4):
        z = Z + 2.65 + 2.95 * f if f < 3 else Z + 10.5
        if f < 3:
            for d in (-1, 1):
                c = mid + d * 1.9
                window(east, c - .95, c + .95, z - .75, z + 1.55, 2, bar=.33)
                east.box(OFF, c - 1.35, c + 1.35, z - .98, z - .8, 0, 1.25)
                q = [east.p(c - 1.3, 0, .05)[:2], east.p(c - 1.3, 0, 1.2)[:2], east.p(c + 1.3, 0, 1.2)[:2], east.p(c + 1.3, 0, .05)[:2]]
                for a, b in zip(q, q[1:]):
                    rail(G, a, b, z - .8, .95, FRAME)
                k = (s1 - s0) / 2 - 3.55
                u0, u1 = sorted((mid + d * 3.2, mid + d * (3.2 + k)))
                window(east, u0, u1, z, z + 1.55, 4)
        else:                                  # open terraces below a thin roof slab
            for d in (-1, 1):
                u0, u1 = sorted((mid + d * 1.2, mid + d * ((s1 - s0) / 2 - .5)))
                east.face(FRAME, u0, u1, z + .15, z + 1.75, .02)
                east.box(OFF, u0, u1, z + 1.75, z + 1.9, 0, .1)
                for t in (1 / 3, 2 / 3):
                    east.box(OFF, u0 + (u1 - u0) * t - .12, u0 + (u1 - u0) * t + .12, z + .15, z + 1.75, 0, .06)
    window(east, mid - .8, mid + .8, Z + .4, Z + 1.0, 2)
for w in ws:
    if w.L < 12:
        for f in range(3):
            window(w, w.L / 2 - .4, w.L / 2 + .4, Z + 2.65 + 2.95 * f, Z + 4.25 + 2.95 * f)
for k in range(8):                             # chimneys and stair heads
    q = W0.lerp(W1, (k + .5) / 8) + (E0 - W0) * .5
    a, b = (W1 - W0).normalized(), (E0 - W0).normalized()
    poly = [q - a * .5 - b * .4, q + a * .5 - b * .4, q + a * .5 + b * .4, q - a * .5 + b * .4]
    block(G, poly, TOP, TOP + .9, OFF, bottom=TOP)

# ---- J. J. P. Oud: five terraced houses, Pankokweg 1-9 -----------------------------------------------------------------
G = 'Oud terrace'
Z = ground(-18, -58) + .1
row = [(-4.2, -57.3), (-5.4, -66.1), (-31.7, -62.3), (-30.4, -53.5)]
ws = block(G, row, Z, Z + 6.3, WHITE)
north, south = side(ws, .14, 1), side(ws, -.14, -1)
for s, y in (((-9.2, -53.1), (-6.6, -53.5)), 0), (((-14.6, -52.5), (-11.8, -52.9)), 0), (((-19.7, -51.7), (-17.0, -52.1)), 0), (((-24.8, -51.0), (-22.2, -51.4)), 0), (((-30.0, -50.2), (-27.6, -50.6)), 0):
    a, b = V(s[0]), V(s[1])
    n = V((-.145, -.989)) * 3.6
    wash = block(G, [a, b, b + n, a + n], Z, Z + 5.1, WHITE)
    front = side(wash, .14, 1)
    window(front, .12, front.L - .12, Z + 4.0, Z + 4.65, 3)       # corner band below the roof
    for w in wash:
        if w is not front and w.L > 3 :
            u0, u1 = (.1, 1.9) if (w.p(0, 0)[1] > w.p(w.L, 0)[1]) else (w.L - 1.9, w.L - .1)
            window(w, u0, u1, Z + 4.0, Z + 4.65, 2)
    # yard with its rounded wall, gate and the small window above
    e = (b - a).normalized()
    c = b + e * 2.45
    yard = [b + n * .02, c - e * .5 + n * .02, c - e * .15 + n * .06, c + n * .16, c + n * .95]
    for p, q in zip(yard, yard[1:]):
        for o, way in ((0, 1), (-.16, -1)):
            m = (q - p).normalized()
            t = V((-m.y, m.x)) * (o if o else 0)
            pts = [(*(q + t), Z - 6), (*(p + t), Z - 6), (*(p + t), Z + 2.3), (*(q + t), Z + 2.3)]
            face(G, WHITE, *pts[::way])
        m = (q - p).normalized()
        t = V((-m.y, m.x)) * -.16
        face(G, COPING, (*q, Z + 2.3), (*p, Z + 2.3), (*(p + t), Z + 2.3), (*(q + t), Z + 2.3))
    gate = Wall(G, b + e * .95 + n * .02, b + e * .05 + n * .02)
    gate.face(DOOR, 0, gate.L, Z, Z + 2.05, .03)
for k in range(5):
    u = north.L * (k + .5) / 5
    window(north, u + .5, u + 1.7, Z + 3.7, Z + 5.0, 1)
    u0 = south.L * k / 5
    span = south.L / 5
    window(south, u0 + .45, u0 + span - 1.55, Z + .55, Z + 2.45, 3, bar=.7)
    door(south, u0 + span - .9, Z + .1, .85, 2.3, FRAME, canopy=0)
    south.box(WHITE, u0 + .3, u0 + span - .3, Z + 2.6, Z + 2.74, 0, .9)
    window(south, u0 + .45, u0 + span / 2 - .2, Z + 3.7, Z + 5.1, 2)
    window(south, u0 + span / 2 + .2, u0 + span - .45, Z + 3.7, Z + 5.1, 2)
    south.box(COPING, u0 - .06, u0 + .06, Z - .5, Z + 1.7, 0, 3.0)

# ---- Le Corbusier and Pierre Jeanneret: double house, Rathenaustraße 1-3 -------------------------------------------------
G = 'Le Corbusier double house'
Z = -2.45
bar = [V((24.8, -86.7)), V((29.9, -87.4)), V((33.5, -62.7)), V((28.4, -61.9))]
along, across = (bar[2] - bar[1]).normalized(), (bar[1] - bar[0]).normalized()
LEN = (bar[2] - bar[1]).length
base = walls(G, bar)
for w in base:
    w.face(WHITE, 0, w.L, Z - 6, Z)
flat(G, STEP, bar, Z)
back = [bar[0], bar[1] - across * 1.9, bar[2] - across * 1.9, bar[3]]
for w in walls(G, back):                       # recessed ground floor
    w.face(CLAY, 0, w.L, Z, Z + 2.75)
inner = side(walls(G, back), *across)
for u in (3, 9.5, 15.5, 22):
    door(inner, u, Z + .05, 1.0, 2.2, WHITE, canopy=0)
for k in range(9):                             # blue steel stilts along the street side
    q = bar[1] - across * .35 + along * (.5 + (LEN - 1.0) * k / 8)
    beam(G, STEEL, (*q, Z), (*q, Z + 2.8), .22, .16)
    beam(G, STEEL, (*(q - across * .3), Z + 6.6), (*(q - across * .3), Z + 9.0), .2, .16)
rail(G, bar[1] - across * .08, bar[2] - across * .08, Z, 1.0)
rail(G, bar[1] - across * 1.9, bar[1] - across * .08, Z, 1.0)
LOW, SILL, PARA, TOP = Z + 2.75, Z + 4.0, Z + 7.15, Z + 9.35
ws = walls(G, bar)
for w in ws:
    w.face(WHITE, 0, w.L, LOW, PARA)
    w.box(WHITE, 0, w.L, PARA, PARA + .06, -.25, .02)
face(G, WHITE, *[(*p, LOW) for p in bar[::-1]])
flat(G, ROOF, bar, Z + 6.55)
for w in ws:
    face(G, WHITE, w.p(w.L, Z + 6.5, -.25), w.p(0, Z + 6.5, -.25), w.p(0, PARA, -.25), w.p(w.L, PARA, -.25))
street = side(ws, *across)
window(street, .9, LEN / 2 - .35, SILL, SILL + 1.35, 9)
window(street, LEN / 2 + .35, LEN - .9, SILL, SILL + 1.35, 9)
for w in ws:                                   # closed ends rising to the roof slab
    if w.L < 6:
        west_first = V(w.p(0, 0)[:2]).dot(across) < V(w.p(w.L, 0)[:2]).dot(across)
        u0, u1 = (w.L - 2.9, w.L) if west_first else (0, 2.9)
        w.box(WHITE, u0, u1, PARA, TOP, -.25, 0)
        window(w, w.L / 2 - 1.1, w.L / 2 + .5, SILL, SILL + 1.35, 2)
slab = [bar[1] - across * 2.9, bar[1], bar[2], bar[2] - across * 2.9]
for w in walls(G, slab):
    w.face(WHITE, 0, w.L, Z + 9.0, TOP)
face(G, LIGHT, *[(*p, Z + 9.0) for p in slab[::-1]])
flat(G, ROOF, slab, TOP)
street.box(WHITE, LEN / 2 - .1, LEN / 2 + .1, PARA, Z + 9.0, -2.9, -.1)
for poly, tint in (([(22.4, -67.0), (22.8, -63.9), (28.6, -64.8), (28.1, -67.9)], WHITE), ([(20.3, -80.6), (20.8, -77.4), (26.3, -78.2), (25.8, -81.4)], WHITE)):
    tower = block(G, poly, Z, Z + 9.7, tint)    # staircase towers on the garden side
    w = side(tower, -1, .14)
    for f in range(3):
        window(w, .5, w.L - .5, Z + 1.2 + 2.9 * f, Z + 1.9 + 2.9 * f, 2)
garden = side(ws, *-across)
for u0, u1 in ((.8, 4.6), (9.0, 14.8), (18.6, LEN - .8)):
    window(garden, u0, u1, SILL + .2, SILL + 1.35, max(2, round((u1 - u0) / 1.2)))
for k, m in ((.3, CLAY), (.72, STEEL)):          # coloured roof garden walls
    c = bar[0] + along * LEN * k + across * 1.0
    block(G, [c, c + across * 1.2, c + across * 1.2 + along * 3.4, c + along * 3.4], Z + 6.6, Z + 8.6, m, bottom=Z + 6.56)

# ---- Le Corbusier: Citrohan house, Bruckmannweg 2 ----------------------------------------------------------------------------
G = 'Citrohan house'
Z = ground(7, -85) + .1
poly = turned([(3.3, -90.6), (9.9, -91.6), (11.5, -80.4), (4.8, -79.4)])
ws = walls(G, poly)
for w in ws:
    w.face(ROSE, 0, w.L, Z - 6, Z + 9.1)
    w.face(ROSE, 0, w.L, Z + 10.9, Z + 11.5)
    face(G, ROSE, w.p(w.L, Z + 10.9, -.25), w.p(0, Z + 10.9, -.25), w.p(0, Z + 11.5, -.25), w.p(w.L, Z + 11.5, -.25))
    w.shelf(ROSE, 0, w.L, Z + 10.9, -.25, 0)
    w.box(COPING, -.04, w.L + .04, Z + 11.48, Z + 11.58, -.27, .05)
flat(G, ROOF, poly, Z + 8.5)
south, north, est, wst = side(ws, -.14, -1), side(ws, .14, 1), side(ws, 1, -.14), side(ws, -1, .14)
for w in ws:
    w.box(ROSE, 0, .35, Z + 9.1, Z + 10.9, -.25, 0)
    w.box(ROSE, w.L - .35, w.L, Z + 9.1, Z + 10.9, -.25, 0)
    face(G, ROSE, w.p(w.L, Z + 8.5, -.25), w.p(0, Z + 8.5, -.25), w.p(0, Z + 9.1, -.25), w.p(w.L, Z + 9.1, -.25))
    w.shelf(ROSE, 0, w.L, Z + 9.1, -.25, 0, up=True)
half = [V(south.p(0, 0)[:2]).lerp(V(north.p(north.L, 0)[:2]), .5), V(south.p(south.L, 0)[:2]).lerp(V(north.p(0, 0)[:2]), .5), V(north.p(0, 0)[:2]), V(north.p(north.L, 0)[:2])]
for w in walls(G, turned(half)):                # closed half of the top storey
    w.face(ROSE, 0, w.L, Z + 8.5, Z + 11.5)
flat(G, ROOF, turned(half), Z + 11.45)
for f in range(4):
    z = Z + 1.0 + 2.8 * f
    window(est, est.L - 4.1, est.L - .9, z, z + 1.25, 2)
    if f < 3:
        window(wst, .9, 3.4, z, z + 1.25, 2)
        window(north, 1.0, 4.0, z, z + 1.25, 2)
window(south, .7, south.L - .7, Z + 3.0, Z + 7.6, 4, bar=.5)
window(south, .7, south.L - 2.4, Z + .7, Z + 2.2, 3)
south.box(ROSE, .3, south.L - .3, Z + 2.6, Z + 2.8, 0, 1.1)
rail(G, south.p(.3, 0, 1.05)[:2], south.p(south.L - .3, 0, 1.05)[:2], Z + 2.8)

# ---- Mart Stam: three terraced houses, Am Weißenhof 24-28 -------------------------------------------------------------------------
G = 'Stam terrace'
Z = ground(11, 83) + .4
poly = [(5.2, 72.3), (10.1, 69.7), (11.6, 72.4), (14.9, 70.6), (24.5, 88.0), (16.4, 92.5)]
ws = block(G, poly, Z, Z + 6.5, BLUE)
west, east = side(ws, -.87, .48), side(ws, .87, -.48)
span = west.L / 3
for k in range(3):
    u = span * k
    window(west, u + .5, u + span / 2 - .2, Z + 4.3, Z + 5.9, 3)
    window(west, u + span / 2 + .2, u + span - .5, Z + 4.3, Z + 5.9, 3)
    window(west, u + .7, u + 3.2, Z + 1.5, Z + 2.5, 3)
    door(west, u + 4.7, Z + .5, 1.0, 2.1, DOOR, canopy=1.1)
    for j in range(4):
        west.box(STEP, u + 4.0, u + 5.4, Z - 3, Z + .5 - .17 * j, 0, 1.0 + .3 * j)
    rail(G, west.p(u + 5.4, 0, .1)[:2], west.p(u + 5.4, 0, 1.9)[:2], Z + .4)
span = east.L / 3
for k in range(3):
    u = span * k
    for z, h, n in ((Z + 3.6, 1.9, 4), (Z + .5, 2.2, 4)):
        window(east, u + .4, u + span - .4, z, z + h, n, m=LIGHT, bar=.35)
    window(east, u + .4, u + span - .4, Z - 1.9, Z - .6, 4, m=LIGHT)
    east.box(BLUE, u + .2, u + span - .2, Z + .1, Z + .28, 0, 1.2)
    rail(G, east.p(u + .2, 0, 1.15)[:2], east.p(u + span - .2, 0, 1.15)[:2], Z + .28)
end = side(ws, .48, .87)
end.face(OFF, 0, end.L, Z - 6, Z + 6.4, .01)
for w, u0, u1 in ((west, .1, 4.6), (end, end.L - 5, end.L - .1)):   # glazed wind screen on the roof
    w.box(LIGHT, u0, u1, Z + 6.6, Z + 8.2, -.12, -.06)
    for k in range(5):
        a = u0 + (u1 - u0) * k / 5
        w.face(GLASS, a + .08, a + (u1 - u0) / 5 - .08, Z + 6.7, Z + 8.1, -.05)

# ---- Josef Frank: double house, Rathenaustraße 13-15 ------------------------------------------------------------------------------------
G = 'Frank double house'
Z = ground(22, 57) + .3
a, b, c, d = V((22.8, 68.4)), V((14.5, 48.8)), V((22.2, 45.6)), V((30.5, 65.1))
out = (c - b).normalized()
block(G, [a, b, c, d], Z, Z + 3.2, WHITE)
upper = block(G, [a, b, c - out * 1.5, d - out * 1.5], Z + 3.2, Z + 6.5, WHITE, bottom=Z + 3.15)
low = side(walls(G, turned([a, b, c, d])), *out)
high, back = side(upper, *out), side(upper, *-out)
rail(G, low.p(.1, 0, -.1)[:2], low.p(low.L - .1, 0, -.1)[:2], Z + 3.25, 1.0)
for k in range(2):
    u, s = high.L / 2 * k, high.L / 2
    for p, q, z0, n in ((.7, 1.6, 3.4, 1), (3.0, 3.9, 3.4, 1), (4.6, 6.4, 4.2, 3), (7.3, 9.6, 4.2, 3)):
        window(high, u + p, u + q, Z + z0, Z + 5.7, n, m=LIGHT)
    for p, q in ((.8, 3.6), (4.4, 6.2), (7.0, 9.8)):
        window(low, u + p, u + q, Z + .4, Z + 2.5, 3, m=LIGHT)
    for p, q in ((1.0, 2.4), (4.0, 5.4), (7.4, 9.4)):
        window(back, u + p, u + q, Z + 4.2, Z + 5.4, 2, m=LIGHT)
        if p != 4.0:
            window(back, u + p, u + q, Z + 1.2, Z + 2.4, 2, m=LIGHT)
    door(back, u + 4.7, Z + .1)
high.box(WHITE, high.L / 2 - .1, high.L / 2 + .1, Z + 3.2, Z + 5.6, 0, 1.45)

# ---- Peter Behrens: terraced apartment house, Am Weißenhof 30-32 and Hölzelweg 3-5 ----------------------------------------------------------
G = 'Behrens terraces'
parts = (([(13.4, 105.3), (7.4, 99.2), (0.8, 105.6), (6.1, 111.0), (11.5, 105.8), (12.2, 106.5)], 1, 4.2),
         ([(15.6, 110.2), (12.2, 106.5), (11.5, 105.8), (5.6, 111.5), (13.7, 119.9), (19.6, 114.2)], 4, 12.9),
         ([(25.2, 100.7), (15.6, 110.2), (19.6, 114.2), (18.6, 115.2), (20.3, 116.9), (30.9, 106.5)], 3, 9.8),
         ([(30.4, 106.0), (25.2, 100.7), (28.6, 97.4), (33.9, 102.8)], 4, 12.9),
         ([(33.9, 102.8), (28.6, 97.4), (27.4, 98.6), (24.8, 96.0), (30.1, 90.8), (35.8, 96.5), (35.3, 97.0), (37.6, 99.4)], 2, 6.7))
Z = ground(20, 106) + .5
hidden = lambda p, own, z: any(z < h + Z and q is not own and inside(p, q) for q, _, h in parts)


def inside(p, poly):
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


for poly, floors, h in parts:
    ws = block(G, poly, Z, Z + h, CREAM, edge=CREAM)
    for w in ws:
        if w.L < 3:
            continue
        n = max(1, round(w.L / 2.1))
        for f in range(floors):
            for k in range(n):
                u, z = w.L * (k + .5) / n, Z + 1.35 + 3.0 * f
                if hidden(w.p(u, 0, .5)[:2], poly, z):
                    continue
                window(w, u - .5, u + .5, z, z + 1.35, 2, m=LIGHT, bar=.5)
    if floors in (1, 2, 3):                     # terrace railing on the lower roofs
        for w in ws:
            if w.L > 3 and not hidden(w.p(w.L / 2, 0, .5)[:2], poly, Z + h):
                rail(G, w.p(.1, 0, -.12)[:2], w.p(w.L - .1, 0, -.12)[:2], Z + h + .1, .8, wires=2)
street = side(walls(G, turned(parts[2][0])), .7, .7)
for u in (2.2, 10.5):
    street.box(CREAM, u - 1.3, u + 1.3, Z + 2.7, Z + 2.88, 0, 1.5)
    street.face(CREAM, u - .7, u + .7, Z, Z + 9.3, .02)
    door(street, u, Z + .2, 1.0, 2.1, DOOR, canopy=0)
    for z in (3.4, 6.4):
        window(street, u - .25, u + .25, Z + z, Z + z + 2.3, 1, o=.02, m=LIGHT, bar=.5)
corner = side(walls(G, turned(parts[1][0])), -.7, .7)
door(corner, corner.L / 2 + 1.1, Z + .1, 1.0, 2.1, DOOR, canopy=1.3)

# ---- Hans Scharoun: the curved house, Hölzelweg 1 ---------------------------------------------------------------------------------------------
G = 'Scharoun house'
Z = ground(44, 82) + .5
arc = lambda cx, cy, r, a0, a1, n: [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
bay = arc(43.5, 80.0, 3.4, 215, 325, 10)        # rounded living room towards the garden
ground_floor = turned([(41.8, 86.0), (37.6, 81.2), (40.1, 78.8)] + bay + [(49.7, 82.0), (47.6, 83.9), (49.7, 86.1), (46.9, 88.7), (45.0, 88.5)])
low = block(G, ground_floor, Z, Z + 3.1, WHITE)
for w in low:
    if w.L < .8:
        w.box(LIGHT, 0, w.L, Z + .55, Z + 2.35, 0, .04)
        w.face(GLASS, .04, w.L - .04, Z + .65, Z + 2.25, .06)
    elif w.L > 2 and w.n.y < 0:
        window(w, .4, w.L - .4, Z + .6, Z + 2.3, 3, m=LIGHT)
a, b, c, d = V((37.7, 81.2)), V((41.2, 77.9)), V((47.6, 84.6)), V((44.0, 88.0))
hi, lo = Z + 6.6, Z + 5.7                       # upper floor below a roof that slopes to one side
for (p, zp), (q, zq) in (((a, hi), (b, hi)), ((b, hi), (c, lo)), ((c, lo), (d, lo)), ((d, lo), (a, hi))):
    w = Wall(G, p, q)
    face(G, WHITE, w.p(0, Z + 3.1), w.p(w.L, Z + 3.1), w.p(w.L, zq), w.p(0, zp))
face(G, ROOF, *[(*p, z + .22) for p, z in ((a, hi), (b, hi), (c, lo), (d, lo))])
eave = [(b - (a - b).normalized() * 0, hi), (c, lo)]
o = (b - a).normalized() * 1.1                  # projecting roof edge with its orange underside
face(G, ORANGE, (*a, hi), (*d, lo), (*(c + o), lo), (*(b + o), hi))
face(G, ROOF, (*b, hi + .22), (*(b + o), hi + .22), (*(c + o), lo + .22), (*c, lo + .22))
rim = [(a, hi), (b + o, hi), (c + o, lo), (d, lo)]
for (p, zp), (q, zq) in zip(rim, rim[1:] + rim[:1]):
    face(G, WHITE, (*p, zp), (*q, zq), (*q, zq + .23), (*p, zp + .23))
w = Wall(G, b, c)
window(w, .5, w.L - .4, Z + 3.4, Z + 5.4, 6, m=LIGHT)
for p, q in zip(bay, bay[1:]):
    rail(G, p, q, Z + 3.2, 1.0, LIGHT)
rail(G, bay[-1], (49.7, 82.0), Z + 3.2, 1.0, LIGHT)
porch = [(46.4, 77.6), (50.2, 77.9), (52.4, 80.3), (49.9, 82.2)]    # covered garden terrace
for w in walls(G, turned(porch)):
    w.face(WHITE, 0, w.L, Z + 2.62, Z + 2.9)
face(G, ORANGE, *[(*p, Z + 2.62) for p in turned(porch)[::-1]])
flat(G, ROOF, turned(porch), Z + 2.9)
for p in ((50.0, 78.2), (52.0, 80.3)):
    beam(G, WHITE, (*p, Z - 3), (*p, Z + 2.62), .14)
stair = arc(45.6, 86.2, 2.75, -15, 165, 14)     # quarter-round staircase with its spiralling top
for k, (p, q) in enumerate(zip(stair, stair[1:])):
    z = lambda i: Z + 6.9 - 1.9 * max(0, (7 - i) / 7) ** 1.5
    face(G, WHITE, (*p, Z - 6), (*q, Z - 6), (*q, z(k + 1)), (*p, z(k)))
    face(G, ROOF, (*p, z(k)), (*q, z(k + 1)), (45.6, 86.2, Z + 6.3))
face(G, WHITE, (*stair[-1], Z + 3.1), (*stair[0], Z + 3.1), (*stair[0], Z + 5), (45.6, 86.2, Z + 6.3), (*stair[-1], Z + 6.9))
entry = Wall(G, (49.7, 86.1), (46.9, 88.7))      # porch and steps towards the street, beside the round stairs
entry.box(WHITE, .35, 2.05, Z - 6, Z + 2.95, 0, .7)
entry.box(LIGHT, .72, 1.68, Z + .05, Z + 2.25, .68, .74)
entry.face(DOOR, .8, 1.6, Z + .08, Z + 2.17, .76)
for j in range(4):
    entry.box(STEP, .4, 2.0, Z - 4, Z - .17 * j, .7, 1.4 + .3 * j)

# ---- Victor Bourgeois: private house, Friedrich-Ebert-Straße 118 --------------------------------------------------------------------------------------
G = 'Bourgeois house'
Z = ground(-103, -96) + .2
ws = block(G, [(-108.0, -100.8), (-104.6, -100.6), (-104.6, -99.0), (-98.2, -98.7), (-98.5, -90.7), (-105.3, -91.0), (-105.3, -92.5), (-108.3, -92.6)], Z, Z + 6.6, SALMON)
for x, y in ((0, -1), (0, 1), (1, 0), (-1, 0)):
    w = side(ws, x, y)
    for z in (Z + .7, Z + 3.9):
        window(w, w.L * .12, w.L * .42, z, z + 1.45, 2, m=LIGHT)
        window(w, w.L * .56, w.L * .86, z, z + 1.45, 2, m=LIGHT)
q = [(-104.6 + 1.5 * math.cos(t), -99.0 + 1.5 * math.sin(t)) for t in [-math.pi / 2 + math.pi / 2 * k / 8 for k in range(9)]]
for p, r in zip(q, q[1:]):                      # quarter-round balcony in the corner
    face(G, SALMON, (*p, Z + 3.1), (*r, Z + 3.1), (*r, Z + 4.1), (*p, Z + 4.1))
    face(G, SALMON, (*r, Z + 3.1), (*p, Z + 3.1), (-104.6, -99.0, Z + 3.1))
    face(G, ROOF, (*p, Z + 3.3), (*r, Z + 3.3), (-104.6, -99.0, Z + 3.3))
    face(G, SALMON, (*r, Z + 3.3), (*p, Z + 3.3), (*p, Z + 4.1), (*r, Z + 4.1))

# ---- Adolf Gustav Schneck: Bruckmannweg 1 and Friedrich-Ebert-Straße 114 --------------------------------------------------------------------------------
G = 'Schneck houses'
for poly, annex, h in (([(-15.2, -80.3), (-16.6, -89.6), (-8.6, -90.8), (-7.2, -81.5)], [(-16.6, -89.6), (-18.5, -89.3), (-17.8, -84.9), (-15.9, -85.2)], 3.0),
                       ([(-69.3, -92.4), (-57.4, -91.8), (-57.8, -83.3), (-69.8, -83.9)], [(-69.1, -92.4), (-69.0, -94.3), (-64.0, -94.1), (-64.1, -92.2)], 2.9)):
    cx, cy = sum(p[0] for p in poly) / 4, sum(p[1] for p in poly) / 4
    Z = ground(cx, cy) + .3
    ws = block(G, poly, Z, Z + 6.7, OFF)
    porch = block(G, annex, Z, Z + h, OFF)
    for w in ws:
        n = 3 if w.L > 9 else 2
        for f in range(2):
            for k in range(n):
                u = w.L * (k + .5) / n
                if f == 0 and inside(w.p(u, 0, .6)[:2], annex):
                    continue
                window(w, u - .85, u + .85, Z + .9 + 2.9 * f, Z + 2.3 + 2.9 * f, 2, m=LIGHT)
    w = max(porch, key=lambda w: (V(w.p(w.L / 2, 0)[:2]) - V((cx, cy))).length)
    door(w, w.L / 2, Z + .1, canopy=.8)

settle(*RELIEF)
finish('weissenhof', '48.8005532, 9.1772977; x east, y north, z = 0 at 335.4 m above sea level',
       'Outlines © OpenStreetMap contributors (ODbL); heights, colours and façades after photographs',
       (('1 Le Corbusier houses', (62, -101, -2), (24, -76, 1.5), 34), ('2 Mies block', (-74, -26, 4), (-20, 4, 6), 30),
        ('3 Behrens, Stam, Scharoun', (72, 58, 14), (22, 92, 2), 32), ('4 Whole estate', (110, -170, 120), (-8, -5, 0), 32),
        ('5 Oud terrace', (-44, -32, 5), (-19, -57, 2.5), 34), ('6 Stam and Behrens street side', (-22, 74, 6), (14, 90, 3), 28),
        ('7 Scharoun house', (56, 62, 4), (45, 82, 0), 34), ('8 Scharoun street side', (62, 98, 1), (46, 85, 0), 34)),
       ground=(.16, .21, .09), sun=(50, -40), relief=RELIEF)

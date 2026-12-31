"""Build the Flora & Fauna pavilion of the 1977 garden show from its OpenStreetMap outline; façades follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mathutils.geometry import tessellate_polygon
from landmark_building import V, Wall, batches, beam, face, finish, flat, mat, settle, start, turned, turning, walls

start('Flora & Fauna')

STEEL = mat('Grey steel tubes', (.36, .37, .38), .5, .4)
FRAME = mat('Grey window frames', (.27, .285, .30), .6, .2)
PANEL = mat('Grey panels', (.33, .345, .36), .75)
GLASS = mat('Dark glazing', (.045, .06, .065), .12, .3)
TEAL = mat('Turquoise roof edge', (.13, .42, .38), .6)
ROOF = mat('Gravel roof', (.30, .29, .27), .95)
SOFFIT = mat('Dark soffit', (.10, .115, .115), .9)
SLATE = mat('Dark roof light', (.055, .06, .065), .5, .2)
CONCRETE = mat('Concrete', (.40, .385, .35), .93)
BRICK = mat('Brick paving', (.27, .16, .125), .93)
WOOD = mat('Beer garden wood', (.34, .17, .07), .8)
WHITE = mat('White canvas', (.80, .79, .76), .9)
RED = mat('Red canvas', (.62, .04, .035), .8)
BLUE = mat('Blue deck chairs', (.03, .10, .42), .8)
ORANGE = mat('Orange machine', (.80, .33, .03), .6)
GLOBE = mat('Lamp globe', (.86, .86, .82), .4)

# OSM way 139554091, © OpenStreetMap contributors (ODbL), metres around 48.79685, 9.20511.
# The outline sits on the 1.775 m grid of the roof frame, turned 37.7° from east.
M, C, S = 1.775, math.cos(math.radians(37.7)), math.sin(math.radians(37.7))
P = lambda a, b: (a * C - b * S, a * S + b * C)
A = lambda i: 15.35 - M * i
B = lambda j: 4.05 - M * j
DEEP, H = -6, 2.95
steps = [(A(0), B(8)), (A(0), B(4)), (A(1), B(4)), (A(1), B(3)), (A(2), B(3)), (A(2), B(2)), (A(3), B(2)), (A(3), B(1)), (A(4), B(1)), (A(4), B(0)),
         (A(11), B(0)), (A(11), B(1)), (A(12) - .3, B(1)), (A(12) - .3, B(5)), (A(13), B(5)), (A(13), -10.9), (-6.7, -10.9), (-6.7, -13), (A(10), -13), (A(10), -11.65),
         (A(5) - .4, -11.65), (A(5) - .4, B(8))]


def inset(poly, d):
    out = []
    for p, q, r in zip(poly[-1:] + poly[:-1], poly, poly[1:] + poly[:1]):
        e, f = (V(q) - V(p)).normalized(), (V(r) - V(q)).normalized()
        out.append(tuple(V(q) + V((-e.y, e.x)) * d + V((-f.y, f.x)) * d))
    return out


# ---- glass walls below the jagged roof ----------------------------------------------------------------------------------------------------------------------
G = 'Pavilion'
core = [P(*p) for p in inset(steps, .95)]
for i, w in enumerate(walls(G, core)):
    w.face(CONCRETE, 0, w.L, DEEP, .1)
    solid = i in (15, 16, 17, 18)                                          # kitchen and toilets
    w.face(PANEL if solid else GLASS, 0, w.L, .1, H)
    n = max(1, round(w.L / 1.05))
    for k in range(n + 1):
        u = min(max(w.L * k / n, .04), w.L - .04)
        w.box(FRAME, u - .04, u + .04, .1, H, 0, .07)
    for z in (.1, 1.05, 1.95, 2.5) if not solid else (2.2,):
        w.box(FRAME, 0, w.L, z, z + .07, 0, .06)
    if solid:
        w.face(GLASS, .1, w.L - .1, 2.3, 2.8, .02)
doors = Wall(G, P(A(4) - .95, B(0) - .95), P(A(11) + .95, B(0) - .95))
for u in (1.2, 2.25, 7.2, 8.25):
    doors.box(FRAME, u - .5, u + .5, .1, 2.3, .02, .1)
    doors.face(GLASS, u - .4, u + .4, .2, 1.0, .11)
    doors.face(GLASS, u - .4, u + .4, 1.1, 2.2, .11)
wc = Wall(G, P(A(0) - .95, B(8) + .95), P(A(0) - .95, B(4) - .95))
wc.box(PANEL, .3, wc.L - .3, .1, 2.2, .02, .1)
wc.box(ORANGE, wc.L - 1.7, wc.L - .7, .9, 1.95, .1, .5)

# ---- jagged roof slab ----------------------------------------------------------------------------------------------------------------------------------------
R = 'Roof'
edge = [P(*p) for p in steps]
for w in walls(R, edge):
    w.face(TEAL, 0, w.L, H, H + .48)
    w.box(TEAL, -.03, w.L + .03, H + .4, H + .5, -.12, .04)
flat(R, ROOF, edge, H + .42)
for t in tessellate_polygon([[V((*p, 0)) for p in edge]]):
    a, b, c = (V(edge[i]) for i in t)
    t = t if (b - a).cross(c - a) < 0 else t[::-1]
    face(R, SOFFIT, *[(*edge[i], H) for i in t])

# ---- space frame: square-based pyramids of steel tube, stacked to a lopsided peak -------------------------------------------------------------------------------
F = 'Space frame'
Z, T = H + .62, 1.35
drawn = set()


def tube(p, q, w=.075):
    key = tuple(sorted((tuple(round(c, 1) for c in p), tuple(round(c, 1) for c in q))))
    if key not in drawn:
        drawn.add(key)
        beam(F, STEEL, (*P(p[0], p[1]), p[2]), (*P(q[0], q[1]), q[2]), w)


def inside(a, b):
    hit = False
    for (x0, y0), (x1, y1) in zip(steps, steps[1:] + steps[:1]):
        if (y0 > b) != (y1 > b) and a < x0 + (b - y0) / (y1 - y0) * (x1 - x0):
            hit = not hit
    return hit


def layer(cells, z, oa=0, ob=0):
    "cells are (column, row) of the grid; oa, ob shift the layer by half cells"
    cells = set(cells)
    top = lambda i, j: (A(i + .5) + oa, B(j + .5) + ob, z + T)
    for i, j in cells:
        c = [(A(i) + oa, B(j) + ob, z), (A(i + 1) + oa, B(j) + ob, z), (A(i + 1) + oa, B(j + 1) + ob, z), (A(i) + oa, B(j + 1) + ob, z)]
        for k in range(4):
            tube(c[k], c[(k + 1) % 4])
            tube(c[k], top(i, j), .06)
        if (i + 1, j) in cells:
            tube(top(i, j), top(i + 1, j))
        if (i, j + 1) in cells:
            tube(top(i, j), top(i, j + 1))


cells = [(i, j) for i in range(-1, 15) for j in range(-1, 11) if inside(A(i + .5), B(j + .5))]
over = [(10, -1), (9, -1), (8, -1), (11, 0), (12, 2), (12, 3), (-1, 5), (-1, 6), (-1, 7)]                        # cells beyond the roof edge
layer(cells + over, Z)
half = M / 2
layer([(i, j) for i in range(6, 10) for j in range(3, 7)], Z + T, -half, -half)                                    # each layer stands on the tips below
layer([(i, j) for i in range(6, 8) for j in range(4, 6)], Z + 2 * T, -M, -M)
tip = (A(7.4), B(5.9))
peak = (*tip, Z + 3 * T + 1.5)
for i in range(6, 8):
    for j in range(4, 6):
        tube((A(i + .5) - M, B(j + .5) - M, Z + 3 * T), peak)
beam(F, STEEL, (*P(*tip), Z + 2 * T), (*P(*tip), peak[2] + 2.9), .07)
top = (*P(A(7.45), B(5.7)), Z + 2.9 * T)                                      # dark roof light inside the frame
foot = [P(A(6.2), B(7.1)), P(A(6.2), B(3.4)), P(A(9.8), B(3.4)), P(A(9.8), B(7.1))]
for a, b in zip(foot, foot[1:] + foot[:1]):
    face(R, SLATE, (*a, H + .42), (*b, H + .42), top)
for a, b, dx, dy in ((A(10.5), B(-.5), .9, .9), (A(0) + .9, B(6.5), .9, .9), (A(12), B(3), .9, .9)):                 # columns that fork to carry the frame
    x, y = P(a, b)
    turning(F, CONCRETE, x, y, [(.75, DEEP), (.75, .1), (.25, .5), (0, .5)], 10, False)
    beam(F, STEEL, (x, y, .4), (x, y, 1.9), .16)
    for sa in (-1, 1):
        for sb in (-1, 1):
            beam(F, STEEL, (x, y, 1.85), (*P(a + sa * half, b + sb * half), Z), .1)

# ---- beer garden: paved terrace with benches, parasols and lamps -------------------------------------------------------------------------------------------------
T0, LIFT = 'Beer garden', .55                                                # the terrace stands above the path through the park
O = (-15.2, -2.5)
rim = [(O[0] + 8.0 * math.cos(math.pi * k / 10), O[1] + 8.4 * math.sin(math.pi * k / 10)) for k in range(20)]
gate = (0, 1, 19)
for k, w in enumerate(walls(T0, rim)):
    w.face(CONCRETE, 0, w.L, DEEP, .45)
    if k not in gate:
        w.box(CONCRETE, 0, w.L, .45, .8, -.3, 0)
flat(T0, BRICK, rim, .45)
Y = 'Forecourt'
apron = [P(*p) for p in (*inset(steps, .9)[:10][::-1], (A(0) + 2.6, B(8)), (A(0) + 2.6, B(4) + 1.2), (A(4) + 1.2, B(0) + 2.6), (A(13), B(0) + 2.6), (A(13), B(5)), (A(12) - .3, B(5)), (A(12) - .3, B(1)), (A(11), B(1)), (A(11), B(0)))]
flat(Y, BRICK, turned(apron), .06)
for w in walls(Y, turned(apron)):
    w.face(CONCRETE, 0, w.L, DEEP, .06)
for k in range(5):                                                          # steps from the pavilion up to the terrace
    x = O[0] + 7.7 + k * .34
    for q in walls(Y, [(x, O[1] - 1.8), (x + .34, O[1] - 1.8), (x + .34, O[1] + 1.8), (x, O[1] + 1.8)]):
        q.face(CONCRETE, 0, q.L, DEEP, 1.0 - .17 * (k + 1))
    flat(Y, CONCRETE, [(x, O[1] - 1.8), (x + .34, O[1] - 1.8), (x + .34, O[1] + 1.8), (x, O[1] + 1.8)], 1.0 - .17 * (k + 1))


def bench(x, y, turn):
    c, s = math.cos(turn), math.sin(turn)
    q = lambda u, v: (O[0] + x + u * c - v * s, O[1] + y + u * s + v * c)
    for v, w, z in ((0, .75, 1.2), (-.72, .3, .9), (.72, .3, .9)):
        beam(T0, WOOD, (*q(-1.1, v), z), (*q(1.1, v), z), w, .07)
        for u in (-.85, .85):
            beam(T0, WOOD, (*q(u, v), .45), (*q(u, v), z), .08, w * .8)


def parasol(x, y, m, closed):
    x, y = O[0] + x, O[1] + y
    beam(T0, FRAME, (x, y, .45), (x, y, 3.2), .06)
    turning(T0, m, x, y, [(.16, 1.5), (.26, 1.7), (.17, 2.8), (.05, 3.35), (0, 3.4)] if closed else [(0, 2.75), (1.5, 2.55), (1.5, 2.62), (0, 3.2)], 8, False)


for x, y, t in ((-3.6, -3.6, .7), (-.4, -5, .1), (-4.8, .4, 1.5), (-3.2, 4.2, -.7), (.6, 5.2, 0), (0, 0, .4), (3.6, 3.6, .7), (3.4, -3.4, -.6), (.4, 2.6, .2), (-1.8, -2, .5)):
    bench(x, y, t)
for x, y, m, shut in ((-5.6, -2, WHITE, 1), (-2, -4.2, WHITE, 1), (-4.3, 2.6, WHITE, 1), (-1.3, 4.0, RED, 0), (2.0, 4.6, RED, 0), (1.9, -1.6, WHITE, 1), (4.9, 1.6, RED, 0)):
    parasol(x, y, m, shut)
for x, y in ((-6.4, 3.4), (2.4, -6.9)):
    beam(T0, FRAME, (O[0] + x, O[1] + y, .4), (O[0] + x, O[1] + y, 3.9), .1)
    turning(T0, GLOBE, O[0] + x, O[1] + y, [(.02, 3.85), (.26, 4.0), (.34, 4.2), (.26, 4.42), (0, 4.52)], 10)
for k in range(4):                                                          # deck chairs on the sunny side
    x, y = O[0] - 3 + k * 1.25, O[1] - 6.9 + abs(k - 1.5) * .25
    beam(T0, BLUE, (x, y - .55, .75), (x, y + .5, 1.45), .6, .04)
    for s in (-.3, .3):
        beam(T0, WOOD, (x + s, y + .55, .45), (x + s, y - .25, 1.2), .05)

for (group, _), (vs, _, _) in batches.items():
    if group == T0:
        vs[:] = [(x, y, z + LIFT if z > DEEP else z) for x, y, z in vs]

XS = [-60, -40, -20, 0, 20, 40, 60]
Z0 = 227.4
ROWS = [[z - Z0 for z in row] for row in (
    (230.1, 229.7, 228.8, 228.3, 228.3, 228.7, 228.9), (229.6, 229.2, 228.4, 227.8, 227.8, 228.0, 228.1), (229.6, 228.9, 228.1, 227.5, 227.3, 227.4, 227.4),
    (229.7, 228.9, 228.0, 227.2, 226.8, 226.6, 226.5), (230.1, 229.0, 228.0, 227.0, 226.4, 225.9, 225.6), (230.6, 229.3, 228.1, 226.9, 226.1, 225.3, 224.8),
    (231.4, 229.9, 228.5, 227.1, 226.1, 225.1, 224.5))]
settle(XS, XS, ROWS)
finish('flora-fauna', (48.79685, 9.20511), 'OSM way 139554091 © OpenStreetMap contributors, ODbL', [
    ('1 From the north', (14, 30, 2.6), (0, 0, 3.4), 30), ('2 From the tram stop', (34, -14, 3), (2, -2, 3.6), 34), ('3 From the beer garden', (-34, -20, 2.4), (-4, -2, 3.8), 34),
    ('4 From above', (-22, 34, 28), (-4, -2, 1), 34), ('5 Entrance', (9, 19, 1.9), (1, 4, 2.8), 26), ('6 Frame', (16, -26, 9), (2, -3, 5), 40)],
    ground=(.12, .19, .06), relief=(XS, XS, ROWS))

"""Build the Mineralbad Berg after its 2020 renovation from its OpenStreetMap outline; façades follow photographs and the architects' ground plan."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, mat, pick, settle, start, turned, turning, walls

start('Mineralbad Berg')

MOSAIC = [mat(n, c, .35, .1) for n, c in (('Blue mosaic', (.115, .175, .265)), ('Light blue mosaic', (.145, .21, .30)), ('Dark blue mosaic', (.09, .14, .22)))]
GLASS = mat('Clear glazing', (.075, .115, .125), .12, .3)
UPPER = mat('Upper glazing', (.13, .21, .23), .12, .3)
WHITE = mat('White frame', (.74, .74, .71), .8)
RENDER = mat('Light render', (.60, .60, .57), .92)
STEEL = mat('Grey window frames', (.30, .315, .325), .5, .3)
RAIL = mat('Light blue balcony', (.42, .60, .68), .5)
TILES = mat('Dark roof tiles', (.075, .075, .08), .7)
SOLAR = mat('Solar panels', (.02, .03, .055), .2, .4)
SOFFIT = mat('White soffit', (.66, .66, .63), .9)
STONE = mat('Light stone paving', (.56, .53, .47), .93)
RIM = mat('Pool edge', (.70, .69, .65), .85)
WATER = mat('Mineral water', (.06, .33, .31), .12, .1)
WOOD = mat('Weathered timber', (.17, .115, .08), .85)
CABIN = mat('Red timber cabins', (.30, .095, .04), .8)
LOUNGER = mat('Red loungers', (.55, .10, .05), .8)
CONCRETE = mat('Exposed concrete', (.46, .455, .44), .93)
GREEN = mat('Green roof', (.15, .21, .075), .97)
CANVAS = mat('Blue canvas', (.03, .10, .40), .8)
GLOBE = mat('Lamp globe', (.86, .86, .82), .4)

# OSM ways 100682671 and 1446033094, © OpenStreetMap contributors (ODbL), metres around 48.79583, 9.20619
DEEP, H, MID = -8, 5.7, 2.85
O, M0, W1, I, K, E1, E2 = (9.6, 77.8), (-54.28, 44.79), (-47.2, 31.1), (-2.0, 54.5), (17.3, 31.7), (43.2, -4.6), (59.0, 7.4)
body = [O, M0, W1, I, K, E1, E2]


def outset(poly, d):
    out = []
    for p, q, r in zip(poly[-1:] + poly[:-1], poly, poly[1:] + poly[:1]):
        e, f = (V(q) - V(p)).normalized(), (V(r) - V(q)).normalized()
        n = V((e.y, -e.x)) + V((f.y, -f.x))
        out.append(tuple(V(q) + n * (2 * d / n.dot(n))))
    return out


def glazed(w, u0, u1, z0, z1, o=0, bay=1.3, bars=(), m=GLASS, frame=STEEL, thick=.05):
    w.face(m, u0, u1, z0, z1, o)
    n = max(1, round((u1 - u0) / bay))
    for k in range(n + 1):
        u = min(max(u0 + (u1 - u0) * k / n, u0 + thick), u1 - thick)
        w.box(frame, u - thick, u + thick, z0, z1, o, o + .1)
    for z in (z0 + .04, *bars, z1 - .04):
        w.box(frame, u0, u1, z - .04, z + .04, o, o + .08)


def columns(w, u0, u1, bay, z1, o, m=WHITE, half=.14):
    n = max(1, round((u1 - u0) / bay))
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        w.box(m, u - half, u + half, 0, z1, o - half, o + half)


S = 'Wings'
street, west, court_n, court_e, hall, south, east = walls(S, body)
for w in (street, west, court_n, court_e, hall, south, east):
    w.face(CONCRETE, 0, w.L, DEEP, 0)

# ---- street front: glazed foyer, then a colonnade before a wall of blue mosaic ------------------------------------------------------------------------------------
F0, R0 = 24.4, -4.0
glazed(street, 0, F0, 0, H, 0, 1.95, (2.75,), thick=.045)
columns(street, .2, F0, 3.9, H, .02)
street.shelf(STONE, F0, street.L, .02, R0, 0, True)
street.shelf(SOFFIT, F0, street.L, H - .3, R0, 0)
street.face(SOFFIT, F0, street.L, H - .3, H, 0)
columns(street, F0 + 1.95, street.L - .3, 3.9, H - .3, -.35, half=.13)
for u, s in ((F0, 1), (street.L, -1)):
    q = (street.p(u, 0, 0), street.p(u, 0, R0), street.p(u, H, R0), street.p(u, H, 0))
    face(S, GLASS if s > 0 else MOSAIC[0], *q[::s])
E0, EE = 33.6, 39.6                                                               # doors between the two mosaic walls
tw, th = 1.2, .54
for u0, u1 in ((F0, E0), (EE, street.L)):
    n, rows = round((u1 - u0) / tw), 10
    for i in range(n):
        for j in range(rows):
            a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
            m = MOSAIC[(pick(i, j, u0) > .5) + (pick(i, j, u0) > .8)]
            street.face(m, a, b, th * j, th * (j + 1), R0)
glazed(street, E0, EE, 0, H - .3, R0 - .0, 1.5, (2.5,))
street.box(CONCRETE, 34.9, 38.3, 0, 3.0, R0 + .1, R0 + 1.3)
street.face(GLASS, 35.2, 38.0, .1, 2.6, R0 + 1.32)
for u in (36.6,):
    street.box(STEEL, u - .05, u + .05, .1, 2.6, R0 + 1.3, R0 + 1.38)
for a, b in ((28.4, 32.6), (43, 50.5), (51.5, 59), (60, 67.5)):                    # low ribbon windows
    glazed(street, a, b, 1.0, 1.65, R0 + .03, 1.25)
street.box(CONCRETE, F0 + .1, F0 + 3.6, 0, 2.55, R0 + .1, -1.2)                    # concrete niche beside the foyer
for u in (E0 - 1.1, EE + 1.1):
    street.box(TILES, u - .35, u + .35, .3, 1.9, R0, R0 + .35)

# ---- court fronts: two glazed floors with a balcony; the tall bathing hall in the east wing ----------------------------------------------------------------------------
for w, a, b in ((court_n, 0, court_n.L), (court_e, 0, court_e.L)):
    glazed(w, a, b, 0, MID - .15, 0, 1.65, (.75,))
    glazed(w, a, b, MID + .1, H, 0, 1.65, m=UPPER)
    w.box(WHITE, a, b, MID - .2, MID + .12, 0, 1.7)
    w.box(RAIL, a, b, MID + .22, MID + 1.0, 1.58, 1.66)
    w.box(STEEL, a, b, MID + 1.04, MID + 1.1, 1.57, 1.67)
    columns(w, a + .6, b - .6, 4.1, MID - .2, 1.45, half=.11)
for a, b in ((3, 9), (12, 18)):
    court_n.box(CABIN, a, b, .05, 2.3, .06, .3)                                     # red timber cabins under the balcony
stair = court_e
for k in range(13):                                                              # outside stair from the balcony to the pool
    stair.box(WHITE, 5 + k * .33, 5.36 + k * .33, .1 + k * .215, .28 + k * .215, 1.75, 3.0)
for o in (1.8, 2.95):
    beam(S, WHITE, stair.p(5, .05, o), stair.p(9.3, MID, o), .08, .3)
    beam(S, STEEL, stair.p(5, 1.05, o), stair.p(9.3, MID + 1.0, o), .05)
glazed(hall, 0, hall.L, 0, H, 0, 2.05, (2.7,))
columns(hall, .2, hall.L - .2, 4.1, H, .06, half=.17)
hall.box(WHITE, 3.4, 6.4, 0, 2.9, .05, 1.8)
hall.face(GLASS, 3.7, 6.1, .1, 2.6, 1.82)
south.face(RENDER, 0, 4, 0, H)
south.face(RENDER, south.L - 5, south.L, 0, H)
glazed(south, 4, south.L - 5, 0, H, 0, 2.2, (2.7,))
G0 = east.L - 14
east.face(RENDER, 0, G0, 0, H)
glazed(east, G0, east.L, 0, H, 0, 1.95, (2.75,))
columns(east, G0, east.L - .2, 3.9, H, .02)
for k in range(9):
    glazed(east, 2.5 + 7.6 * k, 8.3 + 7.6 * k, 3.9, 5.0, .02, 1.45)
    if k % 3 != 1:
        glazed(east, 2.5 + 7.6 * k, 8.3 + 7.6 * k, 1.2, 2.0, .02, 1.45)
for u in (22, 48):                                                               # escape stairs on the outer side
    east.box(CONCRETE, u, u + 1.2, 0, 2.9, .05, 1.3)
    for k in range(12):
        east.box(CONCRETE, u + 1.2 + k * .3, u + 1.5 + k * .3, 0, 2.7 - k * .22, .05, 1.2)
west.face(RENDER, 0, west.L, 0, H)
V0 = 'Vestibule'
lodge = [(9.1, 38.7), (7.2, 34.2), (9.8, 32.2), (12.5, 28.4), (17.3, 31.7)]
for i, w in enumerate(walls(V0, turned(lodge))):
    w.face(CONCRETE, 0, w.L, DEEP, 0)
    glazed(w, 0, w.L, 0, MID - .2, 0, 1.2)
    w.box(WHITE, -.05, w.L + .05, MID - .22, MID + .12, -.1, .15)
    w.box(RAIL, 0, w.L, MID + .22, MID + 1.0, -.08, 0)
flat(V0, STONE, turned(lodge), MID + .1)
annex = turned([M0, (-61.8, 40.9), (-55.6, 28.8), (-48.1, 32.8), W1])
for w in walls(V0, annex):
    w.face(CONCRETE, 0, w.L, DEEP, 0)
    w.face(RENDER, 0, w.L, 0, 3.1)
    w.box(STEEL, 0, w.L, 3.0, 3.25, -.1, .1)
flat(V0, CONCRETE, annex, 3.2)

# ---- low hipped roof with solar panels ---------------------------------------------------------------------------------------------------------------------------
R = 'Roof'
eaves = outset(body, 1.0)
o, m0, w1, i, k, e1, e2 = (V((*p, H + .22)) for p in eaves)
RISE = V((0, 0, 1.75))
r0 = (m0 + w1) / 2 + (o - m0).normalized() * 7.5 + RISE
r1 = o.lerp(i, .5) + RISE
r2 = (e1 + e2) / 2 + (o - e2).normalized() * 9.5 + RISE
rk = r1.lerp(r2, .30)


def slope(m, *pts):
    face(R, m, *(pts if (pts[1] - pts[0]).cross(pts[2] - pts[0]).z > 0 else pts[::-1]))


planes = [(m0, o, r1, r0), (i, w1, r0, r1), (k, i, r1, rk), (e1, k, rk, r2), (o, e2, r2, r1)]
for q in planes:
    slope(TILES, q[0], q[1], q[2])
    slope(TILES, q[0], q[2], q[3])
slope(TILES, w1, m0, r0)
slope(TILES, e2, e1, r2)
for w in walls(R, eaves):
    w.face(TILES, 0, w.L, H + .06, H + .22)
    w.box(STEEL, 0, w.L, H + .05, H + .2, 0, .12)
face(R, SOFFIT, *[(*p, H + .06) for p in (eaves[0], eaves[3], eaves[2], eaves[1])])
face(R, SOFFIT, *[(*p, H + .06) for p in (eaves[0], eaves[6], eaves[5], eaves[4], eaves[3])])


def panels(q, u0, u1, v0, v1, n):
    "row of solar panels parallel to a roof plane"
    lift = V((0, 0, .14))
    at = lambda u, v: q[0].lerp(q[1], u).lerp(q[3].lerp(q[2], u), v) + lift
    for s in range(n):
        a, b = u0 + (u1 - u0) * s / n, u0 + (u1 - u0) * (s + .93) / n
        slope(SOLAR, at(a, v0), at(b, v0), at(b, v1), at(a, v1))


panels(planes[1], .10, .84, .14, .5, 26)
panels(planes[1], .10, .84, .53, .88, 26)
panels(planes[3], .08, .92, .2, .8, 22)
panels(planes[4], .12, .9, .3, .55, 30)
panels(planes[4], .12, .9, .58, .85, 30)
for t in (.08, .36, .64, .92):                                                     # lightning rods
    p = r0.lerp(r1, t)
    beam(R, STEEL, p, p + V((0, 0, 2.4)), .05)
    p = r1.lerp(r2, t)
    beam(R, STEEL, p, p + V((0, 0, 2.4)), .05)
for t in (.70, .82):
    p = r0.lerp(r1, t) + (o - i).normalized() * 1.2
    beam(R, STEEL, p - V((0, 0, .4)), p + V((0, 0, .8)), .9)

# ---- pool court --------------------------------------------------------------------------------------------------------------------------------------------------
C = 'Pool court'
pool = turned([(-20, 39.9), (-1, 49.4), (13.2, 25.0), (15.2, 21.4), (-14, 3.4), (-26.5, 24.4), (-16, 30.4)])
deck = turned([W1, I, (9.1, 38.7), (7.2, 34.2), (9.8, 32.2), (12.5, 28.4), K, (26.5, 18.6), (16, 11), (-12, -5.5), (-19, -2.5), (-31, 15), (-41.5, 25.5)])
flat(C, STONE, deck, .06, [pool])
for w in walls(C, deck):
    w.face(CONCRETE, 0, w.L, DEEP, .06)
for w in walls(C, pool):
    w.box(RIM, -.25, w.L - .25, .02, .3, -.25, .25)
flat(C, WATER, pool, .2)
turning(C, RIM, -5.5, 26.5, [(1.5, .1), (1.5, .4), (.5, .5), (0, .5)], 16, False)
for w, a, b in ((Wall(C, (-14.6, -.5), (12, 14)), 0, 29), (Wall(C, (-34.5, 21), (-19.5, .5)), 0, 24)):      # stepped timber terraces along the lawn
    for s in range(3):
        w.box(WOOD, a, b, .06, .3 + .2 * (2 - s), s * .8 - 1.2, s * .8 - .45)
for k in range(12):                                                              # red loungers in front of the north wing
    p = court_n.p(20 + k * 1.5, .5, 4.2)
    q = court_n.p(20 + k * 1.5, .5, 5.9)
    beam(C, LOUNGER, p, (q[0], q[1], .35), .6, .05)
    beam(C, LOUNGER, p, (*court_n.p(20 + k * 1.5, 0, 3.7)[:2], .95), .6, .05)
for x, y in ((-29, 31), (15.5, 26.5), (17.5, 17.8)):
    beam(C, STEEL, (x, y, 0), (x, y, 2.9), .06)
    turning(C, CANVAS, x, y, [(.14, 1.2), (.26, 1.5), (.14, 2.6), (0, 3.1)], 8, False)
for x, y, t in ((-22, 9, 2.1), (2, 6.5, .55), (-25, 15, 2.1)):
    d, n = V((math.cos(t), math.sin(t))), V((-math.sin(t), math.cos(t)))
    beam(C, CANVAS, (x - d.x, y - d.y, .5), (x + d.x, y + d.y, .5), .45, .06)
    for e in (-.8, .8):
        beam(C, STEEL, (x + d.x * e, y + d.y * e, .06), (x + d.x * e, y + d.y * e, .5), .3, .05)
        beam(C, STEEL, (x + d.x * e + n.x * .2, y + d.y * e + n.y * .2, .45), (x + d.x * e + n.x * .27, y + d.y * e + n.y * .27, .95), .05)
    beam(C, CANVAS, (x - d.x + n.x * .25, y - d.y + n.y * .25, .85), (x + d.x + n.x * .25, y + d.y + n.y * .25, .85), .05, .3)

# ---- summer café with tiled walls and a green roof -----------------------------------------------------------------------------------------------------------------------
Q = 'Summer café'
cafe = turned([(-51.6, 23.1), (-46.5, 26.6), (-33.3, 7.5), (-38.4, 4.0)])
BASE = .35
for j, w in enumerate(walls(Q, cafe)):
    w.face(CONCRETE, 0, w.L, DEEP, BASE)
    n = round(w.L / .9)
    for a in range(n):
        for b in range(5):
            m = (MOSAIC + [RAIL])[int(pick(a, b, j) * 3.99)]
            w.face(m, w.L * a / n, w.L * (a + 1) / n, BASE + b * .56, BASE + (b + 1) * .56)
    if w.L > 15:
        for u in (2.2, 8.4, 14.6):
            glazed(w, u, u + 5, BASE + .1, BASE + 2.4, .04, 1.25)
roof = outset(cafe, 1.3)
for w in walls(Q, roof):
    w.face(WHITE, 0, w.L, BASE + 2.75, BASE + 3.2)
flat(Q, GREEN, roof, BASE + 3.12)
face(Q, SOFFIT, *[(*p, BASE + 2.75) for p in roof[::-1]])

# ---- forecourt with the round lamps ------------------------------------------------------------------------------------------------------------------------------------------
Y = 'Forecourt'
plate = [street.p(24.4, 0, 3.2)[:2], street.p(24.4, 0, 0)[:2], street.p(street.L, 0, 0)[:2], street.p(street.L, 0, 3.2)[:2]]
plate = turned(plate)
flat(Y, STONE, plate, .02)
for w in walls(Y, plate):
    w.face(STONE, 0, w.L, DEEP, .02)
for u in (28, 42, 56, 69):
    x, y, _ = street.p(u, 0, 2.6)
    beam(Y, STEEL, (x, y, 0), (x, y, 3.7), .1)
    turning(Y, GLOBE, x, y, [(.02, 3.65), (.26, 3.8), (.34, 4.0), (.26, 4.22), (0, 4.32)], 10)
for k in range(9):                                                               # bicycle stands
    street.g = Y
    street.box(STEEL, 46 + k * 1.1, 46.06 + k * 1.1, 0, .85, 1.0, 1.7)

XS = [-80, -60, -40, -20, 0, 20, 40, 60, 80]
Z0 = 229.2
ROWS = [[z - Z0 for z in row] for row in (
    (232.7, 233.4, 235.0, 236.2, 236.7, 236.5, 236.5, 237.1, 238.0), (231.8, 232.3, 233.5, 234.6, 235.0, 234.9, 234.9, 235.3, 236.1),
    (231.0, 231.3, 232.2, 233.1, 233.4, 233.4, 233.4, 233.7, 234.3), (230.2, 230.3, 231.1, 231.7, 231.9, 231.9, 231.9, 232.1, 232.4),
    (229.6, 229.6, 230.2, 230.7, 230.8, 230.7, 230.6, 230.7, 230.8), (229.1, 229.1, 229.5, 230.0, 230.0, 229.8, 229.5, 229.4, 229.3),
    (228.6, 228.6, 229.0, 229.3, 229.2, 228.8, 228.4, 228.1, 227.8), (228.1, 228.1, 228.4, 228.7, 228.5, 228.0, 227.5, 227.1, 226.6),
    (227.7, 227.6, 227.8, 227.9, 227.7, 227.3, 226.8, 226.4, 225.9))]
# The 20 m relief smooths the terraced garden; the court itself is level, so the preview ground stays just below it there.
LEVEL = [[min(z, -.12) if XS[a] in (-40, -20, 0, 20, 40) and XS[b] in (0, 20, 40, 60) else z for a, z in enumerate(row)] for b, row in enumerate(ROWS)]
settle(XS, XS, LEVEL)
finish('mineralbad-berg', (48.79583, 9.20619), 'OSM ways 100682671 and 1446033094 © OpenStreetMap contributors, ODbL', [
    ('1 Street front', (-38, 92, 2.2), (-22, 60, 3), 26), ('2 From the tram', (-70, 100, 6), (-8, 52, 2), 32), ('3 Pool court', (-24, -4, 2.6), (6, 44, 2.6), 24),
    ('4 From above', (-50, -40, 62), (2, 34, 0), 34), ('5 Bathing hall', (-28, 30, 2.5), (22, 28, 3), 26), ('6 Foyer corner', (22, 104, 4), (4, 68, 3), 32)],
    ground=(.12, .19, .06), relief=(XS, XS, LEVEL))

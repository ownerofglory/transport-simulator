"""Build the Steigkirche in Bad Cannstatt, a concrete church centre of 1968, from its OpenStreetMap outline; façades and tower follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import Wall, beam, face, finish, flat, masonry, mat, settle, start, turning, walls

start('Steigkirche')

BOARDS = [mat(n, c, .94) for n, c in (('Board-marked concrete', (.46, .435, .385)), ('Light concrete', (.485, .46, .41)), ('Grey concrete', (.435, .41, .365)), ('Stained concrete', (.405, .385, .345)))]
PLAIN = BOARDS[0]
SHADE = mat('Shaded concrete', (.24, .23, .21), .95)
LOUVRE = mat('Brown louvres', (.11, .055, .033), .8)
GAP = mat('Dark opening', (.03, .028, .026), .9)
GLASS = mat('Dark glazing', (.05, .065, .075), .15, .3)
BRONZE = mat('Bronze frames', (.10, .075, .055), .5, .3)
ROOF = mat('Mossy gravel roof', (.27, .275, .20), .96)
PAVING = mat('Paving', (.42, .40, .365), .94)
WHITE = mat('White notice board', (.76, .76, .73), .8)
HEDGE = mat('Hedge', (.045, .10, .03), .97)

# OSM way 165936226, © OpenStreetMap contributors (ODbL), metres around 48.8137, 9.20428; u runs along the street front, v into the site
P = lambda u, v: (9.1 + .736 * u - .677 * v, -13.1 + .677 * u + .736 * v)
DEEP = -8


def block(g, outline, z0, z1, roof=ROOF, rim=.35, seed=1, skip=(), course=.36):
    "concrete volume with a parapet; outline in u, v"
    poly = [P(*p) for p in outline]
    for i, w in enumerate(walls(g, poly)):
        if i not in skip:
            if z0 < 0:
                w.face(PLAIN, 0, w.L, z0, 0)
            masonry(w, BOARDS, 0, w.L, max(z0, 0), z1, course=course, seed=seed + i, shares=(.5, .74, .95))
            c, d = poly[(i + 1) % len(poly)], poly[(i + 2) % len(poly)]
            convex = w.d.x * (d[1] - c[1]) - w.d.y * (d[0] - c[0]) > 0
            w.box(PLAIN, 0, w.L + (-.3 if convex else .3), z1 - .12, z1, -.3, .02)
            w.face(PLAIN, w.L, 0, z1 - rim, z1, -.3)
    flat(g, roof, poly, z1 - rim)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def side(g, a, b):
    return Wall(g, P(*a), P(*b))


# ---- worship hall and the taller altar block ------------------------------------------------------------------------------------------------------------------
N = 'Church hall'
block(N, rect(-9.2, 8.4, 0, 16.3), DEEP, 8.8, seed=3)
front = side(N, (0, 0), (8.4, 0))
front.box(GAP, 4.05, 4.45, 1.5, 8.8, .01, .05)                                 # slot window from the parapet to the box below
for u in (4.0, 4.5):
    front.box(BRONZE, u - .05, u + .05, 1.4, 8.9, 0, .16)
front.box(SHADE, 3.45, 5.05, 1.25, 2.15, 0, .55)
front.face(GAP, 3.6, 4.9, 1.4, 2.0, .57)
east = side(N, (8.4, 0), (8.4, 16.3))
for u in (1.2, 13.6, 14.6):
    east.box(GAP, u, u + .3, 3.4 if u > 5 else .6, 8.2, .01, .04)
north = side(N, (8.4, 16.3), (-9.2, 16.3))
north.box(GLASS, .8, north.L - .8, 5.6, 7.6, .01, .04)
for k in range(13):
    north.box(PLAIN, .8 + k * (north.L - 1.6) / 12 - .12, .8 + k * (north.L - 1.6) / 12 + .12, 5.5, 7.7, 0, .3)
west = side(N, (-9.2, 16.3), (-9.2, 0))
for u in (2.5, 5.5, 8.5, 11.5):
    west.box(GAP, u, u + .35, 4.2, 8.2, .01, .05)
Q = 'Altar block'
block(Q, rect(-9.2, 0, -1.55, 4.0), DEEP, 11.8, seed=11)
cap = [P(*p) for p in rect(-9.35, 1.0, -1.7, 4.15)]                              # roof slab reaches out over the hall
for w in walls(Q, cap):
    w.face(PLAIN, 0, w.L, 11.5, 12.15)
flat(Q, ROOF, cap, 12.15)
face(Q, SHADE, *[(*p, 11.5) for p in cap[::-1]])
light = side(Q, (0, -1.4), (0, 3.9))
light.box(GLASS, .2, light.L - .2, 9.1, 11.45, .01, .05)
for k in range(6):
    light.box(BRONZE, .2 + k * .98 - .03, .2 + k * .98 + .03, 9.1, 11.45, .05, .1)
step = side(Q, (0, -1.55), (0, 0))
step.box(GAP, 1.15, 1.45, .4, 11.4, .01, .04)

# ---- low parish rooms around the hall -----------------------------------------------------------------------------------------------------------------------
L = 'Parish rooms'


def ribbon(w, u0, u1, z0=.9, z1=2.5, bay=1.25):
    w.face(GLASS, u0, u1, z0, z1, .03)
    n = max(1, round((u1 - u0) / bay))
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        w.box(BRONZE, u - .035, u + .035, z0, z1, .02, .1)
    for z in (z0, z1):
        w.box(BRONZE, u0, u1, z - .05, z + .05, .02, .12)


west_wing = [(-13.25, 2.9), (-9.2, 2.9), (-9.2, 16.3), (2.6, 16.3), (2.6, 21.5), (-13.25, 21.5)]
block(L, west_wing, DEEP, 3.5, seed=21, skip=(1, 2))
east_wing = [(8.4, 11.3), (11.4, 11.3), (11.4, 14.9), (21.0, 14.9), (21.0, 27.9), (13.1, 27.9), (13.1, 25.7), (2.6, 25.7), (2.6, 16.3), (8.4, 16.3)]
block(L, east_wing, DEEP, 3.3, seed=31, skip=(8, 9))
for a, b, u0, u1 in (((-13.25, 21.5), (-13.25, 2.9), 1.5, 16.5), ((2.6, 21.5), (-13.25, 21.5), 1.5, 14.0), ((21, 14.9), (21, 27.9), 1.2, 11.8), ((13.1, 25.7), (2.6, 25.7), 1, 9.4),
                    ((21, 27.9), (13.1, 27.9), 1, 6.8)):
    ribbon(side(L, a, b), u0, u1)
entry = side(L, (11.4, 14.9), (21, 14.9))
ribbon(entry, 4.4, 9.0, .5)
entry.box(GLASS, .4, 3.8, 0, 2.6, .02, .06)
for u in (.4, 1.25, 2.1, 2.95, 3.8):
    entry.box(BRONZE, u - .05, u + .05, 0, 2.65, .05, .13)
entry.box(PLAIN, -.2, 9.6, 2.8, 3.32, 0, 1.6)                                    # canopy over the way in
for u in (4.1, 9.2):
    entry.box(PLAIN, u, u + .3, -1.5, 2.8, 1.1, 1.4)
ribbon(side(L, (8.4, 11.3), (11.4, 11.3)), .4, 2.6, .4)

# ---- bell tower: two corner piers, with floors that wrap round the other two corners ------------------------------------------------------------------------------------
B = 'Bell tower'
U, W0, S, K, TOP = 24.1, 12.5, 5.0, 1.7, 23.4


def solid(u0, u1, v0, v1, z0, z1, seed, m=None):
    poly = [P(U + u, W0 + v) for u, v in rect(u0, u1, v0, v1)]
    for i, w in enumerate(walls(B, poly)):
        if m:
            w.face(m, 0, w.L, z0, z1)
        else:
            if z0 < 0:                                                           # one plain face, so that settle can end it at the ground
                w.face(PLAIN, 0, w.L, z0, 0)
            masonry(w, BOARDS, 0, w.L, max(z0, 0), z1, course=.36, seed=seed + i, shares=(.45, .7, .93))
    flat(B, m or PLAIN, poly, z1)
    face(B, m or SHADE, *[(*p, z0) for p in poly[::-1]])


solid(0, K, 0, K, DEEP, TOP + 1.0, 41)
solid(S - K, S, S - K, S, DEEP, TOP + 1.0, 45)
solid(K, S - K, K, S - K, DEEP, TOP - .3, 0, SHADE)
for flip in (0, 1):
    area = lambda grow=0: (K, S + grow, -grow, S - K) if not flip else (-grow, S - K, K, S + grow)
    drop = -.02 * flip
    for z0, z1 in ((4.7, 7.5), (11.7, 14.1), (15.3, TOP)):
        solid(*area(), z0 + drop, z1 + drop, 50 + round(z0) + flip * 7)
    solid(*area(.75), 7.45 + drop, 7.75 + drop, 60)
    poly = [P(U + u, W0 + v) for u, v in rect(*area(.75))]                         # projecting balcony with a solid parapet
    for i, w in enumerate(walls(B, poly)):
        if i in ((0, 1) if not flip else (2, 3)):
            w.box(PLAIN, 0, w.L, 7.7 + drop, 9.25 + drop, -.2, .01)
        elif i in ((2, 3) if not flip else (0, 1)):
            w.box(PLAIN, *((w.L - .75, w.L) if i == (3 if not flip else 1) else (0, .75)), 7.7 + drop, 9.25 + drop, -.2, 0)
    a, b, c = ((K, 0), (S, 0), (S, S - K)) if not flip else ((S - K, S), (0, S), (0, K))
    for p, q in ((a, b), (b, c)):                                                # brown louvres of the bell chamber
        w = side(B, (U + p[0], W0 + p[1]), (U + q[0], W0 + q[1]))
        w.box(LOUVRE, 0, w.L + .14, 18.9, TOP - .25, 0, .1)
        for k in range(11):
            z = 19.0 + k * .385
            face(B, LOUVRE, w.p(0, z, .3), w.p(w.L + .26, z, .3), w.p(w.L + .1, z + .3, .1), w.p(0, z + .3, .1))
            face(B, GAP, w.p(w.L + .26, z, .3), w.p(0, z, .3), w.p(0, z, .1), w.p(w.L + .1, z, .1))
    solid(*((S - .45, S, 0, .45) if not flip else (0, .45, S - .45, S)), DEEP, 4.72, 70)   # slim corner post at the foot
beam(B, BRONZE, (*P(U + .8, W0 + .8), TOP + .9), (*P(U + .8, W0 + .8), TOP + 3.4), .06)

# ---- forecourt ---------------------------------------------------------------------------------------------------------------------------------------------
Y = 'Forecourt'
yard = [P(*p) for p in ((8.4, 5.5), (24, 5.5), (24, 14.9), (11.4, 14.9), (11.4, 11.3), (8.4, 11.3))]
flat(Y, PAVING, yard, .03)
for w in walls(Y, yard):
    w.face(PLAIN, 0, w.L, DEEP, .03)
board = side(Y, (13.5, 6.4), (16.3, 6.4))
board.box(WHITE, 0, 2.8, .9, 2.2, -.05, .05)
for u in (.1, 2.7):
    board.box(BRONZE, u - .05, u + .05, 0, 2.35, -.06, .06)
for a, b in (((9.0, 5.9), (13.2, 5.9)), ((16.8, 5.9), (23.6, 5.9))):
    w = side(Y, a, b)
    w.box(HEDGE, 0, w.L, 0, 1.05, -.45, .45)

XS = [-60, -40, -20, 0, 20, 40, 60]
Z0 = 264.4
ROWS = [[z - Z0 for z in row] for row in (
    (264.2, 263.5, 263.1, 262.5, 261.9, 261.2, 260.5), (265.4, 264.5, 263.9, 263.2, 262.4, 261.6, 260.7), (267.0, 266.0, 265.0, 264.0, 263.0, 262.0, 261.0),
    (268.8, 267.6, 266.3, 265.0, 263.7, 262.5, 261.3), (270.4, 269.0, 267.5, 265.8, 264.4, 263.0, 261.7), (271.5, 270.0, 268.3, 266.5, 264.9, 263.5, 262.2),
    (272.1, 270.6, 268.7, 266.9, 265.4, 264.1, 262.8))]
settle(XS, XS, ROWS)
finish('steigkirche', (48.8137, 9.20428), 'OSM way 165936226 © OpenStreetMap contributors, ODbL', [
    ('1 Street front', (34, -30, 3), (6, -4, 6), 30), ('2 Bell tower', (40, -4, 2), (17, 13, 12), 30), ('3 From the tram', (-52, 14, 6), (0, 0, 8), 34),
    ('4 From above', (30, -46, 40), (4, 2, 4), 38), ('5 Tower close', (33, 3, 4), (19, 15, 14), 24), ('6 Garden side', (-20, 44, 14), (4, 4, 6), 34)],
    ground=(.13, .19, .07), relief=(XS, XS, ROWS))

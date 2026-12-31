"""Build the Auferstehungskirche in Rot with its white tower and round windows, from its OpenStreetMap outline; façades follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mathutils.geometry import tessellate_polygon
from landmark_building import V, Wall, beam, disc, face, finish, flat, mat, settle, start, turning, walls

start('Auferstehungskirche Rot')
WHITE = mat('White render', (.76, .755, .72), .92)
CREAM = mat('Cream porch wall', (.60, .53, .43), .92)
RIM = mat('Window reveal', (.36, .33, .29), .9)
HOLE = mat('Dark window', (.035, .04, .045), .3, .2)
TILE = mat('Brown-red tiles', (.255, .085, .055), .9)
COPPER = mat('Green copper', (.24, .43, .35), .7, .2)
FASCIA = mat('White roof edge', (.70, .69, .64), .8)
GLASS = mat('Clerestory glass', (.13, .17, .19), .15, .3)
GOLD = mat('Gilded clock', (.60, .40, .10), .4, .7)
STEEL = mat('Cross', (.40, .41, .41), .4, .6)
DOOR = mat('Dark doors', (.05, .04, .035), .7)
STEP = mat('Red sandstone steps', (.34, .20, .155), .95)
SHADE = mat('Porch ceiling', (.42, .39, .34), .95)

# OSM way 146782636, © OpenStreetMap contributors (ODbL), metres around 48.8349922, 9.1963242
DEEP = -8
NW, NE, SE, SW = (-28.4, 4.3), (-2.7, 8.5), (-2.5, -9.6), (-19.6, -18.7)
LOW, HIGH = 5.0, 10.4                                                          # nave roof at the porch and at the clerestory


def port(w, u, z, r):
    disc(w, RIM, u, z, r * 1.16, .02, 14)
    disc(w, HOLE, u, z, r, .045, 14)


# ---- nave: a wedge that widens and falls towards the porch -------------------------------------------------------------------------------------------------
N = 'Nave'
north, south = Wall(N, NE, NW), Wall(N, SW, SE)
for w in (north, south):
    w.face(WHITE, 0, w.L, DEEP, 0)
    a, b = (HIGH, LOW) if w is north else (LOW, HIGH)
    top = lambda u, a=a, b=b, w=w: a + (b - a) * u / w.L
    face(N, WHITE, w.p(0, 0), w.p(w.L, 0), w.p(w.L, b), w.p(0, a))
    for r in range(5):                                                        # rows of round windows fan out with the roof
        n = 11
        for k in range(n):
            u = (k + (.5 if r % 2 else 1)) * w.L / (n + .5)
            t = (HIGH - LOW) and (top(u) - LOW) / (HIGH - LOW)
            z = 1.3 + r * (1.05 + .55 * t)
            deep = w.L - u if w is north else u                                # the first metres are the open porch
            if z < top(u) - .8 and 1 < u < w.L - 1 and deep > 4.6:
                port(w, u, z, .36 + .1 * (1 - t))
for off, m in ((0, TILE), (-.28, FASCIA)):                                        # tiled plane with a white edge below
    q = [V((*p, z + off)) for p, z in ((NW, LOW + .3), (SW, LOW + .3), (SE, HIGH + .3), (NE, HIGH + .3))]
    centre = sum(q, V((0, 0, 0))) / 4
    q = [p + (p - centre) * .018 for p in q]
    if m is TILE:
        face(N, m, *q[:3])
        face(N, m, q[0], q[2], q[3])
        edge = q
    else:
        for i in (0, 1, 3):
            j = (i + 1) % 4
            face(N, m, q[i], q[j], edge[j], edge[i])

# porch cut into the wide front
F = 'Porch'
front = Wall(F, NW, SW)
front.face(STEP, 0, front.L, DEEP, 0)
front.box(FASCIA, 0, front.L, 4.25, LOW + .28, -.3, .45)
in0, in1 = (3.4 * w.dot(front.d) / -w.dot(front.n) for w in (-north.d, south.d))   # the slanted side walls narrow the porch
floor = [(.05, 0), (front.L - .05, 0), (front.L - .05 + in1, -3.4), (.05 + in0, -3.4)]
face(F, STEP, *[front.p(u, .02, o) for u, o in floor])
face(F, SHADE, *[front.p(u, 4.26, o) for u, o in floor[::-1]])
front.face(CREAM, in0, front.L + in1, 0, 4.3, -3.4)
for u, v, s in ((.5, .5 + in0, 1), (front.L - .5, front.L - .5 + in1, -1)):
    front.face(WHITE, min(u, u - s * .5), max(u, u - s * .5), 0, 4.3)
    face(F, WHITE, *[front.p(*q) for q in ((u, 0, 0), (v, 0, -3.4), (v, 4.3, -3.4), (u, 4.3, 0))][::s])
for u in (4.0, 12.0, 20.8):
    front.box(DOOR, u - 1.25, u + 1.25, 0, 2.7, -3.4, -3.3)
    front.face(FASCIA, u - .03, u + .03, .1, 2.6, -3.28)
front.face(GLASS, 7.2, front.L - 7.2, 3.1, 4.0, -3.37)
for k in range(9):
    u = 7.2 + k * (front.L - 14.4) / 8
    front.face(FASCIA, u - .05, u + .05, 3.1, 4.0, -3.35)
for u in (8.8, 14.2, 18.6):
    p = front.p(u, 0, -.45)
    turning(F, CREAM, p[0], p[1], [(.2, 0), (.2, 4.3)], 12)

# ---- clerestory and choir: the roof jumps up and falls the other way ------------------------------------------------------------------------------------------
C = 'Choir'
ring = [SE, (3.1, -6.6), (3.7, -8.7), (4.8, -8.7), (6.0, -7.6), (7.4, -6.3), (7.9, -3.9), (7.6, .4), (8.6, .6), (8.1, 6.6), (5.8, 6.4), (5.6, 9.5), NE]
slope = lambda x: 12.7 - (x + 2.6) * .40
for a, b in zip(ring, ring[1:]):
    w = Wall(C, a, b)
    w.face(WHITE, 0, w.L, DEEP, 0)
    face(C, WHITE, w.p(0, 0), w.p(w.L, 0), w.p(w.L, slope(b[0])), w.p(0, slope(a[0])))
    face(C, FASCIA, w.p(-.1, slope(a[0]) - .05, .2), w.p(w.L + .1, slope(b[0]) - .05, .2), w.p(w.L + .1, slope(b[0]) + .32, .2), w.p(-.1, slope(a[0]) + .32, .2))
    if w.L > 5.5 and a[1] > -7 and abs(w.n.x) > .7:
        for r in range(4):
            for k in range(3):
                port(w, (k + (.75 if r % 2 else 1.1)) * w.L / 3.7, 1.8 + r * 1.35, .36)
mid = V((3, 0))
out = [p + (p - mid).normalized() * .25 for p in (V(q) for q in ring)]
for t in tessellate_polygon([[V((p.x, p.y, 0)) for p in out]]):
    a, b, c = (out[i] for i in t)
    q = (a, b, c) if (b - a).cross(c - a) > 0 else (c, b, a)
    face(C, TILE, *[(p.x, p.y, slope(p.x) + .33) for p in q])
light = Wall(C, NE, SE)
light.face(WHITE, 0, light.L, 0, HIGH + .75)
light.face(GLASS, .3, light.L - .3, HIGH + .75, 12.5, .02)
n = 16
for k in range(n + 1):
    u = .3 + k * (light.L - .6) / n
    light.box(FASCIA, u - .05, u + .05, HIGH + .7, 12.55, 0, .12)
light.box(FASCIA, 0, light.L, HIGH + .6, HIGH + .82, 0, .16)
light.box(FASCIA, -.2, light.L + .2, 12.5, 13.08, -.3, .7)

# ---- tower: tall towards the tram, the copper roof falls to the east --------------------------------------------------------------------------------------------
T = 'Tower'
q = [(-3.0, 13.3), (-2.7, 8.55), (6.7, 9.35), (6.3, 13.95)]                     # north-west corner, then counter-clockwise
top = [31.0, 31.0, 25.0, 25.0]
ws = [Wall(T, q[i], q[(i + 1) % 4]) for i in range(4)]
for i, w in enumerate(ws):
    a, b = top[i], top[(i + 1) % 4]
    w.face(WHITE, 0, w.L, DEEP, 0)
    face(T, WHITE, w.p(0, 0), w.p(w.L, 0), w.p(w.L, b), w.p(0, a))
    face(T, FASCIA, w.p(-.2, a - .05, .2), w.p(w.L + .2, b - .05, .2), w.p(w.L + .2, b + .22, .2), w.p(-.2, a + .22, .2))
cap = [V(p) for p in q]
mid = sum(cap, V((0, 0))) / 4
cap = [(*(p + (p - mid).normalized() * .3), z + .22) for p, z in zip(cap, top)]
face(T, COPPER, *cap)


def clock(w, u, z, r=1.45):
    for k in range(12):
        a = math.pi * k / 6
        disc(w, GOLD, u + r * math.cos(a), z + r * math.sin(a), .16 if k % 3 else .22, .07, 8)
    for a, l in ((math.pi * .62, .8), (math.pi * .1, 1.15)):                      # hands
        beam(T, GOLD, w.p(u, z, .1), w.p(u + l * math.cos(a), z + l * math.sin(a), .1), .12, .05)


w = ws[0]
m = w.L / 2
for z in (28.9, 25.7, 22.5):                                                     # rosettes of the bell chamber
    for k in range(7):
        a = math.pi * k / 3
        port(w, m + (.82 * math.cos(a) if k else 0), z + (.82 * math.sin(a) if k else 0), .34)
    for u in (.55, w.L - .55):
        port(w, u, z + 1.55, .27)
        port(w, u, z - 1.3 * 0 - .1, .27)
clock(w, m, 18.9)
for z, us in ((15.6, (1.0, 3.6)), (13.2, (1.5, 3.9)), (10.8, (.9, 3.2)), (8, (2.3,))):
    for u in us:
        port(w, u, z, .28)
for w, up in ((ws[1], lambda u: 31 - 6 * u / ws[1].L), (ws[3], lambda u: 25 + 6 * u / ws[3].L)):    # the slope cuts a grid of openings
    for r in range(7):
        for k in range(5):
            u, z = 1.15 + k * 1.75 + (.85 if r % 2 else 0), up(0 if w is ws[1] else w.L) - 1.5 - r * 1.5
            z -= (u if w is ws[1] else w.L - u) * .45
            if .8 < u < w.L - .8 and z < up(u) - .9 and z > 18.6:
                port(w, u, z, .46)
    clock(w, w.L * (.3 if w is ws[1] else .7), 16.2)
    for z, us in ((12.8, (6.4, 8.2)), (10.4, (1.6, 7.4)), (7.6, (3.2, 6.5)), (4.6, (1.8, 7.9)), (2.4, (3.9,))):
        for u in us:
            port(w, u, z, .32)
w = ws[2]
for r in range(4):
    for u in (1.1, 2.3, 3.5):
        port(w, u + (.35 if r % 2 else 0), 23.4 - r * 1.5, .4)
ws[3].box(DOOR, 1.0, 1.95, 0, 2.2, 0, .06)
x, y = q[0][0] - .1, q[0][1] - .15                                               # cross on the corner towards the street
beam(T, STEEL, (x, y, 28.5), (x, y, 36.4), .17)
beam(T, STEEL, (x - .15, y - 1.0, 34.7), (x + .15, y + 1.0, 34.7), .15)

# ---- steps and forecourt -----------------------------------------------------------------------------------------------------------------------------------------
Y = 'Forecourt'
for k in range(4):
    o = 4.2 + .42 * k
    z = .02 - .15 * k
    p = Wall(Y, V(NW) - front.d * (1.0 + .42 * k), V(SW) + front.d * (.2 + .42 * k))
    c = [p.p(0, z, 0), p.p(p.L, z, 0), p.p(p.L, z, o), p.p(0, z, o)]
    face(Y, STEP, *c[::-1])
    for a, b in ((0, 3), (3, 2), (2, 1)):
        a, b = c[a], c[b]
        if k == 3:
            face(Y, STEP, (a[0], a[1], DEEP), (b[0], b[1], DEEP), (b[0], b[1], 0 - .43), (a[0], a[1], -.43))
        else:
            face(Y, STEP, (a[0], a[1], z - .15), (b[0], b[1], z - .15), b, a)
rail = Wall(Y, V(NW) - front.d * .9, V(NW) - front.d * .9 + front.n * 3.8)
rail.box(WHITE, 0, rail.L, -.6, .55, -.15, .15)

XS = list(range(-100, 101, 20))
ROWS = [[.8, 1.3, 1.4, 1.4, 1.4, 1.5, 1.5, 1.4, 1.2, .9, .4], [.6, 1.1, 1.2, 1.2, 1.2, 1.3, 1.4, 1.4, 1.2, .9, .5], [.5, .9, 1.0, 1.0, 1.1, 1.2, 1.4, 1.4, 1.3, 1.1, .7],
        [.4, .7, .8, .8, .9, 1.1, 1.3, 1.4, 1.4, 1.2, .9], [-.1, .1, .2, .2, .4, .6, 1.0, 1.1, 1.2, 1.1, .9], [-.9, -.7, -.6, -.6, -.3, 0, .5, .7, .8, .7, .5],
        [-2.1, -1.9, -1.8, -1.6, -1.3, -.9, -.3, 0, .1, .1, -.1], [-3.7, -3.5, -3.4, -3.1, -2.7, -2.1, -1.4, -1.0, -.9, -.9, -1.0], [-5.1, -4.9, -4.7, -4.4, -3.9, -3.2, -2.3, -1.8, -1.7, -1.7, -1.7],
        [-6.7, -6.5, -6.2, -5.7, -5.2, -4.4, -3.4, -2.8, -2.6, -2.4, -2.4], [-8.9, -8.6, -8.2, -7.6, -6.9, -6.1, -5.0, -4.3, -3.8, -3.3, -3.1]]
ZERO = .2
ROWS = [[z - ZERO for z in r] for r in ROWS]
# The app shapes the slope to meet the track, so foundations end on heights sampled from its own ground.
APP = [[0.1, 0.2, 0.5, 0.9, 1.2, 1.3, 1.5], [-0.1, 0, 0.2, 0.6, 0.9, 1.1, 1.3], [-0.3, -0.3, -0.2, 0, 0.4, 0.7, 1], [-0.4, -0.5, -0.4, -0.3, 0, 0.4, 0.8],
        [-0.7, -0.6, -0.7, -0.8, -0.7, -0.5, -0.1], [-1, -0.7, -0.8, -0.9, -1, -1, -0.9]]
settle(list(range(-40, 21, 10)), list(range(-30, 21, 10)), [[z - ZERO for z in r] for r in APP])
finish('auferstehungskirche-rot', (48.8349922, 9.1963242), 'OSM way 146782636 © OpenStreetMap contributors, ODbL', [
    ('1 From the tram', (-52, -4, 2), (-10, 2, 11), 24), ('2 Porch', (-44, -26, 1.5), (-20, -4, 4), 26), ('3 North side', (-34, 36, 1), (-6, 6, 12), 24),
    ('4 From above', (-46, -46, 46), (-6, 0, 6), 34), ('5 Tower', (-24, 26, 14), (1, 11, 22), 34), ('6 Choir', (34, -30, 12), (0, 0, 9), 30)],
    ground=(.14, .20, .08), relief=(XS, XS, ROWS))

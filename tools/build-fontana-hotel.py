"""Build the Pullman Fontana hotel at Vaihingen station from its OpenStreetMap outline; the façades follow a photograph."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, letters, mat, settle, start, turned, turning, walls

start('Fontana hotel Vaihingen')

GRANITE = mat('Red-brown granite slabs', (.205, .135, .112), .75)
JOINT = mat('Slab joints', (.27, .19, .165), .85)
DEEPER = mat('Shaded granite', (.10, .068, .058), .85)
SPANDREL = mat('Blue-black spandrels', (.022, .03, .05), .3, .3)
WHITE = mat('White window frames', (.66, .65, .61), .6)
GLASS = mat('Hotel windows', (.09, .12, .14), .2, .3)
PLANT = mat('Grey roof plant', (.10, .115, .12), .7, .3)
ROOF = mat('Dark roof', (.09, .09, .09), .95)
SIGN = mat('White sign letters', (.80, .80, .78), .5)
STEEL = mat('Steel canopy', (.42, .44, .45), .45, .6)
PANE = mat('Canopy glass', (.28, .36, .38), .2, .3)
IRON = mat('Aerials', (.05, .05, .055), .5, .5)

# OSM ways 25937614, 428248224 and 356651311, © OpenStreetMap contributors (ODbL), metres around 48.72638, 9.11136, turned
# onto the tower's axes: x along the long north-east front from the station end, y back from that front.
O, X = V((28.6, 2.1)), V((-.69886, .71526))
Y = V((-X.y, X.x))
P = lambda x, y: tuple(O + X * x + Y * y)
Q = lambda x, y, z: (*P(x, y), z)
box4 = lambda x0, x1, y0, y1: [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)]    # sides: station front, far end, rear, near end
DEEP, FIRST, STEP = -4, 8.6, 2.98


def window(w, u, z, half=.78, high=1.75):
    w.box(WHITE, u - half - .09, u + half + .09, z - .09, z + high + .09, 0, .06)
    w.face(GLASS, u - half, u + half, z, z + high, .07)
    w.box(WHITE, u - .05, u + .05, z, z + high, .07, .11)
    w.box(WHITE, u - half, u + half, z + high * .66 - .045, z + high * .66 + .045, .07, .11)


def grid(w, columns, rows, dark=(), low=3, u0=0, u1=None):
    "windows in columns; the dark ones are joined by spandrels into upright strips"
    u1 = w.L if u1 is None else u1
    for k in range(rows + 1):
        z = FIRST - .5 + STEP * k
        w.face(JOINT, u0, u1, z - .025, z + .025, .012)
    for u in columns:
        for d in (-1.7, 1.7):
            if u0 < u + d < u1:
                w.face(JOINT, u + d - .02, u + d + .02, FIRST - .5, FIRST - .5 + STEP * rows, .012)
        if u in dark:
            w.face(SPANDREL, u - .84, u + .84, FIRST, FIRST + STEP * (rows - low) + 1.75, .04)
        for k in range(rows):
            window(w, u, FIRST + STEP * k)


# ---- high slab with the cut-off corner on the rear side ------------------------------------------------------------------------------------
T, EAVE, TOP = 'High tower', 50.4, 52.0
L1, D1, D2 = 26.5, 17.05, 21.0
slab = box4(0, L1, 0, D1)
ws = walls(T, slab)
front, far, rear, near = ws
front.face(GRANITE, 0, L1, FIRST - 1.2, EAVE)
grid(front, [2.5 + 4.32 * k for k in range(6)], 14, {2.5 + 4.32 * k for k in range(1, 5)})
for w, y in ((near, 1), (far, 0)):                     # ends: the front corner is high, the rear corner is cut off
    p = (lambda y, z, o=0, w=w: w.p(D1 - y, z, o)) if y else (lambda y, z, o=0, w=w: w.p(y, z, o))
    pts = [(0, FIRST - 1.2), (0, EAVE), (8.2, TOP), (D1, 43.4), (D1, FIRST - 1.2)]
    face(T, GRANITE, *[p(*q) for q in (pts if y else pts[::-1])])
w = near
for k in range(14):
    z = FIRST - .5 + STEP * k
    if z < 43:
        w.face(JOINT, 0, D1, z - .025, z + .025, .012)
    window(w, D1 - 8.3, FIRST + STEP * k, .62, 1.9)
    w.face(SPANDREL, D1 - 8.92, D1 - 7.68, FIRST + 1.95 + STEP * k, FIRST - .05 + STEP * (k + 1), .03)
for u in (3.2, 6, 11, 14):
    w.face(JOINT, u - .02, u + .02, FIRST, 43, .012)
letters(T, SIGN, 'pullman', 1.75, lambda x, y: w.p(D1 - 4.2 + x, 43.6 + y, .12))
letters(T, SIGN, 'HOTELS', .62, lambda x, y: w.p(D1 - 4.6 + x, 42.1 + y, .12), 1.6)
rear.face(GRANITE, 0, L1, FIRST - 1.2, 43.4)
grid(rear, [2.6 + 4.26 * k for k in range(6)], 11, {2.6 + 4.26 * k for k in range(1, 5)}, 2)
face(T, ROOF, Q(0, 8.2, TOP), Q(L1, 8.2, TOP), Q(L1, D1, 43.4), Q(0, D1, 43.4))
face(T, ROOF, Q(0, 0, EAVE), Q(L1, 0, EAVE), Q(L1, 8.2, TOP), Q(0, 8.2, TOP))
for a, b in (((0, 0, EAVE), (L1, 0, EAVE)), ((0, 0, EAVE), (0, 8.2, TOP)), ((0, 8.2, TOP), (0, D1, 43.4)), ((L1, 0, EAVE), (L1, 8.2, TOP)), ((L1, 8.2, TOP), (L1, D1, 43.4))):
    beam(T, DEEPER, Q(*a), Q(*b), .35, .3)
stair = box4(4.85, L1, D1 - .1, D2)
for i, w in enumerate(walls(T, stair)):
    if i:
        w.face(GRANITE, 0, w.L, DEEP, 38.6)
        if i == 2:
            grid(w, [2.4 + 4.2 * k for k in range(5)], 10, {2.4 + 4.2 * k for k in range(1, 4)}, 2)
flat(T, ROOF, stair, 38.6)

G = 'Ground floors'
for w in walls(G, box4(3.2, L1, 2.6, D1)):               # set-back ground floors behind pillars
    w.face(DEEPER, 0, w.L, DEEP, FIRST - 1.2)
    n = round(w.L / 3)
    for k in range(n):
        a, b = w.L * (k + .08) / n, w.L * (k + .92) / n
        w.face(GLASS, a, b, .3, 3.3, .03)
        w.face(GLASS, a, b, 4.2, 6.8, .03)
        for u in (a, (a + b) / 2, b):
            w.box(WHITE, u - .05, u + .05, .3, 6.8, .03, .1)
flat(G, DEEPER, slab[::1], 7.42)
face(G, DEEPER, *[(*p, FIRST - 1.2) for p in slab[::-1]])
for x in (.65, 5.0, 9.3, 13.6, 17.9, 22.2, 25.85):
    for w in walls(G, box4(x - .6, x + .6, 0, 1.2)):
        w.face(GRANITE, 0, w.L, DEEP, FIRST - 1.1)
for y in (4.5, 8.2, 11.9, 15.8):
    for w in walls(G, box4(0, 1.2, y - .7, y + .7)):
        w.face(GRANITE, 0, w.L, DEEP, FIRST - 1.1)
for w in (Wall(G, P(0, D1), P(0, 0)), Wall(G, P(0, 0), P(L1, 0))):
    w.box(GRANITE, 0, w.L, 3.5, 4.3, -.9, -.1)

# ---- lower slab set back from the front ----------------------------------------------------------------------------------------------------------
B, LOW = 'Lower tower', 45.0
part = box4(L1 - .1, 47.2, 8.0, 24.4)
for i, w in enumerate(walls(B, part)):
    w.face(GRANITE, 0, w.L, DEEP, LOW)
    if i == 3:
        continue
    n = 4 if i != 1 else 3
    cols = [w.L * (k + .5) / n for k in range(n)]
    grid(w, cols, 11, set(cols[:-1]) if i != 1 else {cols[1]}, 2)
    for u in cols[:3]:                                 # small diamonds above the strips
        z = 43.0
        face(B, WHITE, w.p(u, z - .65, .03), w.p(u + .65, z, .03), w.p(u, z + .65, .03), w.p(u - .65, z, .03))
        face(B, GLASS, w.p(u, z - .5, .05), w.p(u + .5, z, .05), w.p(u, z + .5, .05), w.p(u - .5, z, .05))
    k = round(w.L / 3.2)
    for j in range(k):
        a, b = w.L * (j + .1) / k, w.L * (j + .9) / k
        for z in (.4, 4.3):
            w.face(GLASS, a, b, z, z + 2.8, .04)
            w.box(WHITE, (a + b) / 2 - .05, (a + b) / 2 + .05, z, z + 2.8, .04, .1)
    w.box(DEEPER, 0, w.L, LOW - .1, LOW + .25, -.3, .06)
flat(B, ROOF, part, LOW)
link = turned([P(24.2, 0), P(26.3, -.1), P(27.8, 3.5), P(30.8, 8.4), P(24, 8.4)])   # rounded lobby beside the entrance
for w in walls(B, link):
    w.face(DEEPER, 0, w.L, DEEP, 7.6)
    if w.L > 2:
        k = max(1, round(w.L / 1.3))
        w.face(GLASS, .1, w.L - .1, .3, 7.0, .03)
        for j in range(k + 1):
            u = .1 + (w.L - .2) * j / k
            w.box(WHITE, u - .05, u + .05, .3, 7.0, .03, .1)
        for z in (.3, 2.5, 4.7, 7.0):
            w.box(WHITE, .1, w.L - .1, z - .05, z + .05, .03, .1)
flat(B, ROOF, link, 7.6)

# ---- roof plant, sign and aerials -----------------------------------------------------------------------------------------------------------------
R = 'Roof plant'
for x0, x1, y0, y1, z in ((2.2, 15, 2.2, 8.5, 54.9), (15, 23.2, 3.2, 8.5, 53.9)):
    b = box4(x0, x1, y0, y1)
    for w in walls(R, b):
        w.face(PLANT, 0, w.L, 50, z)
        for k in range(1, int(w.L / 1.2)):
            w.box(DEEPER, 1.2 * k - .03, 1.2 * k + .03, 51.2, z - .2, 0, .05)
        w.box(DEEPER, -.05, w.L + .05, z - .2, z + .05, -.1, .08)
    flat(R, ROOF, b, z)
sign = Wall(R, P(2.2, 2.2), P(15, 2.2))
letters(R, SIGN, 'pullman', 2.5, lambda x, y: sign.p(6.2 + x, 53.6 + y, .3))
sign.box(SIGN, 2.6, 9.8, 51.75, 51.9, .1, .3)
for x, y, z in ((1.2, 9.2, 56.5), (14, 6, 58), (17, 5, 57.5), (22, 6, 57)):
    beam(R, IRON, Q(x, y, 51), Q(x, y, z), .1)
    beam(R, IRON, Q(x, y - .4, z - 1.2), Q(x, y + .4, z - 1.2), .3, .12)

# ---- conference wing at the back and glass canopy at the entrance -------------------------------------------------------------------------------
C = 'Conference wing'
wing = turned([(10.1, -9.1), (-13.0, -30.5), (-13.5, -28.8), (-16.0, -30.5), (-28.1, -30.3), (-25.7, 18.2), (-19.0, 11.0), (-16.5, 13.5), (-8.0, 4.0), (-4.3, 7.2)])
for w in walls(C, wing):
    w.face(GRANITE, 0, w.L, DEEP, 7.6)
    w.box(DEEPER, -.05, w.L + .05, 7.5, 7.85, -.3, .08)
    if w.L > 9:
        k = round(w.L / 3.4)
        for j in range(k):
            for z in (.6, 4.3):
                window(w, w.L * (j + .5) / k, z, 1.1, 2.0)
        w.face(JOINT, 0, w.L, 3.6, 3.66, .012)
flat(C, ROOF, wing, 7.6)
E_ = 'Entrance canopy'
canopy = turned([(20.2, 21.3), (23.2, 18.3), (21.4, 16.6), (24.1, 13.9), (22.4, 12.2), (25.0, 9.5), (23.2, 7.7), (11.7, 19.4), (13.9, 21.5), (17.1, 18.2)])
for w in walls(E_, canopy):
    w.box(STEEL, 0, w.L, 3.9, 4.15, -.12, .03)
flat(E_, PANE, canopy, 4.12)
face(E_, STEEL, *[(*p, 3.95) for p in canopy[::-1]])
for x, y in ((20.2, 20.6), (22.6, 18.2), (23.4, 13.9), (24.3, 9.6)):
    turning(E_, STEEL, x, y, [(.12, DEEP), (.12, 3.95)], 8)

T0 = 439.0
XS = list(range(-60, 61, 20))
ROWS = [[z - T0 for z in r] for r in (
    (438.3, 438.2, 438.2, 438.6, 438.9, 438.7, 437.9), (439.0, 438.9, 438.9, 439.1, 439.2, 438.8, 438.0),
    (439.6, 439.7, 439.7, 439.6, 439.4, 438.9, 438.0), (440.1, 440.3, 440.2, 439.9, 439.5, 438.9, 438.0),
    (440.4, 440.5, 440.4, 440.1, 439.6, 439.0, 438.2), (440.2, 440.4, 440.3, 440.0, 439.5, 439.1, 438.4),
    (439.9, 439.9, 439.8, 439.6, 439.4, 439.1, 438.8))]
settle(XS, XS, ROWS)
finish('fontana-hotel', '48.72638, 9.11136; x east, y north, z = 0 at 439.0 m above sea level',
       'Outline and height © OpenStreetMap contributors (ODbL); façades after a photograph',
       (('1 From the station', (92, -8, 2), (4, 6, 27), 24), ('2 Long front', Q(22, -88, 6), Q(20, 6, 26), 24),
        ('3 Entrance', (58, 34, 3), (14, 10, 7), 28), ('4 Rear', (-92, -70, 30), (0, 0, 22), 28),
        ('5 From above', (85, -40, 85), (0, 2, 18), 30), ('6 Roof sign', Q(-28, -30, 56), Q(8, 5, 49), 34)),
       ground=(.24, .24, .23), sun=(48, 70), relief=(XS, XS, ROWS))

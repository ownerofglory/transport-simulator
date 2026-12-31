"""Build the Kursaal in Bad Cannstatt (1825) and the Kleiner Kursaal (1909) from their OpenStreetMap outline."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, grid, hip, mat, outward, pick, settle, start, turned, turning, walls

start('Kursaal Bad Cannstatt')

STONE = mat('Yellow sandstone', (.50, .39, .22), .9)
BLOCK = mat('Darker sandstone', (.38, .28, .155), .93)
TRIM = mat('Pale stone trim', (.61, .53, .37), .85)
CREAM = mat('Cream frieze', (.70, .63, .44), .85)
PLASTER = mat('White render', (.71, .69, .63), .9)
TILES = mat('Red roof tiles', (.40, .105, .045), .9)
BROWN = mat('Brown roof tiles', (.21, .075, .042), .92)
COPPER = mat('Dull green copper', (.17, .24, .18), .7, .15)
LEAD = mat('Grey roof metal', (.20, .21, .21), .6, .3)
GLASS = mat('Window glass', (.10, .14, .16), .12, .3)
WHITE = mat('White glazing bars', (.78, .77, .72), .6)
STEEL = mat('Dark steel', (.07, .075, .08), .5, .4)
RED = mat('Painted red ornament', (.40, .06, .04), .85)
STEP = mat('Stone steps', (.33, .33, .31), .92)
BRONZE = mat('Bronze', (.085, .11, .085), .5, .5)
GRANITE = mat('Red sandstone plinth', (.30, .095, .06), .7)
AWNING = mat('White awnings', (.80, .78, .72), .9)

# OSM way 307501138, © OpenStreetMap contributors (ODbL), metres around 48.8084942, 9.2234454, turned onto the
# building's own axes: x along the park front from north to south, y from the front back towards the hill.
O, X, Y = V((-14.6, 47.5)), V((.2773, -.9608)), V((.9608, .2773))
P = lambda x, y: tuple(O + X * x + Y * y)
Q = lambda x, y, z: (*P(x, y), z)
box4 = lambda x0, x1, y0, y1: turned([P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)])


def facing(ws, dx, dy):
    d = X * dx + Y * dy
    return next(w for w in ws if w.n.dot(d) > .9)


def ashlar(w, z0, z1, m=STONE, amount=.22, rows=.62):
    w.face(m, 0, w.L, z0, z1)
    for j in range(int((z1 - z0) / rows)):
        for i in range(int(w.L / 1.6)):
            q = pick(w.a.x + i, w.a.y, j, 5)
            if q < amount:
                w.face(BLOCK if q < amount * .6 else TRIM, i * 1.6 + (j % 2) * .5, min(w.L, i * 1.6 + 1.5 + (j % 2) * .5), z0 + j * rows + .02, z0 + (j + 1) * rows - .02, .012)


def window(w, u, half, z0, z1, cols=3, rows=5, frame=TRIM, o=0):
    if frame:
        w.box(frame, u - half - .16, u + half + .16, z0 - .16, z1 + .16, o - .02, o + .06)
    w.face(WHITE, u - half, u + half, z0, z1, o + .08)
    a, b = 2 * half / cols, (z1 - z0) / rows
    for i in range(cols):
        for j in range(rows):
            w.face(GLASS, u - half + a * i + .05, u - half + a * (i + 1) - .05, z0 + b * j + .05, z0 + b * (j + 1) - .05, o + .1)


def frieze(w, z, u0=0, u1=None):
    "cream frieze with ornament blocks below a wide cornice"
    u1 = w.L if u1 is None else u1
    w.box(TRIM, u0, u1, z - .95, z - .8, 0, .1)
    w.face(CREAM, u0, u1, z - .8, z - .1, .05)
    n = max(1, round((u1 - u0) / 1.35))
    for k in range(n):
        u = u0 + (u1 - u0) * (k + .5) / n
        if k % 2:
            for d in (-.16, 0, .16):
                w.box(WHITE, u + d - .05, u + d + .05, z - .72, z - .2, .05, .1)
        else:
            w.box(WHITE, u - .3, u + .3, z - .56, z - .36, .05, .1)
    w.box(TRIM, u0, u1, z - .1, z + .18, -.1, .75)


def roof(x0, x1, y0, y1, z, rise, m, over=.75, ends=(True, True)):
    "roof with its ridge along x; an end is hipped or runs on into the next part"
    mid = (y0 + y1) / 2
    run = (y1 - y0) / 2 + over
    a, b = x0 - (over if ends[0] else 0), x1 + (over if ends[1] else 0)
    ra, rb = a + (run * .8 if ends[0] else 0), b - (run * .8 if ends[1] else 0)
    lo, hi = y0 - over, y1 + over
    c = Q((a + b) / 2, mid, z - 5)
    outward(R, m, c, Q(a, lo, z), Q(b, lo, z), Q(rb, mid, z + rise), Q(ra, mid, z + rise))
    outward(R, m, c, Q(a, hi, z), Q(b, hi, z), Q(rb, mid, z + rise), Q(ra, mid, z + rise))
    if ends[0]:
        outward(R, m, c, Q(a, lo, z), Q(a, hi, z), Q(ra, mid, z + rise))
    if ends[1]:
        outward(R, m, c, Q(b, lo, z), Q(b, hi, z), Q(rb, mid, z + rise))
    beam(R, LEAD, Q(ra, mid, z + rise), Q(rb, mid, z + rise), .28, .2)
    n = int((rb - ra) / 1.6)
    for k in range(1, 7):       # shadow lines between the courses of tiles
        t = k / 7
        for y in (lo, hi):
            beam(R, LEAD if m is LEAD else BLOCK, Q(a + (ra - a) * t, y + (mid - y) * t, z + rise * t), Q(b + (rb - b) * t, y + (mid - y) * t, z + rise * t), .05, .05)


R = 'Roofs'
# ---- Großer Kursaal: long hall with the round portico in the middle -------------------------------------------------------
G = 'Grosser Kursaal'
EAVE = 6.3
for x0, x1 in ((1.8, 25.8), (40.1, 64.0)):
    ws = walls(G, box4(x0, x1, 0, 14.5))
    for w in ws:
        ashlar(w, -6, 1.0, BLOCK, .1)
        ashlar(w, 1.0, EAVE - .9)
        w.box(TRIM, 0, w.L, .85, 1.0, 0, .12)
        frieze(w, EAVE)
    f = facing(ws, 0, -1)
    near = f.L if x0 < 30 else 0                      # end next to the portico
    step = -1 if x0 < 30 else 1
    for k in range(5):                                # row of tall windows divided by flat pillars
        u = near + step * (2.2 + 3.0 * k)
        window(f, u, 1.05, .95, 5.0, 4, 6, None)
        for d in (-1.5, 1.5):
            f.box(TRIM, u + d - .26, u + d + .26, .1, 5.3, 0, .2)
            f.box(TRIM, u + d - .34, u + d + .34, 5.05, 5.35, 0, .28)
    window(f, near + step * 20.2, 1.15, .95, 5.0, 4, 6)
    b = facing(ws, 0, 1)
    for k in range(6):
        window(b, 2.4 + (b.L - 4.8) * k / 5, .9, 1.6, 4.6, 3, 4)
    e = facing(ws, -1 if x0 < 30 else 1, 0)
    for k in range(3):
        window(e, e.L * (k + .5) / 3, .95, .95, 5.0, 3, 6)
roof(1.8, 64.0, 0, 14.5, EAVE + .18, 4.0, TILES)
# rear wing on the hill side
for x0, x1, y1 in ((10.0, 21.9, 20.6), (43.9, 58.0, 20.4)):
    ws = walls(G, box4(x0, x1, 14.4, y1))
    for w in ws:
        ashlar(w, -6, 4.6)
        w.box(TRIM, 0, w.L, 4.4, 4.65, -.1, .3)
    b = facing(ws, 0, 1)
    for k in range(3):
        window(b, b.L * (k + .5) / 3, .7, 2.2, 3.9, 2, 3)
    outward(R, TILES, Q((x0 + x1) / 2, 14, 0), Q(x0 - .3, y1 + .3, 4.6), Q(x1 + .3, y1 + .3, 4.6), Q(x1 + .3, 14.4, 6.4), Q(x0 - .3, 14.4, 6.4))
    for x, d in ((x0, -1), (x1, 1)):
        outward(G, STONE, Q((x0 + x1) / 2, 16, 4), Q(x, 14.4, 4.6), Q(x, y1, 4.6), Q(x, 14.4, 6.3))
# middle pavilion with its gable
CX, FRONT = 32.95, -2.7
ws = walls(G, box4(25.8, 40.1, FRONT, 6))
for w in ws:
    ashlar(w, -6, EAVE + .1)
    frieze(w, EAVE + 1.0)
f = facing(ws, 0, -1)
top = EAVE + 1.18
for s in (0, f.L):
    f.box(TRIM, s - .05 if s else -.35, s + .35 if s else .5, .1, EAVE, 0, .22)
face(G, STONE, f.p(-.6, top, .1), f.p(f.L + .6, top, .1), f.p(f.L / 2, top + 3.1, .1))
for a in (-.95, f.L + .95):
    beam(G, TRIM, f.p(a, top + .05, .3), f.p(f.L / 2, top + 3.35, .3), 1.1, .3)
for s in (-1, 1):
    outward(R, TILES, Q(CX, 5, 5), Q(CX + s * 8.1, FRONT - .8, top + .05), Q(CX + s * 8.1, 7.25, top + .05), Q(CX, 7.25, top + 3.45), Q(CX, FRONT - .8, top + 3.45))
# back wall of the hall behind the pavilion
w = Wall(G, P(40.2, 14.5), P(25.7, 14.5))
ashlar(w, -6, EAVE - .9)
frieze(w, EAVE)
for k in range(4):
    window(w, 2 + 3.5 * k, .9, 1.6, 4.6, 3, 4)
# great fan window and door behind the columns
u, spring, rad = f.L / 2, 1.9, 3.0
rim = lambda r, o, n=20: [f.p(u + r * math.cos(math.pi * k / n), spring + r * math.sin(math.pi * k / n), o) for k in range(n + 1)]
face(G, TRIM, f.p(u - rad - .6, .1, .04), f.p(u + rad + .6, .1, .04), *rim(rad + .6, .04))
face(G, GLASS, f.p(u - rad, .1, .08), f.p(u + rad, .1, .08), *rim(rad, .08))
for k in range(1, 10):
    a = math.pi * k / 10
    beam(G, WHITE, f.p(u + 1.1 * math.cos(a), spring + 1.1 * math.sin(a), .12), f.p(u + rad * math.cos(a), spring + rad * math.sin(a), .12), .1, .06)
for r in (1.1, 2.1, rad):
    pts = rim(r, .13, 14)
    for a, b in zip(pts, pts[1:]):
        beam(G, WHITE, a, b, .12, .07)
for x in (-rad, -1.1, 0, 1.1, rad):
    beam(G, WHITE, f.p(u + x, .1, .12), f.p(u + x, spring + .1, .12), .13, .07)
f.box(WHITE, u - rad, u + rad, spring - .06, spring + .1, .08, .16)
# round portico: six columns, frieze ring, painted ceiling and steps
C, CY, RR = 'Round portico', FRONT + .3, 4.55
ring = lambda r, z, n=24: [Q(CX - r * math.cos(math.pi * k / n), CY - r * math.sin(math.pi * k / n), z) for k in range(n + 1)]
shell = lambda m, prof: grid(C, m, [ring(r, z) for r, z in prof], False)
for j in range(4):
    r = RR + 1.7 - .42 * j
    shell(STEP, [(r, -3 if j == 0 else .15 * j - .52), (r, .15 * (j + 1) - .5), (r - .44 if j < 3 else 0, .15 * (j + 1) - .5)])
for k in range(6):
    a = math.pi * (k + .5) / 6
    x, y = CX - (RR - .55) * math.cos(a), CY - (RR - .55) * math.sin(a)
    turning(C, STONE, *P(x, y), [(.5, .05), (.5, .2), (.44, .28), (.44, 2.2), (.36, 5.0), (.4, 5.08), (.4, 5.2)], 18)
    turning(C, TRIM, *P(x, y), [(.36, 5.0), (.44, 5.12), (.56, 5.38), (.6, 5.45), (.6, 5.6), (0, 5.6)], 18)
shell(TRIM, [(RR - 1.1, 5.6), (RR, 5.6), (RR, 5.95)])
shell(CREAM, [(RR - .06, 5.95), (RR - .06, 6.75)])
shell(TRIM, [(RR, 6.75), (RR + .8, 6.95), (RR + .85, 7.2)])
shell(LEAD, [(RR + .85, 7.2), (RR * .5, 8.0), (0, 8.35)])
for k in range(24):
    a = math.pi * (k + .5) / 24
    p = Q(CX - (RR + .01) * math.cos(a), CY - (RR + .01) * math.sin(a), 6.12)
    beam(C, WHITE, p, (p[0], p[1], 6.6), .32 if k % 2 else .16, .12)
shell(CREAM, [(0, 5.62), (RR - 1.1, 5.6)])
for k in range(1, 14):     # painted fan under the portico roof
    a = math.pi * k / 14
    beam(C, RED, Q(CX - 1.0 * math.cos(a), CY - 1.0 * math.sin(a), 5.6), Q(CX - 2.9 * math.cos(a), CY - 2.9 * math.sin(a), 5.6), .3, .04)

# ---- glazed foyer linking the two houses -----------------------------------------------------------------------------------
G = 'Glazed link'
ws = walls(G, box4(63.9, 75.6, 1.6, 16))
for w in ws:
    w.face(STEP, 0, w.L, -6, .15)
    w.face(GLASS, 0, w.L, .15, 5.2)
    n = max(2, round(w.L / 1.9))
    for k in range(n + 1):
        w.box(STEEL, max(0, w.L * k / n - .06), min(w.L, w.L * k / n + .06), .15, 5.2, 0, .14)
    for z in (2.6, 5.1):
        w.box(STEEL, 0, w.L, z - .05, z + .05, 0, .12)
    w.box(LEAD, -.4, w.L + .4, 5.2, 5.6, -.4, 1.2)
flat(G, LEAD, box4(63.9, 75.6, 1.7, 15.9), 5.56)
for x in (66, 69, 72):
    beam(G, STEEL, Q(x, -1.6, -2), Q(x, -1.6, 4.4), .14)
flat(G, LEAD, box4(65, 73, -2.4, 1.6), 4.5)
for w in walls(G, box4(65, 73, -2.4, 1.6)):
    w.face(STEEL, 0, w.L, 4.3, 4.5)

# ---- Kleiner Kursaal: hall tower, banquet block and restaurant wing ---------------------------------------------------------
G = 'Kleiner Kursaal'


def storeys(x0, x1, y0, y1, low, top, base=STONE, gap=None):
    "sandstone ground floor, white upper floor and a painted band below the eaves"
    ws = walls(G, box4(x0, x1, y0, y1))
    for w in ws:
        ashlar(w, -6, low, base, .18, .5)
        w.box(TRIM, 0, w.L, low - .1, low + .22, 0, .16)
        w.face(PLASTER, 0, w.L, low + .2, top)
        w.face(CREAM, 0, w.L, top - .62, top - .12, .03)
        for k in range(int(w.L / .9)):
            w.box(BLOCK if k % 3 else RED, k * .9 + .2, k * .9 + .5, top - .5, top - .24, .03, .06)
    return ws


def oval(w, u, z, a=.55, b=.36):
    ring = lambda k, o: [w.p(u + a * k * math.cos(math.pi * i / 8), z + b * k * math.sin(math.pi * i / 8), o) for i in range(16)]
    face(w.g, TRIM, *ring(1.35, .04))
    face(w.g, GLASS, *ring(1, .07))


# small two-storey part next to the link
ws = storeys(75.6, 88.5, .2, 15, 3.6, 7.2)
f = facing(ws, 0, -1)
for u in (2.6, 5.6, 8.6):
    window(f, u, .6, 4.4, 6.2, 2, 3)
    window(f, u, .7, .6, 2.9, 2, 3)
roof(75.6, 88.5, .2, 15, 7.2, 3.4, BROWN, .8)
# tall hall with its tent roof and lantern
ws = storeys(88.2, 102.2, 0, 14.6, 4.0, 13.2)
for w in ws:
    n = 5
    for k in range(n):
        oval(w, w.L * (k + .5) / n, 11.6)
        window(w, w.L * (k + .5) / n, .5, 8.4, 9.9, 2, 2)
hip(R, BROWN, box4(87.2, 103.2, -1.0, 15.6), 13.2, 18.4)
for w in walls(R, box4(87.2, 103.2, -1.0, 15.6)):
    w.face(TRIM, 0, w.L, 13.0, 13.22)
    w.shelf(CREAM, 0, w.L, 13.0, -1.0, 0)
block = box4(93.9, 96.5, 6.0, 8.6)
for w in walls(R, block):
    w.face(COPPER, 0, w.L, 17.2, 18.9)
    w.box(STEEL, .3, w.L - .3, 17.9, 18.5, 0, .05)
hip(R, COPPER, box4(93.5, 96.9, 5.6, 9.0), 18.9, 19.7)
# banquet block towards the park, three tall windows at each side
ws = storeys(81.8, 98.0, -23.9, .1, 4.4, 9.6)
f, l, r = facing(ws, 0, -1), facing(ws, -1, 0), facing(ws, 1, 0)
for k in range(3):
    window(f, f.L / 2 + (k - 1) * 3.3, .95, 5.2, 8.5, 3, 5)
    window(f, f.L / 2 + (k - 1) * 3.3, .8, .7, 3.2, 3, 4)
for w in (l, r):
    for k in range(5):
        u = 2.6 + (w.L - 5.2) * k / 4
        window(w, u, .8, 5.2, 8.5, 3, 5)
        window(w, u, .7, .7, 3.2, 2, 4)
hip(R, BROWN, box4(80.8, 99.0, -24.9, .6), 9.6, 14.2)
for w in walls(R, box4(80.8, 99.0, -24.9, .6)):
    w.face(TRIM, 0, w.L, 9.42, 9.62)
    w.shelf(CREAM, 0, w.L, 9.42, -1.0, 0)
for w in walls(R, box4(88.9, 90.9, -13.2, -11.2)):
    w.face(COPPER, 0, w.L, 13.2, 14.9)
hip(R, COPPER, box4(88.5, 91.3, -13.6, -10.8), 14.9, 15.6)
# entrance terrace with its columns and carved gable on the north side of the block
E = 'Entrance terrace'
ws = walls(E, box4(75.8, 81.9, -21.5, -5.0))
for w in ws:
    front = w.n.dot(X) < -.9
    if front:
        w.face(STEP, 0, w.L, -6, .3)
        n = 5
        for k in range(n + 1):
            u = .6 + (w.L - 1.2) * k / n
            q = w.p(u, 0, -.5)
            if k < 2 or k > 3:
                turning(E, STONE, q[0], q[1], [(.42, .3), (.42, .5), (.35, .6), (.31, 3.3), (.44, 3.6), (.44, 3.75), (0, 3.75)], 14)
        w.box(STONE, w.L * .34, w.L * .66, .3, 3.75, -1, 0)
        w.face(GLASS, w.L * .39, w.L * .61, .3, 3.0, .04)
        face(E, STONE, w.p(w.L * .3, 4.7, .3), w.p(w.L * .7, 4.7, .3), w.p(w.L * .5, 6.6, .3))
        for s in (.29, .71):
            beam(E, TRIM, w.p(w.L * s, 4.7, .25), w.p(w.L * .5, 6.75, .25), .6, .25)
        turning(E, TRIM, *w.p(w.L * .5, 0, .35)[:2], [(0, 4.75), (.5, 4.8), (.42, 5.5), (.36, 5.9), (0, 6.05)], 10)
    else:
        ashlar(w, -6, 3.75, STONE, .18, .5)
    w.box(TRIM, 0, w.L, 3.75, 4.6, -.7, .25)
    w.box(TRIM, 0, w.L, 5.3, 5.45, -.3, .1)
    for k in range(int(w.L / .6)):
        w.box(TRIM, k * .6 + .2, k * .6 + .36, 4.6, 5.3, -.2, -.05)
flat(E, COPPER, box4(75.8, 81.9, -21.5, -5.0), 4.62)
face(E, STEP, *[(*p, .3) for p in box4(75.8, 81.9, -21.5, -5.0)])
face(E, CREAM, *[(*p, 3.74) for p in box4(75.8, 81.9, -21.5, -5.0)[::-1]])
# restaurant wing to the south
G = 'Restaurant wing'
ws = storeys(97.9, 128.8, -17.0, .1, 3.7, 7.6)
f, b, e = facing(ws, 0, -1), facing(ws, 0, 1), facing(ws, 1, 0)
for k in range(11):
    window(f, 2.4 + k * 2.55, .62, 4.4, 6.2, 2, 3)
for k in range(9):
    window(b, 2 + k * 3.2, .7, 4.4, 6.3, 2, 3)
    window(b, 2 + k * 3.2, .7, .9, 2.9, 2, 3)
for k in range(5):
    window(e, 2 + k * 3.2, .7, 4.4, 6.3, 2, 3)
for k in range(9):
    window(f, 2.2 + k * 3.25, 1.2, .3, 3.0, 4, 3, None)
f.box(COPPER, 0, f.L, 3.55, 3.75, 0, 3.4)                # copper roof over the open-air tables
for k in range(9):
    q = f.p(1.5 + k * 3.4, 0, 3.2)
    turning(G, WHITE, q[0], q[1], [(.16, -3), (.13, 3.5)], 8)
roof(97.9, 128.8, -17.0, .1, 7.6, 4.0, BROWN, .9, (False, True))
outward(G, PLASTER, Q(110, -8, 8), Q(97.95, -17.9, 7.6), Q(97.95, 1.0, 7.6), Q(97.95, -8.45, 11.55))
for x in (103.5, 109.5, 115.5, 121.5):                   # oval dormers
    w = Wall(R, P(x - .9, -15.2), P(x + .9, -15.2))
    if w.n.dot(Y) > 0:
        w = Wall(R, P(x + .9, -15.2), P(x - .9, -15.2))
    w.box(PLASTER, 0, 1.8, 7.9, 9.3, -3, 0)
    w.box(LEAD, -.15, 1.95, 9.3, 9.42, -3.4, .25)
    oval(w, .9, 8.65, .5, .33)
for x in (104.0, 113.0):                                 # awnings
    c = Q(x, -23.2, 4.0)
    edge = [Q(x + a * 3.4, -23.2 + b * 2.6, 2.7) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for p, q in zip(edge, edge[1:] + edge[:1]):
        outward(G, AWNING, Q(x, -23.2, 0), p, q, c)
        outward(G, AWNING, Q(x, -23.2, 2.5), p, q, (q[0], q[1], 2.35), (p[0], p[1], 2.35))
    for p in edge:
        beam(G, STEEL, (p[0], p[1], -3), p, .1)

# ---- equestrian statue of King Wilhelm I in front of the portico -------------------------------------------------------------
M = 'Rider statue'
mx, my, low = 33.0, -24.0, -1.9        # the park falls towards the river
for h, z0, z1, m in ((2.0, -3, .5, STEP), (1.5, .5, 1.0, GRANITE), (1.2, 1.0, 3.6, GRANITE), (1.45, 3.6, 3.9, GRANITE)):
    p = box4(mx - h * .72, mx + h * .72, my - h, my + h)
    for w in walls(M, p):
        w.face(m, 0, w.L, z0 + low, z1 + low)
    flat(M, m, p, z1 + low)
B = lambda a, b, w, d=None: beam(M, BRONZE, Q(mx + a[0], my + a[1], 3.9 + low + a[2]), Q(mx + b[0], my + b[1], 3.9 + low + b[2]), w, d)
B((0, .85, 1.55), (0, -.75, 1.6), .62, .75)                  # horse, facing the park
B((0, -.6, 1.7), (0, -1.25, 2.55), .36, .5)
B((0, -1.15, 2.6), (0, -1.75, 2.3), .24, .3)
for x, y, dy in ((-.2, -.65, -.1), (.2, -.65, -.45), (-.2, .8, .15), (.2, .8, -.1)):
    B((x, y, 1.4), (x, y + dy, .65), .2)
    B((x, y + dy, .7), (x, y + dy * .6, 0), .13)
B((0, .85, 1.7), (0, 1.25, .7), .16)
B((0, .05, 1.85), (0, 0, 2.85), .45, .34)                    # rider
B((0, 0, 2.85), (0, -.02, 3.3), .24)
B((-.28, 2.6 - 2.6, 2.7), (-.3, -.5, 2.25), .14)
B((.28, 0, 2.7), (.3, -.5, 2.25), .14)
for s in (-1, 1):
    B((s * .36, .05, 1.95), (s * .42, -.3, 1.0), .18)

T0 = 226.2
XS = list(range(-80, 81, 20))
ROWS = [[z - T0 for z in r] for r in (
    (222.0, 222.9, 224.1, 225.4, 226.8, 228.4, 230.3, 232.2, 234.7), (222.0, 222.8, 223.9, 225.2, 226.7, 228.4, 230.5, 232.7, 235.5),
    (222.0, 222.6, 223.7, 225.0, 226.6, 228.6, 231.0, 233.5, 236.5), (222.0, 222.5, 223.6, 225.0, 226.7, 229.0, 231.9, 234.7, 237.7),
    (221.9, 222.4, 223.4, 225.0, 227.0, 229.7, 233.1, 236.3, 239.3), (221.8, 222.2, 223.4, 225.1, 227.3, 230.5, 234.6, 238.2, 241.1),
    (221.8, 222.1, 223.3, 225.1, 227.6, 231.2, 235.8, 239.8, 242.6), (221.9, 222.1, 223.3, 225.2, 227.8, 231.7, 236.7, 240.9, 243.7),
    (222.0, 222.2, 223.4, 225.4, 228.1, 232.0, 237.1, 241.4, 244.1))]
settle(XS, XS, ROWS)
at = lambda x, y, z: Q(x, y, z)
finish('kursaal', '48.8084942, 9.2234454; x east, y north, z = 0 at 226.2 m above sea level',
       'Outline © OpenStreetMap contributors (ODbL); heights, façades and ornament after photographs',
       (('1 From the park', at(52, -78, 9), at(62, 0, 4), 28), ('2 Round portico', at(27, -25, 2.5), at(35, 0, 4), 28),
        ('3 Kleiner Kursaal', at(76, -58, 9), at(98, -10, 6), 32), ('4 From above', at(35, -80, 55), at(66, -4, 2), 30),
        ('5 From the hill', at(120, 60, 32), at(68, 0, 4), 30)),
       ground=(.15, .20, .08), sun=(50, 118 - 180), relief=(XS, XS, ROWS))

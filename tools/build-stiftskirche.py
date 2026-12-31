"""Build the Stiftskirche from its OpenStreetMap outline; heights and façades follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, settle, arch, beam, face, finish, flat, mat, outward, pick, start, turned, turning, walls

start('Stiftskirche')

STONE = mat('Church sandstone', (.42, .325, .205), .92)
DARK = mat('Weathered tower sandstone', (.27, .20, .13), .95)
NEW = mat('Pale rebuilt ashlar', (.54, .43, .27), .9)
TRIM = mat('Stone trim', (.47, .375, .245), .85)
TILES = mat('Red roof tiles', (.38, .10, .05), .9)
SLATE = mat('Dark spire slates', (.06, .075, .08), .6)
GLASS = mat('Church glass', (.09, .13, .17), .15, .3)
BAR = mat('Stone tracery', (.36, .29, .19), .9)
DOOR = mat('Bronze doors', (.06, .06, .05), .5, .5)
CLOCK = mat('Clock face', (.80, .77, .68), .6)
GOLD = mat('Gilding', (.62, .40, .08), .35, .7)
FIGURE = mat('Stone figures', (.29, .24, .17), .95)

# OSM ways 9727140, 230756803 and 230756807, © OpenStreetMap contributors (ODbL), east/north of 48.7775, 9.18,
# turned onto the church's own axes: x from the west tower to the choir, y towards the north side.
O, X, Y = V((-150.0, -90.0)), V((.740, .6726)), V((-.6726, .740))
P = lambda x, y: tuple(O + X * x + Y * y)
Q = lambda x, y, z: (*P(x, y), z)


def pointed(w, u, half, z0, spring, o=.05, lights=2, frame=TRIM):
    "pointed-arch window with mullions and a ring of tracery"
    def outline(h, base, d):
        rise = h * math.sqrt(3)                     # two arcs, each struck from the opposite springing point
        side = [(2 * h * math.cos(t) - h, 2 * h * math.sin(t)) for t in (0, .26, .52, .78)]
        pts = [(-h, base), (h, base)] + [(x, spring + y) for x, y in side] + [(0, spring + rise)] + [(-x, spring + y) for x, y in side[::-1]]
        return [w.p(u + x, z, d) for x, z in pts]
    face(w.g, frame, *outline(half + .28, z0 - .2, o))
    face(w.g, GLASS, *outline(half, z0, o + .03))
    for k in range(1, lights):
        x = -half + 2 * half * k / lights
        w.face(BAR, u + x - .06, u + x + .06, z0, spring + half * .5, o + .06)
    for k in range(1, int((spring - z0) / 2.2) + 1):
        w.face(BAR, u - half, u + half, z0 + 2.2 * k - .04, z0 + 2.2 * k + .04, o + .05)
    ring = [w.p(u + half * .42 * math.cos(math.pi * k / 5), spring + half * .72 + half * .42 * math.sin(math.pi * k / 5), o + .06) for k in range(10)]
    face(w.g, BAR, *ring)


def buttress(w, u, top, depth=1.1, m=STONE):
    "stepped pier with sloping caps"
    for z0, z1, d in ((-7, top * .55, depth), (top * .55, top, depth * .6)):
        w.box(m, u - .4, u + .4, z0, z1 - .5, -.1, d)
        face(w.g, TRIM, w.p(u - .45, z1 - .5, d + .05), w.p(u + .45, z1 - .5, d + .05), w.p(u + .45, z1 + .4, 0), w.p(u - .45, z1 + .4, 0))
        for s in (-1, 1):
            q = (w.p(u + s * .4, z1 - .5, 0), w.p(u + s * .4, z1 - .5, d), w.p(u + s * .4, z1 + .4, 0))
            face(w.g, m, *q[::-s])


def body(w, m, top, blocks=.10):
    w.face(DARK, 0, w.L, -7, .8, .1)
    w.shelf(TRIM, 0, w.L, .8, 0, .1, up=True)
    w.face(m, 0, w.L, .8, top)
    w.box(TRIM, 0, w.L, top - .35, top, 0, .35)
    for k in range(int(w.L * top * blocks)):
        u, row = pick(k, w.L, 4) * (w.L - 1.5), int(pick(k, w.L, 5) * (top - 2) / .5)
        w.face(TRIM if pick(k, 9) > .5 else DARK if m is DARK else STONE, u, u + .6 + .8 * pick(k, w.L, 6), 1 + row * .5, 1.46 + row * .5, .025)


# --- nave with its great tiled roof ----------------------------------------------------------------------
G = 'Nave'
EAVE, RIDGE = 14.0, 27.5
north, south = Wall(G, P(14, 12.1), P(-27.6, 12.1)), Wall(G, P(-27.6, -12.4), P(8, -12.4))
west, east = Wall(G, P(-27.6, 12.1), P(-27.6, -12.4)), Wall(G, P(14, -2), P(14, 12.1))
for w in (north, south, west, east):
    body(w, STONE if w in (west, north) else NEW, EAVE, 0 if w is east else .08)
for k in range(5):
    u = 5.2 + k * 5.3
    south.box(TRIM, u - .85, u + .85, 4.6, 12.0, 0, .08)       # tall straight windows of the rebuilt south side
    south.face(GLASS, u - .62, u + .62, 4.8, 11.8, .1)
    south.face(BAR, u - .05, u + .05, 4.8, 11.8, .12)
    for z in (6.5, 8.3, 10.1):
        south.face(BAR, u - .62, u + .62, z - .04, z + .04, .12)
    south.face(GLASS, u - .55, u + .55, 1.7, 2.7, .03)
south.box(TRIM, 0, south.L, 3.6, 3.85, 0, .12)
for k in range(8):
    buttress(north, 1 + k * 5.55, 12.6)
    if k < 7:
        pointed(north, 3.8 + k * 5.55, 1.15, 3.6, 8.8, lights=3)
for u in (3.2, west.L - 3.2):
    pointed(west, u, 1.2, 3.5, 8.6, lights=3)
    buttress(west, u + (-2.7 if u < 9 else 2.7), 12)
mid = -.15
for x, s in ((-27.6, -1), (14, 1)):                              # gables
    outward(G, STONE, Q(-7, mid, 18), Q(x, 12.1, EAVE), *((Q(x, -12.4, EAVE),) if s < 0 else (Q(x, -2, EAVE), Q(x, -2, 25.4))), Q(x, mid, RIDGE))
slope = lambda x, y: EAVE + (RIDGE - EAVE) * (1 - abs(y - mid) / 12.25)
for s in (-1, 1):
    y = mid + s * 13.0
    end = 14.3 if s > 0 else 8.3                                  # the south tower takes the place of the last bay
    outward(G, TILES, Q(-7, 0, 12), Q(-28.1, y, slope(0, y)), Q(end, y, slope(0, y)), Q(end, mid, RIDGE), Q(-28.1, mid, RIDGE))
    for row in range(3):                                          # small dormers
        for k in range(6 - row):
            a, b = -21 + row * 2.6 + k * 5.2, mid + s * (10 - row * 3)
            w = Wall(G, P(a - s * -.55, b), P(a + s * -.55, b))
            z = slope(0, b)
            w.box(TILES, 0, w.L, z - .4, z + 1.0, -1.4, .15)
            w.face(DOOR, .15, w.L - .15, z, z + .8, .17)

outward(G, TILES, Q(-7, 0, 12), Q(8.3, -2, slope(0, -2)), Q(14.3, -2, slope(0, -2)), Q(14.3, mid, RIDGE), Q(8.3, mid, RIDGE))
body(Wall(G, P(8, -12.4), P(8, -9)), NEW, EAVE, 0)
outward(G, NEW, Q(-7, -11, 14), Q(8, -12.4, EAVE), Q(8, -9, EAVE), Q(8, -9, slope(0, -9)))

# --- south porch with the wall of apostles ------------------------------------------------------------------
G = 'Apostle porch'
box = [P(.4, -15.1), P(7.8, -15.1), P(7.8, -11), P(.4, -11)]
for w in walls(G, box):
    body(w, NEW, 14.5)
w = walls(G, box)[0]
m = w.L / 2
w.face(TRIM, m - 2.9, m + 2.9, 6.2, 13.4, .06)
for k in range(7):
    u = m + (k - 3) * .8
    w.box(NEW, u - .44, u - .36, 6.2, 13.4, .06, .2)
    for z in (8.2, 10.9):
        if k == 3 and z < 9:
            continue
        x, y, _ = w.p(u, 0, .22)
        turning(G, FIGURE, x, y, [(.02, z - .5), (.24, z - .1), (.24, z), (.2, z + .1), (.17, z + .9), (.24, z + 1.3), (.08, z + 1.5), (.13, z + 1.7), (.01, z + 1.9)], 6)
        w.box(NEW, u - .3, u + .3, z + 2.05, z + 2.4, .06, .42)
w.face(GLASS, m - .35, m + .35, 6.4, 8.4, .08)
w.box(DOOR, m - .75, m + .75, 6.2, 7.2, .1, .8)
w.box(TRIM, m - 1.35, m + 1.35, 0, 3.6, 0, .1)
w.face(DOOR, m - 1.05, m + 1.05, .3, 3.3, .12)
for k in range(3):
    w.box(TRIM, m - 1.8 - k * .4, m + 1.8 + k * .4, -6, .36 - k * .14, 0, .8 + k * .4)
c = Q(4.1, -12, 15)
a, b, d, e = Q(-.4, -15.9, 14.45), Q(8.6, -15.9, 14.45), Q(8.6, -7.5, 14.45), Q(-.4, -7.5, 14.45)
r0, r1 = Q(4.1, -11.5, 18.0), Q(4.1, -7.5, 18.0)
for f in ((a, b, r0), (b, d, r1, r0), (e, a, r0, r1)):
    outward(G, TILES, c, *f)

# --- choir ------------------------------------------------------------------------------------------------------------
G = 'Choir'
TOP, HEAD = 17.0, 26.5
line = [P(14, -6.6), P(28.3, -6.6), P(33.3, -4.4), P(35.2, -.5), P(33.3, 3.5), P(28.3, 5.7), P(14, 5.7)]
apex, back = Q(28.0, -.45, HEAD), Q(12, -.45, HEAD)
for i, (a, b) in enumerate(zip(line, line[1:])):
    w = Wall(G, a, b)
    body(w, STONE, TOP)
    w.box(TRIM, 0, w.L, 4.0, 4.3, 0, .2)
    if i == 0:
        for u in (3.2, 8.0, 12.2):
            pointed(w, u, .95, 5.4, 11.8, lights=3)
        for u in (5.6, 10.1):
            buttress(w, u, 15.2)
    elif i < 5:
        pointed(w, w.L / 2, 1.05 if w.L > 4.4 else .95, 5.4, 12.0, lights=3)
        buttress(w, .05, 15.4)
    w2 = Wall(G, w.p(-.2, 0, .55)[:2], w.p(w.L + .2, 0, .55)[:2])
    ends = (back, apex) if i == 0 else (apex, back) if i == 5 else (apex,)
    f = [w2.p(0, TOP - .1), w2.p(w2.L, TOP - .1), *((apex, back) if i == 0 else (back, apex) if i == 5 else (apex,))]
    outward(G, TILES, Q(22, -.45, 12), *f)
G = 'North chapel'                                             # two-storey chapel beside the choir
box = turned([P(14, 5.7), P(29.2, 5.7), P(29.2, 10.2), P(27.6, 11.8), P(14, 11.8)])
for w in walls(G, box):
    body(w, STONE, 10.5)
    if w.L > 4 and (w.n.dot(Y) > .5 or w.n.dot(X) > .5):
        n = max(1, round(w.L / 4.2))
        for k in range(n):
            pointed(w, w.L * (k + .5) / n, .8, 1.8, 3.4)
            pointed(w, w.L * (k + .5) / n, .8, 6.2, 8.1)
        w.box(TRIM, 0, w.L, 5.2, 5.4, 0, .15)
for f in ([Q(13, 12.4, 10.4), Q(27.8, 12.4, 10.4), Q(27.0, 5.7, 15.2), Q(13, 5.7, 15.2)], [Q(29.8, 10.4, 10.4), Q(29.8, 5.7, 10.4), Q(27.0, 5.7, 15.2)],
          [Q(27.8, 12.4, 10.4), Q(29.8, 10.4, 10.4), Q(27.0, 5.7, 15.2)]):
    outward(G, TILES, Q(22, 7, 8), *f)


def ring(cx, cy, r, n=8, turn=.5):
    "regular outline in church axes; r is the distance to the sides"
    k = r / math.cos(math.pi / n)
    return [P(cx + k * math.cos(2 * math.pi * (i + turn) / n), cy + k * math.sin(2 * math.pi * (i + turn) / n)) for i in range(n)]


def gallery(g, poly, z, m=TRIM):
    for w in walls(g, poly):
        w.box(m, -.15, w.L + .15, z - .3, z, -.4, .5)
        w.box(m, 0, w.L, z + 1.0, z + 1.12, .3, .45)
        n = max(3, round(w.L / .5))
        for k in range(n + 1):
            w.box(m, w.L * k / n - .05, w.L * k / n + .05, z, z + 1.0, .33, .42)
    flat(g, m, poly, z)


# --- west tower: square shaft, chamfered clock stage and octagon ------------------------------------------------------------
G = 'West tower'
cx, cy, h = -26.3, -.5, 5.4
square = ring(cx, cy, h, 4)
for i, w in enumerate(walls(G, square)):
    body(w, DARK, 33.5, .06)
    for z in (9.5, 19.5, 27.0):
        w.box(TRIM, -.2, w.L + .2, z, z + .35, 0, .25)
    for u in (.6, w.L - .6):
        buttress(w, u, 29, 1.3, DARK)
    front = w.n.dot(-X) > .9
    if front:
        pointed(w, w.L / 2, 1.5, 0, 3.0, frame=TRIM)
        face(G, DOOR, *[w.p(w.L / 2 + x, z, .12) for x, z in ((-1.3, 0), (1.3, 0), (1.3, 3.0), (.7, 4.4), (0, 5.0), (-.7, 4.4), (-1.3, 3.0))])
    if front or w.n.dot(-Y) > .9:
        pointed(w, w.L / 2, 1.5, 10.8, 15.4, lights=3)
    pointed(w, w.L / 2, .6, 21.5, 24.0)
    pointed(w, w.L / 2, .8, 28.6, 31.0)
eight = ring(cx, cy, 4.75)
low = [V(p) for p in square]
for w in walls(G, eight):                                       # the four clock sides stand upright, the corners slope back
    e = w.n
    if max(abs(e.dot(X)), abs(e.dot(Y))) > .9:
        a, b = (min(low, key=lambda c: (c - V(w.p(u, 0)[:2])).length) for u in (0, w.L))
        outward(G, DARK, (*P(cx, cy), 36), (*a, 33.5), (*b, 33.5), w.p(w.L, 41.5), w.p(0, 41.5))
        c = w.p(w.L / 2, 37.3, .42)
        d = V((*w.d, 0))
        n3 = V((*w.n, 0))
        up = (V((0, 0, 8)) - n3 * .65).normalized()
        disc = lambda r, o, m, n=20: face(G, m, *[V(c) + d * (r * math.cos(2 * math.pi * k / n)) + up * (r * math.sin(2 * math.pi * k / n)) + n3 * o for k in range(n)])
        disc(1.95, .0, DOOR)
        disc(1.75, .04, CLOCK)
        disc(1.1, .07, DARK)
        for k in range(12):
            q = lambda r: V(c) + d * (r * math.cos(math.pi * k / 6)) + up * (r * math.sin(math.pi * k / 6)) + n3 * .1
            beam(G, DOOR, q(1.25), q(1.65), .12, .03)
        beam(G, GOLD, V(c) + n3 * .14, V(c) + d * .8 + up * .7 + n3 * .14, .14, .04)
        beam(G, GOLD, V(c) + n3 * .14, V(c) - d * .5 + up * 1.4 + n3 * .14, .11, .04)
    else:
        a = min(low, key=lambda c: (c - V(w.p(w.L / 2, 0)[:2])).length)
        outward(G, DARK, (*P(cx, cy), 36), (*a, 33.5), w.p(w.L, 41.5), w.p(0, 41.5))
gallery(G, eight, 41.8)
upper = ring(cx, cy, 4.15)
for w in walls(G, upper):
    w.face(DARK, 0, w.L, 41.5, 51.5)
    pointed(w, w.L / 2, .75, 44.0, 47.0)
    w.box(TRIM, 0, w.L, 49.6, 49.9, 0, .2)
gallery(G, upper, 51.5)
crown = ring(cx, cy, 3.6)
for w in walls(G, crown):
    w.face(DARK, 0, w.L, 51.5, 56.4)
    w.face(GLASS, w.L / 2 - .4, w.L / 2 + .4, 53.2, 55.0, .03)
    w.box(TRIM, -.1, w.L + .1, 56.1, 56.5, -.2, .35)
wide = ring(cx, cy, 4.0)
for a, b in zip(wide, wide[1:] + wide[:1]):
    face(G, TILES, (*a, 56.5), (*b, 56.5), Q(cx, cy, 58.6))
turning(G, GOLD, *P(cx, cy), [(.1, 58.4), (.06, 60.0), (.22, 60.2), (.06, 60.5), (.03, 61.5), (.01, 61.6)], 6)
x, y = P(cx - 4.6, cy + 6.4)                                     # stair turret
turning(G, DARK, x, y, [(1.5, -7), (1.5, 30.5)], 8, False)
turning(G, TRIM, x, y, [(1.7, 30.4), (1.7, 30.7), (.02, 33.4)], 8, False)

# --- south tower: square shaft with a slated roof storey, open lantern and spire --------------------------------------------------
G = 'South tower'
cx, cy = 11.45, -5.5
square = ring(cx, cy, 4.05, 4)
for w in walls(G, square):
    body(w, STONE, 38.5, .10)
    for z in (17.5, 23.0, 30.5):
        w.box(TRIM, -.2, w.L + .2, z, z + .35, 0, .22)
    for z0, z1 in ((24.4, 27.2), (32.0, 34.8)):
        pointed(w, w.L / 2, .95, z0, z1)
    for u in (1.4, w.L / 2, w.L - 1.4):
        arch(w, GLASS, u, .32, 37.3, 37.4, .04, 8)
gallery(G, square, 38.8)
stage = ring(cx, cy, 3.6, 4)
for w in walls(G, stage):
    w.face(STONE, 0, w.L, 38.5, 42.2)
    for u in (1.6, w.L - 1.6):
        w.face(GLASS, u - .4, u + .4, 39.6, 41.2, .03)
    m = w.L / 2                                                    # slated gable on each side
    a, b, c = w.p(m - 2.1, 42.2, .3), w.p(m + 2.1, 42.2, .3), w.p(m, 46.6, .3)
    face(G, SLATE, a, b, c)
    w.face(DOOR, m - .5, m + .5, 42.8, 44.0, .33)
    peak = Q(cx, cy, 46.6)
    for q in ((b, w.p(m + 2.1, 42.2, -2), peak, c), (w.p(m - 2.1, 42.2, -2), a, c, peak)):
        outward(G, SLATE, (*P(cx, cy), 41), *q)
foot, neck = ring(cx, cy, 4.0, 4), ring(cx, cy, 1.15)
flat(G, SLATE, foot, 42.2)
for a, b in zip(foot, foot[1:] + foot[:1]):
    outward(G, SLATE, (*P(cx, cy), 42), (*a, 42.2), (*b, 42.2), Q(cx, cy, 50.0))
x, y = P(cx, cy)
turning(G, SLATE, x, y, [(1.9, 46.0), (1.25, 48.0), (1.2, 49.6), (1.45, 49.7), (1.45, 49.9), (.02, 49.9)], 8, False)
for k in range(8):
    p = neck[k]
    beam(G, SLATE, (*p, 49.8), (*p, 52.6), .24)
turning(G, SLATE, x, y, [(1.0, 52.4), (1.55, 52.5), (1.5, 52.8), (1.0, 54.4), (.55, 57.4), (.04, 61.0)], 8, False)
turning(G, GOLD, x, y, [(.05, 60.8), (.2, 61.1), (.05, 61.4), (.04, 63.4), (.01, 63.5)], 6)
beam(G, GOLD, Q(cx, cy - .6, 62.7), Q(cx, cy + .6, 62.7), .09)
x, y = P(cx + 4.6, cy - 3.9)                                       # stair turret beside the choir
turning(G, STONE, x, y, [(1.25, -7), (1.25, 33.5)], 8, False)
turning(G, TRIM, x, y, [(1.4, 33.4), (1.4, 33.7), (.02, 35.6)], 8, False)

# Ground every 25 m (Terrarium tiles); z = 0 lies 256.8 m above sea level.
settle(range(-200, -99, 25), range(-50, -126, -25),
       [[5.0, 3.5, 1.2, -1.5, -3.6],
        [3.6, 2.2, 0.4, -1.6, -3.3],
        [2.3, 1.0, -0.5, -2.0, -3.1],
        [1.2, -0.4, -1.6, -2.7, -3.4]])
finish('stiftskirche', '48.7775, 9.18; x east, y north, z = 0 at Schillerplatz',
       'Outline © OpenStreetMap contributors (ODbL); heights and façades estimated from photographs',
       (('1 Schillerplatz', (-86, -56, 2), (-138, -82, 25), 19), ('2 From the air', (-60, -190, 85), (-150, -90, 16), 36),
        ('3 West tower', (-208, -140, 2), (-166, -104, 27), 20), ('4 South side', (-118, -148, 9), (-147, -95, 20), 21)))

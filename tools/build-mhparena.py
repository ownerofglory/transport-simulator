"""Build the MHPArena from OpenStreetMap outlines; heights and façades follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, beam, face, finish, flat, grid, letters, mat, start, turned

start('MHPArena')

# Outlines © OpenStreetMap contributors (ODbL), metres east/north of 48.7923, 9.2320. One point per roof axis.
OUTER = [(-65.0, 117.7), (-45.5, 124.0), (-24.7, 126.2), (-4.3, 124.7), (15.8, 119.0), (34.8, 110.2), (52.2, 100.0), (69.2, 88.1), (84.9, 75.0), (99.8, 60.9), (113.5, 45.3), (125.7, 28.5), (135.3, 10.0), (141.5, -10.6), (143.1, -31.1), (140.9, -51.2), (134.8, -70.7), (125.0, -88.9), (111.7, -105.2), (95.4, -118.7), (77.2, -128.7), (57.6, -135.0), (37.0, -137.1), (16.3, -135.3), (-4.0, -129.6), (-22.4, -121.0), (-40.2, -110.5), (-56.9, -98.7), (-72.5, -85.8), (-87.4, -71.6), (-101.0, -56.1), (-113.4, -39.6), (-123.3, -20.8), (-128.8, -0.8), (-130.6, 19.4), (-128.6, 41.0), (-121.9, 60.3), (-112.4, 78.8), (-98.8, 94.9), (-83.1, 108.1)]
INNER = [(-29.4, 53.1), (-35.6, 50.0), (-40.7, 46.3), (-45.5, 41.5), (-49.9, 35.7), (-53.8, 29.2), (-56.3, 23.3), (-57.8, 17.3), (-57.6, 10.5), (-56.7, 3.6), (-53.5, -4.5), (-47.4, -14.5), (-37.8, -25.0), (-27.8, -34.6), (-15.9, -44.2), (-4.1, -52.6), (8.2, -59.7), (18.6, -63.5), (27.0, -65.2), (35.0, -65.2), (41.2, -63.6), (46.5, -60.8), (51.8, -57.1), (57.3, -52.4), (62.0, -46.7), (65.3, -41.4), (67.9, -35.6), (69.9, -28.8), (70.4, -21.1), (69.2, -14.0), (65.5, -6.7), (59.6, 3.0), (50.1, 13.9), (40.0, 23.5), (27.8, 33.3), (16.3, 41.4), (4.2, 49.0), (-6.4, 52.6), (-15.6, 54.9), (-22.8, 54.8)]

CX, CY = 6.0, -5.4  # centre spot; the pitch runs from north-west to south-east
AXIS = math.atan2(-14.4 - 57.6, 71.8 + 16.7)
LONG, SHORT = 105 / 2, 68 / 2
N = 40

MEMBRANE = mat('White roof membrane', (.80, .79, .75), .8)
MEMBRANE2 = mat('Inner roof membrane', (.70, .70, .68), .7)
STEEL = mat('White ring steel', (.80, .82, .83), .45, .1)
CABLE = mat('Cables', (.42, .44, .46), .5, .4)
SEAT = mat('Red seats', (.44, .022, .028), .7)
SEAT2 = mat('Dark red seats', (.27, .014, .020), .7)
CONCRETE = mat('Stand concrete', (.42, .41, .38), .9)
SOFFIT = mat('Dark stand underside', (.075, .080, .085), .8)
RIB = mat('Raker beams', (.26, .26, .25), .9)
GLASS = mat('Stand glazing', (.055, .085, .105), .12, .3)
FRAME = mat('Dark façade frames', (.030, .034, .038), .6, .2)
GRASS = mat('Pitch light stripes', (.075, .215, .035), 1)
GRASS2 = mat('Pitch dark stripes', (.050, .160, .026), 1)
LINE = mat('Pitch markings', (.82, .82, .80), .9)
TRACK = mat('Grey pitch surround', (.16, .16, .16), .9)
BOARD = mat('Advertising boards', (.62, .64, .66), .6)
SCREEN = mat('Video screens', (.012, .014, .018), .4)
LAMP = mat('Floodlights', (.86, .87, .82), .4)
SIGN = mat('Arena lettering', (.03, .10, .26), .5)
DEPTH = 7  # foundations for the ground, which falls by 4 m around the arena
PLAZA = mat('Raised walkway', (.31, .30, .28), .95)


def spot(x, y, z=0):
    "x along the pitch, y towards the Gegentribüne"
    c, s = math.cos(AXIS), math.sin(AXIS)
    return (CX + x * c - y * s, CY + x * s + y * c, z)


def ray(ring, a):
    "distance from the centre to a closed outline"
    d = V((math.cos(a), math.sin(a)))
    best = 0
    for p, q in zip(ring, ring[1:] + ring[:1]):
        p, q = V(p) - V((CX, CY)), V(q) - V((CX, CY))
        e = q - p
        k = d.cross(e)
        if abs(k) > 1e-9:
            t, u = p.cross(e) / k, p.cross(d) / k
            if t > 0 and -1e-6 <= u <= 1 + 1e-6:
                best = max(best, t)
    return best


side = lambda a: math.sin(a - AXIS) ** 2  # 1 beside the pitch, 0 behind the goals
at = lambda a, r, z: (CX + r * math.cos(a), CY + r * math.sin(a), z)
angles = sorted(math.atan2(p[1] - CY, p[0] - CX) for p in OUTER)
R1 = [ray(OUTER, a) for a in angles]
R0 = [ray(INNER, a) for a in angles]
low = lambda a: 20.5 + 5.5 * side(a)      # lower compression ring
high = lambda a: 30.5 + 9.0 * side(a)     # upper compression ring
eye = lambda a: 27.0 + 3.0 * side(a)      # tension ring around the opening
between = lambda i: (angles[i], angles[(i + 1) % N] + (2 * math.pi if i == N - 1 else 0))

# --- pitch ---------------------------------------------------------------------------------
G = 'Pitch'
for i in range(14):
    x0, x1 = -LONG + 2 * LONG * i / 14, -LONG + 2 * LONG * (i + 1) / 14
    face(G, GRASS if i % 2 else GRASS2, spot(x0, -SHORT, .04), spot(x1, -SHORT, .04), spot(x1, SHORT, .04), spot(x0, SHORT, .04))
ring_in = [(LONG + 4, SHORT + 4), (-LONG - 4, SHORT + 4), (-LONG - 4, -SHORT - 4), (LONG + 4, -SHORT - 4)]
ring_mid = [(LONG, SHORT), (-LONG, SHORT), (-LONG, -SHORT), (LONG, -SHORT)]
for k in range(4):
    a, b, c, d = ring_mid[k], ring_mid[(k + 1) % 4], ring_in[(k + 1) % 4], ring_in[k]
    face(G, GRASS2, *[spot(*p, .03) for p in (a, d, c, b)])


def stroke(x0, y0, x1, y1, w=.22):
    d = V((x1 - x0, y1 - y0)).normalized() * w / 2
    n = V((-d.y, d.x))
    face(G, LINE, *[spot(x, y, .06) for x, y in ((x0 - n.x, y0 - n.y), (x1 - n.x, y1 - n.y), (x1 + n.x, y1 + n.y), (x0 + n.x, y0 + n.y))])


for x0, y0, x1, y1 in ((-LONG, -SHORT, LONG, -SHORT), (-LONG, SHORT, LONG, SHORT), (0, -SHORT, 0, SHORT), (-LONG, -SHORT, -LONG, SHORT), (LONG, -SHORT, LONG, SHORT)):
    stroke(x0, y0, x1, y1)
for s in (-1, 1):
    for depth, half in ((16.5, 20.16), (5.5, 9.16)):
        stroke(s * LONG, -half, s * (LONG - depth), -half)
        stroke(s * LONG, half, s * (LONG - depth), half)
        stroke(s * (LONG - depth), -half, s * (LONG - depth), half)
    for y in (-3.66, 3.66):
        beam(G, LINE, spot(s * LONG, y, 0), spot(s * LONG, y, 2.44), .14)
    beam(G, LINE, spot(s * LONG, -3.66, 2.44), spot(s * LONG, 3.66, 2.44), .14)
for i in range(32):
    a, b = 2 * math.pi * i / 32, 2 * math.pi * (i + 1) / 32
    stroke(9.15 * math.cos(a), 9.15 * math.sin(a), 9.15 * math.cos(b), 9.15 * math.sin(b))

# --- stands --------------------------------------------------------------------------------
M = 120
corner = []  # rounded rectangle that the first row follows
for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
    for k in range(7):
        a = math.radians(a0 + 15 * k)
        corner.append(spot(sx * (LONG + 8.5 - 9) + 9 * math.cos(a), sy * (SHORT + 8.5 - 9) + 9 * math.sin(a))[:2])
# every sixth cell is a narrow stairway between two blocks of seats
fan = [2 * math.pi * (i // 6 + (0 if i % 6 == 0 else (i % 6 - .72) / 5.28)) / (M // 6) for i in range(M + 1)]
inner = [ray(corner, a) for a in fan]
outer = [ray(OUTER, a) - 8.0 for a in fan]
flat(G, TRACK, turned([at(a, r + .3, 0)[:2] for a, r in zip(fan[:-1], inner)]), .0)


def tier(rows, frac0, frac1, z0, z1):
    "stepped seating between two fractions of the depth of the stand"
    for i in range(M):
        a, b = fan[i], fan[i + 1]
        aisle = i % 6 == 0
        for r in range(rows):
            f0, f1 = (frac0 + (frac1 - frac0) * (r + k) / rows for k in (0, 1))
            h0 = lambda t, k=r: z0(t) + (z1(t) - z0(t)) * (k / rows) ** 1.18
            m = CONCRETE if aisle else SEAT2 if (r + i // 6) % 4 == 0 else SEAT
            p = lambda t, f, n, z: at(t, inner[n] + (outer[n] - inner[n]) * f, z)
            za, zb, ya, yb = h0(a, r), h0(b, r), h0(a, r + 1), h0(b, r + 1)
            face('Stands', m, p(a, f1, i, za), p(b, f1, i + 1, zb), p(b, f0, i + 1, zb), p(a, f0, i, za))
            face('Stands', SEAT2 if not aisle else CONCRETE, p(b, f1, i + 1, zb), p(a, f1, i, za), p(a, f1, i, ya), p(b, f1, i + 1, yb))


front = lambda a: 1.1
mid = lambda a: 10.5
upper0 = lambda a: 12.4
upper1 = lambda a: 18.2 + 4.6 * side(a)
tier(13, 0, .56, front, mid)
tier(9, .52, 1, upper0, upper1)
for i in range(M):
    a, b = fan[i], fan[i + 1]
    p = lambda t, f, n, z: at(t, inner[n] + (outer[n] - inner[n]) * f, z)
    band = lambda m, f, z0, z1: face('Stands', m, p(a, f, i, z0(a)), p(b, f, i + 1, z0(b)), p(b, f, i + 1, z1(b)), p(a, f, i, z1(a)))
    inwards = lambda m, f, z0, z1: face('Stands', m, p(b, f, i + 1, z0(b)), p(a, f, i, z0(a)), p(a, f, i, z1(a)), p(b, f, i + 1, z1(b)))
    inwards(BOARD if i % 3 else SEAT, 0, lambda t: 0, front)
    inwards(GLASS, .56, mid, upper0)                                   # boxes and gangways between the tiers
    inwards(CONCRETE, .52, lambda t: 11.7, lambda t: 13.3)             # parapet of the upper tier
    face('Stands', SOFFIT, p(b, .52, i + 1, 11.7), p(b, .60, i + 1, 11.7), p(a, .60, i, 11.7), p(a, .52, i, 11.7))
    # The back of the upper tier leans out over the glazed ground floors.
    face('Stands', SOFFIT, p(a, .80, i, 9.6), p(b, .80, i + 1, 9.6), p(b, 1.02, i + 1, upper1(b) - 1.8), p(a, 1.02, i, upper1(a) - 1.8))
    band(RIB, 1.02, lambda t: upper1(t) - 1.8, lambda t: upper1(t) + .9)
    inwards(RIB, 1, lambda t: upper1(t), lambda t: upper1(t) + .9)
    face('Stands', RIB, p(a, 1.02, i, upper1(a) + .9), p(b, 1.02, i + 1, upper1(b) + .9), p(b, 1, i + 1, upper1(b) + .9), p(a, 1, i, upper1(a) + .9))
    main = math.sin((a + b) / 2 - AXIS) < -.55                       # rebuilt Haupttribüne towards Mercedesstraße
    for z0, z1 in ((0, 4.5), (5.1, 9.6)):
        band(GLASS if main or i % 4 else CONCRETE, .80, lambda t: z0, lambda t: z1)
    band(CONCRETE, .805, lambda t: 4.5, lambda t: 5.1)
    if main:
        # Hospitality floors stand in front of the old slope.
        band(GLASS, .97, lambda t: 5.6, lambda t: 15.0)
        for z in (5.2, 8.4, 11.6, 14.8):
            band(STEEL, .975, lambda t: z, lambda t: z + .55)
        face('Stands', CONCRETE, p(a, .975, i, 15.3), p(b, .975, i + 1, 15.3), p(b, .80, i + 1, 15.3), p(a, .80, i, 15.3))
        face('Stands', SOFFIT, p(b, .80, i + 1, 5.2), p(b, .975, i + 1, 5.2), p(a, .975, i, 5.2), p(a, .80, i, 5.2))
        beam('Stands', FRAME, p(a, .975, i, 5.6), p(a, .975, i, 15.0), .18)
    beam('Stands', RIB, p(a, .80, i, 0), p(a, .80, i, 9.4), .5)
    if not main:
        beam('Stands', RIB, p(a, .81, i, 9.2), p(a, 1.03, i, upper1(a) - 1.4), .45, .9)
        if i % 3 == 0:
            beam('Stands', RIB, p(a, .94, i, 0), p(a, .94, i, 15.5 + 2 * side(a)), .7)
    face('Stands', PLAZA, p(a, .80, i, .02), p(a, 1.09, i, .02), p(b, 1.09, i + 1, .02), p(b, .80, i + 1, .02))
    band(CONCRETE, 1.09, lambda t: -DEPTH, lambda t: 1.0)
    inwards(CONCRETE, 1.085, lambda t: 0, lambda t: 1.0)

# --- roof ------------------------------------------------------------------------------------
G = 'Roof'
for i in range(N):
    a, b = between(i)
    j = (i + 1) % N
    cols, rows = 6, 9
    zone = lambda s0, s1, bulge, n: [[
        at(a + (b - a) * u / cols,
           (R1[i] * (1 - u / cols) + R1[j] * u / cols) * (1 - s) + (R0[i] * (1 - u / cols) + R0[j] * u / cols) * s
           + 1.7 * math.sin(math.pi * u / cols) * max(0, 1 - 6 * s) * -1,
           low(a + (b - a) * u / cols) * (1 - s) + eye(a + (b - a) * u / cols) * s - 1.6 * math.sin(math.pi * s)
           + bulge * math.sin(math.pi * u / cols) * (1 + .12 * math.cos(2 * math.pi * 7 * s)))
        for u in range(cols + 1)] for s in (s0 + (s1 - s0) * k / n for k in range(n + 1))]
    for m, skin in ((MEMBRANE, zone(.02, .80, 2.3, rows)), (MEMBRANE2, zone(.81, 1.0, 1.2, 3))):
        grid(G, m, skin)
        grid(G, m, [[(x, y, z - .06) for x, y, z in row] for row in skin], flip=True)   # underside, seen from the seats
    # The upper ring carries the opening on one cable per axis; ties stiffen it against the lower ring.
    top, foot, hole = at(a, R1[i], high(a)), at(a, R1[i], low(a)), at(a, R0[i], eye(a))
    beam(G, CABLE, top, hole, .16)
    beam(G, CABLE, foot, hole, .22)
    for s in (.25, .5, .75):
        q = [V(top).lerp(V(hole), s), V(foot).lerp(V(hole), s)]
        beam(G, CABLE, q[0], q[1] - V((0, 0, 1.2 * math.sin(math.pi * s))), .07)
    beam('Rings', STEEL, at(a, R1[i] + .9, -DEPTH), at(a, R1[i], high(a)), .85, 1.0)
    for level, w in ((low, .95), (high, .95)):
        beam('Rings', STEEL, at(a, R1[i], level(a)), at(b, R1[j], level(b)), w)
    beam('Rings', CABLE, at(a, R1[i], low(a)), at(b, R1[j], high(b)), .09)
    beam('Rings', CABLE, at(b, R1[j], low(b)), at(a, R1[i], high(a)), .09)
    beam(G, STEEL, hole, at(b, R0[j], eye(b)), .55)
    beam(G, CABLE, at(a, R0[i], eye(a) - 2.0), at(b, R0[j], eye(b) - 2.0), .22)
    for k in range(3):
        t = a + (b - a) * (k + .5) / 3
        r = R0[i] + (R0[j] - R0[i]) * (k + .5) / 3 + 1
        beam(G, LAMP, at(t - .008, r, eye(t) - 1.4), at(t + .008, r, eye(t) - 1.4), .5)

# Floodlight frames above the opening, two on each long side, and the two video screens.
for x, s in ((-24, 1), (24, 1), (-24, -1), (24, -1)):
    c = V(spot(x, 0))
    d = math.atan2(*(V(spot(x, s * 60)) - V((CX, CY, 0))).yx)
    r = ray(INNER, d)
    base = V(at(d, r, eye(d)))
    t = V((math.cos(AXIS), math.sin(AXIS), 0))
    for k in (-5.5, 0, 5.5):
        beam(G, STEEL, base + t * k, base + t * k + V((0, 0, 7.5)), .22)
    for h in (5.2, 6.3, 7.4):
        beam(G, STEEL, base + t * -6.5 + V((0, 0, h)), base + t * 6.5 + V((0, 0, h)), .14)
        for k in range(9):
            q = base + t * (-6 + 1.5 * k) + V((0, 0, h))
            beam(G, LAMP, q - t * .5, q + t * .5, .75)
for s in (-1, 1):
    d = AXIS + (0 if s > 0 else math.pi)
    r = ray(INNER, d) + 2
    t = V((-math.sin(d), math.cos(d), 0))
    c = V(at(d, r, eye(d) - 6.2))
    beam(G, SCREEN, c - t * 6.5, c + t * 6.5, .7, 6.4)
    for k in (-5, 5):
        beam(G, STEEL, c + t * k, c + t * k + V((0, 0, 6)), .2)

# --- name between the rings, towards Mercedesstraße and the Cannstatter Wasen ------------------
for heading in (AXIS - math.pi / 2, AXIS + math.pi * .80):
    zc = (low(heading) + high(heading)) / 2 + .6

    def place(x, y):
        a = heading + x / ray(OUTER, heading)
        return at(a, ray(OUTER, a) + .75, zc + y)

    letters('Rings', SIGN, 'MHPArena', 7.0, place, 1.08)

finish('mhparena', '48.7923, 9.2320; x east, y north, z = 0 at the pitch',
       'Outlines © OpenStreetMap contributors (ODbL); heights and façades estimated from photographs',
       (('1 From the air', (-205, -215, 165), (4, -4, 8), 34), ('2 From Mercedesstraße', (-120, -190, 9), (-10, -30, 17), 26),
        ('3 Inside', spot(-66, -44, 17), spot(18, 12, 9), 20), ('4 Cannstatt side', (-250, 175, 40), (0, 0, 16), 36)))

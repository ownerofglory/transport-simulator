"""Build the Mercedes-Benz Museum from its OpenStreetMap outline; ribbons and openings follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, beam, face, finish, flat, grid, letters, mat, plinth, start, turned

start('Mercedes-Benz Museum')

# OSM relations 14292942, 14296387 and way 1073598797, © OpenStreetMap contributors (ODbL), metres east/north of 48.7881, 9.2340.
OUTER = turned([
    (0.2, -25.7), (7.1, -23.5), (15.0, -20.0), (22.9, -16.3), (27.8, -13.4), (30.7, -11.7), (33.1, -10.0), (35.4, -8.0),
    (37.2, -5.7), (38.2, -3.8), (38.9, -2.1), (39.6, 0.2), (39.8, 2.8), (39.9, 5.2), (39.6, 7.6), (39.0, 10.1), (37.3, 13.5),
    (35.0, 16.8), (30.8, 21.2), (27.0, 25.1), (21.7, 30.1), (16.6, 34.6), (10.9, 39.0), (4.1, 43.9), (-3.8, 48.8), (-7.3, 50.6),
    (-9.5, 51.6), (-11.3, 52.0), (-13.5, 52.4), (-15.8, 52.5), (-17.9, 52.3), (-20.3, 51.7), (-22.7, 50.9), (-24.6, 49.9),
    (-26.4, 48.5), (-28.3, 46.8), (-29.9, 44.7), (-31.3, 42.4), (-32.5, 39.5), (-34.1, 34.5), (-36.0, 28.2), (-37.9, 20.6),
    (-39.4, 12.3), (-40.4, 3.7), (-40.8, -2.6), (-41.0, -12.5), (-40.8, -16.0), (-40.0, -19.0), (-38.8, -21.9), (-37.6, -23.6),
    (-36.1, -25.2), (-34.4, -26.7), (-32.6, -28.1), (-30.7, -29.2), (-28.1, -30.4), (-26.0, -30.8), (-23.8, -31.2),
    (-21.8, -31.1), (-19.2, -30.7), (-9.5, -28.6), (-0.4, -25.9)])
ATRIUM = turned([
    (-22.4, 12.3), (-18.6, 15.0), (-14.5, 17.4), (-10.8, 19.2), (-6.4, 20.6), (-2.0, 21.7), (2.3, 22.2), (6.5, 22.3), (6.9, 18.1),
    (7.1, 13.9), (6.7, 10.0), (6.1, 5.6), (5.2, 2.2), (4.0, -1.7), (2.6, -5.0), (1.2, -7.8), (-3.2, -5.8), (-6.7, -3.9),
    (-9.9, -1.6), (-12.9, 0.6), (-15.4, 3.1), (-17.8, 5.8), (-20.1, 8.7)])

ALU = mat('Brushed aluminium', (.60, .62, .64), .38, .45)
EDGE = mat('Aluminium edges', (.36, .38, .40), .5, .4)
SEAM = mat('Panel joints', (.33, .35, .37), .6, .3)
GLASS = [mat(f'Museum glass {i}', c, .08, .35) for i, c in enumerate(((.045, .085, .095), (.070, .120, .130), (.030, .058, .068)))]
MULLION = mat('Leaning mullions', (.42, .45, .46), .4, .4)
CONCRETE = mat('Raking columns', (.36, .36, .35), .85)
ROOF = mat('Roof terraces', (.40, .40, .38), .9)
SKYLIGHT = mat('Atrium roof glass', (.16, .25, .30), .08, .4)
LETTER = mat('Dark lettering', (.05, .055, .06), .5)
FLAG = mat('Navy flags', (.012, .025, .075), .7)
BASE = mat('Plinth stone', (.30, .30, .29), .95)

# Position and outward normal along the outline, by share of its length.
lengths = [0]
for p, q in zip(OUTER, OUTER[1:] + OUTER[:1]):
    lengths.append(lengths[-1] + math.dist(p, q))
TOTAL = lengths[-1]


def raw(u):
    s = u % 1 * TOTAL
    i = max(k for k in range(len(OUTER)) if lengths[k] <= s)
    p, q = V(OUTER[i]), V(OUTER[(i + 1) % len(OUTER)])
    return p.lerp(q, (s - lengths[i]) / (lengths[i + 1] - lengths[i]))


def spot(u, z, out=0):
    p = sum((raw(u + d) for d in (-.008, -.004, 0, .004, .008)), V((0, 0))) / 5
    t = (raw(u + .012) - raw(u - .012)).normalized()
    return (p.x + t.y * out, p.y - t.x * out, z)


def share(x, y):
    "share of the outline length nearest to a direction from the middle"
    return min((k / 400 for k in range(400)), key=lambda u: -(raw(u) - V((-3, 9))).normalized().dot(V((x, y)).normalized()))


wave = lambda u, phase: math.sin(2 * math.pi * (u - phase))
WEST, EAST, NORTH = share(-1, -.45), share(1, -.1), share(-.35, 1)
crown = lambda u: 45.4 + 2.1 * wave(u, WEST + .25)          # the south-west leaf is lower, as mapped
# The two mapped ribbons climb around the building, so every edge rises and falls.
RIBBONS = [
    (lambda u: 7.6 + 1.3 * wave(u, WEST), lambda u: 15.8 + 1.5 * wave(u, WEST + .1)),
    (lambda u: 21.6 + 1.4 * wave(u, WEST + .3), lambda u: 30.3 + 1.6 * wave(u, WEST + .4)),
    (lambda u: 36.3 + 1.3 * wave(u, WEST + .6), crown),
]
# Openings where a ribbon folds away: ribbon, middle, width at its lower and upper edge, sideways lean.
OPENINGS = [(0, NORTH + .10, .055, .15, .02), (1, EAST + .10, .16, .06, -.03), (1, WEST + .20, .05, .13, .03), (2, NORTH + .02, .14, .07, .02)]

# --- glass body ------------------------------------------------------------------------------
G = 'Glass'
M = 144
levels = [0, 7.5, 15, 22.5, 30, 37.5]
for i in range(M):
    a, b = i / M, (i + 1) / M
    for k, z in enumerate(levels):
        z1a, z1b = (levels[k + 1],) * 2 if k < 5 else (crown(a) - 1.4, crown(b) - 1.4)
        tone = GLASS[(i * 7 + k * 5 + i // 3) % 3]
        face(G, tone, spot(a, z, -1.7), spot(b, z, -1.7), spot(b, z1b, -1.7), spot(a, z1a, -1.7))
        lean = (.55 if (i + k) % 2 else -.55) / M
        if k < 5 or i % 2:
            beam(G, MULLION, spot(a - lean, z, -1.6), spot(a + lean, z1a, -1.6), .16)
    face(G, EDGE, spot(a, crown(a) - 1.4, -1.6), spot(b, crown(b) - 1.4, -1.6), spot(b, crown(b), -1.6), spot(a, crown(a), -1.6))
    for z in levels[1:]:
        beam(G, EDGE, spot(a, z, -1.62), spot(b, z, -1.62), .35, .12)
for i in range(36):                                          # raking columns behind the ground floor glass
    u = i / 36
    beam(G, CONCRETE, spot(u, 0, -1.2), spot(u + (.012 if i % 2 else -.012), RIBBONS[0][0](u) + .2, -1.0), .7)
for k in (-1.5, -.5, .5, 1.5):                                # entrance doors
    u = WEST + .03 + k * 3 / TOTAL
    c = [spot(u - 1.2 / TOTAL, 0, -1.4), spot(u + 1.2 / TOTAL, 0, -1.4), spot(u + 1.2 / TOTAL, 2.8, -1.4), spot(u - 1.2 / TOTAL, 2.8, -1.4)]
    face(G, LETTER, *c)

# --- aluminium ribbons ----------------------------------------------------------------------
G = 'Ribbons'
PROFILE = [(0, -.25), (.04, .15), (.3, .42), (.6, .42), (.94, .12), (1, -.25)]  # height share, bulge
for r, (low, high) in enumerate(RIBBONS):
    cuts = sorted(((m, w0, w1, lean) for k, m, w0, w1, lean in OPENINGS if k == r), key=lambda c: c[0])
    for k, (m, w0, w1, lean) in enumerate(cuts):
        m2, v0, v1, lean2 = cuts[(k + 1) % len(cuts)]
        m2 += 0 if k + 1 < len(cuts) else 1
        begin = lambda v: m - lean / 2 + lean * v + (w0 * (1 - v) + w1 * v) / 2
        end = lambda v: m2 - lean2 / 2 + lean2 * v - (v0 * (1 - v) + v1 * v) / 2
        n = max(8, round((end(.5) - begin(.5)) * M))

        def skin(t, v, out):
            u = begin(v) + (end(v) - begin(v)) * t
            return spot(u, low(u) + (high(u) - low(u)) * v, out)

        grid(G, ALU, [[skin(j / n, v, out) for j in range(n + 1)] for v, out in PROFILE])
        inner = [[skin(j / n, v, -1.7) for j in range(n + 1)] for v in (0, 1)]
        outer = [[skin(j / n, v, -.25) for j in range(n + 1)] for v in (0, 1)]
        grid(G, EDGE, [inner[0], outer[0]], smooth=False)      # soffit
        grid(G, EDGE, [outer[1], inner[1]], smooth=False)      # upper return
        for t, turn in ((0, -1), (1, 1)):                      # slanted ends
            edge = [skin(t, v, out) for v, out in PROFILE] + [skin(t, v, -1.7) for v, _ in PROFILE[::-1]]
            for (p, q), (s, w) in zip(zip(edge[:5], edge[1:6]), zip(edge[:5:-1], edge[-2:4:-1])):
                face(G, EDGE, *([s, p, q, w][::-turn]))
        for j in range(1, n):
            if j % 2 == 0:
                for (v0_, o0), (v1_, o1) in zip(PROFILE[1:], PROFILE[2:-1]):
                    p, q = skin(j / n, v0_, o0 + .03), skin(j / n, v1_, o1 + .03)
                    d = V(skin(j / n + .0004, v0_, o0 + .03)) - V(p)
                    d = d.normalized() * .035
                    face(G, SEAM, V(p) - d, V(p) + d, V(q) + d, V(q) - d)

# --- roof -------------------------------------------------------------------------------------
G = 'Roof'
flatz = lambda x, y: 43.2 + 1.9 * V((x + 3, y - 9)).dot(V((.75, .66))) / 40
rim = [spot(i / M, 0, -1.8)[:2] for i in range(M)]
hole = ATRIUM
from mathutils.geometry import tessellate_polygon
pts = [*rim, *hole]
for tri in tessellate_polygon([[V((*p, 0)) for p in rim], [V((*p, 0)) for p in hole]]):
    a, b, c = (V(pts[i]) for i in tri)
    tri = tri if (b - a).cross(c - a) > 0 else tri[::-1]
    face(G, ROOF, *[(*pts[i], flatz(*pts[i])) for i in tri])
for i in range(M):                                            # inside of the parapet
    a, b = i / M, (i + 1) / M
    p, q = rim[i], rim[(i + 1) % M]
    face(G, EDGE, (*q, flatz(*q)), (*p, flatz(*p)), (*p, crown(a)), (*q, crown(b)))
c = V((sum(p[0] for p in ATRIUM) / len(ATRIUM), sum(p[1] for p in ATRIUM) / len(ATRIUM)))
dome = [[(*(c + (V(p) - c) * s), 44.4 + z) for p in ATRIUM + ATRIUM[:1]] for s, z in ((1, 0), (.8, 1.1), (.5, 2.0), (.15, 2.4), (.01, 2.4))]
grid(G, SKYLIGHT, dome)
for k, p in enumerate(ATRIUM):
    q = ATRIUM[(k + 1) % len(ATRIUM)]
    face(G, EDGE, (*p, 42.5), (*q, 42.5), (*q, 44.5), (*p, 44.5))
    for a, b in zip(dome[:3], dome[1:4]):
        beam(G, MULLION, a[k], b[k], .16)
for x, y in ((20, 8), (-16, 38), (-24, -14)):                 # plant rooms on the three leaves
    beam(G, EDGE, (x, y, 42), (x, y, 45.4), 7, 5)

# --- name, flags and foundation -------------------------------------------------------------------
G = 'Ribbons'
u0 = WEST + .03
letters(G, LETTER, 'Mercedes-Benz Museum', 2.1, lambda x, y: spot(u0 + x / TOTAL, (RIBBONS[0][0](u0 + x / TOTAL) + RIBBONS[0][1](u0 + x / TOTAL)) / 2 + y, .46), 1.0)
G = 'Forecourt'
for k in range(5):
    x, y, _ = spot(WEST + .10 + k * .017, 0, 11)
    beam(G, MULLION, (x, y, 0), (x, y, 10), .16)
    d = V((.5, .86, 0))
    p = V((x, y, 9.7))
    for s in (1, -1):
        face(G, FLAG, *[p, p - V((0, 0, 4.6)), p - V((0, 0, 4.6)) + d * 1.5, p + d * 1.5][::s])
plinth('Glass', BASE, [spot(i / 72, 0, -1.7)[:2] for i in range(72)], 6)

finish('mercedes-museum', '48.7881, 9.2340; x east, y north, z = 0 at the entrance',
       'Outlines and heights © OpenStreetMap contributors (ODbL); ribbons and façades estimated from photographs',
       (('1 Entrance side', (-112, -38, 5), (-4, 6, 21), 28), ('2 From the air', (90, -115, 95), (-3, 8, 20), 34),
        ('3 East side', (118, 42, 6), (-2, 10, 21), 30), ('4 North side', (-50, 150, 14), (-4, 12, 22), 32)))

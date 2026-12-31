"""Seven bridges that carry the Stadtbahn, one Blender file each.

Run: blender -b --python tools/build-tram-bridges.py -- name …   (all seven without a name)
Outlines, piers and track lines © OpenStreetMap contributors (ODbL); ground heights from Terrarium tiles.
The collections 'Track preview', 'Approaches' and 'Surroundings' only give context: the app draws its own track and ground.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, beam, face, finish, flat, grid, mat, start, turned, turning, walls

TRACK, NEAR, SCENE = 'Track preview', 'Approaches', 'Surroundings'


def paint():
    global ASPHALT, PAVING, BALLAST, RAIL, WHITE, CONCRETE, PALE, DARKC, STEEL, GREY, OCHRE, YELLOW, BROWN, BRICK, GLASS, GRASS, WATER, ARCH, CABLE, POLE, DARK
    ASPHALT = mat('Asphalt', (.085, .087, .092), .92)
    PAVING = mat('Footway asphalt', (.23, .225, .22), .95)
    BALLAST = mat('Ballast', (.13, .115, .10), 1)
    RAIL = mat('Rails', (.30, .27, .25), .4, .8)
    WHITE = mat('Road markings', (.78, .78, .76), .8)
    CONCRETE = mat('Weathered concrete', (.40, .385, .355), .92)
    PALE = mat('Pale concrete', (.56, .545, .51), .9)
    DARKC = mat('Shaded concrete', (.25, .24, .225), .95)
    STEEL = mat('Galvanised railings', (.42, .44, .45), .45, .5)
    GREY = mat('Grey steel girders', (.27, .29, .29), .6, .2)
    OCHRE = mat('Ochre steel girders', (.43, .235, .055), .6)
    YELLOW = mat('Yellow edge beam', (.78, .43, .03), .55)
    BROWN = mat('Dark brown girders', (.105, .07, .05), .7)
    BRICK = mat('Red brick', (.31, .125, .08), .9)
    GLASS = mat('Dark openings', (.03, .036, .042), .3)
    GRASS = mat('Grass banks', (.14, .20, .075), 1)
    WATER = mat('River', (.045, .085, .085), .12)
    ARCH = mat('Light grey arch steel', (.66, .64, .59), .45, .1)
    CABLE = mat('Carbon hangers', (.05, .05, .055), .35, .2)
    POLE = mat('Masts', (.33, .35, .36), .5, .4)
    DARK = mat('Black fittings', (.03, .03, .032), .5)


class Line:
    "line along the bridge: s metres from its start, offsets o to the left"

    def __init__(self, pts, heights):
        self.pts, self.at = [V(p) for p in pts], [0]
        for a, b in zip(self.pts, self.pts[1:]):
            self.at.append(self.at[-1] + (b - a).length)
        self.L, self.heights = self.at[-1], heights

    def spot(self, s):
        "mapped lines have corners; the average over 12 m bends them like a real curve"
        return sum((self.raw(s + d) for d in (-6, -4, -2, 0, 2, 4, 6)), V((0, 0))) / 7

    def raw(self, s):
        k = next((i for i in range(1, len(self.at) - 1) if s < self.at[i]), len(self.at) - 1)
        a, b = self.pts[k - 1], self.pts[k]
        return a + (b - a) * ((s - self.at[k - 1]) / (self.at[k] - self.at[k - 1]))

    def left(self, s):
        d = (self.spot(s + 5) - self.spot(s - 5)).normalized()
        return V((-d.y, d.x))

    def z(self, s):
        "deck height, rounded off over 24 m"
        def raw(q):
            hs = self.heights
            if q <= hs[0][0]:
                return hs[0][1]
            for (a, u), (b, v) in zip(hs, hs[1:]):
                if q <= b:
                    return u + (v - u) * (q - a) / (b - a)
            return hs[-1][1]
        return sum(raw(s + d) for d in range(-12, 13, 4)) / 7

    def p(self, s, o, z=0):
        q = self.spot(s) + self.left(s) * o
        return V((q.x, q.y, self.z(s) + z))

    def locate(self, x, y):
        "nearest s and its offset"
        s = min((k / 2 for k in range(int(self.L * 2) + 1)), key=lambda s: (self.spot(s) - V((x, y))).length)
        return s, (V((x, y)) - self.spot(s)).dot(self.left(s))

    def edges(self, poly):
        "offsets of the outline to the right and left of each s"
        def find(s):
            q, n, hits = self.spot(s), self.left(s), []
            for a, b in zip(poly, poly[1:] + poly[:1]):
                a, b = V(a) - q, V(b) - q
                d = b - a
                k = d.x * n.y - d.y * n.x
                if abs(k) > 1e-9:
                    u = (a.y * n.x - a.x * n.y) / k
                    if -1e-9 <= u <= 1 + 1e-9:
                        hits.append((a + d * u).dot(n))
            return max(h for h in hits if h < 0), min(h for h in hits if h > 0)
        return find


def steps(a, b, d=4):
    n = max(1, round((b - a) / d))
    return [a + (b - a) * k / n for k in range(n + 1)]


def val(f, s):
    return f(s) if callable(f) else f


def top(line, g, m, S, lo, hi, z=0):
    grid(g, m, [[line.p(s, val(hi, s), val(z, s)), line.p(s, val(lo, s), val(z, s))] for s in S], False)


def sweep(line, g, m, S, lo, hi, z0, z1, under=None):
    "box section along the line, heights measured from the deck"
    c = [[line.p(s, val(o, s), val(z, s)) for o, z in ((lo, z0), (hi, z0), (hi, z1), (lo, z1))] for s in S]
    for (i, j), mm in (((3, 0), m), ((0, 1), under or m), ((1, 2), m), ((2, 3), m)):
        grid(g, mm, [[r[i], r[j]] for r in c], False, flip=False)
    face(g, m, *c[0][::-1])
    face(g, m, *c[-1])


def railing(line, g, S, o, h=1.05, m=None, gap=2.0, rails=(1, .66, .33), base=0):
    m = m or STEEL
    for f in rails:
        w = .045 if f == 1 else .02
        sweep(line, g, m, S, lambda s: val(o, s) - w, lambda s: val(o, s) + w, base + h * f - 2 * w, base + h * f)
    for s in steps(S[0] + .1, S[-1] - .1, gap):
        beam(g, m, line.p(s, val(o, s), base), line.p(s, val(o, s), base + h - .05), .06)


def tracks(line, S, offsets, bed, poles=(), pole_o=0):
    "ballast, rails and overhead line masts; the app replaces these with its own"
    top(line, TRACK, BALLAST, S, bed[0], bed[1], .06)
    for o in offsets:
        for r in (-.7525, .7525):
            sweep(line, TRACK, RAIL, S, lambda s: val(o, s) + r - .035, lambda s: val(o, s) + r + .035, .07, .2)
    for s in poles:
        beam(TRACK, POLE, line.p(s, pole_o), line.p(s, pole_o, 7.2), .24)
        for o in offsets:
            beam(TRACK, POLE, line.p(s, pole_o, 6.3), line.p(s, val(o, s), 5.9), .07)
    for o in offsets:
        sweep(line, TRACK, DARK, S, lambda s: val(o, s) - .012, lambda s: val(o, s) + .012, 5.7, 5.725)


def lanes(line, g, S, lo, hi, n):
    top(line, g, ASPHALT, S, lo, hi, .04)
    for k in range(1, n):
        o = lambda s: val(lo, s) + (val(hi, s) - val(lo, s)) * k / n
        for s in range(int(S[0]) + 3, int(S[-1]) - 5, 9):
            top(line, g, WHITE, [s, s + 3], lambda q: o(q) - .06, lambda q: o(q) + .06, .055)
    for f, d in ((lo, .3), (hi, -.42)):
        top(line, g, WHITE, S, lambda s: val(f, s) + d, lambda s: val(f, s) + d + .12, .055)


def bank(line, S, lo, hi, ground, cone=None):
    "grass embankment from the deck edges down to the ground"
    for o, side in ((lo, -1), (hi, 1)):
        rows = []
        for s in S:
            a = line.p(s, val(o, s))
            out = line.left(s) * side * max(a.z - ground, .1) * 1.6
            rows.append([a, V((a.x + out.x, a.y + out.y, ground - .3))])
        grid(NEAR, GRASS, rows, False, flip=side < 0)
    if cone:
        s, d = cone
        a, b = line.p(s, val(lo, s)), line.p(s, val(hi, s))
        ahead = V((line.left(s).y, -line.left(s).x)) * d * max(a.z - ground, .1) * 1.1
        q = [a, b, V((b.x + ahead.x, b.y + ahead.y, ground - .3)), V((a.x + ahead.x, a.y + ahead.y, ground - .3))]
        n = line.left(s) * 1.6 * (a.z - ground)
        lo2, hi2 = V((a.x - n.x, a.y - n.y, ground - .3)), V((b.x + n.x, b.y + n.y, ground - .3))
        for f in ((q[0], q[1], q[2], q[3]), (q[0], q[3], lo2), (q[1], hi2, q[2])):
            up = (f[1] - f[0]).cross(f[2] - f[1]).z > 0
            face(NEAR, GRASS, *(f if up else f[::-1]))


def column(g, m, x, y, z0, z1, r=1.15, cap=True):
    turning(g, m, x, y, [(r, z0), (r, z1 - (.5 if cap else 0)), *([(r * 1.25, z1 - .35), (r * 1.25, z1)] if cap else []), (0, z1)], 18)


def block(g, m, poly, z0, z1, lid=None):
    poly = turned(poly)
    for w in walls(g, poly):
        w.face(m, 0, w.L, z0, z1)
    flat(g, lid or m, poly, z1)


def sheet(m, poly, z):
    flat(SCENE, m, turned(poly), z)


def lamp(line, g, s, o, reach, h=9):
    a, b = line.p(s, o), line.p(s, o, h)
    beam(g, POLE, a, b, .16)
    tip = line.p(s, o + reach, h + .25)
    beam(g, POLE, b, tip, .09)
    beam(g, POLE, tip, line.p(s, o + reach + math.copysign(.9, reach), h + .25), .3, .14)


def relief(xs, ys, rows, zero, wet=.5, bed=-1.5):
    "ground for the preview: river cells drop below the water, edges run out"
    low = [[(z - zero if z - zero > wet else bed) for z in r] for r in rows]
    return [xs[0] - 500, *xs, xs[-1] + 500], [ys[0] + 500, *ys, ys[-1] - 500], [[r[0], *r, r[-1]] for r in (low[0], *low, low[-1])]


# ---------------------------------------------------------------------------------------------------------
def koenig_karls():
    "1976 steel bridge at Mercedesstraße: yellow edges, ochre box girders, rows of round columns"
    G = 'Bridge'
    outline = [(-66.9, -50.1), (-54, -70.6), (-8.9, -34.4), (5, -24.3), (18.1, -15.8), (34, -6.3), (50.3, 2.6), (81.2, 19.4), (101.1, 31.6),
               (120, 44), (138, 58), (92, 102), (80, 84), (71.6, 75.4), (69.1, 74.2), (17.6, 41.4), (-10.1, 22.7), (-38.8, 1.3), (-74, -25.5), (-81.6, -26.8)]
    line = Line([(-68, -49), (-28.9, -19), (-.2, 2), (20.5, 15.2), (71.8, 46.9), (85, 55.5), (106, 69.5), (118, 77.5)],
                [(0, 6.6), (60, 7.9), (120, 8.6), (175, 8.0), (223, 6.6)])
    edge = line.edges(outline)
    S = steps(4, line.L - 3)
    R, L = (lambda s: edge(s)[0]), (lambda s: edge(s)[1])
    sweep(line, G, PALE, S, lambda s: R(s) + .3, lambda s: L(s) - .3, -.32, 0, under=BROWN)
    for o, d in ((R, 1), (L, -1)):
        lo, hi = (lambda s: o(s)), (lambda s: o(s) + d * .45)
        sweep(line, G, YELLOW, S, *((lo, hi) if d > 0 else (hi, lo)), -.62, .16)
    # box girders over the column rows, brackets under the cantilevers
    for o, m in ((-17.4, OCHRE), (-5.8, BROWN), (5.8, BROWN), (17.4, OCHRE)):
        haunch = lambda s: -1.75 - .55 * max(0, 1 - min(abs(s - c) for c in (26, 76, 130, 183)) / 24)
        sweep(line, G, m, S, o - 1.7, o + 1.7, haunch, -.3)
    for s in steps(6, line.L - 5, 4):
        for o, a in ((R, -19), (L, 19)):
            u, v, w = line.p(s, o(s) - math.copysign(.5, a), -.34), line.p(s, a, -.34), line.p(s, a, -1.5)
            q = V((line.left(s).y, -line.left(s).x, 0)) * .09
            for e in (q, -q):
                f = [p + e for p in (u, v, w)]
                face(G, OCHRE, *(f if (f[1] - f[0]).cross(f[2] - f[1]).dot(e) > 0 else f[::-1]))
            f = [u - q, u + q, w + q, w - q]
            face(G, OCHRE, *(f if (f[1] - f[0]).cross(f[2] - f[1]).z < 0 else f[::-1]))
        if round(s / 4) % 2:
            for a, b in ((-15.7, -7.5), (-4.1, 4.1), (7.5, 15.7)):
                beam(G, BROWN, line.p(s, a, -.75), line.p(s, b, -.75), .25, .85)
    for x, y in ((-46.6, -12.5), (-40.2, -21), (-33.9, -29.3), (-27.6, -37.5), (-6.9, 16.5), (-.6, 8.1), (5.8, -.2), (12.2, -8.6),
                 (36.7, 44.6), (43.6, 35), (50.5, 25.5), (57.4, 16),
                 (85.5, 80.7), (91.9, 72.4), (97.8, 64), (104.1, 55.8), (110.1, 47.5), (89, 97), (97, 90), (105, 82), (113, 74), (121, 66), (129, 59)):
        s, o = line.locate(x, y)
        near = min((-17.4, -5.8, 5.8, 17.4), key=lambda q: abs(q - o))
        on = abs(near - o) < 2.4
        column(G, BROWN, x, y, -2, line.z(s) - (2.2 if on else .35))
        if not on:
            beam(G, BROWN, line.p(s, o, -1.1), line.p(s, near, -1.1), .9, 1.5)
    # deck: footway, road, tracks with paved strips, road, cycle path
    sweep(line, G, PALE, S, lambda s: L(s) - 3.5, lambda s: L(s) - 3.1, 0, .85)
    sweep(line, G, PALE, S, lambda s: R(s) + 6.7, lambda s: R(s) + 7.1, 0, .85)
    top(line, G, PAVING, S, lambda s: L(s) - 3.1, lambda s: L(s) - .45, .1)
    top(line, G, PAVING, S, lambda s: R(s) + .45, lambda s: R(s) + 6.7, .1)
    lanes(line, G, S, 6.6, lambda s: L(s) - 3.5, 4)
    lanes(line, G, S, lambda s: R(s) + 7.1, -6.6, 4)
    for a, b in ((3.5, 6.6), (-6.6, -3.5)):
        sweep(line, G, PALE, S, a, b, 0, .16)
        top(line, G, PAVING, S, a + .2, b - .2, .17)
    railing(line, G, S, lambda s: L(s) - .22, base=.16)
    railing(line, G, S, lambda s: R(s) + .22, base=.16)
    for o, d in ((lambda s: L(s) - 3.3, 1), (lambda s: R(s) + 6.9, -1)):
        railing(line, G, S, o, h=.38, rails=(1,), base=.85)
    for k, s in enumerate(steps(14, line.L - 12, 34)):
        lamp(line, G, s, 6.2, 2.4)
        lamp(line, G, s, -6.2, -2.4)
        lamp(line, G, s, L(s) - .8, -2.2, 8)
    a, b = line.locate(20.5, 15.2)[0], line.locate(83, 54)[0]
    for u, v in ((3.45, 6.3), (-6.3, -3.45)):
        sweep(line, TRACK, PALE, steps(a, b), u, v, .17, 1.0)
    tracks(line, S, (-1.8, 1.8), (-3.5, 3.5), steps(20, line.L - 20, 33))
    for s, d in ((4, -1), (line.L - 3, 1)):
        q = steps(*sorted((s, s + d * .8)), 1)
        sweep(line, G, CONCRETE, q, lambda _: R(s) + .4, lambda _: L(s) - .4, -9, -.32)
        q = steps(*sorted((s + d * .8, s + d * 60)))
        top(line, NEAR, ASPHALT, q, lambda _: R(s), lambda _: L(s), 0)
        bank(line, q, lambda _: R(s), lambda _: L(s), 3.5)
    sheet(WATER, [(-500, -500), (560, -500), (560, 560), (-500, 560)], 0)
    xs, ys = list(range(-120, 151, 30)), list(range(130, -81, -30))
    rows = [[218.0, 218.1, 218.0, 218.0, 218.0, 218.3, 220.1, 221.5, 222.6, 223.5], [219.4, 218.0, 218.0, 218.0, 218.0, 218.3, 219.7, 221.1, 222.4, 223.3],
            [221.0, 217.6, 218.0, 218.0, 218.0, 218.0, 220.7, 222.0, 222.6, 223.3], [221.5, 218.2, 218.0, 218.0, 218.0, 217.8, 219.4, 220.8, 223.2, 223.3],
            [222.2, 219.7, 217.7, 218.2, 218.0, 218.0, 217.8, 218.1, 222.9, 222.9], [222.8, 221.1, 219.4, 217.4, 218.0, 218.0, 218.0, 217.8, 219.6, 222.8],
            [223.4, 222.3, 222.2, 219.7, 217.8, 218.2, 218.0, 218.1, 217.4, 220.9], [223.8, 223.2, 222.9, 223.3, 220.2, 217.4, 218.0, 218.0, 218.2, 218.0]]
    finish('koenig-karls-bruecke', '48.79964, 9.21092; x east, y north, z = 0 at the Neckar, 218 m above sea level',
           'Outline and columns © OpenStreetMap contributors (ODbL); deck layout and colours after photographs',
           (('1 From the river bank', (95, -92, 5), (8, 2, 6), 28), ('2 From the air', (60, -190, 95), (18, 10, 4), 34),
            ('3 On the deck', (-62, -40, 15), (10, 6, 8), 24), ('4 Underneath', (42, -34, 2.6), (4, 14, 5), 20)),
           ground=(.17, .21, .11), relief=relief(xs, ys, rows, 218), sun=(52, 48))


def insel():
    "Inselstraße between Wasenstraße and Untertürkheim: three concrete bridges over a road, the locks and the railway side"
    line = Line([(-69, -68.2), (-44.4, -43.9), (61, 62.5), (178.5, 188.4), (199.5, 211.8)],
                [(0, 6.3), (90, 7.4), (150, 7.3), (230, 6.7), (300, 7.6), (353, 8.0)])
    locks = [(70.4, 53.7), (14.4, -2.2), (-14.1, -27.1), (-30.5, -10.6), (51.9, 71.9)]
    rail = [(185, 215.2), (220.7, 206.7), (197.3, 181), (189.8, 183.9), (165.5, 193.5)]
    wide = lambda _: (-13.1, 13.1)
    parts = [(1, 34, wide, (), 1.1), (*(line.locate(*p)[0] for p in ((-21.5, -20), (60.6, 62.1))), wide,
             tuple(line.locate(*p)[0] for p in ((47.2, 51), (33.3, 37.2), (19.6, 23.4))), 1.6),
             (line.locate(180, 190)[0], line.L - 1, lambda s: (max(line.edges(rail)(s)[0], -16), min(line.edges(rail)(s)[1], 16)), (), 1.2)]
    def deck(g, S, edge):
        R, L = (lambda s: edge(s)[0]), (lambda s: edge(s)[1])
        lanes(line, g, S, 3.6, lambda s: L(s) - 3, 2)
        lanes(line, g, S, lambda s: R(s) + 4.4, -3.6, 1)
        sweep(line, g, PALE, S, lambda s: L(s) - 3, lambda s: L(s) - .4, 0, .14)
        sweep(line, g, PALE, S, lambda s: R(s) + .4, lambda s: R(s) + 4.4, 0, .14)
        top(line, g, PAVING, S, lambda s: L(s) - 2.8, lambda s: L(s) - .4, .15)
        top(line, g, PAVING, S, lambda s: R(s) + .4, lambda s: R(s) + 4.2, .15)
        for a, b in ((3.3, 3.6), (-3.6, -3.3)):
            sweep(line, g, PALE, S, a, b, 0, .18)
    for n, (a, b, edge, piers, depth) in enumerate(parts):
        G, S = ('Road bridge', 'Lock bridge', 'Railway bridge')[n], steps(a, b)
        R, L = (lambda s: edge(s)[0]), (lambda s: edge(s)[1])
        sweep(line, G, PALE, S, R, L, -.3, 0, under=DARKC)
        for o, d in ((R, 1), (L, -1)):
            lo, hi = (lambda s: o(s)), (lambda s: o(s) + d * .4)
            sweep(line, G, PALE, S, *((lo, hi) if d > 0 else (hi, lo)), -.55, .22)
            railing(line, G, S, lambda s: o(s) + d * .2, base=.22)
        for o in (-10.2, -6.1, -2, 2, 6.1, 10.2):   # prestressed girders, seen in the shade below the deck
            sweep(line, G, CONCRETE, S, o - .55, o + .55, -depth - .3, -.3)
        for s in piers:      # wall piers across the full width, as mapped
            sweep(line, G, CONCRETE, [s - 1.2, s + 1.2], -14.4, 14.4, lambda q: -line.z(q) - 2, -depth - .3)
            for o in (-14.4, 14.4):
                turning(G, CONCRETE, *line.p(s, o).xy, [(1.2, -2), (1.2, line.z(s) - depth - .3)], 16)
                flat(G, CONCRETE, [(line.p(s, o).x + 1.2 * math.cos(t * math.pi / 8), line.p(s, o).y + 1.2 * math.sin(t * math.pi / 8)) for t in range(16)],
                     line.z(s) - depth - .29)
        for s, d in ((a, -1), (b, 1)):
            q = sorted((s, s + d * 1.2))
            sweep(line, G, CONCRETE, q, lambda _: R(s), lambda _: L(s), lambda t: -line.z(t) - 1, -.3)
        deck(G, S, edge)
        for s in steps(a + 8, b - 8, 30):
            lamp(line, G, s, edge(s)[1] - .7, -2.4)
    for a, b in ((-40, parts[0][0] - 1.2), (parts[0][1] + 1.2, parts[1][0] - 1.2), (parts[1][1] + 1.2, parts[2][0] - 1.2), (line.L + .2, line.L + 40)):
        S = steps(a, b)
        top(line, NEAR, PAVING, S, -13.1, 13.1, 0)
        deck(NEAR, S, wide)
        bank(line, S, -13.1, 13.1, 2.4 if b < 250 else 4)
    tracks(line, steps(-40, line.L + 40), (-1.6, 1.6), (-3.3, 3.3), steps(-20, line.L + 20, 36))
    sheet(WATER, [(-500, -500), (700, -500), (700, 700), (-500, 700)], .1)
    xs, ys = list(range(-120, 241, 40)), list(range(240, -121, -40))
    rows = [[220.5, 221.4, 222.4, 223.4, 224.0, 224.0, 224.1, 225.2, 226.0, 226.2], [220.5, 220.4, 221.5, 222.5, 223.2, 223.5, 223.5, 223.5, 224.1, 224.8],
            [220.5, 220.5, 220.6, 221.7, 222.7, 223.4, 223.9, 224.1, 224.7, 225.2], [220.3, 220.5, 220.5, 220.5, 222.4, 223.3, 224.5, 225.5, 225.9, 226.0],
            [221.9, 220.4, 220.5, 220.8, 220.8, 223.5, 224.9, 226.0, 226.3, 226.2], [223.3, 221.7, 220.7, 221.1, 221.1, 221.9, 224.6, 226.2, 226.0, 225.9],
            [224.1, 223.3, 221.9, 220.8, 221.0, 221.0, 221.5, 224.0, 225.3, 225.8], [224.0, 223.0, 222.2, 222.2, 220.8, 221.0, 221.0, 220.7, 225.4, 225.8],
            [224.0, 222.8, 222.2, 222.4, 222.6, 221.2, 221.0, 221.1, 220.4, 225.3], [224.3, 222.7, 221.8, 221.9, 223.5, 223.2, 220.5, 221.1, 221.2, 221.2]]
    finish('inselstrasse-bruecken', '48.7772, 9.2453; x east, y north, z = 0 at the locks, 221 m above sea level',
           'Outlines, piers and lanes © OpenStreetMap contributors (ODbL); girders and railings inferred',
           (('1 From the lock', (95, -45, 6), (18, 22, 4), 26), ('2 From the air', (150, -130, 110), (55, 60, 2), 30),
            ('3 On the deck', (-34, -52, 16), (30, 28, 7), 26), ('4 Underneath', (52, 6, 2.2), (16, 38, 4.5), 20)),
           ground=(.17, .21, .11), relief=relief(xs, ys, rows, 221), sun=(52, 48))


def hofen():
    "Hofener Brücke at Auwiesen: a girder bridge behind the brick-topped piers of the Hofen weir"
    G, T = 'Bridge', 'Weir piers'
    outline = [(3.6, -4.9), (17.9, -.7), (16, -4.5), (14.8, -8.5), (13.4, -15.3), (12.1, -25.5), (13.1, -77.6), (12.6, -153.4), (11.6, -162.6), (9, -173.6),
               (-14.6, -166.2), (-10.8, -157.5), (-8.8, -151.2), (-7.1, -140.8), (-6.8, -130), (-7.1, -105), (-6.3, -78), (-7, -50), (-7.2, -15), (-7.4, -7.3)]
    line = Line([(1.1, -5.6), (.6, -12), (.2, -19.4), (.1, -77.5), (-1, -142.7), (-2.4, -153), (-3.9, -160.1), (-6.6, -168.8)],
                [(0, 3.4), (20, 3.9), (130, 4.1), (164, 4.7)])
    edge = line.edges(outline)
    S = steps(2, line.L - 1)
    R, L = (lambda s: edge(s)[0]), (lambda s: edge(s)[1])
    sweep(line, G, PALE, S, R, L, -.3, 0, under=DARKC)
    for o, d in ((R, 1), (L, -1)):
        lo, hi = (lambda s: o(s)), (lambda s: o(s) + d * .35)
        sweep(line, G, PALE, S, *((lo, hi) if d > 0 else (hi, lo)), -.42, .16)
        railing(line, G, S, lambda s: o(s) + d * .18, base=.16)
    for o in (-5.7, -2, 1.7, 5.4, 9.1, 11.3):
        sweep(line, G, GREY, S, o - .28, o + .28, -1.5, -.3)
        sweep(line, G, GREY, S, o - .5, o + .5, -1.58, -1.5)
    for s in steps(6, line.L - 6, 6):
        beam(G, GREY, line.p(s, -5.4, -.85), line.p(s, 11, -.85), .2, .7)
    top(line, G, PAVING, S, lambda s: R(s) + .35, -3.4, .1)
    lanes(line, G, S, 3.7, lambda s: L(s) - 2.7, 2)
    sweep(line, G, PALE, S, lambda s: L(s) - 2.7, lambda s: L(s) - .35, 0, .14)
    top(line, G, PAVING, S, lambda s: L(s) - 2.5, lambda s: L(s) - .35, .15)
    sweep(line, G, PALE, S, 3.35, 3.7, 0, .16)
    for s in steps(12, line.L - 12, 30):
        lamp(line, G, s, L(s) - .6, -2.2)
    # the mapped piers: y across the river, a pointed nose upstream (west), brick machine rooms on top
    for y, half in ((-50, 2.1), (-77.5, 2.5), (-105, 2.1), (-132, 2.2)):
        flow = [(-21.6, y), (-19.4, y - half), (13, y - half), (14.8, y), (13, y + half), (-19.4, y + half)]
        block(T, CONCRETE, flow, -3, 2.1)
        hut = [(-21.2, y), (-19.3, y - half + .1), (-7.8, y - half + .1), (-7.8, y + half - .1), (-19.3, y + half - .1)]
        block(T, CONCRETE, hut, 2.1, 6.6)
        block(T, BRICK, hut, 6.6, 8.6, CONCRETE)
        grow = [(-21.9, y), (-19.6, y - half - .25), (-7.4, y - half - .25), (-7.4, y + half + .25), (-19.6, y + half + .25)]
        block(T, DARKC, grow, 8.6, 8.85)
        flat(T, DARKC, [p for p in turned(grow)][::-1], 8.6)
        for w in walls(T, turned(hut)):
            if w.L < 8 and abs(w.n.x) > .9:
                w.face(GLASS, .6, w.L - .6, 7, 8.2, .03)
            elif w.L > 8:  # gate recess with a rounded head, and a strip of windows
                u0, u1 = (3.4, 7.6) if w.d.x > 0 else (w.L - 7.6, w.L - 3.4)
                w.box(DARKC, u0 - .25, u1 + .25, 2.2, 2.4, 0, .15)
                w.face(GLASS, u0, u1, 2.4, 4.4, .04)
                mid, r = (u0 + u1) / 2, (u1 - u0) / 2
                pts = [w.p(mid + r * math.cos(t * math.pi / 10), 4.4 + r * .75 * math.sin(t * math.pi / 10), .04) for t in range(11)]
                face(T, GLASS, *pts)
                for k in range(4):
                    v = w.L * (k + .6) / 4.4
                    w.face(GLASS, v, v + .9, 7.35, 8.05, .03)
    for a, b in ((-52.1, -75), (-80, -102.9), (-107.1, -129.8)):  # weir gates
        for x, z0, z1, m in ((-14.6, -3, 1.15, GREY),):
            block(T, m, [(x, b), (x + .5, b), (x + .5, a), (x, a)], z0, z1)
            for k in range(1, 6):
                y = a + (b - a) * k / 6
                beam(T, m, (x - .15, y, z0), (x - .15, y, z1), .18)
            beam(T, STEEL, (x + .25, a, 2.4), (x + .25, b, 2.4), .5, .12)
    for y0, y1 in ((-33.5, -27.5), (-15.5, -11.5)):               # lock walls
        block(T, CONCRETE, [(-60, y0), (24, y0), (24, y1), (-60, y1)], -3, 1.6)
    for x, y in ((-10.5, -30.5), (-10.5, -13.5)):
        block(T, CONCRETE, [(x - 3.4, y - 1.5), (x + 3.4, y - 1.5), (x + 3.4, y + 1.5), (x - 3.4, y + 1.5)], 1.6, 4.6)
        block(T, BRICK, [(x - 3.4, y - 1.5), (x + 3.4, y - 1.5), (x + 3.4, y + 1.5), (x - 3.4, y + 1.5)], 4.6, 6.4, DARKC)
    P = 'Power house'
    house = [(20, -155), (35, -155), (35, -131), (20, -131)]
    block(P, CONCRETE, house, -3, 3.2)
    block(P, BRICK, house, 3.2, 9.6, DARKC)
    block(P, DARKC, [(19.6, -155.4), (35.4, -155.4), (35.4, -130.6), (19.6, -130.6)], 9.6, 9.9)
    for w in walls(P, turned(house)):
        for k in range(round(w.L / 3.8)):
            u = w.L * (k + .5) / round(w.L / 3.8)
            w.face(GLASS, u - .8, u + .8, 4.2, 8.4, .03)
            for z in (5.6, 7):
                w.face(STEEL, u - .8, u + .8, z - .04, z + .04, .05)
    for x in (24, 31):
        turning(P, DARKC, x, -143, [(.9, 9.9), (.9, 10.7), (1.3, 10.8), (0, 11.4)], 14)
    for s, d in ((2, -1), (line.L - 1, 1)):
        sweep(line, G, CONCRETE, sorted((s, s + d)), lambda _: R(s), lambda _: L(s), -7, -.3)
        q = steps(*sorted((s + d, s + d * 40)))
        top(line, NEAR, ASPHALT, q, lambda _: R(s), lambda _: L(s), 0)
        bank(line, q, lambda _: R(s), lambda _: L(s), 1.2 if d < 0 else 4)
    tracks(line, S, (-1.6, 1.6), (-3.4, 3.35), steps(10, line.L - 10, 31))
    sheet(WATER, [(-500, -700), (500, -700), (500, 500), (-500, 500)], .02)
    xs, ys = [-240, -60, 60, 240], [40, 10, -4, -10, -160, -168, -200, -260]
    rows = [[2, 2, 1.6, 1.5], [1.9, 1.9, 1.8, 1.5], [1.6, 1.6, 1.6, 1.4], [-3] * 4, [-3] * 4, [3.6, 3.6, 2.6, 2.5], [5.4, 5.4, 4, 3.6], [6, 6, 5, 4]]
    finish('hofener-bruecke', '48.83893, 9.22395; x east, y north, z = 0 at the upper Neckar level, 211.4 m above sea level',
           'Outline, piers and power house © OpenStreetMap contributors (ODbL); piers and girders after photographs',
           (('1 From upstream', (-95, -128, 4), (-4, -74, 4), 28), ('2 From the air', (-120, -210, 75), (0, -85, 0), 30),
            ('3 On the deck', (-4.6, -4, 9), (3, -60, 5), 24), ('4 From downstream', (80, -60, 7), (6, -100, 4), 26)),
           ground=(.17, .21, .11), relief=(xs, ys, rows))


def aubruecke():
    "Aubrücke at Elbestraße: one flat concrete arch between two solid abutments"
    G = 'Bridge'
    outline = [(14.2, -14.6), (16.2, -3.9), (24.9, 42.4), (30.1, 70.7), (12.8, 73.9), (9.4, 55.6), (4.1, 26.7), (-3.1, -11.3), (-5.3, -23.2), (12, -26.4)]
    line = Line([(17.4, 73), (15.1, 59.3), (1.5, -12.2), (.5, -18.2), (-1, -24)], [(0, 8.0), (50, 8.9), (98, 8.6)])
    edge = line.edges(outline)
    S = steps(.6, line.L - .6, 2)
    R, L = (lambda s: edge(s)[0]), (lambda s: edge(s)[1])
    a, b = line.locate(15.1, 59.3)[0], line.locate(1.5, -12.2)[0]
    mid, half = (a + b) / 2, (b - a) / 2
    # the vault: 1.3 m thick at the crown, springing from the abutments just above the water
    under = lambda s: 7.35 - 6.3 * abs((s - mid) / half) ** 2.2 - line.z(s)
    A = steps(a, b, 2)
    sweep(line, G, PALE, S, R, L, -.35, 0, under=DARKC)
    for o, d, in ((R, 1), (L, -1)):   # spandrel walls, set back a little under the footways
        lo, hi = (lambda s: o(s) + d * .5), (lambda s: o(s) + d * 1.1)
        sweep(line, G, CONCRETE, A, *((lo, hi) if d > 0 else (hi, lo)), under, -.35)
        ring = lambda s: min(under(s) + .75, -.36)
        lo, hi = (lambda s: o(s) + d * .35), (lambda s: o(s) + d * .5)
        sweep(line, G, PALE, A, *((lo, hi) if d > 0 else (hi, lo)), under, ring)
        lo, hi = (lambda s: o(s) - d * .1), (lambda s: o(s) + d * .4)
        sweep(line, G, PALE, S, *((lo, hi) if d > 0 else (hi, lo)), -.5, .2)
        railing(line, G, S, lambda s: o(s) + d * .15, base=.2)
    sweep(line, G, DARKC, A, lambda s: R(s) + 1, lambda s: L(s) - 1, under, lambda s: min(under(s) + .7, -.36))
    for s0, s1 in ((.6, a), (b, line.L - .6)):
        sweep(line, G, CONCRETE, steps(s0, s1), lambda s: R(s) + .3, lambda s: L(s) - .3, lambda s: -line.z(s) - 2, -.35)
        q = s1 if s1 < mid else s0
        d = 1 if s1 < mid else -1
        sweep(line, G, PALE, sorted((q, q + d * 1.4)), lambda s: R(s) + .1, lambda s: L(s) - .1, -line.z(q) - 2, 1.1 - line.z(q))
        for z in (2.4, 4.2, 6):       # joints in the abutment walls
            for o, e in ((R, -1), (L, 1)):
                lo, hi = (lambda s: o(s) - e * .3 + min(e, 0) * .03), (lambda s: o(s) - e * .3 + max(e, 0) * .03)
                sweep(line, G, DARKC, steps(s0 + .1, s1 - .1), lo, hi, z - line.z(mid), z + .08 - line.z(mid))
    lanes(line, G, S, 3.5, lambda s: L(s) - 3, 2)
    sweep(line, G, PALE, S, lambda s: L(s) - 3, lambda s: L(s) - .4, 0, .14)
    top(line, G, PAVING, S, lambda s: L(s) - 2.8, lambda s: L(s) - .4, .15)
    sweep(line, G, PALE, S, 3.15, 3.5, 0, .18)
    top(line, G, PAVING, S, lambda s: R(s) + .4, -2.95, .08)
    for s in (14, 48, 82):
        lamp(line, G, s, L(s) - .7, -2.3)
    tracks(line, steps(-40, line.L + 30), (-1.6, 1.6), (-3, 3.15), (12, 46, 80))
    for s, d in ((.6, -1), (line.L - .6, 1)):
        q = steps(*sorted((s, s + d * 60)))
        top(line, NEAR, ASPHALT, q, lambda _: R(s), lambda _: L(s), 0)
        bank(line, q, lambda _: R(s), lambda _: L(s), 7)
    # the river runs from west-north-west; its banks slope up to the road
    sheet(WATER, [(-700, 6), (-137, 0), (-60, -8), (0, -13), (300, -40), (700, -60), (700, 75), (300, 60), (30, 57), (-20, 72), (-140, 120), (-700, 300)], .02)
    xs, ys = [-400, -60, 0, 60, 400], [400, 110, 74, 58, 48, 4, -12, -26, -90, -400]
    rows = [[8, 8, 8, 8, 8], [6, 6.4, 7.4, 7.6, 7], [1.5, 2.2, 6.6, 6.8, 5], [-.8, -.8, .8, .8, .6], [-2] * 5, [-2] * 5, [.8, .8, .8, .8, .8], [7.4, 7.6, 8, 8, 8], [9] * 5, [10] * 5]
    finish('aubruecke', '48.8262, 9.2107; x east, y north, z = 0 at the Neckar, 211.7 m above sea level',
           'Outline and abutments © OpenStreetMap contributors (ODbL); vault shape inferred from the mapped arch and its 69 m opening',
           (('1 From upstream', (-78, 4, 4), (8, 24, 4), 28), ('2 From the air', (-85, -70, 60), (8, 22, 2), 30),
            ('3 On the deck', (17, 84, 14), (6, 20, 8), 26), ('4 Underneath', (32, 6, 1.8), (4, 34, 4.5), 20)),
           ground=(.17, .21, .11), relief=(xs, ys, rows))


def feuerbach():
    "viaduct at Sportpark Feuerbach over Föhrichstraße, with the footbridge beside it"
    G, F = 'Viaduct', 'Footbridge'
    line = Line([(-27, 21), (-9.2, 9), (18.7, -11.2), (31.1, -23.2), (47.3, -39.9), (63.5, -57.7)], [(0, 6.8), (60, 6.3), (126, 5.4)])
    S, half = steps(0, line.L, 3), 4.7
    sweep(line, G, PALE, S, -half, half, -.28, 0, under=DARKC)
    for a, b in ((-half, -half + .35), (half - .35, half)):
        sweep(line, G, PALE, S, a, b, -.5, .55)
        railing(line, G, S, (a + b) / 2, h=.55, base=.55, rails=(1, .5))
    # trough-shaped box girder with sloping webs
    rows = [[line.p(s, o, z) for o, z in ((3.4, -.28), (2.3, -1.6), (-2.3, -1.6), (-3.4, -.28))] for s in S]
    for k in range(3):
        grid(G, CONCRETE, [[r[k + 1], r[k]] for r in rows], False)
    face(G, CONCRETE, *rows[0])
    face(G, CONCRETE, *rows[-1][::-1])
    for s in (18, 45, 77, 103):    # clear of the mapped carriageways and slip roads
        c = line.p(s, 0)
        n = line.left(s)
        t = V((n.y, -n.x))
        ring = lambda w, d, z: [(*(c.xy + n * u * w + t * v * d), z) for u, v in ((-1, -.55), (-.8, -1), (.8, -1), (1, -.55), (1, .55), (.8, 1), (-.8, 1), (-1, .55), (-1, -.55))]
        # u runs left and v ahead, which turns clockwise from above
        grid(G, CONCRETE, [ring(1.35, .6, -1.5), ring(1.35, .6, c.z - 3), ring(2.2, .7, c.z - 1.75), ring(2.2, .7, c.z - 1.6)], False, flip=True)
    for s, d in ((0, -1), (line.L, 1)):
        sweep(line, G, CONCRETE, sorted((s, s + d)), -half, half, lambda q: -line.z(q) - 1, -.28)
        for o in (-half - .25, half):
            sweep(line, G, CONCRETE, steps(*sorted((s, s + d * 7)), 2), o, o + .25, lambda q: -line.z(q) - 1, .55)
        q = steps(*sorted((s + d, s + d * 60)))
        top(line, NEAR, BALLAST, q, -half, half, 0)
        bank(line, q, -half, half, 0)
    tracks(line, steps(-50, line.L + 50), (-1.6, 1.6), (-3.4, 3.4), steps(14, line.L - 14, 32))
    path = Line([(7.9, 6.6), (28.8, -12.4), (42.3, -25.5), (56, -40.5), (66.9, -52)], [(0, 5.6), (40, 5.9), (85, 5.2)])
    Q = steps(0, path.L, 3)
    sweep(path, F, PALE, Q, -1.7, 1.7, -.22, 0, under=DARKC)
    top(path, F, PAVING, Q, -1.5, 1.5, .02)
    sweep(path, F, CONCRETE, Q, -.7, .7, -.95, -.22)
    for o in (-1.6, 1.6):
        railing(path, F, Q, o, h=1.2, rails=(1, .75, .5, .25), gap=1.6)
    for s in (10, 30, 53, 73):
        c = path.p(s, 0)
        turning(F, CONCRETE, c.x, c.y, [(.38, -1.5), (.38, c.z - 1.3), (.62, c.z - .95)], 14)
    for s, d in ((0, -1), (path.L, 1)):
        sweep(path, F, CONCRETE, sorted((s, s + d * .8)), -1.7, 1.7, lambda q: -path.z(q) - 1, -.22)
    road = Line([(-150, 58), (-64, 20), (-23, 3), (16, -13), (54, -27), (95, -38), (170, -46)], [(0, 0)])
    lanes(road, SCENE, steps(0, road.L), -3.6, 3.6, 2)
    for pts in ([(27, -29), (45, -36), (63, -42), (104, -50), (144, -56)], [(-38, 10), (-19, 8), (18, -5), (42, -13), (66, -22), (108, -31)]):
        slip = Line(pts, [(0, -.01)])
        lanes(slip, SCENE, steps(0, slip.L), -2, 2, 1)
    finish('viadukt-feuerbach', '48.81072, 9.14076; x east, y north, z = 0 at Föhrichstraße, 307.5 m above sea level',
           'Track, footbridge and road lines © OpenStreetMap contributors (ODbL); structure inferred, no reference photo found',
           (('1 From Föhrichstraße', (-52, -18, 3.2), (22, -14, 4.5), 26), ('2 From the air', (-20, -110, 60), (20, -20, 2), 30),
            ('3 Side view', (88, 32, 5), (22, -16, 4), 28), ('4 Underneath', (2, -22, 1.8), (30, -14, 4.6), 20)),
           ground=(.17, .21, .11))


def loewentor():
    "Heilbronner Straße over the railway yard at Löwentorbrücke, with the tracks in the middle of the road"
    G = 'Bridge'
    outline = [(57.6, 159.1), (82.1, 142.3), (23.5, 62.1), (-.1, 84.1)]
    line = Line([(12, 72.8), (21, 86), (30.5, 98.8), (58.6, 134.1), (70.5, 150.5)], [(0, 6.3), (50, 6.9), (100, 6.9)])
    edge = line.edges(outline)
    S = steps(1.5, line.L - 1.5)
    R, L = (lambda s: edge(s)[0]), (lambda s: edge(s)[1])
    sweep(line, G, PALE, S, R, L, -.3, 0, under=DARKC)
    for o, d in ((R, 1), (L, -1)):
        lo, hi = (lambda s: o(s)), (lambda s: o(s) + d * .4)
        sweep(line, G, PALE, S, *((lo, hi) if d > 0 else (hi, lo)), -.6, .2)
        railing(line, G, S, lambda s: o(s) + d * .2, base=.2)
        # solid splash guards protect the overhead line of the railway below
        sweep(line, G, STEEL, steps(18, 80), lambda s: o(s) + d * .2 - .02, lambda s: o(s) + d * .2 + .02, .3, 2.0)
        for s in steps(18, 80, 3.1):
            beam(G, STEEL, line.p(s, o(s) + d * .2, .2), line.p(s, o(s) + d * .2, 2.1), .09)
    for o in (-13.2, -9.4, -5.6, -1.9, 1.9, 5.6, 9.4, 13.2):
        sweep(line, G, GREY, S, o - .2, o + .2, -1.45, -.3)
        sweep(line, G, GREY, S, o - .42, o + .42, -1.52, -1.45)
    for s in steps(5, line.L - 5, 6):
        beam(G, GREY, line.p(s, -13, -.9), line.p(s, 13, -.9), .16, .6)
    for s in (17, 40, 57, 74):    # rows of columns with a cross beam, where the mapped railway tracks leave room
        sweep(line, G, CONCRETE, [s - .55, s + .55], -14.2, 14.2, -2.5, -1.52)
        for o in (-12, -6, 0, 6, 12):
            q = line.p(s, o)
            turning(G, CONCRETE, q.x, q.y, [(.5, -1.5), (.5, q.z - 2.5)], 14)
        sweep(line, G, CONCRETE, [s - .75, s + .75], -13.4, 13.4, lambda t: -line.z(t) - 1.5, lambda t: -line.z(t) + 1)
    top(line, G, PAVING, S, lambda s: L(s) - 2.4, lambda s: L(s) - .4, .14)
    top(line, G, PAVING, S, lambda s: R(s) + .4, lambda s: R(s) + 2.4, .14)
    for a, b in ((lambda s: L(s) - 2.75, lambda s: L(s) - 2.4), (lambda s: R(s) + 2.4, lambda s: R(s) + 2.75), (3.4, 3.75), (-3.75, -3.4)):
        sweep(line, G, PALE, S, a, b, 0, .16)
    lanes(line, G, S, 3.75, lambda s: L(s) - 2.75, 3)
    lanes(line, G, S, lambda s: R(s) + 2.75, -3.75, 3)
    for s in (12, 48, 84):
        lamp(line, G, s, L(s) - .7, -2.4)
        lamp(line, G, s, R(s) + .7, 2.4)
    for s, d in ((1.5, -1), (line.L - 1.5, 1)):
        sweep(line, G, CONCRETE, sorted((s, s + d)), lambda _: R(s), lambda _: L(s), lambda t: -line.z(t) - 1, -.3)
        q = steps(*sorted((s + d, s + d * 60)))
        top(line, NEAR, ASPHALT, q, lambda _: R(s), lambda _: L(s), 0)
        bank(line, q, lambda _: R(s), lambda _: L(s), 0)
    tracks(line, steps(-50, line.L + 50), (-1.7, 1.7), (-3.4, 3.4), steps(12, line.L - 10, 36))
    for pts in ([(-77, 246), (-24, 204), (35, 155), (91, 111), (161, 61)], [(-89, 234), (41, 134), (87, 100), (182, 28)],
                [(-86, 203), (-25, 157), (15, 129), (71, 87), (121, 49)], [(-60, 183), (-9, 130), (38, 89), (80, 45), (108, 9)],
                [(-26, 190), (89, 103), (153, 60), (223, 11)], [(-90, 200), (-10, 127), (12, 106), (53, 67), (103, 7)],
                [(15, 113), (34, 99), (58, 81), (73, 68)]):
        rail = Line(pts, [(0, 0)])
        q = steps(0, rail.L, 8)
        top(rail, SCENE, BALLAST, q, -2, 2, .05)
        for r in (-.75, .75):
            sweep(rail, SCENE, RAIL, q, r - .035, r + .035, .06, .22)
    finish('loewentorbruecke', '48.8042, 9.1836; x east, y north, z = 0 at the railway tracks, 277.6 m above sea level',
           'Outline, lanes and railway © OpenStreetMap contributors (ODbL); girders and columns inferred, no reference photo found',
           (('1 From the railway', (118, 62, 4), (40, 112, 4), 26), ('2 From the air', (150, 20, 75), (40, 112, 2), 30),
            ('3 On the deck', (8, 60, 14), (44, 116, 7), 26), ('4 Underneath', (76, 88, 1.8), (30, 120, 4.6), 20)),
           ground=(.20, .19, .15))


def arch_a8():
    "network arch over the A8 at Schelmenwasen (schlaich bergermann partner, 2021): 24 + 80 + 23 m, 107 m between the footings"
    D, A, H = 'Deck', 'Arches', 'Hangers'
    line = Line([(125.7, 189.3), (137.2, 204.1), (158.8, 236.5), (174.1, 260.5), (186, 281.3), (196.5, 302)], [(0, 6.0), (64, 6.35), (130, 6.0)])
    mid, S = line.L / 2, steps(.8, line.L - .8, 2)
    half = 4.75
    sweep(line, D, PALE, S, -half + .6, half - .6, -.62, 0, under=CONCRETE)
    for a, b in ((-half, -half + .6), (half - .6, half)):   # slimmer edges with a slot of shadow under the walkway
        sweep(line, D, PALE, S, a, b, -.36, .12)
        railing(line, D, S, a + .12 if a < 0 else b - .12, h=1.1, base=.12, gap=2.5, rails=(1, .75, .5, .25))
    AT, RISE = 5.35, 10.6     # the arches stand free beside the deck
    shape = lambda x: RISE * (1 - (x / 40) ** 2)
    for side in (-1, 1):
        o = side * AT
        rows = []
        X = [-41 + 82 * k / 56 for k in range(57)]
        for x in X:
            # tapered box: slim at the crown, deeper towards the deck
            d, w = .62 + .36 * abs(x / 40) ** 1.5, .36 + .1 * abs(x / 40)
            slope = math.atan(-2 * RISE * x / 1600)
            c, n = line.p(mid + x, o, shape(x)), line.left(mid + x)
            t = V((n.y, -n.x, 0))
            up = V((0, 0, 1)) * math.cos(slope) - t * math.sin(slope)
            n3 = V((n.x, n.y, 0))
            rows.append([c + n3 * w * u + up * d / 2 * v for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))])
        grid(A, ARCH, [r[::-1] for r in rows], False, flip=True)
        face(A, ARCH, *rows[0][3::-1])
        face(A, ARCH, *rows[-1][:4])
        for e in (-1, 1):
            # the concrete legs carry the swing of the arch on to the footings
            leg = []
            for x, w, d in ((39.4, .5, 1.05), (45, .52, 1.15), (54.2, .55, 1.35)):
                z = -2 * RISE / 40 * (x - 40) * .84
                c, n = line.p(mid + e * x, o, 0), line.left(mid + e * x)
                n3 = V((n.x, n.y, 0))
                z += line.z(mid + e * 40)
                leg.append([V((c.x, c.y, z)) + n3 * w * u + V((0, 0, d / 2 * v)) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))])
            grid(A, PALE, [r[::-1] for r in leg], False, flip=e > 0)
            face(A, PALE, *(leg[0][3::-1] if e > 0 else leg[0][:4]))
            q, n = line.p(mid + e * 53.6, o), line.left(mid)
            t = V((n.y, -n.x))
            block(A, CONCRETE, [tuple(q.xy + n * a * 1.0 + t * b * 1.9) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], -1.5, .35)
            # node where arch, leg and deck meet
            sweep(line, A, PALE, steps(*sorted((mid + e * 37.6, mid + e * 43)), 2), *sorted((side * (half - .5), side * (AT + .5))), -.95, .1)
        # two crossing families of carbon hangers with dark fork ends
        for k in range(15):
            x = -33.6 + 4.8 * k
            for lean in (-1, 1):
                foot = x + lean * 4.1 * (.55 + .45 * shape(x) / RISE)
                if abs(foot) > 37.5:
                    continue
                a = line.p(mid + x + lean * .35, o, shape(x + lean * .35) - .3)
                b = line.p(mid + foot, side * (half + .1), .1)
                beam(H, CABLE, a, b, .055)
                beam(H, DARK, a, a.lerp(b, min(.55 / (b - a).length, .3)), .2, .09)
                beam(H, DARK, b, b.lerp(a, min(.5 / (b - a).length, .3)), .15, .09)
        for x in [-36 + 4 * k for k in range(19)]:   # brackets that hold the hangers clear of the edge
            sweep(line, D, PALE, [mid + x - .22, mid + x + .22], *sorted((side * (half - .1), side * (half + .3))), -.3, .1)
    for e in (-1, 1):    # cross beams between the legs under the deck
        beam(D, CONCRETE, line.p(mid + e * 40.3, -AT, -.75), line.p(mid + e * 40.3, AT, -.75), 1.5, .7)
        s = .8 if e < 0 else line.L - .8
        sweep(line, D, CONCRETE, sorted((s, s + e)), -half, half, lambda q: -line.z(q) - 1, -.3)
        q = steps(*sorted((s + e * .1, s + e * 90)))
        top(line, NEAR, BALLAST, q, -half, half, 0)
        bank(line, q, -half, half, 0, cone=(s + e * .1, -e))
    tracks(line, steps(-60, line.L + 60), (-1.6, 1.6), (-3.4, 3.4), (4, mid - 27, mid + 4, mid + 34, line.L - 2))
    d = V((line.left(mid).x, line.left(mid).y))
    c = line.spot(mid)
    for o, w, n in ((-10.5, 14.5, 3), (10.5, 14.5, 3), (27, 7, 2), (-27, 7, 2)):   # carriageways and slip roads
        t = V((d.y, -d.x))
        road = Line([tuple(c + t * o - d * 320), tuple(c + t * o + d * 320)], [(0, .04)])
        lanes(road, SCENE, steps(0, 640, 20), -w / 2, w / 2, n)
        for u in (-w / 2 - .8, w / 2 + .8):
            sweep(road, SCENE, STEEL, steps(0, 640, 20), u - .05, u + .05, .45, .78)
    finish('stadtbahnbruecke-a8', '48.70308, 9.16821; x east, y north, z = 0 at the motorway, 399.5 m above sea level',
           'Outline © OpenStreetMap contributors (ODbL); spans from schlaich bergermann partner, shape after their photographs',
           (('1 From the field', (262, 182, 3), (160, 246, 6.5), 30), ('2 From the air', (270, 150, 60), (160, 244, 4), 34),
            ('3 On the deck', (116, 172, 11.5), (165, 246, 9), 28), ('4 Hangers', (181, 232, 9.5), (156, 243, 11.5), 26)),
           ground=(.17, .22, .09), sun=(52, 48))


BRIDGES = {'karls': koenig_karls, 'insel': insel, 'hofen': hofen, 'au': aubruecke, 'feuerbach': feuerbach, 'loewentor': loewentor, 'a8': arch_a8}
TITLES = {'karls': 'König-Karls-Brücke', 'insel': 'Inselstraße bridges', 'hofen': 'Hofener Brücke', 'au': 'Aubrücke',
          'feuerbach': 'Feuerbach viaduct', 'loewentor': 'Löwentorbrücke', 'a8': 'Stadtbahn arch over the A8'}
for name in sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else BRIDGES:
    start(TITLES[name])
    paint()
    BRIDGES[name]()

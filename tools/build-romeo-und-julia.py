"""Build the residential towers Romeo and Julia in Stuttgart-Rot (Hans Scharoun, 1959) from OpenStreetMap outlines; façades and heights follow photographs."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landmark_building import V, Wall, beam, face, finish, flat, letters, mat, pick, settle, start, turning, walls

start('Romeo und Julia Stuttgart-Rot')

COLOURS = {k: mat(n, c, .92) for k, n, c in (
    ('ochre', 'Ochre render', (.60, .37, .13)), ('salmon', 'Salmon render', (.56, .25, .17)), ('white', 'White render', (.74, .72, .67)),
    ('green', 'Green render', (.20, .27, .13)), ('olive', 'Olive render', (.31, .29, .10)), ('plum', 'Aubergine render', (.20, .095, .095)),
    ('rose', 'Rose render', (.40, .20, .19)), ('slate', 'Slate blue render', (.22, .27, .31)), ('grey', 'Grey render', (.42, .42, .40)))}
CREAM = mat('Cream roof edge', (.70, .64, .52), .85)
CONCRETE = mat('Pale concrete', (.60, .58, .53), .92)
WHITE = mat('White frames and balconies', (.74, .74, .72), .7)
RIB = mat('Balcony ribs', (.55, .57, .58), .7)
SHUTTER = mat('Roller shutters', (.62, .60, .55), .8)
GLASS = mat('Flat windows', (.09, .12, .15), .2, .3)
SHADE = mat('Deep shade', (.075, .065, .06), .9)
UNDER = mat('Balcony undersides', (.45, .22, .14), .9)
ROOF = mat('Grey roof', (.24, .25, .25), .95)
BLACK = mat('Black shop front', (.03, .03, .035), .5, .2)
PANELS = [mat('Mosaic blue', (.18, .38, .52), .7), mat('Mosaic red', (.50, .11, .08), .7), mat('Mosaic yellow', (.62, .46, .15), .7)]
DEEP, STOREY = -5, 2.82


def window(w, u, z, half, high=1.4):
    w.box(WHITE, u - half - .07, u + half + .07, z - .07, z + high + .07, 0, .06)
    r = pick(u, z, w.a.x)
    if r > .78:
        w.face(SHUTTER, u - half, u + half, z, z + high, .07)
        return
    n = 3 if half > 1 else 2
    for k in range(n):
        a = u - half + 2 * half * k / n
        w.face(GLASS, a + .04, a + 2 * half / n - .04, z + .03, z + high - .03, .07)
    if r > .5:
        w.face(SHUTTER, u - half, u + half, z + high * .55, z + high, .09)


def balcony(group, a, tip, b, z, bulge=.35, under=UNDER):
    "pointed balcony with a ribbed curved parapet"
    a, tip, b = V(a), V(tip), V(b)
    mid = (a + b) / 2
    pts = [a]
    for p, q in ((a, tip), (tip, b)):
        c = (p + q) / 2
        n = V(((q - p).y, -(q - p).x)).normalized()
        for t in (.33, .67):
            pts.append(p.lerp(q, t) + n * bulge * 4 * t * (1 - t))
        pts.append(q)
    ring = [tuple(p) for p in pts]
    flat(group, ROOF, ring, z + .02)
    for i in range(len(ring) - 1):                       # underside as a fan from the wall
        face(group, under, (*ring[i + 1], z - .2), (*ring[i], z - .2), (*mid, z - .2))
    for p, q in zip(pts, pts[1:]):
        w = Wall(group, p, q)
        w.face(under, 0, w.L, z - .2, z + .02)
        w.face(WHITE, 0, w.L, z + .02, z + 1.08)
        w.shelf(RIB, 0, w.L, z + 1.08, -.09, 0, True)
        face(group, RIB, w.p(w.L, z + .02, -.09), w.p(0, z + .02, -.09), w.p(0, z + 1.08, -.09), w.p(w.L, z + 1.08, -.09))
        n = max(1, round(w.L / .8))
        for k in range(1, n):
            w.face(RIB, w.L * k / n - .03, w.L * k / n + .03, z + .05, z + 1.05, .012)


def corner(ring, i, o):
    "corner of the outline moved outwards by o, mitred"
    p, a, b = V(ring[i]), V(ring[i - 1]), V(ring[(i + 1) % len(ring)])
    n0, n1 = (V(((q - r).y, -(q - r).x)).normalized() for q, r in ((p, a), (b, p)))
    return tuple(p + (n0 + n1) * o / max(1 + n0.dot(n1), .45))


def block(group, points, tips, colours, floors, z0=0.0, galleries=(), blank=(), skip=(), low=None, cut=4.0, first=0):
    """one block of flats: points run counter-clockwise, tips are corners taken up by pointed balconies, galleries are open walkways;
    colours, galleries, blank and skip name the edge that starts at a point"""
    top, n = z0 + STOREY * floors, len(points)
    ring, edges = [], []                                    # body outline with the tips cut off
    for i, p in enumerate(points):
        p, a, b = V(p), V(points[i - 1]), V(points[(i + 1) % n])
        if i in tips:
            f = [min(cut, (q - p).length * .62) / (q - p).length for q in (a, b)]
            q0, q1 = p.lerp(a, f[0]), p.lerp(b, f[1])
            ring += [q0, q1]
            edges += [('tip', i), ('wall', i)]
            for k in range(first, floors):
                balcony(group, q0, p, q1, z0 + STOREY * k + .1, .3 if (p - a).length > 4 else .15)
        else:
            ring.append(p)
            edges.append(('wall', i))
    m = len(ring)
    for j, (kind, i) in enumerate(edges):
        w = Wall(group, ring[j], ring[(j + 1) % m])
        if kind == 'wall' and i in skip:
            if low is not None and low.get(i, top) < top:   # rises above the lower neighbour
                w.face(COLOURS[colours[i]], 0, w.L, low[i] - .3, top)
            continue
        if kind == 'tip':
            w.face(COLOURS['grey'], 0, w.L, DEEP, top)
            for k in range(first, floors):
                z = z0 + STOREY * k + .15
                w.box(WHITE, w.L * .14, w.L * .86, z, z + 2.25, 0, .05)
                for c in (.17, .52):
                    w.face(GLASS, w.L * c, w.L * (c + .31), z + .08, z + 2.15, .06)
            continue
        if i in galleries:
            back = lambda z1, z2, m: w.face(m, -.45, w.L + .45, z1, z2, -1.25)
            w.face(CONCRETE, 0, w.L, DEEP, z0 + .2)
            for k in range(floors):
                z = z0 + STOREY * k
                back(z, z + STOREY, COLOURS['grey'])
                w.shelf(CONCRETE, -.45, w.L + .45, z + STOREY - .2, -1.25, 0)
                w.shelf(ROOF, -.45, w.L + .45, z + .03, -1.25, 0, True)
                w.face(WHITE, 0, w.L, z, z + 1.05)
                w.face(CONCRETE, 0, w.L, z + STOREY - .2, z + STOREY)
                for d in range(max(1, int(w.L / 2.6))):
                    u = w.L * (d + .5) / max(1, int(w.L / 2.6))
                    w.face(list(COLOURS.values())[int(pick(i, k, d) * 7)], u - 1, u - .1, z + .05, z + 2.1, -1.2)
                    w.face(GLASS, u + .15, u + 1, z + 1.0, z + 2.0, -1.2)
            continue
        w.face(COLOURS[colours[i]], 0, w.L, DEEP, top)
        if i in blank or w.L < 1.5:
            continue
        c = max(1, round(w.L / 2.75))
        for k in range(first, floors):
            for d in range(c):
                u = w.L * (d + .5) / c
                window(w, u, z0 + STOREY * k + .95, min(1.02, w.L / c * .36) if (d + i) % 3 else min(.72, w.L / c * .33))
    body = [tuple(p) for p in ring]
    flat(group, ROOF, body, top - .02)
    for j, (kind, i) in enumerate(edges):                    # light roof edge that tips outwards
        if kind == 'wall' and i in skip and not (low and low.get(i, top) < top):
            continue
        a, b = j, (j + 1) % m
        e = lambda i, o, z: (*corner(ring, i, o), z)
        for (o0, h0), (o1, h1) in (((.0, -.25), (.05, -.25)), ((.05, -.25), (.5, .75)), ((.5, .75), (-.12, .75)), ((-.12, .75), (-.12, -.05))):
            face(group, CREAM, e(a, o0, top + h0), e(b, o0, top + h0), e(b, o1, top + h1), e(a, o1, top + h1))
    return top


def attic(group, x, y, turn, long, wide, z, lift=1.7, colour='white'):
    "roof flat under a tilted roof"
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    p = lambda a, b: (x + c * a - s * b, y + s * a + c * b)
    poly = [p(-long / 2, -wide / 2), p(long / 2, -wide / 2), p(long / 2, wide / 2), p(-long / 2, wide / 2)]
    h = lambda a: z + 2.5 + lift * (a / long + .5)
    for i, w in enumerate(walls(group, poly)):
        ends = {0: (-1, 1), 1: (1, 1), 2: (1, -1), 3: (-1, -1)}[i]
        face(group, COLOURS[colour], w.p(0, z - .1), w.p(w.L, z - .1), w.p(w.L, h(ends[1] * long / 2)), w.p(0, h(ends[0] * long / 2)))
        n = max(1, int(w.L / 1.7))
        for k in range(n):
            w.face(GLASS, w.L * (k + .12) / n, w.L * (k + .88) / n, z + .9, z + 2.2, .03)
    e, f = long / 2 + .9, wide / 2 + .7
    q = [(*p(a, b), h(a)) for a, b in ((-e, -f), (e, -f), (e, f), (-e, f))]
    face(group, ROOF, *[(a, b, zz + .22) for a, b, zz in q])
    face(group, SHADE, *q[::-1])
    for a, b in zip(q, q[1:] + q[:1]):
        face(group, CREAM, a, b, (b[0], b[1], b[2] + .22), (a[0], a[1], a[2] + .22))


# ---- Julia: a ring of three blocks around a courtyard, OSM ways 184318933 and 389028418–389028426, © OpenStreetMap contributors (ODbL) --------
# metres around 48.83058, 9.18399
J = [(-10.2, 18.4), (-15.5, 23.3), (-18.3, 21.5), (-20.2, 21.0), (-24.4, 21.3), (-22.2, 14.9), (-22.5, 13.2), (-29.4, 8.5), (-24.4, 4.1), (-24.1, 1.8),
     (-27.9, -5.9), (-20.3, -8.0), (-19.2, -9.6), (-19.8, -17.8), (-13.6, -15.2), (-12.2, -15.8), (-7.6, -23.6), (-1.8, -18.8), (1.3, -18.8), (1.5, -16.5),
     (4.8, -15.2), (7.4, -14.1), (14.9, -17.9), (16.6, -9.8), (24.2, -9.9), (22.0, -2.9), (23.0, -.5), (29.6, 1.7), (24.5, 6.2), (24.2, 9.1),
     (28.6, 13.4), (25.6, 15.0), (26.0, 16.9), (20.5, 18.8), (17.8, 17.5), (13.0, 16.6), (13.0, 9.0), (16.0, 8.3), (15.6, 4.2), (13.2, -1.5),
     (9.0, -5.1), (2.7, -6.9), (-2.2, -8.1), (-2.1, -9.8), (-6.5, -9.8), (-8.5, -7.4), (-11.0, -6.5), (-14.0, -2.3), (-13.7, -.2), (-14.4, 1.9),
     (-15.5, 5.9), (-13.8, 12.1)]
TIPS = {4, 7, 10, 13, 16, 22, 24, 27, 30}
PAINT = {0: 'rose', 1: 'ochre', 2: 'ochre', 3: 'plum', 4: 'green', 5: 'salmon', 6: 'slate', 7: 'olive', 8: 'salmon', 9: 'rose', 10: 'olive', 11: 'plum',
         12: 'salmon', 13: 'ochre', 14: 'green', 15: 'ochre', 16: 'slate', 17: 'grey', 18: 'white', 19: 'salmon', 20: 'salmon', 21: 'salmon', 22: 'plum',
         23: 'green', 24: 'olive', 25: 'rose', 26: 'salmon', 27: 'ochre', 28: 'plum', 29: 'green', 30: 'olive', 31: 'olive', 32: 'olive', 33: 'green',
         34: 'rose', 35: 'rose', 43: 'white', 50: 'slate', 8.5: 'white'}


def part(name, ids, floors, z0, low):
    ids = list(ids)
    pos = {v: k for k, v in enumerate(ids)}
    gal = {pos[v] for v in ids if 36 <= v <= 51 and v not in (41,)}
    last = len(ids) - 1                                     # the closing edge meets the next block
    skip = {last} | ({pos[41]} if 41 in pos else set())
    paint = {pos[v]: PAINT.get(v, 'grey') for v in ids}
    joins = {}
    if name.endswith('middle'):                             # its joints lie at both ends of the outer chain
        k = pos[17]
        skip.add(k)
        gal.discard(k)
        paint[k] = 'white'
        joins = {last: low}
    if name.endswith('high'):
        joins = {last: low}
        paint[last] = 'plum'
    gal.discard(last)
    if name.endswith('middle'):
        paint[last] = 'white'
    return block(name, [J[v] for v in ids], {pos[v] for v in TIPS if v in pos and v != ids[0]}, paint, floors, z0, gal,
                 {pos[v] for v in (0, 33, 34, 35) if v in pos}, skip, joins)


Z_LOW = 1.0                                               # the north-west arm stands a little higher on the slope
TA = Z_LOW + STOREY * 5
TB = STOREY * 9
part('Julia low', [50, 51, 0, 1, 2, 3, 4, 5, 6, 7, 8], 5, Z_LOW, None)
part('Julia middle', [8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 43, 44, 45, 46, 47, 48, 49, 50], 9, 0, TA)
TC = part('Julia high', list(range(17, 44)), 12, 0, TB)

L = 'Julia stairs'
glazed = Wall(L, J[17], J[18])                              # stair windows beside the lift tower
glazed.face(CONCRETE, 0, glazed.L, 0, TC + 1.4, .05)
for k in range(12):
    z = STOREY * k + .5
    glazed.face(GLASS, .3, glazed.L - .25, z, z + 1.9, .07)
    for u in (1.05, 1.8, 2.45):
        glazed.box(CONCRETE, u - .05, u + .05, z, z + 1.9, .07, .13)
    glazed.box(CONCRETE, .3, glazed.L - .25, z + .9, z + .98, .07, .13)
flat(L, ROOF, [J[17], J[18], (1.3, -15), (-1.8, -15)], TC + 1.4)
Wall(L, J[18], (1.3, -15)).face(CONCRETE, 0, 3.8, TC, TC + 1.4)
Wall(L, (1.3, -15), (-1.8, -15)).face(CONCRETE, 0, 3.1, TC, TC + 1.4)
lift = [(-4.1, -20.9), (-1.8, -20.9), (-1.8, -11.6), (-4.1, -11.6)]
TOP = 41.0
ws = walls(L, lift)
for k, w in enumerate(ws):                                 # lift tower with portholes and a sloping top
    z = (lambda y: TOP - 3.2 * (y + 20.9) / 9.3)
    a, b = lift[k], lift[(k + 1) % 4]
    face(L, CONCRETE, w.p(0, DEEP), w.p(w.L, DEEP), w.p(w.L, z(b[1])), w.p(0, z(a[1])))
face(L, ROOF, (-4.1, -20.9, TOP), (-1.8, -20.9, TOP), (-1.8, -11.6, TOP - 3.2), (-4.1, -11.6, TOP - 3.2))
for z, side, u in [(3 + 1.41 * k, 0, 1.75) for k in range(25)] + [(36.6 + .8 * (k // 2), 3, 5.2 + .8 * (k % 2)) for k in range(4)]:
    w = ws[side]
    face(L, SHADE, *[w.p(u + .2 * math.cos(math.pi * j / 4), z + .2 * math.sin(math.pi * j / 4), .02) for j in range(8)])
ws[0].face(SHADE, .35, 1.95, TOP - 1.1, TOP - .6, .02)
door = Wall(L, (-1.8, -21.3), (5.2, -20.6))
face(L, CREAM, *[(x, y, 3.3) for x, y in ((-2.4, -22.6), (5.4, -21.8), (5.2, -15.3), (-2.4, -18.8))])
face(L, SHADE, *[(x, y, 3.05) for x, y in ((-2.4, -18.8), (5.2, -15.3), (5.4, -21.8), (-2.4, -22.6))])
for a, b in (((-2.4, -22.6), (5.4, -21.8)), ((5.4, -21.8), (5.2, -15.3)), ((-2.4, -18.8), (-2.4, -22.6))):
    w = Wall(L, a, b)
    w.face(CREAM, 0, w.L, 3.05, 3.3)
sign = Wall(L, (-2.4, -22.6), (5.4, -21.8))
letters(L, WHITE, 'Julia', 1.7, lambda x, y: sign.p(5.7 + x, 4.0 + y, .02))
turning(L, CREAM, 4.6, -21.0, [(.14, DEEP), (.14, 3.05)], 8)
court = Wall(L, J[41], J[42])                              # court stairs with a strip of coloured triangles
court.face(CONCRETE, 0, court.L, DEEP, TC + .7, .04)
for k in range(12):
    z = STOREY * k + .15
    for u0, u1 in ((.2, 1.5), (court.L - 1.5, court.L - .2)):
        court.face(GLASS, u0, u1, z + .3, z + 2.4, .06)
        court.box(WHITE, u0, u1, z + 1.3, z + 1.38, .06, .1)
    a, b, c = court.L / 2 - .85, court.L / 2 + .85, court.L / 2
    for j, t in enumerate((((a, 0), (b, 0), (c, 1.41)), ((a, 0), (c, 1.41), (a, 2.82)), ((b, 0), (b, 2.82), (c, 1.41)), ((a, 2.82), (c, 1.41), (b, 2.82)))):
        face(L, PANELS[(j + k) % 3], *[court.p(u, z - .15 + h, .07) for u, h in t])
for x, y, turn, a, b, z, lift_, colour in ((-19.5, 14.5, 65, 7, 5, TA, 1.6, 'slate'), (-19.5, -3, 200, 7.5, 5.5, TB, 2.2, 'slate'), (-12.5, -11.5, 235, 7, 5.5, TB, 1.9, 'plum'),
                                      (8.5, -10.5, 290, 5.5, 7, TC, 2.0, 'salmon'), (18.2, -4, 330, 8, 5.5, TC, 1.9, 'white'), (20.2, 9, 20, 7.5, 5.5, TC, 2.2, 'plum')):
    attic('Julia attics', x, y, turn, a, b, z, lift_, colour)

# ---- Romeo: OSM ways 22892126, 389028425, 389028443 and 389028446 --------------------------------------------------------------------------------
R = [(75.4, 29.2), (77.3, 24.9), (77.3, 20.9), (78.7, 20.6), (78.8, 19.4), (80.5, 19.1), (81.0, 14.0), (82.8, 13.7), (84.3, 12.7), (90.9, 5.9),
     (104.6, 10.9), (99.4, 23.6), (96.1, 27.8), (97.3, 31.0), (88.5, 37.7), (84.8, 34.2), (82.9, 31.6), (80.9, 31.7)]
Z_ROMEO = 1.9
COL = {0: 'ochre', 1: 'salmon', 2: 'salmon', 3: 'ochre', 4: 'salmon', 5: 'salmon', 6: 'ochre', 7: 'salmon', 8: 'white', 9: 'ochre', 10: 'ochre', 11: 'salmon',
       12: 'salmon', 13: 'white', 14: 'ochre', 15: 'salmon', 16: 'ochre', 17: 'ochre'}
FLOORS = 19
TR = block('Romeo tower', R, {10}, COL, FLOORS, Z_ROMEO, first=1, cut=4.2)
for k in range(1, FLOORS):                                  # pointed balconies in the folds of the west, east and north sides
    z = Z_ROMEO + STOREY * k + .1
    s = .35 * (k % 2)
    for a, tip, b in (((76.2, 27.4), (74.4 + s, 23.6), (77.3, 21.9)), ((78.75, 20.1), (76.8 - s, 16.9), (80.8, 16.4)), ((81.1, 13.98), (80.3 - s, 11.2), (83.6, 13.2)),
                      ((98.2, 25.1), (100.4 + s, 28.4), (96.7, 29.4)), ((86.0, 35.35), (83.4 - s, 36.6), (83.4, 32.3))):
        balcony('Romeo tower', a, tip, b, z, .3)
B = 'Romeo shops'
shops = [p for i, p in enumerate(R)]
for w in walls(B, shops):
    if w.L > 1.6:
        n = max(1, round(w.L / 2.8))
        w.face(BLACK, 0, w.L, Z_ROMEO - .3, Z_ROMEO + 2.9, .06)
        for k in range(n):
            w.face(GLASS, w.L * (k + .06) / n, w.L * (k + .94) / n, Z_ROMEO + .45, Z_ROMEO + 2.35, .09)
        w.box(BLACK, -.1, w.L + .1, Z_ROMEO + 2.55, Z_ROMEO + 2.85, 0, .9)
        w.face(CONCRETE, 0, w.L, DEEP, Z_ROMEO + .02, .07)
s = Wall(B, R[10], R[11])
letters(B, BLACK, 'APOTHEKE', .8, lambda x, y: s.p(6.2 + x, Z_ROMEO + 3.26 + y, .1), 1.25)
letters(B, PANELS[1], 'Romeo', .8, lambda x, y: s.p(11.4 + x, Z_ROMEO + 3.26 + y, .1))
for name, poly, z1, colour in (('Romeo annex', [(51.3, 38.6), (52.8, 33.5), (54.9, 27.0), (66.5, 28.3), (75.4, 29.2), (80.9, 31.7), (82.9, 31.6), (84.8, 34.2), (81.4, 35.9), (73.8, 39.5), (68.0, 42.8), (70.2, 47.4), (66.8, 48.8), (60.4, 41.9)], 6.2, 'ochre'),
                       ('Romeo annex', [(88.5, 37.7), (97.3, 31.0), (98.4, 34.2), (100.9, 41.0), (96.5, 45.4)], 3.9, 'ochre')):
    z0 = 1.6
    for w in walls(name, poly):
        w.face(COLOURS[colour], 0, w.L, DEEP, z0 + z1)
        if w.L > 3:
            for z in ((.7, 3.5) if z1 > 5 else (.7,)):
                w.box(WHITE, .4, w.L - .4, z0 + z, z0 + z + 1.7, 0, .06)
                n = max(1, round(w.L / 1.8))
                for k in range(n):
                    a = .4 + (w.L - .8) * k / n
                    w.face(GLASS, a + .06, a + (w.L - .8) / n - .06, z0 + z + .06, z0 + z + 1.64, .07)
        w.box(CREAM, -.05, w.L + .05, z0 + z1 - .1, z0 + z1 + .45, -.15, .3)
    flat(name, ROOF, poly, z0 + z1)
for poly in ([(46.9, 41.4), (51.3, 38.6), (60.4, 41.9), (66.8, 48.8), (47.4, 44.7)], [(46.2, 31.9), (52.4, 26.5), (54.9, 27.0), (52.8, 33.5)]):
    for w in walls('Romeo garages', poly):
        w.face(CONCRETE, 0, w.L, DEEP, 3.6)
        w.box(CREAM, -.05, w.L + .05, 3.4, 3.7, -.1, .12)
    flat('Romeo garages', ROOF, poly, 3.6)
for x, y, turn, a, b, lift_, colour in ((97.5, 14.5, -68, 8, 6, 2.4, 'ochre'), (84.5, 19.5, 160, 7, 6, 1.8, 'salmon'), (91.5, 31, 40, 7.5, 6, 2.0, 'white')):
    attic('Romeo attics', x, y, turn, a, b, TR, lift_, colour)
for w in walls('Romeo attics', [(87, 20), (93, 20), (93, 25.5), (87, 25.5)]):
    w.face(CONCRETE, 0, w.L, TR - .1, TR + 3.4)
flat('Romeo attics', ROOF, [(87, 20), (93, 20), (93, 25.5), (87, 25.5)], TR + 3.4)

XS = list(range(-120, 121, 40))
Z0 = 278.9
ROWS = [[z - Z0 for z in r] for r in (
    (274.0, 276.3, 278.9, 283.1, 286.5, 288.3, 287.4), (270.9, 273.9, 277.0, 280.6, 283.5, 285.2, 285.0), (271.3, 274.6, 277.3, 279.4, 281.3, 282.9, 283.4),
    (273.2, 276.5, 278.6, 279.1, 279.7, 281.1, 282.0), (274.7, 277.9, 279.8, 279.6, 279.6, 280.5, 281.1), (276.0, 278.8, 281.0, 280.9, 280.6, 280.9, 280.5),
    (276.7, 279.0, 280.8, 280.9, 280.7, 280.5, 279.8))]
settle(XS, XS, ROWS)
finish('romeo-und-julia', '48.83058, 9.18399; x east, y north, z = 0 at 278.9 m above sea level',
       'Outlines © OpenStreetMap contributors (ODbL); façades and heights after photographs',
       (('1 From the U7', (-52, -92, 4), (28, 0, 22), 25), ('2 Julia', (-14, -72, 3), (1, -8, 19), 26),
        ('3 Romeo', (142, -26, 4), (92, 20, 27), 26), ('4 Courtyard', (-8, 88, 9), (2, 0, 16), 30),
        ('5 From above', (20, -120, 95), (38, 8, 14), 32), ('6 Balconies', (-26, -48, 3), (-10, -14, 15), 32)),
       ground=(.20, .24, .15), sun=(50, -30), relief=(XS, XS, ROWS))

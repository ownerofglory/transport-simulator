"""Build the Milaneo quarter from OpenStreetMap outlines; façade design and heights follow photographs."""
import bpy, math
from pathlib import Path
from mathutils import Vector as V
from mathutils.geometry import tessellate_polygon

ROOT = Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'Milaneo'
batches = {}

# Outlines © OpenStreetMap contributors (ODbL), metres east/north of 48.791273, 9.183391.
PODIUM = [
    {'ext': [(4.3, -75.8), (70.2, -78.3), (104.7, -80.3), (116.1, -61.9), (137.0, -24.7), (73.9, 38.1), (51.1, 1.9), (46.8, -4.1)], 'holes': []},
    {'ext': [(-39.9, -41.5), (4.5, -44.1), (14.5, -26.0), (28.4, -2.9), (46.3, 25.2), (60.1, 48.5), (53.0, 51.7), (45.2, 54.5), (-34.9, 73.6), (-36.8, 29.8), (-35.3, 23.1), (-35.5, 13.2), (-36.2, 4.3), (-38.4, 4.3)], 'holes': []},
    {'ext': [(-128.6, 79.4), (-130.8, 31.5), (-134.0, -22.2), (-137.3, -65.9), (-135.9, -66.1), (-136.0, -67.3), (-59.2, -72.3), (-58.7, -61.4), (-56.5, -54.3), (-56.0, -44.5), (-58.1, -44.3), (-56.6, -11.1), (-57.6, -11.1), (-57.2, -3.4), (-56.0, -3.3), (-55.6, 4.6), (-54.4, 4.5), (-54.0, 13.1), (-55.1, 13.2), (-55.3, 14.7), (-54.0, 34.5)], 'holes': []},
]
UPPER = [
    {'ext': [(89.0, -7.4), (128.3, -39.5), (137.0, -24.7), (95.7, 16.1)], 'holes': []},
    {'ext': [(104.7, -80.3), (113.0, -66.8), (104.7, -63.0), (108.2, -57.1), (116.1, -61.9), (124.0, -47.4), (97.9, -36.7), (95.0, -48.8), (106.5, -56.1), (102.7, -62.1), (92.8, -57.3), (73.2, -56.0), (72.5, -67.7), (66.9, -67.4), (67.7, -56.1), (55.1, -55.4), (46.2, -77.3)], 'holes': []},
    {'ext': [(33.6, -26.2), (4.3, -75.8), (28.4, -76.8), (46.8, -35.7), (44.5, -34.0), (51.3, -22.6), (56.1, -24.5), (87.5, 24.7), (73.9, 38.1), (46.9, -3.8), (38.7, -17.6), (48.7, -21.5), (42.2, -32.3)], 'holes': []},
    {'ext': [(-4.2, 66.3), (-1.3, 43.8), (51.4, 34.1), (60.1, 48.5), (53.0, 51.7), (45.2, 54.5)], 'holes': []},
    {'ext': [(2.6, -11.1), (10.7, -33.0), (28.4, -2.9), (21.4, 1.4), (24.7, 6.9), (32.0, 2.6), (46.3, 25.2), (21.4, 27.7), (14.0, 13.3), (22.7, 8.1), (19.3, 2.7), (9.9, 8.4)], 'holes': []},
    {'ext': [(-1.7, -16.8), (-19.6, -17.7), (-27.6, -27.5), (-27.4, -18.9), (-16.8, -12.3), (-17.0, 21.9), (-25.3, 22.4), (-25.0, 30.1), (-13.5, 30.6), (-10.2, 67.6), (-34.9, 73.6), (-36.8, 29.8), (-30.2, 30.0), (-30.6, 22.8), (-35.3, 23.1), (-36.2, 4.3), (-38.4, 4.3), (-39.5, -26.7), (-29.3, -20.1), (-30.1, -30.0), (-39.9, -41.5), (4.5, -44.1)], 'holes': []},
    {'ext': [(-59.2, -72.3), (-58.7, -61.4), (-68.3, -55.5), (-68.3, -48.9), (-56.5, -54.3), (-56.0, -44.5), (-58.1, -44.3), (-57.4, -31.8), (-67.5, -31.4), (-67.2, -28.0), (-57.4, -28.6), (-56.6, -11.1), (-57.6, -11.1), (-57.2, -3.4), (-56.0, -3.3), (-55.6, 4.6), (-54.4, 4.5), (-54.0, 13.1), (-55.1, 13.2), (-55.2, 14.7), (-54.7, 21.9), (-79.1, 21.0), (-78.3, -2.2), (-70.7, -3.0), (-71.0, -8.7), (-84.7, -11.4), (-85.7, -27.0), (-71.5, -27.8), (-71.7, -31.2), (-79.5, -31.0), (-80.1, -44.1), (-72.1, -47.2), (-72.3, -53.7), (-79.7, -49.2), (-91.8, -48.9), (-92.3, -59.3), (-98.4, -58.9), (-97.5, -43.2), (-112.3, -42.4), (-117.5, -68.6)], 'holes': []},
    {'ext': [(-118.4, 27.0), (-119.6, 27.5), (-119.4, 32.8), (-118.6, 32.6), (-117.3, 56.3), (-70.8, 27.8), (-61.3, 27.5), (-54.0, 34.5), (-128.6, 79.4), (-130.6, 36.2), (-124.4, 34.3), (-124.7, 29.3), (-130.8, 31.5), (-134.0, -22.2), (-137.3, -65.9), (-135.9, -66.1), (-136.0, -67.3), (-125.4, -68.1)], 'holes': []},
]
SETBACK = [
    {'ext': [(91.6, -6.6), (127.7, -36.1), (134.1, -25.1), (96.8, 11.8)], 'holes': []},
    {'ext': [(92.2, -59.6), (75.3, -58.4), (74.7, -70.1), (64.5, -69.6), (65.2, -58.3), (56.6, -57.8), (49.5, -75.2), (103.5, -78.0), (109.7, -67.8)], 'holes': []},
    {'ext': [(115.2, -58.6), (120.7, -48.6), (99.5, -39.8), (97.6, -47.8)], 'holes': []},
    {'ext': [(34.3, -29.6), (8.2, -73.7), (27.0, -74.5), (44.0, -36.5)], 'holes': []},
    {'ext': [(55.2, -21.6), (84.5, 24.3), (74.3, 34.5), (48.9, -5.1), (42.0, -16.4)], 'holes': []},
    {'ext': [(-1.5, 63.3), (0.8, 45.7), (50.2, 36.6), (56.8, 47.5), (44.5, 52.3)], 'holes': []},
    {'ext': [(5.0, -11.1), (11.2, -27.7), (25.3, -3.6), (11.1, 5.0)], 'holes': []},
    {'ext': [(31.2, 5.7), (42.4, 23.3), (22.7, 25.3), (17.0, 14.2)], 'holes': []},
    {'ext': [(-30.0, -33.4), (-35.2, -39.5), (1.6, -41.6), (-3.5, -19.2), (-18.5, -20.0), (-30.0, -34.1)], 'holes': []},
    {'ext': [(-19.1, -11.0), (-19.3, 19.7), (-27.7, 20.2), (-27.2, 32.4), (-15.6, 32.8), (-12.7, 65.9), (-32.8, 70.7), (-34.4, 32.2), (-27.7, 32.4), (-28.5, 20.4), (-33.1, 20.7), (-34.0, 1.9), (-36.2, 2.0), (-37.1, -22.4)], 'holes': []},
    {'ext': [(-70.1, -57.1), (-70.1, -57.7), (-80.4, -51.5), (-89.6, -51.3), (-90.1, -61.7), (-100.9, -61.0), (-100.0, -45.4), (-110.5, -44.8), (-114.7, -66.5), (-61.4, -69.8), (-61.1, -62.6)], 'holes': []},
    {'ext': [(-58.6, -50.8), (-58.4, -46.6), (-60.5, -46.5), (-59.8, -34.0), (-77.3, -33.4), (-77.7, -42.5)], 'holes': []},
    {'ext': [(-59.6, -26.1), (-59.0, -13.3), (-60.0, -13.2), (-59.4, -1.2), (-58.2, -1.2), (-57.7, 7.0), (-56.6, 6.9), (-56.4, 11.0), (-57.3, 11.1), (-57.2, 19.5), (-76.7, 18.8), (-76.1, -0.1), (-68.3, -1.0), (-68.8, -10.6), (-82.5, -13.3), (-83.2, -24.8)], 'holes': []},
    {'ext': [(-133.5, -65.2), (-127.5, -65.6), (-120.8, 25.4), (-122.0, 25.9), (-121.6, 35.8), (-120.8, 35.6), (-119.4, 60.2), (-70.1, 30.1), (-62.2, 29.8), (-57.8, 34.0), (-126.5, 75.4), (-128.2, 37.8), (-122.0, 36.0), (-122.5, 26.1), (-128.6, 28.3), (-131.7, -22.3), (-134.8, -63.9), (-133.4, -64.1)], 'holes': []},
]
BRIDGES = [[(32.9, 3.8), (46.9, -3.8), (50.8, 1.8), (36.5, 9.6)], [(11.4, -31.9), (25.5, -40.3), (28.8, -34.6), (14.5, -26.3)], [(-55.0, 14.9), (-35.7, 13.5), (-35.4, 20.1), (-54.7, 21.4)], [(-57.3, -26.4), (-39.3, -27.8), (-39.3, -21.3), (-56.9, -20.2)]]
SLOTS = [(49.9, -22.1), (107.3, -56.7), (72.4, -70.8), (23.6, 7.5), (-27.6, 30.0), (-28.4, -19.7), (-121.9, 33.5), (-69.6, -31.3), (-92.7, -64.7), (-70.1, -48.2), (-64.0, -3.3)]
CENTRES = [(-106.0, -51.1, 509), (-69.0, -41.7, 399), (-87.2, 46.2, 1446), (-27.7, -0.5, 902), (12.9, -12.9, 553), (27.2, 50.1, 1183), (29.5, -51.1, 1003), (90.7, -73.0, 774), (69.1, 13.2, 1158), (113.9, -16.1, 1056), (111.0, -52.5, 379), (59.9, -61.8, 424), (29.8, 19.3, 471), (-23.9, 49.1, 979), (-16.2, -35.8, 819), (-126.3, 2.4, 1208), (-70.9, -15.8, 607), (-76.4, -60.3, 640), (-66.4, 8.9, 581)]
PORTALS = [((-18, -42.8), 9), ((-121, -68.4), 7), ((58, -77.8), 7)]
SIGNS = [((-59, -67), 12.6, 0.9), ((-131, -67.7), 20.6, .7)]
WEST = -122

GROUND, SHOP, FLOOR = 4.9, 10.2, 3.05
BASE = -6  # stone footing for the sloping site
BLOCKS = ('East', 'Centre', 'West')  # same order as PODIUM; the app places each at its own height
EAVES = SHOP + 4 * FLOOR + .35
TOP = EAVES + 3.3


def mat(name, color, rough=.8, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1)
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    return m


STONE = mat('Cream limestone', (.70, .67, .60), .85)
STONE2 = mat('Limestone reveals', (.58, .55, .49), .85)
BROWN = mat('Rust brown ceramic', (.115, .048, .030), .8)
GREY = mat('Slate grey panels', (.11, .14, .165), .5, .3)
GLASS = mat('Dark apartment glazing', (.045, .065, .085), .12, .3)
GLASS2 = mat('Blinds behind glass', (.24, .26, .27), .4)
SHOPG = mat('Green shop glazing', (.060, .105, .105), .1, .2)
JOINT = mat('Glazed stair joints', (.13, .23, .24), .1, .2)
RAIL = mat('Black railings', (.018, .019, .021), .5, .3)
GREEN = mat('Planted roofs', (.15, .17, .06), 1)
GRAVEL = mat('Gravel roofs', (.33, .32, .30), 1)
PLANT = mat('Rooftop plant cladding', (.27, .32, .35), .5, .3)
GOLD = mat('Golden sign rings', (.62, .40, .05), .4, .4)
SIGN = mat('Dark sign letters', (.04, .035, .03), .6)


def quad(group, material, *pts):
    vs, fs = batches.setdefault((group, material), ([], []))
    base = len(vs)
    vs.extend(tuple(p) for p in pts)
    fs.append(tuple(range(base, base + len(pts))))


def flat(group, material, poly, z):
    rings = [poly['ext'], *poly['holes']]
    pts = [p for r in rings for p in r]
    for t in tessellate_polygon([[V((*p, 0)) for p in r] for r in rings]):
        a, b, c = (V(pts[i]) for i in t)
        t = t if (b - a).cross(c - a) > 0 else t[::-1]
        quad(group, material, *[(*pts[i], z) for i in t])


def inside(p, poly):
    def ring(r):
        hit = False
        for (x1, y1), (x2, y2) in zip(r, r[1:] + r[:1]):
            if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1:
                hit = not hit
        return hit
    return ring(poly['ext']) and not any(ring(h) for h in poly['holes'])


def group_of(poly, part):
    near = lambda k: min(math.dist(p, q) for p in poly['ext'] for q in PODIUM[k]['ext'])
    return BLOCKS[min(range(len(PODIUM)), key=near)] + ' ' + part


def edges(poly):
    for r in [poly['ext'], *poly['holes']]:
        for a, b in zip(r, r[1:] + r[:1]):
            if math.dist(a, b) > .05:
                yield V(a), V(b)


class Wall:
    "local façade frame: u along the wall, z up, o outwards"

    def __init__(self, group, a, b):
        self.g, self.a, self.L = group, a, (b - a).length
        self.d = (b - a) / self.L
        self.n = V((self.d.y, -self.d.x))

    def p(self, u, z, o=0):
        q = self.a + self.d * u + self.n * o
        return (q.x, q.y, z)

    def face(self, m, u0, u1, z0, z1, o=0):
        quad(self.g, m, self.p(u0, z0, o), self.p(u1, z0, o), self.p(u1, z1, o), self.p(u0, z1, o))

    def shelf(self, m, u0, u1, z, o0, o1):
        quad(self.g, m, self.p(u0, z, o0), self.p(u1, z, o0), self.p(u1, z, o1), self.p(u0, z, o1))

    def cheek(self, m, u, z0, z1, o0, o1):
        quad(self.g, m, self.p(u, z0, o0), self.p(u, z0, o1), self.p(u, z1, o1), self.p(u, z1, o0))

    def frame(self, m, u0, u1, z0, z1, w, h, o):
        self.face(m, u0, u1, z0, z0 + h, o)
        self.face(m, u0, u1, z1 - h, z1, o)
        self.face(m, u0, u0 + w, z0 + h, z1 - h, o)
        self.face(m, u1 - w, u1, z0 + h, z1 - h, o)

    def reveal(self, m, u0, u1, z0, z1, o0, o1):
        self.cheek(m, u0, z0, z1, o0, o1)
        self.cheek(m, u1, z0, z1, o0, o1)
        self.shelf(m, u0, u1, z0, o0, o1)
        self.shelf(m, u0, u1, z1, o0, o1)

    def box(self, m, u0, u1, z0, z1, o0, o1):
        self.face(m, u0, u1, z0, z1, o1)
        self.reveal(m, u0, u1, z0, z1, o0, o1)


def pick(*keys):
    "stable pseudo-random number, so every build looks the same"
    v = math.sin(sum(k * f for k, f in zip(keys, (12.9898, 78.233, 37.719, 4.581)))) * 43758.5453
    return v - math.floor(v)


def cell(w, u0, u1, z0, z1, seed, projecting):
    "two apartment floors in one stone frame: loggias or flush windows beside brown panels"
    o = .95 if projecting else 0
    t, h = .38, .36
    kind = pick(seed, z0)
    deep = kind < .45
    back = o - (1.5 if deep else .32)
    if projecting:
        w.cheek(STONE, u0, z0, z1, 0, o)
        w.cheek(STONE, u1, z0, z1, 0, o)
        w.shelf(STONE2, u0, u1, z0, 0, o)
        w.shelf(STONE, u0, u1, z1, 0, o)
    w.frame(STONE, u0, u1, z0, z1, t, h, o)
    a, b, lo, hi = u0 + t, u1 - t, z0 + h, z1 - h
    w.reveal(STONE2, a, b, lo, hi, back, o)
    mid = (lo + hi) / 2
    for k, (p, q) in enumerate(((lo, mid - .16), (mid + .16, hi))):
        n = max(2, round((b - a) / 1.25))
        for i in range(n):
            s, e = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            r = pick(seed, z0, i, k if deep else 0)
            m = BROWN if r < (.18 if deep else .34) else GREY if r < .42 else GLASS2 if r < .52 else GLASS
            w.face(m, s, e, p, q, back)
            if i:
                w.face(RAIL, s - .035, s + .035, p, q, back + .03)
        if deep:
            w.face(RAIL, a, b, p + .05, p + .95, o - .12)
            w.face(STONE2, a, b, p + .98, p + 1.04, o - .08)
    if deep:
        w.box(STONE2, a, b, mid - .16, mid + .16, back, o - .05)
    else:
        w.face(GREY, a, b, mid - .16, mid + .16, back + .04)


def apartments(w, u0, u1, seed):
    n = max(1, round((u1 - u0) / 5.2))
    for i in range(n):
        s, e = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        out = n > 2 and 0 < i < n - 1
        first = pick(seed, i, 1)
        for row in range(2):
            z = SHOP + 2 * FLOOR * row
            cell(w, s, e, z, z + 2 * FLOOR, seed + i * 1.7 + row * 9.1, out and (first < .33) == (row == 0) and first < .85)
    w.face(STONE, u0, u1, EAVES - .35, EAVES, 0)


def closed(w, u0, u1, seed):
    "closed stone wall with slender windows, as towards Heilbronner Straße"
    n = max(1, round((u1 - u0) / 2.35))
    step = (u1 - u0) / n
    z = SHOP
    for row in range(4):
        w.face(STONE, u0, u1, z, z + .75)
        for i in range(n):
            s = u0 + step * i
            a = s + step * (.18 if (i + row) % 3 else .40)
            b = a + .95
            w.face(STONE, s, a, z + .75, z + 2.75)
            w.face(STONE, b, s + step, z + .75, z + 2.75)
            w.face(GLASS if pick(seed, i, row) < .75 else GLASS2, a, b, z + .75, z + 2.75, -.22)
            w.cheek(STONE2, a, z + .75, z + 2.75, -.22, 0)
            w.cheek(STONE2, b, z + .75, z + 2.75, -.22, 0)
        w.face(STONE, u0, u1, z + 2.75, z + FLOOR)
        z += FLOOR
    w.face(STONE, u0, u1, z, EAVES)


def court(w, u0, u1, seed):
    "plainer sides facing the raised courtyards"
    w.face(STONE, u0, u1, SHOP, EAVES)
    n = round((u1 - u0) / 3.2)
    for i in range(n):
        s = u0 + (u1 - u0) * (i + .5) / n
        for row in range(4):
            z = SHOP + FLOOR * row
            w.face(GLASS, s - .95, s + .35, z + .15, z + 2.55, .03)
            w.face(BROWN if pick(seed, i, row) < .5 else GREY, s + .35, s + .95, z + .15, z + 2.55, .03)
            if (i + row) % 2:
                w.box(RAIL, s - 1.2, s + 1.2, z, z + 1.0, 0, 1.1)


def joint(w, u0, u1, z0, z1):
    "recessed glass strip between two houses"
    w.face(JOINT, u0, u1, z0, z1, -.9)
    w.cheek(STONE, u0, z0, z1, -.9, 0)
    w.cheek(STONE, u1, z0, z1, -.9, 0)
    w.shelf(GREY, u0, u1, z1, -.9, 0)
    for i in range(int((z1 - z0) / 1.55) + 1):
        w.face(GREY, u0, u1, z0 + 1.55 * i, z0 + 1.55 * i + .09, -.86)
    m = (u0 + u1) / 2
    w.face(GREY, m - .05, m + .05, z0, z1, -.85)


def shops(w, u0, u1, seed, blind=False):
    n = max(1, round((u1 - u0) / 5.2))
    step = (u1 - u0) / n
    w.face(STONE, u0, u1, BASE, .12)
    w.face(STONE, u0, u1, GROUND - .55, GROUND + .55)
    w.face(STONE, u0, u1, SHOP - .75, SHOP)
    for i in range(n):
        s, e = u0 + step * i, u0 + step * (i + 1)
        a, b = s + .42, e - .42
        for z0, z1, upper in ((.12, GROUND - .55, False), (GROUND + .55, SHOP - .75, True)):
            w.face(STONE, s, a, z0, z1)
            w.face(STONE, b, e, z0, z1)
            r = pick(seed, i, z0)
            if blind and upper and r < .6:
                w.face(STONE, a, b, z0, z1)
                continue
            w.reveal(STONE2, a, b, z0, z1, -.4, 0)
            cut = a + (b - a) * (.34 if upper and r < .75 else 0)
            if cut > a:
                w.face(BROWN, a, cut, z0, z1, -.3)
            w.face(SHOPG, cut, b, z0, z1, -.4)
            k = max(1, round((b - cut) / 1.5))
            for j in range(1, k):
                u = cut + (b - cut) * j / k
                w.face(RAIL, u - .04, u + .04, z0, z1, -.36)
            if not upper:
                w.face(RAIL, a, b, 3.05, 3.15, -.36)


def portal(w, u, width):
    "tall stone entrance with a glass front and the ring sign"
    a, b, h = u - width / 2, u + width / 2, SHOP - .3
    w.box(STONE, a - .8, a, 0, h + .8, -.4, .5)
    w.box(STONE, b, b + .8, 0, h + .8, -.4, .5)
    w.box(STONE, a, b, h, h + .8, -.4, .5)
    w.face(SHOPG, a, b, .1, h, .06)
    for i in range(1, 6):
        s = a + (b - a) * i / 6
        w.face(RAIL, s - .05, s + .05, .1, h, .10)
    for z in (2.7, 4.9, 7.2):
        w.face(RAIL, a, b, z, z + .12, .11)
    sign(w, u, 6.3, .8, .2, STONE)


def sign(w, u, z, size, o, letters=SIGN):
    "three interlocking rings with the name beside them"
    u -= .7 * size
    for k, (du, dz, r) in enumerate(((0, 0, 1), (.35, .18, .85), (.12, -.28, .8))):
        c, n = (u - 2.2 * size + du * size, z + dz * size), 20
        for i in range(n):
            p = [2 * math.pi * (i + j) / n for j in (0, 1)]
            f = lambda q, rr: w.p(c[0] + rr * size * math.cos(q), c[1] + rr * size * math.sin(q), o + .02 * k)
            quad(w.g, GOLD, f(p[0], r - .09), f(p[0], r), f(p[1], r), f(p[1], r - .09))
    text = bpy.data.curves.new('Milaneo name', 'FONT')
    text.body, text.size, text.align_y = 'MILANEO', size * 1.15, 'CENTER'
    text.resolution_u, text.extrude = 4, 0
    ob = bpy.data.objects.new('Name', text)
    scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for f in mesh.polygons:
        quad(w.g, letters, *[w.p(u - .9 * size + mesh.vertices[i].co.x, z + mesh.vertices[i].co.y, o + .06) for i in f.vertices])
    bpy.data.objects.remove(ob)


def nearest(w, q):
    r = V(q) - w.a
    return r.dot(w.d), abs(r.dot(w.n))


def parapet(poly, z, group, rail=True):
    for a, b in edges(poly):
        w = Wall(group, a, b)
        w.face(STONE, 0, w.L, z, z + .35, 0)
        w.face(STONE2, 0, w.L, z, z + .35, -.35)
        w.shelf(STONE, 0, w.L, z + .35, -.35, 0)
        if rail:
            for h in (.72, 1.28):
                w.face(RAIL, 0, w.L, z + h, z + h + .06, -.18)
            n = max(1, round(w.L / 1.3))
            for i in range(n + 1):
                u = w.L * i / n
                w.face(RAIL, u - .03, u + .03, z + .3, z + 1.3, -.18)


# --- shopping floors --------------------------------------------------------------
for k, poly in enumerate(PODIUM):
    flat(group_of(poly, 'shopping floors'), GRAVEL, poly, SHOP - .02)
    for j, (a, b) in enumerate(edges(poly)):
        w = Wall(group_of(poly, 'shopping floors'), a, b)
        seed = k * 31 + j * 3.3
        mid = V(w.p(w.L / 2, 0, 1.2)[:2])
        west = w.n.x < -.85
        cuts = sorted(u for u, off in (nearest(w, q) for q in SLOTS) if off < 1.6 and 3 < u < w.L - 3)
        start = 0
        for u in [*cuts, None]:
            end = w.L if u is None else u - 1.7
            if end - start > 2.4:
                shops(w, start, end, seed + start, west)
            elif end - start > .02:
                w.face(STONE, start, end, BASE, SHOP)
            if u is not None:
                w.face(STONE, u - 1.7, u + 1.7, BASE, .1)
                joint(w, u - 1.7, u + 1.7, .1, SHOP)
                start = u + 1.7
        for q, width in PORTALS:
            u, off = nearest(w, q)
            if off < 2.5 and width / 2 < u < w.L - width / 2:
                portal(w, u, width)

# --- apartments ---------------------------------------------------------------------
for k, poly in enumerate(UPPER):
    flat(group_of(poly, 'apartments'), GRAVEL, poly, EAVES)
    for j, (a, b) in enumerate(edges(poly)):
        w = Wall(group_of(poly, 'apartments'), a, b)
        if any(o is not poly and inside(w.p(w.L / 2, 0, .8)[:2], o) for o in UPPER):
            continue
        seed = k * 17 + j * 2.9
        street = not any(inside(w.p(w.L / 2, 0, 1.5)[:2], p) for p in PODIUM)
        west = street and w.n.x < -.85 and w.p(w.L / 2, 0)[0] < WEST
        end_wall = street and w.n.y < -.85 and w.p(w.L / 2, 0)[0] < WEST + 14
        cuts = sorted(u for u, off in (nearest(w, q) for q in SLOTS) if off < 1.6 and 3 < u < w.L - 3)
        start = 0
        for u in [*cuts, None]:
            end = w.L if u is None else u - 1.7
            if end - start > 2.6:
                (closed if west or end_wall else apartments if street else court)(w, start, end, seed + start)
            elif end - start > .02:
                w.face(STONE, start, end, SHOP, EAVES)
            if u is not None:
                joint(w, u - 1.7, u + 1.7, SHOP, EAVES + .3)
                start = u + 1.7
        for q, z, size in SIGNS:
            u, off = nearest(w, q)
            if street and off < 2 and 0 < u < w.L:
                sign(w, u, z, size, 1.0 if not (west or end_wall) else .1)
    parapet(poly, EAVES, group_of(poly, 'apartments'))

# --- set-back top storey, planted roofs and plant rooms --------------------------------
for k, poly in enumerate(SETBACK):
    flat(group_of(poly, 'top storey'), GREEN, poly, TOP)
    for j, (a, b) in enumerate(edges(poly)):
        w = Wall(group_of(poly, 'top storey'), a, b)
        w.face(GREY, 0, w.L, TOP - .45, TOP + .25, .25)
        w.shelf(GREY, 0, w.L, TOP - .45, 0, .25)
        w.shelf(GREY, 0, w.L, TOP + .25, -.2, .25)
        w.face(GREY, 0, w.L, TOP, TOP + .25, -.2)
        n = max(1, round(w.L / 1.6))
        for i in range(n):
            s, e = w.L * i / n, w.L * (i + 1) / n
            w.face(GREY if pick(k, j, i) < .38 else GLASS, s, e, EAVES, TOP - .45)
            w.face(PLANT, s - .04, s + .04, EAVES, TOP - .45, .03)
    for x, y, area in CENTRES:
        if inside((x, y), poly) and all(inside((x + i, y + j), poly) for i in (-3.5, 3.5) for j in (-3, 3)):
            c = [V((x + i * 3.3, y + j * 2.6)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for a, b in zip(c, c[1:] + c[:1]):
                w = Wall(group_of(poly, 'top storey'), a, b)
                w.face(PLANT, 0, w.L, TOP, TOP + 2.5)
            quad(group_of(poly, 'top storey'), PLANT, *[(*p, TOP + 2.5) for p in c])

# --- glass bridges between the houses ----------------------------------------------------
for q in BRIDGES:
    c = [V(p) for p in q]
    if sum(a.cross(b) for a, b in zip(c, c[1:] + c[:1])) < 0:
        c = c[::-1]
    lo, hi = GROUND + .35, SHOP - .5
    quad('Centre glass bridges', GREY, *[(*p, hi) for p in c])
    quad('Centre glass bridges', STONE2, *[(*p, lo) for p in c[::-1]])
    for a, b in zip(c, c[1:] + c[:1]):
        w = Wall('Centre glass bridges', a, b)
        if any(inside(w.p(w.L / 2, 0, .8)[:2], p) for p in PODIUM):
            continue
        w.face(GREY, 0, w.L, lo, lo + .45)
        w.face(JOINT, 0, w.L, lo + .45, hi - .3)
        w.face(GREY, 0, w.L, hi - .3, hi)
        n = max(1, round(w.L / 1.6))
        for i in range(n + 1):
            u = w.L * i / n
            w.face(GREY, u - .05, u + .05, lo, hi, .04)

for (group, material), (vs, fs) in batches.items():
    collection = bpy.data.collections.get(group) or bpy.data.collections.new(group)
    if group not in scene.collection.children:
        scene.collection.children.link(collection)
    mesh = bpy.data.meshes.new(material.name)
    mesh.from_pydata(vs, [], fs)
    mesh.materials.append(material)
    collection.objects.link(bpy.data.objects.new(group + ' · ' + material.name, mesh))
print('TRIS', sum(len(p.vertices) - 2 for o in scene.objects for p in o.data.polygons), 'top', max(v.co.z for o in scene.objects for v in o.data.vertices))
scene['origin'] = '48.791273, 9.183391; x east, y north, z = 0 at Mailänder Platz'
scene['source'] = 'Outlines © OpenStreetMap contributors (ODbL); façades and heights estimated from photographs'

stage = bpy.data.collections.new('Presentation only')
scene.collection.children.link(stage)
ground = bpy.data.meshes.new('Ground')
ground.from_pydata([(-600, -600, -.02), (600, -600, -.02), (600, 600, -.02), (-600, 600, -.02)], [], [(0, 1, 2, 3)])
ground.materials.append(mat('Presentation paving', (.30, .29, .27), .95))
stage.objects.link(bpy.data.objects.new('Ground', ground))
for name, loc, target, lens in (('1 From the south', (-20, -235, 120), (-5, -5, 5), 32), ('2 Mailänder Platz', (-34, -98, 9), (-18, -40, 11), 22),
                                ('3 Heilbronner Straße', (-205, -120, 24), (-105, -30, 10), 30), ('4 From the U12', (150, -112, 26), (70, -45, 10), 30)):
    data = bpy.data.cameras.new(name)
    data.lens, data.clip_end = lens, 3000
    cam = bpy.data.objects.new(name, data)
    cam.location = loc
    cam.rotation_euler = (V(target) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    stage.objects.link(cam)
    scene.camera = scene.camera or cam
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
sun.data.energy, sun.data.angle = 3.4, .01
sun.rotation_euler = (math.radians(48), 0, math.radians(-32))
stage.objects.link(sun)
scene.world = bpy.data.worlds.new('Sky')
scene.world.use_nodes = True
background = next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')
background.inputs['Color'].default_value = (.36, .55, .85, 1)
background.inputs['Strength'].default_value = .75
scene.render.engine = 'CYCLES'
scene.cycles.samples = 24
scene.view_settings.view_transform = 'AgX'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'blender/buildings/milaneo.blend'), compress=True)

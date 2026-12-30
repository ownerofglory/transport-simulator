"""Fairground on the Cannstatter Wasen for the spring festival and the Volksfest.

Local frame: x along the U19 track towards NeckarPark, y towards the track, z up, metres; origin at the stop
Cannstatter Wasen (48.7965 N, 9.2201 E). The root empty turns it into east/north. The site's outline follows
OpenStreetMap relation 14247592, © OpenStreetMap contributors (ODbL). Rides and names are invented or generic.

Moving parts are own objects with their origin on the axis and a 'motion' note for the app.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector as V

sys.path.insert(0, str(Path(__file__).resolve().parent))
from easter_egg_stage import Stage, triangles

TAU = 2 * math.pi
HEADING = math.atan2(-.638, .771)
MATS = {}


def mat(name, c, rough=.7, metal=0., glow=0.):
    m = MATS.get(name)
    if m:
        return m
    m = MATS[name] = bpy.data.materials.new('Fair · ' + name)
    m.use_nodes = True
    m.diffuse_color = (*c, 1)
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = rough, metal
    if glow:
        b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = (*c, 1), glow
    return m


COLOURS = dict(white=(.78, .77, .73), cream=(.70, .60, .40), red=(.50, .022, .022), blue=(.025, .10, .36), yellow=(.78, .46, .025), green=(.035, .22, .075), orange=(.68, .19, .015),
               violet=(.20, .04, .30), pink=(.62, .10, .28), black=(.025, .025, .028), steel=(.42, .44, .46), dark=(.09, .095, .10), wood=(.22, .105, .045), deck=(.17, .15, .135), gold=(.60, .36, .06))
GLOW = dict(warm=(1, .62, .22), cold=(.75, .88, 1), redlight=(1, .05, .03), bluelight=(.05, .22, 1), greenlight=(.06, 1, .22), pinklight=(1, .08, .50))


def M(key):
    return mat('light ' + key, GLOW[key], .4, 0, 3.2) if key in GLOW else mat(key, COLOURS[key], .35 if key in ('steel', 'gold') else .65, .6 if key in ('steel', 'gold') else 0)


class Part:
    "one object: faces per material around its own origin"

    def __init__(self, name):
        self.name, self.vs, self.fs, self.ms, self.keys = name, [], [], [], []

    def poly(self, m, pts):
        if m not in self.keys:
            self.keys.append(m)
        n = len(self.vs)
        self.vs += [tuple(p) for p in pts]
        self.fs.append(tuple(range(n, n + len(pts))))
        self.ms.append(self.keys.index(m))

    def solid(self, m, pts, faces):
        if m not in self.keys:
            self.keys.append(m)
        n = len(self.vs)
        self.vs += [tuple(p) for p in pts]
        self.fs += [tuple(n + i for i in f) for f in faces]
        self.ms += [self.keys.index(m)] * len(faces)

    CUBE = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]

    def box(self, m, x0, x1, y0, y1, z0, z1, turn=None):
        pts = [V((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        self.solid(m, [turn @ p for p in pts] if turn else pts, self.CUBE)

    def beam(self, m, a, b, w, d=None):
        a, b = V(a), V(b)
        t = (b - a).normalized()
        s = t.cross(V((0, 0, 1)) if abs(t.z) < .95 else V((1, 0, 0))).normalized() * w / 2
        u = t.cross(s).normalized() * (d or w) / 2
        self.solid(m, [p + i * s + j * u for p in (a, b) for i in (-1, 1) for j in (-1, 1)], self.CUBE)

    def lathe(self, m, prof, n=16, at=(0, 0, 0), colours=None, close=True):
        "prof rows are (radius, z); colours alternate around the axis"
        at = V(at)
        pts = [at + V((r * math.cos(TAU * j / n), r * math.sin(TAU * j / n), z)) for r, z in prof for j in range(n)]
        for i in range(len(prof) - 1):
            for j in range(n):
                k = (j + 1) % n
                c = colours[j * len(colours) // n if len(colours) > n else j % len(colours)] if colours else m
                q = [pts[i * n + j], pts[i * n + k], pts[(i + 1) * n + k], pts[(i + 1) * n + j]]
                if prof[i + 1][0] < 1e-4:
                    q = q[:3]
                elif prof[i][0] < 1e-4:
                    q = [q[0], q[2], q[3]]
                self.poly(c, q)
        if close:
            for i in (0, len(prof) - 1):
                if prof[i][0] > 1e-4:
                    self.poly(m, pts[i * n:(i + 1) * n])

    def bulb(self, m, p, r=.09):
        p = V(p)
        self.solid(m, [p + V(q) * r for q in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)])

    def ball(self, m, c, r, n=8, k=5, squash=1.):
        self.lathe(m, [(r * math.cos(math.pi * (i / k - .5)), r * squash * math.sin(math.pi * (i / k - .5))) for i in range(k + 1)], n, c, close=False)

    def text(self, m, s, size, place):
        "flat letters; place(x, y) gives the 3D point"
        c = bpy.data.curves.new(s, 'FONT')
        c.body, c.size, c.align_x, c.align_y, c.offset, c.resolution_u = s, size, 'CENTER', 'CENTER', size * .02, 2
        o = bpy.data.objects.new(s, c)
        bpy.context.scene.collection.objects.link(o)
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        for f in me.polygons:
            self.poly(m, [place(*me.vertices[i].co[:2]) for i in f.vertices])
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)

    def mesh(self):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.vs, [], self.fs)
        for k in self.keys:
            me.materials.append(M(k))
        me.polygons.foreach_set('material_index', self.ms)
        b = bmesh.new()
        b.from_mesh(me)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        b.to_mesh(me)
        b.free()
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(35))
        return me


class Fair:
    def __init__(self, stage):
        self.stage = stage
        self.site = stage.collection('Fairground')
        self.root = bpy.data.objects.new('Wasen fairground', None)
        self.root.rotation_euler.z = HEADING
        self.root['origin'] = 'lat 48.7965, lon 9.2201; x east, y north'
        self.site.objects.link(self.root)

    def group(self, name, x, y, turn=0.):
        c = bpy.data.collections.new(name)
        self.site.children.link(c)
        e = bpy.data.objects.new(name, None)
        e.location, e.rotation_euler.z, e.parent = (x, y, 0), turn, self.root
        c.objects.link(e)
        return c, e

    @staticmethod
    def put(group, part, at=(0, 0, 0), rot=(0, 0, 0), motion=None, parent=None):
        c, e = group
        me = part.mesh() if isinstance(part, Part) else part
        o = bpy.data.objects.new(me.name, me)
        o.location, o.rotation_euler, o.parent = at, rot, parent or e
        if motion:
            o['motion'] = motion
        c.objects.link(o)
        return o


def polar(r, a, z=0.):
    return V((r * math.cos(a), r * math.sin(a), z))


def ferris_wheel(f, x, y):
    g, H, R, N = f.group('Ferris wheel', x, y), 27.5, 24., 28
    s = Part('Ferris wheel frame')
    s.box('deck', -15, 15, -7, 7, 0, .8)
    for k in range(31):
        s.bulb('warm', (-15 + k, 7.02, .72), .07)
    for sy in (-1, 1):
        for sx in (-1, 1):
            s.beam('white', (sx * 12.5, sy * 6.2, .8), (0, sy * 3.1, H), .62)
            s.beam('white', (sx * 5.5, sy * 6.2, .8), (0, sy * 3.1, H), .42)
            for t in (.22, .44, .66):
                s.beam('steel', V((sx * 12.5, sy * 6.2, .8)).lerp((0, sy * 3.1, H), t), V((sx * 5.5, sy * 6.2, .8)).lerp((0, sy * 3.1, H), t + .1), .16)
        s.beam('steel', (-12.5, sy * 6.2, 1), (12.5, sy * 6.2, 1), .3)
    s.beam('steel', (0, -3.4, H), (0, 3.4, H), .9)
    for sx in (-1, 1):  # ticket booths
        s.box('red', sx * 11.5 - 1.3, sx * 11.5 + 1.3, 7.4, 9.4, 0, 2.7)
        s.lathe('white', [(2.0, 2.7), (.0, 3.9)], 8, (sx * 11.5, 8.4, 0), ['white', 'red'])
        s.box('warm', sx * 11.5 - .8, sx * 11.5 + .8, 9.38, 9.42, 1.1, 2.1)
    f.put(g, s)
    w = Part('Ferris wheel rotor')
    P = lambda r, a, yy: V((r * math.sin(a), yy, r * math.cos(a)))
    for yy in (-2.0, 2.0):
        for i in range(N * 2):
            a, b = TAU * i / (N * 2), TAU * (i + 1) / (N * 2)
            w.beam('white', P(R, a, yy), P(R, b, yy), .22)
            w.beam('warm', P(R - .35, a, yy * 1.06), P(R - .35, b, yy * 1.06), .10)
            if i % 2 == 0:
                w.beam('white', P(R * .80, a, yy), P(R * .80, TAU * (i + 2) / (N * 2), yy), .15)
        for i in range(N):
            a = TAU * i / N
            w.beam('white', P(1.1, a, yy * .7), P(R, a, yy), .13)
            w.beam(('warm', 'redlight', 'warm', 'bluelight')[i % 4], P(3.5, a, yy * .80 + .12 * (1 if yy > 0 else -1)), P(R * .78, a, yy * 1.0 + .12 * (1 if yy > 0 else -1)), .075)
            w.beam('white', P(R * .80, a, yy), P(R, a + TAU / N / 2, yy), .09)
    for i in range(N):
        a = TAU * i / N
        w.beam('steel', P(R, a, -2.0), P(R, a, 2.0), .14)
        w.beam('steel', P(R * .8, a, -2.0), P(R * .8, a, 2.0), .10)
    for yy in (-1.6, 1.6):
        for i in range(16):
            w.poly('yellow' if i % 2 else 'red', [P(0, 0, yy), P(2.3, TAU * i / 16, yy), P(2.3, TAU * (i + 1) / 16, yy)])
    rotor = f.put(g, w, (0, 0, H), motion='turns about y, one round in 240 s; cabins stay upright')
    cabins = []
    for c in ('red', 'yellow', 'blue', 'green'):
        p = Part('Cabin ' + c)
        p.lathe(c, [(.35, -2.55), (1.0, -2.35), (1.12, -1.55)], 10)
        p.lathe('white', [(1.14, -1.56), (1.14, -1.46)], 10)
        p.lathe('cream', [(1.25, -.55), (.55, -.20), (0, -.08)], 10, colours=[c, 'white'])
        for k in range(4):
            q = polar(1.05, TAU * k / 4 + .4)
            p.beam('steel', q + V((0, 0, -1.5)), q + V((0, 0, -.5)), .05)
        p.beam('steel', (0, 0, -2.4), (0, 0, .05), .07)
        cabins.append(p.mesh())
    for i in range(N):
        f.put(g, cabins[i % 4], P(R, TAU * (i + .5) / N, 0), parent=rotor)


def chairoplane(f, x, y):
    g, H = f.group('Chairoplane', x, y), 12.5
    s = Part('Chairoplane base')
    s.lathe('deck', [(8.5, 0), (8.5, .5)], 24)
    s.lathe('red', [(2.6, .5), (2.4, 2.2), (1.5, 2.8), (1.2, H - .6)], 12, colours=['red', 'cream'])
    s.lathe('gold', [(2.7, 2.1), (2.7, 2.35)], 12)
    for i in range(24):
        a = TAU * i / 24
        s.beam('steel', polar(8.4, a, .5), polar(8.4, a, 1.5), .06)
        s.beam('steel', polar(8.4, a, 1.5), polar(8.4, a + TAU / 24, 1.5), .06)
        s.bulb('warm', polar(1.7, a * 1, 3 + (i % 8) * 1.05), .09)
    f.put(g, s)
    t = Part('Chairoplane canopy')
    t.lathe('cream', [(1.4, -1.0), (7.0, .2), (7.4, .1), (7.5, 1.5), (6.9, 1.7), (.8, 3.6), (0, 4.6)], 24, colours=['cream', 'red'], close=False)
    for i in range(48):
        a = TAU * i / 48
        t.bulb('warm' if i % 2 else 'redlight', polar(7.6, a, .25), .10)
        t.bulb('warm', polar(7.6, a, 1.4), .10)
    for i in range(24):
        t.beam('warm', polar(2.0, TAU * i / 24, -.95), polar(6.8, TAU * i / 24, .08), .06)
    tilt = math.radians(38)
    for n, r in ((24, 6.7), (16, 4.7)):
        for i in range(n):
            a = TAU * i / n
            top, out = polar(r, a, .1), polar(1, a)
            down = out * math.sin(tilt) - V((0, 0, math.cos(tilt)))
            side = V((-math.sin(a), math.cos(a), 0))
            seat = top + down * 6.2
            for k in (-1, 1):
                t.beam('steel', top + side * .22 * k, seat + side * .22 * k, .028)
            n_ = side.cross(down)
            t.solid(('red', 'blue', 'yellow', 'green')[i % 4], [seat + side * .25 * p + n_ * .2 * q + down * z for p in (-1, 1) for q in (-1, 1) for z in (0, .08)], Part.CUBE)
            t.solid(('red', 'blue', 'yellow', 'green')[i % 4], [seat + side * .25 * p + n_ * (.0 if n_.dot(side) else .0) + out * q + down * z for p in (-1, 1) for q in (.18, .23) for z in (-.5, .05)], Part.CUBE)
    f.put(g, t, (0, 0, H), (math.radians(5), 0, 0), 'turns about z, one round in 7 s')


def drop_tower(f, x, y):
    g, H, w = f.group('Drop tower', x, y), 58., .95
    s = Part('Drop tower mast')
    s.lathe('deck', [(7, 0), (7, .6)], 20)
    s.lathe('violet', [(4.2, .6), (4.0, 1.7)], 20, colours=['violet', 'pink'])
    c = [(-w, -w), (w, -w), (w, w), (-w, w)]
    for i, (a, b) in enumerate(c):
        s.beam('white', (a, b, 0), (a, b, H), .20)
        d = c[(i + 1) % 4]
        for k in range(29):
            z = k * 2.
            s.beam('white', (a, b, z), (*(d if k % 2 else (d[0], d[1])), z + 2), .08)
        o = (a * 1.14, b * 1.14)
        for k in range(14):
            s.beam(('pinklight', 'bluelight')[k % 2], (*o, 2.5 + k * 4), (*o, 5.8 + k * 4), .10)
    s.lathe('violet', [(1.5, H), (2.4, H + 1.2), (2.4, H + 3.2), (1.3, H + 4.2), (0, H + 6)], 12, colours=['violet', 'pink'])
    for i in range(12):
        s.bulb('cold', polar(2.5, TAU * i / 12, H + 2.2), .16)
    f.put(g, s)
    p = Part('Drop tower gondola')
    p.lathe('dark', [(1.65, -.6), (2.5, -.6), (2.5, 1.9), (1.65, 1.9), (1.65, -.6)], 16, close=False)
    p.lathe('pinklight', [(2.54, 1.6), (2.54, 1.75)], 16, close=False)
    for i in range(20):
        a = TAU * i / 20
        m = Matrix.Rotation(a, 4, 'Z')
        p.box('yellow' if i % 2 else 'violet', 2.5, 2.66, -.27, .27, -.2, 1.35, m)
        p.box('yellow' if i % 2 else 'violet', 2.5, 3.05, -.27, .27, -.3, -.15, m)
        p.beam('dark', m @ V((2.75, -.2, 1.2)), m @ V((3.0, -.12, .3)), .07)
        p.beam('dark', m @ V((2.75, .2, 1.2)), m @ V((3.0, .12, .3)), .07)
    f.put(g, p, (0, 0, 34), motion='climbs from 2 to 52 m in 25 s, falls in 3 s')


def fruit_column(f, x, y):
    "the Volksfest's landmark: a column carrying a bowl of fruit, 26 m; the spring festival goes without it"
    g = f.group('Fruit column (Volksfest only)', x, y)
    s = Part('Fruit column')
    s.lathe('wood', [(5.2, 0), (5.2, .5), (4.6, .5), (4.6, 1.0)], 8)
    for i in range(8):
        a = TAU * (i + .5) / 8
        s.beam('white', polar(4.0, a, 1), polar(4.0, a, 4.2), .30)
        s.bulb('warm', polar(4.55, a, 4.3), .16)
    s.lathe('green', [(4.9, 4.2), (4.9, 4.7), (2.4, 6.2)], 8, colours=['green', 'cream'])
    s.lathe('cream', [(1.75, 1), (1.6, 6.2), (1.35, 19.6)], 16, colours=['cream', 'cream', 'gold', 'cream'])
    for z, r in ((7.4, 1.66), (10.4, 1.60), (13.4, 1.53), (16.4, 1.46)):
        s.lathe('red', [(r, z), (r + .22, z + .1), (r + .22, z + .55), (r, z + .65)], 16, close=False)
        for i in range(12):
            a = TAU * i / 12 + z
            s.ball(('red', 'orange', 'yellow', 'green', 'violet')[i % 5], polar(r + .24, a, z - .28 - .12 * (i % 2)), .27, 7, 4)
    s.lathe('wood', [(1.35, 19.6), (2.2, 20.3), (3.1, 21.9), (3.2, 22.3), (2.9, 22.3)], 16)
    for ring, (r, z, n, q) in enumerate(((2.6, 22.6, 12, .62), (1.75, 23.35, 8, .62), (.8, 24.0, 4, .60))):
        for i in range(n):
            a = TAU * i / n + ring * .4
            k = (i + ring) % 5
            s.ball(('red', 'orange', 'yellow', 'green', 'violet')[k], polar(r, a, z), q * (1.15 if k == 1 else .9), 9, 5, .82 if k == 1 else 1)
    for i in range(18):  # sheaves of wheat
        a = TAU * i / 18
        s.beam('gold', polar(.25, a, 24.2), polar(1.05, a, 26.3), .10)
    for i in range(24):
        s.bulb('warm', polar(3.28, TAU * i / 24, 22.25), .11)
    f.put(g, s)


def swing_ship(f, x, y):
    g, H = f.group('Swing ship', x, y), 13.
    s = Part('Swing ship frame')
    s.box('deck', -10, 10, -5, 5, 0, .7)
    for sy in (-1, 1):
        for sx in (-1, 1):
            s.beam('blue', (sx * 6.5, sy * 3.6, .7), (0, sy * 2.7, H), .55)
            for t in (.15, .35, .55, .75, .92):
                s.bulb('warm', V((sx * 6.5, sy * 4.0, .7)).lerp((0, sy * 3.1, H), t), .14)
    s.beam('steel', (0, -3, H), (0, 3, H), .5)
    f.put(g, s)
    p = Part('Swing ship hull')
    rows = []
    n = 14
    for i in range(n + 1):
        t = i / n * 2 - 1
        xx, w, keel, rail = 7.2 * t, 1.75 * (1 - abs(t) ** 2.6) + .10, -10.6 + 1.7 * abs(t) ** 2.4, -8.5 + 2.2 * abs(t) ** 2.2
        rows.append([V((xx, -w, rail)), V((xx, -w * .82, (keel + rail) / 2)), V((xx, 0, keel)), V((xx, w * .82, (keel + rail) / 2)), V((xx, w, rail))])
    for a, b in zip(rows, rows[1:]):
        for j in range(4):
            p.poly('wood' if j in (1, 2) else 'red', [a[j], b[j], b[j + 1], a[j + 1]])
        p.poly('deck', [a[0] - V((0, 0, .55)), b[0] - V((0, 0, .55)), b[4] - V((0, 0, .55)), a[4] - V((0, 0, .55))])
        for j in (0, 4):
            p.beam('gold', a[j], b[j], .16)
    for k in range(-4, 5):
        p.box('cream', k * 1.15 - .08, k * 1.15 + .08, -1.3, 1.3, -9.1 + .035 * k * k, -8.2 + .035 * k * k)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.beam('steel', (sx * 3.4, sy * 1.65, -8.2), (0, sy * 1.9, 0), .20)
        p.beam('gold', (sx * 7.1, 0, -7.4), (sx * 8.0, 0, -5.4), .35)
        p.ball('gold', (sx * 8.05, 0, -5.2), .42)
    f.put(g, p, (0, 0, H), (0, math.radians(32), 0), 'swings about y by 55 degrees, 6 s there and back')


def carousel(f, x, y):
    g = f.group('Horse carousel', x, y)
    s = Part('Carousel canopy')
    s.lathe('red', [(6.6, 4.6), (6.7, 5.7)], 24, colours=['red', 'gold'], close=False)
    s.lathe('cream', [(6.6, 5.6), (3.0, 7.2), (.6, 8.0), (0, 9.0)], 24, colours=['cream', 'red'], close=False)
    s.lathe('cream', [(6.6, 4.62), (1.2, 4.9)], 24, close=False)
    s.lathe('gold', [(1.5, .4), (1.4, 4.9)], 12, colours=['gold', 'cream'])
    s.lathe('deck', [(6.4, .1), (6.4, .45)], 24)
    for i in range(24):
        a = TAU * i / 24
        s.bulb('warm', polar(6.8, a, 4.7), .11)
        s.bulb('warm', polar(6.8, a, 5.65), .11)
        s.beam('warm', polar(1.8, a, 4.84), polar(6.3, a, 4.58), .05)
    for n, r in ((12, 5.4), (8, 3.6)):
        for i in range(n):
            a = TAU * i / n + r
            c = polar(r, a, 1.35 + .25 * math.sin(i * 2.4))
            t = V((-math.sin(a), math.cos(a), 0))
            col = ('white', 'wood', 'black', 'cream')[i % 4]
            s.beam('gold', (c.x, c.y, .45), (c.x, c.y, 4.8), .05)
            s.beam(col, c - t * .48, c + t * .48, .34, .42)
            s.beam(col, c + t * .42 + V((0, 0, .08)), c + t * .70 + V((0, 0, .62)), .20, .26)
            s.beam(col, c + t * .64 + V((0, 0, .60)), c + t * .98 + V((0, 0, .42)), .15, .18)
            for k, q in ((.42, .75), (.36, .45), (-.42, -.70), (-.36, -.40)):
                s.beam(col, c + t * k + V((0, 0, -.12)), c + t * q + V((0, 0, -.68)), .09)
            s.beam(('red', 'blue', 'green')[i % 3], c - t * .18 + V((0, 0, .2)), c + t * .15 + V((0, 0, .2)), .37, .10)
    f.put(g, s, motion='turns about z, one round in 18 s')


def dodgems(f, x, y):
    g = f.group('Dodgems', x, y)
    s = Part('Dodgems hall')
    s.box('dark', -13, 13, -7.5, 7.5, 0, .55)
    s.box('steel', -12, 12, -6.5, 6.5, .55, .58)
    for sx in (-1, -.33, .33, 1):
        for sy in (-1, 1):
            s.beam('blue', (sx * 12.4, sy * 7, .5), (sx * 12.4, sy * 7, 4.4), .28)
    s.box('blue', -13.6, 13.6, -8.1, 8.1, 4.4, 4.7)
    for sy in (-1, 1):
        s.box('yellow', -13.6, 13.6, sy * 8.0 - .12, sy * 8.0 + .12, 4.4, 6.0)
        s.text('redlight', 'AUTOSCOOTER', 1.25, lambda a, b, sy=sy: (-sy * a, sy * 8.14, 5.2 + b))
        for k in range(28):
            s.bulb('warm', (-13.5 + k, sy * 8.2, 4.5), .10)
            s.bulb('warm', (-13.5 + k, sy * 8.2, 5.95), .10)
    for k in range(7):
        s.box('cold', -12, 12, -6 + 2 * k - .06, -6 + 2 * k + .06, 4.32, 4.38)
    for i in range(11):
        a = i * 2.4
        m = Matrix.Translation((10 * math.sin(i * 1.9), 4.9 * math.cos(i * 2.7), .58)) @ Matrix.Rotation(a, 4, 'Z')
        c = ('red', 'yellow', 'green', 'pink', 'orange')[i % 5]
        s.box('black', -1.0, 1.0, -.62, .62, .06, .28, m)
        s.box(c, -.92, .92, -.54, .54, .28, .55, m)
        s.box(c, .30, .85, -.45, .45, .55, .78, m)
        s.box(c, -.86, -.62, -.45, .45, .55, 1.05, m)
        s.beam('steel', m @ V((-.8, 0, .9)), m @ V((-.8, 0, 3.75)), .035)
    f.put(g, s)


def ghost_train(f, x, y):
    g = f.group('Ghost train', x, y)
    s = Part('Ghost train')
    s.box('dark', -11, 11, -5, 4.2, 0, 7.5)
    s.box('violet', -12, 12, 4.2, 4.6, 0, 8.2)
    for x0, h in ((-12, 12.5), (-5.5, 10.4), (5.5, 10.4), (12, 12.5)):
        s.lathe('black', [(1.35, 0), (1.25, h - 3)], 8, (x0, 4.4, 0))
        s.lathe('green', [(1.75, h - 3), (0, h)], 8, (x0, 4.4, 0), ['green', 'black'])
        s.box('greenlight', x0 - .28, x0 + .28, 5.62, 5.72, h - 5.2, h - 4)
    for sx in (-1, 1):
        s.box('black', sx * 7.6 - 1.4, sx * 7.6 + 1.4, 4.58, 4.66, .4, 3.4)
        s.beam('redlight', (sx * 7.6 - 1.5, 4.72, 3.5), (sx * 7.6 + 1.5, 4.72, 3.5), .12)
    s.ball('white', (0, 4.7, 4.0), 1.9, 12, 7)
    for sx in (-1, 1):
        s.ball('redlight', (sx * .68, 6.35, 4.35), .36)
    s.box('black', -.9, .9, 6.05, 6.35, 2.65, 3.15)
    s.text('greenlight', 'GEISTERBAHN', 1.35, lambda a, b: (-a, 4.68, 7.1 + b))
    s.box('deck', -12, 12, 4.6, 8.5, 0, .4)
    f.put(g, s)


def coaster(f, x, y):
    g = f.group('Roller coaster', x, y)
    up = (0, 0, 1)
    ctrl = [((-42, 14, 2.5), up), ((-25, 16, 2.5), up), ((-8, 16, 5), up), ((12, 16, 14), up), ((30, 16, 23), up), ((42, 13, 27), up), ((49, 5, 26.5), (-.5, -.2, 1)), ((48, -6, 24), (-.6, .3, 1)), ((38, -13, 15), (-.1, .2, 1)), ((24, -14, 4), up), ((12, -14, 2.2), up)]
    lr, lc = 7.2, (0, 0, 9.4)
    for k in range(9):  # the loop, drifting sideways
        a = math.radians(-90 - 45 * k)
        ctrl.append(((2 + lr * math.cos(a), -14 + 4.2 * k / 8, lc[2] + lr * math.sin(a)), (-math.cos(a), 0, -math.sin(a))))
    ctrl += [((-12, -9.5, 3), up), ((-24, -10, 10), up), ((-36, -11, 14.5), up), ((-47, -8, 12), (.5, .3, 1)), ((-51, 1, 8), (.7, 0, 1)), ((-49, 10, 4.5), (.5, -.4, 1))]
    n = len(ctrl)
    def at(t, w):
        i, u = int(t) % n, t % 1
        a, b, c, d = (V(ctrl[(i + k) % n][w]) for k in (-1, 0, 1, 2))
        return .5 * ((2 * b) + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3)
    pts = [(at(i / 9, 0), at(i / 9, 1).normalized()) for i in range(n * 9)]
    s = Part('Roller coaster track')
    q = []
    for i, (p, u) in enumerate(pts):
        t = (pts[(i + 1) % len(pts)][0] - pts[i - 1][0]).normalized()
        side = t.cross(u).normalized()
        q.append((p, side, side.cross(t).normalized()))
    for i in range(len(q)):
        (p, a, u), (p2, a2, u2) = q[i], q[(i + 1) % len(q)]
        for k in (-1, 1):
            s.beam('red', p + a * .6 * k, p2 + a2 * .6 * k, .15)
        s.beam('red', p - u * .55, p2 - u2 * .55, .34)
        s.beam('red', p - a * .6, p + a * .6, .09)
        s.beam('red', p, p - u * .5, .10)
        if i % 3 == 0:
            s.bulb(('warm', 'cold')[i // 3 % 2], p + a * .78, .11)
        low = p - u * .7
        if i % 6 == 0 and u.z > .55 and low.z > 1.5:
            spread = min(3.2, .12 * low.z + .5)
            for k in (-1, 1):
                s.beam('white', low, (low.x + a.x * spread * k, low.y + a.y * spread * k, 0), .26)
            for h in range(1, int(low.z // 6) + 1):
                r = 1 - h * 6 / low.z
                s.beam('white', (low.x + a.x * spread * r, low.y + a.y * spread * r, h * 6), (low.x - a.x * spread * r, low.y - a.y * spread * r, h * 6), .14)
    for k in (-1, 1):  # two masts hold the loop
        s.beam('white', (2 + k * 8.2, -12, 0), (2 + k * 7.6, -12, 17.5), .45)
    s.beam('white', (2 - 7.6, -12, 17.6), (2 + 7.6, -12, 17.6), .45)
    s.box('deck', -44, -22, 11.5, 13.8, 0, 2.3)
    s.box('blue', -44, -22, 11.3, 18.5, 5.6, 5.9)
    for a in (-43.5, -33, -22.5):
        for b in (11.6, 18.2):
            s.beam('white', (a, b, 0), (a, b, 5.6), .22)
    s.text('warm', 'ACHTERBAHN', 1.7, lambda a, b: (-33 - a, 18.62, 6.9 + b))
    s.box('blue', -43, -23, 18.35, 18.58, 5.9, 8.0)
    f.put(g, s)
    train = Part('Roller coaster train')
    start = 4 * 9 + 44
    for k in range(5):
        p, a, u = q[(start + 2 * k) % len(q)]
        t = u.cross(a).normalized()
        c = p + u * .5
        train.solid(('blue', 'yellow')[k % 2], [c + t * i * .95 + a * j * .62 + u * h for i in (-1, 1) for j in (-1, 1) for h in (-.3, .35)], Part.CUBE)
        for i in (-.45, .35):
            train.solid('black', [c + t * (i + h) + a * j * .55 + u * z for h in (-.08, .08) for j in (-1, 1) for z in (.35, .95)], Part.CUBE)
    f.put(g, train, motion='runs along the track')
    f.root['coaster track'] = [round(c, 2) for p, _, _ in q for c in p]
    f.root['coaster up'] = [round(c, 3) for _, _, u in q for c in u]


def beer_tent(f, x, y, name, trim, W=62., D=36.):
    g = f.group('Beer tent ' + name, x, y)
    s = Part('Beer tent ' + name)
    e, h, n = 4.6, 11.5, 12
    a, b = W / 2, D / 2
    for i in range(n):
        x0, x1 = -a + W * i / n, -a + W * (i + 1) / n
        m = 'white' if i % 2 else trim
        for sy in (-1, 1):
            s.poly(m, [(x0, sy * b, e), (x1, sy * b, e), (x1, 0, h), (x0, 0, h)])
            s.poly('cream', [(x0, sy * (b - .3), 0), (x1, sy * (b - .3), 0), (x1, sy * (b - .3), e), (x0, sy * (b - .3), e)])
            s.box('warm', x0 + .8, x1 - .8, *sorted((sy * (b - .28), sy * (b - .22))), 1.7, 3.5)
            s.box('wood', x0 - .12, x0 + .12, *sorted((sy * (b - .3), sy * (b + .02))), 0, e)
    for sx in (-1, 1):
        s.poly('cream', [(sx * (a - .2), -b, 0), (sx * (a - .2), b, 0), (sx * (a - .2), b, e), (sx * (a - .2), 0, h), (sx * (a - .2), -b, e)])
    # porch with gable towards the avenue
    s.box('wood', -11, 11, b - .2, b + 5, 0, .35)
    s.poly(trim, [(-11.5, b + 5, 5.6), (0, b + 5, 11.0), (0, b - 9, 11.0), (-11.5, b - 2, 5.6)])
    s.poly(trim, [(11.5, b + 5, 5.6), (0, b + 5, 11.0), (0, b - 9, 11.0), (11.5, b - 2, 5.6)])
    s.poly('wood', [(-11, b + 4.7, 5.5), (11, b + 4.7, 5.5), (0, b + 4.7, 10.6)])
    for k in (-10.6, -3.6, 3.6, 10.6):
        s.beam('wood', (k, b + 4.7, .3), (k, b + 4.7, 5.6), .42)
    s.box('warm', -10, 10, b - .1, b - .02, .5, 4.3)
    s.text('warm', 'FESTZELT', 1.9, lambda p, q: (-p, b + 4.82, 7.2 + q))
    for k in range(25):
        t = k / 24
        for sx in (-1, 1):
            s.bulb('warm', (sx * 11.5 * (1 - t), b + 5.08, 5.55 + 5.45 * t), .13)
    for k in range(41):
        s.bulb('warm', (-a + W * k / 40, 0, h + .1), .13)
        s.bulb('warm', (-a + W * k / 40, b + .05, e - .05), .10)
    for k in range(7):
        xx = -a + W * k / 6
        s.beam('steel', (xx, 0, h), (xx, 0, h + 4.2), .09)
        s.poly((trim, 'yellow', 'red')[k % 3], [(xx, 0, h + 4.2), (xx + 2.2, .3, h + 4.0), (xx + 2.2, .3, h + 2.7), (xx, 0, h + 2.8)])
    f.put(g, s)


STALLS = [('MANDELN', 'red', 'white'), ('BRATWURST', 'green', 'white'), ('LOSE', 'blue', 'yellow'), ('LEBKUCHEN', 'pink', 'white'), ('CRÊPES', 'orange', 'cream'), ('SCHIESSEN', 'violet', 'yellow'), ('POMMES', 'yellow', 'red')]


def stalls(f, rows):
    c, e = f.group('Stalls', 0, 0)
    kinds = []
    for i, (word, a, b) in enumerate(STALLS):
        s, w = Part('Stall ' + word.lower()), 3.4
        s.box(b, -w, w, -1.6, -1.45, 0, 3.0)
        for sx in (-1, 1):
            s.box(a, *sorted((sx * w, sx * (w - .15))), -1.6, 1.4, 0, 3.0)
        for k in range(8):  # pitched canvas roof
            x0, x1 = -w - .1 + (2 * w + .2) * k / 8, -w - .1 + (2 * w + .2) * (k + 1) / 8
            for y0, y1 in ((-1.85, -.1), (1.5, -.1)):
                s.poly(a if k % 2 else b, [(x0, y0, 2.95), (x1, y0, 2.95), (x1, y1, 3.75), (x0, y1, 3.75)])
        s.box(a, -w, w, 1.2, 1.5, 0, 1.05)
        s.box('wood', -w, w, 1.0, 1.75, 1.05, 1.13)
        s.box('warm', -w + .3, w - .3, -1.44, -1.40, 1.3, 2.7)
        for k in range(10):  # goods on the shelf
            s.ball(('red', 'yellow', 'green', 'orange', 'pink')[(k + i) % 5], (-w + .7 + k * .62, -.9, 1.5 + .35 * (k % 2)), .24, 6, 4)
        s.box(a, -w - .1, w + .1, 1.5, 1.66, 3.0, 4.2)
        s.text('warm', word, .85, lambda p, q: (-p, 1.69, 3.58 + q))
        # the back is what the tram passes: lettering and lights there as well
        s.box(a, -w - .1, w + .1, -1.74, -1.60, 1.55, 2.75)
        s.text('white', word, .80, lambda p, q: (p, -1.77, 2.13 + q))
        for k in range(15):
            s.bulb('warm', (-w + 2 * w * k / 14, -1.88, 2.93), .07)
        for k in range(12):
            x0 = -w + 2 * w * k / 12
            s.poly(a if k % 2 else b, [(x0, 1.5, 3.0), (x0 + 2 * w / 12, 1.5, 3.0), (x0 + 2 * w / 12, 2.9, 2.35), (x0, 2.9, 2.35)])
        for k in range(15):
            s.bulb('warm', (-w + 2 * w * k / 14, 1.72, 3.05), .07)
            s.bulb('warm', (-w + 2 * w * k / 14, 1.72, 4.16), .07)
        kinds.append(s.mesh())
    i = 0
    for y, x0, x1, step, turn, gaps in rows:
        x = x0
        while x <= x1:
            if not any(a < x < b for a, b in gaps):
                f.put((c, e), kinds[i % len(kinds)], (x, y, 0), (0, 0, turn))
                i += 1
            x += step


def lights(f, y, x0, x1, step=24, w=5.5):
    "strings of bulbs zigzag above an avenue"
    g = f.group(f'Light strings {abs(int(y))}', 0, y)
    s = Part('Light strings')
    n = int((x1 - x0) / step)
    for i in range(n + 1):
        for k in (-1, 1):
            p = (x0 + i * step, k * w)
            s.beam('dark', (*p, 0), (*p, 6.2), .12)
            s.bulb('cold', (*p, 6.35), .22)
        if i < n:
            for a, b in ((-1, 1), (1, -1), (-1, -1), (1, 1)):
                A, B = V((x0 + i * step, a * w, 6.1)), V((x0 + (i + 1) * step, b * w, 6.1))
                q = [A.lerp(B, t / 14) - V((0, 0, 1.3 * (1 - (t / 7 - 1) ** 2))) for t in range(15)]
                for j, (u, v) in enumerate(zip(q, q[1:])):
                    s.solid('black', [u, u + V((0, 0, .03)), v + V((0, 0, .03)), v], [(0, 1, 2, 3)])
                    s.bulb(('warm', 'warm', 'redlight', 'warm', 'greenlight')[j % 5], v - V((0, 0, .08)), .085)
    f.put(g, s)


def gate(f, x, y):
    g = f.group('Entrance gate', x, y)
    s = Part('Entrance gate')
    for sx in (-1, 1):
        s.box('yellow', sx * 8 - 1.2, sx * 8 + 1.2, -1.2, 1.2, 0, 7.2)
        s.box('black', sx * 8 - 1.25, sx * 8 + 1.25, -1.25, 1.25, 2.4, 2.9)
        s.box('black', sx * 8 - 1.25, sx * 8 + 1.25, -1.25, 1.25, 4.6, 5.1)
        s.lathe('red', [(2.0, 7.2), (0, 10.2)], 8, (sx * 8, 0, 0), ['red', 'white'])
        s.beam('steel', (sx * 8, 0, 10), (sx * 8, 0, 12.6), .1)
        s.poly('black', [(sx * 8, 0, 12.6), (sx * 8 + 1.9, .2, 12.5), (sx * 8 + 1.9, .2, 11.9), (sx * 8, 0, 12.0)])
        s.poly('yellow', [(sx * 8, 0, 12.0), (sx * 8 + 1.9, .2, 11.9), (sx * 8 + 1.9, .2, 11.3), (sx * 8, 0, 11.4)])
    s.box('red', -7, 7, -.35, .35, 5.2, 8.0)
    for sy in (-1, 1):
        for k in range(29):
            s.bulb('warm', (-7 + k * .5, sy * .42, 5.25), .09)
            s.bulb('warm', (-7 + k * .5, sy * .42, 7.95), .09)
    f.put(g, s)
    for name, top, bottom in (('Gate sign Volksfest', 'CANNSTATTER', 'VOLKSFEST'), ('Gate sign spring', 'STUTTGARTER', 'FRÜHLINGSFEST')):
        t = Part(name)
        for sy in (-1, 1):
            t.text('warm', top, .95, lambda a, b, sy=sy: (-sy * a, sy * .40, 7.15 + b))
            t.text('warm', bottom, 1.15, lambda a, b, sy=sy: (-sy * a, sy * .40, 6.05 + b))
        o = f.put(g, t)
        o['shown'] = 'autumn' if 'Volksfest' in name else 'spring'
        o.hide_viewport = o.hide_render = 'spring' in name


def surroundings(stage, f):
    "asphalt and track for the pictures; the app draws its own"
    c = stage.collection('Presentation only · ground')
    s = Part('Ground')
    s.box('dark', -700, 500, -420, 260, -.4, -.02)
    for y in (1.6, 4.9):
        for k in (-.72, .72):
            s.box('steel', -500, 400, y + k - .035, y + k + .035, -.02, .13)
    o = bpy.data.objects.new('Ground', s.mesh())
    o.rotation_euler.z = HEADING
    c.objects.link(o)


def world(x, y, z):
    c, s = math.cos(HEADING), math.sin(HEADING)
    return (x * c - y * s, x * s + y * c, z)


if __name__ in ('__main__', 'egg'):
    with Stage('Wasen fairground') as stage:
        f = Fair(stage)
        gate(f, 22, -20)
        carousel(f, -20, -58)
        ferris_wheel(f, -70, -72)
        chairoplane(f, -122, -62)
        drop_tower(f, -165, -70)
        fruit_column(f, -205, -66)
        swing_ship(f, -245, -62)
        dodgems(f, -292, -64)
        ghost_train(f, -340, -64)
        coaster(f, 82, -76)
        beer_tent(f, -62, -138, 'A', 'blue')
        beer_tent(f, -150, -138, 'B', 'red')
        beer_tent(f, -238, -138, 'C', 'green')
        stalls(f, [(-26, -365, 0, 9.6, math.pi, [(-300, -285), (-215, -196), (-130, -112), (-80, -58)]), (-26, 48, 125, 9.6, math.pi, []), (-90, -350, -100, 10.4, 0, [(-215, -195), (-180, -150)]), (-90, -44, 14, 10.4, 0, [])])
        lights(f, -40, -372, 132)
        lights(f, -104, -350, 34)
        surroundings(stage, f)
        views = [('fair 1 from the tram', (40, 6, 3.0), (-60, -45, 11), 26), ('fair 2 overview', (95, 120, 85), (-105, -70, 4), 30), ('fair 3 avenue', (8, -38, 2.2), (-90, -48, 9), 24), ('fair 4 tents', (-105, -96, 2.4), (-160, -128, 6), 24), ('fair 5 coaster', (20, 4, 6), (80, -70, 10), 30), ('fair 6 west end', (-150, -34, 3), (-260, -62, 9), 26),
                 ('fair 7 whole coaster', (60, -160, 26), (82, -76, 9), 26), ('fair 8 rides close', (-190, -36, 4), (-250, -62, 6), 32), ('fair 9 chairoplane', (-104, -36, 3), (-122, -62, 9), 26)]
        stage.studio([(n, world(*a), world(*b), l) for n, a, b, l in views], sky=(.16, .22, .42), strength=.55, sun=(.7, (math.radians(72), 0, math.radians(140))), samples=24)
        print('triangles', triangles(stage.scene), 'objects', len(stage.scene.objects))

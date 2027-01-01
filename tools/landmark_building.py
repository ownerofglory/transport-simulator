"""Helpers shared by the landmark building scripts: flat materials, batched faces, prisms and the preview stage.

Corners run counter-clockwise as seen from outside.
"""
import bpy
import math
from pathlib import Path
from mathutils import Vector as V
from mathutils.geometry import tessellate_polygon

ROOT = Path(__file__).resolve().parents[1]
batches = {}


def start(name):
    batches.clear()
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.name = name
    else:  # an open Blender keeps its own scene and gets the building in a new one
        bpy.context.window.scene = bpy.data.scenes.new(name)


def mat(name, color, rough=.8, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1)
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    return m


def face(group, material, *pts, smooth=False):
    vs, fs, sm = batches.setdefault((group, material), ([], [], []))
    base = len(vs)
    vs.extend(tuple(p) for p in pts)
    fs.append(tuple(range(base, base + len(pts))))
    sm.append(smooth)


def grid(group, material, rows, smooth=True, flip=False):
    "surface through rows of points; triangles, so that a flipped copy bends along the same diagonals"
    vs, fs, sm = batches.setdefault((group, material), ([], [], []))
    base, n = len(vs), len(rows[0])
    vs.extend(tuple(p) for row in rows for p in row)
    for i in range(len(rows) - 1):
        for j in range(n - 1):
            a = base + i * n + j
            for t in ((a, a + 1, a + n + 1), (a, a + n + 1, a + n)):
                fs.append(t[::-1] if flip else t)
                sm.append(smooth)


def beam(group, material, a, b, w, d=None):
    a, b = V(a), V(b)
    axis = (b - a).normalized()
    side = axis.cross(V((0, 0, 1)) if abs(axis.z) < .95 else V((1, 0, 0))).normalized() * w / 2
    up = axis.cross(side).normalized() * (d or w) / 2
    c = [p + s * side + t * up for p in (a, b) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        face(group, material, *(c[i] for i in f))


def turned(poly):
    "counter-clockwise outline without the repeated last point"
    poly = [tuple(p) for p in poly]
    if poly[0] == poly[-1]:
        poly = poly[:-1]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))
    return poly if area > 0 else poly[::-1]


def flat(group, material, poly, z, holes=()):
    rings = [poly, *holes]
    pts = [p for r in rings for p in r]
    for t in tessellate_polygon([[V((*p, 0)) for p in r] for r in rings]):
        a, b, c = (V(pts[i]) for i in t)
        t = t if (b - a).cross(c - a) > 0 else t[::-1]
        face(group, material, *[(*pts[i], z) for i in t])


class Wall:
    "local façade frame: u along the wall, z up, o outwards"

    def __init__(self, group, a, b):
        a, b = V(a), V(b)
        self.g, self.a, self.L = group, a, (b - a).length
        self.d = (b - a) / self.L
        self.n = V((self.d.y, -self.d.x))

    def p(self, u, z, o=0):
        q = self.a + self.d * u + self.n * o
        return (q.x, q.y, z)

    def face(self, m, u0, u1, z0, z1, o=0):
        face(self.g, m, self.p(u0, z0, o), self.p(u1, z0, o), self.p(u1, z1, o), self.p(u0, z1, o))

    def shelf(self, m, u0, u1, z, o0, o1, up=False):
        c = (self.p(u0, z, o0), self.p(u1, z, o0), self.p(u1, z, o1), self.p(u0, z, o1))
        face(self.g, m, *(c[::-1] if up else c))

    def box(self, m, u0, u1, z0, z1, o0, o1):
        self.face(m, u0, u1, z0, z1, o1)
        self.shelf(m, u0, u1, z0, o0, o1)
        self.shelf(m, u0, u1, z1, o0, o1, up=True)
        end = lambda u: (self.p(u, z0, o0), self.p(u, z0, o1), self.p(u, z1, o1), self.p(u, z1, o0))
        face(self.g, m, *end(u0))
        face(self.g, m, *end(u1)[::-1])
        face(self.g, m, self.p(u1, z0, o0), self.p(u0, z0, o0), self.p(u0, z1, o0), self.p(u1, z1, o0))


def walls(group, poly):
    return [Wall(group, a, b) for a, b in zip(poly, poly[1:] + poly[:1]) if math.dist(a, b) > .05]


def plinth(group, material, poly, depth):
    "foundation below the ground line, for sites that slope"
    for w in walls(group, poly):
        w.face(material, 0, w.L, -depth, 0)


def outward(group, material, centre, *pts):
    "face turned away from the middle of a convex part"
    pts = [V(p) for p in pts]
    n = (pts[1] - pts[0]).cross(pts[2] - pts[1])
    face(group, material, *(pts if n.dot(sum(pts, V((0, 0, 0))) / len(pts) - V(centre)) > 0 else pts[::-1]))


def turning(group, material, x, y, profile, n=16, smooth=True):
    "upright turned shape from (radius, z) steps, bottom to top: columns, domes, finials"
    ring = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)) for k in range(n + 1)]
    grid(group, material, [[(x + c * r, y + s * r, z) for c, s in ring] for r, z in profile], smooth)


def hip(group, material, poly, z0, z1, inset=None, bar=None, bars=1.2):
    "hipped roof over a rectangle, or a tent roof over a square; bar draws glazing bars; returns the ridge"
    q = [V((*p, z0)) for p in turned(poly)]
    if (q[1] - q[0]).length < (q[2] - q[1]).length:
        q = q[1:] + q[:1]
    long, wide = (q[1] - q[0]).length, (q[2] - q[1]).length
    inset = min(wide / 2 if inset is None else inset, long / 2 - .01)
    d, up = (q[1] - q[0]) / long, V((0, 0, z1 - z0))
    r0, r1 = (q[0] + q[3]) / 2 + d * inset + up, (q[1] + q[2]) / 2 - d * inset + up
    for f in ((q[0], q[1], r1, r0), (q[2], q[3], r0, r1), (q[1], q[2], r1), (q[3], q[0], r0)):
        face(group, material, *f)
        if bar:
            a, b, c, e = f[0], f[1], f[2], f[-1]
            n = max(2, round((b - a).length / bars))
            for k in range(n + 1):
                t = k / n
                foot = a.lerp(b, t)
                head = c.copy() if len(f) == 3 else e.lerp(c, min(max((t * long - inset) / max(long - 2 * inset, .02), 0), 1))
                if len(f) == 4 and not inset <= t * long <= long - inset:  # short bars end on the hip
                    s = t * long / inset if t * long < inset else (long - t * long) / inset
                    head = foot.lerp(foot + (e - a) - d * (e - a).dot(d), s)
                if (head - foot).length > .2:
                    beam(group, bar, foot, head, .07)
    return r0, r1


def gabled(group, wall, roof, corners, z0, z1, over=.4, ends=.35, lip=.22, base=0, edge=None):
    """walls and gable roof over a rectangle a, b, c, d; the gables stand on a-b and c-d.

    over and ends let the roof project beyond eaves and gables; returns the walls a-b, b-c, c-d, d-a"""
    a, b, c, d = (V(p) for p in corners)
    ws = [Wall(group, p, q) for p, q in ((a, b), (b, c), (c, d), (d, a))]
    for i, w in enumerate(ws):
        w.face(wall, 0, w.L, base, z0)
        if i % 2 == 0:
            face(group, wall, w.p(0, z0), w.p(w.L, z0), w.p(w.L / 2, z1))
    fall = (z1 - z0) / (ws[0].L / 2) * over
    for w, r0, r1 in ((ws[1], (a + b) / 2, (c + d) / 2), (ws[3], (c + d) / 2, (a + b) / 2)):
        r0, r1 = r0 - w.d * ends, r1 + w.d * ends
        low = w.p(-ends, z0 - fall, over), w.p(w.L + ends, z0 - fall, over)
        top = [*low, (r1.x, r1.y, z1), (r0.x, r0.y, z1)]
        under = [(x, y, z - lip) for x, y, z in top]
        face(group, roof, *top)
        if over or ends:
            face(group, edge or roof, *under[::-1])
            for i in (0, 1, 3):
                j = (i + 1) % 4
                face(group, edge or roof, under[i], under[j], top[j], top[i])
    return ws


def disc(wall, material, u, z, r, o, n=12):
    "round opening or plate on a wall"
    face(wall.g, material, *[wall.p(u + r * math.cos(2 * math.pi * k / n), z + r * math.sin(2 * math.pi * k / n), o) for k in range(n)])


def low_arch(wall, material, u, half, z0, spring, rise, o, n=6):
    "opening under a segmental arch"
    r = (half * half + rise * rise) / (2 * rise)
    top = [(half * (1 - 2 * k / n)) for k in range(n + 1)]
    face(wall.g, material, wall.p(u - half, z0, o), wall.p(u + half, z0, o),
         *[wall.p(u + x, spring + rise - r + math.sqrt(r * r - x * x), o) for x in top])


def arch(wall, material, u, half, z0, spring, o, n=10, bulge=1.0):
    "arched opening as one face; bulge above 1 gives a horseshoe arch"
    r = half * bulge
    dip = math.asin(min(1, math.sqrt(max(0, 1 - 1 / bulge ** 2))))
    pts = [wall.p(u - half, z0, o), wall.p(u + half, z0, o)]
    for k in range(n + 1):
        a = -dip + (math.pi + 2 * dip) * k / n
        pts.append(wall.p(u + r * math.cos(a), spring + r * math.sin(dip) + r * math.sin(a), o))
    face(wall.g, material, *pts)


def arcade(wall, material, centres, half, z0, spring, top, o, u0, u1, n=10, thick=0):
    "wall from u0 to u1 with round-arched openings; thick adds the reveals behind it"
    left = u0
    for u in centres:
        wall.face(material, left, u - half, z0, top, o)
        ring = [(u - half * math.cos(math.pi * k / n), spring + half * math.sin(math.pi * k / n)) for k in range(n + 1)]
        for (a, za), (b, zb) in zip(ring, ring[1:]):
            face(wall.g, material, wall.p(a, za, o), wall.p(b, zb, o), wall.p(b, top, o), wall.p(a, top, o))
            if thick:
                face(wall.g, material, wall.p(a, za, o - thick), wall.p(b, zb, o - thick), wall.p(b, zb, o), wall.p(a, za, o))
        if thick:
            for x, s in ((u - half, 1), (u + half, -1)):
                q = (wall.p(x, z0, o), wall.p(x, z0, o - thick), wall.p(x, spring, o - thick), wall.p(x, spring, o))
                face(wall.g, material, *q[::s])
        left = u + half
    wall.face(material, left, u1, z0, top, o)


def letters(group, material, text, size, place, spacing=1.0, vertical=False):
    "flat lettering; place(x, y) returns the 3D position of a point of the text, centred at 0, 0"
    curve = bpy.data.curves.new(text, 'FONT')
    curve.body, curve.size, curve.space_character = text, size, spacing
    curve.align_x, curve.align_y, curve.resolution_u = 'CENTER', 'CENTER', 3
    ob = bpy.data.objects.new(text, curve)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for f in mesh.polygons:
        pts = [mesh.vertices[i].co for i in f.vertices]
        face(group, material, *[place(-p.y, p.x) if vertical else place(p.x, p.y) for p in pts])
    bpy.data.objects.remove(ob)


def settle(xs, ys, rows, depth=.6):
    """End foundations just below the ground; heights come in rows from the first y to the last.

    The app's base ground hides nothing behind it, so a deeper foundation would show in full."""
    def ground(x, y):
        i = min(max((x - xs[0]) / (xs[1] - xs[0]), 0), len(xs) - 1.001)
        j = min(max((y - ys[0]) / (ys[1] - ys[0]), 0), len(ys) - 1.001)
        a, b, u, v = int(i), int(j), i % 1, j % 1
        return ((rows[b][a] * (1 - u) + rows[b][a + 1] * u) * (1 - v) + (rows[b + 1][a] * (1 - u) + rows[b + 1][a + 1] * u) * v)
    columns = {}
    for vs, _, _ in batches.values():
        for x, y, z in vs:
            columns.setdefault((round(x, 2), round(y, 2)), []).append(z)
    for vs, _, _ in batches.values():
        for k, (x, y, z) in enumerate(vs):
            level = ground(x, y)
            if z < level - 2:  # stay below the next corner above, where the ground covers the plinth
                above = min((h for h in columns[round(x, 2), round(y, 2)] if h > z + .3), default=level)
                vs[k] = (x, y, max(z, min(level - depth, above - .3)))


def pick(*keys):
    "stable pseudo-random number, so every build looks the same"
    v = math.sin(sum(k * f for k, f in zip(keys, (12.9898, 78.233, 37.719, 4.581)))) * 43758.5453
    return v - math.floor(v)


def masonry(w, stones, u0, u1, z0, z1, top=None, course=.62, seed=1, shares=(.42, .68, .88)):
    "coursed masonry in four kinds of stone; top(u) cuts the wall off along a gable"
    top = top or (lambda u: z1)
    n = max(1, round((z1 - z0) / course))
    h = (z1 - z0) / n
    for i in range(n):
        a, z, k = u0, z0 + i * h, 0
        while a < u1 - .01:
            b = a + 1.0 + 1.5 * pick(i, k, seed)
            if u1 - b < .6:
                b = u1
            r = pick(i, k, seed, 7)
            m = stones[sum(r >= share for share in shares)]
            cuts = [a, *([(u0 + u1) / 2] if a < (u0 + u1) / 2 < b else []), b]
            for p, q in zip(cuts[:], cuts[1:]):                    # where the gable crosses the course
                for level in (z, z + h):
                    if (top(p) - level) * (top(q) - level) < 0:
                        cuts.append(p + (q - p) * (level - top(p)) / (top(q) - top(p)))
            cuts = [u for u in sorted(cuts) if top(u) > z - 1e-6]
            if len(cuts) > 1:
                upper = [w.p(u, min(z + h, top(u))) for u in reversed(cuts) if top(u) > z + 1e-6]
                if upper:
                    face(w.g, m, w.p(cuts[0], z), w.p(cuts[-1], z), *upper)
            a, k = b, k + 1


def lancet(w, m, u, half, z0, spring, o):
    "pointed arch as one face, struck from the opposite springing points"
    r = 2 * half
    right = [(u - half + r * math.cos(a), spring + r * math.sin(a)) for a in (math.pi / 3 * k / 5 for k in range(6))]
    face(w.g, m, w.p(u - half, z0, o), w.p(u + half, z0, o), *[w.p(a, b, o) for a, b in right], *[w.p(2 * u - a, b, o) for a, b in right[-2::-1]])


def pointed(w, glass, stone, bar, u, half, z0, spring, lights=3, frame=.22):
    "pointed window with stone frame, mullions and simple tracery"
    lancet(w, stone, u, half + frame, z0 - frame, spring, .05)
    lancet(w, glass, u, half, z0, spring, .08)
    for k in range(1, lights):
        a = u - half + 2 * half * k / lights
        w.box(stone, a - .05, a + .05, z0, spring + half * .75, .08, .15)
    for z in [z0 + (spring - z0) * k / 4 for k in (1, 2, 3)]:
        w.box(bar, u - half, u + half, z - .02, z + .02, .08, .11)
    w.box(stone, u - half, u + half, spring - .05, spring + .06, .08, .15)
    c = [w.p(u + .42 * half * math.cos(a), spring + half * .85 + .42 * half * math.sin(a), .16) for a in (math.pi * k / 6 for k in range(12))]
    for a, b in zip(c, c[1:] + c[:1]):
        beam(w.g, stone, a, b, .08)


def finish(file, origin, source, cameras, ground=(.30, .29, .27), sun=(48, -32), relief=None, extras=None):
    "relief: x values, y values and rows of ground heights, for a preview on a sloping site; extras adds objects to the collections"
    scene, collections = bpy.context.scene, {}
    for (group, material), (vs, fs, sm) in batches.items():
        collection = collections.get(group)
        if not collection:
            collection = collections[group] = bpy.data.collections.new(group)
            scene.collection.children.link(collection)
        mesh = bpy.data.meshes.new(material.name)
        mesh.from_pydata(vs, [], fs)
        mesh.materials.append(material)
        mesh.polygons.foreach_set('use_smooth', sm)
        collection.objects.link(bpy.data.objects.new(group + ' · ' + material.name, mesh))
    if extras:
        extras(collections)
    meshes = [o.data for o in scene.objects if o.type == 'MESH']
    print('TRIS', sum(len(p.vertices) - 2 for m in meshes for p in m.polygons), 'top', round(max(v.co.z for m in meshes for v in m.vertices), 1))
    scene['origin'], scene['source'] = origin, source
    stage = bpy.data.collections.new('Presentation only')
    scene.collection.children.link(stage)
    mesh = bpy.data.meshes.new('Ground')
    mesh.from_pydata([(-1500, -1500, -.05), (1500, -1500, -.05), (1500, 1500, -.05), (-1500, 1500, -.05)], [], [(0, 1, 2, 3)])
    if relief:
        xs, ys, rows = relief
        n = len(xs)
        mesh = bpy.data.meshes.new('Relief')
        mesh.from_pydata([(x, y, z) for y, row in zip(ys, rows) for x, z in zip(xs, row)], [],
                         [(j * n + i, j * n + i + 1, j * n + i + 1 + n, j * n + i + n)[::1 if ys[1] > ys[0] else -1]
                          for j in range(len(ys) - 1) for i in range(n - 1)])
    mesh.materials.append(mat('Presentation ground', ground, .95))
    stage.objects.link(bpy.data.objects.new('Ground', mesh))
    for name, loc, target, lens in cameras:
        data = bpy.data.cameras.new(name)
        data.lens, data.clip_end = lens, 3000
        cam = bpy.data.objects.new(name, data)
        cam.location = loc
        cam.rotation_euler = (V(target) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
        stage.objects.link(cam)
        scene.camera = scene.camera or cam
    light = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
    light.data.energy, light.data.angle = 3.4, .01
    light.rotation_euler = (math.radians(sun[0]), 0, math.radians(sun[1]))
    stage.objects.link(light)
    scene.world = bpy.data.worlds.new('Sky')
    scene.world.use_nodes = True
    background = next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')
    background.inputs['Color'].default_value = (.36, .55, .85, 1)
    background.inputs['Strength'].default_value = .75
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 24
    scene.view_settings.view_transform = 'AgX'
    if not bpy.app.background:
        return
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / f'blender/buildings/{file}.blend'), compress=True)

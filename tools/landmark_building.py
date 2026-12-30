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


def pick(*keys):
    "stable pseudo-random number, so every build looks the same"
    v = math.sin(sum(k * f for k, f in zip(keys, (12.9898, 78.233, 37.719, 4.581)))) * 43758.5453
    return v - math.floor(v)


def finish(file, origin, source, cameras, ground=(.30, .29, .27), sun=(48, -32), relief=None):
    "relief: x values, y values and rows of ground heights, for a preview on a sloping site"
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
    meshes = [o.data for o in scene.objects if o.type == 'MESH']
    print('TRIS', sum(len(p.vertices) - 2 for m in meshes for p in m.polygons), 'top', round(max(v.co.z for m in meshes for v in m.vertices), 1))
    scene['origin'], scene['source'] = origin, source
    stage = bpy.data.collections.new('Presentation only')
    scene.collection.children.link(stage)
    mesh = bpy.data.meshes.new('Ground')
    mesh.from_pydata([(-900, -900, -.05), (900, -900, -.05), (900, 900, -.05), (-900, 900, -.05)], [], [(0, 1, 2, 3)])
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

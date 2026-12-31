"""Build the reusable bus stop parts and export them as one GLB.

Run: Blender -b --factory-startup --python tools/build-bus-stop-kit.py

Parts are drawn with x pointing away from the road, y in the direction of travel and z up, in metres.
Each part becomes one node; its vertex colours keep it down to a few materials, so the app can instance it.
"""
import gzip
import math
import random
import tempfile
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'Bus stop kit'

DARK, STEEL, ZINC = (.035, .042, .046), (.30, .32, .33), (.45, .47, .48)
YELLOW, GREEN, WHITE, BLACK = (.95, .70, .0), (.0, .22, .07), (.82, .83, .80), (.008, .009, .010)
WOOD, WOOD_DARK, TILE, PLASTER = (.30, .165, .075), (.13, .075, .04), (.27, .075, .04), (.62, .57, .46)
KERB, PAVING, TACTILE, CONCRETE = (.34, .34, .32), (.17, .17, .165), (.58, .58, .55), (.26, .26, .25)


def material(name, rough, metal=0., alpha=1., glow=0.):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Alpha'].default_value = alpha
    if glow:
        bsdf.inputs['Emission Color'].default_value = (1, .93, .78, 1)
        bsdf.inputs['Emission Strength'].default_value = glow
    if alpha == 1:
        color = nodes.new('ShaderNodeVertexColor')
        color.layer_name = 'Color'
        links.new(color.outputs['Color'], bsdf.inputs['Base Color'])
    else:
        bsdf.inputs['Base Color'].default_value = (.62, .76, .78, 1)
        m.surface_render_method = 'BLENDED'
    return m


MATT, METAL = material('Matt', .85), material('Metal', .42, .5)
GLASS, LIGHT = material('Glass', .08, 0, .26), material('Light', .5, 0, 1, 2)


class Part:
    def __init__(self, name):
        self.name, self.vertices, self.faces = name, [], []

    def add(self, points, faces, color, mat=MATT):
        base = len(self.vertices)
        self.vertices += [Vector(p) for p in points]
        self.faces += [([base + i for i in f], color, mat) for f in faces]
        return self

    def box(self, x0, x1, y0, y1, z0, z1, color, mat=MATT):
        points = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        return self.add(points, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], color, mat)

    def tube(self, a, b, r, color, mat=METAL, n=10, r2=None):
        a, b = Vector(a), Vector(b)
        axis = (b - a).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        ring = lambda p, q: [p + (u * math.cos(t) + v * math.sin(t)) * q for t in (2 * math.pi * i / n for i in range(n))]
        sides = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        return self.add(ring(a, r) + ring(b, r2 or r), sides + [tuple(reversed(range(n))), tuple(range(n, 2 * n))], color, mat)

    def pane(self, x0, x1, y0, y1, z0, z1):
        return self.box(x0, x1, y0, y1, z0, z1, WHITE, GLASS)

    def text(self, body, size, matrix, color, depth=.006):
        curve = bpy.data.curves.new('text', 'FONT')
        curve.body, curve.size, curve.extrude = body, size, depth
        curve.align_x, curve.align_y, curve.resolution_u = 'CENTER', 'CENTER', 3
        holder = bpy.data.objects.new('text', curve)
        mesh = holder.to_mesh()
        self.add([matrix @ v.co for v in mesh.vertices], [tuple(p.vertices) for p in mesh.polygons], color)
        holder.to_mesh_clear()
        bpy.data.objects.remove(holder)
        return self

    def finish(self):
        # glTF turns y into -z, while the app looks along +z with the road towards +x.
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata([(-v.x, -v.y, v.z) for v in self.vertices], [], [f for f, _, _ in self.faces])
        materials = []
        for _, _, mat in self.faces:
            if mat not in materials:
                materials.append(mat)
                mesh.materials.append(mat)
        colors = mesh.color_attributes.new(name='Color', type='BYTE_COLOR', domain='CORNER')
        for polygon, (_, color, mat) in zip(mesh.polygons, self.faces):
            polygon.material_index = materials.index(mat)
            for i in polygon.loop_indices:
                colors.data[i].color = (*color, 1)
        mesh.validate()
        obj = bpy.data.objects.new(self.name, mesh)
        scene.collection.objects.link(obj)
        return obj


def shade(color, amount):
    return tuple(min(1, c * amount) for c in color)


def mast():
    p = Part('mast')
    p.tube((0, 0, -.05), (0, 0, 3.02), .038, ZINC).tube((0, 0, -.02), (0, 0, .05), .09, STEEL)
    # Traffic sign 224: a green H on a yellow disc with a green ring, readable from both directions.
    p.tube((0, -.052, 2.72), (0, .052, 2.72), .225, GREEN, MATT, 32)
    p.tube((0, -.060, 2.72), (0, .060, 2.72), .185, YELLOW, MATT, 32)
    for facing in (0, math.pi):
        turn = Matrix.Translation((0, 0, 2.715)) @ Matrix.Rotation(facing, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X')
        p.text('H', .33, turn @ Matrix.Translation((0, 0, .062)), GREEN)
    p.box(-.31, .31, -.045, .045, 2.09, 2.41, DARK, METAL)
    p.box(-.045, .045, -.045, .045, .82, 1.66, ZINC, METAL)
    p.box(.04, .09, -.27, .27, .9, 1.6, ZINC, METAL).box(.088, .094, -.24, .24, .93, 1.57, WHITE)
    for i in range(9):
        p.box(.094, .097, -.21, .21, 1.02 + i * .05, 1.035 + i * .05, STEEL)
    return p.box(.094, .097, -.21, .21, 1.49, 1.54, YELLOW)


def glass_shelter(name, bays, bay=1.42, depth=1.55, barrel=False):
    """Back wall at x=0, open towards the road at negative x."""
    p = Part(name)
    half = bays * bay / 2
    for i in range(bays + 1):
        y = -half + i * bay
        p.box(-.04, .04, y - .035, y + .035, 0, 2.42, DARK, METAL)
        if i < bays:
            p.pane(-.008, .008, y + .05, y + bay - .05, .22, 2.12)
            for z in (.18, 1.1, 2.14):
                p.box(-.022, .022, y + .035, y + bay - .035, z - .02, z + .02, DARK, METAL)
    for y in (-half, half):
        p.box(-depth + .25, -depth + .32, y - .035, y + .035, 0, 2.42, DARK, METAL)
        p.pane(-depth + .36, -.07, y - .008, y + .008, .22, 2.12)
        for z in (.18, 2.14):
            p.box(-depth + .3, -.03, y - .022, y + .022, z - .02, z + .02, DARK, METAL)
    if barrel:
        count = 8
        arc = [(-depth / 2 - .02 + (depth / 2 + .12) * math.cos(t), 2.40 + .34 * math.sin(t)) for t in (math.pi * i / count for i in range(count + 1))]
        for (x0, z0), (x1, z1) in zip(arc, arc[1:]):
            p.add([(x0, -half - .15, z0), (x1, -half - .15, z1), (x1, half + .15, z1), (x0, half + .15, z0)], [(0, 1, 2, 3), (3, 2, 1, 0)], WHITE, GLASS)
        for y in [-half - .15] + [-half + i * bay for i in range(1, bays)] + [half + .15]:
            for (x0, z0), (x1, z1) in zip(arc, arc[1:]):
                p.tube((x0, y, z0), (x1, y, z1), .024, DARK, n=6)
        for x in (arc[0][0], arc[-1][0]):
            p.box(x - .04, x + .04, -half - .18, half + .18, 2.36, 2.46, DARK, METAL)
    else:
        p.box(-depth - .1, .12, -half - .16, half + .16, 2.42, 2.54, DARK, METAL)
        p.box(-depth - .115, .135, -half - .175, half + .175, 2.46, 2.57, ZINC, METAL)
        for i in range(bays):
            y = -half + (i + .5) * bay
            p.box(-depth * .62, -depth * .38, y - .45, y + .45, 2.405, 2.425, WHITE, LIGHT)
    return p


def timber_shelter():
    """Village shelter of dark boards under a tiled gable roof."""
    p = Part('shelter-timber')
    rnd, half, depth = random.Random(7), 1.6, 1.75
    p.box(-depth, .06, -half - .06, half + .06, -.1, .05, CONCRETE)
    boards = 22
    for i in range(boards):
        y = -half + 2 * half * i / boards
        p.box(-.02, .025, y + .004, y + 2 * half / boards - .004, .05, 2.06, shade(WOOD_DARK, rnd.uniform(.8, 1.35)))
    for y in (-half, half):
        for i in range(11):
            x = -depth + .1 + (depth - .1) * i / 11
            window = 3 <= i <= 7
            for z0, z1 in (((.05, 1.0), (1.72, 2.06)) if window else ((.05, 2.06),)):
                p.box(x + .004, x + (depth - .1) / 11 - .004, y - .022, y + .022, z0, z1, shade(WOOD_DARK, rnd.uniform(.8, 1.35)))
        p.pane(-depth * .73, -depth * .27, y - .006, y + .006, 1.0, 1.72)
        for x in (-depth + .06, -.04):
            p.box(x - .06, x + .06, y - .06, y + .06, .05, 2.12, WOOD)
        p.add([(-depth - .02, y, 2.1), (.05, y, 2.1), (-depth / 2, y, 2.72)], [(0, 1, 2), (2, 1, 0)], WOOD)
    p.box(-depth, -depth + .12, -half, half, 2.0, 2.14, WOOD).box(-.08, .04, -half, half, 2.0, 2.14, WOOD)
    ridge, rows = -depth / 2, 7
    for side, eave in ((-1, -depth - .3), (1, .3)):
        for i in range(rows):
            a, b = i / rows, (i + 1) / rows
            at = lambda t, lift: (eave + (ridge - eave) * t, 2.02 + .76 * t + lift)
            (x0, z0), (x1, z1) = at(a, .075), at(b, .03)
            points = [(x0, -half - .25, z0), (x1, -half - .25, z1), (x1, half + .25, z1), (x0, half + .25, z0)]
            points += [(x, y, z - .05) for x, y, z in points]
            p.add(points, [(0, 1, 2, 3), (3, 2, 1, 0), (4, 5, 6, 7), (7, 6, 5, 4), (0, 3, 7, 4), (4, 7, 3, 0), (0, 4, 5, 1), (3, 2, 6, 7)], shade(TILE, rnd.uniform(.85, 1.2)))
    return p.tube((ridge, -half - .27, 2.83), (ridge, half + .27, 2.83), .07, TILE, MATT, 8)


def solid_shelter():
    """Plastered shelter with a shallow lean-to roof."""
    p = Part('shelter-solid')
    half, depth = 1.7, 1.7
    p.box(-depth, .1, -half - .1, half + .1, -.1, .05, CONCRETE)
    p.box(-.02, .16, -half - .16, half + .16, .05, 2.2, PLASTER).box(.155, .165, -half - .165, half + .165, .05, .35, CONCRETE)
    for s in (-1, 1):
        a, b = sorted((s * half, s * (half + .16)))
        p.box(-depth, -depth * .72, a, b, .05, 2.36, PLASTER).box(-depth * .28, 0, a, b, .05, 2.2, PLASTER)
        p.box(-depth * .72, -depth * .28, a, b, .05, .95, PLASTER).box(-depth * .72, -depth * .28, a, b, 1.75, 2.25, PLASTER)
        middle = (a + b) / 2
        p.pane(-depth * .72, -depth * .28, middle - .008, middle + .008, .95, 1.75)
    p.box(-depth, -depth + .14, -half, half, 2.2, 2.38, WOOD)
    points = [(x, y, z) for x, z in ((-depth - .35, 2.42), (.4, 2.16)) for y in (-half - .4, half + .4)]
    points += [(x, y, z + .1) for x, y, z in points]
    return p.add(points, [(1, 3, 2, 0), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], shade(TILE, .8))


def bench():
    p = Part('bench')
    for y in (-.62, .62):
        p.box(-.42, -.02, y - .025, y + .025, .40, .44, DARK, METAL).box(-.24, -.18, y - .025, y + .025, 0, .42, DARK, METAL)
        p.box(-.36, -.06, y - .035, y + .035, 0, .02, DARK, METAL).box(-.05, -.01, y - .02, y + .02, .42, .86, DARK, METAL)
    for i in range(4):
        p.box(-.43 + i * .1, -.35 + i * .1, -.78, .78, .44, .475, shade(WOOD, 1 + .08 * (i % 2)))
    for z in (.60, .74):
        p.box(-.085, -.05, -.78, .78, z, z + .09, WOOD)
    return p


def bin_():
    p = Part('bin')
    p.tube((0, 0, 0), (0, 0, 1.0), .03, DARK)
    p.tube((-.2, 0, .42), (-.2, 0, .94), .17, DARK, METAL, 14, .185).tube((-.2, 0, .97), (-.2, 0, 1.03), .195, STEEL, METAL, 14, .13)
    return p.box(-.2, 0, -.02, .02, .6, .64, DARK, METAL)


def display():
    p = Part('display')
    p.tube((0, 0, -.05), (0, 0, 3.05), .05, DARK).tube((0, 0, -.02), (0, 0, .05), .11, STEEL)
    return p.box(-1.12, -.02, -.07, .07, 2.52, 2.98, BLACK, METAL)


def lamp():
    p = Part('lamp')
    p.tube((0, 0, -.05), (0, 0, 5.2), .06, ZINC, r2=.04)
    p.tube((0, 0, 5.15), (-.75, 0, 5.32), .03, ZINC)
    return p.box(-1.25, -.55, -.13, .13, 5.31, 5.38, STEEL, METAL).box(-1.2, -.62, -.1, .1, 5.295, 5.312, WHITE, LIGHT)


def advert():
    p = Part('advert')
    p.box(-1.32, 0, -.09, .09, .28, 2.2, DARK, METAL)
    for x in (-1.15, -.2):
        p.box(x - .05, x + .05, -.05, .05, -.05, .3, DARK, METAL)
    for s in (-1, 1):
        a, b = sorted((s * .088, s * .094))
        p.box(-1.24, -.08, a, b, .38, 2.1, WHITE, LIGHT).box(-1.2, -.12, *sorted((s * .094, s * .098)), .9, 2.04, (.03, .20, .36))
        p.box(-1.06, -.26, *sorted((s * .098, s * .101)), 1.25, 1.42, YELLOW).box(-1.06, -.5, *sorted((s * .098, s * .101)), 1.08, 1.15, WHITE)
    return p


def kerb(name, z0, z1):
    """One metre of boarding kerb with its paving, from the edge of the road to the back of the stop."""
    p = Part(name)
    rnd, length = random.Random(3), 1.0
    # A few millimetres of overlap close the joints on the outside of bends.
    a, b, slope = -length / 2 - .012, length / 2 + .012, lambda y: z0 + (z1 - z0) * (y + .5)

    def strip(x0, x1, y0, y1, color, lift=0.):
        points = [(x0, y0, slope(y0) + lift), (x1, y0, slope(y0) + lift), (x1, y1, slope(y1) + lift), (x0, y1, slope(y1) + lift)]
        p.add(points, [(0, 1, 2, 3)], color)

    p.add([(0, a, -.2), (0, b, -.2), (.03, b, slope(b)), (.03, a, slope(a))], [(3, 2, 1, 0), (0, 1, 2, 3)], KERB)
    strip(.03, .30, a, b, KERB)
    p.add([(x, y, z) for x in (.30, 4.1) for y, z in ((a, slope(a) - .008), (b, slope(b) - .008))], [(0, 2, 3, 1)], shade(PAVING, .62))
    columns = 11
    for i in range(columns):
        x = .305 + i * 3.79 / columns
        for j in range(5):
            y = -.5 + j * .2 + (.1 if i % 2 else 0)
            y0, y1 = max(y, -.5), min(y + .2, .5)
            strip(x + .005, x + 3.79 / columns - .005, y0 + .004, y1 - .004, shade(PAVING, rnd.uniform(.88, 1.14)))
            if y > .3 and i % 2:
                strip(x + .005, x + 3.79 / columns - .005, -.5 + .004, -.4 - .004, shade(PAVING, rnd.uniform(.88, 1.14)))
    p.add([(4.1, a, -.2), (4.1, b, -.2), (4.1, b, slope(b)), (4.1, a, slope(a))], [(0, 1, 2, 3), (3, 2, 1, 0)], KERB)
    return p


def tactile(name, x0, x1):
    p = Part(name)
    p.box(x0, x1, -.5, .5, .0, .006, TACTILE)
    count = round((x1 - x0) / .05)
    for i in range(count):
        x = x0 + (x1 - x0) * (i + .5) / count
        p.box(x - .011, x + .011, -.5, .5, .006, .012, shade(TACTILE, .82))
    return p


PARTS = [mast(), glass_shelter('shelter-glass', 3), glass_shelter('shelter-arch', 2, 1.5, 1.45, True), timber_shelter(), solid_shelter(),
         bench(), bin_(), display(), lamp(), advert(), kerb('kerb', .18, .18), kerb('kerb-start', .03, .18), kerb('kerb-end', .18, .03),
         tactile('tactile-line', .62, .92), tactile('tactile-field', .92, 3.4)]
objects = [part.finish() for part in PARTS]

out = ROOT / 'public/data/stations/bus-stop-kit.glb.gz'
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / 'kit.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True, export_lights=False,
                             export_cameras=False, export_texcoords=False, export_vertex_color='ACTIVE')
    out.write_bytes(gzip.compress(path.read_bytes(), compresslevel=9, mtime=0))
print('KIT', out.stat().st_size, {o.name: len(o.data.polygons) for o in objects})

# Lay the parts out side by side for editing; the exported parts all sit at the origin.
x = 0
for obj in objects:
    width = obj.dimensions.y
    obj.location.y = -(x + width / 2)
    x += width + 1.2
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'blender/scenery/bus-stop-kit.blend'), compress=True)

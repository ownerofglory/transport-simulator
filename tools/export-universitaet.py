"""Export the Universität S-Bahn scene as a straight, route-relative GLB.

blender -b blender/stations/stuttgart-universitaet-sbahn.blend --python tools/export-universitaet.py
"""
import gzip
import math
import random
import tempfile
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'public/data/stations/universitaet-sbahn.glb.gz'
source = bpy.context.scene
assert source.name == 'Universität · S-Bahn'

# The scene is modelled on its real curve. The app bends stations along each route itself.
RADIUS = source['curve_radius_m']
# Matches undergroundHallHalfLengthM: 210 m platforms plus 6 m to each tunnel mouth.
HALL, MODELLED_BORE = 111, 150
SMALL_PRINT = .055
# The rotunda and its street stairs stand far above anything visible from the tracks.
SKIPPED_COLLECTIONS = ('06', '07', '08')
PLAZA_LEVEL, WELL_HALF_WIDTH, PORTAL_WALL, LINTEL = 18.96, 3.2, 89.65, 19.98

RUNNING_WAY = ('Gleis ', 'Concrete sleepers', 'Rail fastenings', 'Rail web', 'Polished rail heads', 'Ballast stones')
# Keep one face group in N: (faces per item, N).
THINNED = {'Ballast stones': (4, 4), 'Rail fastenings': (6, 2)}
VERTEX_TINT = ('concrete', 'ballast', 'lining', 'sleepers', 'coating')


def straight(point):
    x, y, z = point
    return RADIUS - math.hypot(RADIUS - x, y), RADIUS * math.atan2(y, RADIUS - x), z


def line_of_print(obj, material):
    """Timetable and medallion lines too small to read become one thin bar each."""
    xs, ys = ([corner[i] for corner in obj.bound_box] for i in (0, 1))
    middle, half = (min(ys) + max(ys)) / 2, (max(ys) - min(ys)) * .2
    mesh = bpy.data.meshes.new('Line of print')
    mesh.from_pydata([(x, y, 0) for x, y in ((min(xs), middle - half), (max(xs), middle - half),
                                           (max(xs), middle + half), (min(xs), middle + half))], [], [(0, 1, 2, 3)])
    mesh.materials.append(material)
    return mesh


def speckled(material):
    """One 60 cm slab of terrazzo. Procedural Blender textures cannot be exported."""
    nodes = material.node_tree.nodes
    ramp = next(n for n in nodes if n.type == 'VALTORGB' and n.color_ramp.interpolation == 'CONSTANT').color_ramp
    speck, ground = (ramp.elements[i].color[:3] for i in (0, 1))
    size, rng = 256, random.Random(material.name)
    pixels = [(*ground, 1)] * (size * size)
    for _ in range(420):
        cx, cy, radius, strength = rng.random() * size, rng.random() * size, rng.uniform(.5, 1.9), rng.uniform(.3, .85)
        for px in range(int(cx) - 3, int(cx) + 4):
            for py in range(int(cy) - 3, int(cy) + 4):
                mix = strength * min(1, max(0, radius + .5 - math.hypot(px + .5 - cx, py + .5 - cy)))
                at = py % size * size + px % size
                pixels[at] = (*(g + (s - g) * mix for g, s in zip(pixels[at], speck)), 1)
    image = bpy.data.images.new(material.name, size, size)
    srgb = [12.92 * c if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055 for pixel in pixels for c in pixel[:3]]
    image.pixels.foreach_set([v for i in range(0, len(srgb), 3) for v in (*srgb[i:i + 3], 1)])
    image.pack()
    return image


for obj in source.objects:
    if obj.type == 'FONT':
        # Text is read from metres away and would otherwise dominate the model.
        obj.data.resolution_u = 1 if min(obj.dimensions.x, obj.dimensions.y, key=lambda d: d or 9) < .18 else 2
        obj.data.extrude = 0
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
batches = {}
for obj in source.objects:
    if obj.type not in {'MESH', 'FONT'} or obj.users_collection[0].name.startswith(SKIPPED_COLLECTIONS):
        continue
    is_cap = obj.name.startswith('Shadow at end')
    is_bedding = obj.name.startswith('Platform slab')
    kind = 'RunningWay' if obj.name.startswith(RUNNING_WAY) else 'TunnelEnd' if is_cap else None
    group, keep = next((v for k, v in THINNED.items() if obj.name.startswith(k)), (1, 1))
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    if obj.type == 'FONT' and obj.dimensions.y < SMALL_PRINT and 'Departure' not in mesh.materials[0].name:
        material = mesh.materials[0]
        evaluated.to_mesh_clear()
        mesh = line_of_print(obj, material)
    positions = [straight(obj.matrix_world @ v.co) for v in mesh.vertices]
    for face in mesh.polygons:
        if face.index // group % keep:
            continue
        part = [positions[i] for i in face.vertices]
        middle = [sum(p[i] for p in part) / len(part) for i in range(3)]
        if is_cap:
            part = [(x, math.copysign(abs(y) - MODELLED_BORE + HALL, y), z) for x, y, z in part]
        elif abs(middle[1]) > HALL and middle[2] < 8.5:
            continue  # The app bores its own tunnel from here.
        elif middle[1] > 0 and middle[2] > PLAZA_LEVEL - .1 and abs(middle[0]) > WELL_HALF_WIDTH + .3:
            continue
        material = mesh.materials[face.material_index]
        normal = obj.matrix_world.to_3x3() @ face.normal
        axis = max(range(3), key=lambda i: abs(normal[i]))
        plane = [i for i in range(3) if i != axis]
        section = kind + ('South' if middle[1] < 0 else 'North') if kind else 'Station'
        vertices, polygons, smooth, index, uvs = batches.setdefault((section, material), ([], [], [], {}, []))
        polygon = []
        for x, y, z in part:
            # The route bends vertically too. Keep the bedding clear of the thin finishes above it.
            position = (-x, -y, z - .02 if is_bedding and z > .9 else z)
            uv = tuple((x, y, z)[i] / .6 for i in plane) if material.get('tz') else None
            key = (*(round(c, 4) for c in position), face.use_smooth, uv)
            if key not in index:
                index[key] = len(vertices)
                vertices.append(position)
                uvs.append(uv)
            polygon.append(index[key])
        polygon = list(dict.fromkeys(polygon))
        if len(polygon) >= 3:
            polygons.append(polygon)
            smooth.append(face.use_smooth)
    evaluated.to_mesh_clear()

# The app's bore is wider than the modelled arch. Close the difference at both ends.
arch = [(-4.95, -.55), *((4.95 * math.cos(math.pi * (1 - k / 28)), 2 + 4.95 * math.sin(math.pi * k / 28))
                         for k in range(29)), (4.95, -.55)]
rim = [(-7, -.55), *((max(-7, min(7, x * 2)), 7.4) for x, _ in arch[1:-1]), (7, -.55)]
lining = next(key for key in batches if key[1].name.startswith('Brown sooted tunnel lining'))
vertices, polygons, smooth, _, uvs = batches[lining]
for end in (.05 - HALL, HALL - .05):
    first, count = len(vertices), len(arch)
    vertices += [(x, end, z) for x, z in arch + rim]
    uvs += [None] * count * 2
    for i in range(first, first + count - 1):
        polygons.append([i, i + 1, i + 1 + count, i + count])
        smooth.append(False)

# Without the plaza, daylight at the head of the north stairs is a lit panel in the portal opening.
daylight = next(key for key in batches if key[1].name == 'Lit poster face')
vertices, polygons, smooth, _, uvs = batches[daylight]
first = len(vertices)
vertices += [(x, -PORTAL_WALL, z) for x, z in ((-WELL_HALF_WIDTH, 15.5), (WELL_HALF_WIDTH, 15.5),
                                             (WELL_HALF_WIDTH, LINTEL), (-WELL_HALF_WIDTH, LINTEL))]
uvs += [None] * 4
polygons.append([first, first + 1, first + 2, first + 3])
smooth.append(False)

export = bpy.data.scenes.new('Universität Runtime')
bpy.context.window.scene = export
parents = {}
for (section, original), (vertices, faces, smooth, _, uvs) in batches.items():
    if section not in parents:
        parents[section] = bpy.data.objects.new(section, None)
        export.collection.objects.link(parents[section])
    material = original.copy()
    nodes, links = material.node_tree.nodes, material.node_tree.links
    surface = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    for name in ('Base Color', 'Normal', 'Roughness'):
        for link in list(surface.inputs[name].links):
            links.remove(link)
    mesh = bpy.data.meshes.new(section + ' · ' + original.name)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.polygons.foreach_set('use_smooth', smooth)
    if original.get('tz'):
        texture = nodes.new('ShaderNodeTexImage')
        texture.image = speckled(original)
        links.new(texture.outputs['Color'], surface.inputs['Base Color'])
        layer = mesh.uv_layers.new(name='UVMap').data
        for loop in mesh.loops:
            layer[loop.index].uv = uvs[loop.vertex_index]
    mesh.validate(verbose=False)
    mesh.update()
    if any(word in original.name.lower() for word in VERTEX_TINT):
        colors = mesh.color_attributes.new(name='Surface variation', type='BYTE_COLOR', domain='POINT')
        rgb = []
        for x, y, z in vertices:
            tone = .90 + .055 * math.sin(13 * x + 17 * y + 11 * z) + .04 * math.cos(23 * x - 19 * y)
            rgb.extend((tone, tone, tone, 1))
        colors.data.foreach_set('color', rgb)
        mesh.color_attributes.active_color = colors
    obj = bpy.data.objects.new(mesh.name, mesh)
    export.collection.objects.link(obj)
    obj.parent = parents[section]

assert set(parents) == {'Station', *(kind + end for kind in ('RunningWay', 'TunnelEnd') for end in ('South', 'North'))}
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / 'station.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True, export_lights=False,
                              export_vertex_color='ACTIVE', export_image_format='JPEG', export_image_quality=88)
    OUT.write_bytes(gzip.compress(path.read_bytes(), compresslevel=8, mtime=0))
faces = sum(len(o.data.polygons) for o in export.objects if o.type == 'MESH')
print('EXPORTED', OUT.name, OUT.stat().st_size, 'faces', faces, 'meshes', len(export.objects))
for o in sorted((o for o in export.objects if o.type == 'MESH'), key=lambda o: -len(o.data.polygons))[:8]:
    print('  ', len(o.data.polygons), o.name)

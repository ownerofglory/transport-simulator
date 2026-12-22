"""Export one of the four S-Bahn Stammstrecke scenes as a route-relative GLB.

blender -b blender/stations/stuttgart-stadtmitte-sbahn.blend --python tools/export-stammstrecke.py
"""
import gzip
import math
import operator
import random
import tempfile
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
# Scene name: (asset, platform half width, end of the modelled box)
STATIONS = {
    'Hauptbahnhof (tief) · S-Bahn': ('hauptbahnhof-tief', 6.4, 112),
    'Stadtmitte · S-Bahn': ('stadtmitte', 6.4, 112),
    'Feuersee · S-Bahn': ('feuersee', 5.5, 124),
    'Schwabstraße · S-Bahn': ('schwabstrasse', 4.4, 112),
}
source = bpy.context.scene
ASSET, HALF_WIDTH, BOX = STATIONS[source.name]
OUT = ROOT / f'public/data/stations/{ASSET}-sbahn.glb.gz'

# Keep in step with stammstreckeStations.ts: the app holds the tracks apart to
# 109 m, then closes them to the plain tunnel spacing over 45 m. The hall ends at 160 m.
HALL, MODELLED_BORE = 160, 150
SPREAD, TAPER, BASE_TRACK = 109, 45, 2.35
AUTHORED_TRACK = HALF_WIDTH + 1.65
ROOF_OF_TRACKS = 6.2

RUNNING_WAY = ('Gleis ', 'Concrete sleepers', 'Rail fastenings', 'Rail web', 'Polished rail heads', 'Ballast stones')
TRACKSIDE = (*RUNNING_WAY, 'Contact wire', 'Catenary wire', 'Tunnel bore', 'Tunnel marker', 'Shadow at end', 'Trackbed base')
# Keep one face group in N: (faces per item, N).
THINNED = {'Ballast stones': (4, 4), 'Rail fastenings': (6, 2)}
VERTEX_TINT = ('concrete', 'ballast', 'tunnel bore', 'sleepers', 'plaster', 'ceiling tiles')


def smoothstep(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def coordinates(point, is_trackside):
    x, y, z = point
    along = abs(y)
    if is_trackside and along > BOX:
        along = BOX + (along - BOX) * (HALL - BOX) / (MODELLED_BORE - BOX)
    side = abs(x)
    if along > SPREAD and z < ROOF_OF_TRACKS:
        # Stairs between the tracks stay rigid while the running tunnels swing in around them.
        track = BASE_TRACK + (AUTHORED_TRACK - BASE_TRACK) * (1 - smoothstep((along - SPREAD) / TAPER))
        inner, outer = 2.95, AUTHORED_TRACK - 2.35
        moved = side + (track - AUTHORED_TRACK) * min(1, max(0, (side - inner) / (outer - inner)))
        # The dividing wall narrows to nothing once the two bores meet.
        side = max(moved, min(side, .04))
    return -math.copysign(side, x), math.copysign(along, -y), z


def clip(face, plane, keep):
    result = []
    for a, b in zip(face, face[1:] + face[:1]):
        if keep(a.y, plane):
            result.append(a)
        if keep(a.y, plane) != keep(b.y, plane):
            result.append(a.lerp(b, (plane - a.y) / (b.y - a.y)))
    return result


# The route bends vertically too. Coarser cuts would let the bedding slab rise through the 6 mm finishes.
CUTS = range(-150, 151, 3)


def sections(face):
    lo = min(p.y for p in face)
    hi = max(p.y for p in face)
    cuts = [c for c in CUTS if lo + 1e-4 < c < hi - 1e-4] if hi - lo > 2.6 else []
    for start, end in zip([lo, *cuts], [*cuts, hi]):
        yield clip(clip(face, start, operator.ge), end, operator.le) if cuts else face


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
        # Departure lists are read from metres away and would otherwise dominate the model.
        obj.data.resolution_u = 1 if min(obj.dimensions.x, obj.dimensions.y) < .18 else 2
        obj.data.extrude = 0
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
batches = {}
for obj in source.objects:
    if obj.type not in {'MESH', 'FONT'}:
        continue
    is_trackside = obj.name.startswith(TRACKSIDE)
    is_bedding = obj.name.startswith('Platform slab')
    kind = ('RunningWay' if obj.name.startswith(RUNNING_WAY)
            else 'TunnelEnd' if obj.name.startswith('Shadow at end') else None)
    group, keep = next((v for k, v in THINNED.items() if obj.name.startswith(k)), (1, 1))
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    positions = [obj.matrix_world @ v.co for v in mesh.vertices]
    for face in mesh.polygons:
        if face.index // group % keep:
            continue
        material = mesh.materials[face.material_index]
        normal = obj.matrix_world.to_3x3() @ face.normal
        axis = max(range(3), key=lambda i: abs(normal[i]))
        plane = [i for i in range(3) if i != axis]
        for part in sections([positions[i] for i in face.vertices]):
            middle = sum(p.y for p in part) / len(part)
            section = kind + ('South' if middle < 0 else 'North') if kind else 'Station'
            vertices, polygons, smooth, index, uvs = batches.setdefault((section, material), ([], [], [], {}, []))
            polygon = []
            for p in part:
                position = coordinates(p, is_trackside)
                if is_bedding and position[2] > .9:
                    position = (*position[:2], position[2] - .02)
                uv = tuple(p[i] / .6 for i in plane) if material.get('tz') else None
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

# The app's bore is arched and wider than the modelled twin tunnel. Close the difference at both ends.
half, crown = BASE_TRACK + 2.35, 5.55
opening = [(half, -.6), (half, crown), (-half, crown), (-half, -.6)]
rim = [(7, -.6), (7, 7.4), (-7, 7.4), (-7, -.6)]
lining = next(key for key in batches if key[1].name.startswith('Sooty tunnel bore'))
vertices, polygons, smooth, _, uvs = batches[lining]
for end in (-HALL + .1, HALL - .1):
    first = len(vertices)
    vertices += [(x, end, z) for x, z in opening + rim]
    uvs += [None] * 8
    for i in range(first, first + 3):
        polygons.append([i, i + 1, i + 5, i + 4])
        smooth.append(False)

export = bpy.data.scenes.new('Stammstrecke Runtime')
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
for o in sorted((o for o in export.objects if o.type == 'MESH'), key=lambda o: -len(o.data.polygons))[:6]:
    print('  ', len(o.data.polygons), o.name)

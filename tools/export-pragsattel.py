"""Export the Pragsattel scene as a route-relative GLB.

blender -b blender/stations/stuttgart-pragsattel-stadtbahn.blend --python tools/export-pragsattel.py
"""
import gzip
import math
import operator
import tempfile
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'public/data/stations/pragsattel-stadtbahn.glb.gz'
source = bpy.context.scene
assert source.name == 'Pragsattel · Stadtbahn'

# Keep in step with pragsattelLayout.ts: parallel tracks along the platforms, then a
# taper down to the plain tunnel spacing. The two single-track bores run to 94 m.
HALL, MODELLED_BORE, PORTAL = 94, 78, 54
SPREAD, TAPER, BASE_TRACK, TRACK = 58, 30, 2.1, 4.94
BORE_CENTRE, BORE_HALF_WIDTH = 5.015, 2.2
FLARE, FLARE_FROM = .015, 3.6

RUNNING_WAY = ('Gleis ', 'Flanged rail web', 'Polished rail heads', 'Weathered sleepers', 'Baseplates',
               'Rail fastenings', 'Angular aggregate stones')
IN_BORE = (*RUNNING_WAY, 'Overhead', 'Single-track tunnel bore', 'Shadow at end', 'Tunnel marker', 'Trackbed base')
# Keep one face group in N: (faces per item, N).
THINNED = {'Angular aggregate stones': (4, 5), 'Rail fastenings': (6, 2)}
PLANTS = ('Park tree', 'Street lime tree', 'Columnar poplar', 'Bank shrub')
LEAVES = ('Maple leaves', 'Autumn yellow', 'Red climbing vine')
VERTEX_TINT = ('concrete', 'flags', 'paving', 'ballast', 'sandstone', 'rubble', 'render', 'grass')
# The browser adds a baked fill on top of its own lights, which bleaches mid-grey concrete and stone.
DARKENED = ('Weathered grey', 'Pale exposed', 'Street-level', 'Hochbunker', 'Pale cream platform', 'Warm platform')


def smoothstep(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def coordinates(point, in_bore):
    x, y, z = point
    # The real platforms fan out slightly. The app's running tracks are parallel, so take the fan back out.
    x = x - math.copysign(1, x) * FLARE * y if abs(x) >= FLARE_FROM + FLARE * y else x / (1 + FLARE * y / FLARE_FROM)
    along, side = abs(y), abs(x)
    if in_bore and along > PORTAL:
        along = PORTAL + (along - PORTAL) * (HALL - PORTAL) / (MODELLED_BORE - PORTAL)
        shift = (TRACK - BASE_TRACK) * smoothstep((along - SPREAD) / TAPER)
        # The dividing wall narrows to nothing once the two bores meet.
        side = max(side - shift, min(side, .04))
    return -math.copysign(side, x), math.copysign(along, -y), z


def clip(face, plane, keep):
    result = []
    for a, b in zip(face, face[1:] + face[:1]):
        if keep(a.y, plane):
            result.append(a)
        if keep(a.y, plane) != keep(b.y, plane):
            result.append(a.lerp(b, (plane - a.y) / (b.y - a.y)))
    return result


# The route bends vertically too. Coarser cuts would let bedding rise through the thin finishes.
FINE_CUTS, COARSE_CUTS = range(-90, 91, 2), range(-90, 91, 6)


def sections(face, is_finish):
    lo = min(p.y for p in face)
    hi = max(p.y for p in face)
    cuts = [c for c in (FINE_CUTS if is_finish else COARSE_CUTS) if lo + 1e-4 < c < hi - 1e-4] if hi - lo > 2.6 else []
    for start, end in zip([lo, *cuts], [*cuts, hi]):
        yield clip(clip(face, start, operator.ge), end, operator.le) if cuts else face


for obj in source.objects:
    if obj.type == 'FONT':
        obj.data.resolution_u = 1 if min(obj.dimensions.x, obj.dimensions.y) < .1 else 2
        obj.data.extrude = 0
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
batches = {}
for obj in source.objects:
    if obj.type not in {'MESH', 'FONT'} or obj.users_collection[0].name.startswith('07'):
        continue
    if obj.name.startswith('Shadow at end'):
        continue
    in_bore = obj.name.startswith(IN_BORE)
    is_plant = obj.name.startswith(PLANTS)
    if is_plant and '.' in obj.name and int(obj.name.rsplit('.', 1)[1]) % 2:
        continue
    is_finish = in_bore or obj.users_collection[0].name.startswith('02')
    is_furniture = obj.type == 'MESH' and obj.users_collection[0].name.startswith('05')
    is_bedding = obj.name.startswith('Platform sub-base')
    section = 'RunningWay' if obj.name.startswith(RUNNING_WAY) else 'Station'
    group, keep = next((v for k, v in THINNED.items() if obj.name.startswith(k)), (1, 1))
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    positions = [obj.matrix_world @ v.co for v in mesh.vertices]
    for face in mesh.polygons:
        if face.index // group % keep:
            continue
        material = mesh.materials[face.material_index]
        points = [positions[i] for i in face.vertices]
        if is_furniture and face.area < 3e-4:
            continue  # Edges of printed lines and other hairline plates.
        if material.name.startswith(LEAVES):
            # Fewer, larger leaves keep the crowns full.
            if face.index % 7:
                continue
            middle = sum(points[1:], points[0]) / len(points)
            points = [middle + (p - middle) * 2.4 for p in points]
        vertices, polygons, smooth, index = batches.setdefault((section, material), ([], [], [], {}))
        for part in sections(points, is_finish):
            polygon = []
            for p in part:
                position = coordinates(p, in_bore)
                if is_bedding and position[2] > .8:
                    position = (*position[:2], position[2] - .02)
                key = (*(round(c, 4) for c in position), face.use_smooth)
                if key not in index:
                    index[key] = len(vertices)
                    vertices.append(position)
                polygon.append(index[key])
            polygon = list(dict.fromkeys(polygon))
            if len(polygon) >= 3:
                polygons.append(polygon)
                smooth.append(face.use_smooth)
    evaluated.to_mesh_clear()

# The app's single bore is wider than the two modelled ones. Close the difference at both ends.
half = BASE_TRACK + BORE_CENTRE - TRACK + BORE_HALF_WIDTH
opening = [(half, -.6), (half, 5.2), (-half, 5.2), (-half, -.6)]
rim = [(6.2, -.6), (6.2, 6.8), (-6.2, 6.8), (-6.2, -.6)]
lining = next(key for key in batches if key[1].name.startswith('Darkened concrete tunnel bore'))
vertices, polygons, smooth, _ = batches[lining]
for end in (-HALL + .1, HALL - .1):
    first = len(vertices)
    vertices += [(x, end, z) for x, z in opening + rim]
    for i in range(first, first + 3):
        polygons.append([i, i + 1, i + 5, i + 4])
        smooth.append(False)

export = bpy.data.scenes.new('Pragsattel Runtime')
bpy.context.window.scene = export
parents = {}
for (section, original), (vertices, faces, smooth, _) in batches.items():
    if not faces:
        continue
    if section not in parents:
        parents[section] = bpy.data.objects.new(section, None)
        export.collection.objects.link(parents[section])
    material = original.copy()
    nodes, links = material.node_tree.nodes, material.node_tree.links
    surface = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    # Procedural Blender textures cannot be exported. Keep their base colour and tint per vertex.
    for name in ('Base Color', 'Normal', 'Roughness'):
        for link in list(surface.inputs[name].links):
            links.remove(link)
    if original.name.startswith(DARKENED):
        colour = surface.inputs['Base Color'].default_value
        colour[:3] = [c * .55 for c in colour[:3]]
    mesh = bpy.data.meshes.new(section + ' · ' + original.name)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.polygons.foreach_set('use_smooth', smooth)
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

assert set(parents) == {'Station', 'RunningWay'}
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / 'station.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True, export_lights=False,
                              export_vertex_color='ACTIVE')
    OUT.write_bytes(gzip.compress(path.read_bytes(), compresslevel=8, mtime=0))
faces = sum(len(o.data.polygons) for o in export.objects if o.type == 'MESH')
print('EXPORTED', OUT.name, OUT.stat().st_size, 'faces', faces, 'meshes', len(export.objects))
for o in sorted((o for o in export.objects if o.type == 'MESH'), key=lambda o: -len(o.data.polygons))[:9]:
    print('  ', len(o.data.polygons), o.name)

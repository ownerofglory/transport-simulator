"""Export a stop of the rack railway line 10 as a route-relative GLB.

blender -b blender/stations/stuttgart-<asset>-zacke.blend --python tools/export-zacke-stations.py

Every scene carries its surveyed track as `track_frame`: [north, track x, track x, rail height] per
metre. The export takes the bend and gradient out again, because the app bends each model along its
own route and terrain. The app keeps its own streets, houses and hillside, so the model brings the
platforms, furniture, roofs, walls beside the track and the overhead line only.
"""
import bisect
import gzip
import json
import math
import tempfile
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'src/world/stations/styles/vvs/configs/zacke-stations.json'
source = bpy.context.scene
layout = json.loads(CONFIG.read_text())[source.name.split(' · ')[0]]
start, end = layout['hall']['startM'], layout['hall']['endM']

RUNNING_WAY = ('Rail foot', 'Rail web', 'Polished rail heads', 'Rack rail', 'Concrete sleepers', 'Track ballast bed')
OVERHEAD = ('Overhead line masts', 'Mast foundations', 'Cantilever', 'Insulators', 'Contact wire', 'Catenary wire')
# Finer than the browser can show, or below the app's ground, which follows the track on the viaduct too.
DROPPED = ('Rail fastenings', 'Rail foot', 'Ballast stones', 'Ramp fill', 'Viaduct deck', 'Viaduct girder', 'Viaduct pier', 'Plaza steps',
           'Keeper house stairs')
# The only parts of the streets and houses that belong to a stop.
KEPT_SURROUNDINGS = ('Keeper house', 'Station name boards', 'Lettering', 'Climbing plant leaves', 'Galvanised railings', 'Railing', 'Plaza slabs')
VERTEX_TINT = ('concrete', 'pavers', 'pavement', 'ballast', 'setts', 'slabs', 'wall', 'cladding')
DARKENED = ('White precast', 'Pale', 'Granite', 'Concrete', 'Light grey', 'Weathered')
# Foundations end just below the ground, which hides nothing behind it.
FOUNDATION_M = -.45
# Just above the app's own ground and paths.
PLAZA_M = -.02

frame = json.loads(source['track_frame'])
ys, centre, rail = ([row[i] for row in frame] for i in (0, 1, 3))
arc = [0.0]
for a, b in zip(centre, centre[1:]):
    arc.append(arc[-1] + math.hypot(1, b - a))
origin = arc[ys.index(0)]
arc = [value - origin for value in arc]


def at(values, y):
    i = min(max(bisect.bisect_right(ys, y) - 1, 0), len(ys) - 2)
    return values[i] + (values[i + 1] - values[i]) * (y - ys[i])


def coordinates(p):
    """Blender position to (right of the track, height above the rails, along the track)."""
    y = p.y
    for _ in range(6):
        # Foot of the perpendicular on the bent centre line.
        slope = at(centre, y + .5) - at(centre, y - .5)
        y += ((p.x - at(centre, y)) * slope + p.y - y) / (1 + slope * slope)
    slope = at(centre, y + .5) - at(centre, y - .5)
    lateral = (p.x - at(centre, y) - (p.y - y) * slope) / math.sqrt(1 + slope * slope)
    return lateral, p.z - at(rail, p.y), at(arc, y)  # The scenes set heights by y, not by the foot of the perpendicular.


def clip(face, axis, limit, sign):
    result = []
    for a, b in zip(face, face[1:] + face[:1]):
        da, db = (a[axis] - limit) * sign, (b[axis] - limit) * sign
        if da >= 0:
            result.append(a)
        if (da >= 0) != (db >= 0):
            t = da / (da - db)
            result.append(tuple(p + (q - p) * t for p, q in zip(a, b)))
    return result


# Passing loop at Wielandshöhe, as its distance right of the running track.
loop = [other[1] - x for other, x in zip(json.loads(source['tracks'])[-1], centre)]


def on_loop(face):
    x, along = (sum(c[i] for c in face) / len(face) for i in (0, 2))
    offset = at(loop, ys[0] + min(max(bisect.bisect_left(arc, along), 0), len(ys) - 1))
    return offset > .6 and x > offset / 2


batches = {}


def add(section, material, faces, use_smooth):
    vertices, polygons, smooth, index = batches.setdefault((section, material), ([], [], [], {}))
    for face in faces:
        polygon = []
        for x, height, along in face:
            # glTF x points left of the route and z along it.
            position = (round(-x, 4), round(-along, 4), round(height, 4))
            key = (position, use_smooth)
            if key not in index:
                index[key] = len(vertices)
                vertices.append(position)
            polygon.append(index[key])
        polygon = list(dict.fromkeys(polygon))
        if len(polygon) >= 3:
            polygons.append(polygon)
            smooth.append(use_smooth)


for obj in source.objects:
    if obj.type == 'FONT':
        obj.data.resolution_u = 1 if min(obj.dimensions.x, obj.dimensions.y) < .1 else 2
        obj.data.extrude = 0
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
for obj in source.objects:
    group = obj.users_collection[0].name[:2]
    if obj.type not in {'MESH', 'FONT'} or group in {'06', '07'} or obj.name.startswith(DROPPED):
        continue
    if group in {'08', '09'} and not obj.name.startswith(KEPT_SURROUNDINGS):
        continue
    section = ('RunningWay' if obj.name.startswith(RUNNING_WAY) else 'Overhead' if obj.name.startswith(OVERHEAD) else 'Station')
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    points = [coordinates(obj.matrix_world @ v.co) for v in mesh.vertices]
    for face in mesh.polygons:
        if obj.name.startswith('Climbing plant leaves') and face.index % 2:
            continue
        corners = [points[i] for i in face.vertices]
        if obj.name.startswith('Plaza slabs'):
            # The square falls away in the scene, but the app's ground stays level with the track.
            if not (-6 < corners[0][0] < 12 and corners[0][2] < 34):
                continue
            corners = [(x, PLAZA_M, along) for x, _, along in corners]
        corners = clip(clip(clip(corners, 2, start, 1), 2, end, -1), 1, FOUNDATION_M, 1)
        if len(corners) < 3:
            continue
        # The route bends vertically too, so long pieces need joints to follow it.
        lo, hi = min(c[2] for c in corners), max(c[2] for c in corners)
        cuts = [k * 3 for k in range(math.ceil((lo + .01) / 3), math.floor((hi - .01) / 3) + 1)] if hi - lo > 3 else []
        parts = [clip(clip(corners, 2, a, 1), 2, b, -1) for a, b in zip([lo, *cuts], [*cuts, hi])] if cuts else [corners]
        for part in parts:
            if len(part) < 3:
                continue
            part_of = section
            if section == 'RunningWay':
                middle = sum(c[2] for c in part) / len(part)
                beyond = middle < 0 if layout.get('ends') == 'south' else middle > 0 if layout.get('ends') == 'north' else False
                # The app draws no passing loop, and no rails beyond the ends of the line.
                if beyond or on_loop(part):
                    part_of = 'Station'
            add(part_of, mesh.materials[face.material_index], [part], face.use_smooth)
    evaluated.to_mesh_clear()

runtime = bpy.data.scenes.new('Runtime')
bpy.context.window.scene = runtime
parents = {}
for (section, original), (vertices, faces, smooth, _) in batches.items():
    if not faces:
        continue
    if section not in parents:
        parents[section] = bpy.data.objects.new(section, None)
        runtime.collection.objects.link(parents[section])
    material = original.copy()
    material.use_backface_culling = False
    nodes, links = material.node_tree.nodes, material.node_tree.links
    surface = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    # Procedural Blender textures cannot be exported. Keep their base colour and tint per vertex.
    for name in ('Base Color', 'Normal', 'Roughness'):
        for link in list(surface.inputs[name].links):
            links.remove(link)
    # Real transmission would cost the browser a second render pass.
    if surface.inputs['Transmission Weight'].default_value > 0:
        surface.inputs['Transmission Weight'].default_value = 0
        surface.inputs['Alpha'].default_value = min(surface.inputs['Alpha'].default_value, .25)
    if original.name.startswith(DARKENED):
        colour = surface.inputs['Base Color'].default_value
        colour[:3] = [c * .62 for c in colour[:3]]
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
    runtime.collection.objects.link(obj)
    obj.parent = parents[section]

out = ROOT / f"public/data/stations/{layout['asset']}-zacke.glb.gz"
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / 'station.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True, export_lights=False,
                              export_vertex_color='ACTIVE')
    out.write_bytes(gzip.compress(path.read_bytes(), compresslevel=8, mtime=0))
counts = {s: sum(len(o.data.polygons) for o in runtime.objects if o.type == 'MESH' and o.parent == parents[s]) for s in parents}
print('EXPORTED', out.name, round(out.stat().st_size / 1e3), 'kB', counts, 'meshes', len(runtime.objects))

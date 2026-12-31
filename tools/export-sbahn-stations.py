"""Export an S-Bahn station outside the Stammstrecke as a route-relative GLB.

blender -b blender/stations/stuttgart-<asset>-sbahn.blend --python tools/export-sbahn-stations.py -- "<name in db-open-stations.json>"

Every scene carries its surveyed tracks as `tracks` (and `upper_tracks` for the viaduct at
Zuffenhausen): [north, track x, rail height] per track. The export takes the bend of the S-Bahn
pair out again, because the app bends each model along its own route, and moves both tracks to the
spacing the app runs its trains on. Everything outside the pair keeps its distance to it.

Flughafen/Messe and Filderstadt are tunnel stations and load with the Stammstrecke models.
"""
import bisect
import gzip
import json
import math
import sys
import tempfile
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'src/world/stations/styles/db/configs/db-open-stations.json'
NAME = sys.argv[sys.argv.index('--') + 1]
source = bpy.context.scene
# Tunnel stations: asset, track offset, and per end where the box stops and where the scene stops.
TUNNEL = {
    'Flughafen/Messe': ('flughafen-messe', 5.8, ((106, 140), (106, 140))),
    'Filderstadt': ('filderstadt', 4.95, ((122, 134), (76, 92))),
}.get(NAME)
# Keep in step with stammstreckeStations.ts: the app holds the tracks of an island apart to 109 m,
# then closes them over 45 m. The hall ends at 160 m, the scenes end earlier and are stretched to it.
BASE_TRACK, SPREAD, TAPER, HALL = 2.35, 109, 45, 160
layout = {
    'asset': TUNNEL[0], 'hall': {'startM': -HALL, 'endM': HALL}, 'trackOffsetM': TUNNEL[1], 'island': True,
    'frame': {'tracks': [0, 1], 'originM': 0},
} if TUNNEL else json.loads(CONFIG.read_text())[NAME]

pair = [json.loads(source['upper_tracks' if layout['frame'].get('upper') else 'tracks'])[i] for i in layout['frame']['tracks']]
ys = [row[0] for row in pair[0]]
left, right = ([row[1] for row in track] for track in pair)
RAIL = pair[0][0][2]
centre = [(a + b) / 2 for a, b in zip(left, right)]
arc = [0.0]
for (y0, y1), (a, b) in zip(zip(ys, ys[1:]), zip(centre, centre[1:])):
    arc.append(arc[-1] + math.hypot(y1 - y0, b - a))
origin = arc[min(range(len(ys)), key=lambda i: abs(ys[i] - layout['frame']['originM']))]
arc = [value - origin for value in arc]

RUNNING_WAY = ('Rail foot', 'Rail web', 'Polished rail heads', 'Concrete sleepers', 'Track ballast bed')
OVERHEAD = ('Lattice catenary masts', 'Steel catenary masts', 'Mast foundations', 'Cantilever', 'Insulators',
            'Contact wire', 'Catenary', 'Dropper')
# Finer than the browser can show, or replaced by the app.
DROPPED = ('Ballast stones', 'Rail fastenings', 'Track weeds', 'Tactile ribs', 'Dark tunnel ends', 'Handrail brackets', 'Rail foot')
WIRES = ('Dropper', 'Catenary wire', 'Contact wire')
VERTEX_TINT = ('concrete', 'pavers', 'pavement', 'ballast', 'façade', 'grass', 'slabs', 'gravel', 'tiles')
DARKENED = ('White precast', 'Pale', 'Granite', 'Concrete', 'Modern', 'Historic', 'Light grey', 'Weathered')
RIGID = 2.4 if layout.get('island') else 1.5
THINNING = 28 if sum(len(o.data.polygons) for o in source.objects if o.name.startswith('Street tree')) > 200_000 else 14
LEAF_SCALE = 2.3 * math.sqrt(THINNING / 6)
start, end = layout['hall']['startM'], layout['hall']['endM']


def at(values, y):
    # Linear beyond the surveyed ends, so distant ground stays flat.
    i = min(max(bisect.bisect_right(ys, y) - 1, 0), len(ys) - 2)
    return values[i] + (values[i + 1] - values[i]) * (y - ys[i]) / (ys[i + 1] - ys[i])


def smoothstep(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def track_offset(along):
    if not TUNNEL:
        return layout['trackOffsetM']
    return BASE_TRACK + (layout['trackOffsetM'] - BASE_TRACK) * (1 - smoothstep((abs(along) - SPREAD) / TAPER))


def coordinates(p):
    """Blender position to (left of the route, height above the rails, along the route)."""
    y = p.y
    for _ in range(6):
        # Foot of the perpendicular on the bent centre line.
        slope = at(centre, y + .5) - at(centre, y - .5)
        y += ((p.x - at(centre, y)) * slope + p.y - y) / (1 + slope * slope)
    slope = at(centre, y + .5) - at(centre, y - .5)
    cosine = 1 / math.sqrt(1 + slope * slope)
    lateral = (p.x - at(centre, y) - (p.y - y) * slope) * cosine
    along = at(arc, y)
    if TUNNEL:
        box, modelled = TUNNEL[2][along > 0]
        if abs(along) > box:
            along = math.copysign(box + (abs(along) - box) * (HALL - box) / (modelled - box), along)
    half = (at(right, y) - at(left, y)) / 2 * cosine
    offset = track_offset(along)
    side, distance = math.copysign(1, lateral), abs(lateral)
    inner, target = max(half - RIGID, .05), max(offset - RIGID, .05)
    distance = distance - half + offset if distance >= inner else distance * target / inner
    return side * distance, p.z - RAIL, along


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


batches = {}


def add(section, material, faces, use_smooth):
    vertices, polygons, smooth, index = batches.setdefault((section, material), ([], [], [], {}))
    for face in faces:
        polygon = []
        for x, height, along in face:
            # glTF x points left of the route and z along it.
            position = (round(-x, 3), round(-along, 3), round(height, 3))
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
        obj.data.resolution_u = 1 if min(obj.dimensions.x, obj.dimensions.y) < .2 else 2
        obj.data.extrude = 0
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
for obj in source.objects:
    if obj.type not in {'MESH', 'FONT'} or obj.name.startswith(DROPPED):
        continue
    group = obj.users_collection[0].name[:2]
    if group in {'06', '07'}:
        continue
    # Explore shows a detailed model in place of the simple museum. Live keeps the simple one.
    section = ('MappedBuildings' if obj.name.startswith(('Porsche Museum ', 'Museum panel joints'))
               else 'Surroundings' if group in {'08', '09'} else 'RunningWay' if obj.name.startswith(RUNNING_WAY)
               else 'Overhead' if obj.name.startswith(OVERHEAD) else 'Station')
    tree = obj.name.startswith('Street tree')
    wire = obj.name.startswith(WIRES)
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    points = [coordinates(obj.matrix_world @ v.co) for v in mesh.vertices]
    for face in mesh.polygons:
        material = mesh.materials[face.material_index]
        corners = [points[i] for i in face.vertices]
        if obj.type == 'MESH' and not tree and face.area < .0003:
            continue  # End caps of bars and wires.
        if obj.name.startswith('Concrete sleepers') and (face.normal.z < -.5 or face.normal.z < .5 and face.area < .07):
            continue  # Buried in the ballast.
        if wire and face.index % 6 % 2:
            continue  # Three sides of a hexagonal wire are enough.
        if tree and 'bark' in material.name.lower() and face.area < .08:
            continue  # Twigs inside the crown.
        if tree and 'bark' not in material.name.lower():
            if face.index % THINNING:
                continue
            middle = [sum(c[i] for c in corners) / len(corners) for i in range(3)]
            corners = [tuple(m + (c - m) * LEAF_SCALE for c, m in zip(corner, middle)) for corner in corners]
        part_of = section
        if section == 'RunningWay' and min(abs(abs(x) - track_offset(a)) for x, _, a in corners) > 1.9:
            part_of = 'Station'  # Main-line and siding tracks, which the app does not draw.
        if group not in {'08', '09'}:
            corners = clip(clip(corners, 2, start, 1), 2, end, -1)
            if len(corners) < 3:
                continue
        lo, hi = min(c[2] for c in corners), max(c[2] for c in corners)
        # The route bends vertically too, so long pieces need joints to follow it.
        step = 3 if group in {'01', '02', '03'} else 6
        cuts = [k * step for k in range(math.ceil((lo + .01) / step), math.floor((hi - .01) / step) + 1)] if hi - lo > step else []
        parts = [clip(clip(corners, 2, a, 1), 2, b, -1) for a, b in zip([lo, *cuts], [*cuts, hi])] if cuts else [corners]
        if part_of == 'RunningWay' and TUNNEL:
            # Routes end here. The track behind it belongs to the model only then.
            for part in parts:
                if len(part) >= 3:
                    add('RunningWay' + ('South' if sum(c[2] for c in part) < 0 else 'North'), material, [part], face.use_smooth)
            continue
        if part_of == 'RunningWay' and layout.get('terminus'):
            # Routes start at the platform. The track beyond it always belongs to the model.
            for part in parts:
                if len(part) >= 3:
                    add('RunningWay' + ('South' if sum(c[2] for c in part) < 0 else ''), material, [part], face.use_smooth)
            continue
        add(part_of, material, [part for part in parts if len(part) >= 3], face.use_smooth)
    evaluated.to_mesh_clear()

if TUNNEL:
    dark = bpy.data.materials.new('Unlit opening')
    dark.use_nodes = True
    surface = next(n for n in dark.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    surface.inputs['Base Color'].default_value = (.012, .012, .013, 1)
    surface.inputs['Roughness'].default_value = 1
    for end_name, along in (('South', start + .1), ('North', end - .1)):
        add('TunnelEnd' + end_name, dark, [[(-7, -.8, along), (7, -.8, along), (7, 6.2, along), (-7, 6.2, along)]], False)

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

out = ROOT / f"public/data/stations/{layout['asset']}-sbahn.glb.gz"
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / 'station.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True, export_lights=False,
                              export_vertex_color='ACTIVE')
    out.write_bytes(gzip.compress(path.read_bytes(), compresslevel=8, mtime=0))
counts = {s: sum(len(o.data.loop_triangles) or len(o.data.polygons) for o in runtime.objects if o.type == 'MESH' and o.parent == parents[s])
          for s in parents}
print('EXPORTED', out.name, round(out.stat().st_size / 1e6, 2), 'MB', counts, 'meshes', len(runtime.objects))

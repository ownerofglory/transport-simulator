"""Export one of the nine surface Stadtbahn stops as a route-relative GLB.

blender -b blender/stations/stuttgart-<asset>-stadtbahn.blend --python tools/export-surface-stations.py

Every scene carries its surveyed tracks as `track_frame`: [north, left track x, right track x,
rail height, street height above the rails] per metre. The export takes the bend and gradient out
again, because the app bends each model along its own route, and moves both tracks to the spacing
the app runs its trains on. Olgaeck also writes its tunnel ramp as a model of its own.
"""
import bisect
import gzip
import json
import math
import tempfile
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
STATIONS = ROOT / 'src/world/stations/styles/vvs'
source = bpy.context.scene
NAME = source.name.split(' · ')[0]
layout = json.loads((STATIONS / 'configs/surface-stations.json').read_text())[NAME]
catalog = json.loads((STATIONS / 'configs/vvs-stadtbahn-stations.json').read_text())['stations']
frame = json.loads(source['track_frame'])

# Keep in step with trackLayout.ts.
BASE_TRACK, CAR_HALF, END_CLEARANCE, TAPER = 2.1, 1.3, 4, 30
platform = catalog[NAME]['platform']
ISLAND = platform['layout'] == 'island'
# Platform edge, coping and guidance strips keep their real size. Only the paving between them stretches.
RIGID = 2.4 if ISLAND else 1.5

RUNNING_WAY = ('Rail foot', 'Rail web', 'Polished rail heads', 'Concrete sleepers', 'Rail fastenings', 'Track ballast bed',
               'Grassed track bed', 'Ballast stones', 'Track bed kerbs')
OVERHEAD = ('Overhead line masts', 'Mast foundations', 'Cantilever', 'Insulators', 'Contact wire', 'Catenary wire', 'Dropper')
# Hidden below the street, or finer than the browser can show.
DROPPED = ('Subway floor', 'Subway ceiling', 'Subway walls', 'Subway light', 'Tunnel darkness', 'Tactile ribs', 'Street rail',
           'Grass blades', 'Distant ground', 'Hedge leaves', 'Rail fastenings')
# Nothing may show through the ground, so the outer faces of walls below the street are left out.
RETAINING = ('Cutting walls', 'Ramp retaining walls', 'Tunnel walls', 'Stairwell walls', 'Stair side walls', 'Tunnel roof',
             'Portal deck', 'Subway stairs')
TWO_SIDED = ('Lawns', 'Pavement', 'glazing', 'Glazed', 'soffit', 'Leaf', 'leaves', 'Street tree', 'wings', 'markings', 'asphalt', 'paving')
THINNED = {'Ballast stones': (4, 7)}
VERTEX_TINT = ('concrete', 'pavers', 'pavement', 'ballast', 'façade', 'grass', 'slabs')
DARKENED = ('White precast', 'White ribbed', 'Board-formed', 'Light grey', 'Modern', 'Historic', 'Pale', 'Crossing', 'Granite', 'Concrete')
LEAVES = ('Fresh', 'Leaf', 'Foliage')

ys = [row[0] for row in frame]
centre = [(row[1] + row[2]) / 2 for row in frame]
arc = [0.0]
for a, b in zip(centre, centre[1:]):
    arc.append(arc[-1] + math.hypot(1, b - a))
arc = [value - arc[ys.index(0)] for value in arc]


def at(values, y):
    u = min(max(y - ys[0], 0), len(ys) - 1.0001)
    i = int(u)
    return values[i] + (values[i + 1] - values[i]) * (u - i)


columns = {name: [row[i] for row in frame] for i, name in enumerate(('y', 'left', 'right', 'rail', 'street'))}


def smoothstep(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def track_offset(along):
    if not ISLAND:
        return BASE_TRACK
    full = platform['lengthM'] / 2 + END_CLEARANCE
    return BASE_TRACK + (platform['widthM'] / 2 + CAR_HALF - BASE_TRACK) * (1 - smoothstep((abs(along) - full) / TAPER))


def interpolate(knots, x):
    for (x0, y0), (x1, y1) in zip(knots, knots[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * max(0, (x - x0) / (x1 - x0))
    return knots[-1][1]


def coordinates(p, ramp):
    """Blender position to (left of the route, height above the rails, along the route)."""
    y = p.y
    for _ in range(4):
        slope = at(centre, y + .5) - at(centre, y - .5)
        lateral = (p.x - at(centre, y)) / math.sqrt(1 + slope * slope)
        lateral += (p.y - y) * slope / math.sqrt(1 + slope * slope)
        y = p.y + (p.x - at(centre, y)) * slope / (1 + slope * slope)
    along = at(arc, y)
    cosine = 1 / math.sqrt(1 + slope * slope)
    half = (at(columns['right'], y) - at(columns['left'], y)) / 2 * cosine
    offset = track_offset(along)
    side, distance = math.copysign(1, lateral), abs(lateral)
    inner, target = max(half - RIGID, .05), max(offset - RIGID, .05)
    distance = distance - half + offset if distance >= inner else distance * target / inner
    height = p.z - at(columns['rail'], y)
    if ramp:
        # The app's tunnel lies deeper than the surveyed one. Stretch the walls, not the portal opening.
        street, depth = at(columns['street'], y), interpolate(layout['ramp']['depth'], along)
        pivot = min(4.75, street * .8)
        if height > pivot:
            height = (depth + height - street if height >= street
                      else pivot + (height - pivot) * (depth - pivot) / max(street - pivot, .01))
    return side * distance, height, along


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


def normal_of(face):
    """Outward normal of (x, height, along) corners. Swapping two Blender axes mirrored their order."""
    x = y = z = 0
    face = face[::-1]
    for (ax, ay, az), (bx, by, bz) in zip(face, face[1:] + face[:1]):
        x += (ay - by) * (az + bz)
        y += (az - bz) * (ax + bx)
        z += (ax - bx) * (ay + by)
    length = math.sqrt(x * x + y * y + z * z) or 1
    return x / length, y / length, z / length


def export(asset, start, end, ramp, surroundings):
    batches = {}

    def add(section, material, two_sided, faces, use_smooth):
        vertices, polygons, smooth, index = batches.setdefault((section, material, two_sided), ([], [], [], {}))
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

    depsgraph = bpy.context.evaluated_depsgraph_get()
    pits = []
    for obj in source.objects:
        if obj.type not in {'MESH', 'FONT'}:
            continue
        group = obj.users_collection[0].name[:2]
        if group in {'06', '07'} or obj.name.startswith(DROPPED):
            continue
        is_street = group in {'08', '09'} and not obj.name.startswith('Track bed kerbs')
        if is_street and not surroundings:
            continue
        section = ('Surroundings' if is_street else 'RunningWay' if obj.name.startswith(RUNNING_WAY)
                   else 'Overhead' if obj.name.startswith(OVERHEAD) else 'Station')
        tree = obj.name.startswith('Street tree')
        retaining = obj.name.startswith(RETAINING)
        fold, keep = next((v for k, v in THINNED.items() if obj.name.startswith(k)), (1, 1))
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        reach = 45 if surroundings else 0
        points = [obj.matrix_world @ v.co for v in mesh.vertices]
        near = [start - 2 <= at(arc, p.y) <= end + 2 for p in points]
        if not any(near):
            evaluated.to_mesh_clear()
            continue
        positions = [coordinates(p, ramp) if inside or is_street else None for p, inside in zip(points, near)]
        for face in mesh.polygons:
            if face.index // fold % keep:
                continue
            material = mesh.materials[face.material_index]
            corners = [positions[i] or coordinates(points[i], ramp) for i in face.vertices]
            if tree and 'bark' not in material.name.lower():
                if face.index % 6:
                    continue
                middle = [sum(c[i] for c in corners) / len(corners) for i in range(3)]
                corners = [tuple(m + (c - m) * 2.3 for c, m in zip(corner, middle)) for corner in corners]
            if section == 'RunningWay' and min(abs(abs(x) - track_offset(a)) for x, _, a in corners) > 2.6:
                continue  # Rails of the branch line, which the app draws itself.
            if is_street:
                lo = min(c[2] for c in corners)
                if not start - 6 < sum(c[2] for c in corners) / len(corners) < end + 6 or abs(corners[0][0]) > 60:
                    continue
                parts = [corners]
            else:
                corners = clip(clip(corners, 2, start, 1), 2, end, -1)
                if len(corners) < 3:
                    continue
                if retaining:
                    nx, ny, nz = normal_of(corners)
                    middle = [sum(c[i] for c in corners) / len(corners) for i in range(3)]
                    pit = min((p for p in layout.get('pits', [])
                               if p[2] - .6 <= middle[2] <= p[3] + .6 and p[0] - .6 <= middle[0] <= p[1] + .6),
                              key=lambda p: p[1] - p[0], default=None)
                    toward = (pit[0] + pit[1]) / 2 if pit else 0
                    street = at(columns['street'], bisect_y(middle[2]))
                    # Only what shows from inside stays below ground.
                    hidden = nx * (middle[0] - toward) > .05
                    if obj.name.startswith(('Tunnel roof', 'Portal deck')):
                        hidden |= ny > .9
                    else:
                        hidden |= ny < -.9
                    if pit and obj.name.startswith('Subway stairs'):
                        foot = min(o[4] for o in layout['openings'])
                        hidden |= nz * (foot - middle[2]) < -.3
                    elif pit:
                        hidden |= nz * (middle[2] - (pit[2] + pit[3]) / 2) > .3
                    if hidden:
                        corners = clip(corners, 1, street - .55, 1)
                        if len(corners) < 3:
                            continue
                # The route bends vertically too, so long pieces need joints to follow it.
                lo, hi = min(c[2] for c in corners), max(c[2] for c in corners)
                step = 3 if group in {'01', '02', '03'} else 6
                cuts = [k * step for k in range(math.ceil((lo + .01) / step), math.floor((hi - .01) / step) + 1)] if hi - lo > step else []
                parts = [clip(clip(corners, 2, a, 1), 2, b, -1) for a, b in zip([lo, *cuts], [*cuts, hi])] if cuts else [corners]
            two_sided = tree or obj.type == 'FONT' or any(word in obj.name for word in TWO_SIDED) or not retaining
            add(section, material, two_sided, [part for part in parts if len(part) >= 3], face.use_smooth)
        evaluated.to_mesh_clear()

    dark = bpy.data.materials.get('Unlit opening') or bpy.data.materials.new('Unlit opening')
    dark.use_nodes = True
    surface = next(n for n in dark.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    surface.inputs['Base Color'].default_value = (.012, .012, .013, 1)
    surface.inputs['Roughness'].default_value = 1
    for x0, x1, y0, y1, along in layout.get('openings', []):
        add('Station', dark, True, [[(x0, y0, along), (x1, y0, along), (x1, y1, along), (x0, y1, along)]], False)
    if layout.get('tunnelEndM') is not None and not ramp or ramp:
        # The app's bore is wider than the surveyed opening. Close the difference where the two meet.
        along = end - .1 if ramp else start + .1
        a = track_offset(along) + 1.72
        opening, rim = [(a, -.6), (a, 4.55), (-a, 4.55), (-a, -.6)], [(6.2, -.6), (6.2, 6.8), (-6.2, 6.8), (-6.2, -.6)]
        add('Station', dark, True, [[(*opening[i], along), (*opening[i + 1], along), (*rim[i + 1], along), (*rim[i], along)]
                                    for i in range(3)], False)

    runtime = bpy.data.scenes.new(asset + ' runtime')
    bpy.context.window.scene = runtime
    parents = {}
    for (section, original, two_sided), (vertices, faces, smooth, _) in batches.items():
        if not faces:
            continue
        if section not in parents:
            parents[section] = bpy.data.objects.new(section, None)
            runtime.collection.objects.link(parents[section])
        material = original.copy()
        material.use_backface_culling = not two_sided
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

    out = ROOT / f'public/data/stations/{asset}-stadtbahn.glb.gz'
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / 'station.glb'
        bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True, export_lights=False,
                                  export_vertex_color='ACTIVE')
        out.write_bytes(gzip.compress(path.read_bytes(), compresslevel=8, mtime=0))
    counts = {s: sum(len(o.data.polygons) for o in runtime.objects if o.type == 'MESH' and o.parent == parents[s]) for s in parents}
    print('EXPORTED', out.name, out.stat().st_size, counts, 'meshes', len(runtime.objects))
    bpy.context.window.scene = source
    # Free the node names for the next model from this file.
    for obj in list(runtime.objects):
        bpy.data.objects.remove(obj)


def bisect_y(along):
    i = min(max(bisect.bisect_left(arc, along), 1), len(arc) - 1)
    return ys[i - 1] + (along - arc[i - 1]) / (arc[i] - arc[i - 1])


for obj in source.objects:
    if obj.type == 'FONT':
        obj.data.resolution_u = 1 if min(obj.dimensions.x, obj.dimensions.y) < .1 else 2
        obj.data.extrude = 0
bpy.context.view_layer.update()
hall = layout['hall']
export(layout['asset'], hall['startM'], hall['endM'], False, 'tunnelEndM' in layout)
if 'ramp' in layout:
    export(layout['ramp']['asset'], layout['ramp']['hall']['startM'], layout['ramp']['hall']['endM'], True, True)

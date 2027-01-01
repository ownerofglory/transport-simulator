"""Export a surface or cutting Stadtbahn stop as a route-relative GLB.

blender -b blender/stations/stuttgart-<asset>-stadtbahn.blend --python tools/export-surface-stations.py [-- "<name in surface-stations.json>"]

Every scene carries its surveyed tracks as `track_frame`: [north, left track x, right track x,
rail height, street height above the rails] per metre. The export takes the bend and gradient out
again, because the app bends each model along its own route, and moves both tracks to the spacing
the app runs its trains on. Olgaeck also writes its tunnel ramp as a model of its own.

Stops with a `cutting` lie below the street. The app hides its own ground there, so their model
brings the streets, houses and trees of the whole scene. The two levels of Ruhbank share one scene.
"""
import bisect
import gzip
import json
import math
import sys
import tempfile
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
STATIONS = ROOT / 'src/world/stations/styles/vvs'
source = bpy.context.scene
NAME = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else source.name.split(' · ')[0]
layout = json.loads((STATIONS / 'configs/surface-stations.json').read_text())[NAME]
catalog = json.loads((STATIONS / 'configs/vvs-stadtbahn-stations.json').read_text())['stations']


RENAMED = {
    'Flanged rail web': 'Rail web', 'Baseplates': 'Rail fastenings', 'Weathered sleepers': 'Concrete sleepers',
    'Gleis ': 'Track ballast bed', 'Angular granite ballast stones': 'Ballast stones',
    'Continuous overhead contact wire': 'Contact wire', 'Overhead contact wire droppers': 'Dropper wires',
    'Soffit catenary brackets': 'Cantilever brackets', 'Fine tactile ridges': 'Tactile ribs',
    'Distant unlit tunnel': 'Tunnel darkness', 'Twin-track tunnel approaches': 'Tunnel walls',
    'Tunnel maintenance paths': 'Tunnel walkways',
}


def adopt_southward_scene():
    """Sillenbuch was modelled with +y away from Stuttgart, its own object names and curves. Match the other stops."""
    turn = Matrix.Rotation(math.pi, 4, 'Z')
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in [o for o in source.objects if o.users_collection[0].name[:2] not in {'06', '07'}]:
        if obj.type == 'CURVE':
            mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph))
            solid = bpy.data.objects.new(obj.name, mesh)
            solid.matrix_world = obj.matrix_world
            obj.users_collection[0].objects.link(solid)
            bpy.data.objects.remove(obj)
            obj = solid
        elif obj.type == 'FONT':
            obj.data.resolution_u = 2
        obj.matrix_world = turn @ obj.matrix_world
        name = next((new for old, new in RENAMED.items() if obj.name.startswith(old)), None)
        if name:
            obj.name = name
    bpy.context.view_layer.update()
    # Plain transparency. Real transmission would cost the browser a second render pass.
    glass = next(n for n in bpy.data.materials['Clear glass with blue-grey reflections'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    glass.inputs['Transmission Weight'].default_value = 0
    glass.inputs['Alpha'].default_value = .22
    rails = []
    for obj in source.objects:
        if obj.name.startswith('Polished rail heads'):
            sums = {}
            for v in obj.data.vertices:
                p = obj.matrix_world @ v.co
                total = sums.setdefault(round(p.y, 2), [0, 0])
                total[0] += p.x
                total[1] += 1
            rails.append(sorted((y, x / n) for y, (x, n) in sums.items()))
    rails.sort(key=lambda rail: rail[len(rail) // 2][1])

    def x_at(rail, y):
        i = min(max(bisect.bisect_left(rail, (y,)), 1), len(rail) - 1)
        (y0, x0), (y1, x1) = rail[i - 1], rail[i]
        return x0 + (x1 - x0) * (y - y0) / (y1 - y0)

    street = 7.42
    return [[y, (x_at(rails[0], y) + x_at(rails[1], y)) / 2, (x_at(rails[2], y) + x_at(rails[3], y)) / 2, 0, street]
            for y in range(-103, 104)]


# Its approaches are one bore for both tracks, like the app's own.
TWIN_BORE = 'track_frame' not in source
frame = adopt_southward_scene() if TWIN_BORE else json.loads(source['track_frame'])
if 'frameTracks' in layout:
    left, right = ({row[0]: row for row in json.loads(source['tracks'])[track]} for track in layout['frameTracks'])
    frame = [[y, left[y][1], right[y][1], left[y][2], 0] for y in sorted(left.keys() & right.keys())]
CUTTING = layout.get('cutting')

# Keep in step with trackLayout.ts.
BASE_TRACK, CAR_HALF, END_CLEARANCE, TAPER = 2.1, 1.3, 4, 30
platform = catalog[layout.get('stop', NAME)]['platform']
ISLAND = platform['layout'] == 'island' and not set(layout['lines']) & set(platform.get('sideLines', []))
# Platform edge, coping and guidance strips keep their real size. Only the paving between them stretches.
RIGID = 2.4 if ISLAND else 1.5

RUNNING_WAY = ('Rail foot', 'Rail web', 'Polished rail heads', 'Concrete sleepers', 'Rail fastenings', 'Track ballast bed',
               'Grassed track bed', 'Ballast stones', 'Track bed kerbs')
OVERHEAD = ('Overhead line masts', 'Mast foundations', 'Cantilever', 'Insulators', 'Contact wire', 'Catenary wire', 'Dropper')
# Hidden below the street, or finer than the browser can show.
DROPPED = ('Subway floor', 'Subway ceiling', 'Subway walls', 'Subway light', 'Tunnel darkness', 'Tactile ribs', 'Street rail',
           'Grass blades', 'Distant ground', 'Hedge leaves', 'Rail fastenings', 'GT4')
# Nothing may show through the ground, so the outer faces of walls below the street are left out.
RETAINING = ('Cutting walls', 'Ramp retaining walls', 'Tunnel walls', 'Stairwell walls', 'Stair side walls', 'Tunnel roof',
             'Portal deck', 'Subway stairs')
TWO_SIDED = ('Lawns', 'Pavement', 'glazing', 'Glazed', 'soffit', 'Leaf', 'leaves', 'Street tree', 'wings', 'markings', 'asphalt', 'paving')
THINNED = {'Ballast stones': (4, 7), 'Climbing plant leaves': (1, 4), 'Meadow flowers': (6, 4)}
FLOOR_HEIGHT = -.32
VERTEX_TINT = ('concrete', 'pavers', 'pavement', 'ballast', 'façade', 'grass', 'slabs')
DARKENED = ('White precast', 'Warm grey board', 'Fine grey surface', 'White granite', 'Red concrete', 'Rose', 'White ribbed', 'Board-formed', 'Light grey', 'Modern', 'Historic', 'Pale', 'Crossing', 'Granite', 'Concrete')
LEAVES = ('Fresh', 'Leaf', 'Foliage')
OTHER_TRACKS = layout.get('otherTracks', False)
thinning = layout.get('treeThinning', 6)
leaf_scale = 2.3 * math.sqrt(thinning / 6)

ys = [row[0] for row in frame]
centre = [(row[1] + row[2]) / 2 for row in frame]
arc = [0.0]
for a, b in zip(centre, centre[1:]):
    arc.append(arc[-1] + math.hypot(1, b - a))
# A second track pair can have its boarding position elsewhere in the shared scene.
origin = arc[ys.index(layout.get('originM', 0))]
arc = [value - origin for value in arc]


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
    if CUTTING and layout.get('terminus') and along < 0:
        along = 0  # The tracks end at the platform, and the forecourt behind it keeps its width.
    full = platform.get('spreadLengthM', platform['lengthM']) / 2 + END_CLEARANCE
    return BASE_TRACK + (platform['widthM'] / 2 + CAR_HALF - BASE_TRACK) * (1 - smoothstep((abs(along) - full) / TAPER))


def interpolate(knots, x):
    for (x0, y0), (x1, y1) in zip(knots, knots[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * max(0, (x - x0) / (x1 - x0))
    return knots[-1][1]


def coordinates(p, ramp, upright=False):
    """Blender position to (left of the route, height above the rails, along the route)."""
    y = p.y
    for _ in range(6):
        # Foot of the perpendicular on the bent centre line.
        slope = at(centre, y + .5) - at(centre, y - .5)
        y += ((p.x - at(centre, y)) * slope + p.y - y) / (1 + slope * slope)
    slope = at(centre, y + .5) - at(centre, y - .5)
    lateral = (p.x - at(centre, y) - (p.y - y) * slope) / math.sqrt(1 + slope * slope)
    along = at(arc, y)
    cosine = 1 / math.sqrt(1 + slope * slope)
    half = (at(columns['right'], y) - at(columns['left'], y)) / 2 * cosine
    offset = track_offset(along)
    side, distance = math.copysign(1, lateral), abs(lateral)
    inner, target = max(half - RIGID, .05), max(offset - RIGID, .05)
    if not (upright and distance < .45):  # Posts between the tracks keep their thickness.
        distance = distance - half + offset if distance >= inner else distance * target / inner
    height = p.z - at(columns['rail'], p.y)  # The scenes set heights by y, not by the foot of the perpendicular.
    if ramp:
        # The app's tunnel lies deeper than the surveyed one. Stretch the walls, not the portal opening.
        street, depth = at(columns['street'], y), interpolate(layout['ramp']['depth'], along)
        pivot = min(4.75, street * .8)
        if height > pivot:
            height = (depth + height - street if height >= street
                      else pivot + (height - pivot) * (depth - pivot) / max(street - pivot, .01))
    return side * distance, height, along


def covered(corner):
    """Keep the ground above the app's tunnel roof, which is higher than the surveyed one where a tunnel lies shallow."""
    x, height, along = corner
    if CUTTING['startM'] <= along <= CUTTING['endM'] or height < 3.5:
        return corner  # Open cutting, or its floor and slopes at the mouth.
    lift = max(0, layout['coverM'] - height) * (1 - smoothstep((abs(x) - 6) / 10))
    return x, height + lift, along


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


def on_outline(x, y, ring):
    "inside a house or on its walls, where the windows and cornices are"
    inside, near = False, False
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
        inside ^= (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax
        t = min(1, max(0, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / (math.dist((ax, ay), (bx, by)) ** 2 or 1)))
        near |= math.hypot(ax + t * (bx - ax) - x, ay + t * (by - ay) - y) < .6
    return inside or near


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
    pits, torn = [], 0
    mapped, mapped_trees = layout.get('mappedBuildings', []), layout.get('mappedTrees', [])
    designed = layout.get('designedHouses', [])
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
        tree = obj.name.startswith(('Street tree', 'Platform conifer'))
        # Only the running way and the bores end where the app takes over. The street goes on above them.
        bounded = not CUTTING or obj.name.startswith(('Tunnel', *RUNNING_WAY, *OVERHEAD))
        # The short bores of a cutting are seen from inside only, so they stay complete and two-sided.
        retaining = obj.name.startswith(RETAINING) and not (CUTTING and obj.name.startswith('Tunnel'))
        fold, keep = next((v for k, v in THINNED.items() if obj.name.startswith(k)), (1, 1))
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        reach = 45 if surroundings else 0
        points = [obj.matrix_world @ v.co for v in mesh.vertices]
        near = [CUTTING or start - 2 <= at(arc, p.y) <= end + 2 for p in points]
        if not any(near):
            evaluated.to_mesh_clear()
            continue
        upright = obj.name.startswith(('Overhead line masts', 'Mast foundations', 'Platform lamp posts'))
        positions = [coordinates(p, ramp, upright) if inside or is_street else None for p, inside in zip(points, near)]
        for face in mesh.polygons:
            if face.index // fold % keep:
                continue
            material = mesh.materials[face.material_index]
            corners = [positions[i] or coordinates(points[i], ramp, upright) for i in face.vertices]
            if is_street and CUTTING:
                # Behind a tight bend one place has two positions along the track, which tears faces apart.
                original = [points[i] for i in face.vertices]
                if any(math.dist(p, q) > 1.6 * math.dist(v, w) + 1.5 for p, q, v, w in
                       zip(corners, corners[1:] + corners[:1], original, original[1:] + original[:1])):
                    torn += 1
                    if '--torn' in sys.argv: print('TORN', obj.name, [round(sum(p[a] for p in original) / len(original)) for a in (0, 1)])
                    continue
            if not CUTTING and abs(corners[0][0]) > 9 and (obj.name.startswith('Bench') or group == '03' and not layout.get('pits')):
                continue  # Park benches and garden walls stand on ground that only the scene has.
            if tree and CUTTING and 'bark' in material.name.lower() and face.area < .08:
                continue  # Twigs inside the crown.
            if tree and 'bark' not in material.name.lower():
                if face.index % thinning:
                    continue
                middle = [sum(c[i] for c in corners) / len(corners) for i in range(3)]
                corners = [tuple(m + (c - m) * leaf_scale for c, m in zip(corner, middle)) for corner in corners]
            if is_street and 'coverM' in layout:
                corners = [covered(corner) for corner in corners]
            part_of, limited = section, bounded
            if is_street and mapped and obj.name.startswith(('Building façades', 'Façade ', 'Flat roofs', 'Ribbon window bands', 'Window panes')):
                x, y = (sum(points[i][axis] for i in face.vertices) / len(corners) for axis in (0, 1))
                if any(x0 < x < x1 and y0 < y < y1 for x0, x1, y0, y1 in mapped):
                    part_of = 'MappedBuildings'
            if designed and group == '09' and not tree:
                x, y = (sum(points[i][axis] for i in face.vertices) / len(corners) for axis in (0, 1))
                if any(on_outline(x, y, ring) for ring in designed):
                    part_of = 'MappedBuildings'
            if tree and mapped_trees:  # whole trees, so that no crown is cut in half
                x, y = (sum(p[axis] for p in points) / len(points) for axis in (0, 1))
                if any(x0 < x < x1 and y0 < y < y1 for x0, x1, y0, y1 in mapped_trees):
                    part_of = 'MappedBuildings'
            if section == 'RunningWay' and min(abs(abs(x) - track_offset(a)) for x, _, a in corners) > (1.9 if OTHER_TRACKS else 2.6):
                if not OTHER_TRACKS:
                    continue  # Rails of the branch line, which the app draws itself.
                part_of, limited = 'Station', not CUTTING
            if is_street:
                lo = min(c[2] for c in corners)
                if not CUTTING and (not start - 6 < sum(c[2] for c in corners) / len(corners) < end + 6 or abs(corners[0][0]) > 60):
                    continue
                parts = [corners]
            else:
                if limited:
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
            if part_of == 'RunningWay' and layout.get('terminus'):
                # Lines that end here have no rails of their own behind the stop.
                add('RunningWaySouth', material, two_sided, [p for p in parts if max(c[2] for c in p) <= .01], face.use_smooth)
                parts = [p for p in parts if max(c[2] for c in p) > .01]
            add(part_of, material, two_sided, [part for part in parts if len(part) >= 3], face.use_smooth)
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

    if CUTTING:
        # The app hides its ground here, so the space between and beside the two ballast beds needs a floor.
        floor = next(m for m in bpy.data.materials if m.name in ('Grey-brown track ballast bed', 'Grey track ballast', 'Red porphyry ballast', 'Grassed track'))
        beside = 3.4 if TWIN_BORE else 1.9
        steps = [start + (end - start) * k / 60 for k in range(61)]
        between = [p for p in layout.get('pits', []) if p[0] < 0 < p[1]]
        steps = sorted({*steps, *(a for p in between for a in p[2:4])})
        for a0, a1 in zip(steps, steps[1:]):
            r0, r1 = track_offset(a0) + beside, track_offset(a1) + beside
            # Leave ramps and stairs between the tracks open.
            pit = next((p for p in between if p[2] <= (a0 + a1) / 2 <= p[3]), None)
            strips = [(-r0, pit[0], -r1, pit[0]), (pit[1], r0, pit[1], r1)] if pit else [(-r0, r0, -r1, r1)]
            add('Station', floor, True, [[(x0, FLOOR_HEIGHT, a0), (x1, FLOOR_HEIGHT, a0), (x3, FLOOR_HEIGHT, a1), (x2, FLOOR_HEIGHT, a1)]
                                         for x0, x1, x2, x3 in strips], False)
        if TWIN_BORE:
            # The vault is wider than the bores it opens into. Close the ends of the hall around them.
            vault = next(m for m in bpy.data.materials if m.name.startswith('Warm grey board-marked'))
            for a in (-54.9, 54.9):
                w = track_offset(a) + 2.25
                for side in (-1, 1):
                    add('Station', vault, True, [[(side * x, y, a) for x, y in shape] for shape in (
                        [(w, -.6), (w + 2, -.6), (w + 2, 7.4), (w, 7.4)],
                        [(w, 2.9), (w, 5.14), (w - 1.65, 5.14)], [(0, 5.1), (w, 5.1), (w, 7.4), (0, 7.4)])], False)
        # The same between the tracks of the other level.
        tracks = json.loads(source['tracks']) if OTHER_TRACKS else {}
        for name in tracks:
            other = name.replace(' left', ' right')
            if other == name or other not in tracks or name in layout.get('frameTracks', ['U7/U8 left']):
                continue
            left, right = ({round(row[0]): row for row in tracks[n]} for n in (name, other))
            rows = [[coordinates(Vector((row[1], row[0], row[2] + FLOOR_HEIGHT)), False) for row in (left[y], right[y])]
                    for y in sorted(left.keys() & right.keys()) if start - 40 < y < end + 40]
            add('Station', floor, True, [[a[0], a[1], b[1], b[0]] for a, b in zip(rows, rows[1:])], False)

    # The app's single bore spans both tracks. Close it around the two surveyed openings.
    walled = CUTTING is not None and not TWIN_BORE
    for along, inward in [(start, .1)] * (walled and CUTTING['startM'] > start) + [(end, -.1)] * (walled and CUTTING['endM'] < end):
        a = along + inward
        inner, outer = track_offset(a) - 1.8, track_offset(a) + 1.8
        top = min(7.4, at(columns['street'], bisect_y(a)) - .4)  # Stays below the street.
        for x0, x1, y0, y1 in ((-inner, inner, -.6, 4.6), (outer, outer + 4, -.6, 4.6), (-outer - 4, -outer, -.6, 4.6),
                               (-outer - 4, outer + 4, 4.6, max(4.7, top))):
            add('Station', dark, True, [[(x0, y0, a), (x1, y0, a), (x1, y1, a), (x0, y1, a)]], False)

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
    print('EXPORTED', out.name, out.stat().st_size, counts, 'meshes', len(runtime.objects), 'torn', torn)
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
export(layout['asset'], hall['startM'], hall['endM'], False, 'tunnelEndM' in layout or CUTTING is not None)
if 'ramp' in layout:
    export(layout['ramp']['asset'], layout['ramp']['hall']['startM'], layout['ramp']['hall']['endM'], True, True)

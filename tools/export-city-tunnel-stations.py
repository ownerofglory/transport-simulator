"""Export a Stuttgart city tunnel station from the open .blend as a track-relative GLB."""
import gzip
import math
import operator
import tempfile
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
source = bpy.context.scene
STATIONS = {
    'Börsenplatz · Stadtbahn': ('boersenplatz', -72, 72),
    'Rathaus · Stadtbahn': ('rathaus', -96, 96),
    'Österreichischer Platz · Stadtbahn': ('oesterreichischer-platz', -65, 65),
    'Marienplatz · Stadtbahn': ('marienplatz', -65, 65),
    'Neckartor · Stadtbahn': ('neckartor', -57, 91),
    'Stadtbibliothek · Stadtbahn': ('stadtbibliothek', -72, 72),
}
asset, start, end = STATIONS[source.name]
is_rathaus = asset == 'rathaus'

RAILS = ('Flanged rail web', 'Polished rail head', 'Wooden sleepers', 'Baseplates',
         'Grey granite grains', 'Oxidised rail webs', 'Polished rail heads', 'Track sleepers',
         'Rail fastenings', 'Ballast surface aggregate', 'Track formation',
         'Rail web', 'Weathered sleepers', 'Angular aggregate stones',
         'Granite ballast beds', 'Individual ballast aggregate')
DETAIL = ('Grey granite grains', 'Ballast surface aggregate', 'Angular aggregate stones', 'Individual ballast aggregate')


def authored_center(y):
    # Reverse the baked curve before attaching the scene to a route.
    if asset == 'stadtbibliothek':
        return math.copysign(.0053 * max(0, abs(y) - 38) ** 2, y)
    if asset == 'neckartor':
        u = max(-58, min(67, y + 11))
        return .00262 * u * u + .035 * u + (y + 11 - u) * (.00524 * u + .035)
    if asset in {'marienplatz', 'oesterreichischer-platz'}:
        approach = max(0, abs(y) - 36)
        if asset == 'marienplatz':
            north, south, base = -1.32, .44, .00018
        else:
            north, south, base = 1, -.65, .00034
        bend = (north if y > 0 else south) * (.00165 * min(approach, 56) ** 2 + .1848 * max(0, approach - 56))
        return base * max(-46, min(46, y)) ** 2 + bend
    shifted = y + 8 if is_rathaus else y
    u = min(66, max(-66, shifted))
    curve, slope = (.0032, .006) if is_rathaus else (.004, .034)
    return curve * u * u + slope * u + (shifted - u) * (2 * curve * u + slope)


def track_centers(y):
    if not is_rathaus:
        half_gap = {'boersenplatz': 2, 'stadtbibliothek': 2.08}.get(asset, 2.1)
        return (-half_gap, half_gap)
    if y < -60:
        offsets = (-12.5, -4.7, 1.9)
        t = (min(66, -y - 60) / 66) ** 2
    else:
        offsets = (-.95, 2.1, 6.6)
        t = (min(66, max(0, y - 63)) / 66) ** 2
    return tuple(x + dx * t for x, dx in zip((-5.62, -1.34, 7.66), offsets))


def clip(points, y, keep):
    result = []
    for a, b in zip(points, points[1:] + points[:1]):
        if keep(a.y, y):
            result.append(a)
        if keep(a.y, y) != keep(b.y, y):
            result.append(a.lerp(b, (y - a.y) / (b.y - a.y)))
    return result


def sections(points, start, end):
    lo = max(start, min(p.y for p in points))
    hi = min(end, max(p.y for p in points))
    if hi < lo:
        return
    points = clip(clip(points, start, operator.ge), end, operator.le)
    if hi - lo <= 4:
        yield points
        return
    for y in range(math.floor(lo / 3) * 3, math.ceil(hi / 3) * 3, 3):
        yield clip(clip(points, y, operator.ge), y + 3, operator.le)


def coordinates(point):
    x, y, z = point
    local_x = x - authored_center(y)
    if is_rathaus and y < -60:
        # Running height comes from the route profile in both browser views.
        blend = min(1, max(0, (local_x - 4.65) / .55))
        z += 4.82 * ((-y - 60) / 66) ** 2 * blend
    return -local_x, -y, z


batches = {}
for obj in source.objects:
    if obj.type == 'FONT':
        obj.data.resolution_u = 2
        obj.data.extrude = 0

bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
for obj in source.objects:
    if obj.type not in {'MESH', 'CURVE', 'FONT'} or any(c.name.startswith('07') for c in obj.users_collection):
        continue
    # Marienplatz's illustrative plaza shares space with the app's georeferenced surface and Zacke.
    if asset == 'marienplatz' and any(c.name.startswith('08') for c in obj.users_collection):
        continue
    if asset == 'stadtbibliothek' and any(c.name.startswith('08') for c in obj.users_collection):
        continue
    if obj.name.startswith(('Dark termination beyond displayed section', 'Tunnel depth backdrop', 'Shadow at end of modelled bore', 'Distant tunnel shadows')):
        continue
    rails = obj.name.startswith(RAILS) or ' · ballast bed' in obj.name or ' · Ballast' in obj.name
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    points = [obj.matrix_world @ v.co for v in mesh.vertices]
    for face in mesh.polygons:
        if obj.name.startswith(DETAIL) and face.index // 6 % 5:
            continue
        polygon = [points[i] for i in face.vertices]
        y = sum(p.y for p in polygon) / len(polygon)
        section = 'Station'
        if rails:
            x = sum(p.x - authored_center(p.y) for p in polygon) / len(polygon)
            track = min(enumerate(track_centers(y), 1), key=lambda t: abs(t[1] - x))[0]
            section = f'Track{track}'
        material = mesh.materials[face.material_index]
        vertices, faces, smooth, known = batches.setdefault((section, material), ([], [], [], {}))
        for part in sections(polygon, start, end):
            indices = []
            for p in part:
                coords = coordinates(p)
                key = (*(round(c, 5) for c in coords), face.use_smooth)
                if key not in known:
                    known[key] = len(vertices)
                    vertices.append(coords)
                indices.append(known[key])
            indices = list(dict.fromkeys(indices))
            if len(indices) >= 3:
                faces.append(indices)
                smooth.append(face.use_smooth)
    evaluated.to_mesh_clear()

export = bpy.data.scenes.new(source.name + ' · Runtime')
bpy.context.window.scene = export
parents = {}
for (section, material), (vertices, faces, smooth, _) in batches.items():
    if not faces:
        continue
    if section not in parents:
        parents[section] = bpy.data.objects.new(section, None)
        export.collection.objects.link(parents[section])
    material = material.copy()
    nodes, links = material.node_tree.nodes, material.node_tree.links
    bsdf = next(node for node in nodes if node.type == 'BSDF_PRINCIPLED')
    for socket in [bsdf.inputs['Base Color'], bsdf.inputs['Normal']]:
        for link in list(socket.links):
            links.remove(link)
    name = material.name.lower()
    if any(term in name for term in ('glazing', 'lift safety glass', 'clear glazed')) and 'frosted' not in name:
        bsdf.inputs['Transmission Weight'].default_value = 0
        bsdf.inputs['Alpha'].default_value = .24
    mesh = bpy.data.meshes.new(section + ' · ' + material.name)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.polygons.foreach_set('use_smooth', smooth)
    mesh.validate(verbose=False)
    mesh.update()
    if any(key in material.name.lower() for key in ['concrete', 'ballast', 'granite', 'platform flags', 'terracotta floor', 'square stone tiles']):
        colors = mesh.color_attributes.new(name='Surface variation', type='BYTE_COLOR', domain='POINT')
        rgb = []
        for x, y, z in vertices:
            tone = .88 + .07 * math.sin(13*x + 17*y + 11*z) + .05 * math.cos(23*x - 19*y)
            rgb.extend((tone, tone, tone, 1))
        colors.data.foreach_set('color', rgb)
        mesh.color_attributes.active_color = colors
    obj = bpy.data.objects.new(mesh.name, mesh)
    export.collection.objects.link(obj)
    obj.parent = parents[section]

assert set(parents) == ({'Station', 'Track1', 'Track2', 'Track3'} if is_rathaus else {'Station', 'Track1', 'Track2'})
out = ROOT / f'public/data/stations/{asset}-stadtbahn.glb.gz'
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / 'station.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True,
                             export_lights=False, export_texcoords=False, export_vertex_color='ACTIVE')
    out.write_bytes(gzip.compress(path.read_bytes(), compresslevel=8, mtime=0))
bpy.context.window.scene = source
bpy.data.batch_remove(ids={export, *export.objects})
print(out, out.stat().st_size)

"""Export the EnBW City scene as a route-relative GLB.

blender -b blender/stations/stuttgart-enbw-city-stadtbahn.blend --python tools/export-enbw-city.py
"""
import gzip
import math
import operator
import tempfile
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'public/data/stations/enbw-city-stadtbahn.glb.gz'
START, END = -104, 80
source = bpy.context.scene
assert source.name == 'EnBW City · Stadtbahn'

RAILS = ('Gleis ', 'Flanged rail web', 'Polished rail heads', 'Weathered sleepers', 'Baseplates',
         'Rail fastenings', 'Angular aggregate stones')
# Keep one face group in N: (faces per item, N).
THINNED = {'Angular aggregate stones': (4, 5), 'Rail fastenings': (6, 2)}
EXCLUDE = ('Shadow at end of modelled bore',)
AUTHORED_TRACK_M = 5.84
VERTEX_TINT = ('concrete', 'flags', 'paving', 'ballast', 'stair stone', 'verge')


def smoothstep(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def coordinates(point, is_street, is_track):
    x, y, z = point
    # Match the simulator's 80 m island and 30 m approach taper at both ends.
    track = 5.8 - 3.7 * smoothstep((abs(y) - 44) / 30)
    side = abs(x)
    # Track gauge and outside clearance stay rigid. The street absorbs the shift.
    weight = min(1, side / 4.3) if side < 8.7 else max(0, 1 - (side - 8.7) / 4.3)
    if is_street and y > -66:
        weight *= smoothstep((-y - 56) / 10)
    side += (track - AUTHORED_TRACK_M) * weight
    if not is_track and y < -66.5 and z > 0:
        # The route climbs out of the south ramp, so its walls run down to the rails.
        z *= 1 - .93 * smoothstep((-66.5 - y) / 37.5)
    if is_street and abs(x) > 29:
        z = min(z, 0) - .7  # Bank the outer verge down to the terrain.
    return -math.copysign(side, x), -y, z


def clip(face, plane, keep):
    result = []
    for a, b in zip(face, face[1:] + face[:1]):
        if keep(a.y, plane):
            result.append(a)
        if keep(a.y, plane) != keep(b.y, plane):
            result.append(a.lerp(b, (plane - a.y) / (b.y - a.y)))
    return result


def sections(face):
    lo = min(p.y for p in face)
    hi = max(p.y for p in face)
    if hi < START or lo > END:
        return
    face = clip(clip(face, START, operator.ge), END, operator.le)
    if hi - lo <= 4:
        yield face
        return
    for start in range(math.floor(max(lo, START) / 3) * 3, math.ceil(min(hi, END) / 3) * 3, 3):
        yield clip(clip(face, start, operator.ge), start + 3, operator.le)


def image_node(material):
    return next((n for n in material.node_tree.nodes if n.type == 'TEX_IMAGE'), None)


for obj in source.objects:
    if obj.type == 'FONT':
        obj.data.resolution_u = 2
        obj.data.extrude = 0
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
batches = {}
for obj in source.objects:
    if obj.type not in {'MESH', 'FONT'} or obj.name.startswith(EXCLUDE):
        continue
    collection = obj.users_collection[0].name[:2]
    if collection == '07':
        continue
    is_tree = obj.name.startswith('Street maple')
    if is_tree and abs(obj.location.x) > 10:
        continue
    is_street = collection == '08'
    is_track = obj.name.startswith(RAILS) or obj.name.startswith('Overhead')
    section = 'RunningWay' if obj.name.startswith(RAILS) else 'Station'
    group, keep = next((v for k, v in THINNED.items() if obj.name.startswith(k)), (1, 1))
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    positions = [obj.matrix_world @ v.co for v in mesh.vertices]
    for face in mesh.polygons:
        if face.index // group % keep:
            continue
        material = mesh.materials[face.material_index]
        points = [positions[i] for i in face.vertices]
        if is_tree and material.name.startswith('Maple leaves'):
            if face.index % 4:
                continue
            middle = sum(points[1:], points[0]) / len(points)
            points = [middle + (p - middle) * 1.8 for p in points]
        uv_of = None
        if image_node(material):
            layer = mesh.uv_layers.active.data
            uvs = [layer[i].uv for i in face.loop_indices]
            (y0, u0), (y1, u1) = (min((p.y, uv.x) for p, uv in zip(points, uvs)),
                                  max((p.y, uv.x) for p, uv in zip(points, uvs)))
            z0, z1 = min(p.z for p in points), max(p.z for p in points)

            def uv_of(p):
                return u0 + (p.y - y0) / (y1 - y0) * (u1 - u0), (p.z - z0) / (z1 - z0)
        vertices, polygons, smooth, index, uv_values = batches.setdefault((section, material), ([], [], [], {}, []))
        for part in sections(points):
            polygon = []
            for p in part:
                position = coordinates(p, is_street, is_track)
                uv = uv_of(p) if uv_of else None
                key = (*(round(c, 5) for c in position), face.use_smooth, uv)
                if key not in index:
                    index[key] = len(vertices)
                    vertices.append(position)
                    uv_values.append(uv)
                polygon.append(index[key])
            polygon = list(dict.fromkeys(polygon))
            if len(polygon) >= 3:
                polygons.append(polygon)
                smooth.append(face.use_smooth)
    evaluated.to_mesh_clear()

# The browser's bore is arched, so its haunches would leave sky in the corners of the modelled box.
arch = [(4.05, -.5), (4.05, 2.6)] + [(4.05 * math.cos(a), 2.6 + 2.45 * math.sin(a))
                                     for a in (math.pi * i / 12 for i in range(1, 12))] + [(-4.05, 2.6), (-4.05, -.5)]
rim = [(6, -.5), (6, 2.6)] + [(6 * math.cos(a), 2.6 + 4 * math.sin(a))
                              for a in (math.pi * i / 12 for i in range(1, 12))] + [(-6, 2.6), (-6, -.5)]
lining = next(key for key in batches if key[1].name.startswith('Darkened concrete tunnel bore'))
vertices, polygons, smooth, _, uv_values = batches[lining]
first = len(vertices)
vertices += [(x, -78.3, z) for x, z in arch + rim]
uv_values += [None] * 2 * len(arch)
for i in range(first, first + len(arch) - 1):
    polygons.append([i, i + 1, i + 1 + len(arch), i + len(arch)])
    smooth.append(False)

export = bpy.data.scenes.new('EnBW City Runtime')
bpy.context.window.scene = export
parents = {}
for (section, original), (vertices, faces, smooth, _, uv_values) in batches.items():
    if not faces:
        continue
    if section not in parents:
        parents[section] = bpy.data.objects.new(section, None)
        export.collection.objects.link(parents[section])
    material = original.copy()
    nodes, links = material.node_tree.nodes, material.node_tree.links
    surface = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    mesh = bpy.data.meshes.new(section + ' · ' + original.name)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.polygons.foreach_set('use_smooth', smooth)
    if original.name.startswith(('Weathered grey', 'Curved shell', 'Pale exposed', 'Street-level', 'Light grey stair')):
        # The browser adds a baked fill on top of its own lights, which bleaches mid-grey concrete and stone.
        colour = surface.inputs['Base Color'].default_value
        colour[:3] = [c * .55 for c in colour[:3]]
    texture = image_node(material)
    if texture:
        image = texture.image.copy()
        image.scale(1216, 320)
        texture.image = image
        layer = mesh.uv_layers.new(name='UVMap').data
        for loop in mesh.loops:
            layer[loop.index].uv = uv_values[loop.vertex_index]
    else:
        # Procedural Blender textures cannot be exported. Keep their base colour and tint per vertex.
        for socket in (surface.inputs['Base Color'], surface.inputs['Normal']):
            for link in list(socket.links):
                links.remove(link)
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
                              export_vertex_color='ACTIVE', export_image_format='JPEG', export_image_quality=82)
    OUT.write_bytes(gzip.compress(path.read_bytes(), compresslevel=8, mtime=0))
faces = sum(len(o.data.polygons) for o in export.objects if o.type == 'MESH')
print(OUT, OUT.stat().st_size, 'faces', faces, 'meshes', len(export.objects))
for o in sorted((o for o in export.objects if o.type == 'MESH'), key=lambda o: -len(o.data.polygons))[:8]:
    print(len(o.data.polygons), o.name)
bpy.context.window.scene = source
bpy.data.batch_remove(ids={export, *export.objects})

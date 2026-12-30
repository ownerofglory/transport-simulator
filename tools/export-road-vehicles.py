"""Export the road vehicle kit as one GLB with a near and a far version of each vehicle.

blender -b blender/traffic/german-road-vehicles.blend --python tools/export-road-vehicles.py
"""
import gzip
import json
import math
import struct
import tempfile
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'public/data/vehicles/road-traffic.glb.gz'
# Parts the app recolours or lights; everything else shares one vertex-coloured mesh.
LIVE = {'Paint': 'paint', 'Glass': 'glass', 'Headlamps': 'headlamps', 'Tail lamps': 'taillamps', 'cargo': 'cargo'}
FAR_RATIO = {'paint': .16, 'glass': .3, 'headlamps': .45, 'taillamps': .45, 'cargo': 1, 'fittings': .16}
export = bpy.data.scenes.new('Runtime')
blank = bpy.data.materials.new('Runtime')


def slug(name):
    return name.lower().replace(' ', '-')


def tone(material):
    bsdf = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    return tuple(bsdf.inputs['Base Color'].default_value)


def merged(name, sources, parent, lift=0., extra=()):
    vertices, faces, smooth, colors, sharp = [], [], [], [], set()
    for obj, matrix in sources:
        mesh, start = obj.data, len(vertices)
        normals = [n.vector for n in mesh.vertex_normals]
        vertices += [matrix @ (v.co + normals[v.index] * lift) for v in mesh.vertices]
        for face in mesh.polygons:
            faces.append([start + i for i in face.vertices])
            smooth.append(face.use_smooth)
            colors += [tone(mesh.materials[face.material_index])] * len(face.vertices)
        sharp |= {tuple(sorted(start + i for i in e.vertices)) for e in mesh.edges if e.use_edge_sharp}
    for points, color in extra:
        start = len(vertices)
        vertices += points
        n = len(points) // 2
        faces += [[start + i, start + (i + 1) % n, start + n + (i + 1) % n, start + n + i] for i in range(n)]
        faces += [[start + i for i in reversed(range(n))], [start + n + i for i in range(n)]]
        smooth += [False] * (n + 2)
        colors += [color] * (n * 6)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(blank)
    mesh.polygons.foreach_set('use_smooth', smooth)
    for edge in mesh.edges:
        edge.use_edge_sharp = tuple(sorted(edge.vertices)) in sharp
    if name.endswith(('fittings', 'wheel')):
        layer = mesh.color_attributes.new(name='Color', type='BYTE_COLOR', domain='CORNER')
        layer.data.foreach_set('color', [c for color in colors for c in color])
        mesh.color_attributes.active_color = layer
    obj = bpy.data.objects.new(name, mesh)
    export.collection.objects.link(obj)
    obj.parent = parent
    return obj


def far_wheel(wheel, matrix):
    """An eight-sided tyre with a paler hub, enough for a distant silhouette."""
    xs = [v.co.x for v in wheel.data.vertices]
    radius = max(v.co.z for v in wheel.data.vertices)
    rim = tone(next(m for m in wheel.data.materials if 'alloy' in m.name))
    out = []
    for r, x0, x1, color in ((radius, min(xs), max(xs) - .02, (.014, .014, .015, 1)), (radius * .6, max(xs) - .04, max(xs), rim)):
        ring = [(r * math.cos(a), r * math.sin(a)) for a in [math.tau * (i + .5) / 10 for i in range(10)]]
        out.append(([matrix @ Vector((x, y, z)) for x in (x0, x1) for y, z in ring], color))
    return out


bpy.context.view_layer.update()
report = {}
for root in [o for o in bpy.data.objects if o.type == 'EMPTY']:
    vehicle = slug(root.name)
    parent = bpy.data.objects.new(vehicle, None)
    export.collection.objects.link(parent)
    groups, wheels = {}, []
    for obj in root.children:
        part = obj.name.split(' · ')[-1].split('.')[0]
        if part.startswith('Wheel'):
            wheels.append(obj)
        else:
            groups.setdefault(LIVE.get(part, 'fittings'), []).append((obj, obj.matrix_local))
    for level in ('near', 'far'):
        for group, sources in groups.items():
            far = level == 'far'
            hubs = [w for wheel in wheels for w in far_wheel(wheel, wheel.matrix_local)] if far and group == 'fittings' else ()
            # Lifted trim keeps clear of the coarser body behind it.
            obj = merged(f'{vehicle}-{level}-{group}', sources, parent, .012 if far and group not in ('paint', 'cargo') else 0)
            if far and FAR_RATIO[group] < 1:
                modifier = obj.modifiers.new('Distance', 'DECIMATE')
                modifier.ratio = FAR_RATIO[group]
            if hubs:
                merged(f'{vehicle}-far-wheels-fittings', [], parent, extra=hubs)
    shapes = {}
    for index, wheel in enumerate(sorted(wheels, key=lambda w: (w.location.y, w.location.x))):
        key = wheel.data.name
        if key not in shapes:
            shapes[key] = merged(f'{vehicle}-shape{len(shapes)}-wheel', [(wheel, Matrix())], None).data
            bpy.data.objects.remove(next(o for o in export.collection.objects if o.data is shapes[key]))
        node = bpy.data.objects.new(f'{vehicle}-axle{index}', shapes[key])
        node.location, node.rotation_euler = wheel.location, wheel.rotation_euler
        node['radius'] = round(wheel.location.z, 4)
        export.collection.objects.link(node)
        node.parent = parent
    report[vehicle] = parent

for obj in export.collection.objects:
    if '-far-wheels' in obj.name:
        obj.name = obj.name.replace('-far-wheels-fittings', '-far-hubs')

with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / 'vehicles.glb'
    with bpy.context.temp_override(scene=export, view_layer=export.view_layers[0]):
        bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True, export_apply=True,
                                 export_lights=False, export_texcoords=False, export_extras=True, export_vertex_color='ACTIVE')
    data = bytearray(path.read_bytes())

# Drop invisible float precision so the gzip stays small.
length = struct.unpack_from('<I', data, 12)[0]
doc, base = json.loads(data[20:20 + length]), 28 + length
triangles = {}
for mesh in doc['meshes']:
    for primitive in mesh['primitives']:
        triangles[mesh['name']] = doc['accessors'][primitive['indices']]['count'] // 3
        for name, scale in (('POSITION', 2048), ('NORMAL', 128)):
            accessor = doc['accessors'][primitive['attributes'][name]]
            view = doc['bufferViews'][accessor['bufferView']]
            offset = base + view.get('byteOffset', 0) + accessor.get('byteOffset', 0)
            values = np.frombuffer(data, '<f4', accessor['count'] * 3, offset)
            values[:] = np.round(values * scale) / scale
OUT.write_bytes(gzip.compress(bytes(data), compresslevel=9, mtime=0))
for vehicle in report:
    print(vehicle, *(f"{level} {sum(n for k, n in triangles.items() if k.startswith(f'{vehicle}-{level}'))}" for level in ('near', 'far')))
print(OUT, OUT.stat().st_size)
